# -*- coding: utf-8 -*-
"""把跟踪产物推送到 GitHub 仓库（只用 GitHub Contents API，无需 git）。

为什么不用 git：本机没有安装 git/gh，且工作区路径含中文，
用 Contents API 逐文件 PUT 更稳，也不依赖本机凭据管理器。

Token 来源（按优先级）：
  1. 环境变量 GH_TOKEN / GITHUB_TOKEN
  2. 工作区内的凭据文件（默认 <工作区>/.secrets/github-token.txt，
     与仓库目录同级、在仓库之外，避免 token 进版本库）

用法：
  python scripts/push_to_github.py            # 推送全部产物
  python scripts/push_to_github.py --dry-run  # 只打印将要推送的文件
"""
from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
BRANCH = os.environ.get("TARGET_BRANCH", "main")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOKEN_FILE = os.environ.get(
    "GH_TOKEN_FILE",
    os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt"),
)

# 仓库里需要保持最新的文件（相对路径）
#
# 注意：推到 fenghao0/tvbox 后，这里的 config/tvbox-ok.json 与
# .github/workflows/sync.yml + build_config.py 写的是同一路径。
# 合并完成前，Actions 仍可能覆盖它 —— 见 README 的「过渡期说明」。
#
# 2026-12-05 精简（用户要求：仓库不相干的全部删除）
#   · 三档模型：tvbox-ok（普通）/ tvbox-ok-adult（成人）/ tvbox-all（全部）
#   · 旧的 ok-normal / ok-triple / uncertain / run-log / doubao-20261202 全部移除
#   · 只保留生成三档必需的数据 + 核心脚本
FILES = [
    # ---- 对外接口：三档配置（唯一交付物）----
    "config/tvbox-ok.json",            # 普通档（无成人，实测可播）
    "config/tvbox-ok-adult.json",      # 成人档
    "config/tvbox-all.json",           # 全部档 = 普通 + 成人，无重复
    # ---- 参考数据（三档生成必需）----
    "config/status.json",              # 验活快照（归属判定依据）
    "config/play-rank.json",           # 播放排名（可播判定依据）
    "config/library-truth.json",       # 同库真值（去重依据）
    "config/blacklist.json",           # 黑名单：永不准入
    "config/adult-override.json",      # 人工判定档位：强制归指定档
    "config/latest-summary.json",      # 段二汇报用的汇总
    "config/sub/healthy.json",         # 档位规模统计
    "config/sub/mirrors.json",         # 镜像地址
    # ---- 上游主源 ----
    "cmstv.json",
    "manifests/sources.json",
    # ---- 核心脚本（生成三档的最小集合）----
    "scripts/build_tiers.py",          # ★ 三档生成器（2026-12-05 新增）
    "scripts/stage_verify.py",         # 段一：验活
    "scripts/stage_publish.py",        # 段二：发布
    "scripts/export_formats.py",       # 多格式导出
    "scripts/push_to_github.py",       # 推送自身
    "scripts/verify_segmented_order.py",  # 分段排序验证
    "scripts/build_play_rank.py",      # 播放排名
    "scripts/blacklist.py",            # 黑名单维护
    "scripts/check_endpoints.py",      # 接口体检
    "scripts/catchup.py",              # 补偿检查
    # ---- 验活/测速主脚本 ----
    "scripts/probe_sources.py",
    "scripts/aggregate_sources.py",
    "scripts/refresh_sources.py",
    "scripts/playback_probe.py",       # 播放测速（依赖 ffmpeg）
    "scripts/verify_duplicates.py",    # 同库校验
    "scripts/build_hot_rank.py",       # 热播统计
    "scripts/dual_network.py",         # 双网络对照
    "scripts/weekly_probe.py",         # 周度细测
    "scripts/observe_spiders.py",      # spider 观测
    "scripts/audit_links.py",          # 链接审计
    "scripts/detect_playurl_spoof.py",  # 掺假检测
    # ---- 独立工具 ----
    "tools/tvbox_probe.py",
    "tools/misa_log_parse.py",
    "tools/README.md",
    # ---- 文档 ----
    "README.md",
    "HANDOFF.md",
    "LINKS.md",
    "TIMING.md",
    "状态枚举.md",
]
# 2026-12-05 从推送列表移除（仓库里也一并删除）：
#   config/tvbox-ok-normal.json   旧四档之一
#   config/tvbox-ok-triple.json   旧四档之一
#   config/tvbox-uncertain.json   旧四档之一
#   config/sub/moontv.json        格式已停用
#   config/sub/sources.txt        格式已停用
#   config/sub/tvbox.txt          格式已停用
#   config/sub/list.json          格式已停用
#   data/run-log.txt              旧运行日志
#   data/doubao-20261202/*        12-02 旧快照
#   ���验记录.md / 资料归档.md / BACKUP-NOTE.md   旧文档（已删）
#
# 只在本地保留、不推送的：data/seed.json、data/history/*（体积与隐私考虑）
# 以及中间产物：playback-sample / offshore-* / dual-network-slim（体量大，脚本会重建）

API = "https://api.github.com"
UA = "dsh-tvbox-tracker/1.0"


def read_token():
    token = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    if token:
        return token, "环境变量"
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8-sig") as f:
            token = f.read().strip()
        if token:
            return token, TOKEN_FILE
    return "", ""


def request(url, token, method="GET", payload=None, timeout=30):
    data = None
    headers = {
        "Authorization": "token " + token,
        "User-Agent": UA,
        "Accept": "application/vnd.github+json",
    }
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        return resp.status, (json.loads(body) if body else {})


def get_sha(token, path):
    url = "%s/repos/%s/contents/%s?ref=%s" % (
        API, REPO, urllib.parse.quote(path), BRANCH)
    try:
        _, data = request(url, token)
        return data.get("sha")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def fetch_remote_sha(token, path):
    """远端文件内容的 git blob sha，用于「内容没变就不推」的比对。

    注意：401/403 必须向上抛，不能当成「文件不存在」。
    否则凭据失效时会被误解为空的远端，去重逻辑失效、
    错误被推迟到推送阶段才以混乱的形式暴露。
    """
    url = "%s/repos/%s/contents/%s?ref=%s" % (
        API, REPO, urllib.parse.quote(path), BRANCH)
    try:
        _, data = request(url, token)
        return data.get("sha")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None          # 确实不存在
        if error.code in (401, 403):
            raise                # 凭据问题，直接冒泡
        return None              # 其它临时错误：当作无缓存，照常推
    except Exception:  # noqa: BLE001 - 网络抖动不阻断推送
        return None


def fetch_remote_shas(token):
    """一次拿到远端整棵目录树的 blob sha，返回 {路径: sha}。

    优化点：原先每个文件调一次 Contents API（19 个文件 = 19 次 GET，
    且每次都把文件内容整份传回来）。改用 Trees API 一次拿全，
    sha 口径与 Contents API 一致（都是 git blob sha），可安全替换。

    失败时返回 None，调用方退回到逐文件查询的老路���。
    """
    url = "%s/repos/%s/git/trees/%s?recursive=1" % (API, REPO, BRANCH)
    try:
        _, data = request(url, token)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise
        return None
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict):
        return None
    out = {}
    for node in data.get("tree") or []:
        if node.get("type") == "blob" and node.get("path"):
            out[node["path"]] = node.get("sha")
    if not out:
        return None
    return out


def verify_credentials(token):
    """推送前先验一次 token，避免 6 个文件各自撞同一个 401。"""
    try:
        status, data = request("%s/user" % API, token)
        return True, data.get("login", "")
    except urllib.error.HTTPError as error:
        if error.code == 401:
            return False, "token 无效或已吊销（HTTP 401）"
        if error.code == 403:
            return False, "token 权限不足（HTTP 403）"
        return False, "验证失败 HTTP %s" % error.code
    except Exception as error:  # noqa: BLE001
        return False, "验证请求失败：%s" % str(error)[:80]


def blob_sha(content):
    """按 git 对象格式算 blob sha，和 Contents API 返回的 sha 同口径。"""
    import hashlib
    header = b"blob %d\0" % len(content)
    return hashlib.sha1(header + content).hexdigest()


def put_file(token, path, content_bytes, message):
    sha = get_sha(token, path)
    payload = {
        "message": message,
        "content": base64.b64encode(content_bytes).decode("ascii"),
        "branch": BRANCH,
    }
    if sha:
        payload["sha"] = sha
    url = "%s/repos/%s/contents/%s" % (API, REPO, urllib.parse.quote(path))
    status, data = request(url, token, method="PUT", payload=payload)
    return status, (data.get("commit") or {}).get("sha", "")[:8], bool(sha)


def main():
    dry = "--dry-run" in sys.argv
    token, source = read_token()
    if not token:
        print("[错误] 找不到 GitHub token。", file=sys.stderr)
        print("  请设置环境变量 GH_TOKEN，或写入 %s" % TOKEN_FILE, file=sys.stderr)
        return 2

    print("[凭据] 来源：%s　仓库：%s" % (source if source != "环境变量" else "GH_TOKEN 环境变量", REPO))

    # 推送前先验一次凭据：凭据失效时立刻给出明确原因，
    # 而不是让 6 个文件各自撞一次 401 后混在输出里。
    if not dry:
        ok, detail = verify_credentials(token)
        if not ok:
            print("[失败] 凭据校验未通过：%s" % detail, file=sys.stderr)
            print("       本次未推送任何文件。请更新 %s 后重试。" % TOKEN_FILE,
                  file=sys.stderr)
            return 3
        print("[凭据] 校验通过，身份：%s" % detail)

    todo = []
    for rel in FILES:
        full = os.path.join(ROOT, rel)
        if not os.path.exists(full):
            print("[跳过] %s（不存在）" % rel)
            continue
        todo.append((rel, full))

    if dry:
        for rel, full in todo:
            print("[dry] %-28s %8d B" % (rel, os.path.getsize(full)))
        return 0

    status_text = ""
    status_path = os.path.join(ROOT, "config", "status.json")
    if os.path.exists(status_path):
        with open(status_path, encoding="utf-8") as f:
            st = json.load(f)
        status_text = "%s 可用 %d/%d" % (
            st.get("generated_at_text", ""), st.get("ok", 0), st.get("total", 0))

    failed = 0
    unchanged = 0

    # 一次拿到远端所有文件的 sha，避免逐文件查询
    remote_shas = None
    try:
        remote_shas = fetch_remote_shas(token)
        if remote_shas:
            print("[远端] 目录树已获取，%d 个文件" % len(remote_shas))
        else:
            print("[远端] 目录树获取失败，退回逐文件查询")
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            print("[失败] 目录树请求被拒 HTTP %s" % error.code, file=sys.stderr)
            return 3

    for rel, full in todo:
        with open(full, "rb") as f:
            content = f.read()
        # 去重：内容没变就不推。否则每天 4 轮 × 6 文件 = 每天 24 次提交，
        # 仓库历史被噪音淹没，也浪费 API 配额。
        # data/run-log.txt 与 status.json 每轮必变，跳过比较没有意义。
        if rel not in ("data/run-log.txt", "config/status.json"):
            if remote_shas is not None:
                remote = remote_shas.get(rel)
            else:
                remote = fetch_remote_sha(token, rel)
            if remote and remote == blob_sha(content):
                print("[跳过] %-28s 内容未变" % rel)
                unchanged += 1
                continue
        message = "chore: 更新跟踪产物 %s%s" % (
            rel, ("　" + status_text) if status_text else "")
        for attempt in range(3):
            try:
                status, sha, updated = put_file(token, rel, content, message)
                print("[推送] %-28s %s %s" % (
                    rel, status, "更新 " + sha if updated else "新建 " + sha))
                break
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:200]
                if error.code in (409, 422) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))  # sha 竞争，重取后重试
                    continue
                print("[失败] %-28s HTTP %s %s" % (rel, error.code, detail), file=sys.stderr)
                failed += 1
                break
            except Exception as error:  # noqa: BLE001
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                print("[失败] %-28s %s" % (rel, error), file=sys.stderr)
                failed += 1
                break

    pushed = len(todo) - failed - unchanged
    print("[结果] 推送 %d 个，未变跳过 %d 个，失败 %d 个" % (pushed, unchanged, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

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
FILES = [
    # ---- 对外接口：五档配置 ----
    "config/tvbox-ok-normal.json",     # 普通（普通类全集，按流畅度排序）
    "config/tvbox-ok-adult.json",      # 成人
    "config/tvbox-ok-triple.json",     # 三级
    "config/tvbox-uncertain.json",     # 未确定
    "config/tvbox-ok.json",            # 合并版（全部验活通过的源）
    "config/tvbox-all.json",           # 全量采集源（255 个，含未验活）
    # ---- 参考数据 ----
    "config/status.json",
    "config/play-rank.json",
    "config/hot-rank.json",            # 热播统计（片库规模/跨源热度/更新及时度）
    "config/library-truth.json",       # 同库真值（三层判据实测，配置去重依据）
    "config/blacklist.json",           # 源黑名单（按组拉黑，同库成员一起进）
    "config/latest-summary.json",
    "LINKS.md",
    "cmstv.json",
    "data/run-log.txt",
    "manifests/sources.json",
    # 脚本源码（本机主导：让仓库里有生成这些产物的代码）
    "scripts/probe_sources.py",
    "scripts/aggregate_sources.py",
    "scripts/refresh_sources.py",
    "scripts/dual_network.py",
    "scripts/check_endpoints.py",
    "scripts/playback_verify.py",
    "scripts/run_track.py",
    "scripts/history.py",
    "scripts/cleanup_repo.py",
    "scripts/push_to_github.py",
    # 两段式流程脚本（2026-12-03 起为主流程）
    "scripts/stage_verify.py",
    "scripts/stage_publish.py",
    "scripts/detect_playurl_spoof.py",
    "scripts/build_hot_rank.py",
    "scripts/verify_duplicates.py",
    "scripts/blacklist.py",
    # 2026-12-03 精简：不再推送一次性诊断脚本（本地保留，按需手动运行）
    #   check_playback / check_cms_playback / sample_playback / calibrate_playback
    #   test_playback_verify / diag_segment / check_quality / probe_cdn_concentration
    #   measure_speedtest_cost / sample_speed / prepare_compare / test_classify
    #   run_spider_track / scan_spiders / sample_py_spiders / playback_via_spider
    #   misatv_spider_check / sync_upstream
    # 仅保留有排障价值的两个
    "scripts/diagnose_tls.py",
    "scripts/compare_doubao.py",
    # 播放抽样 + 分辨率检测（合并版，日常流程使用）
    "scripts/playback_probe.py",
    # 周度全量细测（每周日跑）
    "scripts/weekly_probe.py",
    "scripts/observe_spiders.py",
    "scripts/build_play_rank.py",
    "scripts/audit_links.py",
    # 多格式输出：2026-12-03 起只保留 mirrors + healthy（统计版）
    "scripts/export_formats.py",
    "config/sub/healthy.json",
    "config/sub/mirrors.json",
    "scripts/catchup.py",
    "scripts/source_quota.py",
    "scripts/expand_sources.py",
    "scripts/discover_repos.py",
    "scripts/stage_timing.py",
    # 独立工具（不参与每日流程，按需手动运行）
    "tools/tvbox_probe.py",
    "tools/misa_log_parse.py",
    "tools/README.md",
    "README.md",
    "经验记录.md",
    "资料归档.md",
    "HANDOFF.md",
    "BACKUP-NOTE.md",
    "TIMING.md",
    "config/playback-sample.json",
    # 2026-12-03 精简：移除中间产物
    #   tvbox-all.json（255 个未验活源，含全部成人/三级，无对外价值）
    #   resolution-slim.json / dual-network-slim.json（与完整版重复）
    #   playback-cms.json / playback-probe.json / speedtest-cost.json 等一次性诊断
    "manifests/quota.json",
    "manifests/fetch-failures.json",
    "manifests/fetch-fail-history.json",
    "data/doubao-20261202/测速报告_严谨档.html",
    "data/doubao-20261202/tvbox-slim-流畅.json",
    "data/doubao-20261202/tvbox-slim-流畅+偶卡.json",
]
# 只在本地保留、不推送的：data/seed.json、data/history/*（体积与隐私考虑）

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

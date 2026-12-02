# -*- coding: utf-8 -*-
"""辅助任务：错过补偿检查 + 双网络对照补跑。

两个用途：

1. 补跑（--catchup）
   凌晨 1 点的主任务依赖本机开机。机器休眠时整轮会被跳过，
   而跟踪的时效性要求「24 小时内至少覆盖一次」。
   本脚本检查上次成功运行距今是否超过阈值，超过则补跑一轮。

2. 双网络对照补跑（--dual-refresh）
   本机 01:00 跑对照时，用的是 Actions 前一天 02:40 的境外数据，滞后 22 小时。
   Actions 每天 02:30 跑完后，本机再补跑一次对照（只读文件，5 秒），
   把滞后压到 1 小时以内。

用法：
  python catchup.py --catchup          # 检查并补跑主任务
  python catchup.py --dual-refresh     # 只补跑双网络对照
  python catchup.py --check            # 只检查状态，不执行
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
DUAL = os.path.join(HERE, "dual_network.py")
SUMMARY = os.path.join(ROOT, "config", "latest-summary.json")
STATE = os.path.join(ROOT, "config", "catchup-state.json")

# 超过这个小时数就算「错过」
CATCHUP_AFTER_HOURS = float(os.environ.get("CATCHUP_AFTER_HOURS", "20"))


def load(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def last_success_time():
    """上次成功运行的时刻：优先看状态文件，其次看摘要里的时间。"""
    st = load(STATE) or {}
    ts = st.get("last_success_ts")
    if ts:
        return ts
    s = load(SUMMARY) or {}
    at = s.get("at")
    if at:
        try:
            return time.mktime(time.strptime(at, "%Y-%m-%d %H:%M:%S")) - time.timezone
        except (ValueError, OverflowError):
            pass
    return 0


def mark_success():
    st = load(STATE) or {}
    st["last_success_ts"] = time.time()
    st["last_success_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save(STATE, st)


def run_script(script, args=None):
    cmd = [PY, script] + (args or [])
    print("[运行] %s %s" % (os.path.basename(script), " ".join(args or [])))
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    for line in (p.stdout or "").strip().splitlines()[-10:]:
        print("  " + line)
    if p.returncode != 0:
        print((p.stderr or "")[-500:], file=sys.stderr)
    return p.returncode


def do_catchup(check_only=False):
    last = last_success_time()
    now = time.time()
    hours = (now - last) / 3600.0 if last else 999
    print("[补偿检查] 上次成功运行距今 %.1f 小时（阈值 %.0f）"
          % (hours, CATCHUP_AFTER_HOURS))
    if hours <= CATCHUP_AFTER_HOURS:
        print("[补偿检查] 未超过阈值，无需补跑")
        return 0
    if check_only:
        print("[补偿检查] 需要补跑（--check 模式不执行）")
        return 1
    print("[补偿检查] 超过阈值，补跑一轮完整跟踪")
    # 2026-12-03 两段式：补跑走 stage_verify（检测）+ stage_publish（出版），
    # 不再调用旧 run_track.py —— 旧流程不产出四档结构（三级/未确定），
    # 补跑一次会把档位文件打回旧格式。
    verify = os.path.join(HERE, "stage_verify.py")
    publish = os.path.join(HERE, "stage_publish.py")
    code = run_script(verify)
    if code == 0:
        code = run_script(publish)
    if code == 0:
        mark_success()
        print("[补偿检查] 补跑成功（段一 + 段二）")
    else:
        print("[补偿检查] 补跑失败（exit=%s），下轮再试" % code, file=sys.stderr)
    return code


def fetch_offshore_data():
    """下载境外检测结果（Actions 产出，在仓库里）。

    本机要做「本机 vs 境外」的双层对照，必须同时有：
      · offshore-status.json    接口层
      · offshore-playback.json  播放层
    Actions 02:30 跑完会提交这两个文件，本机 03:00 拉一次。

    只下载播放数据会让 dual_network.py 读到本机旧的接口数据，
    表现为「播放数据是新的，时效告警却说过期」——必须两个一起更新。
    """
    import json
    import urllib.request
    repo = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
    results = {}
    for name in ("offshore-status.json", "offshore-playback.json"):
        url = ("https://raw.githubusercontent.com/%s/main/config/%s" % (repo, name))
        dest = os.path.join(ROOT, "config", name)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dsh"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            d = json.loads(body.decode("utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            print("[下载] %s 失败：%s" % (name, str(e)[:60]))
            results[name] = False
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            f.write(body.decode("utf-8-sig"))
            f.write("\n")
        print("[下载] %s %d 条（境外 %s 时）"
              % (name, d.get("total", 0), d.get("at", "?")))
        results[name] = True
    return all(results.values())


def trigger_offshore_workflow():
    """主动触发境外检测 workflow（cron 失效时的自愈）。

    背景：GitHub 的 cron 有两个不可控因素 ——
      1. 整点前后可能延迟 15~60 分钟（高峰期更久）
      2. **workflow 文件被修改后，新的 cron 从下一个周期才生效**
    所以不能只依赖定时。本机发现境外数据过旧时主动触发一次，
    等它跑完再重算对照。

    需要 token 具备 actions:write 权限；没有就跳过（不影响主流程）。
    """
    import json
    import urllib.error
    import urllib.request

    token_file = os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt")
    if not os.path.exists(token_file):
        print("[自愈] 没有 token 文件，跳过触发")
        return False
    token = open(token_file, encoding="utf-8-sig").read().strip()
    repo = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
    url = "https://api.github.com/repos/%s/actions/workflows/dual-network.yml/dispatches" % repo
    body = json.dumps({"ref": "main"}).encode()
    h = {"Authorization": "token " + token, "User-Agent": "dsh",
         "Accept": "application/vnd.github+json", "Content-Type": "application/json"}
    try:
        req = urllib.request.Request(url, data=body, headers=h, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            print("[自愈] 已触发境外检测 workflow（HTTP %s）" % r.status)
            return True
    except urllib.error.HTTPError as e:
        print("[自愈] 触发失败 HTTP %s（token 可能缺 actions:write 权限）" % e.code)
    except Exception as e:  # noqa: BLE001
        print("[自愈] 触发失败：%s" % str(e)[:60])
    return False


def offshore_age_hours():
    """境外数据距今多少小时。取不到返回 None。"""
    import json
    import urllib.request
    repo = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
    url = ("https://raw.githubusercontent.com/%s/main/config/offshore-status.json" % repo)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "dsh"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode("utf-8-sig"))
        ts = d.get("at") or ""
        if not ts:
            return None
        import calendar
        import time as _t
        t = calendar.timegm(_t.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
        return (_t.time() - t) / 3600.0
    except Exception:  # noqa: BLE001
        return None


def do_dual_refresh():
    # P0/P1：境外数据过旧时先自愈触发，再等它跑完
    max_age = float(os.environ.get("OFFSHORE_MAX_AGE_H", "8"))
    age = offshore_age_hours()
    if age is not None:
        print("[境外数据] 距今 %.1f 小时（阈值 %.0f）" % (age, max_age))
        if age > max_age:
            print("[自愈] 数据过旧，触发一次境外检测")
            trigger_offshore_workflow()
            # 等待其完成（workflow 通常 8~12 分钟）
            wait_min = float(os.environ.get("OFFSHORE_WAIT_MIN", "15"))
            print("[自愈] 等待最多 %.0f 分钟…" % wait_min)
            deadline = time.time() + wait_min * 60
            while time.time() < deadline:
                time.sleep(60)
                new_age = offshore_age_hours()
                if new_age is not None and new_age < age - 0.2:
                    print("[自愈] 境外数据已更新（%.1f 小时）" % new_age)
                    break
            else:
                print("[自愈] 等待超时，仍用旧数据（%.1f 小时）" % age)

    print("[双网络补跑] 拉取最新境外数据（接口层 + 播放层）")
    fetch_offshore_data()
    print("[双网络补跑] 用最新的境外数据重算对照")
    code = run_script(DUAL)
    if code == 0:
        print("[双网络补跑] 完成")
    return code


def main():
    check_only = "--check" in sys.argv
    if "--dual-refresh" in sys.argv:
        return do_dual_refresh()
    if "--catchup" in sys.argv or check_only:
        return do_catchup(check_only)
    print("用法: python catchup.py [--catchup | --dual-refresh | --check]")
    return 0


if __name__ == "__main__":
    sys.exit(main())

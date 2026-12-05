# -*- coding: utf-8 -*-
"""段二：纯本地产出（两段式的后半段）。

**零网络请求**（推送除外，那是上传不是探测）。
读段一的快照 config/verified-YYYYMMDD.json，重新分档、导出格式、可选推送。

因为不发任何探测请求，可以随时重跑：
  · 调了排序规则 → 重跑
  · 调了分档阈值 → 重跑
  · 想换导出格式 → 重跑
几秒钟出结果，不会打扰任何源站。

包含环节：
  ① 回填快照 → config/status.json、playback-sample.json、resolution-map.json
  ② build_play_rank  合并排名（本机 > 豆包 > 境外仅参考）
  ③ 重新分档         probe_sources.py（PROBE_REGROUP_ONLY=1）
  ④ export_formats   6 种客户端格式
  ⑤ push_to_github   推送（加 --no-push 可跳过）
  ⑥ check_endpoints  接口一致性检查

用法：
  python scripts/stage_publish.py              # 出档 + 推送 + 校验
  python scripts/stage_publish.py --no-push    # 只出档，不推送
  python scripts/stage_publish.py --snapshot data/verified/verified-20261203.json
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
sys.path.insert(0, HERE)

CONFIG = os.path.join(ROOT, "config")
STATUS = os.path.join(CONFIG, "status.json")
PLAYBACK = os.path.join(CONFIG, "playback-sample.json")
RESOLUTION = os.path.join(CONFIG, "resolution-map.json")
SNAPSHOT_DIR = os.path.join(ROOT, "data", "verified")
DEFAULT_SNAPSHOT = os.path.join(SNAPSHOT_DIR, "verified-latest.json")
STAGES = []


def run(script, *args, extra_env=None, limit=600):
    cmd = [PY, os.path.join(HERE, script), *args]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    if extra_env:
        env.update(extra_env)
    print("\n" + "-" * 56, flush=True)
    print("[段二] %s %s" % (script, " ".join(args)), flush=True)
    print("-" * 56, flush=True)
    started = time.monotonic()
    rc = 0
    try:
        rc = subprocess.run(cmd, cwd=ROOT, env=env, text=True,
                            encoding="utf-8", errors="replace",
                            timeout=limit).returncode
    except subprocess.TimeoutExpired:
        rc = 124
        print("[超时] %s 超过 %ds" % (script, limit), file=sys.stderr)
    STAGES.append({"stage": script.replace(".py", ""),
                   "elapsed_sec": round(time.monotonic() - started, 1), "rc": rc})
    print("[段二] %s 用时 %.1fs rc=%d"
          % (script, time.monotonic() - started, rc), flush=True)
    return rc


def load(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def find_snapshot():
    """--snapshot 指定 > latest 指针 > 最新的日期快照。"""
    for i, arg in enumerate(sys.argv):
        if arg == "--snapshot" and i + 1 < len(sys.argv):
            return os.path.join(ROOT, sys.argv[i + 1])
    if os.path.exists(DEFAULT_SNAPSHOT):
        return DEFAULT_SNAPSHOT
    if os.path.isdir(SNAPSHOT_DIR):
        snaps = sorted(f for f in os.listdir(SNAPSHOT_DIR)
                       if f.startswith("verified-") and f.endswith(".json")
                       and f != "verified-latest.json")
        if snaps:
            return os.path.join(SNAPSHOT_DIR, snaps[-1])
    return None


def restore(snapshot):
    """把快照里的验活/播放/分辨率/热播写回 config/，供后续脚本读取。"""
    n = 0
    if snapshot.get("status"):
        save(STATUS, snapshot["status"])
        n += 1
    if snapshot.get("playback"):
        save(PLAYBACK, snapshot["playback"])
        n += 1
    if snapshot.get("resolution"):
        save(RESOLUTION, snapshot["resolution"])
        n += 1
    # 2026-12-03：热播统计（段一产出，段二零网络重放）
    if snapshot.get("hot_rank"):
        save(os.path.join(CONFIG, "hot-rank.json"), snapshot["hot_rank"])
        n += 1
    return n


def main():
    started = time.monotonic()
    push = "--no-push" not in sys.argv

    snap_path = find_snapshot()
    if not snap_path or not os.path.exists(snap_path):
        print("[错误] 找不到段一快照（data/verified/verified-*.json）", file=sys.stderr)
        print("       请先运行：python scripts/stage_verify.py", file=sys.stderr)
        return 2
    snapshot = load(snap_path)
    if not snapshot or not snapshot.get("status"):
        print("[错误] 快照内容无效：%s" % snap_path, file=sys.stderr)
        return 2

    print("=" * 60)
    print("段二：纯本地产出（零网络探测）")
    print("  快照：%s" % os.path.relpath(snap_path, ROOT))
    print("  快照时间：%s（%s 前的数据）"
          % (snapshot.get("at"), age_text(snapshot.get("at"))))
    print("  推送：%s" % ("是" if push else "否"))
    print("=" * 60, flush=True)

    restored = restore(snapshot)
    print("[段二] 已回填 %d 份数据（status / playback / resolution）" % restored)

    # 兼容旧快照：段一在 2026-12-03 之前生成的快照没有 adult_kind（四档分类字段）。
    # 这种情况下直接重分档会把「三级 / 未确定」全部归零，必须补做分类复核。
    st_now = load(STATUS) or {}
    sites_now = st_now.get("sites") or []
    has_kind = any(e.get("adult_kind") for e in sites_now)
    if not has_kind and sites_now:
        print("[段二] 快照缺少四档分类（adult_kind），补做分类复核…")
        rc = run("probe_sources.py", extra_env={
            "PROBE_REGROUP_ONLY": "1", "PROBE_CATEGORY_ONLY": "1"}, limit=1200)
        if rc != 0:
            print("[警告] 分类复核失败，档位可能不完整", file=sys.stderr)

    # 合并排名：本机 > 豆包 > 境外（仅参考）
    run("build_play_rank.py")

    # 2026-12-05 改为调用 build_tiers.py（三档模型）。
    # 不再调 probe_sources.py --regroup-only：
    #   它用「按 name 匹配 + 四档模型」出配置，
    #   会把 build_tiers.py 筛好的三档覆盖成 137/41/252。
    rc = run("build_tiers.py", limit=300)
    if rc != 0:
        print("[失败] 三档生成失败", file=sys.stderr)
        return 1
    # 多格式导出
    run("export_formats.py")

    # 汇总摘要：定时任务靠它汇报，必须由段二刷新。
    # （旧流程里是 run_track.py 写的，两段式下要在这里补上，否则永远是旧数据）
    write_summary(snapshot)

    if push:
        rc = run("push_to_github.py", limit=1800)
        if rc != 0:
            print("[警告] 推送失败，产物已在本地，可稍后重跑段二", file=sys.stderr)
        else:
            try:
                import catchup
                catchup.mark_success()
                print("[段二] 已记录成功运行时刻")
            except Exception:  # noqa: BLE001
                pass
        run("check_endpoints.py", limit=600)
    else:
        print("\n[跳过] 按参数要求不推送")

    # 统计产物
    def count(name):
        d = load(os.path.join(CONFIG, name)) or {}
        return len(d.get("sites") or [])

    total = time.monotonic() - started
    print("\n" + "=" * 60)
    print("段二完成　用时 %.1f 秒" % total)
    print("  普通 %d / 成人 %d / 全部 %d"
          % (count("tvbox-ok.json"), count("tvbox-ok-adult.json"),
             count("tvbox-all.json")))
    print("=" * 60)
    return 0


def write_summary(snapshot):
    """刷新 config/latest-summary.json —— 定时任务读它做汇报。

    2026-12-05 改为三档模型：
      tvbox-ok.json         普通档（无成人）
      tvbox-ok-adult.json   成人档
      tvbox-all.json        全部档（普通 + 成人）

    旧的 normal / degraded / triple / uncertain 四档已废弃，
    不再统计（文件还在是因为脚本仍能生成，但不进汇总）。
    """
    def count(name):
        d = load(os.path.join(CONFIG, name)) or {}
        return len(d.get("sites") or [])

    status = load(STATUS) or {}
    pb = load(PLAYBACK) or {}
    ep = load(os.path.join(CONFIG, "endpoint-health.json")) or {}
    tiers = {
        "normal": count("tvbox-ok.json"),        # 普通档
        "adult": count("tvbox-ok-adult.json"),   # 成人档
        "all": count("tvbox-all.json"),          # 全部档
    }
    summary = {
        "at": snapshot.get("at") or status.get("generated_at_text"),
        "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "ok": status.get("ok"),
        "total": status.get("total"),
        "rate": round((status.get("ok") or 0) /
                      (status.get("total") or 1) * 100, 1),
        "grace": status.get("grace_kept", 0),
        "layers": status.get("failure_layers", {}),
        "tiers": tiers,
        "playback_sample": "抽样 %s，可播 %s，流畅 %s" % (
            pb.get("sampled"), pb.get("playable"), pb.get("smooth")),
        "endpoint": ep.get("summary", ""),
        "endpoint_ok": bool(ep.get("healthy")),
        "mode": "两段式（段一检测 + 段二出版）·三档模型",
        "raw_url": "https://raw.githubusercontent.com/%s/main/config/tvbox-ok.json"
                   % os.environ.get("TARGET_REPO", "fenghao0/tvbox"),
    }
    try:
        save(os.path.join(CONFIG, "latest-summary.json"), summary)
        print("[段二] 已刷新 latest-summary.json（档位 %s）" % tiers)
    except OSError as error:
        print("[警告] 写 latest-summary 失败：%s" % error)


def age_text(at):
    """相对时间，用于提示快照是否过期。"""
    if not at:
        return "未知"
    from datetime import datetime
    try:
        then = datetime.strptime(str(at)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return "未知"
    hours = (datetime.now() - then).total_seconds() / 3600.0
    if hours < 1:
        return "%.0f 分钟" % (hours * 60)
    if hours < 48:
        return "%.1f 小时" % hours
    return "%.1f 天" % (hours / 24)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[中断] 用户取消", file=sys.stderr)
        sys.exit(130)
    except Exception as error:  # noqa: BLE001
        print("[段二失败] %s" % error, file=sys.stderr)
        sys.exit(1)

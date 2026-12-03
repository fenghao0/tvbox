# -*- coding: utf-8 -*-
"""段一：集中检测（两段式的前半段）。

唯一发网络请求的阶段。把「量测」一次性做完并写成快照，
后续段二（stage_publish.py）只读快照，零网络。

包含环节：
  ① refresh_sources   刷新上游清单
  ② aggregate_sources 下载并聚合采集源
  ④ probe_sources     验活（全量，不做 A/B 轮换）
  ⑦ playback_probe    播放探测（A 方案：全量）

产出快照：config/verified-YYYYMMDD.json
  {
    "at": ..., "mode": "full",
    "status": {...},             # 验活结论（原 config/status.json 内容）
    "playback": {...},           # 播放探测累积结果（config/playback-sample.json）
    "resolution": {...},         # 分辨率映射（config/resolution-map.json）
    "stages": [...],             # 各环节耗时
  }

用法：
  python scripts/stage_verify.py              # 全量（A 方案），约 50 分钟
  python scripts/stage_verify.py --no-sync    # 跳过上游同步
  python scripts/stage_verify.py --play-none  # 只验活不测播放（排障用）

注意：本脚本不发推送，推送属于段二。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
sys.path.insert(0, HERE)

CONFIG = os.path.join(ROOT, "config")
STATUS = os.path.join(CONFIG, "status.json")
PLAYBACK = os.path.join(CONFIG, "playback-sample.json")
RESOLUTION = os.path.join(CONFIG, "resolution-map.json")
SNAPSHOT_DIR = os.path.join(ROOT, "data", "verified")
STAGES = []


def now_text():
    return datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")


def snapshot_path(day=None):
    day = day or datetime.now().strftime("%Y%m%d")
    return os.path.join(SNAPSHOT_DIR, "verified-%s.json" % day)


def run(script, *args, extra_env=None, limit=1800):
    """跑一个环节，记录耗时。超时不致命，但返回非 0。"""
    cmd = [PY, os.path.join(HERE, script), *args]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    if extra_env:
        env.update(extra_env)
    print("\n" + "=" * 60, flush=True)
    print("[段一] %s %s" % (script, " ".join(args)), flush=True)
    print("=" * 60, flush=True)
    started = time.monotonic()
    started_at = now_text()
    rc, timed_out = 0, False
    try:
        proc = subprocess.run(cmd, cwd=ROOT, env=env, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=limit)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        rc, timed_out = 124, True
        print("[超时] %s 超过 %ds" % (script, limit), file=sys.stderr)
    elapsed = time.monotonic() - started
    STAGES.append({
        "stage": script.replace(".py", ""),
        "started_at": started_at,
        "elapsed_sec": round(elapsed, 1),
        "rc": rc,
        "timed_out": timed_out,
    })
    print("[段一] %s 用时 %.1fs rc=%d" % (script, elapsed, rc), flush=True)
    return rc


def load(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_snapshot(extra=None):
    status = load(STATUS, {}) or {}
    playback = load(PLAYBACK, {}) or {}
    resolution = load(RESOLUTION, {}) or {}
    # 2026-12-03：热播统计也进快照，段二可零网络重放
    hot = load(os.path.join(CONFIG, "hot-rank.json"), {}) or {}
    payload = {
        "at": now_text(),
        "mode": "full",
        "note": "段一快照：验活(全量) + 播放探测(A 方案全量) + 热播统计。段二只读此文件，零网络。",
        "status": status,
        "playback": playback,
        "resolution": resolution,
        "hot_rank": hot,
        "stages": STAGES,
    }
    if extra:
        payload.update(extra)
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    target = snapshot_path()
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    # 同时写一份 latest 指针，段二默认读它
    latest = os.path.join(SNAPSHOT_DIR, "verified-latest.json")
    with open(latest, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return target


def cleanup_old_snapshots(keep=12):
    """保留最近 N 份按日期命名的快照。"""
    if not os.path.isdir(SNAPSHOT_DIR):
        return 0
    snaps = sorted(f for f in os.listdir(SNAPSHOT_DIR)
                   if f.startswith("verified-") and f != "verified-latest.json"
                   and f.endswith(".json"))
    removed = 0
    for f in snaps[:-keep] if len(snaps) > keep else []:
        try:
            os.remove(os.path.join(SNAPSHOT_DIR, f))
            removed += 1
        except OSError:
            pass
    return removed


def main():
    started = time.monotonic()
    sync = "--no-sync" not in sys.argv
    do_play = "--play-none" not in sys.argv

    # 2026-12-03 总时限护栏：段一实测可能跑到 70-80 分钟（慢源主导），
    # 而凌晨还有段二定时任务，撞车会让两次运行同时读写 config/。
    # 这里给整段一个总预算，超时就跳过剩余可选项、照常出快照。
    #
    # 取值依据：00:00 启动 + 100 分钟 = 01:40 结束，早于段二的 02:00。
    # 可用 STAGE_BUDGET_MIN 覆盖。
    budget_min = float(os.environ.get("STAGE_BUDGET_MIN", "100"))
    deadline = started + budget_min * 60

    def left_min():
        return (deadline - time.monotonic()) / 60.0

    print("=" * 60)
    print("段一：集中检测　%s" % now_text())
    print("同步上游=%s，播放探测=%s" % ("是" if sync else "否",
                                      "是（全量 A 方案）" if do_play else "否"))
    print("总时限：%.0f 分钟（超出则跳过剩余可选项，照常出快照）" % budget_min)
    print("=" * 60, flush=True)

    if sync:
        if run("refresh_sources.py", limit=600) != 0:
            print("[警告] 来源刷新失败，沿用现有清单")
        if run("aggregate_sources.py", limit=900) != 0:
            print("[警告] 聚合失败，继续用现有清单验活")

    # 先有一份排名（供验活排序），段二会用本轮播放结果重建
    run("build_play_rank.py", limit=120)

    # 验活：全量。ROTATE=0 关闭 A/B 轮换
    # 预算按剩余时间给，但至少留 10 分钟给后续环节。
    # 下限 20 分钟：验活是段一的核心，被强制中断会让整段作废，
    # 宁可超出总时限也要让它跑完（后续播放探测会自动跳过）。
    probe_limit = int(os.environ.get("STAGE_PROBE_LIMIT", "3000"))
    probe_limit = max(1200, min(probe_limit, int((left_min() - 15) * 60)))
    print("[段一] 验活时限 %d 分钟（剩余总预算 %.0f 分钟）"
          % (probe_limit // 60, left_min()), flush=True)
    rc = run("probe_sources.py", extra_env={"ROTATE": "0", "ROTATE_GROUP": ""},
             limit=probe_limit)
    if rc != 0:
        print("[失败] 验活未完成，段一作废", file=sys.stderr)
        return 1

    # 双网络对照（读境外 Actions 结果，纯本地计算）
    run("dual_network.py", limit=300)

    # spider 日志观测（零请求）
    if os.environ.get("SPIDER_OBSERVE", "1") != "0":
        run("observe_spiders.py", limit=300)

    # 播放探测：A 方案 = 全量。PB_SAMPLE_N 调到池子上限
    skipped = []
    if do_play:
        remain_s = deadline - time.monotonic()
        if remain_s < 180:
            # 剩余时间不足 3 分钟：测不了几个源，不如保留上轮播放数据
            skipped.append("播放探测（剩余 %.0f 分钟不足）" % (remain_s / 60))
            print("[段一] 跳过播放探测：剩余时间不足 3 分钟", flush=True)
        else:
            # 2026-12-03：播放测速只做普通源（成人/三级不测），
            # 池子计数也要同步排除，否则 PB_SAMPLE_N 会虚高。
            pool_n = 0
            st = load(STATUS, {}) or {}
            for e in st.get("sites") or []:
                if not (e.get("ok") and e.get("items")):
                    continue
                kind = e.get("adult_kind")
                if kind in ("adult", "triple"):
                    continue
                if kind is None and e.get("adult"):
                    continue
                pool_n += 1
            # 留一点余量，脚本内部会按池子实际大小截断
            sample_n = int(os.environ.get("STAGE_PLAY_N") or max(pool_n, 1))
            print("[段一] 播放探测：普通源 %d 个，本轮全量（PB_SAMPLE_N=%d）"
                  % (pool_n, sample_n), flush=True)
            rc = run("playback_probe.py", limit=max(120, int(remain_s)),
                     extra_env={"PB_SAMPLE_N": str(sample_n)})
            if rc != 0:
                skipped.append("播放探测（未跑完 rc=%d）" % rc)

    # 重建排名，让本轮播放结果立即生效
    run("build_play_rank.py", limit=120)

    # 2026-12-03：掺假检测接入段一。
    # 检测「不同视频是否指向同一播放资源」，能发现分类名/片名都发现不了的
    # 内容冒充（用户实测猫眼资源的现象）。约 90 秒，只在时间充足时跑。
    if os.environ.get("STAGE_SPOOF_CHECK", "1") not in ("0", "false", "False"):
        remain_s = deadline - time.monotonic()
        if remain_s >= 240:
            print("[段一] 播放地址掺假检测（普通档）…", flush=True)
            rc = run("detect_playurl_spoof.py", "--tier", "normal",
                     limit=max(180, int(remain_s)))
            if rc != 0:
                skipped.append("掺假检测（rc=%d）" % rc)
        else:
            skipped.append("掺假检测（剩余时间不足）")
            print("[段一] 跳过掺假检测：剩余 %.0f 分钟" % (remain_s / 60), flush=True)

    # 2026-12-03：热播源统计接入段一。
    # 采集各源片库规模 + 前 2 页片名，算出「跨源收录热度」和「源更新及时度」。
    # 用途：找出更新滞后的大源（如大众影视：8万片库但收 0 部热门片）。
    # 约 40 秒（32 个独立后端 × 2 页，镜像已去重）。
    if os.environ.get("STAGE_HOT_RANK", "1") not in ("0", "false", "False"):
        remain_s = deadline - time.monotonic()
        if remain_s >= 120:
            print("[段一] 热播源统计…", flush=True)
            rc = run("build_hot_rank.py", limit=max(90, int(remain_s)))
            if rc != 0:
                skipped.append("热播统计（rc=%d）" % rc)
        else:
            skipped.append("热播统计（剩余时间不足）")
            print("[段一] 跳过热播统计：剩余 %.0f 分钟" % (remain_s / 60), flush=True)

    target = write_snapshot(extra={"skipped": skipped, "budget_min": budget_min})
    removed = cleanup_old_snapshots()
    total = time.monotonic() - started

    st = load(STATUS, {}) or {}
    pb = load(PLAYBACK, {}) or {}
    print("\n" + "=" * 60)
    print("段一完成　用时 %.1f 分钟（%.0f 秒，总时限 %.0f 分钟）"
          % (total / 60, total, budget_min))
    print("  验活：可用 %s / %s，兜底 %s" % (
        st.get("ok"), st.get("total"), st.get("grace_kept")))
    print("  播放：累计 %s 条（本轮抽样 %s，流畅 %s）" % (
        pb.get("cumulative"), pb.get("sampled"), pb.get("smooth")))
    if skipped:
        print("  因总时限跳过：%s" % "、".join(skipped))
    print("  快照：%s" % os.path.relpath(target, ROOT))
    if removed:
        print("  清理旧快照 %d 份" % removed)
    print("  → 现在可以运行段二：python scripts/stage_publish.py")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[中断] 用户取消", file=sys.stderr)
        sys.exit(130)
    except Exception as error:  # noqa: BLE001
        print("[段一失败] %s" % error, file=sys.stderr)
        sys.exit(1)

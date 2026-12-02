# -*- coding: utf-8 -*-
"""一轮完整跟踪：同步上游 → 验活 → 归档历史 → 生成产物。

供 DSH 定时任务调用，也可手动运行。

与 probe_sources.py 的分工：
  - probe_sources.py  纯验活，单次调用只跑一轮
  - run_track.py      编排：串起同步、验活、历史归档、日志

用法：
  python scripts/run_track.py              # 正常一轮
  python scripts/run_track.py --no-sync    # 跳过上游同步（用现有 cmstv.json）
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
sys.path.insert(0, HERE)

HISTORY_DIR = os.path.join(ROOT, "data", "history")
STATUS = os.path.join(ROOT, "config", "status.json")
# 本轮各环节耗时（run() 追加，末尾写入 config/stage-timing.json）
STAGE_TIMING = []
# B2：可用数比上一轮跌幅超过该比例就跳过推送（避免把整体失效的产物推给用户）
PUSH_DROP_LIMIT = float(os.environ.get("PUSH_DROP_LIMIT", "0.30"))
RUN_LOG = os.path.join(ROOT, "data", "run-log.txt")
KEEP_LOG_LINES = 500


def now_text():
    return datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")


def current_rotation_group():
    """按小时决定本轮测哪一组（轮级轮换）。

    07 点 -> A，12 点 -> B，18 点 -> A，23 点 -> B
    这样 24 小时内两组各测 2 次，全量覆盖周期 12 小时。
    设 ROTATE=0 或 ROTATE=all 可恢复全量验活。
    """
    mode = (os.environ.get("ROTATE") or "1").strip().lower()
    if mode in ("0", "false", "off", "all", "no"):
        return ""
    hour = datetime.now().hour
    # 7/18 -> A，12/23 -> B；其它小时按奇偶兜底（手动运行时）
    if hour in (7, 18):
        return "A"
    if hour in (12, 23):
        return "B"
    return "A" if hour % 2 == 0 else "B"


def run(script, *args, extra_env=None):
    cmd = [PY, os.path.join(HERE, script), *args]
    print("[运行] %s %s" % (script, " ".join(args)), flush=True)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    if extra_env:
        env.update(extra_env)
    started = time.monotonic()
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    # 子进程硬超时：refresh 最容易卡，给 300s；其余 600s
    limit = 300 if script == "refresh_sources.py" else 600
    rc, out, timed_out = 0, "", False
    try:
        result = subprocess.run(cmd, cwd=ROOT, env=env,
                                capture_output=True, text=True,
                                encoding="utf-8", errors="replace",
                                timeout=limit)
        rc, out = result.returncode, result.stdout or ""
    except subprocess.TimeoutExpired:
        print("[超时] %s 超过 %ds，强制跳过" % (script, limit), file=sys.stderr)
        rc, timed_out = 124, True
    elapsed = time.monotonic() - started
    tail = (out).strip().splitlines()
    for line in tail[-8:]:
        print("  " + line, flush=True)
    print("  (用时 %.1fs)" % elapsed, flush=True)
    if rc != 0 and not timed_out:
        print((result.stderr or "")[-800:], file=sys.stderr)

    # 记录本环节耗时，供统计
    STAGE_TIMING.append({
        "stage": script.replace(".py", ""),
        "started_at": started_at,
        "elapsed_sec": round(elapsed, 1),
        "rc": rc,
        "timed_out": timed_out,
    })
    return rc, out





def record_timing(status):
    """记录本轮各环节耗时并刷新统计页。任何入口结束前都应调用一次。"""
    try:
        import stage_timing
        entry = stage_timing.record(STAGE_TIMING, extra={
            "ok": status.get("ok"),
            "total": status.get("total"),
        })
        if entry:
            print("[计时] 本轮 %d 个环节，合计 %.1fs" % (
                len(entry["stages"]), entry["total_sec"]))
        md = stage_timing.render_markdown()
        if md:
            print("[计时] 统计页 %s" % os.path.basename(md))
    except Exception as error:  # noqa: BLE001 - 计时失败不影响主流程
        print("[警告] 计时记录失败：%s" % error)


def archive_history():
    """归档本轮 status：按天聚合（30 天）+ 最近 12 份轮次快照。"""
    if not os.path.exists(STATUS):
        return None
    try:
        with open(STATUS, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None

    # 按天聚合：这才是趋势分析的依据（旧版只留 5 份 = 30 小时历史）
    try:
        import history as H
        daily_path, n_days = H.update_daily(ROOT, data)
        H.prune_snapshots(ROOT)
    except Exception as error:  # noqa: BLE001 - 归档失败不该让本轮作废
        print("[警告] 按天归档失败：%s" % error)
        daily_path, n_days = None, 0

    os.makedirs(HISTORY_DIR, exist_ok=True)
    stamp = str(data.get("generated_at_text") or now_text()).replace(":", "").replace(" ", "-")
    target = os.path.join(HISTORY_DIR, "status-%s.json" % stamp)
    shutil.copy2(STATUS, target)
    if daily_path:
        print("[归档] daily.json 已覆盖 %d 天；本轮快照 %s" % (
            n_days, os.path.relpath(target, ROOT)))
    return target


def detect_anomalies(status):
    """异常检测（P0）：与上一轮相比，找出需要人看一眼的问题。

    返回告警列表（字符串），空列表表示一切正常。
    """
    alerts = []
    now_ok = status.get("ok", 0)
    total = status.get("total") or 1

    # 1) 与上一份 status 快照比可用数骤降
    prev_path = os.path.join(ROOT, "data", "history")
    if os.path.isdir(prev_path):
        snaps = sorted(f for f in os.listdir(prev_path)
                       if f.startswith("status-") and f.endswith(".json"))
        if len(snaps) >= 2:
            try:
                with open(os.path.join(prev_path, snaps[-2]), encoding="utf-8-sig") as f:
                    prev = json.load(f)
                prev_ok = prev.get("ok", 0)
                if prev_ok and now_ok < prev_ok * 0.85:
                    alerts.append("可用数骤降：%d -> %d（上一轮 %s）" % (
                        prev_ok, now_ok, prev.get("generated_at_text", "")))
            except (OSError, ValueError):
                pass

    # 2) 可用率过低
    rate = now_ok / total if total else 0
    if rate < 0.5:
        alerts.append("可用率仅 %.1f%%，低于 50%% 警戒线" % (rate * 100))

    # 3) 失败集中在同一层（说明是网络问题而不是源站问题）
    layers = status.get("failure_layers") or {}
    failed = sum(layers.values())
    if failed >= 20 and layers:
        top_layer, top_n = max(layers.items(), key=lambda kv: kv[1])
        if top_n / failed >= 0.7:
            alerts.append("失败高度集中在 %s 层（%d/%d），疑似本机网络问题而非源站失效"
                          % (top_layer, top_n, failed))

    # 4) 境外对照数据过期（Actions 没按时跑或跑挂了）
    #    没有这条告警的话，本机照常跑完，对照结论却基于旧数据，问题会被掩盖。
    dual_path = os.path.join(ROOT, "config", "dual-network.json")
    if os.path.exists(dual_path):
        try:
            with open(dual_path, encoding="utf-8-sig") as f:
                dn = json.load(f)
            if dn.get("offshore_stale"):
                alerts.append("境外对照数据已过期（%.0f 小时未更新），双网络结论仅供参考"
                              % (dn.get("offshore_age_hours") or 0))
        except (OSError, ValueError):
            pass

    return alerts


def append_log(line):
    os.makedirs(os.path.dirname(RUN_LOG), exist_ok=True)
    lines = []
    if os.path.exists(RUN_LOG):
        with open(RUN_LOG, encoding="utf-8") as f:
            lines = f.read().splitlines()
    lines.append(line)
    # 保留表头两行 + 最近 N 条
    header = lines[:2] if lines and lines[0].startswith("#") else []
    body = [x for x in lines if x not in header]
    body = body[-KEEP_LOG_LINES:]
    with open(RUN_LOG, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(header + body) + "\n")


def main():
    started = now_text()
    print("=" * 56)
    print("tvbox 跟踪　%s" % started)
    print("=" * 56)

    sync_ok = "skipped"
    if "--no-sync" not in sys.argv:
        # 1) 刷新来源清单：剔除陈旧文件 + 自动发现同仓库新文件
        #    用户要求「每次跟踪时关注新文件再判断」，所以放在聚合之前。
        code, _ = run("refresh_sources.py")
        refresh_ok = "ok" if code == 0 else "fail"
        if code != 0:
            print("[警告] 来源刷新失败，沿用现有清单")
        # 2) 聚合外部仓库
        code, _ = run("aggregate_sources.py")
        sync_ok = "ok" if code == 0 else "fail"
        if code != 0:
            print("[警告] 聚合失败，继续用现有清单验活")
        sync_ok = "%s/ref=%s" % (sync_ok, refresh_ok)

    # 轮换：按当前轮次决定测 A 组还是 B 组
    group = current_rotation_group()
    # 生成播放判定排名（供排序使用）：合并本机/豆包/境外播放数据。
    # 2026-12-03 修正：原来在这里（probe_sources 之前），读的是上一轮的播放数据，
    # 本轮 ⑦ 刚测出的结果要到下一轮才生效 —— 分档整整滞后一轮。
    # 现在只在播放探测(⑦)之后重建一次，见下方 probe_sources 之后与 playback_probe 之后。
    # （保留首次调用作为兜底：本机池子可能因聚合变动新增源，先有一份排名总比没有好）
    run("build_play_rank.py")

    if group:
        print("[轮换] 本轮 %s 组（%s）" % (group, "全量" if not group else "半量"),
              flush=True)
    code, _ = run("probe_sources.py",
                  extra_env={"ROTATE_GROUP": group} if group else None)
    if code != 0:
        append_log("%s\t失败\t上游同步=%s" % (started, sync_ok))
        print("[失败] 验活未完成，本轮作废", file=sys.stderr)
        return 1

    snap = archive_history()
    with open(STATUS, encoding="utf-8") as f:
        status = json.load(f)

    # 播放探测完成后再重建一次排名（2026-12-03 时序修正的第二步，见下方）。
    # 放在这里会读不到本轮播放数据，所以真正的重建在 playback_probe 之后。

    # P3：双网络对照（若境外结果存在则合并，否则跳过不影响主流程）
    dual_ok = "skipped"
    if "--no-dual" not in sys.argv:
        code, _ = run("dual_network.py")
        dual_ok = "ok" if code == 0 else "fail"

    # spider 生态观测（P6）：只读 MisaTV 日志，零请求、零带宽。
    # 主动探测要 218 秒且收益极低；日志观测能免费看到 type=3 源的状态。
    spider_observe = ""
    so_path = os.path.join(ROOT, "config", "spider-observe.json")
    if os.environ.get("SPIDER_OBSERVE", "1") != "0":
        run("observe_spiders.py")
        if os.path.exists(so_path):
            try:
                with open(so_path, encoding="utf-8-sig") as f:
                    so = json.load(f)
                spider_observe = "日志观测 %d 个（存活 %d）" % (
                    so.get("spider_seen", 0), so.get("spider_alive", 0))
            except (OSError, ValueError):
                pass

    # 播放验证：已停用（2026-12-01）
    # 原因：urllib 探测成功率过低（10 个源仅 1 个通过），且 403/断连多为
    # 探测端限制而非源真失效；Referer 重试无效；无头浏览器方案需更高权限，
    # 不适合放进定时任务。保留 check_playback.py 供手动诊断使用。
    playback_dev = "disabled"

    # spider 跟踪（.py spider，用 MisaTV 运行时）：已停用（2026-12-01）
    # 全量实测：49 个 .py spider 中只有 11 个能运行、4 个播放地址可达（8%），
    # 而单次耗时 218 秒（比主流程还长）。收益不足以放进每日流程。
    # 需要时手动跑：python scripts/run_spider_track.py
    # 保留 scan_spiders.py / sample_py_spiders.py / playback_via_spider.py 作诊断工具。
    spider_result = "disabled"

    # 播放抽样 + 分辨率检测（合并，P2）：一次请求链路同时产出两份结果。
    # 原来两个脚本各自抽样，都要走 list→detail→m3u8→首片，请求重复一半。
    playback_sample_summary = ""
    res_summary = ""
    # 周度细测摘要（每周日 06:00 由独立任务产出，这里只读）
    weekly_summary = ""
    wk_path = os.path.join(ROOT, "data", "weekly", "weekly-latest.json")
    if os.path.exists(wk_path):
        try:
            with open(wk_path, encoding="utf-8-sig") as f:
                wk = json.load(f)
            weekly_summary = "全量 %d，三线全通 %d，流畅 %d" % (
                wk.get("total", 0), wk.get("three_lines_ok", 0),
                wk.get("smooth", 0))
        except (OSError, ValueError):
            pass
    if os.environ.get("PB_SAMPLE_N", "12") != "0":
        run("playback_probe.py")
        # 时序修正（2026-12-03）：播放探测刚写完 config/playback-sample.json，
        # 立刻重建播放排名，让本轮的判定参与后面的重新分档与导出。
        # 原来排名在 probe_sources 之前生成，导致分档永远滞后一轮
        # （本轮刚测成"偶卡/卡"的源仍留在普通档里）。
        run("build_play_rank.py")
        # 用新排名重新分档：重跑 probe_sources 的「分档+导出+LINKS」局部。
        # PROBE_REGROUP_ONLY=1 让它跳过全部网络探测，只读 status.json 出档。
        code, _ = run("probe_sources.py", extra_env={"PROBE_REGROUP_ONLY": "1"})
        if code != 0:
            print("[警告] 重新分档失败，沿用验活阶段的分档结果")
        pb_path = os.path.join(ROOT, "config", "playback-sample.json")
        if os.path.exists(pb_path):
            try:
                with open(pb_path, encoding="utf-8-sig") as f:
                    pb = json.load(f)
                playback_sample_summary = "抽样 %d，可播 %d，流畅 %d" % (
                    pb.get("sampled", 0), pb.get("playable", 0),
                    pb.get("smooth", 0))
            except (OSError, ValueError):
                pass
        res_path = os.path.join(ROOT, "config", "resolution-map.json")
        if os.path.exists(res_path):
            try:
                with open(res_path, encoding="utf-8-sig") as f:
                    rm = json.load(f)
                res_summary = "已标 %d/%d，竖屏 %d" % (
                    rm.get("with_resolution", 0), rm.get("total", 0),
                    rm.get("vertical", 0))
            except (OSError, ValueError):
                pass
    line = "%s\t实测 %d/%d (%.1f%%)\t兜底 %d\t合计 %d\t分层 %s\t上游=%s" % (
        started, status["ok"], status["total"],
        (status["ok"] / status["total"] * 100) if status["total"] else 0,
        status.get("grace_kept", 0), status.get("effective", status["ok"]),
        "/".join("%s%d" % (k, v) for k, v in (status.get("failure_layers") or {}).items()) or "-",
        sync_ok)
    append_log(line)
    print()
    print("[完成] %s" % line)
    if snap:
        print("[归档] %s" % os.path.relpath(snap, ROOT))

    # 分辨率/方向检测已合并进 playback_probe.py（P2），不再单独跑。

    # 多格式输出（P3）：转成各种客户端能用的格式，存 config/sub/
    # 不同影视壳格式不兼容，多输出一份就多覆盖一批客户端。
    run("export_formats.py")

    # 推送：只要验活成功就推（即使部分源不可用，产物本身是有效的）
    if "--no-push" in sys.argv:
        print("[跳过] 按参数要求不推送")
        record_timing(status)
        return 0

    # B2：可用数骤降保护 —— 异常时告警但**不推送**，
    # 避免把一份「整体失效」的产物推给用户（用户拿到的会是空配置）。
    # 阈值：比上一轮跌超 30%（detect_anomalies 里 15% 只告警）。
    prev_ok_count = 0
    hist_dir = os.path.join(ROOT, "data", "history")
    if os.path.isdir(hist_dir):
        snaps = sorted(f for f in os.listdir(hist_dir)
                       if f.startswith("status-") and f.endswith(".json"))
        if snaps:
            try:
                with open(os.path.join(hist_dir, snaps[-1]), encoding="utf-8-sig") as f:
                    prev_ok_count = json.load(f).get("ok", 0) or 0
            except (OSError, ValueError):
                prev_ok_count = 0

    if status.get("ok", 0) > 0 and prev_ok_count:
        drop = 1.0 - status["ok"] / prev_ok_count
        if drop > PUSH_DROP_LIMIT:
            print("[保护] 可用数从 %d 跌到 %d（-%.0f%%），超过阈值 %.0f%%，本轮不推送"
                  % (prev_ok_count, status["ok"], drop * 100, PUSH_DROP_LIMIT * 100))
            print("[保护] 产物已生成在本地，等下轮确认正常后会自动推送")
            append_log("%s\t可用数骤降 %.0f%%，跳过推送" % (started, drop * 100))
            record_timing(status)
            return 0

    push_code, push_out = run("push_to_github.py")
    if push_code != 0:
        append_log("%s\t推送失败" % started)
        print("[警告] 产物已生成但推送失败，下轮会自动重试", file=sys.stderr)
        return 2

    # 记录成功运行时刻，供 catchup.py 判断是否需要补跑（B3）
    try:
        import catchup
        catchup.mark_success()
    except Exception:  # noqa: BLE001
        pass

    # P0：推送后检查对外接口是否真的更新了。
    # 本地产物对 ≠ 用户拿到对（CDN 缓存会让两者脱节）。
    ep_code, _ = run("check_endpoints.py")
    endpoint_ok = "ok" if ep_code == 0 else "fail"

    # P0：异常告警汇总（供定时任务摘要使用）
    alerts = detect_anomalies(status)
    ep_summary = ""
    ep_path = os.path.join(ROOT, "config", "endpoint-health.json")
    if os.path.exists(ep_path):
        try:
            with open(ep_path, encoding="utf-8") as f:
                ep = json.load(f)
            ep_summary = ep.get("summary", "")
            if not ep.get("healthy"):
                alerts.append("接口不一致：%s" % ep_summary)
        except (OSError, ValueError):
            pass

    # 播放验证已停用，摘要里不再展示
    playback_summary = ""

    # spider 跟踪已停用（2026-12-01），摘要里不再展示

    print()
    if alerts:
        print("=" * 56)
        print("⚠ 异常提示：")
        for a in alerts:
            print("   - %s" % a)
        print("=" * 56)
        append_log("%s\t告警\t%s" % (started, "；".join(alerts)))
    else:
        print("[健康] 无异常（接口 %s）" % (ep_summary or "未检查"))

    # 供定时任务摘要读取的汇总文件
    summary_path = os.path.join(ROOT, "config", "latest-summary.json")

    # 上游来源统计：从清单与实际聚合结果生成，避免摘要里手工维护
    upstream = []
    try:
        with open(os.path.join(ROOT, "manifests", "sources.json"), encoding="utf-8-sig") as f:
            manifest = json.load(f)
        with open(os.path.join(ROOT, "cmstv.json"), encoding="utf-8-sig") as f:
            cm = json.load(f)
        files_by_repo = {}
        for s in manifest.get("sources") or []:
            files_by_repo[s["repo"]] = files_by_repo.get(s["repo"], 0) + 1
        sites_by_repo = {}
        for s in cm.get("sites") or []:
            r = s.get("source") or "未知"
            sites_by_repo[r] = sites_by_repo.get(r, 0) + 1
        for repo, n in sorted(sites_by_repo.items(), key=lambda kv: -kv[1]):
            upstream.append({
                "repo": repo,
                "files": files_by_repo.get(repo, 0),
                "sites": n,
            })
        retired_repos = sorted({s["repo"] for s in manifest.get("retired") or []})
    except (OSError, ValueError):
        retired_repos = []

    try:
        with open(summary_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump({
                "at": status.get("generated_at_text"),
                "ok": status["ok"],
                "total": status["total"],
                "rate": round(status["ok"] / status["total"] * 100, 1) if status["total"] else 0,
                "grace": status.get("grace_kept", 0),
                "layers": status.get("failure_layers", {}),
                "quality": status.get("quality", {}),
                "alerts": alerts,
                "endpoint": ep_summary,
                "endpoint_ok": ep_code == 0,
                "playback": playback_summary,
                "playback_sample": playback_sample_summary,
                "weekly": weekly_summary,
                "spider_observe": spider_observe,
                "spider_result": spider_result,
                "upstream": upstream,
                "upstream_retired": retired_repos,
                "raw_url": "https://raw.githubusercontent.com/%s/main/config/tvbox-ok.json"
                           % os.environ.get("TARGET_REPO", "fenghao0/tvbox"),
                "cdn_url": "https://cdn.jsdelivr.net/gh/%s@main/config/tvbox-ok.json"
                           % os.environ.get("TARGET_REPO", "fenghao0/tvbox"),
            }, f, ensure_ascii=False, indent=1)
            f.write("\n")
    except OSError as error:
        print("[警告] 写汇总失败：%s" % error)

    record_timing(status)
    return 0


if __name__ == "__main__":
    sys.exit(main())

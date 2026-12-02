# -*- coding: utf-8 -*-
"""双网络对照（P3）：合并本机与境外两条链路的结果，给出可执行结论。

输入：
  config/status.json              本机 DSH 验活结果（每天 4 次）
  config/offshore-status.json     GitHub Actions（美国机房）每日一次
  config/offshore-playback.json   Actions 的境外播放检测（可选，有则合并）
  config/playback-sample.json     本机播放抽样（可选，有则合并）

输出：
  config/dual-network.json        每个源的四方对照结论
  LINKS.md 的「网络对照」段        由 probe_sources 读入后渲染

接口层四种结论：
  both_ok       两边都通      -> 源健康，无需处理
  local_only    仅本机通      -> 源限境外，国内用户可用，无需处理
  offshore_only 仅境外通      -> 本机/国内被拦，这才值得考虑代理
  both_fail     两边都不通    -> 源站已死，建议剔除

播放层（若两侧都有数据）额外给出：
  play_both      两边都能播        -> 真正可用
  play_local     仅本机能播        -> 境外受限，国内用户无影响
  play_offshore  仅境外能播        -> 国内受限，值得考虑代理
  play_none      两边都播不了      -> 源虽活但内容已失效，建议降权
  play_unknown   缺一侧数据        -> 抽样未覆盖到，无法判断

为什么要分层：实测「接口通」不等于「能播」。
境外 242 个源里接口通 177 个，但三关全通只有 37 个 —— 接口层看不出这 140 个差异。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OFFSHORE = os.path.join(ROOT, "config", "offshore-status.json")
OFFSHORE_PLAY = os.path.join(ROOT, "config", "offshore-playback.json")
LOCAL_PLAY = os.path.join(ROOT, "config", "playback-sample.json")
OUT = os.path.join(ROOT, "config", "dual-network.json")
# P1：境外数据超过这个小时数即视为过期（Actions 每天 02:30 跑一次，
# 正常情况下 24 小时内的数据都是新的；超过 8 小时说明 cron 没触发或失败）
OFFSHORE_MAX_AGE_H = float(os.environ.get("OFFSHORE_MAX_AGE_H", "8"))


def norm(api):
    try:
        p = urllib.parse.urlsplit(str(api).strip())
        return urllib.parse.urlunsplit(
            (p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.query, ""))
    except ValueError:
        return str(api).strip()


def main():
    if not os.path.exists(STATUS):
        print("[跳过] 缺少 config/status.json", file=sys.stderr)
        return 1
    with open(STATUS, encoding="utf-8-sig") as f:
        local = json.load(f)

    local_map = {}
    for e in local.get("sites") or []:
        local_map[norm(e["api"])] = e

    if not os.path.exists(OFFSHORE):
        print("[跳过] 缺少 config/offshore-status.json（境外对照尚未生成）")
        return 0
    with open(OFFSHORE, encoding="utf-8-sig") as f:
        offshore = json.load(f)
    off_map = {}
    for e in offshore.get("results") or []:
        off_map[norm(e["api"])] = e

    # P1：境外数据时效性检查 —— 超过阈值说明 Actions 没跑或跑挂了，
    # 本机看到的对照结论是基于旧数据的，必须显式告警而不是静默使用。
    offshore_age_h = None
    at = offshore.get("at") or ""
    if at:
        try:
            import calendar
            t = calendar.timegm(time.strptime(at[:19], "%Y-%m-%dT%H:%M:%S"))
            offshore_age_h = (time.time() - t) / 3600.0
        except (ValueError, OverflowError):
            pass
    stale = offshore_age_h is not None and offshore_age_h > OFFSHORE_MAX_AGE_H
    if offshore_age_h is not None:
        print("[时效] 境外数据距今 %.1f 小时%s"
              % (offshore_age_h, "（已过期，对照结论仅供参考）" if stale else ""))

    # 播放层数据（可选）：境外全量播放检测 + 本机播放抽样
    off_play_map = {}
    if os.path.exists(OFFSHORE_PLAY):
        try:
            with open(OFFSHORE_PLAY, encoding="utf-8-sig") as f:
                for e in json.load(f).get("results") or []:
                    off_play_map[norm(e["api"])] = e
        except (OSError, ValueError):
            off_play_map = {}
    loc_play_map = {}
    if os.path.exists(LOCAL_PLAY):
        try:
            with open(LOCAL_PLAY, encoding="utf-8-sig") as f:
                for e in json.load(f).get("results") or []:
                    loc_play_map[norm(e["api"])] = e
        except (OSError, ValueError):
            loc_play_map = {}
    have_play = bool(off_play_map)
    if have_play:
        print("[播放层] 境外播放数据 %d 条，本机抽样 %d 条"
              % (len(off_play_map), len(loc_play_map)))

    rows = []
    tally = {"both_ok": 0, "local_only": 0, "offshore_only": 0, "both_fail": 0, "local_unknown": 0}
    play_tally = {"play_both": 0, "play_local": 0, "play_offshore": 0,
                  "play_none": 0, "play_off_untested": 0, "play_unknown": 0}
    for key, le in local_map.items():
        oe = off_map.get(key)
        l_ok = bool(le.get("ok"))
        if oe is None:
            verdict = "local_unknown"     # 境外那次没测到（清单变动）
        else:
            o_ok = bool(oe.get("ok"))
            if l_ok and o_ok:
                verdict = "both_ok"
            elif l_ok and not o_ok:
                verdict = "local_only"
            elif not l_ok and o_ok:
                verdict = "offshore_only"
            else:
                verdict = "both_fail"
        tally[verdict] += 1

        # 播放层判定
        # 口径说明：境外是全量检测，本机是抽样（每天 12 个）。
        # 所以「本机没测到」≠「本机播不了」，必须区分开，否则 70% 的源
        # 会被笼统计成 unknown，掩盖了「境外明确能播」这个有用信息。
        #   play_both        两边都能播
        #   play_local       仅本机抽样测到能播
        #   play_offshore    两边都测了，仅境外能播（国内受限）
        #   play_none        两边都测了，都播不了
        #   play_off_untested 境外能播，本机未抽样测过（待确认）
        #   play_unknown     两边都没有可用数据
        play_verdict = "play_unknown"
        lp = loc_play_map.get(key)
        op = off_play_map.get(key)
        if have_play:
            l_play = bool(lp.get("ok")) if lp else None
            o_play = bool(op.get("ok")) if op else None
            if l_play is None and o_play is None:
                play_verdict = "play_unknown"
            elif l_play is None:
                # 本机没测到：境外能播就是「境外能播」，不是未知
                play_verdict = "play_off_untested" if o_play else "play_unknown"
            elif o_play is None:
                play_verdict = "play_unknown"
            elif l_play and o_play:
                play_verdict = "play_both"
            elif l_play:
                play_verdict = "play_local"
            elif o_play:
                play_verdict = "play_offshore"
            else:
                play_verdict = "play_none"
            play_tally[play_verdict] += 1

        rows.append({
            "name": le.get("name"),
            "api": le.get("api"),
            "local_ok": l_ok,
            "local_status": le.get("status"),
            "offshore_ok": None if oe is None else bool(oe.get("ok")),
            "offshore_status": None if oe is None else oe.get("status"),
            "verdict": verdict,
            "play_verdict": play_verdict,
            "local_play": None if not lp else bool(lp.get("ok")),
            "offshore_play": None if not op else bool(op.get("ok")),
        })

    payload = {
        "generated_at": local.get("generated_at_text"),
        "offshore_at": offshore.get("at"),
        "offshore_total": offshore.get("total"),
        "offshore_ok": offshore.get("ok"),
        "local_total": local.get("total"),
        "local_ok": local.get("ok"),
        "tally": tally,
        # 境外数据时效（P1）：stale=true 表示 Actions 没按时跑，对照结论仅供参考
        "offshore_age_hours": round(offshore_age_h, 1) if offshore_age_h is not None else None,
        "offshore_stale": stale,
        # 播放层汇总（无播放数据时为空 dict）
        "play_tally": play_tally if have_play else {},
        "play_data": {
            "offshore_at": (json.load(open(OFFSHORE_PLAY, encoding="utf-8-sig")).get("at")
                            if os.path.exists(OFFSHORE_PLAY) else ""),
            "offshore_total": len(off_play_map),
            "offshore_ok": sum(1 for e in off_play_map.values() if e.get("ok")),
            "local_sampled": len(loc_play_map),
            "local_ok": sum(1 for e in loc_play_map.values() if e.get("ok")),
            "note": "本机播放为抽样（每轮十几个源），未抽到的记为 play_unknown，"
                    "不计入 play_none",
        } if have_play else {},
        "sites": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)

    # 精简版：只保留判定结果，不带 name/status 等细节。
    # 完整版 242 个源有 76KB，推到仓库会占用空间且大部分字段用不上。
    slim = {
        "generated_at": payload["generated_at"],
        "offshore_at": payload["offshore_at"],
        "tally": tally,
        "play_tally": payload["play_tally"],
        "play_data": payload["play_data"],
        "sites": [{"api": r["api"], "verdict": r["verdict"],
                   "play_verdict": r["play_verdict"]} for r in rows],
    }
    slim_out = os.path.join(ROOT, "config", "dual-network-slim.json")
    tmp2 = slim_out + ".tmp"
    with open(tmp2, "w", encoding="utf-8", newline="\n") as f:
        json.dump(slim, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp2, slim_out)

    print("[对照] 本机 %s/%s　境外 %s/%s" % (
        payload["local_ok"], payload["local_total"],
        payload["offshore_ok"], payload["offshore_total"]))
    for k, v in tally.items():
        if v:
            print("  %-15s %d" % (k, v))
    if tally["offshore_only"]:
        print("  ⚠ 仅境外通的源 %d 个，这些才值得考虑代理：" % tally["offshore_only"])
        for r in rows:
            if r["verdict"] == "offshore_only":
                print("     %s" % r["api"])

    if have_play:
        pd = payload["play_data"]
        print()
        print("[播放层] 境外 %s/%s（全量）　本机抽样 %s/%s" % (
            pd["offshore_ok"], pd["offshore_total"],
            pd["local_ok"], pd["local_sampled"]))
        for k, v in play_tally.items():
            if v:
                print("  %-15s %d" % (k, v))
        if play_tally["play_offshore"]:
            print("  ⚠ 仅境外能播 %d 个（国内受限，值得考虑代理）"
                  % play_tally["play_offshore"])
        if play_tally["play_none"]:
            print("  ⚠ 两边都播不了 %d 个（源活着但内容失效，建议降权）"
                  % play_tally["play_none"])
        if play_tally["play_off_untested"]:
            print("  · 境外能播但本机未抽样测过 %d 个（随累积逐步确认）"
                  % play_tally["play_off_untested"])
    if stale:
        print("  ⚠ 境外数据已过期（%.1f 小时 > %.0f 小时），对照结论仅供参考"
              % (offshore_age_h, OFFSHORE_MAX_AGE_H))
    print("[输出] %s" % OUT)
    print("[输出] %s" % slim_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""
MisaTV 日志 -> 结构化实测数据（不需要操作界面）。

用法：
  python misa_log_parse.py                       # 自动找最新日志，全部解析
  python misa_log_parse.py --after "2026-12-01 20:06"     # 只解析这个时间点之后
  python misa_log_parse.py --config tvbox-ok-latest.json  # 用配置补源名
产物：misa_home.csv / misa_search.csv / misa_play.csv（在 --outdir）
"""
import argparse, csv, glob, os, re, sys

TS = re.compile(r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}) ')
RE_SEARCH_OK = re.compile(r'\[I\]\[search\] 源 (\S+) (?:缓存\s+)?(.*?) ?(\d+)ms$')
RE_SEARCH_FAIL = re.compile(r'\[E\]\[search\] 源 (\S+) 失败 (\d+)ms（(\S+?)）')
RE_SOURCE_ERR = re.compile(r'\[E\]\[source\] search key=(\S+) type=(\S+) wd=(\S+) (\d+)ms api=(\S+) \| error=(.*)$')
RE_HOME = re.compile(r'\[I\]\[source\] home key=(\S+) type=(\S+) (\d+)ms items=(\d+) classes=(\d+)')
RE_RESOLVE = re.compile(r'\[I\]\[play\] resolve site=(\S+) flag=(\S+) (\d+)ms')
RE_OPEN = re.compile(r'\[I\]\[player\] 开始打开 (.+?) url=(\S+)')
RE_READY = re.compile(r'\[I\]\[player\] 打开就绪 (.+?) initialize=(\d+)ms')
RE_OK = re.compile(r'\[I\]\[player\] 打开成功 (.+?) url=(\S+)')
RE_FAIL = re.compile(r'\[E\]\[player\] 打开失败 (.+?) url=(\S+) \| error=(.*)$')
RE_RELAY = re.compile(r'\[I\]\[relay\] /play m3u8 (\d+) (\S+)')

CAT_MEAN = {
    "network": "连接层失败（域名/DNS/证书/代理），源本身未必坏",
    "sourceBroken": "站点返回错误码/坏数据，接口真的废了",
    "timeout": "超时，多半是慢源或本地带宽被占",
    "unknown": "未分类，需看 error 原文",
}


def latest_log():
    home = os.path.expanduser("~")
    cands = []
    for p in glob.glob(r"G:\Program Files\MisaTV\userdata\logs\app-*.log") + \
               glob.glob(os.path.join(home, "**", "MisaTV", "userdata", "logs", "app-*.log"), recursive=True):
        cands.append(p)
    if not cands:
        sys.exit("找不到 MisaTV 日志，请用 --log 指定")
    return max(cands, key=os.path.getmtime)


def load_names(path):
    import json
    names = {}
    try:
        data = json.load(open(path, encoding="utf-8-sig"))
        for s in data.get("sites") or []:
            k = s.get("key") or ""
            if k:
                names[k] = (s.get("name") or "").strip()
    except Exception:
        pass
    return names


def play_verdict(status, init_ms):
    if status.startswith("失败"):
        return "不可播"
    if init_ms is None:
        return "无结果"
    if init_ms <= 3000:
        return "可播·快"
    if init_ms <= 6000:
        return "可播·一般"
    return "可播·慢"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default="")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--after", default="", help='只解析该时间前缀之后，如 "2026-12-01 20:06"')
    ap.add_argument("--config", default="", help="tvbox 配置 json，用于补源名")
    a = ap.parse_args()

    log = a.log or latest_log()
    names = load_names(a.config) if a.config else {}
    print("日志：%s" % log)

    homes, plays, events = {}, [], []
    pending, last_relay = {}, None
    batch, last_search_dt = 0, None

    def cur_batch(ts):
        nonlocal batch, last_search_dt
        from datetime import datetime
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S.%f")
        if last_search_dt and (dt - last_search_dt).total_seconds() > 60:
            batch += 1
        last_search_dt = dt
        return batch

    with open(log, encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = TS.match(line)
            if not m:
                continue
            ts = m.group(1)
            if a.after and ts < a.after:
                continue
            body = line[m.end():].rstrip("\r\n")

            if RE_HOME.search(body):
                k, typ, ms, items, cls = RE_HOME.search(body).groups()
                rec = homes.setdefault(k, dict(key=k, type=typ, homes=0, last_ts="", last_ms=0,
                                               items=0, classes=0, _ms=[]))
                rec["homes"] += 1
                rec["last_ts"], rec["last_ms"] = ts, int(ms)
                rec["items"], rec["classes"] = int(items), int(cls)
                rec["_ms"].append(int(ms))
                continue

            mo = RE_SEARCH_OK.search(body)
            if mo:
                k, raw, ms = mo.groups()
                raw = (raw or "").strip()
                hits = int(raw.split()[0]) if raw.endswith("条") else 0
                status = "成功" if hits > 0 else "空结果"
                if "缓存" in body:
                    status = "缓存·有结果" if hits else "缓存·空"
                events.append(dict(batch=cur_batch(ts), key=k, kind="ok", status=status,
                                   hits=hits, ms=int(ms), category="", error="", api="", wd="", ts=ts))
                continue

            mf = RE_SEARCH_FAIL.search(body)
            if mf:
                k, ms, cat = mf.groups()
                events.append(dict(batch=cur_batch(ts), key=k, kind="fail", status="失败",
                                   hits=0, ms=int(ms), category=cat, error="", api="", wd="", ts=ts))
                continue

            me = RE_SOURCE_ERR.search(body)
            if me:
                k, typ, wd, ms, api, err = me.groups()
                events.append(dict(batch=cur_batch(ts), key=k, kind="err", status="",
                                   hits=0, ms=int(ms), category="", error=err.strip(), api=api,
                                   wd=wd, ts=ts))
                continue

            mr = RE_RESOLVE.search(body)
            if mr:
                site, flag, ms = mr.groups()
                pending = dict(site=site, flag=flag, resolve_ms=int(ms), ts_open="",
                               title="", init_ms=None, status="", error="", relay="")
                continue

            mo2 = RE_OPEN.search(body)
            if mo2:
                if pending is None:
                    pending = dict(site="?", flag="?", resolve_ms=None, ts_open="", title="",
                                   init_ms=None, status="", error="", relay="")
                pending["title"], pending["ts_open"] = mo2.group(1).strip(), ts
                continue

            mre = RE_READY.search(body)
            if mre:
                if pending is not None:
                    pending["init_ms"] = int(mre.group(2))
                continue

            mrel = RE_RELAY.search(body)
            if mrel and pending is not None:
                pending["relay"] = "%s %s" % mrel.groups()
                continue

            mok = RE_OK.search(body)
            if mok:
                if pending is None:
                    pending = dict(site="?", flag="?", resolve_ms=None, ts_open=ts,
                                   title=mok.group(1).strip(), init_ms=None, status="",
                                   error="", relay="")
                pending["status"] = "成功"
                plays.append(pending)
                pending = {}
                continue

            mfa = RE_FAIL.search(body)
            if mfa:
                if pending is None:
                    pending = dict(site="?", flag="?", resolve_ms=None, ts_open=ts,
                                   title=mfa.group(1).strip(), init_ms=None, status="",
                                   error="", relay="")
                pending["status"] = "失败"
                pending["error"] = mfa.group(3).strip()
                plays.append(pending)
                pending = {}

    os.makedirs(a.outdir, exist_ok=True)

    def sortname(k):
        return names.get(k, "")

    ph = os.path.join(a.outdir, "misa_home.csv")
    with open(ph, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["key", "name", "type", "samples", "last_ts", "last_ms", "med_ms", "items", "classes"])
        for k, r in sorted(homes.items(), key=lambda x: x[1]["last_ms"], reverse=True):
            ms = sorted(r.get("_ms", []))
            med = ms[len(ms) // 2] if ms else ""
            w.writerow([k, sortname(k), r["type"], r["homes"], r["last_ts"], r["last_ms"], med,
                        r["items"], r["classes"]])

    # 按批次聚合（批次间隔 >60s 视为新的一次搜索），每批都保留，避免缓存批次盖掉真实耗时
    batches = sorted({e["batch"] for e in events})
    ps = os.path.join(a.outdir, "misa_search.csv")
    all_rows = []
    for b in batches:
        rows = {}
        for e in events:
            if e["batch"] != b:
                continue
            r = rows.setdefault(e["key"], dict(key=e["key"], wd="", status="", hits=0, ms=0,
                                               category="", error="", api="", ts=""))
            if e["kind"] == "ok":
                if r["hits"] > 0 and e["hits"] == 0 and e["status"].startswith("缓存"):
                    continue
                r.update(status=e["status"], hits=e["hits"], ms=e["ms"], ts=e["ts"])
            elif e["kind"] == "fail":
                r.update(status="失败", hits=0, ms=e["ms"], category=e["category"], ts=e["ts"])
            else:
                r.update(error=e["error"], api=e["api"], wd=e["wd"])
        for r in rows.values():
            all_rows.append(dict(r, batch=b))
        realn = sum(1 for r in rows.values() if r["status"] == "成功" and r["ms"] > 0)
        failn = sum(1 for r in rows.values() if r["status"] == "失败")
        print("\n== 第 %d 批搜索 ==  参与 %d 源 | 真请求有结果 %d | 失败 %d | 空结果 %d" % (
            b + 1, len(rows), realn, failn,
            sum(1 for r in rows.values() if r["status"].startswith("缓存") or r["status"] == "空结果")))
        for cat, n in sorted({c: sum(1 for r in rows.values() if r["category"] == c) for c in
                              {r["category"] for r in rows.values() if r["category"]}}.items(), key=lambda x: -x[1]):
            print("    失败分类 %-14s %3d  %s" % (cat, n, CAT_MEAN.get(cat, "")))
        top = [r for r in rows.values() if r["hits"] > 0]
        if top:
            print("    命中：" + "、".join("%s(%d条/%dms)" % (names.get(r["key"]) or r["key"], r["hits"], r["ms"])
                                       for r in sorted(top, key=lambda x: -x["hits"])[:5]))

    with open(ps, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["batch", "key", "name", "wd", "status", "hits", "ms", "category", "cat_meaning", "api", "error", "ts"])
        for r in sorted(all_rows, key=lambda x: (x["batch"], -x["hits"], x["ms"])):
            w.writerow([r["batch"], r["key"], sortname(r["key"]), r["wd"], r["status"], r["hits"],
                        r["ms"], r["category"], CAT_MEAN.get(r["category"], ""), r["api"], r["error"], r["ts"]])

    pp = os.path.join(a.outdir, "misa_play.csv")
    with open(pp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "site", "name", "flag", "title", "resolve_ms", "initialize_ms",
                    "start_s", "status", "verdict", "relay", "error"])
        for p in plays:
            start = round(p["init_ms"] / 1000, 2) if p["init_ms"] is not None else ""
            w.writerow([p["ts_open"] or p["ts_open"], p["site"], sortname(p["site"]), p["flag"],
                        p["title"], p["resolve_ms"], p["init_ms"], start,
                        p["status"] or "未完成", play_verdict(p["status"] or "未完成", p["init_ms"]),
                        p["relay"], p["error"]])

    print("\n== 播放实测 ==")
    if not plays:
        print("  该时间段内没有播放记录（说明没有人实际点播放）")
    for p in plays:
        print("  %s site=%s %s resolve=%sms initialize=%sms → %s %s" % (
            p["ts_open"] or "-", p["site"], p["title"][:22], p["resolve_ms"], p["init_ms"],
            play_verdict(p["status"] or "未完成", p["init_ms"]), p["error"][:60]))

    print("\n== 首页加载 ==")
    print("  有 home 记录的源 %d 个（没记录的源=本轮没被拉取，不代表坏）" % len(homes))
    for k, r in sorted(homes.items(), key=lambda x: -x[1]["last_ms"])[:5]:
        print("    最慢 %-28s %6dms items=%d" % ((names.get(k) or k)[:26], r["last_ms"], r["items"]))

    print("\n输出：%s\n      %s\n      %s" % (ph, ps, pp))


if __name__ == "__main__":
    main()

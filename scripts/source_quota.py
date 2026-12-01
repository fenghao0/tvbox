# -*- coding: utf-8 -*-
"""跟踪规模限额：控制来源与源数不超过合理上限，触发式扩展。

设计原则：
  1. **上限**：来源配置数、聚合源数各有硬上限，超过就不再新增
  2. **触发式**：只有当「可用源」掉到阈值以下，才允许扩大
  3. **按需扩**：扩的时候优先补高贡献仓库，而不是无脑加

为什么需要：
  242 个源一轮验活要 60~90 秒，再加双网络对照和播放检测，
  规模失控会让整条链路变慢、误判变多。宁可少而精。

用法：
  python source_quota.py              # 查看当前配额状态与是否允许扩大
  python source_quota.py --check      # 仅返回是否允许（退出码 0=允许）
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
CMSTV = os.path.join(ROOT, "cmstv.json")
STATUS = os.path.join(ROOT, "config", "status.json")
QUOTA_FILE = os.path.join(ROOT, "manifests", "quota.json")

# ── 配额设置 ──────────────────────────────────────────────────────────
# 来源配置文件上限：超过就不再新增来源
MAX_SOURCE_FILES = 60

# 聚合源上限：超过就不再纳入新源
MAX_AGGREGATED_SITES = 300

# 触发扩大的门槛：可用源少于这个数才允许扩
# 当前可用 123（占 182 的 68%），留出余量后取 110
EXPAND_THRESHOLD_OK = 110

# 每次最多新增多少来源
EXPAND_BATCH = 5


def load(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def current_state():
    m = load(MANIFEST, {}) or {}
    cm = load(CMSTV, {}) or {}
    st = load(STATUS, {}) or {}
    return {
        "source_files": len(m.get("sources") or []),
        "aggregated": int(cm.get("count") or 0),
        "ok": int(st.get("ok") or 0),
        "total": int(st.get("total") or 0),
    }


def evaluate(state=None):
    """返回 (允许扩大?, 原因, 状态字典)。"""
    s = state or current_state()
    reasons = []
    allowed = True

    if s["source_files"] >= MAX_SOURCE_FILES:
        allowed = False
        reasons.append("来源文件已达上限 %d/%d" % (s["source_files"], MAX_SOURCE_FILES))
    if s["aggregated"] >= MAX_AGGREGATED_SITES:
        allowed = False
        reasons.append("聚合源已达上限 %d/%d" % (s["aggregated"], MAX_AGGREGATED_SITES))
    if s["ok"] > 0 and s["ok"] >= EXPAND_THRESHOLD_OK:
        allowed = False
        reasons.append("可用源 %d 仍高于触发线 %d，暂不扩大" % (s["ok"], EXPAND_THRESHOLD_OK))

    if allowed and not reasons:
        reasons.append("满足扩大条件：可用源 %d < 触发线 %d，且未达上限" % (
            s["ok"], EXPAND_THRESHOLD_OK))

    return allowed, "；".join(reasons) or "允许扩大", s


def main():
    only_check = "--check" in sys.argv
    allowed, reason, s = evaluate()

    if only_check:
        print("[配额] %s" % reason)
        return 0 if allowed else 1

    print("=" * 56)
    print("跟踪规模配额")
    print("=" * 56)
    print("  来源配置文件 : %d / %d" % (s["source_files"], MAX_SOURCE_FILES))
    print("  聚合源       : %d / %d" % (s["aggregated"], MAX_AGGREGATED_SITES))
    print("  可用源       : %d / %d" % (s["ok"], s["total"]))
    print("  扩大触发线   : 可用源 < %d" % EXPAND_THRESHOLD_OK)
    print()
    print("  扩大状态: %s" % ("✅ 允许" if allowed else "⛔ 暂停"))
    print("  原因: %s" % reason)

    # 写入配额状态，供其它脚本读取
    payload = {
        "limits": {
            "max_source_files": MAX_SOURCE_FILES,
            "max_aggregated_sites": MAX_AGGREGATED_SITES,
            "expand_threshold_ok": EXPAND_THRESHOLD_OK,
            "expand_batch": EXPAND_BATCH,
        },
        "current": s,
        "expand_allowed": allowed,
        "reason": reason,
        "checked_at": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
    }
    os.makedirs(os.path.dirname(QUOTA_FILE), exist_ok=True)
    with open(QUOTA_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print()
    print("[输出] %s" % QUOTA_FILE)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Офлайн: тихий журнал «дзеркальний рівень» — злам сильним днем, повернення, ліміт, стоп/ціль."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office_td import shadow_mirror as M
# replay: LONG, зона 100–102 (near=102, far=100), ціль 110
rec = {"side": 1, "day_ts": 0.0, "near": 102.0, "far": 100.0, "tgt": 110.0}
t = [86400 + 3600 * i - 3600 * 20 for i in range(60)]
h = [105.0] * 60; l = [103.5] * 60; c = [104.0] * 60
for i in range(20): h[i], l[i], c[i] = 104.0, 103.0, 103.5            # до дня зламу: ATR ≈ 1
k = 25; l[k] = 101.8; h[k] = 103.0; c[k] = 102.5                       # повернення до 102
for j in range(k + 1, 60): h[j], l[j], c[j] = 104.0, 102.5, 103.5
h[40] = 110.5                                                          # ціль
x = M.replay(rec, t, h, l, c)
assert x["status"] == "TP" and abs(x["entry"] - 102.0) < 1e-9 and x["sl"] < 100.0 and x["r"] > 1, x
l2 = list(l); l2[30] = 99.0
assert M.replay(rec, t, h, l2, c)["status"] == "SL"
h3 = list(h); h3[22] = 111.0
assert M.replay(rec, t, h3, l, c)["status"] == "GONE"
assert M.replay(rec, t[:24], h[:24], l[:24], c[:24])["status"] == "WAIT"
# breaks: 60 днів над 110–120, далі коридор 90–100; останній день сильний і закрився вище 100 → LONG від 100, ціль 110
days = []
for i in range(200):
    hi, lo, c = ((120.0 if i % 6 == 0 else 116.0), 110.0, 114.0) if i < 60 else ((100.0 if i % 5 == 0 else 98.0), (90.0 if i % 7 == 0 else 92.0), 95.0)
    days.append({"t": 86400.0 * i, "o": c, "h": hi, "l": lo, "c": c})
weak = days + [{"t": 86400.0 * 200, "o": 96.0, "h": 104.5, "l": 95.0, "c": 104.0}]
assert M.breaks(weak) == [], "звичайний день — без запису"
days.append({"t": 86400.0 * 200, "o": 96.0, "h": 112.0, "l": 95.0, "c": 104.0})
bk = M.breaks(days)
assert len(bk) == 1 and bk[0]["side"] == 1 and bk[0]["near"] == 100.0 and bk[0]["tgt"] == 110.0, bk
print("OK test_shadow_mirror")

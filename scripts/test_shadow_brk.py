"""Тихий журнал «пробійний бар з довгого боковика» (офлайн): умова = як у перевірці all_lab v68 (журнал GY), запис, закриття, Звірка."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from office_td import shadow_brk as m
from office_bridge import _fetchall
D = 86400; T0 = 1780000000 // D * D
def bars(c, h=None, l=None):
    c = np.array(c, float); n = len(c)
    return {"t": T0 + D * np.arange(n), "h": np.array(h, float) if h is not None else c * 1.01, "l": np.array(l, float) if l is not None else c * 0.99, "c": c}
flat = [10.0 + 0.5 * np.sin(i / 3) for i in range(70)]                     # боковик 9,4–10,6 (×1,13)
# 1) SHORT: велика свічка закрилась нижче боковика
c = flat + [8.6]; h = [x * 1.01 for x in flat] + [9.9]; l = [x * 0.99 for x in flat] + [8.5]
cd = m.candidate(bars(c, h, l)); assert set(cd) == {"BRK_S"}, cd
s = cd["BRK_S"]; assert abs(s["entry"] - 8.6) < 1e-9 and abs(s["sl"] - 9.9 * 1.005) < 1e-9 and abs(s["tp"] - (8.6 - 3 * (9.9 * 1.005 - 8.6))) < 1e-9, s
# 2) LONG: велика свічка закрилась вище боковика; стоп під верхом боковика
c2 = flat + [11.6]; h2 = [x * 1.01 for x in flat] + [11.7]; l2 = [x * 0.99 for x in flat] + [10.3]
cd2 = m.candidate(bars(c2, h2, l2)); assert set(cd2) == {"BRK_L"}, cd2
bhi = max(h2[-61:-1]); L = cd2["BRK_L"]; assert abs(L["sl"] - bhi * 0.995) < 1e-9 and abs(L["tp"] - (11.6 + 10 * (11.6 - bhi * 0.995))) < 1e-9, L
# 3) не пробій: маленька свічка за межею / широкий «боковик» / мало днів
assert m.candidate(bars(flat + [10.75], [x * 1.01 for x in flat] + [10.8], [x * 0.99 for x in flat] + [10.65])) == {}
wide = [10.0 + 4 * np.sin(i / 3) for i in range(70)]; assert m.candidate(bars(wide + [2.0], [x * 1.01 for x in wide] + [6.5], [x * 0.99 for x in wide] + [1.9])) == {}
assert m.candidate(bars(flat[:50] + [8.6])) == {}
# 4) паритет з лабораторією (v68): та сама умова на випадкових рядах
rg = np.random.default_rng(7); hits = 0
for k in range(200):
    n = 140; cc = 10 * np.exp(np.cumsum(rg.normal(0, 0.01, n))); cc[-1] *= rg.choice([0.85, 1.0, 1.15]); hh = cc * (1 + abs(rg.normal(0, 0.01, n))); ll = cc * (1 - abs(rg.normal(0, 0.01, n)))
    hh[-1] = max(hh[-1], cc[-1], cc[-2]); ll[-1] = min(ll[-1], cc[-1], cc[-2])
    j = n - 1; rng = hh - ll; bh = hh[j - 60:j].max(); bl = ll[j - 60:j].min(); ar5 = rng[j - 5:j].mean()
    lab = set()
    if bh / bl <= 1.6 and rng[j] >= 2 * ar5:
        if cc[j] < bl and (hh[j] * 1.005 - cc[j]) / cc[j] <= 0.5: lab.add("BRK_S")
        if cc[j] > bh and (cc[j] - bh * 0.995) / cc[j] <= 0.5: lab.add("BRK_L")
    got = set(m.candidate(bars(cc, hh, ll))); assert got == lab, (k, got, lab); hits += bool(lab)
assert hits > 5, hits
# 5) прохід: запис, без дубля 5 днів, закриття стопом / ціллю
db = os.path.join(tempfile.mkdtemp(), "t.db"); st = {"AAAUSDT": bars(c, h, l), "BBBUSDT": bars(c2, h2, l2)}
kl = lambda s: st.get(s)
assert m.run(db, T0 + 72 * D, kl, ("AAAUSDT", "BBBUSDT", "CCCUSDT")) == 2
rows = {r[0]: r[1:] for r in _fetchall(db, "SELECT kind, symbol, direction, status FROM sw_shadow", ())}
assert rows == {"BRK_S": ("AAAUSDT", "SHORT", "OPEN"), "BRK_L": ("BBBUSDT", "LONG", "OPEN")}, rows
assert m.run(db, T0 + 72 * D, kl, ("AAAUSDT", "BBBUSDT")) == 0                       # той самий день — без дубля
tp = s["tp"]; st["AAAUSDT"] = bars(c + [8.0, 7.0, 6.0], h + [8.7, 8.0, 7.0], l + [7.5, 6.5, tp - 0.01])     # ціль 3R
st["BBBUSDT"] = bars(c2 + [10.0], h2 + [11.0], l2 + [bhi * 0.99])                                          # стоп
m.run(db, T0 + 75 * D, kl, ("AAAUSDT", "BBBUSDT"))
res = {r[0]: (r[1], round(float(r[2]), 2)) for r in _fetchall(db, "SELECT kind, status, r FROM sw_shadow", ())}
assert res["BRK_S"][0] == "TP" and 2.9 < res["BRK_S"][1] <= 3.0 and res["BRK_L"][0] == "SL" and res["BRK_L"][1] < -1, res
os.environ["BRK_SHADOW"] = "0"; assert m.cycle(db, T0 + 80 * D + 3600) is False; os.environ.pop("BRK_SHADOW")
assert m.cycle(db, T0 + 80 * D + 300) is False                                     # перші 10 хв доби чекаємо
print("ok shadow brk")
# Звірка: два рядки «ТИХИЙ ЗАПИС», денний графік
from office_br import store
import office_lev as lv
db2 = os.path.join(tempfile.mkdtemp(), "z.db"); store.init(db2); m.run(db2, T0 + 72 * D, lambda s: {"AAAUSDT": bars(c, h, l), "BBBUSDT": bars(c2, h2, l2)}.get(s), ("AAAUSDT", "BBBUSDT"))
z = lv.zvirka(db2, prices={"AAAUSDT": 8.0, "BBBUSDT": 12.0}, now=T0 + 73 * D); mm = [x for x in z["muted"] if "пробійний бар" in x["name"]]
assert len(mm) == 2 and all(x["strat"] == "ТИХИЙ ЗАПИС" for x in mm) and all(x["items"][0]["g"]["tf"] == "1d" for x in mm) and all(x["open_usd"] > 0 for x in mm), mm
print("ok Звірка brk")

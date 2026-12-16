"""Тихий журнал «SHORT після мегазлету» (офлайн): умова входу, дві угоди A/C, закриття стопом/ціллю/за часом, одна подія на 40 днів."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from office_td import shadow_mega as m
from office_bridge import _fetchall
D = 86400; T0 = 1790000000 // D * D
def bars(c, h=None, l=None, qv=1e7):
    c = np.array(c, float); n = len(c)
    return {"t": T0 + D * np.arange(n), "h": np.array(h, float) if h is not None else c * 1.02, "l": np.array(l, float) if l is not None else c * 0.98, "c": c, "qv": np.full(n, qv)}
base = [1.0] * 30 + [1.5, 3.0, 6.0, 8.0, 10.0, 9.0, 9.5, 9.0, 8.8, 8.6, 8.5]      # старт ×6 на 32-му дні (індекс 32), через 8 днів ціна 8,5 ≈ 0,83 від піку 10,2
b = bars(base); cd = m.candidate(b); assert cd and abs(cd["entry"] - 8.5) < 1e-9 and abs(cd["peak"] - 10.2) < 1e-9 and cd["mult"] >= 5, cd
assert m.candidate(bars(base[:-1])) is None                                    # 7 днів від старту — ще рано
assert m.candidate(bars(base[:-1] + [9.8])) is None                            # 96% від піку — не відкат
assert m.candidate(bars(base, qv=1e6)) is None                                 # малий обіг
db = os.path.join(tempfile.mkdtemp(), "t.db"); state = {"c": list(base)}
tick = lambda: [{"symbol": "AAAUSDT", "quoteVolume": "9e6"}, {"symbol": "BBBUSDT", "quoteVolume": "1e5"}]
kl = lambda s: bars(state["c"]) if s == "AAAUSDT" else (_ for _ in ()).throw(AssertionError("малий обіг не качаємо"))
assert m.run(db, T0 + 41 * D, tick, kl) == 1
rows = _fetchall(db, "SELECT kind, entry, sl, tp, status FROM sw_shadow ORDER BY kind", ())
assert [r[0] for r in rows] == ["MEGA_A", "MEGA_C"] and abs(rows[0][2] - 10.71) < 1e-6 and abs(rows[0][3] - 5.1) < 1e-9 and abs(rows[1][2] - 12.75) < 1e-9 and abs(rows[1][3] - 4.25) < 1e-9, rows
state["c"] = list(base) + [8.0, 7.0, 6.0, 5.0]                                  # падіння: l=4,9 ≤ 5,1 → A у цілі; C (4,25) ще ні
assert m.run(db, T0 + 45 * D, tick, kl) == 0                                    # без дубля протягом 40 днів
st = dict((r[0], (r[1], r[2])) for r in _fetchall(db, "SELECT kind, status, r FROM sw_shadow", ()))
assert st["MEGA_A"][0] == "TP" and st["MEGA_A"][1] > 1.5 and st["MEGA_C"][0] == "OPEN", st
state["c"] = list(base) + [8.0, 7.0, 6.0, 5.0, 13.0]                            # виліт угору → C у стопі
m.run(db, T0 + 46 * D, tick, kl)
st = dict((r[0], (r[1], r[2])) for r in _fetchall(db, "SELECT kind, status, r FROM sw_shadow", ()))
assert st["MEGA_C"][0] == "SL" and st["MEGA_C"][1] < -1, st
os.environ["MEGA_SHADOW"] = "0"; assert m.cycle(db, T0 + 50 * D + 3600) is False; os.environ.pop("MEGA_SHADOW")
assert m.cycle(db, T0 + 50 * D + 300) is False                                  # перші 10 хв доби чекаємо
print("ok shadow mega")
# Звірка: окремий рядок «ТИХИЙ ЗАПИС», денний графік
from office_br import store
import office_lev as lv
db2 = os.path.join(tempfile.mkdtemp(), "z.db"); store.init(db2); m.run(db2, T0 + 41 * D, tick, lambda s: bars(base))
z = lv.zvirka(db2, prices={"AAAUSDT": 8.0}, now=T0 + 42 * D); mm = [x for x in z["muted"] if x["name"].startswith("SHORT після мегазлету")]
assert len(mm) == 2 and all(x["strat"] == "ТИХИЙ ЗАПИС" for x in mm) and mm[0]["items"][0]["g"]["tf"] == "1d" and mm[0]["open_usd"] > 0, mm
print("ok Звірка mega")
# перезапуск: денний прохід не повторюється (позначка в базі)
m._DONE_DAY = 0.0; m._LAST_TRY = 0.0
from office_bridge import _execute
_execute(db2, "CREATE TABLE IF NOT EXISTS mega_shadow_run (day DOUBLE PRECISION PRIMARY KEY)", ())
d0 = float((T0 + 60 * D) // D * D); _execute(db2, "INSERT INTO mega_shadow_run(day) VALUES (?)", (d0,))
assert m.cycle(db2, T0 + 60 * D + 3600) is False and m._DONE_DAY == d0
print("ok mega restart")

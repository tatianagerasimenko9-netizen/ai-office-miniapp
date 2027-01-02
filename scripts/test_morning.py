"""☀️ Ранковий огляд (11.12.2026): офлайн на штучних свічках."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None); os.environ["RULES_V2"] = "1"
import office_marks as mk, office_morning as om
day = int(time.time() // 86400)
mk._TREND.update({"day": day, "v": {"c20": -0.18, "rally": False, "rsi": 50.0, "flat": False}}); mk._STEPS.update({"day": day, "v": ""})
mk._ALT.update({"day": day, "v": 0.05}); mk._ETH.update({"day": day, "v": False})
def fx(sym, tf, n, closed_only=True):
    base = 90000.0 if sym == "BTCUSDT" else 3000.0
    return [{"close": base * (1 + 0.002 * i), "high": base * (1 + 0.002 * i) * 1.01, "low": base * (1 + 0.002 * i) * 0.99} for i in range(n)]
t = om.build(fetch=fx); print(t)
assert "РАНКОВИЙ ОГЛЯД" in t and "BTC" in t and "ETH" in t and "тренд угору" in t
assert "ПЛАН НА СЬОГОДНІ" in t and "стоп-ордер на купівлю" in t and "📈 LONG" in t and "🛑 Стоп" in t and "✅ Тейк" in t and "Не входити від рівнів" in t
pl = om.day_plan("BTC", {}, 100.0, [{"high": 101.0, "low": 99.0, "close": 100.0} for i in range(30)], False)
assert pl and "SHORT" in pl[1] and "продаж" in pl[2] and "98,80" in pl[2], pl
rowsA = [{"high": 11.0, "low": 9.0, "close": 9.5} for i in range(30)]
ap = om.alt_plan(lambda *a, **k: rowsA, False, ["AAUSDT", "BBUSDT"], n=1)
assert ap and "AA" in ap[1] and "мінімуму" in ap[1] and "9,00" in ap[2], ap
assert "SHORT уже запізнілі" in t and "LONG по альтах не надсилаємо" in t and "не прогноз" in t
assert om.build(fetch=lambda *a, **k: []) is None
s = om.coin_state(fx("BTCUSDT", "1d", 260)); assert s["dn"] and s["trend"] == "up"
print("OK morning")
# --- сетапи ПРЯМОКУТНИК / ГЛИБОКИЙ ПРОКОЛ
import numpy as np
from datetime import datetime, timezone
def mk_rows(c, h, l):
    return [{"ts": datetime.fromtimestamp(1.7e9 + 86400 * i, timezone.utc).isoformat(), "close": float(c[i]), "high": float(h[i]), "low": float(l[i])} for i in range(len(c))]
n = 200; cb = np.array([110 + 9.5 * np.sin(i / 6.0) for i in range(n)]); cb[-1] = 118.5
cd = np.array([100 + 3 * np.sin(i / 5.0) for i in range(n)]); cd[-1] = cd[-61:-1].min() - 1.0 + 1.4   # трохи вище 60-денного дна
R = {"AAUSDT": mk_rows(cb, cb + 0.6, cb - 0.6), "BBUSDT": mk_rows(cd, cd + 1.0, cd - 1.0)}
fs = lambda sym, tf, k, closed_only=True: R.get(sym, [])[-k:]
st = om.setups(fs, ["AAUSDT", "BBUSDT"])
assert st["box"] and st["box"][0]["sym"] == "AAUSDT", st
assert st["deep"] and st["deep"][0]["sym"] == "BBUSDT", st
ln = "\n".join(om._setup_lines(st)); print(ln)
assert "ПРЯМОКУТНИК формується" in ln and "Денне закриття вище" in ln and "Біля 60-денного дна" in ln
print("OK setups")

# 02.01.2027: перший запит по альтах порожній (пауза Binance) — повтор
calls = {"n": 0}
def flaky(sym, tf, n, closed_only=True):
    calls["n"] += 1
    return {} if calls["n"] <= 2 else rowsA
ap2 = om.alt_plan(flaky, False, ["AAUSDT", "BBUSDT"], n=1, retry_s=0.01)
assert ap2 and "AA" in ap2[1], ap2
print("OK alt retry")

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
assert "SHORT уже запізнілі" in t and "LONG по альтах не надсилаємо" in t and "не прогноз" in t
assert om.build(fetch=lambda *a, **k: []) is None
s = om.coin_state(fx("BTCUSDT", "1d", 260)); assert s["dn"] and s["trend"] == "up"
print("OK morning")

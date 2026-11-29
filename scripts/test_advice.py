"""Живий аналітик: «зафіксуйте половину», коли біткоїн дійшов до свого рівня. Офлайн."""
import asyncio, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["OFFICE_DB_PATH"] = db = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ.pop("DATABASE_URL", None)
import office_advice as adv, office_day_levels as ol
from office_bridge import _execute
from office_br import store
from datetime import datetime, timezone

store.init(db)
# денна історія BTC: 100 днів біля 60 000 зі стелею 62 000 (торкались багато разів)
D0 = 1790000000 // 86400 * 86400; days = []
for i in range(100):
    hi = 62000 if i % 7 == 3 else 61000; days.append({"ts": datetime.fromtimestamp(D0 + i * 86400, timezone.utc).isoformat(), "open": 60000, "high": hi, "low": 59000, "close": 60500})
lv = [z for z in ol.find_levels([{"t": D0 + i * 86400, "h": d["high"], "l": d["low"], "c": d["close"]} for i, d in enumerate(days)]) if z["touch"] >= 10 or z["w"] >= 3]
top = max(lv, key=lambda z: z["lo"]); print("стеля", top["lo"], top["hi"], top["touch"])
now = D0 + 100 * 86400 + 5 * 3600 + 120; hk = int(now // 3600) * 3600
def iso(t): return datetime.fromtimestamp(t, timezone.utc).isoformat()
b = top["lo"]; H1 = [{"ts": iso(hk - 3600 * (5 - i)), "open": b - 500, "high": b - 300, "low": b - 600, "close": b - 400} for i in range(5)]; H1[-1].update(high=b + 20, close=b - 100)
PX = {"ADAUSDT": 0.1422, "SOLUSDT": 70.48, "LTCUSDT": 42.85, "XLMUSDT": 0.120, "ETHUSDT": 1600.0}
def fetch(sym, tf, n, closed_only=False):
    if sym == "BTCUSDT": return days if tf == "1d" else H1
    return [{"ts": iso(now - 60), "open": PX[sym], "high": PX[sym], "low": PX[sym], "close": PX[sym]}]
def sig(sid, sym, d, e, sl):
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (sid, 1, sym, d, e, now, now, now, e, sl, "[]", "{}", now - 3600, "SENT"))
    _execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (sid, "ENTRY", now - 3500, e, now - 3500))
sig("TD|ADAUSDT|LONG|1", "ADAUSDT", "LONG", 0.1406, 0.13972)        # +$18 → у списку
sig("TD|SOLUSDT|LONG|1", "SOLUSDT", "LONG", 69.62, 69.0)            # +$14 → у списку
sig("TD|LTCUSDT|SHORT|1", "LTCUSDT", "SHORT", 43.28, 43.74)         # шорт: стеля йому не «попереду» → не згадуємо
sig("SW|XLMUSDT|LONG|1", "XLMUSDT", "LONG", 0.118, 0.110)           # СВІНГ +$2,5 (< $10) → тримати, не згадуємо
sig("TD|ETHUSDT|LONG|1", "ETHUSDT", "LONG", 1615.2, 1600.8)         # ІНТРАДЕЙ у мінусі → не згадуємо
key = adv.step(db, fetch, now); assert key and key.startswith("FIX|"), key
r = adv.recent(db, now); assert len(r) == 1; t = r[0]["text"]; print(t)
assert t.splitlines()[0] == "⚠️ Зафіксуйте половину:" and "• ADA LONG — зараз +$18\n• SOL LONG — зараз +$14" in t and "LTC" not in t and "XLM" not in t and "ETH" not in t and "стелі" in t and "<" not in t
adv._LAST_HOUR = 0; assert adv.step(db, fetch, now) is None                              # та сама подія вдруге не записується
sent = []
async def send(text, **kw): sent.append(text); return 77
assert asyncio.run(adv.deliver(db, send, now)) == 0                                       # Telegram типово вимкнено
os.environ["ADVICE_TG"] = "1"; assert asyncio.run(adv.deliver(db, send, now)) == 1 and sent[0] == t and asyncio.run(adv.deliver(db, send, now)) == 0
print("ok advice")

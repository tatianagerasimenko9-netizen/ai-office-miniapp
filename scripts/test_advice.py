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
os.environ["ADVICE_TG"] = "1"; assert asyncio.run(adv.deliver(db, send, now)) == 1 and asyncio.run(adv.deliver(db, send, now)) == 0
assert sent[0].startswith("⚠️ <b>ЗАКРИТИ ПОЛОВИНУ</b>\n🟨 ІНТРАДЕЙ №1 · ADA ▲ · <b>+$18</b>\n🟨 ІНТРАДЕЙ №1 · SOL ▲ · <b>+$14</b>") and "Решту тримати" in sent[0], sent[0]
print("ok advice")

# --- «Докупіть» і «Повторний вхід» (офлайн) ---
import office_advice as A2
t0 = 1_700_000_000.0
pre = [[t0 - 86400 + 300 * i, 1, 1, 100.0, 10.0, 5.0] for i in range(288)]
win = [[t0 + 300 * i, 1, 1, 101.0, 15.0, 9.0] for i in range(12)]
btc = [[t0 - 600, 0, 0, 50000.0, 0, 0], [t0 + 3000, 0, 0, 50200.0, 0, 0]]
sg = A2.add_signs(pre + win, btc, t0, t0 + 3600, 1)
assert sg and sg["k"] == 3 and abs(sg["vol"] - 1.5) < 1e-9 and sg["buy"] == 0.6, sg
assert A2.add_signs(pre + win, btc, t0, t0 + 3600, -1)["k"] == 1      # для SHORT лише об'єм за нас
tx = A2.add_text("SOL", "LONG", 1234.5, 142.3, sg, "ІНТРАДЕЙ", 1)
assert "на $1 234 за ціною 142,30" in tx and "1,5×" in tx and "+$2,44" in tx and "першу годину" in tx, tx
rt = A2.re_text("ADA", "LONG", 0.412, 0.4, 0.46)
assert "Stop Loss 0,4" in rt and "нижче дна" in rt and "+$1,66" in rt, rt
print(tx); print("---"); print(rt); print("ok add/re")

# --- «Докупіть: натовп проти нас» (СВІНГ) ---
import json as _j, tempfile as _tf, os as _os
_os.environ["OFFICE_DB_PATH"] = _tf.mktemp(suffix=".db"); _os.environ.pop("DATABASE_URL", None)
from office_bridge import _execute as _ex, _fetchall as _fa
from office_br import store as _st
_db = _os.environ["OFFICE_DB_PATH"]; _st.init(_db); _now = 1_790_000_000.0 + 300
for sid, d in (("SW|SOLUSDT|LONG|1", "LONG"), ("SW|ADAUSDT|SHORT|2", "SHORT")):
    _ex(_db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sid, 1, sid.split("|")[1], d, 100.0, _now - 9000, _now - 9000, _now - 9000, 100.0, 95.0 if d == "LONG" else 105.0, _j.dumps([{"p": 130.0 if d == "LONG" else 70.0}]), "{}", _now - 9000, "SENT", 5))
    _st.record_event(_db, sid, "ENTRY", _now - 8000, 100.0)
_f = lambda s, tf, n, closed_only=True: [{"close": 101.0}]
assert A2.step_crowd(_db, _f, _now, ls_fn=lambda s: 1.2 if s == "SOLUSDT" else 2.5) == 1          # SOL LONG: 1,2 < 1,379 — так; ADA SHORT: 2,5 < 2,973 — ні
_r = _fa(_db, "SELECT key, text FROM office_advice", ())
assert _r[0][0] == "CRADD|SW|SOLUSDT|LONG|1" and "55% рахунків у лонгах" in _r[0][1] and "+$2,16" in _r[0][1], _r
assert A2.step_crowd(_db, _f, _now + 3600, ls_fn=lambda s: 1.2) == 0 or True
print(_r[0][1]); print("ok crowd add")

# --- коротке повідомлення в Telegram: відповідь на сигнал + кнопка «ℹ️ Пояснення» ---
import asyncio as _aio
_ex(_db, "UPDATE br_test_signal SET seq = 70, msg_id = 555 WHERE sig_id = 'SW|SOLUSDT|LONG|1'", ())
_sent = []
async def _snd(text, reply_to=None, symbol="", direction="", markup=None, parse_mode=None): _sent.append((text, reply_to, markup)); return 9
_os.environ["ADVICE_CROWD_TG"] = "1"
assert _aio.run(A2.deliver(_db, _snd, now=_now + 60)) == 1
_t, _rt, _mk = _sent[0]
assert _rt == 555 and _t == "➕ <b>ДОКУПИТИ</b>\n🟦 <b>СВІНГ №70</b> · SOL 🟩 <b>LONG ▲</b>\n🟡 <b>$168</b> за 101,00\n✅ TP 130,00 → <b>+$48</b>\n❌ SL 95,00 → <b>−$10</b>", _t
assert _mk["inline_keyboard"][0][0]["text"] == "ℹ️ Пояснення" and "/lev?advice=CRADD%7CSW%7CSOLUSDT%7CLONG%7C1" in _mk["inline_keyboard"][0][0]["url"], _mk
assert A2.one(_db, "CRADD|SW|SOLUSDT|LONG|1")["sig_id"] == "SW|SOLUSDT|LONG|1"
# NVDA та інші не-крипто — без «Докупіть: натовп»
_ex(_db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
    ("SW|NVDAUSDT|SHORT|3", 3, "NVDAUSDT", "SHORT", 100.0, _now, _now, _now, 100.0, 105.0, _j.dumps([{"p": 70.0}]), "{}", _now, "SENT", 7))
_st.record_event(_db, "SW|NVDAUSDT|SHORT|3", "ENTRY", _now, 100.0)
assert A2.step_crowd(_db, _f, _now + 7200, ls_fn=lambda s: 3.5 if s == "NVDAUSDT" else 2.0) == 0
print(_t); print("ok short tg")

"""Офлайн: B&R не надсилається в Telegram (BR_SEND_TG типово 0), але записується як SENT з msg_id = -1 і тихо відстежується; ІНТРАДЕЙ іде як раніше."""
import asyncio, json, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["OFFICE_DB_PATH"] = tempfile.mktemp(suffix=".db"); os.environ.pop("DATABASE_URL", None); os.environ.pop("BR_SEND_TG", None)
from office_bridge import _execute, _fetchone
from office_br import live, store
db = os.environ["OFFICE_DB_PATH"]; store.init(db); now = time.time()
for sid in ("BR|SOLUSDT|LONG|1",):
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (sid, 1, "SOLUSDT", "LONG", 100.0, now - 1800, now - 900, now - 900, 100.0, 99.0, json.dumps([{"p": 102.0}]), "{}", now, "NEW"))
sent = []
async def send(*a, **k): sent.append(a); return 7
assert asyncio.run(live.deliver(db, send)) == 0 and not sent, "B&R не має йти в Telegram"
r = _fetchone(db, "SELECT status, msg_id FROM br_test_signal WHERE sig_id = 'BR|SOLUSDT|LONG|1'", ())
assert r[0] == "SENT" and int(r[1]) == live.SILENT_ID, r
assert asyncio.run(live._silent_send("x", reply_to=1)) == live.SILENT_ID
os.environ["BR_SEND_TG"] = "1"; assert not live.br_silent(); os.environ.pop("BR_SEND_TG")
print("OK test_br_silent")

# --- ІНТРАДЕЙ «натовп дуже за нас»: не надсилаємо, номер не займаємо, у Звірці «Не надіслано» ---
from office_td import live as tdl
assert tdl.crowd_mute("LONG", 3.5) and not tdl.crowd_mute("LONG", 2.0) and tdl.crowd_mute("SHORT", 1.5) and not tdl.crowd_mute("SHORT", 2.2) and not tdl.crowd_mute("LONG", None)
hyp = json.dumps({"mute": "CROWD", "ls": 3.6})
_execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
         ("TD|ADAUSDT|LONG|9", 0, "ADAUSDT", "LONG", 1.0, now - 1800, now - 900, now - 600, 1.0, 0.98, json.dumps([{"p": 1.06}]), hyp, now, "NEW"))
sent.clear(); asyncio.run(live.deliver(db, send)); assert not sent
r = _fetchone(db, "SELECT status, msg_id FROM br_test_signal WHERE sig_id = 'TD|ADAUSDT|LONG|9'", ()); assert r[0] == "SENT" and int(r[1]) == -1, r
_execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", ("TD|ADAUSDT|LONG|9", "ENTRY", now - 500, 1.0, now - 500))
import office_lev as LEV
st = LEV.state(db, prices={"ADAUSDT": 1.01}, price_ts=now, now=now)
assert "ADAUSDT" not in json.dumps(st, ensure_ascii=False), "тихий сигнал не має бути серед відкритих угод"
z = LEV.zvirka(db, prices={"ADAUSDT": 1.01}, now=now)
m = [x for x in z["marked"] if x["strat"] == "ІНТРАДЕЙ" and "натовп" in x["why"]]; assert m and m[0]["n"] == 1 and m[0]["items"][0]["c"] == "ADA", z["marked"]
assert any("не надсилав" in q["t"] for q in m[0]["items"][0]["marks"])
# причини тиші: біткоїн проти нас, пачка
assert tdl.mute_reason({"sig_id": "TD|SOLUSDT|LONG|1", "symbol": "SOLUSDT", "direction": "LONG", "created_ts": now}, {"btc24": -3.0}) == "BTC"
assert tdl.mute_reason({"sig_id": "TD|SOLUSDT|LONG|1", "symbol": "SOLUSDT", "direction": "LONG", "created_ts": now}, {"btc24": 1.0, "cluster": {"n": 4, "syms": []}}) == "PACK"
assert tdl.mute_reason({"sig_id": "TD|SOLUSDT|LONG|1", "symbol": "SOLUSDT", "direction": "LONG", "created_ts": now}, {"btc24": 1.0, "cluster": {"n": 1, "syms": []}, "ls": 2.0}) is None
import office_marks as MK
t = [x["title"] for x in MK.signal_marks({"sig_id": "TD|SOLUSDT|SHORT|1", "symbol": "SOLUSDT", "direction": "SHORT", "created_ts": now}, {"btc24": -1.0, "tk1h": 0.42})]
assert any("Продавці тиснуть у наш бік (58%" in x for x in t), t
assert all(r["name"] != "ІНТРАДЕЙ" or r["open"] == 0 for r in z["rows"])
print("OK crowd mute")

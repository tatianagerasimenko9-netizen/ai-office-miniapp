"""RULES_V2 (рішення власниці 06.12.2026): СВІНГ ср–пт або пачка 10+, перевернутий не в пн, номер пачки; ІНТРАДЕЙ «кишеня» — тихо; ПРОБІЙ не ср–пт — тихо; картка без пояснень."""
import os, sys, tempfile, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None); os.environ["RULES_V2"] = "1"
from office_td import swing
from office_bridge import _fetchall
from office_br import card, store
from office_td.live import mute_reason
PER = 14400
def bar_on(wd):                                                   # бар, що закривається у вказаний день тижня (UTC)
    t = 1796000000 - 1796000000 % PER
    while time.gmtime(t + PER).tm_wday != wd: t += PER
    return float(t)
db = os.path.join(tempfile.mkdtemp(), "t.db"); store.init(db)
mon, wed = bar_on(0), bar_on(2); now_mon = mon + PER + 60
C = lambda sym, side, bo, flip=False: dict(sym=sym, side=side, keys=["rsi2"], bar_open=bo, close=100.0, atr=1.0, hot=False, flip=flip)
# крок 4 (18.12.2026): пачка 10+ у понеділок — тихий запис SW_PACKDAY, не надсилаємо; у середу пачка надсилається
assert swing._decide(db, [C(f"Q{i}USDT", -1, mon) for i in range(10)], now_mon, lambda: 1.0) == 0
assert len(_fetchall(db, "SELECT 1 FROM sw_shadow WHERE kind = 'SW_PACKDAY'", ())) == 10
assert not _fetchall(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE 'SW|Q%'", ())
os.environ["SW_MUTE_PACKDAY"] = "0"                # далі — стара поведінка (вмикач повернення)
cands = [C(f"S{i}USDT", -1, mon) for i in range(10)] + [C(f"L{i}USDT", 1, mon) for i in range(3)]
made = swing._decide(db, cands, now_mon, lambda: 1.0)
assert made == 10, made
rows = _fetchall(db, "SELECT sig_id, hyp_json FROM br_test_signal WHERE sig_id LIKE 'SW|%'", ())
assert len(rows) == 10 and all(json.loads(h)["pack"] == {"no": 1, "n": 10} for _, h in rows)
assert len(_fetchall(db, "SELECT 1 FROM sw_shadow WHERE kind = 'SW_DAY'", ())) == 3
assert swing._decide(db, [C("FFUSDT", -1, mon, flip=True)], now_mon, lambda: 1.0) == 0 and _fetchall(db, "SELECT 1 FROM sw_shadow WHERE kind = 'SW_FLIP_MON'", ())
assert swing._decide(db, [C("WWUSDT", 1, wed)], wed + PER + 60, lambda: 1.0) == 1
assert swing._decide(db, [C(f"P{i}USDT", -1, wed) for i in range(11)], wed + PER + 60, lambda: 1.0) == 11
assert json.loads(_fetchall(db, "SELECT hyp_json FROM br_test_signal WHERE sig_id LIKE 'SW|P0USDT|%'", ())[0][0])["pack"]["no"] == 2
cols = ("sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "confirm_ts", "created_ts")
r = dict(zip(cols, _fetchall(db, f"SELECT {', '.join(cols)} FROM br_test_signal WHERE sig_id LIKE 'SW|S0USDT|%'", ())[0]))
cap = card.build_td_caption_html(r); assert "ПАЧКА №1" in cap and "10 СВІНГів" in cap and "беззбиток не переносити" in cap and "📌" not in cap and "➖" not in cap, cap
bn = dict(sig_id="BN|BTCUSDT|LONG|1", seq=1, symbol="BTCUSDT", direction="LONG", entry=42930.0, sl=40649.0, targets_json=json.dumps([{"p": 49774.0}]), hyp_json=json.dumps({"why": "дно тестували", "note": "x"}), created_ts=now_mon)
cb = card.build_td_caption_html(bn); assert "Після різкого падіння" in cb and "не ставити беззбиток" in cb and "дно тестували" not in cb and card.strat(bn)[2] == "#EC4899", cb
td = {"sig_id": "TD|ETHUSDT|LONG|1", "symbol": "ETHUSDT", "direction": "LONG", "created_ts": now_mon}
assert mute_reason(td, {"btc24": 1.0, "btc4": 0.2, "coin24": 3.0}) == "POCKET" and mute_reason(td, {"btc24": 1.0, "btc4": -0.5, "coin24": 1.0}) == "POCKET"
assert mute_reason(td, {"btc24": 1.0, "btc4": 0.2, "coin24": 1.0}) is None
os.environ["RULES_V2"] = "0"; assert "📦" not in card.build_td_caption_html(r) and mute_reason(td, {"btc24": 1.0, "btc4": 0.2, "coin24": 3.0}) is None
print("ok rules v2"); print(cap); print(cb)
# ризик $5 після −$300 у цей бік за 30 днів
os.environ["RULES_V2"] = "1"
import office_marks as mk
from office_bridge import _execute
db3 = os.path.join(tempfile.mkdtemp(), "t3.db"); store.init(db3); t0 = 1796500000.0
for i in range(31):
    sid = f"TD|C{i}USDT|SHORT|{i}"
    _execute(db3, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (sid, i + 1, f"C{i}USDT", "SHORT", 1, 1, 1, 1, 100.0, 101.0, json.dumps([{"p": 97.0}]), "{}", t0, "SL", 10 + i))
    _execute(db3, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (sid, "SL", t0 + 3600, 101.0, t0 + 3600))
assert mk.side30_usd(db3, "SHORT", t0 + 86400) == -310 and mk.side30_usd(db3, "LONG", t0 + 86400) == 0
h = {}; mk.apply_half_risk(db3, h, "SHORT", t0 + 86400); assert h == {"risk_usd": 5, "side30": -310}, h
h2 = {}; mk.apply_half_risk(db3, h2, "LONG", t0 + 86400); assert h2 == {}
r5 = dict(r, hyp_json=json.dumps({"risk_usd": 5, "side30": -310})); c5 = card.build_td_caption_html(r5)
assert "Ризик $5, а не $10" in c5 and "−$310" in c5 and abs(card.td_size(r5) - card.td_size(r) / 2) < 1e-9, c5
print("ok half risk")

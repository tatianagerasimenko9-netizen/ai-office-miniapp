"""СВІНГ: повтор у той самий бік за добу після стопа не надсилається (тихий запис SW_REP); інший бік і SW_MUTE_REP=0 — як раніше."""
import os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None)
from office_bridge import _execute, _fetchone, _fetchall
from office_br import store
from office_td import swing
db = os.path.join(tempfile.mkdtemp(), "t.db"); store.init(db); now = time.time(); bar = now - now % 14400 - 14400
s1 = swing.record(db, "SOLUSDT", 1, ["breakout"], bar - 6 * 14400, 100.0, 2.0, now - 20 * 3600); assert s1
_execute(db, "UPDATE br_test_signal SET status = 'SL' WHERE sig_id = ?", (s1,))
_execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (s1, "SL", now - 3 * 3600, 94.0, now - 3 * 3600))
os.environ["SW_MUTE_REP"] = "1"
assert swing.record(db, "SOLUSDT", 1, ["rsi2"], bar, 95.0, 2.0, now) is None                                   # той самий бік -> не надіслано
assert not _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE ?", (f"SW|SOLUSDT|LONG|{int(bar)}",))
r = _fetchall(db, "SELECT kind, symbol, direction, entry FROM sw_shadow WHERE kind = 'SW_REP'", ()); assert len(r) == 1 and r[0][1] == "SOLUSDT" and r[0][2] == "LONG", r
s3 = swing.record(db, "SOLUSDT", -1, ["breakout"], bar, 95.0, 2.0, now); assert s3 and "SHORT" in s3               # інший бік -> надсилається
os.environ["SW_MUTE_REP"] = "0"
s4 = swing.record(db, "SOLUSDT", 1, ["bollinger"], bar + 14400, 95.0, 2.0, now); assert s4                        # вимкнено -> як раніше, з позначкою
os.environ["SW_MUTE_HOT"] = "1"
assert swing.record(db, "ADAUSDT", 1, ["breakout"], bar, 1.0, 0.01, now, hot=True) is None                       # перегрів -> не надіслано
assert _fetchall(db, "SELECT symbol FROM sw_shadow WHERE kind = 'SW_HOT'", ()) == [("ADAUSDT",)] or [tuple(x) for x in _fetchall(db, "SELECT symbol FROM sw_shadow WHERE kind = 'SW_HOT'", ())] == [("ADAUSDT",)]
os.environ["SW_MUTE_HOT"] = "0"; assert swing.record(db, "ADAUSDT", 1, ["breakout"], bar + 14400, 1.0, 0.01, now, hot=True)   # вимкнено -> надсилається
assert swing.record(db, "DOTUSDT", -1, ["rsi2"], bar, 5.0, 0.1, now) and swing.HOT_ATR == 8.0                    # звичайний -> надсилається
print("ok sw mute repeat + hot")


def test_signal_marks():
    import office_marks as mk
    W = 1795939200 + 3 * 86400 + 14400                                                   # середа, день
    m = mk.signal_marks({"sig_id": "SW|X|LONG|1", "direction": "LONG", "symbol": "XUSDT", "created_ts": W}, {"btc24": 2.31})
    assert [(x["ico"], x["st"]) for x in m] == [("📅", "ok"), ("₿", "ok")] and "+2,3% за добу" in m[1]["title"] and "+$2,40" in m[1]["hist"], m
    m = mk.signal_marks({"sig_id": "SW|X|LONG|1", "direction": "LONG", "symbol": "XUSDT", "created_ts": W}, {"btc24": -1.1}); assert m[1]["st"] == "warn" and "в плюсі" in m[1]["hist"]
    m = mk.signal_marks({"sig_id": "TD|SOLUSDT|LONG|2", "direction": "LONG", "symbol": "SOLUSDT", "created_ts": W}, {"btc24": -2.6, "cluster": {"n": 5, "syms": ["BTC", "ETH", "DOT", "ADA", "DOGE"]}})
    assert [(x["ico"], x["st"]) for x in m] == [("📅", "warn"), ("₿", "stop"), ("👥", "warn")] and "Не брати" in m[1]["title"] and "Разом 6 монет" in m[2]["title"], m
    m = mk.signal_marks({"sig_id": "TD|LTCUSDT|SHORT|3", "direction": "SHORT", "symbol": "LTCUSDT", "created_ts": W}, {"btc24": -0.75, "btc_lv": 59550, "cluster": {"n": 1, "syms": ["XRP"]}})
    assert [(x["ico"], x["st"]) for x in m][1:] == [("₿", "ok"), ("₿", "ok"), ("👥", "ok")] and "стелі 59 550" in m[2]["title"] and "Разом 2 монети" in m[3]["title"], m
    m = mk.signal_marks({"sig_id": "TD|LTCUSDT|LONG|3", "direction": "LONG", "symbol": "LTCUSDT", "created_ts": W}, {"btc24": -1.25}); assert len(m) == 1      # «трохи проти» — без позначки (журнал CO)
    print("signal_marks OK")


test_signal_marks()

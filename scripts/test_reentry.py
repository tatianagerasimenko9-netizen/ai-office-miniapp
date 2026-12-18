"""🔁 ПОВТОРНИЙ ВХІД SHORT після стопа СВІНГу (офлайн): сигнал на першому закритті нижче входу, стоп над виносом, ціль та сама, без дублів, без повтору після бичачої CVD."""
import os, sys, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timezone
from office_td import reentry as re_
from office_br import store, card
from office_bridge import _execute, _fetchall
import office_marks as mk
H = 3600; T0 = 1797000000 // H * H
def rows_(closes, highs=None, tb=None):
    out = []
    for i, c in enumerate(closes):
        h = (highs[i] if highs else c * 1.003)
        r = {"ts": datetime.fromtimestamp(T0 + H * i, timezone.utc).isoformat(), "high": h, "low": c * 0.997, "close": c, "volume": 1000.0}
        if tb is not None: r["taker_buy"] = tb[i]
        out.append(r)
    return out
def setup(db, sym="AAAUSDT", seq=5):
    store.init(db); e, sl, tp, atr = 100.0, 106.0, 64.0, 2.0; sid = f"SW|{sym}|SHORT|{T0}"
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (sid, seq, sym, "SHORT", e, T0, T0, T0, e, sl, json.dumps([{"p": tp, "src": "SW"}]), json.dumps({"atr": atr, "tf_s": 14400}), T0, "SL", 11))
    _execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (sid, "ENTRY", T0 + 60 * H + 30, e, T0 + 60 * H + 30))
    _execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (sid, "SL", T0 + 100 * H + 1800, sl, T0 + 100 * H + 1800))
    return sid
# 1h: до 100-ї свічки ~100–104, на 100-й — стоп (106,5), далі 101…103, на 110-й закриття 99,5 (нижче входу 100)
cl = [102.0] * 100 + [105.0] + [103.0, 102.0, 101.5, 102.5, 103.0, 101.0, 100.5, 101.2, 100.8] + [99.5]
hi = [c * 1.003 for c in cl]; hi[100] = 106.5; hi[104] = 107.0
db = os.path.join(tempfile.mkdtemp(), "r.db"); psid = setup(db)
fetch = lambda sym, tf, n, closed_only=True: rows_(cl, hi)
now = T0 + H * len(cl) + 60
assert re_.scan(db, lambda *a, **k: rows_(cl[:-1], hi[:-1]), T0 + H * (len(cl) - 1) + 60) == []     # ще не повернулась нижче входу
m = re_.scan(db, fetch, now); assert len(m) == 1, m
r = _fetchall(db, "SELECT seq, entry, sl, targets_json, hyp_json, confirm_ts FROM br_test_signal WHERE sig_id = ?", (m[0],))[0]; hy = json.loads(r[4])
assert r[0] == 6 and abs(r[1] - 99.5) < 1e-9 and abs(r[2] - (107.0 + 0.2)) < 1e-9 and json.loads(r[3])[0]["p"] == 64.0 and hy["reentry"] == psid and r[5] + 14400 == T0 + H * len(cl), (r, hy)
assert re_.scan(db, fetch, now + 5) == []                                                          # один повтор на угоду
row = dict(zip(["sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "created_ts", "confirm_ts"], _fetchall(db, "SELECT sig_id, seq, symbol, direction, entry, sl, targets_json, hyp_json, created_ts, confirm_ts FROM br_test_signal WHERE sig_id = ?", (m[0],))[0]))
cap, _ = card.build_caption(row); assert "🔁" in cap and "Ризик: $10" in cap and "+$2,05" in cap and "СВІНГ №6" in cap and "ПРОПУСТИТИ" not in cap and "ОБЕРЕЖНО" not in cap, cap
assert mk.verdict(row, hy, mk.signal_marks(row, hy)) is None
# бичача дивергенція CVD за 24 год до першого входу → не надсилаємо
db2 = os.path.join(tempfile.mkdtemp(), "r2.db"); setup(db2, "BBBUSDT")
cl2 = [101.0 + 0.01 * i for i in range(100)] + cl[100:]; lo_ = {44: 98.0, 52: 97.0}
for k, v in lo_.items(): cl2[k] = v
tb2 = [500.0] * len(cl2); tb2[45:53] = [600.0] * 8                                                # між мінімумами купують ринком → CVD вищий при нижчій ціні
def r2(*a, **k):
    rs = rows_(cl2, hi, tb2)
    for kk, vv in lo_.items(): rs[kk]["low"] = vv * 0.997
    return rs
assert re_.scan(db2, r2, now) == [] and _fetchall(db2, "SELECT kind FROM sw_shadow", ()) == [("RE_CVD",)]
os.environ["RE_LIVE"] = "0"; db3 = os.path.join(tempfile.mkdtemp(), "r3.db"); setup(db3, "CCCUSDT"); m3 = re_.scan(db3, fetch, now); os.environ.pop("RE_LIVE")
assert m3 and json.loads(_fetchall(db3, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (m3[0],))[0][0]).get("mute") == "RE_OFF"
print("ok reentry")

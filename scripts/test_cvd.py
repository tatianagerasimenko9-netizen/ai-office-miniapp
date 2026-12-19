"""💠 ДИВЕРГЕНЦІЯ (CV, офлайн): ведмежа дивергенція CVD на тренді вниз → SHORT; біткоїн росте → тихо; TOP; картка; лінія для графіка; Звірка."""
import os, sys, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from office_td import cvd
from office_br import store, card
from office_bridge import _fetchall
P = cvd.PER; T0 = 1790000000 // P * P
def bars(cvd_drop=True):
    n = 240; c = np.r_[np.linspace(150, 95, 220), np.full(20, 95.0)]; h = c * 1.005; l = c * 0.995
    a, b = n - 1 - 3 - 10, n - 1 - 3
    hh = [100, 95, 94, 93, 93.5, 94, 95, 96, 97, 98, 103, 99, 98, 97.0]          # a=100 → b=103 (+3%), між ними без вищих вершин
    for k, x in enumerate(hh): h[a + k] = x; c[a + k] = x * 0.995; l[a + k] = x * 0.99
    v = np.full(n, 1000.0); tb = np.full(n, 500.0)
    if cvd_drop: tb[a + 1:b + 1] = 490.0                                           # між вершинами продають ринком → CVD у вершині b нижчий
    else: tb[a + 1:b + 1] = 620.0
    return {"t": T0 + P * np.arange(n), "o": c.copy(), "h": h, "l": l, "c": c, "v": v, "tb": tb}
d = cvd.detect(bars()); assert d and d["b_px"] == 103 and d["a_px"] == 100 and d["sl"] > d["entry"] > d["tp"] > 0 and d["hh"] >= 0.03, d
assert cvd.detect(bars(False)) is None                                             # CVD теж вищий — дивергенції немає
db = os.path.join(tempfile.mkdtemp(), "t.db"); store.init(db); now = float(T0 + P * 240 + 60)
sid = cvd.step(db, "AAAUSDT", bars(), now, -1.5)
r = _fetchall(db, "SELECT seq, hyp_json, direction, confirm_ts FROM br_test_signal WHERE sig_id = ?", (sid,))[0]; hy = json.loads(r[1])
assert r[0] == 1 and r[2] == "SHORT" and hy["cv_top"] and not hy.get("mute") and hy["div"]["b_px"] == 103 and r[3] + 14400 == T0 + P * 240, (r, hy)
assert cvd.step(db, "AAAUSDT", bars(), now + 10, -1.5) is None                     # одна угода на монету на 8 діб
s2 = cvd.step(db, "BBBUSDT", bars(), now, 0.9); h2 = json.loads(_fetchall(db, "SELECT hyp_json, seq FROM br_test_signal WHERE sig_id = ?", (s2,))[0][0])
assert h2["mute"] == "BTCUP" and not h2["cv_top"], h2                               # біткоїн за добу росте → тихий запис
s3 = cvd.step(db, "CCCUSDT", bars(), now, -0.2); h3 = json.loads(_fetchall(db, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (s3,))[0][0])
assert not h3.get("mute") and not h3["cv_top"], h3                                  # надсилається, але без TOP
row = dict(zip(["sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "created_ts", "confirm_ts"], _fetchall(db, "SELECT sig_id, seq, symbol, direction, entry, sl, targets_json, hyp_json, created_ts, confirm_ts FROM br_test_signal WHERE sig_id = ?", (sid,))[0]))
assert card.hold_hours(row) == 192 and card.hold_text(row) == "до 8 діб" and card.is_h4(row) and card.strat(row)[0] == "ДИВЕРГЕНЦІЯ"
cap, _ = card.build_caption(row); assert "TOP — БРАТИ" in cap and "ДИВЕРГЕНЦІЯ №1" in cap and "тримати до 8 діб" in cap, cap
# лінія для графіка
from datetime import datetime, timezone
b = bars(); rows = [{"ts": datetime.fromtimestamp(float(t), timezone.utc).isoformat(), "high": float(h), "low": float(l), "volume": float(v), "taker_buy": float(x)} for t, h, l, v, x in zip(b["t"], b["h"], b["l"], b["v"], b["tb"])]
dv = cvd.divs(rows); assert any(x["k"] == "bear" and x["p2"] == 103 and x["p1"] == 100 for x in dv), dv
rows[-5].pop("taker_buy"); assert cvd.divs(rows) == []                              # немає обсягу купівель — лінії немає
import office_lev as lv
z = lv.zvirka(db, prices={"AAAUSDT": 99.0}, now=now + 3600); assert any("ДИВЕРГЕНЦІЯ" in json.dumps(x, ensure_ascii=False)[:200] for x in z["rows"]), [list(x)[:4] for x in z["rows"]]
print("ok cvd")
# плитка в апці: угода ДИВЕРГЕНЦІЇ є в групах стану (ціна і «день x/8»), а не «ціна оновлюється»
from office_bridge import _execute
db3 = os.path.join(tempfile.mkdtemp(), "s.db"); store.init(db3); s9 = cvd.step(db3, "AAAUSDT", bars(), now, -1.5)
_execute(db3, "UPDATE br_test_signal SET status='SENT', msg_id=5 WHERE sig_id=?", (s9,)); _execute(db3, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (s9, "ENTRY", now + 10, 96.5, now + 10))
st = lv.state(db3, prices={"AAAUSDT": 95.0}, price_ts=now, now=now + 3600); tr = [x for g in st["groups"] for x in g["trades"]]
assert len(tr) == 1 and tr[0]["strat"] == "ДИВЕРГЕНЦІЯ" and tr[0]["now"] is not None and tr[0]["now"] > 0 and "/8" in tr[0]["day"], tr
print("ok cvd tile")
# сила дивергенції: найгірші і слабкі — тихий запис; найсильніша — TOP і позначка 💪
import office_marks as mk
assert cvd.tier(0.068, 0.36) == "strong" and cvd.tier(0.035, 0.41) == "good" and cvd.tier(0.009, 0.07) == "weak" and cvd.tier(0.005, 0.80) == "extreme"
r_ = {"sig_id": "CV|APTUSDT|SHORT|1", "direction": "SHORT", "symbol": "APTUSDT"}
for hh_, cd_, ico_, vd_ in ((6.8, 0.361, "💪", "top"), (3.7, 0.415, "💠", None), (0.9, 0.073, "💠", None)):
    hy_ = {"hh_pct": hh_, "cvdrop": cd_, "cv_top": False}; ms_ = mk.signal_marks(r_, hy_)
    assert ms_ and ms_[0]["ico"] == ico_, ms_; v_ = mk.verdict(r_, hy_, ms_); assert (v_[0] if v_ else None) == vd_, v_
b5 = bars(); b5["tb"][-14:-3] = 100.0                                               # дуже сильний спад CVD → «вигоріли», тихий запис
s5 = cvd.step(db, "EEEUSDT", b5, now, -0.5); h5 = json.loads(_fetchall(db, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (s5,))[0][0])
assert h5["cv_tier"] == "extreme" and h5["mute"] == "CV_EXT", h5
print("ok cvd tiers")
# TOP $10, решта $5 (рішення власниці 18.12.2026) і $ в апці за ризиком сигналу
dbh = os.path.join(tempfile.mkdtemp(), "h.db"); store.init(dbh)
sA = cvd.step(dbh, "AAAUSDT", bars(), now, -1.5); sB = cvd.step(dbh, "BBBUSDT", bars(), now, -0.2)
hA, hB = (json.loads(_fetchall(dbh, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (x,))[0][0]) for x in (sA, sB))
assert hA["cv_top"] and not hA.get("risk_usd") and hB.get("risk_usd") == 5 and hB["risk_why"] == "cv_not_top", (hA, hB)
rB = dict(zip(["sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "created_ts", "confirm_ts"], _fetchall(dbh, "SELECT sig_id, seq, symbol, direction, entry, sl, targets_json, hyp_json, created_ts, confirm_ts FROM br_test_signal WHERE sig_id = ?", (sB,))[0]))
cB, _ = card.build_caption(rB); assert "Ризик: $5" in cB and "не TOP" in cB and "+$2,16" in cB, cB
_execute(dbh, "UPDATE br_test_signal SET status='SENT', msg_id=7 WHERE sig_id=?", (sB,)); _execute(dbh, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", (sB, "ENTRY", now + 10, 96.5, now + 10))
stB = lv.state(dbh, prices={"BBBUSDT": 101.393}, price_ts=now, now=now + 3600); tB = [x for g in stB["groups"] for x in g["trades"]][0]
assert abs(tB["now"] + 5.0) < 0.2, tB["now"]                                        # біля стопа = −$5, а не −$10
print("ok cvd risk")

# 🟡 конвергенція CVD (журнал GG): нижча вершина ціни + вищий CVD → тихий запис LONG лише для BTC/ETH
def _conv_bars():
    n = 260; t = np.arange(n, dtype=float) * 14400 + 1.7e9
    c = 100 + np.sin(np.arange(n) / 6.0) * 0.5; h = c + 0.5; l = c - 0.5; v = np.full(n, 1000.0); tb = np.full(n, 500.0)
    a, b_ = n - 1 - 3 - 20, n - 1 - 3
    for j in range(a - 70, n): h[j] = 99.0 + 0.01 * (j - a + 70); c[j] = h[j] - 0.4   # монотонно — без зайвих вершин
    for j in range(a + 1, b_): h[j] = 99.0 + 0.1 * (j - a); c[j] = h[j] - 0.4
    for j in range(b_ + 1, n): h[j] = 101.0 - 0.2 * (j - b_); c[j] = h[j] - 0.4
    h[a] = 106.0; h[b_] = 104.0                                     # друга вершина нижча
    tb[a + 1:b_ + 1] = 700.0                                        # покупки ринком між вершинами → CVD на другій вершині вищий
    return {"t": t, "o": c.copy(), "h": h, "l": np.minimum(l, c - 0.5), "c": c, "v": v, "tb": tb}
from office_td import cvd as _cvm
_cb = _conv_bars(); _cd = _cvm.conv_detect(_cb)
assert _cd and _cd["b_px"] < _cd["a_px"] and _cd["sl"] < _cd["entry"] < _cd["tp"], _cd
import tempfile as _tf, os as _os
_db = _os.path.join(_tf.mkdtemp(), "c.db")
assert _cvm.conv_step(_db, "SOLUSDT", _cb, 1.8e9) is None                 # не BTC/ETH — нічого
_sid = _cvm.conv_step(_db, "BTCUSDT", _cb, 1.8e9); assert _sid and _sid.startswith("CVCONV|BTCUSDT|LONG|"), _sid
from office_bridge import _fetchall as _fa
assert _fa(_db, "SELECT kind, direction FROM sw_shadow WHERE sid = ?", (_sid,)) == [("CVCONV", "LONG")]
import datetime as _dtm
_rows = [{"ts": _dtm.datetime.fromtimestamp(float(_cb["t"][k]), _dtm.timezone.utc).isoformat(), "open": _cb["o"][k], "high": _cb["h"][k], "low": _cb["l"][k], "close": _cb["c"][k], "volume": _cb["v"][k], "taker_buy": _cb["tb"][k]} for k in range(len(_cb["c"]))]
assert any(d["k"] == "conv" for d in _cvm.divs(_rows, conv=True)) and not any(d["k"] == "conv" for d in _cvm.divs(_rows))
print("ok conv")

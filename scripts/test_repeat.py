"""«ПОВТОР» (RP): детектор на 4-год барах (≥5R, вихід вище 0,618 і повернення нижче на останньому барі), запис сигналу, картка, без дублю, без LONG."""
import os, sys, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None); os.environ["RP_LIVE"] = "1"
import numpy as np
from office_td import repeat as rp
from office_bridge import _execute, _fetchall
from office_br import card, store

PER = 14400


def mk(ret_last=True, renew=False):
    # СВІНГ SHORT: вхід 100 на барі 10, стоп 106 (R = 6), 5R = 70, тейк 6R = 64
    path = [100.0] * 11 + list(np.linspace(99, 68.5, 25)) + [68.5, 70, 74, 79, 84, 86, 89, 90, 89.5]   # дно ≈ 68, вихід вище Z ≈ 87,8
    path += [86.0] if ret_last else [89.0]                                                           # останній бар — закриття назад нижче Z
    if renew: path[-4] = 60.0
    c = np.array(path); h = c + 0.5; l = c - 0.5
    t = 1.79e9 - (1.79e9 % PER) + PER * np.arange(len(c))
    return {"t": t.astype(float), "h": h, "l": l, "c": c}


b = mk(); bar0 = float(b["t"][10])
d = rp.detect(b, 100.0, 106.0, bar0, -1)
assert d and d["side"] == -1 and abs(d["bottom"] - 68.0) < 1e-9, d
Z = 68.0 + 0.618 * 32.0
assert abs(d["level"] - Z) < 1e-6 and d["entry"] == 86.0 and abs(d["sl"] - (Z + 0.25 * 32)) < 1e-6 and abs(d["tp"] - (86 + 68) / 2) < 1e-9, d
assert rp.detect(mk(ret_last=False), 100.0, 106.0, bar0, -1) is None                    # ще не повернулась нижче
assert rp.detect(mk(renew=True), 100.0, 106.0, bar0, -1) is None                         # дно оновлено — скасовано
assert rp.detect(b, 100.0, 106.0, bar0, 1) is None                                       # LONG не надсилаємо
weak = mk(); weak["l"][11:39] = np.maximum(weak["l"][11:39], 80.0); weak["c"][11:39] = np.maximum(weak["c"][11:39], 80.5)
assert rp.detect(weak, 100.0, 106.0, bar0, -1) is None                                  # СВІНГ не пройшов 5 стопів

db = os.path.join(tempfile.mkdtemp(), "t.db"); store.init(db); now = float(b["t"][-1]) + PER + 30
_execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
         (f"SW|BTCUSDT|SHORT|{int(bar0)}", 91, "BTCUSDT", "SHORT", 100.0, bar0, bar0 + PER, bar0, 100.0, 106.0, json.dumps([{"p": 64.0, "src": "SW"}]), "{}", bar0 + PER, "SENT", 777))
sid = rp.step(db, "BTCUSDT", b, now)
assert sid and sid.startswith("RP|BTCUSDT|SHORT|"), sid
assert rp.step(db, "BTCUSDT", b, now) is None                                            # не дублює
os.environ["RP_LIVE"] = "0"; assert rp.step(db, "BTCUSDT", b, now) is None; os.environ["RP_LIVE"] = "1"
cols = ("sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "confirm_ts", "status")
r = dict(zip(cols, _fetchall(db, f"SELECT {', '.join(cols)} FROM br_test_signal WHERE sig_id = ?", (sid,))[0]))
assert r["status"] == "NEW" and r["seq"] == 1 and float(r["confirm_ts"]) == float(b["t"][-1])
assert card.is_td(r) and card.is_h4(r) and not card.is_swing(r) and card.strat(r)[0] == "ПОВТОР" and card.strat(r)[1] == "🟥"
assert card.hold_hours(r) == 1440 and card.hold_text(r) == "до 60 діб" and card.head(r) == "ПОВТОР №1"
hy = json.loads(r["hyp_json"]); assert hy["base"].startswith("SW|BTCUSDT|SHORT|") and hy["links"] == {"СВІНГ №91": 777}
cap = card.build_td_caption_html(r); assert "ПОВТОР №1" in cap and "СВІНГ №91" in cap and "до 60 діб" in cap and "НОВИЙ" in cap, cap
import office_lev as lev
assert lev._strat(sid) == "ПОВТОР" and lev._hold_s(sid) == 60 * 86400.0
# п'ятниця — тихо (mute), інші дні — ні
fri = mk(); k = 0
while __import__("time").gmtime(float(fri["t"][-1]) + PER).tm_wday != 4: fri["t"] = fri["t"] + PER; k += 1
db2 = os.path.join(tempfile.mkdtemp(), "t2.db"); store.init(db2); b0 = float(fri["t"][10])
_execute(db2, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
         (f"SW|ETHUSDT|SHORT|{int(b0)}", 5, "ETHUSDT", "SHORT", 100.0, b0, b0 + PER, b0, 100.0, 106.0, "[]", "{}", b0 + PER, "SENT", 1))
s2 = rp.step(db2, "ETHUSDT", fri, float(fri["t"][-1]) + PER + 30); hy2 = json.loads(_fetchall(db2, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (s2,))[0][0])
assert hy2.get("mute") == "FRI", hy2
assert "mute" not in hy or __import__("time").gmtime(float(b["t"][-1]) + PER).tm_wday == 4
print("ok repeat"); print(cap)

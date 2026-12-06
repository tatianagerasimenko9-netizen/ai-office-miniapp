"""Тихий запис «стиск → вихід»: детектор (стиск, потім перший вихід), запис лише в боковику BTC, закриття результату."""
import os, sys, tempfile, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None)
import numpy as np
from office_td import shadow_squeeze as sq
from office_bridge import _fetchall
rg = np.random.default_rng(3); n = 260
c = 100 * np.exp(np.cumsum(rg.normal(0, 0.03, n))); c[-30:-1] = c[-31] * (1 + rg.normal(0, 0.002, 29)); c[-1] = c[-31] * 1.05
h = c * 1.003; l = c * 0.997
d = sq.detect(h, l, c); assert d and d["side"] == 1 and d["sl"] < d["entry"] < d["tp"], d
c2 = c.copy(); c2[-1] = c[-31]; assert sq.detect(c2 * 1.003, c2 * 0.997, c2) is None          # без виходу — ні
T0 = 1790000000 - 1790000000 % 86400
def rows(arr, flat):
    return [{"ts": dt.datetime.fromtimestamp(T0 + i * 86400, dt.timezone.utc).isoformat(), "open": x, "high": x * 1.003, "low": x * 0.997, "close": x} for i, x in enumerate(arr)]
btc_flat = np.full(n, 50000.0); btc_trend = 50000 * np.exp(np.linspace(0, 0.5, n))
for btc, want in ((btc_flat, 1), (btc_trend, 0)):
    db = os.path.join(tempfile.mkdtemp(), "t.db"); sq._LAST_DAY = 0
    fetch = lambda sym, tf, k, closed_only=True: (rows(btc, True) if sym == "BTCUSDT" else rows(c, True))[-k:]
    made = sq.cycle(db, fetch, T0 + n * 86400 + 700)
    assert (made > 0) == bool(want), made
    if want:
        assert _fetchall(db, "SELECT COUNT(*) FROM sw_shadow WHERE kind = 'SQZ' AND status = 'OPEN'", ())[0][0] == made
        sq._LAST_DAY = 0; c = np.r_[c, [c[-1] * 1.2] * 3]; sq.cycle(db, fetch, T0 + (n + 3) * 86400 + 700)
        assert _fetchall(db, "SELECT COUNT(*) FROM sw_shadow WHERE kind = 'SQZ' AND status = 'TP'", ())[0][0] == made
print("ok squeeze shadow")
# боковик: 3-я спроба виходу і вихід після хибного з іншого боку
def box(seq):
    base = [100, 110, 100, 110, 100, 110, 100, 110, 100, 110] * 3 + [105]
    c_ = np.array(base + seq, float); return c_ * 1.001, c_ * 0.999, c_
h3, l3, c3 = box([105, 112, 108, 105, 112, 108, 105, 113])                   # вгору: хибна, хибна, 3-я
e3 = sq.box_event(h3, l3, c3); assert e3 and e3["kind"] == "BOX3" and e3["side"] == 1 and e3["attempt"] == 3, e3
hf, lf, cf = box([105, 97, 104, 105, 106, 113])                             # хибний вниз, потім вихід угору
ef = sq.box_event(hf, lf, cf); assert ef and ef["kind"] == "BOXF" and ef["side"] == 1, ef
h1, l1, c1 = box([105, 113]); assert sq.box_event(h1, l1, c1) is None       # перша спроба — не записуємо
print("ok box events")

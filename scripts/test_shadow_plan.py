"""Тихий журнал карток ранкового плану: офлайн."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None); os.environ["OFFICE_DB_PATH"] = tempfile.mktemp(suffix=".db")
from office_td import shadow_plan as sp
H = 3600; t0 = 1_800_000_000.0
T = [t0 + i * H for i in range(200)]
# SHORT, вхід 100, стоп 101, тейк 98: год 3 — вхід, год 6 — тейк, год 9 — назад у вхід → BE, r≈+1 мінус комісія
h = [100.5] * 200; l = [99.5] * 200; c = [100.0] * 200
l[3] = 99.9; h[3] = 100.2; l[6] = 97.9; h[6] = 99.0; h[9] = 100.1; l[9] = 99.0
for i in (4, 5, 7, 8): h[i] = 99.8; l[i] = 99.2
h[3] = 99.99; l[0] = l[1] = l[2] = 100.1; h[0] = h[1] = h[2] = 100.6
r = sp.outcome(T, h, l, c, t0, -1, 99.99 + 0.01, 101.0, 98.0, t0 + 100 * H); print(r)
assert r and r[0] == "BE" and 0.8 < r[1] < 0.9, r
assert sp.outcome(T, [99] * 200, [98.5] * 200, c, t0, 1, 100.0, 99.0, 102.0, t0 + 30 * H)[0] == "NOFILL"
assert sp.outcome(T, [99] * 200, [98.5] * 200, c, t0, 1, 100.0, 99.0, 102.0, t0 + 10 * H) is None
db = os.environ["OFFICE_DB_PATH"]
assert sp.record(db, [{"kind": "PLAN_D", "sym": "BTCUSDT", "sd": -1, "entry": 100.0, "sl": 101.0, "tp": 98.0}], t0) == 1
from office_bridge import _fetchall
assert _fetchall(db, "SELECT status FROM sw_shadow", ())[0][0] == "PEND"
import office_morning as om
om.PLAN_LAST.clear(); om.day_plan("BTC", {}, 100.0, [{"high": 101.0, "low": 99.0, "close": 100.0} for _ in range(30)], False)
assert om.PLAN_LAST and om.PLAN_LAST[0]["kind"] == "PLAN_D" and om.PLAN_LAST[0]["sym"] == "BTCUSDT" and om.PLAN_LAST[0]["sd"] == -1
print("OK shadow_plan")

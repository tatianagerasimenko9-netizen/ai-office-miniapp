"""ІНТРАДЕЙ: стоп ≤0,3% від входу не надсилати (рішення власниці 01.01.2027, журнал HF). Офлайн."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TD_MUTE_TIGHT", "1")
from office_td import live as L
import office_marks as mk
mk.verdict = lambda *a, **k: None; mk.block_reason = lambda *a, **k: None; mk.rules_v2 = lambda: False
row = {"sig_id": "TD|XUSDT|SHORT|1", "symbol": "XUSDT", "direction": "SHORT", "created_ts": 0}
assert L.mute_reason(row, {"stop_pct": 0.25}) == "TIGHT"
assert L.mute_reason(row, {"stop_pct": 0.30}) == "TIGHT"
assert L.mute_reason(row, {"stop_pct": 0.31}) is None
assert L.mute_reason(row, {}) is None
os.environ["TD_MUTE_TIGHT"] = "0"
assert L.mute_reason(row, {"stop_pct": 0.2}) is None
assert "TIGHT" in L.MUTE_WHY
print("OK test_td_tight")

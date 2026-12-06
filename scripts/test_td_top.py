"""⭐ TOP ІНТРАДЕЮ (журнал DV): біткоїн за добу І за 4 год у бік угоди, монета за добу не в «кишені» +2,1…4,0%; без даних — не TOP."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None)
import office_marks as mk
row = lambda d: {"sig_id": f"TD|ETHUSDT|{d}|1796570000", "symbol": "ETHUSDT", "direction": d, "created_ts": 1796570000.0}
L = row("LONG"); S = row("SHORT")
assert mk.is_top(L, {"btc24": 1.2, "btc4": 0.4, "coin24": 1.0}, [])
assert mk.verdict(L, {"btc24": 1.2, "btc4": 0.4, "coin24": 1.0}, [])[0] == "top"
assert not mk.is_top(L, {"btc24": 1.2, "btc4": -0.1, "coin24": 1.0}, [])          # BTC за 4 год проти
assert not mk.is_top(L, {"btc24": -0.5, "btc4": 0.4, "coin24": 1.0}, [])          # BTC за добу проти
assert not mk.is_top(L, {"btc24": 1.2, "btc4": 0.4, "coin24": 3.0}, [])           # кишеня +2,1…4,0%
assert mk.is_top(L, {"btc24": 1.2, "btc4": 0.4, "coin24": 5.0}, [])
assert not mk.is_top(L, {"btc24": 1.2}, [])                                          # немає даних — не TOP
assert mk.is_top(S, {"btc24": -1.2, "btc4": -0.4, "coin24": -1.0}, []) and not mk.is_top(S, {"btc24": -1.2, "btc4": -0.4, "coin24": -3.0}, [])
os.environ["TD_TOP_V2"] = "0"; assert mk.is_top(L, {"btc24": 1.2}, [])               # старе правило
print("ok td top")

"""READ-ONLY. Сигнали ІНТРАДЕЮ для signal_life_lab.py (29.11.2026). Відбір і вхід — БЕЗ ЗМІН, як у td_fine_lab.py, варіант «M15 (як зараз)»:
модель на H1 (навчена ≤2023, поріг 2024), 12 монет, 2024–2026; вхід — перша свічка M15 у бік угоди, що закрилась за екстремумом попередньої (до 4 год); стоп за 8 свічками − 0,1 ATR; ціль 3R від плану H1.
Використання (з каталогу strategy_search): td_signals.py CANDLES_DIR TRAIN OUT.csv"""
import sys
import numpy as np, pandas as pd
CD, TRAIN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = ["x", CD, TRAIN, TRAIN, "0.0010"]
import newcoins as nc
from sklearn.ensemble import HistGradientBoostingRegressor
md, td = nc.md, nc.td
FEE = 0.001
b = md.load_h1("BTCUSDT"); bc = b.close.to_numpy(float)
btc = pd.DataFrame({"r4": np.r_[np.full(4, np.nan), (bc[4:] - bc[:-4]) / bc[:-4]], "r24": np.r_[np.full(24, np.nan), (bc[24:] - bc[:-24]) / bc[:-24]]}, index=b.open_time.to_numpy(float))
A = nc.rows(TRAIN.split(","), btc); A["year"] = pd.to_datetime(A.t, unit="s").dt.year
X = [c for c in A.columns if c not in ("t", "r", "side", "sym", "year", "ent", "sl")]
tr = A[A.year <= 2023]; va = A[A.year == 2024]
m = HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05, max_iter=250, min_samples_leaf=500, l2_regularization=5.0, random_state=7).fit(tr[X], tr.r)
thr = float(np.quantile(m.predict(va[X]), 0.97)); parts = []
for y in (2024, 2025, 2026):
    z = A[A.year == y].copy()
    if len(z): z["s"] = m.predict(z[X]); parts.append(z[z.s >= thr])
sel = md.dedupe(pd.concat(parts))
def load(sym, tf):
    d = pd.read_csv(f"{CD}/{sym}/{tf}.csv").drop_duplicates("open_time").sort_values("open_time")
    a = {k: d[k].to_numpy(float) for k in ("open_time", "open", "high", "low", "close")}; a["atr"] = td.atr_arr(a["high"], a["low"], a["close"]); return a
cache = {}; rows = []
for _, x in sel.iterrows():
    sym = x.sym
    if sym not in cache: cache[sym] = load(sym, "15m")
    a = cache[sym]; side = int(x.side); tp = x.ent + side * 3 * abs(x.ent - x.sl); o_, h_, l_, c_ = a["open"], a["high"], a["low"], a["close"]; i0 = int(np.searchsorted(a["open_time"], x.t + 3600))
    for k in range(16):
        j = i0 + k
        if j < 9 or j >= len(c_) - 2: break
        if not ((c_[j] > o_[j] and c_[j] > h_[j - 1]) if side > 0 else (c_[j] < o_[j] and c_[j] < l_[j - 1])): continue
        at = a["atr"][j]
        if not at == at: break
        ext = l_[j - 7:j + 1].min() if side > 0 else h_[j - 7:j + 1].max(); sl = ext - side * 0.1 * at; ent = c_[j]; sp = abs(ent - sl) / ent
        if (ent - sl) * side <= 0 or not (0.0015 <= sp <= 0.03) or (tp - ent) * side < abs(ent - sl): break
        rows.append((sym, float(a["open_time"][j]) + 900, side, ent, sl, tp)); break
pd.DataFrame(rows, columns=["sym", "ts", "side", "e", "sl", "tp"]).to_csv(OUT, index=False); print("сигналів H1", len(sel), "входів", len(rows))

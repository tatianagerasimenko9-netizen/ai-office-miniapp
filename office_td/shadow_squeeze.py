"""ТИХИЙ ЗАПИС «СТИСК → ВИХІД» у боковику BTC (рішення власниці 06.12.2026: «записуй тихо»; журнал DZ, strategy_search/sideways_lab.py, варіант C).
Повідомлень немає, на сигнали не впливає. Раз на добу після денного закриття (UTC), монети СВІНГу (криптовалюти).
Правило (як у лабі): ширина смуг Боллінджера (20 днів) у найнижчих 10% за 180 днів → протягом 10 днів перше денне закриття за межею 20 днів (вище максимуму → LONG, нижче мінімуму → SHORT);
стоп — середина діапазону 20 днів, ціль — висота діапазону від входу, до 20 днів. Записуємо лише коли BTC іде боком (правило btc_flat30).
Історія 2022–2026: у боковику BTC +$1,05 на угоду (577), разом +$607, просадка −$318; поза боковиком −$0,60 — ГІПОТЕЗА, перевірка вживу.
Результат — за денними свічками (стоп першим), kind = SQZ у sw_shadow. Вимкнути: SQZ_SHADOW=0."""
from __future__ import annotations

import os
import time
from typing import Callable, Optional

import numpy as np
import pandas as pd

_LAST_DAY = 0
HOLD_D = 20


def enabled() -> bool:
    return os.getenv("SQZ_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def detect(h: np.ndarray, l: np.ndarray, c: np.ndarray) -> Optional[dict]:
    """Сигнал на ОСТАННЬОМУ закритому дні: (side, entry, sl, tp) або None."""
    n = len(c)
    if n < 210: return None
    s = pd.Series(c); mb = s.rolling(20).mean(); sb = s.rolling(20).std(); bw = (4 * sb / mb).to_numpy()
    q10 = pd.Series(bw).rolling(180, min_periods=120).quantile(0.10).to_numpy()
    hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(); lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy()
    q = n - 1
    sd = 1 if c[q] > hi20[q] else (-1 if c[q] < lo20[q] else 0)
    if not sd: return None
    ks = [k for k in range(max(0, q - 10), q) if np.isfinite(q10[k]) and bw[k] <= q10[k]]
    if not ks: return None
    for k in range(ks[-1] + 1, q):                         # вихід мав бути першим після стиску
        if c[k] > hi20[k] or c[k] < lo20[k]: return None
    e = float(c[q]); mid = (hi20[q] + lo20[q]) / 2; rng = hi20[q] - lo20[q]
    if abs(e - mid) / e < 0.003 or sd * (e - mid) <= 0: return None
    return {"side": sd, "entry": e, "sl": float(mid), "tp": float(e + sd * rng)}


def _rows(fetch, sym, n=400):
    r = fetch(sym, "1d", n, closed_only=True)
    if not isinstance(r, list) or len(r) < 31: return None
    from datetime import datetime
    t = np.array([datetime.fromisoformat(str(x["ts"]).replace("Z", "+00:00")).timestamp() for x in r])
    g = lambda k: np.array([float(x[k]) for x in r])
    return t, g("high"), g("low"), g("close")


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на добу (≥ 00:10 UTC): закрити завершені записи і додати нові. Повертає кількість нових."""
    global _LAST_DAY
    if not enabled(): return 0
    now = time.time() if now is None else now; day = int(now // 86400)
    if day <= _LAST_DAY or now - day * 86400 < 600: return 0
    _LAST_DAY = day
    from office_bridge import _execute, _fetchall
    from office_td.shadow_wave import DDL
    from office_td import swing
    _execute(db, DDL, ()); made = 0
    try:
        b = _rows(fetch, "BTCUSDT", 40); flat = swing.btc_flat30(list(b[3])) if b else None
    except Exception:  # noqa: BLE001
        flat = None
    syms = [s for s in swing.SYMBOLS if s not in swing.COMMODITIES]
    for sym in syms:
        try:
            d = _rows(fetch, sym)
            if d is None: continue
            t, h, l, c = d
            for sid, direction, bar_ts, e, sl, tp in _fetchall(db, "SELECT sid, direction, bar_ts, entry, sl, tp FROM sw_shadow WHERE kind = 'SQZ' AND symbol = ? AND status = 'OPEN'", (sym,)):
                sd = 1 if direction == "LONG" else -1; risk = abs(e - sl); idx = [i for i in range(len(t)) if t[i] > bar_ts][:HOLD_D]; res = None
                for i in idx:
                    if (l[i] <= sl) if sd > 0 else (h[i] >= sl): res = ("SL", -1.0, sl, t[i]); break
                    if (h[i] >= tp) if sd > 0 else (l[i] <= tp): res = ("TP", abs(tp - e) / risk, tp, t[i]); break
                if res is None and len(idx) >= HOLD_D: i = idx[-1]; res = ("TIME", sd * (c[i] - e) / risk, float(c[i]), t[i])
                if res: _execute(db, "UPDATE sw_shadow SET status = ?, r = ?, exit_px = ?, exit_ts = ? WHERE sid = ?", (res[0], float(res[1]), float(res[2]), float(res[3]) + 86400, sid))
            if flat is not True: continue
            sig = detect(h, l, c)
            if not sig: continue
            direction = "LONG" if sig["side"] > 0 else "SHORT"; sid = f"SQZ|{sym}|{direction}|{int(t[-1])}"
            _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                     (sid, "SQZ", sym, direction, float(t[-1]), sig["entry"], sig["sl"], sig["tp"], now)); made += 1
            print(f"[sqz-shadow] {sid}: entry={sig['entry']:.6g} sl={sig['sl']:.6g} tp={sig['tp']:.6g} — тихий запис", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[sqz-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)
    return made

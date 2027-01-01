"""ТИХИЙ ЖУРНАЛ (shadow) · картки «🎯 ПЛАН НА СЬОГОДНІ» з ранкового огляду (згода власниці 01.01.2027 «По черзі все»; журнал HH).
Нічого не надсилає: о 08:00 записує кожну картку (PLAN_D — пробій межі дня BTC/ETH, PLAN_20 — пробій 20-денного рівня альтів) у sw_shadow
зі статусом PEND; раз на годину дорахунок за 1h-свічками: стоп-ордер не спрацював за 24 год → NOFILL; інакше стоп першим (у годину входу теж),
½ на тейку → стоп у вхід, решта до 5 днів від входу. r — у R на всю позицію мінус комісія 0,15%. Вимкнути: PLAN_SHADOW=0."""
from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional

H = 3600; FEE = 0.0015; _LAST = 0


def enabled() -> bool:
    return os.getenv("PLAN_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def record(db: str, cards: List[Dict[str, Any]], now: Optional[float] = None) -> int:
    if not enabled() or not cards: return 0
    from office_bridge import _execute
    from office_td.shadow_wave import DDL
    _execute(db, DDL, ()); now = time.time() if now is None else now; n = 0
    for c in cards:
        d = "LONG" if c["sd"] > 0 else "SHORT"; sid = f"{c['kind']}|{c['sym']}|{d}|{int(now // 86400)}"
        _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,'PEND') ON CONFLICT DO NOTHING",
                 (sid, c["kind"], c["sym"], d, float(now), float(c["entry"]), float(c["sl"]), float(c["tp"]), float(now)))
        n += 1
    return n


def outcome(t, h, l, c, t0: float, sd: int, e: float, sl: float, tp: float, now: float):
    """(status, r, exit_px, exit_ts) або None, якщо ще триває. t — час відкриття 1h-свічок."""
    risk = abs(e - sl); j = next((i for i in range(len(t)) if t0 <= t[i] < t0 + 24 * H and ((h[i] >= e) if sd > 0 else (l[i] <= e))), None)
    if j is None:
        return ("NOFILL", 0.0, None, t0 + 24 * H) if now >= t0 + 24 * H + H else None
    half = 1.0; got = 0.0; cur = sl; end = t[j] + 5 * 86400
    for i in range(j, len(t)):
        if t[i] >= end:
            return ("TIME", got + half * sd * (c[i - 1] - e) / risk - FEE * e / risk, float(c[i - 1]), float(t[i]))
        if (l[i] <= cur) if sd > 0 else (h[i] >= cur):
            r = got + half * sd * (cur - e) / risk - FEE * e / risk
            return ("SL" if half == 1.0 else "BE", r, float(cur), float(t[i]) + H)
        if half == 1.0 and i > j and ((h[i] >= tp) if sd > 0 else (l[i] <= tp)):
            got = 0.5 * abs(tp - e) / risk; half = 0.5; cur = e
    return None


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> None:
    global _LAST
    now = time.time() if now is None else now; k = int(now // H)
    if not enabled() or k <= _LAST or now - k * H < 120: return
    _LAST = k
    from office_bridge import _execute, _fetchall
    from office_td.swing import _epoch
    try:
        rows = _fetchall(db, "SELECT sid, symbol, direction, bar_ts, entry, sl, tp FROM sw_shadow WHERE kind IN ('PLAN_D','PLAN_20') AND status = 'PEND'", ())
    except Exception:  # noqa: BLE001
        return
    for sid, sym, d, t0, e, sl, tp in rows:
        try:
            b = fetch(sym, "1h", 200, closed_only=True)
            t = [_epoch(x) for x in b]; h = [float(x["high"]) for x in b]; l = [float(x["low"]) for x in b]; c = [float(x["close"]) for x in b]
            res = outcome(t, h, l, c, float(t0), 1 if d == "LONG" else -1, float(e), float(sl), float(tp), now)
            if res: _execute(db, "UPDATE sw_shadow SET status = ?, r = ?, exit_px = ?, exit_ts = ? WHERE sid = ?", (res[0], float(res[1]), res[2], float(res[3]), sid))
        except Exception as exc:  # noqa: BLE001
            print(f"[plan-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)

"""Тихий журнал «ДОВШЕ ТРИМАТИ СВІНГ» (згода власниці 01.12.2026; журнал CX, CY). Повідомлень немає, на угоди не впливає.
Для кожного НАДІСЛАНОГО сигналу СВІНГ після 20 діб рахуємо на годинних свічках (стоп першим у спірній годині) три результати в R:
  r10  — як зараз: до цілі, Stop Loss або 10 діб;
  r14  — тримати 14 діб замість 10;
  r10x — «продовжити переможця»: на 10-й добі, якщо угода в плюсі ≥ +1R, — ще 10 діб зі Stop Loss на +0,5R; інакше закрити на 10-й добі.
На історії 2021–2026: 10 діб +$1,44 · 14 діб +$1,65 (t=2,9, краще в 5 роках із 7) · продовжити переможця +$1,57 — НЕ ПІДТВЕРДЖЕНО; тут — звірка наживо.
Вимкнути: SW_HOLD_SHADOW=0."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional

DDL = """CREATE TABLE IF NOT EXISTS sw_hold_shadow (
    sig_id TEXT PRIMARY KEY, symbol TEXT NOT NULL, side INTEGER NOT NULL, t0 DOUBLE PRECISION NOT NULL, entry DOUBLE PRECISION NOT NULL, sl DOUBLE PRECISION NOT NULL, tp DOUBLE PRECISION NOT NULL,
    r10 DOUBLE PRECISION, r14 DOUBLE PRECISION, r10x DOUBLE PRECISION, status TEXT NOT NULL DEFAULT 'WAIT', created_ts DOUBLE PRECISION NOT NULL)"""
H10, H14 = 240, 336
_LAST = {"h": 0}


def enabled() -> bool:
    return os.getenv("SW_HOLD_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def results(H: List[float], L: List[float], C: List[float], e: float, sl: float, tp: float) -> Optional[Dict[str, float]]:
    """LONG-координати, бари від першої години після входу. Потрібно ≥ 480 барів. → {r10, r14, r10x}."""
    if len(C) < 2 * H10: return None
    risk = e - sl
    if risk <= 0: return None

    def run(n: int, s_: float, start: int = 0, e_: float = e) -> tuple:
        for j in range(start, min(len(C), n)):
            if L[j] <= s_: return (s_ - e_) / risk, j
            if H[j] >= tp: return (tp - e_) / risk, j
        j = min(len(C), n) - 1; return (C[j] - e_) / risk, -1

    r10, end10 = run(H10, sl); r14, _ = run(H14, sl)
    if end10 >= 0 or r10 < 1.0: r10x = r10
    else: r10x, _ = run(2 * H10, e + 0.5 * risk, start=H10)
    return {"r10": r10, "r14": r14, "r10x": r10x}


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на годину: додати нові надіслані СВІНГ і порахувати ті, яким уже 20 діб. → скільки пораховано."""
    if not enabled(): return 0
    now = time.time() if now is None else now; hk = int(now // 3600)
    if hk <= _LAST["h"] or now - hk * 3600 < 150: return 0
    _LAST["h"] = hk; n = 0
    from office_bridge import _execute, _fetchall
    import office_day_levels as ol
    _execute(db, DDL, ())
    for sid, sym, d, e, sl, tj, cts in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl, s.targets_json, s.confirm_ts FROM br_test_signal s WHERE s.sig_id LIKE 'SW|%' "
                                                 "AND s.msg_id > 0 AND NOT EXISTS (SELECT 1 FROM sw_hold_shadow h WHERE h.sig_id = s.sig_id)", ()):
        try: tp = float((json.loads(tj or "[]") or [{}])[0].get("p") or 0)
        except Exception: tp = 0.0
        if not tp: continue
        _execute(db, "INSERT INTO sw_hold_shadow(sig_id, symbol, side, t0, entry, sl, tp, status, created_ts) VALUES (?,?,?,?,?,?,?,'WAIT',?) ON CONFLICT DO NOTHING",
                 (sid, sym, 1 if d == "LONG" else -1, float(cts) + 14400, float(e), float(sl), tp, now))
    for sid, sym, side, t0, e, sl, tp in _fetchall(db, "SELECT sig_id, symbol, side, t0, entry, sl, tp FROM sw_hold_shadow WHERE status = 'WAIT' AND t0 <= ?", (now - 2 * H10 * 3600 - 3600,)):
        try:
            rows = fetch(sym, "1h", 1000, closed_only=True)
            if not isinstance(rows, list) or not rows: continue
            bars = [(ol._ts(r), float(r["high"]), float(r["low"]), float(r["close"])) for r in rows if ol._ts(r) >= float(t0)]
            if not bars or bars[0][0] - float(t0) > 3600:
                if now - float(t0) > 35 * 86400: _execute(db, "UPDATE sw_hold_shadow SET status = 'GAP' WHERE sig_id = ?", (sid,))
                continue
            sd = int(side); H = [sd * (b[1] if sd > 0 else b[2]) for b in bars]; L = [sd * (b[2] if sd > 0 else b[1]) for b in bars]; C = [sd * b[3] for b in bars]
            r = results(H, L, C, sd * float(e), sd * float(sl), sd * float(tp))
            if r is None: continue
            _execute(db, "UPDATE sw_hold_shadow SET r10 = ?, r14 = ?, r10x = ?, status = 'DONE' WHERE sig_id = ?", (r["r10"], r["r14"], r["r10x"], sid)); n += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[sw-hold] {sid}: {type(exc).__name__}: {exc}", flush=True)
    return n


def summary(db: str, risk_usd: float = 10.0) -> Optional[Dict[str, Any]]:
    """Звірка: скільки дали б три способи на однакових угодах."""
    try:
        from office_bridge import _execute, _fetchall
        _execute(db, DDL, ())
        rs = _fetchall(db, "SELECT symbol, side, t0, r10, r14, r10x, status FROM sw_hold_shadow ORDER BY t0 DESC", ())
        if not rs: return None
        done = [r for r in rs if r[6] == "DONE"]
        s = lambda k: round(risk_usd * sum(float(r[k]) for r in done), 1)
        return {"n": len(rs), "done": len(done), "wait": sum(1 for r in rs if r[6] == "WAIT"), "usd10": s(3), "usd14": s(4), "usd10x": s(5)}
    except Exception:  # noqa: BLE001
        return None

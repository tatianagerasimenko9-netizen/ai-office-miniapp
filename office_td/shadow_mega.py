"""ТИХИЙ ЖУРНАЛ (shadow) · «SHORT після мегазлету» (MEGA). Нічого не надсилає і не відкриває: лише записує гіпотетичні угоди в sw_shadow (kind='MEGA_A' / 'MEGA_C').
Згода власниці 13.12.2026 («Так» на тихий запис після розбору FIGHT). Ідея — ЗОВНІШНЄ (продаж після пампу), числа — наші (ГІПОТЕЗА), як у перевірці mega.py (журнал, розділ EV):
 раз на добу (після 00:10 UTC, за ЗАКРИТИМИ денними свічками) по всіх USDT-ф'ючерсах з обігом ≥ $5 млн за добу:
 старт злету = перший день за останні 20, коли закриття ≥ 5 × мінімум закриттів за 30 днів і обіг дня ≥ $5 млн;
 вхід = закриття вчорашнього дня, якщо від старту минуло 8–19 днів і ціна 70–90% від піку (макс. high від дня перед стартом);
 MEGA_A: стоп = пік × 1,05, ціль = вхід × 0,6; MEGA_C: стоп = вхід × 1,5, ціль = вхід × 0,5; утримання 30 днів, стоп першим, комісія 0,15%.
 Одна подія на монету на 40 днів. Історія 2022–26 (891 ф'ючерс, 50 подій): A +$1,49 / угоду (54% у плюсі, 2026 −$3,81), C +$1,58 (64%) — НЕ ПІДТВЕРДЖЕНО.
Вимкнути: MEGA_SHADOW=0."""
from __future__ import annotations

import os
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import numpy as np

KINDS = {"MEGA_A": None, "MEGA_C": None}
HOLD = 30; DAY = 86400; FEE = 0.0015; MIN_QV = 5e6; X = 5.0; GAP = 40
RETRY_S = 1800; _LAST_TRY = 0.0; _DONE_DAY = 0.0; _BUSY = threading.Lock()


def enabled() -> bool:
    return os.getenv("MEGA_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def _tickers() -> List[Dict[str, Any]]:
    from office_market_data import _http_get_json
    raw = _http_get_json("https://fapi.binance.com/fapi/v1/ticker/24hr", {})
    return raw if isinstance(raw, list) else []


def _klines(sym: str, n: int = 45) -> Optional[Dict[str, np.ndarray]]:
    """Денні свічки напряму через REST (без WebSocket-підписки на сотні монет); лише закриті дні."""
    from office_market_data import _http_get_json
    raw = _http_get_json("https://fapi.binance.com/fapi/v1/klines", {"symbol": sym, "interval": "1d", "limit": n})
    if not isinstance(raw, list) or not raw: return None
    now = time.time(); rows = [r for r in raw if float(r[0]) / 1000 + DAY <= now]
    if len(rows) < 12: return None
    a = np.array([[float(r[0]) / 1000, float(r[2]), float(r[3]), float(r[4]), float(r[7])] for r in rows])
    return {"t": a[:, 0], "h": a[:, 1], "l": a[:, 2], "c": a[:, 3], "qv": a[:, 4]}


def candidate(b: Dict[str, np.ndarray]) -> Optional[Dict[str, float]]:
    """Умова входу на ОСТАННЬОМУ закритому дні або None (як у перевірці: старт ×5 від 30-денного мінімуму, 8–19 днів тому, ціна 70–90% від піку)."""
    t, h, c, qv = b["t"], b["h"], b["c"], b["qv"]; n = len(c); j = n - 1
    for i in range(max(10, j - 19), j - 7):
        lo = float(np.min(c[max(0, i - 29):i + 1]))
        if lo > 0 and c[i] >= X * lo and qv[i] >= MIN_QV:
            pk = float(np.max(h[i - 1:j + 1])); e = float(c[j])
            if 0.7 * pk <= e <= 0.9 * pk:
                return {"entry": e, "peak": pk, "start_ts": float(t[i]), "mult": float(c[i] / lo)}
            return None                                   # перший старт у вікні вирішує (як у перевірці)
    return None


def _resolve(db: str, sym: str, b: Dict[str, np.ndarray]) -> None:
    from office_bridge import _execute, _fetchall
    t, h, l, c = b["t"], b["h"], b["l"], b["c"]
    for sid, kind, bar_ts, e, sl, tp in _fetchall(db, "SELECT sid, kind, bar_ts, entry, sl, tp FROM sw_shadow WHERE kind IN ('MEGA_A','MEGA_C') AND symbol = ? AND status = 'OPEN'", (sym,)):
        risk = abs(sl - e); idx = [i for i in range(len(t)) if t[i] > bar_ts][:HOLD]; res = None
        for i in idx:
            if h[i] >= sl: res = ("SL", -1.0, sl, t[i]); break
            if l[i] <= tp: res = ("TP", (e - tp) / risk, tp, t[i]); break
        if res is None and len(idx) >= HOLD: i = idx[-1]; res = ("TIME", (e - c[i]) / risk, float(c[i]), t[i])
        if res: _execute(db, "UPDATE sw_shadow SET status = ?, r = ?, exit_px = ?, exit_ts = ? WHERE sid = ?", (res[0], float(res[1]) - FEE * e / risk, float(res[2]), float(res[3]) + DAY, sid))


def run(db: str, now: float, tick: Callable = _tickers, kl: Callable = _klines) -> int:
    """Один денний прохід: закрити завершені угоди, записати нові. Повертає кількість нових записів."""
    from office_bridge import _execute, _fetchall, _fetchone
    from office_td.shadow_wave import DDL
    _execute(db, DDL, ())
    syms = [str(x.get("symbol")) for x in tick() if str(x.get("symbol", "")).endswith("USDT") and float(x.get("quoteVolume") or 0) >= MIN_QV]
    opn = [r[0] for r in _fetchall(db, "SELECT DISTINCT symbol FROM sw_shadow WHERE kind IN ('MEGA_A','MEGA_C') AND status = 'OPEN'", ())]
    new = 0
    for sym in dict.fromkeys(opn + syms):
        b = None
        if kl is _klines: time.sleep(0.5)                    # 16.12.2026: повільно, ~2 запити/с — не додавати піків до ліміту IP
        for k in range(3):                                   # пауза ваги Binance → почекати і повторити (окремий потік, сканів не гальмує)
            try: b = kl(sym); break
            except Exception:  # noqa: BLE001
                time.sleep(5 * (k + 1) if kl is _klines else 0)
        if not b: continue
        _resolve(db, sym, b)
        cd = candidate(b)
        if not cd or _fetchone(db, "SELECT 1 FROM sw_shadow WHERE kind IN ('MEGA_A','MEGA_C') AND symbol = ? AND bar_ts > ? LIMIT 1", (sym, float(b["t"][-1]) - GAP * DAY)): continue
        e = cd["entry"]; bar = float(b["t"][-1])
        for kind, sl, tp in (("MEGA_A", cd["peak"] * 1.05, e * 0.6), ("MEGA_C", e * 1.5, e * 0.5)):
            sid = f"{kind}|{sym}|SHORT|{int(bar)}"
            _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (sid, kind, sym, "SHORT", bar, e, sl, tp, now))
        new += 1
        print(f"[mega-shadow] {sym} SHORT {e:.6g}: злет ×{cd['mult']:.1f}, пік {cd['peak']:.6g} (тихий журнал, без повідомлень)", flush=True)
    return new


def _set_done(day0: float) -> None:
    global _DONE_DAY
    _DONE_DAY = day0


def cycle(db: str, now: Optional[float] = None) -> bool:
    """Викликається з фонового потоку; раз на добу (після 00:10 UTC) запускає прохід в окремому потоці, щоб не гальмувати скани."""
    global _LAST_TRY
    if not enabled(): return False
    now = time.time() if now is None else now; day0 = now // DAY * DAY
    if now - day0 < 600 or now - _LAST_TRY < RETRY_S or _BUSY.locked(): return False
    if _DONE_DAY == day0: return False                       # сьогодні вже був успішний прохід; збій → повтор через 30 хв
    _LAST_TRY = now
    try:                                                     # 16.12.2026: перезапуск сервера не повторює денний прохід (~300 запитів до Binance)
        from office_bridge import _execute, _fetchone
        _execute(db, "CREATE TABLE IF NOT EXISTS mega_shadow_run (day DOUBLE PRECISION PRIMARY KEY)", ())
        if _fetchone(db, "SELECT 1 FROM mega_shadow_run WHERE day = ?", (float(day0),)): _set_done(day0); return False
    except Exception:  # noqa: BLE001
        pass

    def _go() -> None:
        with _BUSY:
            try:
                n = run(db, now); _set_done(day0)
                try:
                    from office_bridge import _execute
                    _execute(db, "INSERT INTO mega_shadow_run(day) VALUES (?) ON CONFLICT DO NOTHING", (float(day0),))
                except Exception:  # noqa: BLE001
                    pass
                print(f"[mega-shadow] денний прохід: нових {n}", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[mega-shadow] {type(exc).__name__}: {exc}", flush=True)
    threading.Thread(target=_go, name="mega-shadow", daemon=True).start()
    return True

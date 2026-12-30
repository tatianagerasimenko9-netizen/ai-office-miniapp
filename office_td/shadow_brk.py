"""ТИХИЙ ЖУРНАЛ (shadow) · «пробійний бар з довгого боковика» (BRK). Нічого не надсилає і не відкриває: лише записує гіпотетичні угоди в sw_shadow.
Згода власниці 30.12.2026 («Так» на тихий запис двох пробійних барів; журнал GY, перевірка all_lab v68).
Джерела напряму: Герчик — пробій рівня проторговки за закриттям, паранормальна свічка ≥ 2× середнього, R:R ≥ 3:1, технічний стоп.
Числа 60 днів / ×1,6 / 5 днів / 0,5% — ГІПОТЕЗА нашої автоматизації (записані до перевірки).
 Раз на добу (після 00:10 UTC, за ЗАКРИТИМИ денними свічками) по 42 крипто-монетах СВІНГу (ті самі, що в перевірці):
 боковик = 60 днів до бару, максимум / мінімум ≤ 1,6; пробійний бар = розмах ≥ 2× середнього розмаху 5 попередніх днів і закриття за межею боковика.
 BRK_S (SHORT, закриття нижче мінімуму боковика): вхід = закриття, стоп = максимум бару × 1,005, ціль 3R, до 60 днів.
   На історії 2022–26: 251 угода, +$6,23 на угоду, 57% у плюсі (2022–24 +$3,42, 2025–26 +$9,50; 2024 −$1,27).
 BRK_L (LONG, закриття вище максимуму боковика): вхід = закриття, стоп = верх боковика × 0,995, ціль 10R, до 120 днів.
   На історії: 252 угоди, +$7,51 на угоду, 17% у плюсі (2022–24 +$9,94, 2025–26 +$3,13).
 Стоп першим, комісія+проковзування 0,15%. Після запису в той самий бік по монеті 5 днів нових не пишемо (як у перевірці).
Вимкнути: BRK_SHADOW=0."""
from __future__ import annotations

import os
import threading
import time
from typing import Callable, Dict, Optional

import numpy as np

DAY = 86400; FEE = 0.0015; BOX = 60; HMAX = 1.6; GAP = 5
KINDS = {"BRK_S": (-1, 3.0, 60), "BRK_L": (1, 10.0, 120)}          # бік, ціль у R, днів утримання
RETRY_S = 1800; _LAST_TRY = 0.0; _DONE_DAY = 0.0; _BUSY = threading.Lock()


def enabled() -> bool:
    return os.getenv("BRK_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def symbols() -> tuple:
    from office_td.swing import EXTRA_CRYPTO
    return ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "BNBUSDT", "LTCUSDT", "DOTUSDT", "ATOMUSDT") + tuple(EXTRA_CRYPTO)


def _klines(sym: str, n: int = 200) -> Optional[Dict[str, np.ndarray]]:
    """Денні свічки через REST (42 монети раз на добу); лише закриті дні."""
    from office_market_data import _http_get_json
    raw = _http_get_json("https://fapi.binance.com/fapi/v1/klines", {"symbol": sym, "interval": "1d", "limit": n})
    if not isinstance(raw, list) or not raw: return None
    now = time.time(); rows = [r for r in raw if float(r[0]) / 1000 + DAY <= now]
    if len(rows) < BOX + 6: return None
    a = np.array([[float(r[0]) / 1000, float(r[2]), float(r[3]), float(r[4])] for r in rows])
    return {"t": a[:, 0], "h": a[:, 1], "l": a[:, 2], "c": a[:, 3]}


def candidate(b: Dict[str, np.ndarray]) -> Dict[str, Dict[str, float]]:
    """Умови на ОСТАННЬОМУ закритому дні: {kind: {entry, sl, tp}} (порожньо — нічого)."""
    h, l, c = b["h"], b["l"], b["c"]; j = len(c) - 1
    if j < BOX + 5: return {}
    bhi = float(np.max(h[j - BOX:j])); blo = float(np.min(l[j - BOX:j])); ar5 = float(np.mean(h[j - 5:j] - l[j - 5:j]))
    if not (blo > 0 and bhi / blo <= HMAX and ar5 > 0 and h[j] - l[j] >= 2 * ar5): return {}
    out = {}; e = float(c[j])
    for kind, (sd, tr, _) in KINDS.items():
        if sd < 0 and e < blo: sl = float(h[j]) * 1.005
        elif sd > 0 and e > bhi: sl = bhi * 0.995
        else: continue
        risk = sd * (e - sl)
        if not risk > 0 or risk / e > 0.5: continue
        out[kind] = {"entry": e, "sl": sl, "tp": e + sd * tr * risk, "box_hi": bhi, "box_lo": blo}
    return out


def _resolve(db: str, sym: str, b: Dict[str, np.ndarray]) -> None:
    from office_bridge import _execute, _fetchall
    t, h, l, c = b["t"], b["h"], b["l"], b["c"]
    for sid, kind, bar_ts, e, sl, tp in _fetchall(db, "SELECT sid, kind, bar_ts, entry, sl, tp FROM sw_shadow WHERE kind IN ('BRK_S','BRK_L') AND symbol = ? AND status = 'OPEN'", (sym,)):
        sd, _, hold = KINDS[kind]; risk = sd * (e - sl); idx = [i for i in range(len(t)) if t[i] > bar_ts][:hold]; res = None
        for i in idx:
            if (l[i] <= sl) if sd > 0 else (h[i] >= sl): res = ("SL", -1.0, sl, t[i]); break
            if (h[i] >= tp) if sd > 0 else (l[i] <= tp): res = ("TP", sd * (tp - e) / risk, tp, t[i]); break
        if res is None and len(idx) >= hold: i = idx[-1]; res = ("TIME", sd * (float(c[i]) - e) / risk, float(c[i]), t[i])
        if res: _execute(db, "UPDATE sw_shadow SET status = ?, r = ?, exit_px = ?, exit_ts = ? WHERE sid = ?", (res[0], float(res[1]) - FEE * e / risk, float(res[2]), float(res[3]) + DAY, sid))


def run(db: str, now: float, kl: Callable = _klines, syms: Optional[tuple] = None) -> int:
    """Один денний прохід: закрити завершені угоди, записати нові. Повертає кількість нових записів."""
    from office_bridge import _execute, _fetchone
    from office_td.shadow_wave import DDL
    _execute(db, DDL, ())
    new = 0
    for sym in (syms or symbols()):
        b = None
        if kl is _klines: time.sleep(0.5)                    # повільно, ~2 запити/с — не додавати піків до ліміту IP
        for k in range(3):
            try: b = kl(sym); break
            except Exception:  # noqa: BLE001
                time.sleep(5 * (k + 1) if kl is _klines else 0)
        if not b: continue
        _resolve(db, sym, b)
        bar = float(b["t"][-1])
        for kind, cd in candidate(b).items():
            if _fetchone(db, "SELECT 1 FROM sw_shadow WHERE kind = ? AND symbol = ? AND bar_ts >= ? LIMIT 1", (kind, sym, bar - GAP * DAY)): continue
            d = "LONG" if KINDS[kind][0] > 0 else "SHORT"; sid = f"{kind}|{sym}|{d}|{int(bar)}"
            _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (sid, kind, sym, d, bar, cd["entry"], cd["sl"], cd["tp"], now))
            new += 1
            print(f"[brk-shadow] {sym} {d} {cd['entry']:.6g}: пробійний бар з боковика {cd['box_lo']:.6g}–{cd['box_hi']:.6g} (тихий журнал, без повідомлень)", flush=True)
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
    if _DONE_DAY == day0: return False
    _LAST_TRY = now
    try:                                                     # перезапуск сервера не повторює денний прохід
        from office_bridge import _execute, _fetchone
        _execute(db, "CREATE TABLE IF NOT EXISTS brk_shadow_run (day DOUBLE PRECISION PRIMARY KEY)", ())
        if _fetchone(db, "SELECT 1 FROM brk_shadow_run WHERE day = ?", (float(day0),)): _set_done(day0); return False
    except Exception:  # noqa: BLE001
        pass

    def _go() -> None:
        with _BUSY:
            try:
                n = run(db, now); _set_done(day0)
                try:
                    from office_bridge import _execute
                    _execute(db, "INSERT INTO brk_shadow_run(day) VALUES (?) ON CONFLICT DO NOTHING", (float(day0),))
                except Exception:  # noqa: BLE001
                    pass
                print(f"[brk-shadow] денний прохід: нових {n}", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[brk-shadow] {type(exc).__name__}: {exc}", flush=True)
    threading.Thread(target=_go, name="brk-shadow", daemon=True).start()
    return True

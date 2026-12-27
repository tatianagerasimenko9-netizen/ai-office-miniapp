"""ТИХИЙ ЗАПИС СТАКАНУ (згода власниці 05.12.2026: «почни записувати кожні 15 хвилин і щотижня звітуй, що це може дати»; журнал DM).
Ідея — ЗОВНІШНЄ (пост «заявки на свічках добре показують себе в падінні, особливо на 15 хв»; автор: індикатор у роботі, потрібні тести). Нічого не надсилає і на сигнали не впливає.
Раз на 15 хв для кожної монети з BOOK_SYMBOLS: Binance GET /fapi/v1/depth limit=1000 (вага 20), заявки групуємо в «кошики» по 0,1% ціни, зберігаємо 8 найбільших кошиків
на купівлю і 8 на продаж (сума в USDT) + рядок side='M' з серединою ціни і межами, які видно в стакані (у BTC 1000 рівнів — лише ≈ ±0,2% від ціни; у дрібних монет — ширше).
Таблиця book_walls; зберігаємо 120 днів. Вимкнути: BOOK_SHADOW=0."""
from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

DDL = """CREATE TABLE IF NOT EXISTS book_walls (
    ts DOUBLE PRECISION NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL, price DOUBLE PRECISION NOT NULL, usd DOUBLE PRECISION NOT NULL,
    mid DOUBLE PRECISION, lo DOUBLE PRECISION, hi DOUBLE PRECISION)"""
DEFAULT = "BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,DOGEUSDT,ADAUSDT,AVAXUSDT,LINKUSDT,BNBUSDT,LTCUSDT,DOTUSDT,ATOMUSDT,NEARUSDT"
SLOT = 900; OFFSET = int(os.getenv("BOOK_OFFSET", "420") or 420); TOP = 8; BUCKET = 0.001; KEEP_DAYS = 120
_LAST = {"slot": 0, "clean": 0}


def enabled() -> bool:
    return os.getenv("BOOK_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def symbols() -> List[str]:
    return [x.strip().upper() for x in os.getenv("BOOK_SYMBOLS", DEFAULT).split(",") if x.strip()]


def walls(raw: Dict[str, Any], top: int = TOP, bucket: float = BUCKET) -> Optional[Dict[str, Any]]:
    """raw — відповідь depth {bids: [[p, q]...], asks: [...]} → {mid, lo, hi, bids: [(ціна кошика, usd)], asks: [...]}; кошики по bucket × середина."""
    try:
        bids = [(float(p), float(q)) for p, q in raw.get("bids") or []]; asks = [(float(p), float(q)) for p, q in raw.get("asks") or []]
    except Exception:  # noqa: BLE001
        return None
    if not bids or not asks: return None
    mid = (bids[0][0] + asks[0][0]) / 2.0; step = mid * bucket
    if not (mid > 0 and step > 0): return None

    def agg(rows: list, down: bool) -> list:
        g: Dict[int, float] = {}
        for p, q in rows:
            k = int((p - mid) // step) if not down else -int((mid - p) // step)
            g[k] = g.get(k, 0.0) + p * q
        best = sorted(g.items(), key=lambda kv: -kv[1])[:top]
        return [(round(mid + (k + (0.5 if not down else -0.5)) * step, 10), round(v, 2)) for k, v in best]
    return {"mid": mid, "lo": bids[-1][0], "hi": asks[-1][0], "bids": agg(bids, True), "asks": agg(asks, False)}


def cycle(db: str, now: Optional[float] = None, get=None) -> int:
    """Раз на 15 хв, через OFFSET с (типово 7 хв) після початку слоту — щоб не збігатись зі свічками на початку слоту, коли офіс ставить власну паузу ваги (звіт стакану №3, журнал GP; згода власниці 27.12.2026). get(url, params) → dict; за замовчуванням — office_market_data._http_get_json (з його захистом від лімітів). → скільки монет записано."""
    if not enabled(): return 0
    now = time.time() if now is None else now; slot = int(now // SLOT)
    if slot <= _LAST["slot"] or now - slot * SLOT < OFFSET: return 0
    _LAST["slot"] = slot
    from office_bridge import _execute
    _execute(db, DDL, ())
    if get is None:
        import office_market_data as md
        get = lambda url, params: md._http_get_json(url, params, scope="depth")
    n = 0; ts = float(slot * SLOT + OFFSET)
    for sym in symbols():
        try:
            w = walls(get("https://fapi.binance.com/fapi/v1/depth", {"symbol": sym, "limit": 1000}))
            if not w: continue
            _execute(db, "INSERT INTO book_walls(ts, symbol, side, price, usd, mid, lo, hi) VALUES (?,?,?,?,?,?,?,?)", (ts, sym, "M", w["mid"], 0.0, w["mid"], w["lo"], w["hi"]))
            for side, rows in (("B", w["bids"]), ("A", w["asks"])):
                for p, v in rows: _execute(db, "INSERT INTO book_walls(ts, symbol, side, price, usd, mid, lo, hi) VALUES (?,?,?,?,?,?,?,?)", (ts, sym, side, p, v, None, None, None))
            n += 1; time.sleep(0.3)
        except Exception as exc:  # noqa: BLE001
            print(f"[book] {sym}: {type(exc).__name__}: {exc}", flush=True)
    if now - _LAST["clean"] > 86400:
        _LAST["clean"] = now
        try: _execute(db, "DELETE FROM book_walls WHERE ts < ?", (now - KEEP_DAYS * 86400,))
        except Exception: pass
    print(f"[book] стакан записано: {n} монет", flush=True)
    return n

"""Ціни всіх USDT-ф'ючерсів одним WebSocket-потоком Binance (`!markPrice@arr@1s`) — для карток і Звірки, без REST.

Навіщо (16.12.2026): Binance забанив IP сервера (418) на ~2,5 год — REST `ticker/price` не працює, і картки показували «ціна оновлюється».
WebSocket-потоки під бан REST не потрапляють і ваги не витрачають. Ціна — mark price (те, за чим Binance рахує ліквідацію; від останньої угоди відрізняється на соті частки відсотка).
Лише читання; ордерів немає. Вимкнути: OFFICE_WS_MARK=0."""
from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from typing import Dict, Optional, Tuple

_LOCK = threading.Lock()
_PX: Dict[str, Tuple[float, float]] = {}            # символ → (ціна, час оновлення)
_STATE = {"connected": False, "last_msg": 0.0, "connects": 0, "errors": 0, "last_error": None}
_THREAD: Optional[threading.Thread] = None
STREAM = "!markPrice@arr@1s"


def enabled() -> bool:
    return os.getenv("OFFICE_WS_MARK", "1").strip().lower() in ("1", "true", "yes", "on")


def _bases():
    try:
        from office_ws_klines import _bases as kb
        return kb()
    except Exception:  # noqa: BLE001
        return ["wss://fstream.binance.com/market/stream", "wss://fstream.binance.com/stream"]


def _apply(msg: object) -> int:
    data = msg.get("data") if isinstance(msg, dict) else None
    if not isinstance(data, list): return 0
    now = time.time(); n = 0
    with _LOCK:
        for x in data:
            try:
                s = str(x["s"]); p = float(x["p"])
            except (KeyError, TypeError, ValueError):
                continue
            if p > 0: _PX[s] = (p, now); n += 1
        if n: _STATE["last_msg"] = now
    return n


async def _session(url: str) -> int:
    import aiohttp
    got = 0
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=15)) as sess:
        async with sess.ws_connect(f"{url}?streams={STREAM}", heartbeat=20.0, max_msg_size=0) as ws:
            _STATE.update(connected=True); _STATE["connects"] += 1
            print(f"[ws-mark] підключено {url}", flush=True)
            while True:
                m = await ws.receive(timeout=30)
                if m.type != aiohttp.WSMsgType.TEXT: break
                try: got += _apply(json.loads(m.data))
                except ValueError: continue
    return got


def _main() -> None:
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    i, backoff = 0, 1.0
    while True:
        url = _bases()[i % len(_bases())]; t0 = time.time(); got = 0
        try:
            got = loop.run_until_complete(_session(url))
        except Exception as exc:  # noqa: BLE001
            _STATE["errors"] += 1; _STATE["last_error"] = f"{type(exc).__name__}: {exc}"[:200]
        _STATE["connected"] = False
        if not got: i += 1                                  # адреса не дала цін — пробуємо іншу
        time.sleep(backoff); backoff = 1.0 if time.time() - t0 > 60 else min(backoff * 2, 120.0)


def ensure() -> None:
    global _THREAD
    if not enabled() or (_THREAD and _THREAD.is_alive()): return
    _THREAD = threading.Thread(target=_main, name="ws-mark", daemon=True); _THREAD.start()


def prices(max_age: float = 15.0) -> Dict[str, float]:
    """Свіжі ціни (не старші за max_age секунд); порожньо, якщо потік не працює."""
    ensure(); now = time.time()
    with _LOCK:
        return {s: p for s, (p, t) in _PX.items() if now - t <= max_age}


def stats() -> Dict[str, object]:
    with _LOCK:
        return {**_STATE, "symbols": len(_PX), "age_sec": round(time.time() - _STATE["last_msg"], 1) if _STATE["last_msg"] else None}

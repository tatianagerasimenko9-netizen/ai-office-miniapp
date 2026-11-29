"""Живий аналітик Офісу: короткі нагадування ПРО ДІЮ по відкритих угодах (рішення власниці 29.11.2026; вигляд і канал — Telegram + апка — погоджено).
Лише підказки: Офіс ордерів не відкриває і не закриває, ризик і гейти не змінює. Рішення завжди за власницею.

ПРАВИЛО 1 — «Зафіксуйте половину» (журнал CK / CM, розділ H; ГІПОТЕЗА, наша автоматизація):
  подія  : щойно закрита година BTC уперше за день торкнулась сильної денної зони Офісу (office_day_levels.find_levels; touch ≥ 10 або w ≥ 3)
           знизу (стеля) або зверху (підлога) — те саме визначення, що в signal_life_lab.btc_events;
  кому   : активні угоди, для яких це «стіна попереду» (LONG і стеля; SHORT і підлога) і які ЗАРАЗ у плюсі:
           ІНТРАДЕЙ — будь-який плюс (на історії 2024–2026 закриття тут не гірше за утримання: −$1,38 на користь закриття, 2 роки з 3);
           СВІНГ    — лише плюс більше $10 (1R) (−$0,23, 2 періоди з 3); менший плюс — на історії вигідніше тримати (+$1,21 в усі періоди), тому не згадуємо;
           ПРОБІЙ, ВІДСКОК — не згадуємо (утримання краще або даних мало).
  текст  : дія → угоди з поточним плюсом у $ → що робити з рештою → причина одним рядком.
Одна подія = одне повідомлення (ключ: день + рівень + бік). Вимкнути все: ADVICE=0. Telegram: ADVICE_TG=1 (типово 0 — вмикається окремо на worker)."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional

DDL = """CREATE TABLE IF NOT EXISTS office_advice (
    key TEXT PRIMARY KEY, ts DOUBLE PRECISION NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL, items_json TEXT, sent INTEGER NOT NULL DEFAULT 0, created_ts DOUBLE PRECISION NOT NULL)"""
_LAST_HOUR = 0
_DAYS: Dict[str, Any] = {"ts": 0.0, "rows": None}
RISK_USD = 10.0


def _on(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


def enabled() -> bool:
    return _on("ADVICE", "1")


def _px(x: float) -> str:
    s = f"{x:,.0f}" if x >= 1000 else (f"{x:.2f}" if x >= 10 else f"{x:.4g}")
    return s.replace(",", " ").replace(".", ",")


def btc_wall(days: List[Dict[str, float]], h1: List[List[float]]) -> Optional[Dict[str, Any]]:
    """Остання закрита година BTC торкнулась сильної зони: +1 стеля (підійшли знизу), −1 підлога (підійшли зверху). h1: [t, o, h, l, c]."""
    import office_day_levels as ol
    if len(days) < 60 or len(h1) < 2: return None
    pc, hi, lo = h1[-2][4], h1[-1][2], h1[-1][3]
    for z in ol.find_levels(days):
        if not (z["touch"] >= 10 or z["w"] >= 3): continue
        if pc < z["lo"] and hi >= z["lo"]: return {"k": 1, "level": float(z["lo"]), "lo": float(z["lo"]), "hi": float(z["hi"]), "touch": int(z["touch"]), "ts": float(h1[-1][0]) + 3600}
        if pc > z["hi"] and lo <= z["hi"]: return {"k": -1, "level": float(z["hi"]), "lo": float(z["lo"]), "hi": float(z["hi"]), "touch": int(z["touch"]), "ts": float(h1[-1][0]) + 3600}
    return None


def pick(rows: List[Dict[str, Any]], prices: Dict[str, float], k: int) -> List[Dict[str, Any]]:
    """Активні угоди зі «стіною попереду» в плюсі. rows: sig_id, symbol, direction, entry, sl. → [{sym, dir, usd, strat}] за спаданням плюса."""
    out = []
    for r in rows:
        sid = str(r["sig_id"]); side = 1 if r["direction"] == "LONG" else -1
        if side != k or not sid.startswith(("TD|", "SW|")): continue
        px = prices.get(r["symbol"]); entry, sl = float(r["entry"]), float(r["sl"]); risk = abs(entry - sl)
        if px is None or risk <= 0: continue
        usd = RISK_USD * side * (px - entry) / risk
        if usd >= (0.5 if sid.startswith("TD|") else RISK_USD + 0.01):
            out.append({"sig_id": sid, "sym": r["symbol"].replace("USDT", ""), "dir": r["direction"], "usd": usd, "strat": "ІНТРАДЕЙ" if sid.startswith("TD|") else "СВІНГ"})
    return sorted(out, key=lambda x: -x["usd"])


def fix_text(items: List[Dict[str, Any]], k: int, level: float) -> str:
    """Вигляд погоджено власницею 29.11.2026: дія → угоди → що з рештою → причина."""
    rows = "\n".join(f"• {x['sym']} {'лонг' if x['dir'] == 'LONG' else 'шорт'} — зараз +${x['usd']:.0f}" for x in items[:12])       # кожна угода окремим рядком (прохання власниці: «хоп-хоп-хоп і зробила»)
    return ("⚠️ Зафіксуйте половину:\n\n" + rows + "\n\nДругу половину тримайте.\nStop Loss і Take Profit не міняйте.\n\n"
            f"Причина: біткоїн дійшов до {'стелі' if k > 0 else 'підлоги'} {_px(level)}.")           # без розмітки: текстові повідомлення Офісу йдуть без parse_mode


def step(db: str, fetch: Callable, now: Optional[float] = None) -> Optional[str]:
    """Раз на годину після закриття свічки BTC. Записує пораду в office_advice (для апки й Telegram). Повертає ключ нової поради або None. Ніколи не кидає."""
    global _LAST_HOUR
    if not enabled(): return None
    now = time.time() if now is None else now; hk = int(now // 3600)
    if hk <= _LAST_HOUR or now - hk * 3600 < 75: return None
    _LAST_HOUR = hk
    try:
        from office_bridge import _execute, _fetchall, _fetchone
        import office_day_levels as ol
        _execute(db, DDL, ())
        if not _DAYS["rows"] or now - _DAYS["ts"] > 6 * 3600:
            rows = fetch("BTCUSDT", "1d", 800, closed_only=True)
            if not isinstance(rows, list) or len(rows) < 60: return None
            _DAYS.update({"ts": now, "rows": [{"t": ol._ts(r), "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])} for r in rows]})
        rows = fetch("BTCUSDT", "1h", 5, closed_only=True)
        if not isinstance(rows, list) or len(rows) < 2: return None
        h1 = [[ol._ts(r), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])] for r in rows]
        if h1[-1][0] + 3600 != hk * 3600: return None                                        # лише щойно закрита година
        w = btc_wall(_DAYS["rows"], h1)
        if not w: return None
        key = f"FIX|{time.strftime('%Y-%m-%d', time.gmtime(now))}|{w['level']:.8g}|{w['k']}"
        if _fetchone(db, "SELECT 1 FROM office_advice WHERE key = ?", (key,)): return None
        act = []
        for sid, sym, d, entry, sl in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl FROM br_test_signal s WHERE s.status = 'SENT' AND (s.sig_id LIKE 'TD|%' OR s.sig_id LIKE 'SW|%') "
                                                   "AND EXISTS (SELECT 1 FROM br_test_event e WHERE e.sig_id = s.sig_id AND e.level = 'ENTRY')", ()):
            act.append({"sig_id": sid, "symbol": sym, "direction": d, "entry": entry, "sl": sl})
        prices: Dict[str, float] = {}
        for sym in {a["symbol"] for a in act if (1 if a["direction"] == "LONG" else -1) == w["k"]}:
            try:
                c = fetch(sym, "1m", 3, closed_only=True)
                if isinstance(c, list) and c: prices[sym] = float(c[-1]["close"])
            except Exception:  # noqa: BLE001
                pass
        items = pick(act, prices, w["k"])
        if not items:
            print(f"[advice] BTC {'стеля' if w['k'] > 0 else 'підлога'} {w['level']:.0f}: угод у плюсі зі стіною попереду немає", flush=True); return None
        _execute(db, "INSERT INTO office_advice(key, ts, kind, text, items_json, sent, created_ts) VALUES (?,?,?,?,?,0,?) ON CONFLICT DO NOTHING",
                 (key, w["ts"], "FIX", fix_text(items, w["k"], w["level"]), json.dumps(items, ensure_ascii=False), now))
        print(f"[advice] {key}: {len(items)} угод", flush=True)
        return key
    except Exception as exc:  # noqa: BLE001
        print(f"[advice] step: {type(exc).__name__}: {exc}", flush=True)
        return None


async def deliver(db: str, send: Callable, now: Optional[float] = None) -> int:
    """Worker: надіслати нові поради в Telegram (ADVICE_TG=1). Старші за 30 хв не надсилаємо — порада про дію має бути свіжою."""
    if not enabled() or not _on("ADVICE_TG", "0"): return 0
    from office_bridge import _execute, _fetchall
    now = time.time() if now is None else now; _execute(db, DDL, ()); n = 0
    for key, created, text in _fetchall(db, "SELECT key, created_ts, text FROM office_advice WHERE sent = 0 ORDER BY created_ts", ()):
        if now - float(created) > 1800: _execute(db, "UPDATE office_advice SET sent = 2 WHERE key = ?", (key,)); continue
        mid = await send(text, symbol="", direction="")
        if mid: _execute(db, "UPDATE office_advice SET sent = 1 WHERE key = ?", (key,)); n += 1
    return n


def recent(db: str, now: Optional[float] = None, hours: float = 4.0) -> List[Dict[str, Any]]:
    """Апка: поради за останні години (найновіша перша)."""
    if not enabled(): return []
    try:
        from office_bridge import _execute, _fetchall
        now = time.time() if now is None else now; _execute(db, DDL, ())
        return [{"key": k, "ts": float(t), "kind": kd, "text": tx, "age_min": int((now - float(c)) / 60)} for k, t, kd, tx, c in
                _fetchall(db, "SELECT key, ts, kind, text, created_ts FROM office_advice WHERE created_ts >= ? ORDER BY created_ts DESC", (now - hours * 3600,))]
    except Exception:  # noqa: BLE001
        return []

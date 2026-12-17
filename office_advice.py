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
Одна подія = одне повідомлення (ключ: день + рівень + бік). Вимкнути все: ADVICE=0. Telegram: ADVICE_TG=1 (типово 0 — вмикається окремо на worker).

ПРАВИЛО 2 — «Докупіть» (журнал CJ/CM, розділ F1; ГІПОТЕЗА): через 1 год (ІНТРАДЕЙ) / 4 год (СВІНГ) після сигналу, угода жива і вхід був,
  виконано ВСІ 3 ознаки за це вікно: BTC пішов у наш бік (> 0) · ринкові угоди в наш бік ≥ 50% («хто тисне», taker) · об'єм ≥ 1,2× від доби до сигналу.
  Дія: друга угода за поточною ціною, Stop Loss і Take Profit — ті самі ціни, ризик $10 від нової ціни. Історія: ІНТРАДЕЙ +$2,44, СВІНГ +$2,09 на докупівлю.
  Telegram: ADVICE_ADD_TG=1 (типово 0 — спершу показати текст власниці).
ПРАВИЛО 3 — «Повторний вхід» у СВІНГ (журнал CJ, E2; ГІПОТЕЗА): після Stop Loss протягом 3 діб ціна закрилась назад за ціною входу —
  вхід за поточною ціною, Stop Loss — за крайньою точкою після стопа (мінус 0,05 від першого ризику), Take Profit — той самий. Історія: +$1,66 на вхід.
  Тут — 5-хвилинні закриття замість хвилинних (ГІПОТЕЗА: наближення). Telegram: ADVICE_RE_TG=1 (типово 0).
ПРАВИЛО 4 — «Докупіть: натовп проти нас» у СВІНГ (журнал CT; згода власниці 01.12.2026; ГІПОТЕЗА): щогодини, поки угода СВІНГ жива, рахунки лонг/шорт Binance
  (globalLongShortAccountRatio, 5 хв) уперше вийшли за межу 20% крайніх ПРОТИ угоди (LONG — ratio < 1,379; SHORT — ratio > 2,973) → докупити $10 ризику за поточною ціною,
  Stop Loss і Take Profit ті самі. Історія 2021–2026: +$2,16 на докупівлю (плюс у кожному році; у випадкову годину −$0,72). Telegram: ADVICE_CROWD_TG (типово 1)."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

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
    rows = "\n".join(f"• {x['sym']} {x['dir']} — зараз +${x['usd']:.0f}" for x in items[:12])       # кожна угода окремим рядком (прохання власниці: «хоп-хоп-хоп і зробила»)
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
        for sid, sym, d, entry, sl in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl FROM br_test_signal s WHERE s.status = 'SENT' AND (s.msg_id IS NULL OR s.msg_id <> -1) AND (s.sig_id LIKE 'TD|%' OR s.sig_id LIKE 'SW|%') "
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


def _usd(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def _rows5(fetch: Callable, sym: str, n: int) -> List[List[float]]:
    """5-хвилинки: [t, h, l, c, volume, taker_buy]. Без taker_buy (резервне джерело) — порожньо."""
    import office_day_levels as ol
    r = fetch(sym, "5m", n, closed_only=True)
    if not isinstance(r, list): return []
    return [[ol._ts(x), float(x["high"]), float(x["low"]), float(x["close"]), float(x.get("volume") or 0), float(x.get("taker_buy", -1))] for x in r]


def add_signs(sym5: List[List[float]], btc5: List[List[float]], t0: float, t1: float, side: int) -> Optional[Dict[str, Any]]:
    """3 ознаки за вікно [t0, t1): BTC у наш бік, частка ринкових угод у наш бік, об'єм проти доби до t0. None — бракує даних."""
    pre = [x for x in sym5 if t0 - 86400 <= x[0] < t0]; win = [x for x in sym5 if t0 <= x[0] < t1]
    b0 = [x for x in btc5 if x[0] < t0]; b1 = [x for x in btc5 if x[0] < t1]
    if len(pre) < 200 or len(win) < (t1 - t0) / 300 - 1 or not b0 or not b1 or any(x[5] < 0 for x in win): return None
    vp = sum(x[4] for x in pre) / len(pre); vw = sum(x[4] for x in win) / len(win); v = sum(x[4] for x in win)
    buy = sum(x[5] for x in win) / v if v > 0 else 0.5; buy = buy if side > 0 else 1 - buy
    btc = side * (b1[-1][3] / b0[-1][3] - 1)
    return {"btc": btc, "buy": buy, "vol": vw / vp if vp > 0 else 0.0, "k": int(btc > 0) + int(buy >= 0.5) + int(vp > 0 and vw / vp >= 1.2)}


def add_text(sym: str, d: str, usd: float, px: float, sg: Dict[str, Any], strat: str, hrs: int) -> str:
    vol = f"{sg['vol']:.1f}".replace(".", ","); ev = f"{2.44 if strat == 'ІНТРАДЕЙ' else 2.09:.2f}".replace(".", ",")
    return (f"➕ Докупіть:\n\n• {sym} {d} — на ${_usd(usd)} за ціною {_px(px)}\n\n"
            "Stop Loss і Take Profit — ті самі.\nЯкщо спрацює Stop Loss — мінус ще $10.\n\n"
            f"Причина: за {'першу годину' if hrs == 1 else f'перші {hrs} години'} всі 3 ознаки за нас:\n"
            f"• біткоїн іде з нами\n• {'покупці' if d == 'LONG' else 'продавці'} тиснуть ({100 * sg['buy']:.0f}% угод)\n• об'єм {vol}× від звичайного\n\n"
            f"На історії ({strat}): в середньому +${ev} на докупівлю.")


def re_text(sym: str, d: str, px: float, sl: float, tp: float) -> str:
    usd = RISK_USD * px / abs(px - sl)
    return (f"🔁 Повторний вхід — СВІНГ:\n\n• {sym} {d} — на ${_usd(usd)} за ціною {_px(px)}\n\n"
            f"Stop Loss {_px(sl)} — {'нижче дна' if d == 'LONG' else 'вище піку'} після стопа.\nTake Profit {_px(tp)} — той самий.\nЯкщо спрацює Stop Loss — мінус $10.\n\n"
            "Причина: стоп вибило, але ціна повернулась за ціну входу.\nНа історії: в середньому +$1,66 на такий вхід.")


_LAST_SCAN = {"add": 0.0, "re": 0.0}


def _put(db: str, key: str, ts: float, kind: str, text: str, items: Any, now: float) -> None:
    from office_bridge import _execute
    _execute(db, "INSERT INTO office_advice(key, ts, kind, text, items_json, sent, created_ts) VALUES (?,?,?,?,?,0,?) ON CONFLICT DO NOTHING",
             (key, ts, kind, text, json.dumps(items, ensure_ascii=False), now))
    print(f"[advice] {key}", flush=True)


def step_add(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на 5 хв: «Докупіть» для угод, у яких щойно минуло вікно (1 год ІНТРАДЕЙ / 4 год СВІНГ), не пізніше ніж за 20 хв."""
    now = time.time() if now is None else now
    if not enabled() or now - _LAST_SCAN["add"] < 290: return 0
    _LAST_SCAN["add"] = now; n = 0
    try:
        from office_bridge import _execute, _fetchall, _fetchone
        _execute(db, DDL, ()); btc5: List[List[float]] = []
        for sid, sym, d, entry, sl, tj, cts in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl, s.targets_json, s.confirm_ts FROM br_test_signal s WHERE s.status = 'SENT' AND (s.msg_id IS NULL OR s.msg_id <> -1) "
                                                         "AND (s.sig_id LIKE 'TD|%' OR s.sig_id LIKE 'SW|%') AND EXISTS (SELECT 1 FROM br_test_event e WHERE e.sig_id = s.sig_id AND e.level = 'ENTRY')", ()):
            sw = str(sid).startswith("SW|"); w = 14400 if sw else 3600; t0 = float(cts) + (14400 if sw else 900); t1 = t0 + w
            if sym not in _crypto42(): continue                                                  # перевірено лише на криптомонетах (журнал CJ/CM)
            if not (t1 <= now <= t1 + 1200) or _fetchone(db, "SELECT 1 FROM office_advice WHERE key = ?", (f"ADD|{sid}",)): continue
            side = 1 if d == "LONG" else -1; tp = float((json.loads(tj or "[]") or [{}])[0].get("p") or 0)
            s5 = _rows5(fetch, sym, 340)
            if not btc5: btc5 = _rows5(fetch, "BTCUSDT", 340)
            sg = add_signs(s5, btc5, t0, t1, side) if s5 and btc5 else None
            if not sg or sg["k"] < 3: print(f"[advice] ADD {sid}: ознак {sg['k'] if sg else '—'} з 3", flush=True); continue
            px = s5[-1][3]; sl = float(sl)
            if side * (px - sl) <= 0 or (tp and side * (tp - px) <= 0): continue
            usd = RISK_USD * px / abs(px - sl); strat = "СВІНГ" if sw else "ІНТРАДЕЙ"
            _put(db, f"ADD|{sid}", t1, "ADD", add_text(sym.replace("USDT", ""), d, usd, px, sg, strat, 4 if sw else 1),
                 {"sig_id": sid, "px": px, "usd": usd, **sg}, now); n += 1
    except Exception as exc:  # noqa: BLE001
        print(f"[advice] add: {type(exc).__name__}: {exc}", flush=True)
    return n


def step_re(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на 5 хв: «Повторний вхід» у СВІНГ після Stop Loss (до 3 діб)."""
    now = time.time() if now is None else now
    if not enabled() or now - _LAST_SCAN["re"] < 290: return 0
    _LAST_SCAN["re"] = now; n = 0
    try:
        from office_bridge import _execute, _fetchall, _fetchone
        _execute(db, DDL, ())
        for sid, sym, d, entry, sl, tj, st in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl, s.targets_json, e.touched_ts FROM br_test_signal s JOIN br_test_event e ON e.sig_id = s.sig_id "
                                                        "AND e.level = 'SL' WHERE s.sig_id LIKE 'SW|%' AND e.touched_ts >= ?", (now - 3 * 86400,)):
            if sym not in _crypto42(): continue                                                  # «Зайти знову» перевірено лише на 42 криптомонетах (журнал CJ, E2)
            if _fetchone(db, "SELECT 1 FROM office_advice WHERE key = ?", (f"RE|{sid}",)): continue
            side = 1 if d == "LONG" else -1; e, s0, st = float(entry), float(sl), float(st); tp = float((json.loads(tj or "[]") or [{}])[0].get("p") or 0)
            if not tp: continue
            r5 = [x for x in _rows5(fetch, sym, 870) if x[0] >= st - 300]
            if len(r5) < 2: continue
            last = r5[-1]
            if now - (last[0] + 300) > 900 or side * (last[3] - e) <= 0: continue                   # останнє закриття не за входом — чекаємо
            if any(side * (x[3] - e) > 0 for x in r5[:-1] if x[0] >= st): continue                   # уже поверталась раніше — не наздоганяємо
            ext = min(x[2] for x in r5) if side > 0 else max(x[1] for x in r5)
            nsl = ext - side * 0.05 * abs(e - s0); px = last[3]
            if side * (px - nsl) <= 0 or side * (tp - px) <= 0: continue
            _put(db, f"RE|{sid}", last[0] + 300, "RE", re_text(sym.replace("USDT", ""), d, px, nsl, tp), {"sig_id": sid, "px": px, "sl": nsl, "tp": tp}, now); n += 1
    except Exception as exc:  # noqa: BLE001
        print(f"[advice] re: {type(exc).__name__}: {exc}", flush=True)
    return n


def _crypto42() -> tuple:
    try:
        from office_td import swing
        return tuple(dict.fromkeys(swing.SYMBOLS[:12] + swing.EXTRA_CRYPTO))
    except Exception:  # noqa: BLE001
        return ()


CROWD_SW = (2.973, 1.379)          # пороги натовпу для СВІНГ (журнал CS/CT)


def _ls(sym: str) -> Optional[float]:
    try:
        from office_market_data import _http_get_json
        j = _http_get_json("https://fapi.binance.com/futures/data/globalLongShortAccountRatio", {"symbol": sym, "period": "5m", "limit": 1})
        return float(j[-1]["longShortRatio"]) if isinstance(j, list) and j else None
    except Exception:  # noqa: BLE001
        return None


def crowd_text(sym: str, d: str, usd: float, px: float, ls: float) -> str:
    share = 100 * ls / (1 + ls)
    why = (f"лонгістів на біржі зараз незвично мало — {share:.0f}% рахунків у лонгах (зазвичай 58–75%).\nНатовп не вірить у ріст, а ми в LONG." if d == "LONG" else
           f"лонгістів на біржі зараз незвично багато — {share:.0f}% рахунків у лонгах (зазвичай 58–75%).\nНатовп ставить на ріст, а ми в SHORT.")
    return (f"➕ Докупіть:\n\n• {sym} {d} — на ${_usd(usd)} за ціною {_px(px)}\n\n"
            "Stop Loss і Take Profit — ті самі.\nЯкщо спрацює Stop Loss — мінус ще $10.\n\n"
            f"Причина: {why}\nКоли натовп так перекошений проти нас, ціна часто йде в наш бік.\n\n"
            "На історії СВІНГ: в середньому +$2,16 на докупівлю.")


_LAST_CROWD = {"h": 0}


def step_crowd(db: str, fetch: Callable, now: Optional[float] = None, ls_fn: Callable = _ls) -> int:
    """Раз на годину (через 2+ хв після закриття): «Докупіть» для живих СВІНГ, коли натовп уперше дуже проти угоди."""
    now = time.time() if now is None else now; hk = int(now // 3600)
    if not enabled() or hk <= _LAST_CROWD["h"] or now - hk * 3600 < 120: return 0
    _LAST_CROWD["h"] = hk; n = 0
    try:
        from office_bridge import _execute, _fetchall, _fetchone
        _execute(db, DDL, ())
        for sid, sym, d, entry, sl, tj in _fetchall(db, "SELECT s.sig_id, s.symbol, s.direction, s.entry, s.sl, s.targets_json FROM br_test_signal s WHERE s.status = 'SENT' AND s.sig_id LIKE 'SW|%' "
                                                    "AND (s.msg_id IS NULL OR s.msg_id <> -1) AND EXISTS (SELECT 1 FROM br_test_event e WHERE e.sig_id = s.sig_id AND e.level = 'ENTRY')", ()):
            if sym not in _crypto42(): continue                                                  # перевірено лише на 42 криптомонетах (не NVDA, нафта, метали)
            if _fetchone(db, "SELECT 1 FROM office_advice WHERE key = ?", (f"CRADD|{sid}",)): continue
            ls = ls_fn(sym)
            if ls is None: continue
            side = 1 if d == "LONG" else -1
            if not ((ls < CROWD_SW[1]) if side > 0 else (ls > CROWD_SW[0])): continue
            c = fetch(sym, "1m", 3, closed_only=True)
            if not isinstance(c, list) or not c: continue
            px = float(c[-1]["close"]); sl = float(sl); tp = float((json.loads(tj or "[]") or [{}])[0].get("p") or 0)
            if side * (px - sl) <= 0 or (tp and side * (tp - px) <= 0): continue
            usd = RISK_USD * px / abs(px - sl)
            _put(db, f"CRADD|{sid}", now, "CRADD", crowd_text(sym.replace("USDT", ""), d, usd, px, ls), {"sig_id": sid, "px": px, "usd": usd, "ls": ls}, now); n += 1
    except Exception as exc:  # noqa: BLE001
        print(f"[advice] crowd: {type(exc).__name__}: {exc}", flush=True)
    return n


def step_all(db: str, fetch: Callable, now: Optional[float] = None) -> None:
    step(db, fetch, now); step_add(db, fetch, now); step_re(db, fetch, now); step_crowd(db, fetch, now)


_TG = {"FIX": ("ADVICE_TG", "0"), "ADD": ("ADVICE_ADD_TG", "0"), "RE": ("ADVICE_RE_TG", "0"), "CRADD": ("ADVICE_CROWD_TG", "1")}


_STRAT = {"TD": "ІНТРАДЕЙ", "SW": "СВІНГ", "IM": "ПРОБІЙ", "BN": "ВІДСКОК", "RP": "ПОВТОР", "TR": "ВИХІД З КАНАЛУ", "PR": "ПРЯМОКУТНИК", "DP": "ГЛИБОКИЙ ПРОКОЛ", "CV": "ДИВЕРГЕНЦІЯ"}


def _sig(db: str, sid: str) -> Optional[Dict[str, Any]]:
    from office_bridge import _fetchone
    r = _fetchone(db, "SELECT seq, msg_id, symbol, direction, entry, sl, targets_json FROM br_test_signal WHERE sig_id = ?", (sid,))
    if not r: return None
    try: tp = float((json.loads(r[6] or "[]") or [{}])[0].get("p") or 0)
    except Exception: tp = 0.0
    return {"seq": int(r[0] or 0), "msg_id": int(r[1]) if r[1] is not None and int(r[1]) > 0 else None, "sym": str(r[2]).replace("USDT", ""), "dir": r[3],
            "entry": float(r[4]), "sl": float(r[5]), "tp": tp, "strat": _STRAT.get(str(sid).split("|")[0], "")}


_ICO = {"ІНТРАДЕЙ": "🟨", "СВІНГ": "🟦", "ПРОБІЙ": "🟪", "ВІДСКОК": "🩷", "ПОВТОР": "🟥", "ВИХІД З КАНАЛУ": "🔀", "ПРЯМОКУТНИК": "🟫", "ГЛИБОКИЙ ПРОКОЛ": "🎣", "ДИВЕРГЕНЦІЯ": "💠"}      # квадрати стратегій (вибір власниці 01.12.2026)


def _dir(d: str) -> str:
    return "📈 <b>LONG</b>" if d == "LONG" else "📉 <b>SHORT</b>"    # вибір власниці 01.12.2026 (варіант А)


def tg_text(db: str, kind: str, items: Any) -> Tuple[str, Optional[int]]:
    """Коротке повідомлення в Telegram у стилі карток (рішення власниці 01.12.2026: «чітко крок до дії і до чого це призведе», скорочення SL/TP,
    колір стратегії, ✅ — ціль, ❌ — стоп; пояснення — у кабінеті за кнопкою). HTML. → (текст, msg_id сигналу для відповіді або None)."""
    import html as _h
    if kind in ("ADD", "CRADD", "RE") and isinstance(items, dict):
        g = _sig(db, items.get("sig_id", ""))
        if g:
            px = float(items["px"]); sl = float(items.get("sl") or g["sl"]); tp = float(items.get("tp") or g["tp"]); side = 1 if g["dir"] == "LONG" else -1
            usd = RISK_USD * px / abs(px - sl); win = RISK_USD * side * (tp - px) / abs(px - sl) if tp else None
            res = (f"✅ +${win:.0f} · " if win else "") + "❌ −$10"
            who = "" if g["msg_id"] else f"\n{_ICO.get(g['strat'], '▪️')} {_h.escape(g['strat'])} · {_h.escape(g['sym'])} {_dir(g['dir'])}"   # відповіддю на картку — без назви й номера (прохання власниці)
            if kind == "RE":
                return (f"🔁 <b>ЗАЙТИ ЗНОВУ</b> на <b>${_usd(usd)}</b> за {_px(px)}{who}\nSL {_px(sl)} — новий · TP не змінювати\n{res}", g["msg_id"])
            return (f"➕ <b>ДОКУПИТИ</b> на <b>${_usd(usd)}</b> за {_px(px)}{who}\nSL і TP не змінювати\n{res}", g["msg_id"])
    if kind == "FIX" and isinstance(items, list):
        rows = []; mid = None
        for x in items[:12]:
            g = _sig(db, x.get("sig_id", "")) or {}; st = g.get("strat") or x.get("strat", "")
            rows.append(f"{_ICO.get(st, '▪️')} {_h.escape(st)} №{g.get('seq', '')} · {_h.escape(x['sym'])} {'📈' if x['dir'] == 'LONG' else '📉'} · <b>+${x['usd']:.0f}</b>")
            if len(items) == 1: mid = g.get("msg_id")
        return "⚠️ <b>ЗАКРИТИ ПОЛОВИНУ</b>\n" + "\n".join(rows) + "\nРешту тримати · SL і TP не міняти", mid
    return "", None


async def deliver(db: str, send: Callable, now: Optional[float] = None) -> int:
    """Worker: надіслати нові поради в Telegram. Старші за 30 хв не надсилаємо — порада про дію має бути свіжою.
    Відповідь на сам сигнал (reply_to) і кнопка «ℹ️ Пояснення» в кабінет (/lev?advice=КЛЮЧ)."""
    if not enabled(): return 0
    from office_bridge import _execute, _fetchall
    now = time.time() if now is None else now; _execute(db, DDL, ()); n = 0
    base = os.getenv("OFFICE_MINI_PUBLIC_URL", "https://ai-office-miniapp.onrender.com").rstrip("/")
    for key, created, text, kind, ij in _fetchall(db, "SELECT key, created_ts, text, kind, items_json FROM office_advice WHERE sent = 0 ORDER BY created_ts", ()):
        if not _on(*_TG.get(kind, ("ADVICE_TG", "0"))):
            if now - float(created) > 1800: _execute(db, "UPDATE office_advice SET sent = 2 WHERE key = ?", (key,))
            continue
        if now - float(created) > 1800: _execute(db, "UPDATE office_advice SET sent = 2 WHERE key = ?", (key,)); continue
        try: short, rt = tg_text(db, kind, json.loads(ij or "null"))
        except Exception: short, rt = "", None   # noqa: BLE001
        from urllib.parse import quote
        btn = {"inline_keyboard": [[{"text": "ℹ️ Пояснення", "url": f"{base}/lev?advice={quote(key, safe='')}"}]]}
        try: mid = await (send(short, reply_to=rt, symbol="", direction="", markup=btn, parse_mode="HTML") if short else send(text, reply_to=rt, symbol="", direction="", markup=btn))
        except TypeError: mid = await send(short or text, symbol="", direction="")              # старий send без reply_to/markup
        if mid: _execute(db, "UPDATE office_advice SET sent = 1 WHERE key = ?", (key,)); n += 1
    return n


def one(db: str, key: str) -> Optional[Dict[str, Any]]:
    """Апка: одна порада за ключем (кнопка «ℹ️ Пояснення» в Telegram)."""
    try:
        from office_bridge import _execute, _fetchone
        _execute(db, DDL, ())
        r = _fetchone(db, "SELECT key, ts, kind, text, items_json FROM office_advice WHERE key = ?", (key,))
        if not r: return None
        it = json.loads(r[4] or "null"); sid = it.get("sig_id") if isinstance(it, dict) else (it[0].get("sig_id") if isinstance(it, list) and len(it) == 1 else None)
        return {"key": r[0], "ts": float(r[1]), "kind": r[2], "text": r[3], "sig_id": sid}
    except Exception:  # noqa: BLE001
        return None


def recent(db: str, now: Optional[float] = None, hours: float = 4.0) -> List[Dict[str, Any]]:
    """Апка: поради за останні години (найновіша перша)."""
    if not enabled(): return []
    try:
        from office_bridge import _execute, _fetchall
        now = time.time() if now is None else now; _execute(db, DDL, ())
        out = []
        for k, t, kd, tx, c, ij in _fetchall(db, "SELECT key, ts, kind, text, created_ts, items_json FROM office_advice WHERE created_ts >= ? ORDER BY created_ts DESC", (now - hours * 3600,)):
            a = {"key": k, "ts": float(t), "kind": kd, "text": tx, "age_min": int((now - float(c)) / 60)}
            try:                                                   # для плитки в апці: монета, напрям, сума (прохання власниці 01.12.2026: «плиточками, відкриваєш — розгорнуло»)
                it = json.loads(ij or "null")
                if isinstance(it, dict) and it.get("sig_id"):
                    g = _sig(db, it["sig_id"]) or {}
                    a.update(sym=g.get("sym"), dir=g.get("dir"), strat=g.get("strat"), seq=g.get("seq"), sig_id=it["sig_id"], usd=round(float(it.get("usd") or (RISK_USD * float(it["px"]) / abs(float(it["px"]) - float(it.get("sl") or g.get("sl") or 0)) if it.get("px") else 0))), px=_px(float(it["px"])) if it.get("px") else None)
                elif isinstance(it, list):
                    a.update(n=len(it), syms=[x.get("sym") for x in it][:6], usd=round(sum(float(x.get("usd") or 0) for x in it)))
            except Exception:  # noqa: BLE001
                pass
            out.append(a)
        return out
    except Exception:  # noqa: BLE001
        return []

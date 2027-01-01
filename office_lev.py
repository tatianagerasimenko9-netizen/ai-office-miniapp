"""«Лев» — екран радника в Mini App (перша версія, згода власниці 27.11.2026). ЛИШЕ ЧИТАННЯ: нічого не надсилає, ордерів не відкриває, сигнали не змінює.
Принцип «програма рахує, Лев пояснює»: усі суми рахуються тут із сигналів Офісу (br_test_signal / br_test_event) і поточної ціни; тексти Лева — шаблони над цими числами, без вигаданих прогнозів.
Суми в доларах при ризику RISK_USD на угоду (типово $10, як на картках). Офіс НЕ бачить біржу: «відкрита угода» = сигнал СВІНГ/ІНТРАДЕЙ зі статусом SENT і подією ENTRY.
  зараз        = RISK × (ціна − вхід) у бік угоди / (вхід − стоп)
  якщо стоп    = −RISK (без комісії та гіршого виконання)
  до стопа ще  = зараз − (якщо стоп)
Вимкнути: LEV_APP=0."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

KYIV = ZoneInfo("Europe/Kyiv")
CALM_ATR_PCT = 0.023
_PX: Dict[str, Any] = {"ts": 0.0, "val": {}}


def enabled() -> bool:
    return os.getenv("LEV_APP", "1").strip().lower() in ("1", "true", "yes", "on")


def risk_usd() -> float:
    try: return float(os.getenv("LEV_RISK_USD", "10"))
    except ValueError: return 10.0


def live_prices(max_age: float = 15.0) -> Dict[str, Any]:
    """Усі ціни USDT-M одним запитом (кеш 15 с). Збій → попередній кеш (може бути порожній) із його часом."""
    now = time.time()
    if now - _PX["ts"] <= max_age and _PX["val"]:
        return _PX
    try:                              # 16.12.2026: спершу ціни всіх монет з WebSocket-потоку (без REST і без ваги; працює й під баном IP 418)
        import office_ws_mark as _wm
        mk = _wm.prices()
        if len(mk) >= 50:
            merged = dict(_PX["val"] or {}); merged.update(mk); _PX["val"] = merged; _PX["ts"] = now
            return _PX
    except Exception:  # noqa: BLE001
        pass
    try:
        from office_market_data import _http_get_json, priority
        with priority():          # один легкий запит (вага 2) не має чекати власну паузу ваги сканерів (13.12.2026: картки показували «—»)
            raw = _http_get_json("https://fapi.binance.com/fapi/v1/ticker/price", {})
        if isinstance(raw, list) and raw:
            _PX["val"] = {str(x["symbol"]): float(x["price"]) for x in raw if x.get("price") not in (None, "")}; _PX["ts"] = now
            return _PX
    except Exception as exc:  # noqa: BLE001
        if now - _PX.get("err_logged", 0.0) > 300:
            _PX["err_logged"] = now; print(f"[lev] ціни ticker/price недоступні: {type(exc).__name__}; беру з потоку свічок", flush=True)
    ws = _ws_prices()                 # запасне джерело: останні закриття з WebSocket-потоку свічок (без REST)
    if ws:
        merged = dict(_PX["val"] or {}); merged.update(ws); _PX["val"] = merged
        if not _PX["ts"]: _PX["ts"] = now
    return _PX


def _ws_prices() -> Dict[str, float]:
    try:
        import office_ws_klines as W
        out: Dict[str, Tuple[float, float]] = {}
        with W._LOCK:
            for (sym, _tf), e in W._STORE.items():
                b = e.get("bars") or []; lm = float(e.get("last_msg") or 0.0)
                if b and time.time() - lm <= 300 and (sym not in out or lm > out[sym][1]):
                    out[sym] = (float(b[-1]["close"]), lm)
        return {k: v[0] for k, v in out.items()}
    except Exception:  # noqa: BLE001
        return {}


_BTC: Dict[str, Any] = {"ts": 0.0, "h1": None, "d1": None, "zones": None}


def btc_text(px: float, chg: Optional[float], zones: List[Dict[str, float]]) -> Dict[str, Any]:
    """Картка «Біткоїн зараз» (прохання власниці 29.11.2026): що це значить для нових сигналів — тими самими правилами, що позначки на картках (office_marks)."""
    f = lambda x: f"{x:+.1f}".replace(".", ",").replace("-", "−")
    lines: List[str] = []; k = "calm"
    if chg is None: lines.append("Зміну за добу зараз не бачу.")
    elif chg > 2:
        k = "up"; lines += ["ІНТРАДЕЙ: LONG — ✅ біткоїн з нами. SHORT — ⛔ не брати.", "СВІНГ: LONG — ✅. SHORT — ⚠️ пропустити."]
    elif chg < -2:
        k = "down"; lines += ["ІНТРАДЕЙ: SHORT — ✅ біткоїн з нами. LONG — ⛔ не брати.", "СВІНГ: SHORT — ✅. LONG — ⚠️ пропустити."]
    else:
        up = chg > 0
        lines += [f"ІНТРАДЕЙ: брати обидва боки (біткоїн спокійний). {'LONG' if up else 'SHORT'} — трохи кращі.",
                  f"СВІНГ: {'LONG' if up else 'SHORT'} — ✅. {'SHORT' if up else 'LONG'} — ⚠️ пропустити."]
    ceil = next((z for z in zones if z["lo"] > px), None); floor = next((z for z in reversed(zones) if z["hi"] < px), None)
    lv = []
    if ceil: lv.append({"name": "Стеля", "p": _px(ceil["lo"]), "pct": f(100 * (ceil["lo"] / px - 1)) + "%"})
    if floor: lv.append({"name": "Підлога", "p": _px(floor["hi"]), "pct": f(100 * (floor["hi"] / px - 1)) + "%"})
    near = [x for x, z in (("стелі", ceil), ("підлоги", floor)) if z and abs((z["lo"] if x == "стелі" else z["hi"]) / px - 1) < 0.01]
    if near: lines.append(f"Біткоїн біля {near[0]} (менше 1%). Якщо дійде — Офіс нагадає зафіксувати половину {'LONG' if near[0] == 'стелі' else 'SHORT'} у плюсі.")
    return {"px": _px(px), "chg": f(chg) + "%" if chg is not None else None, "k": k, "lines": lines, "levels": lv}


def btc_now(prices: Dict[str, float], now: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """Свічки BTC — кеш 10 хв; ціна — жива. Збій → None (картка не показується)."""
    now = time.time() if now is None else now
    try:
        if now - _BTC["ts"] > 600 or not _BTC["h1"]:
            from office_market_data import fetch_candles
            import office_day_levels as ol
            h1 = fetch_candles("BTCUSDT", "1h", 30); d1 = fetch_candles("BTCUSDT", "1d", 800)
            if isinstance(h1, list) and len(h1) >= 26 and isinstance(d1, list) and len(d1) >= 60:
                days = [{"t": ol._ts(r), "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])} for r in d1]
                _BTC.update(ts=now, h1=[float(r["close"]) for r in h1], zones=sorted([z for z in ol.find_levels(days) if z["touch"] >= 10 or z["w"] >= 3], key=lambda z: z["lo"]))
        if not _BTC["h1"]: return None
        c = _BTC["h1"]; px = float(prices.get("BTCUSDT") or c[-1]); chg = 100.0 * (px / c[-25] - 1.0) if c[-25] > 0 else None
        return btc_text(px, chg, _BTC["zones"] or [])
    except Exception:  # noqa: BLE001
        return None


def _hyp(row: Dict[str, Any]) -> Dict[str, Any]:
    try: return json.loads(row.get("hyp_json") or "{}") or {}
    except Exception: return {}


def _usd(x: float) -> str:
    return ("+" if x >= 0 else "−") + "$" + f"{abs(x):,.0f}".replace(",", " ")


def _px(x: float) -> str:
    a = abs(x)
    s = f"{x:,.0f}" if a >= 1000 else (f"{x:,.2f}" if a >= 10 else (f"{x:.4f}" if a >= 0.1 else f"{x:.6f}"))
    return s.replace(",", " ").replace(".", ",")


def _pl(n: int, one: str, few: str, many: str) -> str:
    """Українська множина: 1 угода, 2 угоди, 5 угод."""
    n10, n100 = abs(n) % 10, abs(n) % 100
    return f"{n} {one if n10 == 1 and n100 != 11 else (few if 2 <= n10 <= 4 and not 12 <= n100 <= 14 else many)}"


SH = ("шорт", "шорти", "шортів"); LG = ("лонг", "лонги", "лонгів"); UG = ("угода", "угоди", "угод")


def _hm(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(KYIV).strftime("%H:%M")


def _dm(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(KYIV).strftime("%d.%m %H:%M")


def _strat(sig_id: str) -> str:
    return "СВІНГ" if sig_id.startswith("SW|") else ("ІНТРАДЕЙ" if sig_id.startswith("TD|") else ("ВІДСКОК" if sig_id.startswith("BN|") else ("ПРОБІЙ" if sig_id.startswith("IM|") else ("ПОВТОР" if sig_id.startswith("RP|") else ("ВИХІД З КАНАЛУ" if sig_id.startswith("TR|") else ("ПРЯМОКУТНИК" if sig_id.startswith("PR|") else ("ГЛИБОКИЙ ПРОКОЛ" if sig_id.startswith("DP|") else ("ДИВЕРГЕНЦІЯ" if sig_id.startswith("CV|") else "B&R"))))))))


def _hold_s(sig_id: str) -> float:
    if sig_id.startswith("RP|"): return 60 * 86400.0
    if sig_id.startswith("TR|"): return 20 * 86400.0
    if sig_id.startswith(("PR|", "DP|")): return 20 * 86400.0
    if sig_id.startswith("CV|"): return 8 * 86400.0
    return 10 * 86400.0 if sig_id.startswith("SW|") else (72 * 3600.0 if sig_id.startswith("IM|") else 48 * 3600.0)


def _risk_of(d: Dict[str, Any], R: float) -> float:
    try: return float((_hyp(d) or {}).get("risk_usd") or R)
    except Exception: return R  # noqa: BLE001


def _res(d: Dict[str, Any], R: float) -> Optional[float]:
    """Підсумок закритого сигналу в $ (стоп = −ризик, ціль = за ціною цілі, за часом = за ціною події). Для відкритих — None (рахує екран за живою ціною)."""
    try:
        R = _risk_of(d, R)                                                          # 18.12.2026: ризик саме цього сигналу ($5/$10/$15), а не загальний
        e, sl = float(d["entry"]), float(d["sl"]); risk = abs(e - sl); side = 1 if d["direction"] == "LONG" else -1
        if d["status"] == "SL": return -R
        if d["status"] in ("TP1", "TP3") and d.get("tp"): return round(R * abs(d["tp"] - e) / risk, 1)
        if d["status"] == "TIMEOUT" and "ENTRY" in d["ev"] and d["ev"].get("TIMEOUT") and d["ev"]["TIMEOUT"][1]: return round(R * side * (float(d["ev"]["TIMEOUT"][1]) - e) / risk, 1)
    except Exception: pass
    return None


def _rows(db: str, since: float, silent: bool = False) -> List[Dict[str, Any]]:
    """silent=True — разом із тихими (не надісланими) сигналами: лише для Звірки."""
    from office_bridge import _fetchall
    cols = "sig_id, seq, symbol, direction, entry, sl, targets_json, hyp_json, created_ts, status"
    out = []
    for r in _fetchall(db, f"SELECT {cols} FROM br_test_signal WHERE (sig_id LIKE 'SW|%' OR sig_id LIKE 'TD|%' OR sig_id LIKE 'BN|%' OR sig_id LIKE 'IM|%' OR sig_id LIKE 'RP|%' OR sig_id LIKE 'TR|%' OR sig_id LIKE 'PR|%' OR sig_id LIKE 'DP|%' OR sig_id LIKE 'CV|%') " + ("" if silent else " AND (msg_id IS NULL OR msg_id <> -1)") + " AND (status = 'SENT' OR created_ts >= ?) ORDER BY created_ts", (since,)):
        d = dict(zip(cols.split(", "), r))
        try: d["tp"] = float((json.loads(d["targets_json"]) or [{}])[0].get("p"))
        except Exception: d["tp"] = None
        out.append(d)
    ev: Dict[str, Dict[str, Any]] = {}
    ids = [d["sig_id"] for d in out]
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        for sid, level, ts, price in _fetchall(db, f"SELECT sig_id, level, touched_ts, price FROM br_test_event WHERE sig_id IN ({','.join('?' * len(chunk))})", tuple(chunk)):
            ev.setdefault(sid, {})[level] = (ts, price)
    for d in out: d["ev"] = ev.get(d["sig_id"], {})
    return out


def _trade(d: Dict[str, Any], price: Optional[float], now: float, R: float) -> Dict[str, Any]:
    R = _risk_of(d, R)                                                              # 18.12.2026: $ за ризиком саме цього сигналу
    side = 1 if d["direction"] == "LONG" else -1; e, sl = float(d["entry"]), float(d["sl"]); risk = abs(e - sl); t_in = float(d["ev"]["ENTRY"][0]); hold = _hold_s(d["sig_id"])
    sw = d["sig_id"].startswith("SW|"); hy = _hyp(d); sym = d["symbol"].replace("USDT", "")
    t: Dict[str, Any] = {"sig_id": d["sig_id"], "seq": d["seq"], "sym": sym, "strat": _strat(d["sig_id"]), "dir": d["direction"], "dir_ua": "LONG" if side > 0 else "SHORT", "entry": _px(e), "sl": _px(sl),
                         "tp": _px(d["tp"]) if d["tp"] else "—", "if_stop": -R, "exit_ts": t_in + hold, "exit_at": _dm(t_in + hold), "opened": _dm(t_in), "tp_usd": (_usd(R * abs(d["tp"] - e) / risk) if d["tp"] and risk > 0 else ""), "rep": bool(hy.get("rep")), "opp": hy.get("opp"), "pair": hy.get("pair"), "flip": bool(hy.get("flip"))}
    t["age"] = (f"{int((now - t_in) // 86400) + 1}-й день із 10" if sw else f"{max(1, int((now - t_in) // 3600) + 1)}-та год із {int(hold // 3600)}")
    _dn, _dt = int((now - t_in) // 86400) + 1, max(1, int(round(hold / 86400)))
    t["day"] = f"день {min(_dn, _dt)}/{_dt}" if sw or hold >= 72 * 3600 else f"{max(1, int((now - t_in) // 3600) + 1)} год/{int(hold // 3600)}"   # на плитці (прохання власниці 01.12.2026)
    if price is None or risk <= 0:
        t.update({"price": None, "now": None, "to_stop": None, "pos": None, "dist_pct": None}); return t
    r_now = side * (price - e) / risk; t["price"] = _px(price); t["now"] = round(R * r_now, 1); t["to_stop"] = round(R * (r_now + 1), 1); t["dist_pct"] = round(100 * side * (price - sl) / price, 1)
    if d["tp"]:
        span = (d["tp"] - sl) * side; t["pos"] = round(min(1.0, max(0.0, side * (price - sl) / span)), 3) if span > 0 else None; t["entry_pos"] = round(min(1.0, max(0.0, side * (e - sl) / span)), 3) if span > 0 else None
    else: t["pos"] = None
    return t


def _verdict(d: Dict[str, Any], same_n: int, same_if_stop: float, R: float, is_open: bool = False) -> Dict[str, Any]:
    """Висновок Лева про сигнал — лише з позначок, які вже перевірені на історії й погоджені (спокійна монета, повторний після стопа, протилежні сигнали, новини/слабкий сигнал)."""
    hy = _hyp(d); e = float(d["entry"]); sw = d["sig_id"].startswith("SW|"); W = SH if d["direction"] == "SHORT" else LG
    cautions = [str(x) for x in (hy.get("pair"), hy.get("opp"), hy.get("rep")) if x]
    w = hy.get("warn"); cautions += [str(x) for x in (w if isinstance(w, list) else ([w] if w else []))]
    c = hy.get("caution"); cautions += [str(x) for x in (c if isinstance(c, list) else ([c] if c else []))]
    calm = bool(sw and hy.get("atr") and float(hy["atr"]) / e < CALM_ATR_PCT)
    facts = [["Стратегія", f"{_strat(d['sig_id'])} · {'до 10 діб' if sw else 'до 48 год'}"]]
    if sw: facts.append(["Монета", "спокійна — на історії такі кращі (+$2,20 на угоду)" if calm else "рухлива — на історії слабші за спокійні"])
    if hy.get("why"): facts.append(["Чому сигнал", str(hy["why"])])
    cl = (hy.get("cluster") or {}).get("n") or 0
    if cl: facts.append(["Разом із ним", f"ще {cl} монет дали сигнал у той самий бік"])
    facts.append(["Ваш портфель", (f"крім нього відкрито {_pl(same_n, *W)}" if is_open else f"уже відкрито {_pl(same_n, *W)}") if same_n else f"інших відкритих {W[2]} немає"])
    after = (f"Разом із ним зараз відкрито {_pl(same_n + 1, *W)} в один бік." if is_open else f"З цим сигналом буде {_pl(same_n + 1, *W)} в один бік.") + f" Якщо всі закриються стопом: {_usd(same_if_stop - R)}."
    if cautions: title = "Є застереження — дивіться нижче"; text = "Сигнал пройшов правила, але на історії такі випадки слабші: " + "; ".join(cautions) + "."
    elif calm: title = "Чистий сигнал на спокійній монеті"; text = "Застережень немає. Монета спокійна — саме на таких наша історія найкраща."
    else: title = "Звичайний сигнал, застережень немає"; text = "Сигнал пройшов правила. Особливих плюсів чи мінусів на історії для нього немає."
    return {"title": title, "text": text, "after": after, "facts": facts, "cautions": cautions, "calm": calm}


def _tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("Europe/Kyiv")
    except Exception:
        from datetime import timezone as _t, timedelta as _d
        return _t(_d(hours=2))


def geo(d: Dict[str, Any]) -> Dict[str, Any]:
    """Числа для живого графіка позиції в апці (Entry / Stop Loss / Take Profit і коли увійшли та вийшли). Лише показ."""
    try:
        ev = d.get("ev") or {}; tin = (ev.get("ENTRY") or (d["created_ts"], 0))[0]; out = None
        for k in ("SL", "TP1", "TP3", "TIMEOUT"):
            if k in ev: out = {"t": float(ev[k][0]), "k": "sl" if k == "SL" else ("tp" if k.startswith("TP") else "time"), "px": float(ev[k][1]) if ev[k][1] else None}; break
        sid = str(d["sig_id"])
        return {"sym": d["symbol"], "e": float(d["entry"]), "s": float(d["sl"]), "p": float(d["tp"]) if d.get("tp") else None, "t_in": float(tin), "out": out, "tf": "4h" if sid.startswith("SW|") else ("15m" if sid.startswith("TD|") else "1h")}
    except Exception: return {}


def archive(db: str, now: Optional[float] = None, days: int = 30) -> Dict[str, Any]:
    """Архів закритих угод (прохання власниці 29.11.2026): усе, що закрилось по Stop Loss, Take Profit або за часом за останні `days` днів, найновіше зверху, з числами для графіка. Лише показ."""
    now = time.time() if now is None else now; R = risk_usd(); days = max(1, min(int(days), 180)); out = []
    ST = {"SL": "Stop Loss", "TP1": "Take Profit", "TP3": "Take Profit", "TIMEOUT": "закрито за часом"}
    try:
        import office_marks as _mk
    except Exception: _mk = None
    for d in _rows(db, now - days * 86400):
        if d["status"] not in ST or "ENTRY" not in d["ev"]: continue
        g = geo(d); res = _res(d, R); tout = (g.get("out") or {}).get("t") or d["created_ts"]; vd = None
        try: vd = _mk.verdict(d, _hyp(d)) if _mk else None
        except Exception: vd = None
        hrs = max(0.0, (float(tout) - float(g.get("t_in") or d["created_ts"])) / 3600.0)
        out.append({"sig_id": d["sig_id"], "strat": _strat(d["sig_id"]), "seq": d["seq"], "sym": d["symbol"].replace("USDT", ""), "dir": d["direction"], "entry": _px(float(d["entry"])), "sl": _px(float(d["sl"])),
                    "tp": _px(d["tp"]) if d["tp"] else "—", "status": ST[d["status"]], "kind": "sl" if d["status"] == "SL" else ("tp" if d["status"].startswith("TP") else "time"), "res": res,
                    "at": _dm(d["created_ts"]), "closed": _dm(tout), "day": datetime.fromtimestamp(float(tout), _tz()).strftime("%d.%m"), "t_close": float(tout),
                    "dur": (f"{hrs:.0f} год" if hrs < 48 else f"{hrs / 24:.0f} дн.") if hrs >= 1 else f"{hrs * 60:.0f} хв", "g": g, "verdict": ({"k": vd[0], "text": vd[1]} if vd else None)})
    out.sort(key=lambda x: -x["t_close"])
    return {"ok": True, "days": days, "risk": R, "rows": out[:1500], "n": len(out)}


def state(db: str, prices: Optional[Dict[str, float]] = None, price_ts: Optional[float] = None, now: Optional[float] = None) -> Dict[str, Any]:
    now = time.time() if now is None else now; R = risk_usd()
    if prices is None:
        p = live_prices(); prices, price_ts = p["val"], p["ts"]
    rows = _rows(db, now - 48 * 3600)
    opened = [d for d in rows if d["status"] == "SENT" and "ENTRY" in d["ev"]]
    trades = [_trade(d, prices.get(d["symbol"]), now, R) for d in opened]
    known = [t for t in trades if t["now"] is not None]
    sums = {"n": len(trades), "now": round(sum(t["now"] for t in known), 0), "to_stop": round(sum(t["to_stop"] for t in known), 0), "if_stop": round(-R * len(trades), 0), "unknown": len(trades) - len(known)}
    groups = []
    for strat in ("СВІНГ", "ІНТРАДЕЙ", "ВІДСКОК", "ПРОБІЙ", "ПОВТОР", "ВИХІД З КАНАЛУ", "ПРЯМОКУТНИК", "ГЛИБОКИЙ ПРОКОЛ", "ДИВЕРГЕНЦІЯ"):   # 18.12.2026: нові види теж (без них на плитці «ціна оновлюється»)                  # ВІДСКОК і ПРОБІЙ теж (05.12.2026: на плитках не було ціни і результату)
        for dr, nm in (("SHORT", "шорти"), ("LONG", "лонги")):
            g = [t for t in trades if t["strat"] == strat and t["dir"] == dr]
            if not g: continue
            gk = [t for t in g if t["now"] is not None]
            groups.append({"title": f"{strat} · {nm} · {len(g)}", "sub": ("одна ставка на " + ("падіння" if dr == "SHORT" else "ріст")) if len(g) >= 5 else "", "now": round(sum(t["now"] for t in gk), 0) if gk else None, "n": len(g),
                           "trades": sorted(g, key=lambda t: (t["now"] is None, -(t["now"] or 0)))})
    for t in trades:
        t["soon"] = bool(t["exit_ts"] - now <= 86400); t["near"] = bool(t["now"] is not None and t["now"] <= -R / 2)       # «біля стопа» = уже втрачено понад половину ризику
    att: List[Dict[str, Any]] = []
    near = sorted((t for t in trades if t["near"]), key=lambda t: t["now"])
    if near: att.append({"level": "red", "title": (f"{near[0]['sym']} біля стопа" if len(near) == 1 else f"{_pl(len(near), *UG)} біля стопа"), "detail": ", ".join(f"{t['sym']} {_usd(t['now'])}" for t in near[:4]) + (" …" if len(near) > 4 else ""), "filter": "near"})
    soon = sorted((t for t in trades if t["soon"]), key=lambda t: t["exit_ts"])
    if soon: att.append({"level": "yellow", "title": f"За часом сьогодні виходить {_pl(len(soon), *UG)}", "detail": f"перша — {soon[0]['sym']}, {soon[0]['exit_at']}", "filter": "soon"})
    for dr, mv in (("SHORT", "піде вгору"), ("LONG", "піде вниз")):
        n = sum(1 for t in trades if t["dir"] == dr)
        if n >= 5: att.append({"level": "yellow", "title": f"{_pl(n, *(SH if dr == 'SHORT' else LG))} — одна ставка", "detail": f"якщо ринок {mv} до стопів: {_usd(-R * n)}", "filter": dr.lower()})
    by_sym: Dict[str, set] = {}
    for t in trades: by_sym.setdefault(t["sym"], set()).add(t["dir"])
    both = sorted(s for s, v in by_sym.items() if len(v) == 2)
    if both: att.append({"level": "yellow", "title": f"{', '.join(both)} — угоди в обидва боки", "detail": "вони гасять одна одну", "filter": "both"})
    for t in trades: t["both"] = t["sym"] in both
    if not trades: lev = "Відкритих угод немає. Чекаємо на сигнал."
    else:
        ns = sum(1 for t in trades if t["dir"] == "SHORT"); nl = len(trades) - ns
        if len(trades) >= 5 and max(ns, nl) / len(trades) >= 0.8: lev = f"Майже все — {'шорти' if ns > nl else 'лонги'}. Нову угоду в той самий бік я б зважив двічі."
        elif near: lev = "Є угоди біля стопа — подивіться першими."
        else: lev = "Усе йде за планом. Нових дій не потрібно."
    open_same = {dr: sum(1 for t in trades if t["dir"] == dr) for dr in ("LONG", "SHORT")}
    DAYS = ("понеділок", "вівторок", "середа", "четвер", "п'ятниця", "субота", "неділя")
    def _kd(ts: float) -> int:
        try:
            from zoneinfo import ZoneInfo
            return datetime.fromtimestamp(float(ts), ZoneInfo("Europe/Kyiv")).weekday()
        except Exception:  # noqa: BLE001
            return datetime.fromtimestamp(float(ts) + 7200, timezone.utc).weekday()
    def _day(ts: float) -> Dict[str, Any]:
        """День сигналу СВІНГ (київський час): ср–пт — сильні. Джерело: журнал BW/BY (878 монет, 2020–2026). Лише підказка, нічого не блокує."""
        w = _kd(ts); strong = w in (2, 3, 4)
        return {"strong": strong, "name": DAYS[w], "text": (f"{DAYS[w].capitalize()} — сильний день. Брати." if strong else f"{DAYS[w].capitalize()} — слабкий день. Краще пропустити."),
                "hist": ("На історії такі давали +$2,40 на сигнал." if strong else "На історії такі давали +$0,70 на сигнал, більше стопів.")}
    def _kh(ts: float) -> int:
        try:
            from zoneinfo import ZoneInfo
            return datetime.fromtimestamp(float(ts), ZoneInfo("Europe/Kyiv")).hour
        except Exception:  # noqa: BLE001
            return datetime.fromtimestamp(float(ts) + 7200, timezone.utc).hour
    def _eve(ts: float) -> Dict[str, Any]:
        """ІНТРАДЕЙ: сигнали 16:00–24:00 за Києвом — сильний час (журнал BW, CD; гіпотеза до живої перевірки). Лише підказка в апці."""
        strong = _kh(ts) >= 16
        return {"strong": strong, "name": "", "text": ("Вечірній сигнал (16:00–24:00) — сильний час. Брати." if strong else "Сигнал поза вечором — слабший час. Краще пропустити."),
                "hist": ("На історії вечірні давали +$2,40 на сигнал." if strong else "На історії такі давали +$0,20 на сигнал і більшість провалів.")}
    sl_ev: List[tuple] = []; streak = None
    try:                                            # підказки «після стопа» (журнал Z, BZ): лише текст в апці, нічого не блокує
        from office_bridge import _fetchall
        sl_ev = [(r[0], r[1], float(r[2])) for r in _fetchall(db, "SELECT s.symbol, s.direction, e.touched_ts FROM br_test_event e JOIN br_test_signal s ON s.sig_id = e.sig_id WHERE e.level = 'SL' AND s.sig_id LIKE 'SW|%' AND e.touched_ts >= ?", (now - 96 * 3600,))]
        last = [r[0] for r in _fetchall(db, "SELECT status FROM br_test_signal WHERE sig_id LIKE 'SW|%' AND status IN ('SL', 'TP1', 'TP3', 'TIMEOUT') ORDER BY created_ts DESC LIMIT 10", ())]
        if len(last) == 10 and sum(1 for x in last if x == "SL") >= 8:
            streak = {"stops": sum(1 for x in last if x == "SL"), "text": "Зараз смуга стопів. Не зупиняємось.", "hist": "На історії сигнали після такої смуги давали +$2,30 — більше, ніж звичайні (+$1,40). Найчастіше кидають саме тут і пропускають угоди, які смугу відіграють."}
    except Exception:  # noqa: BLE001
        pass
    def _after(d) -> Optional[str]:
        if not str(d["sig_id"]).startswith("SW|"): return None
        t0 = float(d["created_ts"])
        if any(sy == d["symbol"] and dr != d["direction"] and t0 - 86400 <= ts <= t0 for sy, dr, ts in sl_ev):
            return "По цій монеті щойно був стоп у інший бік. Це не привід пропускати: такі сигнали на історії не гірші за звичайні."
        return None
    _geo = geo
    def _marks(d: Dict[str, Any]) -> List[Dict[str, str]]:
        """Підказки сигналу (день/час, біткоїн, пачка) — ті самі, що на картці в Telegram: office_marks.signal_marks. Лише показ."""
        try:
            import office_marks as _mk
            ms = _mk.signal_marks(d, _hyp(d)); out = [dict(m, sti=_mk.ST_ICON[m["st"]]) for m in ms]
            vd = _mk.verdict(d, _hyp(d), ms)
            if vd and vd[0] == "top": out.insert(0, {"ico": "⭐", "sti": "", "st": "top", "title": "TOP — брати.", "hist": "Сигнал проходить найкращий набір правил: на історії він дає більше грошей при провалі у 2,4 раза меншому."})
            elif vd: out.insert(0, {"ico": "🟡" if vd[0] == "care" else "🚫", "sti": "", "st": "stop" if vd[0] == "stop" else "warn", "title": vd[1] + ".", "hist": "Причина — у рядках нижче. Сигнал Офіс усе одно записує, щоб перевіряти це правило."})
            return out
        except Exception: return []
    ST = {"NEW": "щойно прийшов", "SENT": "відкрито", "SL": "стоп", "TP1": "ціль", "TP3": "ціль", "TIMEOUT": "закрито за часом", "EXPIRED_UNSENT": "не надіслано", "CANCEL": "скасовано"}
    signals = []
    for d in sorted((d for d in rows if d["created_ts"] >= now - 48 * 3600 or d["status"] == "SENT"), key=lambda d: (d["status"] != "SENT", -d["created_ts"]))[:90]:   # усі АКТИВНІ незалежно від віку (СВІНГ живе до 10 діб) + закриті за 48 год
        same = open_same[d["direction"]] - (1 if d["status"] == "SENT" and "ENTRY" in d["ev"] else 0); mins = int((now - d["created_ts"]) / 60)
        try:
            import office_marks as _mka
            _hy_ = _hyp(d); _rk = float(_hy_.get("risk_usd") or R); _av = _mka.avg_note(d, _hy_)
        except Exception:  # noqa: BLE001
            _rk, _av = R, None
        signals.append({"risk_usd": _rk, "avg_usd": (round(_av[0] * _rk / 10.0, 2) if _av else None), "avg_win": (_av[1] if _av else None), "sig_id": d["sig_id"], "strat": _strat(d["sig_id"]), "flip": bool(_hyp(d).get("flip")), "seq": d["seq"], "sym": d["symbol"].replace("USDT", ""), "dir": d["direction"], "dir_ua": d["direction"],
                        "entry": _px(float(d["entry"])), "sl": _px(float(d["sl"])), "tp": _px(d["tp"]) if d["tp"] else "—", "tp_usd": (_usd(R * abs(d["tp"] - float(d["entry"])) / abs(float(d["entry"]) - float(d["sl"]))) if d["tp"] else ""),
                        "status": ST.get(d["status"], d["status"]), "open": d["status"] == "SENT", "res": _res(d, R), "kind": {"SL": "sl", "TP1": "tp", "TP3": "tp", "TIMEOUT": "time", "SENT": "open", "NEW": "open"}.get(d["status"], "none"), "ago": (f"{mins} хв тому" if mins < 90 else f"{mins // 60} год тому"), "at": _dm(d["created_ts"]), "day": (_day(d["created_ts"]) if str(d["sig_id"]).startswith(("SW|", "IM|")) else (_eve(d["created_ts"]) if str(d["sig_id"]).startswith("TD|") else None)), "after_stop": _after(d), "marks": _marks(d), "g": _geo(d), "age_h": round((now - float((d["ev"].get("ENTRY") or (d["created_ts"], 0))[0])) / 3600.0, 1), "lev": _verdict(d, same, -R * same, R, is_open=(d["status"] == "SENT" and "ENTRY" in d["ev"]))})
    try:
        import office_advice as _adv
        advice = _adv.recent(db, now)
    except Exception: advice = []
    return {"ok": True, "btc": btc_now(prices or {}, now), "advice": advice, "today": dict(_day(now), wd=_kd(now), td_now=_kh(now) >= 16), "streak": streak, "ts": now, "updated": _hm(now), "price_ts": price_ts, "price_at": _hm(price_ts) if price_ts else None, "stale": bool(not price_ts or now - price_ts > 120), "risk": R,
            "lev": lev, "note": "Рахую за сигналами Офісу, біржу не бачу. При різкому русі стоп може виконатись гірше за розрахунок.", "attention": att, "sums": sums, "groups": groups, "signals": signals, "order_authorized": False}


_ZK = {"SL": "sl", "BE": "time", "TP": "tp", "TP1": "tp", "TP3": "tp", "TIME": "time", "TIMEOUT": "time", "OPEN": "open", "SENT": "open"}


def _zg(sym: str, e: float, s: float, p: Any, tin: Any, out_t: Any = None, out_k: Optional[str] = None, out_px: Any = None, tf: str = "1h") -> Dict[str, Any]:
    """Числа для графіка монети у Звірці (вхід, Stop Loss, Take Profit, вихід) — той самий формат, що geo() в архіві. Лише показ (прохання власниці 13.12.2026)."""
    try:
        out = {"t": float(out_t), "k": out_k, "px": float(out_px) if out_px else None} if out_t else None
        return {"sym": sym, "e": float(e), "s": float(s), "p": float(p) if p else None, "t_in": float(tin), "out": out, "tf": tf}
    except Exception: return {}


def _zopen(prices: Dict[str, float], sym: str, dr: str, e: Any, sl: Any, R: float) -> Optional[float]:
    """Скільки зараз дала б відкрита тиха угода (замість риски «—» у Звірці)."""
    try:
        p = prices.get(sym); e = float(e); sl = float(sl)
        if p is None or abs(e - sl) <= 0: return None
        return R * (1 if dr == "LONG" else -1) * (float(p) - e) / abs(e - sl)
    except Exception: return None


def _ztf(pfx: str) -> str:
    return "4h" if pfx in ("SW", "DP", "PR", "CV") else ("15m" if pfx == "TD" else "1h")


def _zi(sym: str, dr: str, k: str, v: Optional[float], ts: Any, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Рядок монети у Звірці: «01.12 SOL LONG · Stop Loss · −$10» (+ чому і деталі для натискання)."""
    try: at = _dm(float(ts))[:5]
    except Exception: at = "—"
    return dict({"c": str(sym).replace("USDT", ""), "d": dr, "k": k, "usd": None if v is None else round(float(v), 1), "at": at}, **(extra or {}))


def _promise(strat: str, k: str, why: str) -> str:
    """Що обіцяла історія для цього правила (журнали CJ, CM, CO, CP, CQ, 528)."""
    if k == "top": return "На історії найкращий набір правил: +$352 на місяць при просадці 26% депозиту, проти +$268 і 62%, якщо брати все (журнал CP)."
    if strat == "ІНТРАДЕЙ" and "натовп" in why: return "На історії −$0,77 на сигнал, мінус у кожному році; рання фіксація не рятує. Не надсилається з 01.12.2026."
    if strat == "ІНТРАДЕЙ" and "біткоїн" in why: return "На історії такі сигнали давали −$2,70 на сигнал (у мінусі всі 3 роки)."
    if strat == "ІНТРАДЕЙ": return "На історії −$2,60 на сигнал, коли 4+ монети разом, і −$3,60, коли разом із біткоїном та ефіром."
    if strat == "ВІДСКОК": return "На широкій історії відскоків −$1,03 на сигнал (решта −$0,29)."
    if strat == "СВІНГ" and "біткоїн" in why: return "На історії +$0,90 на сигнал — слабше, ніж коли біткоїн за нас (+$1,90…+$2,40)."
    if strat == "СВІНГ": return "На історії пн, вт, сб, нд — близько +$0,65 на сигнал; ср–пт — близько +$2,40. Без слабких днів просадка депозиту менша."
    if strat == "ПРОБІЙ": return "На історії без пн, вт, сб, нд просадка депозиту менша (журнал CP)."
    return ""


def zvirka(db: str, prices: Optional[Dict[str, float]] = None, now: Optional[float] = None) -> Dict[str, Any]:
    """Живий підсумок стратегій: закриті (стоп / ціль / за часом) і відкриті угоди, суми при ризику RISK_USD. Без комісії."""
    from office_bridge import _fetchall
    now = time.time() if now is None else now; R = risk_usd(); prices = live_prices()["val"] if prices is None else prices; out = []
    for pfx, name in (("SW", "СВІНГ"), ("TD", "ІНТРАДЕЙ"), ("BN", "ВІДСКОК"), ("IM", "ПРОБІЙ"), ("RP", "ПОВТОР"), ("TR", "ВИХІД З КАНАЛУ"), ("PR", "ПРЯМОКУТНИК"), ("DP", "ГЛИБОКИЙ ПРОКОЛ"), ("CV", "ДИВЕРГЕНЦІЯ")):
        rs = _fetchall(db, "SELECT sig_id, symbol, direction, entry, sl, targets_json, status, created_ts FROM br_test_signal WHERE sig_id LIKE ? AND (msg_id IS NULL OR msg_id <> -1) ORDER BY created_ts", (pfx + "|%",))
        tout = {sid: px for sid, px in _fetchall(db, "SELECT sig_id, price FROM br_test_event WHERE level = 'TIMEOUT' AND sig_id LIKE ?", (pfx + "|%",))}
        evs: Dict[str, Dict[str, Any]] = {}
        for sid_, lv_, ts_, px_ in _fetchall(db, "SELECT sig_id, level, touched_ts, price FROM br_test_event WHERE sig_id LIKE ? AND level IN ('ENTRY', 'SL', 'TP1', 'TP3', 'TIMEOUT')", (pfx + "|%",)):
            evs.setdefault(sid_, {})[lv_] = (ts_, px_)
        ent = {sid for sid, x in evs.items() if "ENTRY" in x}
        s = {"name": name, "since": _dm(rs[0][7]) if rs else None, "sl": 0, "tp": 0, "time": 0, "time_unknown": 0, "closed_usd": 0.0, "open": 0, "open_usd": 0.0, "open_unknown": 0, "items": []}
        for sid, sym, dr, e, sl, tj, st, cts in rs:
            side = 1 if dr == "LONG" else -1; risk = abs(e - sl); v = None; k = None
            if risk <= 0: continue
            if st == "SL": s["sl"] += 1; s["closed_usd"] -= R; v, k = -R, "sl"
            elif st in ("TP1", "TP3"):
                try: tp = float((json.loads(tj) or [{}])[0].get("p")); v, k = R * abs(tp - e) / risk, "tp"; s["tp"] += 1; s["closed_usd"] += v
                except Exception: pass
            elif st == "TIMEOUT":
                if tout.get(sid) is not None: v, k = R * side * (float(tout[sid]) - e) / risk, "time"; s["time"] += 1; s["closed_usd"] += v
                else: s["time_unknown"] += 1
            elif st == "SENT" and sid in ent:
                s["open"] += 1; p = prices.get(sym); k = "open"
                if p is None: s["open_unknown"] += 1
                else: v = R * side * (p - e) / risk; s["open_usd"] += v
            if k:
                ev_ = evs.get(sid, {}); tp_ = None
                try: tp_ = float((json.loads(tj) or [{}])[0].get("p"))
                except Exception: tp_ = None
                ol = next((x for x in ("SL", "TP1", "TP3", "TIMEOUT") if x in ev_), None)
                g_ = _zg(sym, e, sl, tp_, (ev_.get("ENTRY") or (cts,))[0], ev_[ol][0] if ol else None, _ZK.get(ol or "", None), ev_[ol][1] if ol else None, _ztf(pfx))
                s["items"].append(_zi(sym, dr, k, v, cts, {"why": "НАДІСЛАНО — цей сигнал Офіс надіслав у Telegram.", "vk": "sent", "strat": name, "entry": _px(e), "sl": _px(sl),
                                                         "tp": _px(tp_) if tp_ else "—", "exit": _px(float(ev_[ol][1])) if ol and ev_[ol][1] else None, "marks": [], "g": g_}))
        s["items"] = s["items"][::-1][:60]                                                          # монети: найновіші зверху (прохання власниці 01.12.2026)
        s["closed_usd"] = round(s["closed_usd"], 0); s["open_usd"] = round(s["open_usd"], 0); out.append(s)
    muted = []
    try:                                            # сигнали СВІНГ, які Офіс НЕ надіслав (перегрів / повтор після стопа): скільки і чим закінчились — щоб бачити, чи відсів правильний
        for kind, name in (("SW_HOT", "перегріті"), ("SW_REP", "повтор після стопа"), ("SW_FLIP", "перевернутий СВІНГ"), ("SW_FLIP_L", "LONG, замість якого надіслано перевернутий SHORT"), ("SW_DAY", "СВІНГ не в ср–пт (не пачка)"), ("SW_PACKDAY", "СВІНГ-пачка в пн/вт/сб/нд"), ("CVCONV", "конвергенція CVD на BTC/ETH (LONG)"), ("SW_FLIP_MON", "перевернутий СВІНГ у понеділок"), ("SW_BOLL_FLAT", "СВІНГ-болінджер, коли біткоїн іде боком"), ("SW_STEPS", "СВІНГ SHORT при «сходинках угору» біткоїна"), ("SW_LATE", "СВІНГ SHORT, коли біткоїн уже впав на 15%+"), ("SW_BTCHOT", "СВІНГ SHORT, коли біткоїн перегрітий угору (RSI>70)"), ("SW_RALLY", "СВІНГ LONG на відскоку біткоїна під MA50"), ("SW_ALTRUN", "СВІНГ LONG, коли альти за тиждень уже сильно виросли"), ("SW_SWEPT", "СВІНГ LONG після проколу вниз"), ("SQZ", "стиск → вихід у боковику"), ("BOX3", "вихід з боковика на 3-й+ спробі"), ("BOXF", "вихід після хибного виносу"), ("MEGA_A", "SHORT після мегазлету (стоп над піком)"), ("MEGA_C", "SHORT після мегазлету (стоп +50%)"), ("BRK_S", "SHORT пробійний бар з довгого боковика"), ("BRK_L", "LONG пробійний бар з довгого боковика"), ("PLAN_D", "ранковий план: пробій межі дня BTC/ETH"), ("PLAN_20", "ранковий план: пробій 20-денного рівня альтів")):
            rs = _fetchall(db, "SELECT status, r, symbol, direction, bar_ts, entry, sl, tp, exit_px, exit_ts FROM sw_shadow WHERE kind = ? ORDER BY bar_ts DESC", (kind,))
            if kind.startswith("PLAN"): rs = [r for r in rs if r[0] not in ("PEND", "NOFILL")]      # лише картки, де стоп-ордер спрацював і угода закрилась
            why = {"SW_HOT": "НЕ НАДІСЛАНО — перегрів: ціна вже дуже далеко від середньої в бік угоди. На історії −$1,11 на сигнал.",
                   "SW_REP": "НЕ НАДІСЛАНО — повтор у той самий бік менше ніж за добу після Stop Loss цієї ж монети. На історії ≈ $0 на сигнал.",
                   "SW_FLIP_L": "НЕ НАДІСЛАНО — СВІНГ дав LONG на відкаті (RSI2), але біткоїн місяць іде боком, тому Офіс надіслав протилежну угоду SHORT (🟩 перевернутий СВІНГ). Тут видно, скільки дав би сам LONG. На історії −$2,23 на угоду.",
                   "SW_DAY": "НЕ НАДІСЛАНО — СВІНГ у понеділок, вівторок, суботу чи неділю, і разом прийшло менше 10. На історії слабші: ~+$0,70 на угоду проти ~+$2,40 у ср–пт.",
                   "SW_PACKDAY": "НЕ НАДІСЛАНО — СВІНГ-пачка (10+ в один бік) у понеділок, вівторок, суботу чи неділю. На історії 2024–26: 257 угод дали лише +$228 (менше $1 на угоду), без них найбільше падіння −$799 замість −$967 (журнал FX).",
                   "CVCONV": "ТИХИЙ ЗАПИС — конвергенція CVD на BTC/ETH: вершина ціни нижча за попередню, а покупки ринком (CVD) вищі. На історії 2022–26 LONG +$2,06 на угоду (ціль 6R), ≈2 на місяць; лише перевірка наживо (журнал GG).",
                   "SW_BOLL_FLAT": "НЕ НАДІСЛАНО — СВІНГ за правилом Боллінджера, а біткоїн іде боком. На історії в боковику такі СВІНГи в мінусі (LONG −$6, SHORT −$1,5 на угоду); без них падіння рахунку менше.",
                   "SW_BTCHOT": "НЕ НАДІСЛАНО — біткоїн перегрітий угору (RSI понад 70), але ще росте: SHORT вибиває. На історії −$7,20 (2022–24) і −$7,40 (2025–26) на угоду.",
                   "SW_LATE": "НЕ НАДІСЛАНО — біткоїн за 20 днів уже впав на 15%+: SHORT запізнілий. На історії −$3,74 (2022–24) і −$1,13 (2025–26) на угоду.",
                   "SW_RALLY": "НЕ НАДІСЛАНО — біткоїн під MA50, а MA20 повертає вгору: відскок усередині падіння, LONG часто вибиває. На історії −$2,66 на угоду.",
                   "SW_ALTRUN": "НЕ НАДІСЛАНО — альти за 7 днів уже на 3%+ сильніші за біткоїн: LONG запізнілий. На історії +$3,0 (2022–24) і −$1,3 (2025–26) на угоду; без них падіння рахунку −$816 замість −$1 000.",
                   "SW_SWEPT": "НЕ НАДІСЛАНО — за останні 24 год ціна вже проколола 20-барний мінімум і повернулась: рух відбувся до нашого входу. На історії такі СВІНГ LONG ≈ $0 в обох періодах.",
                   "SW_STEPS": "НЕ НАДІСЛАНО — біткоїн стоїть боком, але його мінімуми ростуть, а стеля рівна («сходинки вгору»): часто виходить угору. SHORT у такі дні на історії −$2,54 на угоду.",
                   "SW_FLIP_MON": "НЕ НАДІСЛАНО — перевернутий СВІНГ у понеділок (на історії понеділок для нього слабкий).",
                   "BOX3": "ТИХИЙ ЗАПИС — біткоїн іде боком, монета в каналі; вихід за межу на 3-й і далі спробі (раніше були хибні виноси). На історії 4+ спроба: +$2,19 на угоду, плюс щороку.",
                   "BOXF": "ТИХИЙ ЗАПИС — біткоїн іде боком; після хибного виносу з одного боку монета вийшла з іншого. На історії в боковику +$3,95 на угоду (мало угод).",
                   "SQZ": "ТИХИЙ ЗАПИС — коли біткоїн іде боком: монета довго стояла у вузькому діапазоні, потім закрилась за його межею. На історії в боковику +$1,05 на угоду. Якщо наживо так само — обговоримо.",
                   "MEGA_A": "ТИХИЙ ЗАПИС — монета за місяць злетіла у 5+ разів, через 8–19 днів ціна на 10–30% нижче піку. SHORT: стоп на 5% вище піку, ціль −40%, до 30 днів. На історії (50 випадків) +$1,49 на угоду, 54% у плюсі, у 2026 −$3,81 — НЕ ПІДТВЕРДЖЕНО.",
                   "MEGA_C": "ТИХИЙ ЗАПИС — те саме, що «стоп над піком», але стоп +50% від входу, ціль −50%. На історії +$1,58 на угоду, 64% у плюсі — НЕ ПІДТВЕРДЖЕНО.",
                   "BRK_S": "ТИХИЙ ЗАПИС — монета 60 днів стояла в боковику (не ширше ×1,6), потім денна свічка в 2+ рази більша за звичайну закрилась нижче боковика. SHORT: стоп за максимумом цієї свічки, ціль 3R, до 60 днів. На історії 2022–26 +$6,23 на угоду, 57% у плюсі (2024 −$1,27) — НЕ ПІДТВЕРДЖЕНО.",
                   "PLAN_D": "ТИХИЙ ЗАПИС — картка ранкового плану: стоп-ордер на пробій межі дня BTC/ETH за трендом BTC, стоп 0,5 ATR, ½ на +1 ATR і стоп у вхід, решта до 5 днів. На історії 2020–26 LONG +$2,62, SHORT +$1,15 на угоду — перевіряємо наживо.",
                   "PLAN_20": "ТИХИЙ ЗАПИС — картка ранкового плану: стоп-ордер на пробій 20-денного рівня альта за трендом BTC, той самий супровід. На історії LONG +$1,45, SHORT +$0,87 на угоду — перевіряємо наживо.",
                   "BRK_L": "ТИХИЙ ЗАПИС — монета 60 днів стояла в боковику, потім велика денна свічка закрилась вище боковика. LONG: стоп під верхом боковика, ціль 10R, до 120 днів. На історії +$7,51 на угоду, але в плюсі лише 17% (прибуток дають рідкі великі злети) — НЕ ПІДТВЕРДЖЕНО.",
                   "SW_FLIP": "ТИХИЙ ЗАПИС — СВІНГ дав LONG на відкаті (RSI2), а біткоїн місяць іде боком. Офіс тихо записав протилежну угоду SHORT. На історії: LONG −$2,23, SHORT +$2,38 на угоду, плюс щороку. Якщо наживо так само — увімкнемо."}[kind]
            if rs:
                closed = [float(r[1]) for r in rs if r[0] != "OPEN" and r[1] is not None]
                muted.append({"name": name, **({"strat": "ТИХИЙ ЗАПИС"} if kind in ("SW_FLIP", "SQZ", "BOX3", "BOXF", "MEGA_A", "MEGA_C", "BRK_S", "BRK_L", "PLAN_D", "PLAN_20") else {}), "n": len(rs), "closed": len(closed), "usd": round(R * sum(closed), 1), "open": len(rs) - len(closed),
                              "open_usd": round(sum(v_ for v_ in (_zopen(prices, r[2], r[3], r[5], r[6], R) for r in rs if r[0] == "OPEN") if v_ is not None), 1),
                              "items": [_zi(r[2], r[3], _ZK.get(r[0], "open"), (R * float(r[1])) if r[1] is not None else (_zopen(prices, r[2], r[3], r[5], r[6], R) if r[0] == "OPEN" else None), r[4],
                                            {"why": why, "vk": "skip", "strat": "СВІНГ", "entry": _px(float(r[5])), "sl": _px(float(r[6])), "tp": _px(float(r[7])), "exit": _px(float(r[8])) if r[8] else None, "marks": [],
                                             "g": _zg(r[2], r[5], r[6], r[7], r[4] + (86400 if kind.startswith(("MEGA", "BRK")) else 14400), r[9] if r[0] != "OPEN" else None, _ZK.get(r[0]), r[8], "1d" if kind.startswith(("MEGA", "BRK")) else "4h")}) for r in rs[:60]]})
        rs = _fetchall(db, "SELECT status, r, symbol, side, entry_ts, entry, sl, tgt, exit_ts FROM mirror_shadow ORDER BY entry_ts DESC", ())     # тихий журнал «дзеркальний рівень» (журнал CH): лише ті, де був вхід
        rs = [r for r in rs if r[0] in ("OPEN", "SL", "TP", "TIME")]
        if rs:
            closed = [float(r[1]) for r in rs if r[0] != "OPEN" and r[1] is not None]
            muted.append({"name": "дзеркальний рівень", "strat": "ТИХИЙ ЗАПИС", "n": len(rs), "closed": len(closed), "usd": round(R * sum(closed), 1), "open": len(rs) - len(closed),
                          "open_usd": round(sum(v_ for v_ in (_zopen(prices, r[2], "LONG" if int(r[3]) > 0 else "SHORT", r[5], r[6], R) for r in rs if r[0] == "OPEN") if v_ is not None), 1),
                          "items": [_zi(r[2], "LONG" if int(r[3]) > 0 else "SHORT", _ZK.get(r[0], "open"),
                                        (R * float(r[1])) if r[1] is not None else (_zopen(prices, r[2], "LONG" if int(r[3]) > 0 else "SHORT", r[5], r[6], R) if r[0] == "OPEN" else None), r[4],
                                        {"why": "ТИХИЙ ЗАПИС — дзеркальний рівень: ідея на перевірці, Офіс її не надсилав. Плюс тут означає, що ідея працює наживо.", "vk": "skip", "strat": "ТИХИЙ ЗАПИС",
                                         "entry": _px(float(r[5])) if r[5] else "—", "sl": _px(float(r[6])) if r[6] else "—", "tp": _px(float(r[7])) if r[7] else "—", "exit": None, "marks": [],
                                         "g": _zg(r[2], r[5], r[6], r[7], r[4], r[8] if r[0] != "OPEN" else None, _ZK.get(r[0]), None, "1h")}) for r in rs[:60]]})
    except Exception:  # noqa: BLE001
        pass
    try:
        rs = _fetchall(db, "SELECT sig_id, symbol, direction, entry, sl, targets_json, status, created_ts, hyp_json FROM br_test_signal WHERE sig_id LIKE 'TD|%' AND msg_id = -1 ORDER BY created_ts DESC", ())   # ІНТРАДЕЙ не надіслано — окремо за причиною (13.12.2026: раніше всі лежали під «натовп дуже за нас»)
        if rs:
            tout = {sid: px for sid, px in _fetchall(db, "SELECT sig_id, price FROM br_test_event WHERE level = 'TIMEOUT' AND sig_id IN (SELECT sig_id FROM br_test_signal WHERE sig_id LIKE 'TD|%' AND msg_id = -1)", ())}
            tdx = {sid_: (ts_, lv_) for sid_, lv_, ts_ in _fetchall(db, "SELECT sig_id, level, touched_ts FROM br_test_event WHERE level IN ('SL', 'TP1', 'TP3', 'TIMEOUT') AND sig_id IN (SELECT sig_id FROM br_test_signal WHERE sig_id LIKE 'TD|%' AND msg_id = -1)", ())}
            try:
                from office_td.live import MUTE_WHY as _MW
            except Exception: _MW = {}
            _MW = dict(_MW, CROWD="НЕ НАДІСЛАНО — натовп уже дуже в наш бік (майже всі на біржі вже стоять у цей бік), ціна часто розвертається. На історії −$0,77 на сигнал, мінус у кожному році; рання фіксація не рятує.")
            NM = {"CROWD": "натовп дуже за нас", "BTC": "біткоїн за добу проти нас", "PACK": "пачка: багато монет одразу", "POCKET": "«кишеня»: рух уже пройшов", "TIGHT": "стоп ≤0,3% від входу", "LATE": "SHORT після падіння BTC на 15%+",
                  "WEAK": "слабкий сигнал", "BTCHOT": "біткоїн перегрітий", "RALLY": "відскок BTC під MA50", "ALTRUN": "альти вже виросли", "STEPS": "«сходинки вгору»"}
            grp: Dict[str, Dict[str, Any]] = {}
            for sid, sym, dr, e, sl, tj, st, cts, hj in rs:
                try: mu = str((json.loads(hj or "{}") or {}).get("mute") or "")
                except Exception: mu = ""
                why = _MW.get(mu, "НЕ НАДІСЛАНО — Офіс тихо записав цей сигнал.")
                G = grp.setdefault(mu, {"its": [], "closed": []}); its = G["its"]; closed = G["closed"]
                side = 1 if dr == "LONG" else -1; risk = abs(e - sl); v = None
                if risk <= 0: continue
                try: tp = float((json.loads(tj) or [{}])[0].get("p"))
                except Exception: tp = None
                if st == "SL": v = -R
                elif st in ("TP1", "TP3") and tp: v = R * abs(tp - e) / risk
                elif st == "TIMEOUT" and tout.get(sid) is not None: v = R * side * (float(tout[sid]) - e) / risk
                elif st == "SENT" and prices.get(sym) is not None: v = R * side * (prices[sym] - e) / risk
                if v is not None and st != "SENT": closed.append(v)
                ol = {"SL": "sl", "TP1": "tp", "TP3": "tp"}.get(st)
                its.append(_zi(sym, dr, _ZK.get(st, "open"), v, cts, {"why": why, "vk": "skip", "strat": "ІНТРАДЕЙ", "entry": _px(e), "sl": _px(sl), "tp": _px(tp) if tp else "—", "exit": None, "marks": [],
                                                                       "g": _zg(sym, e, sl, tp, cts, (tdx.get(sid) or (None,))[0], "time" if st == "TIMEOUT" else ol, None, "15m")}))
            for mu, G in sorted(grp.items(), key=lambda kv: -len(kv[1]["its"])):
                its, closed = G["its"], G["closed"]
                muted.append({"name": NM.get(mu, mu or "інше"), "strat": "ІНТРАДЕЙ", "n": len(its), "closed": len(closed), "usd": round(sum(closed), 1), "open": len(its) - len(closed), "items": its[:60]})
    except Exception:  # noqa: BLE001
        pass
    marked = []
    try:                                            # правила-позначки (⭐ TOP / ⚠️ ПРОПУСТИТИ / ⛔ НЕ БРАТИ): чому, що обіцяла історія і чи правило ще працює наживо (прохання власниці 01.12.2026)
        import office_marks as _mk
        g: Dict[tuple, Dict[str, Any]] = {}; base: Dict[str, List[float]] = {}; rest: Dict[str, List[float]] = {}
        for d in _rows(db, now - 90 * 86400, silent=True):
            if "ENTRY" not in d["ev"] or d["status"] not in ("SL", "TP1", "TP3", "TIMEOUT", "SENT"): continue
            hy = _hyp(d); ms = _mk.signal_marks(d, hy); vd = _mk.verdict(d, hy, ms); st = _strat(d["sig_id"]); v = None
            if hy.get("mute") == "CROWD": vd = ("skip", "ПРОПУСТИТИ — натовп уже дуже в наш бік, ціна часто розвертається")
            if hy.get("mute") == "LATE": vd = ("skip", "ПРОПУСТИТИ — біткоїн за 20 днів уже впав на 15%+, SHORT запізнілий")
            if hy.get("mute") == "BTCHOT": vd = ("skip", "ПРОПУСТИТИ — біткоїн перегрітий угору (RSI>70), SHORT вибиває")
            if hy.get("mute") == "ALTRUN": vd = ("skip", "ПРОПУСТИТИ — альти за тиждень уже сильно виросли, LONG запізнілий")
            if hy.get("mute") == "RALLY": vd = ("skip", "ПРОПУСТИТИ — відскок біткоїна під MA50, LONG часто вибиває")
            if hy.get("mute") == "PR_SHORT": vd = ("skip", "ПРОПУСТИТИ — ПРЯМОКУТНИК униз поки лише тихо (на історії 2022–24 у мінусі)")
            if hy.get("mute") == "WEAK": vd = ("skip", "ПРОПУСТИТИ — слабкий сигнал: попереду немає близького рівня (наживо −$2 на угоду)")
            if hy.get("mute") == "STEPS": vd = ("skip", "ПРОПУСТИТИ — біткоїн у боковику робить «сходинки вгору», SHORT у такі дні на історії −$2,54")
            if hy.get("mute"): ms = ms + [{"ico": "🔕", "st": "warn", "title": "Цей сигнал Офіс не надсилав у Telegram — лише тихо записав.", "hist": "Так вирішено 01.12.2026, щоб не було зайвих повідомлень."}]
            e, sl = float(d["entry"]), float(d["sl"]); side = 1 if d["direction"] == "LONG" else -1
            if d["status"] == "SENT":
                p = prices.get(d["symbol"])
                if p is not None and abs(e - sl) > 0: v = R * side * (p - e) / abs(e - sl)
            else: v = _res(d, R)
            closed = d["status"] != "SENT" and v is not None
            if closed and (not vd or vd[0] == "top"): base.setdefault(st, []).append(v)            # «радили брати» (TOP або без позначки)
            if closed and (not vd or vd[0] != "top"): rest.setdefault(st, []).append(v)            # для TOP: усе, що не TOP
            if not vd: continue
            k = (st, vd[0], vd[1]); x = g.setdefault(k, {"strat": st, "k": vd[0], "why": vd[1], "n": 0, "closed": 0, "usd": 0.0, "open": 0, "open_usd": 0.0, "items": []})
            x["n"] += 1
            if d["status"] == "SENT":
                x["open"] += 1; x["open_usd"] += v or 0.0
            elif closed: x["closed"] += 1; x["usd"] += v; x.setdefault("cd", set()).add(int(float(d["created_ts"]) // 86400))
            g_ = geo(d); ex = (g_.get("out") or {}).get("px")
            x["items"].insert(0, _zi(d["symbol"], d["direction"], _ZK.get(d["status"], "open"), v, d["created_ts"],
                                     {"why": vd[1], "vk": vd[0], "silent": bool(hy.get("mute")), "strat": st, "entry": _px(e), "sl": _px(sl), "tp": _px(d["tp"]) if d.get("tp") else "—", "exit": _px(float(ex)) if ex else None,
                                      "marks": [{"t": m["ico"] + " " + _mk.ST_ICON[m["st"]] + " " + m["title"], "h": m.get("hist", "")} for m in ms], "g": g_}))
        order = {"top": 0, "care": 1, "skip": 2, "stop": 3}; NEED = 20
        for x in sorted(g.values(), key=lambda v: (v["strat"], order.get(v["k"], 9))):
            cmp_ = (rest if x["k"] == "top" else base).get(x["strat"], [])
            avg = x["usd"] / x["closed"] if x["closed"] else None; cavg = sum(cmp_) / len(cmp_) if cmp_ else None
            nd = len(x.pop("cd", set()) or ()); NEED_D = 10           # 07.12.2026: угоди одного дня ходять разом (одна подія) — рахуємо й різні дні
            if x["closed"] < NEED or len(cmp_) < NEED: stt, txt = "wait", f"Мало даних: закрито {x['closed']} з {NEED} потрібних. Рахуємо далі."
            elif nd < NEED_D: stt, txt = "wait", f"Мало даних: закрито {x['closed']} угод, але лише за {nd} різних днів — угоди одного дня рухаються разом, як одна. Потрібно {NEED_D} днів. Рахуємо далі."
            elif (avg > cavg) if x["k"] == "top" else (avg < cavg): stt, txt = "ok", "✅ Правило працює: " + ("TOP наживо кращі за решту." if x["k"] == "top" else "пропущені наживо гірші за ті, що радили брати.")
            else: stt, txt = "bad", "⚠️ Перевірити правило: " + ("TOP наживо НЕ кращі за решту." if x["k"] == "top" else "пропущені наживо НЕ гірші за взяті — можливо, правило більше не працює.")
            x.update(usd=round(x["usd"], 0), open_usd=round(x["open_usd"], 0), avg=None if avg is None else round(avg, 2), cmp_avg=None if cavg is None else round(cavg, 2), cmp_n=len(cmp_),
                     cmp_name="решта" if x["k"] == "top" else "радили брати", promise=_promise(x["strat"], x["k"], x["why"]), status=stt, status_text=txt); marked.append(x)
    except Exception as exc:  # noqa: BLE001
        print(f"[lev] zvirka marks: {type(exc).__name__}: {exc}", flush=True)
    try:
        from office_td import shadow_hold as _hold
        hold = _hold.summary(db, R)
    except Exception:  # noqa: BLE001
        hold = None
    return {"ok": True, "updated": _hm(now), "risk": R, "rows": out, "muted": muted, "marked": marked, "hold": hold}

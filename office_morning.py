"""☀️ Ранковий огляд біткоїна, ефіру й альтів (прохання власниці 11.12.2026: «щодня, без мого нагадування»).

Щоранку о 08:00 за Києвом (relay, monitor_briefing_scheduler) у чат Офісу. Простою мовою: де ціна, тренд, найближчі рівні,
що сьогодні вмикають/глушать наші правила, важливі новини дня. Чесно: напрям на день не передбачаємо — показуємо стан ринку
і те, що перевірено на історії. Не торговий сигнал. Вимикач MORNING_BRIEF=0."""
from __future__ import annotations

import html
import os
import time
from typing import Any, Callable, Dict, List, Optional


def enabled() -> bool:
    return os.getenv("MORNING_BRIEF", "1").strip().lower() in ("1", "true", "yes", "on")


def _px(v: float) -> str:
    s = f"{v:,.0f}" if v >= 1000 else (f"{v:,.2f}" if v >= 1 else f"{v:.4f}")
    return s.replace(",", " ").replace(".", ",")


def _pc(v: float) -> str:
    return (f"{100 * v:+.1f}%").replace(".", ",")


def _rsi(c: List[float], n: int = 14) -> float:
    ag = al = 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]; ag += (max(d, 0.0) - ag) / n; al += (max(-d, 0.0) - al) / n
    return 100.0 - 100.0 / (1.0 + ag / al) if al > 0 else 100.0


def coin_state(rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Стан монети з денних закритих свічок (останній рядок — учорашній день)."""
    if not isinstance(rows, list) or len(rows) < 61: return None
    c = [float(x["close"]) for x in rows]; h = [float(x["high"]) for x in rows]; l = [float(x["low"]) for x in rows]
    p = c[-1]; ma = lambda n: sum(c[-n:]) / n
    ma50 = ma(50); ma200 = ma(200) if len(c) >= 200 else None
    if ma200 and p > ma50 > ma200: trend = "up"
    elif ma200 and p < ma50 < ma200: trend = "down"
    else: trend = "mixed"
    lv = {"20-денний максимум": max(h[-20:]), "20-денний мінімум": min(l[-20:]), "60-денний максимум": max(h[-60:]), "60-денний мінімум": min(l[-60:]), "MA50": ma50}
    if ma200: lv["MA200"] = ma200
    m: Dict[float, List[str]] = {}
    for k, v in lv.items(): m.setdefault(round(v, 8), []).append(k)                     # однакові рівні — один рядок («20- і 60-денний максимум»)
    lv2 = [(v, " і ".join(ks)) for v, ks in m.items()]
    above = sorted(((v, k) for v, k in lv2 if v > p * 1.002), key=lambda x: x[0])
    below = sorted(((v, k) for v, k in lv2 if v < p * 0.998), key=lambda x: -x[0])
    return {"p": p, "d1": p / c[-2] - 1, "d7": p / c[-8] - 1, "d30": p / c[-31] - 1, "ma50": ma50, "ma200": ma200, "trend": trend, "rsi": _rsi(c),
            "up": above[:2], "dn": below[:2], "closes": c}


TREND_TXT = {"up": "📈 тренд угору (ціна вище MA50, а MA50 вище MA200)", "down": "📉 тренд униз (ціна нижче MA50, а MA50 нижче MA200)",
             "mixed": "↔️ без чіткого тренду (середні переплутані)"}


def _coin_block(name: str, s: Dict[str, Any]) -> List[str]:
    L = [f"<b>{name}</b> {_px(s['p'])} · за добу {_pc(s['d1'])} · за тиждень {_pc(s['d7'])} · за місяць {_pc(s['d30'])}", TREND_TXT[s["trend"]]]
    r = s["rsi"]
    if r >= 70: L.append(f"🔥 RSI {r:.0f} — перегрів угору")
    elif r <= 30: L.append(f"🧊 RSI {r:.0f} — перепроданість")
    if s["up"]: L.append("⬆️ опір: " + " · ".join(f"{_px(v)} ({k})" for v, k in s["up"]))
    if s["dn"]: L.append("⬇️ підтримка: " + " · ".join(f"{_px(v)} ({k})" for v, k in s["dn"]))
    return L


def _rules_today(now: float) -> List[str]:
    """Що сьогодні вмикають/глушать уже перевірені правила Офісу (ті самі функції, що й у сигналах)."""
    out: List[str] = []
    try:
        import office_marks as mk
        t = mk.btc_trend(now) or {}
        if mk.steps_block("SHORT", now): out.append("🪜 Біткоїн у боковику робить «сходинки вгору» — SHORT не надсилаємо")
        if t.get("c20") is not None and t["c20"] <= -0.15: out.append("📉 Біткоїн за 20 днів упав на 15%+ — SHORT уже запізнілі, не надсилаємо")
        if float(t.get("rsi") or 0) > 70: out.append("🔥 Біткоїн перегрітий (RSI понад 70) — SHORT не надсилаємо")
        if t.get("rally"): out.append("↩️ Біткоїн під MA50, але MA20 повертає вгору — LONG часто вибиває, не надсилаємо")
        if t.get("flat"): out.append("↔️ Біткоїн місяць іде боком — СВІНГ-болінджер не надсилаємо")
        a = mk.alts_run(now)
        if a is not None and a > 0.03: out.append(f"🏃 Альти за тиждень уже сильніші за біткоїн на {_pc(a)[1:]} — LONG по альтах не надсилаємо")
        if mk.ethbtc_low(now): out.append("🔄 ETH/BTC різко впав — гроші часто перетікають в альти, LONG по альтах відкриті навіть у пн/вт")
        if mk.bn_top(now): out.append("⭐ Умови для ВІДСКОК TOP — такі ВІДСКОКИ на історії ~9 з 10 у плюсі")
    except Exception:  # noqa: BLE001
        pass
    return out


def _news_today(now: float) -> List[str]:
    out: List[str] = []
    try:
        import office_marks as mk
        st, ev = mk._calendar(now)
        if st != "ok": return out
        from datetime import datetime, timedelta, timezone
        kyiv = timezone(timedelta(hours=2))
        try:
            from zoneinfo import ZoneInfo
            kyiv = ZoneInfo("Europe/Kyiv")
        except Exception:  # noqa: BLE001
            pass
        keys = ("CPI", "Consumer Price", "Nonfarm", "Non-Farm", "FOMC", "Fed Interest Rate", "Interest Rate Decision", "Federal Funds", "PCE", "Unemployment Rate")
        for e in sorted(ev, key=lambda x: x["ts"]):
            if not (now - 3600 <= e["ts"] <= now + 86400): continue
            if str(e.get("country") or "").upper() not in ("US", "USA", "UNITED STATES", ""): continue
            if not any(k.lower() in e["title"].lower() for k in keys): continue
            out.append(f"📅 {datetime.fromtimestamp(e['ts'], kyiv).strftime('%H:%M')} — {html.escape(e['title'])}")
    except Exception:  # noqa: BLE001
        pass
    return out[:4]


def build(now: Optional[float] = None, fetch: Optional[Callable] = None) -> Optional[str]:
    """HTML для Telegram. None — немає даних (не надсилаємо)."""
    now = time.time() if now is None else now
    if fetch is None:
        from office_market_data import fetch_candles_futures as fetch
    b = coin_state(fetch("BTCUSDT", "1d", 260, closed_only=True)); e = coin_state(fetch("ETHUSDT", "1d", 260, closed_only=True))
    if not b: return None
    L = ["☀️ <b>РАНКОВИЙ ОГЛЯД ОФІСУ</b>", ""] + _coin_block("₿ BTC", b)
    rng: List[str] = []
    for nm_, sym_, st_ in (("BTC", "BTCUSDT", b), ("ETH", "ETHUSDT", e)):
        if not st_: continue
        try:
            rows_ = fetch(sym_, "1d", 30, closed_only=True); h1 = fetch(sym_, "1h", 3, closed_only=True)
            p_now = float(h1[-1]["close"]) if isinstance(h1, list) and h1 else st_["p"]
            rng += day_plan(nm_, st_, p_now, rows_, b["p"] >= b["ma50"])
        except Exception:  # noqa: BLE001
            pass
    wd = time.gmtime(now).tm_wday
    if e:
        L += [""] + _coin_block("Ξ ETH", e)
        eb = e["d7"] - b["d7"]
        L.append("⚖️ ETH за тиждень рухається разом із BTC" if abs(eb) < 0.005 else f"⚖️ ETH за тиждень {'сильніший' if eb > 0 else 'слабший'} за BTC на {_pc(abs(eb))[1:]}")
    try:
        import office_marks as mk
        a = mk.alts_run(now)
        if a is not None:
            L += ["", "<b>🪙 Альти</b>: " + ("за тиждень сильніші за біткоїн" if a > 0.01 else ("за тиждень слабші за біткоїн" if a < -0.01 else "за тиждень рухаються разом із біткоїном")) + f" ({_pc(a)})"]
    except Exception:  # noqa: BLE001
        pass
    if b["trend"] == "up": L.append("👉 Біткоїн у тренді вгору — більшість альтів зазвичай рухаються за ним")
    elif b["trend"] == "down": L.append("👉 Біткоїн у тренді вниз — більшість альтів зазвичай рухаються за ним")
    else: L.append("👉 Біткоїн без чіткого тренду — альти частіше ходять кожен сам по собі")
    if rng:
        up = b["p"] >= b["ma50"]
        L += ["", f"<b>🎯 ПЛАН НА СЬОГОДНІ</b> — біткоїн {'вище' if up else 'нижче'} MA50, тому беремо лише <b>{'LONG' if up else 'SHORT'}</b> (на історії 2020–26 проти тренду BTC пробої в мінусі):"] + rng
        L += ["🚫 Не входити від рівнів проти руху (шорт від верхньої межі / лонг від нижньої): на історії мінус щороку.",
              "⏰ Ордер не спрацював до 08:00 завтра — скасувати; завтра нові рівні."]
    try:
        L += _setup_lines(setups(fetch))
    except Exception:  # noqa: BLE001
        pass
    nw = _news_today(now)
    if nw: L += ["", "<b>Новини США сьогодні</b> (ринок рухається сильніше, напрям наперед невідомий):"] + nw
    ru = _rules_today(now)
    L += ["", "<b>Що сьогодні роблять наші правила</b>:"] + (ru or ["✅ Особливих обмежень немає — сигнали йдуть як зазвичай"])
    L += ["", "<i>Напрям на день ніхто не знає напевно: це стан ринку, а не прогноз і не сигнал. Угоди — лише за картками Офісу.</i>"]
    return "\n".join(L)


def setups(fetch: Callable, symbols: Optional[List[str]] = None, near: float = 0.03) -> Dict[str, List[Dict[str, Any]]]:
    """Сетапи наших перевірених денних стратегій, які ЗАРАЗ формуються (на вчорашньому закритті):
    📦 ПРЯМОКУТНИК — монета в коробці (ті самі умови, що в office_td/boxes._box), до стелі ≤ near → закриття вище стелі дасть LONG;
    🎣 ГЛИБОКИЙ ПРОКОЛ — ціна ближче 1,5 ATR до 60-денного дна → прокол нижче дна на 0,75 ATR і закриття вище дна дасть LONG."""
    import numpy as np
    from office_td import boxes as bx
    from office_td.shadow_squeeze import _rows
    if symbols is None:
        from office_td.swing import SYMBOLS, COMMODITIES
        symbols = [x for x in SYMBOLS if x not in COMMODITIES]
    out: Dict[str, List[Dict[str, Any]]] = {"box": [], "deep": []}
    for sym in symbols:
        try:
            d = _rows(fetch, sym, 300)
            if d is None: continue
            _, h, l, c = d; n = len(c); p = float(c[-1])
            for L in bx.LS:
                b = bx._box(h, l, c, n, L) if n > L else None
                if b and 0 < b["top"] / p - 1 <= near:
                    out["box"].append({"sym": sym, "p": p, "lvl": b["top"], "dist": b["top"] / p - 1, "L": L, "bot": b["bot"], "nt": b["nt"]}); break
            if n >= 75:
                tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1]); atr = float(np.mean(tr[-14:])); lo = float(l[-60:].min())
                if atr > 0 and lo < p <= lo + 1.5 * atr:
                    out["deep"].append({"sym": sym, "p": p, "lvl": lo, "pierce": lo - 0.75 * atr, "dist": p / lo - 1})
        except Exception:  # noqa: BLE001
            continue
    out["box"].sort(key=lambda x: x["dist"]); out["deep"].sort(key=lambda x: x["dist"])
    return out


def _setup_lines(st: Dict[str, List[Dict[str, Any]]]) -> List[str]:
    L: List[str] = []
    if st["box"]:
        L += ["", "<b>📦 ПРЯМОКУТНИК формується</b> (денний графік; на історії пробій +$5,62 на угоду, 69 угод):"]
        for x in st["box"][:5]:
            nm = x["sym"].replace("USDT", "")
            L.append(f"• {nm}: {x['L']} днів у коробці {_px(x['bot'])}–{_px(x['lvl'])}, стелю торкалась {x['nt']} рази; до стелі {_pc(x['dist'])[1:]}. "
                     f"Денне закриття вище {_px(x['lvl'])} → сигнал LONG")
    if st["deep"]:
        L += ["", "<b>🎣 Біля 60-денного дна</b> (денний графік; глибокий прокол на історії +$3,12 на угоду, 53% у плюсі):"]
        for x in st["deep"][:5]:
            nm = x["sym"].replace("USDT", "")
            L.append(f"• {nm}: дно {_px(x['lvl'])}, ціна {_px(x['p'])}. Якщо за добу провалиться нижче {_px(x['pierce'])} і закриється вище {_px(x['lvl'])} → сигнал LONG")
    if L: L.append("<i>Це заготовки: сигнал буде лише тоді, коли Офіс надішле картку.</i>")
    return L


def _qty(risk_usd: float, e: float, sl: float) -> str:
    q = risk_usd / abs(e - sl) if e != sl else 0.0
    return (f"{q:.4f}" if q < 1 else (f"{q:,.2f}" if q < 1000 else f"{q:,.0f}")).replace(",", " ").replace(".", ",")


def day_plan(name: str, s: Dict[str, Any], p_now: float, rows: List[Dict[str, Any]], btc_up: bool, risk_usd: float = 10.0) -> List[str]:
    """Конкретні ордери на день (журнал HE, перевірка 01.01.2027 на 5-хв свічках BTC/ETH 2020–26; лише за трендом BTC щодо MA50):
    1) пробій межі «7 з 10» (ціна 08:00 ± 0,6 ATR) стоп-ордером, стоп 0,5 ATR за рівнем, ½ на +1 ATR і стоп у вхід, решта — 5 днів;
    2) пробій 20-денного макс/мін, той самий супровід. Напрям лише за трендом BTC (LONG над MA50, SHORT під)."""
    h = [float(x["high"]) for x in rows]; l = [float(x["low"]) for x in rows]; c = [float(x["close"]) for x in rows]
    if len(c) < 21: return []
    tr = [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(len(c) - 14, len(c))]; atr = sum(tr) / 14
    if atr <= 0: return []
    sd = 1 if btc_up else -1; side = "LONG" if btc_up else "SHORT"; verb = "купівлю" if btc_up else "продаж"
    hist = {("near", 1): "+$2,62", ("near", -1): "+$1,15", ("far", 1): "+$4,10", ("far", -1): "+$2,36"}
    out = [f"<b>{name}</b> (зараз {_px(p_now)}):"]
    lv20 = max(h[-20:]) if sd > 0 else min(l[-20:])
    for key, nm, lvl in (("near", f"пробій межі дня «7 з 10»", p_now + sd * 0.6 * atr), ("far", f"пробій 20-денного {'максимуму' if sd > 0 else 'мінімуму'}", lv20)):
        if (lvl - p_now) * sd <= 0: continue
        sl = lvl - sd * 0.5 * atr; tp = lvl + sd * atr
        out.append(f"   {'①' if key == 'near' else '②'} {side} — {nm}: стоп-ордер на {verb} <b>{_px(lvl)}</b> ({_pc(lvl / p_now - 1)}) · стоп <b>{_px(sl)}</b> · "
                   f"тейк ½ <b>{_px(tp)}</b>, потім стоп у вхід, решта — до 5 днів · розмір {_qty(risk_usd, lvl, sl)} при ${risk_usd:.0f} ризику "
                   f"(на історії {hist[(key, sd)]} на угоду, у плюсі 4 з 10)")
    return out if len(out) > 1 else []


def _touch_p(d_atr: float, far20: bool = False) -> str:
    """Імовірність торкнутись рівня за день за відстанню в ATR (all_lab v42, BTC і ETH 2022–26, стабільно в 2025–26)."""
    if d_atr <= 0.5: return "~6 з 10"
    if d_atr <= 1.0: return "~1 з 4"
    return "~1 з 50" if far20 else "~1 з 15"


def day_range(name: str, s: Dict[str, Any], p_now: float, rows: List[Dict[str, Any]]) -> List[str]:
    """Діапазон дня від 08:00 (all_lab v42): типовий хід у кожен бік 0,36 ATR(14 днів); у 7 з 10 днів не більше 0,6 ATR; у 9 з 10 — 1,1 ATR.
    Напрям на день на історії ~50/50 (окремі стани — нижче)."""
    h = [float(x["high"]) for x in rows]; l = [float(x["low"]) for x in rows]; c = [float(x["close"]) for x in rows]
    tr = [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(len(c) - 14, len(c))]; atr = sum(tr) / 14
    if atr <= 0: return []
    L = [f"📏 <b>{name} сьогодні</b> (від {_px(p_now)}): у 7 з 10 днів між {_px(p_now - 0.6 * atr)} і {_px(p_now + 0.6 * atr)}; "
         f"у 9 з 10 — між {_px(p_now - 1.1 * atr)} і {_px(p_now + 1.1 * atr)}. Звичайний хід у кожен бік ≈ {_px(0.36 * atr)}."]
    seen = set()
    for nm, lv, far in (("учорашній максимум", h[-1], False), ("учорашній мінімум", l[-1], False), ("20-денний максимум", max(h[-20:]), True), ("20-денний мінімум", min(l[-20:]), True)):
        if lv in seen: continue
        seen.add(lv); d = abs(lv - p_now) / atr
        if (("максимум" in nm) and lv > p_now) or (("мінімум" in nm) and lv < p_now):
            L.append(f"   • {nm} {_px(lv)} — торкнеться {_touch_p(d, far)}")
    return L

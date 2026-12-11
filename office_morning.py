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
    nw = _news_today(now)
    if nw: L += ["", "<b>Новини США сьогодні</b> (ринок рухається сильніше, напрям наперед невідомий):"] + nw
    ru = _rules_today(now)
    L += ["", "<b>Що сьогодні роблять наші правила</b>:"] + (ru or ["✅ Особливих обмежень немає — сигнали йдуть як зазвичай"])
    L += ["", "<i>Напрям на день ніхто не знає напевно: це стан ринку, а не прогноз і не сигнал. Угоди — лише за картками Офісу.</i>"]
    return "\n".join(L)

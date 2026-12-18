"""Позначки на картках (лише показ, нічого не блокують) + власний архів новин/календаря під кожен сигнал.
Правила позначок — з прогону сигналів AI Office на історії 12.10–16.11.2026 (docs/handoff/br-profitability/IMPROVEMENTS_LOG_UA.md, розділ I): ГІПОТЕЗА (5 тижнів, ринок падав), не доведені правила.
Архів: таблиця signal_news — для кожного сигналу події економічного календаря (FMP, ключ NEWS_API_KEY) навколо моменту сигналу; без ключа записується статус no_key. Мета — потім прогнати «що було навколо сигналу»."""
from __future__ import annotations
import json, os, time
from typing import Any, Dict, List, Optional

DDL = """CREATE TABLE IF NOT EXISTS signal_news (
    sig_id TEXT PRIMARY KEY, symbol TEXT, ts DOUBLE PRECISION NOT NULL, status TEXT NOT NULL, events_json TEXT, created_ts DOUBLE PRECISION NOT NULL)"""
_CACHE: Dict[str, Any] = {"day": None, "ts": 0.0, "events": None, "status": ""}


def enabled() -> bool:
    return os.getenv("SIGNAL_MARKS", "1").strip().lower() in ("1", "true", "yes", "on")


def rules_v2() -> bool:
    """Набір правил і вигляд карток, погоджений власницею 06.12.2026 (журнал DU–DX): сигнали «пропустити» НЕ надсилаються (тихий запис), на картці без пояснень —
    вхід/стоп/тейк, ⭐ TOP, пачка СВІНГу і рядок «як тримати». Вмикач RULES_V2 (типово 0 — доки власниця не погодить вигляд)."""
    return os.getenv("RULES_V2", "0").strip().lower() in ("1", "true", "yes", "on")


def ai_marks(snap: Dict[str, Any]) -> List[str]:
    """Позначки AI Office: LONG при падінні BTC (дн. режим), лондонська сесія. Кожна — окремий пункт."""
    if not enabled():
        return []
    out: List[str] = []
    try:
        d = str(snap.get("direction") or "").upper()
        regd = ((snap.get("market_at_signal") or {}).get("market") or {}).get("btc_regd")
        if d == "LONG" and regd is not None and int(regd) < 0:
            out.append("LONG при падінні BTC — на тесті слабше")
        ses = (snap.get("session_tag") or {}).get("session")
        if ses == "LONDON":
            out.append("лондонська сесія — на тесті слабше")
    except Exception:  # noqa: BLE001
        pass
    return out


def _calendar(now: float) -> tuple[str, List[Dict[str, Any]]]:
    """Події календаря за вчора–завтра (кеш 15 хв). (status, events[{title,ts,impact}])"""
    key = os.getenv("NEWS_API_KEY", "").strip()
    if not key:
        return "no_key", []
    if _CACHE["events"] is not None and now - _CACHE["ts"] < 900:
        return _CACHE["status"], _CACHE["events"]
    from datetime import datetime, timedelta, timezone
    import office_market_data as md
    d0 = datetime.fromtimestamp(now - 86400, timezone.utc).strftime("%Y-%m-%d"); d1 = datetime.fromtimestamp(now + 86400, timezone.utc).strftime("%Y-%m-%d")
    try:
        data = md._http_get_json("https://financialmodelingprep.com/stable/economic-calendar", {"from": d0, "to": d1, "apikey": key})
    except Exception as exc:  # noqa: BLE001
        return f"error:{getattr(exc, 'code', type(exc).__name__)}", []
    ev: List[Dict[str, Any]] = []
    for e in data if isinstance(data, list) else []:
        if not isinstance(e, dict):
            continue
        dt = md._parse_econ_dt(str(e.get("date") or e.get("time") or ""))
        title = str(e.get("event") or e.get("title") or "")[:100]
        if dt is None or not title:
            continue
        ev.append({"title": title, "ts": dt.timestamp(), "impact": str(e.get("impact") or e.get("importance") or "").lower(), "country": str(e.get("country") or "")[:8]})
    _CACHE.update({"ts": now, "events": ev, "status": "ok"})
    return "ok", ev


def record(db: str, sig_id: str, symbol: str, now: Optional[float] = None) -> Dict[str, Any]:
    """Записати знімок календаря під сигнал (один раз) і повернути {'status','events'} для позначок. Ніколи не кидає виняток."""
    now = time.time() if now is None else now
    try:
        from office_bridge import _execute, _fetchone
        _execute(db, DDL)
        row = _fetchone(db, "SELECT status, events_json FROM signal_news WHERE sig_id = ?", (sig_id,))
        if row:
            return {"status": row[0], "events": json.loads(row[1] or "[]")}
        st, ev = _calendar(now)
        keep = [e for e in ev if -12 * 3600 <= e["ts"] - now <= 24 * 3600]
        _execute(db, "INSERT INTO signal_news(sig_id, symbol, ts, status, events_json, created_ts) VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING", (sig_id, symbol, now, st, json.dumps(keep, ensure_ascii=False), now))
        return {"status": st, "events": keep}
    except Exception as exc:  # noqa: BLE001
        print(f"[marks] архів новин недоступний: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
        return {"status": "error", "events": []}


def news_marks(info: Dict[str, Any], now: Optional[float] = None) -> List[str]:
    """Пункт «📰» лише для подій, які сам календар позначив як high (або явна макро-подія), у вікні −2…+12 год."""
    if not enabled():
        return []
    now = time.time() if now is None else now
    out: List[str] = []
    for e in sorted(info.get("events") or [], key=lambda x: x["ts"]):
        dh = (e["ts"] - now) / 3600
        if "high" in str(e.get("impact")) and -2 <= dh <= 12:
            when = f"через {dh:.0f} год" if dh >= 0.5 else ("зараз" if dh > -0.5 else f"{-dh:.0f} год тому")
            out.append(f"новини: {e['title']} ({when})")
        if len(out) >= 2:
            break
    return out


PAIR_HOURS = 4.0


def opposite_recent_td(db: str, symbol: str, direction: str, now: Optional[float] = None) -> Optional[str]:
    """ІНТРАДЕЙ: якщо за останні 4 год по цій монеті вже був сигнал ІНТРАДЕЙ у ПРОТИЛЕЖНИЙ бік і він ще діє — текст попередження. Лише показ, сигнал не блокується.
    Історія 2024–2026 (журнал, розділ BC): 32 пари, перший +$10,29 на угоду, другий −$1,76. Вигляд погоджено власницею 26.11.2026."""
    if not enabled():
        return None
    try:
        import time as _t
        from office_bridge import _fetchone
        now = _t.time() if now is None else now
        row = _fetchone(db, "SELECT seq, created_ts FROM br_test_signal WHERE sig_id LIKE 'TD|%' AND symbol = ? AND direction != ? AND status IN ('NEW', 'SENT') AND (msg_id IS NULL OR msg_id <> -1) AND created_ts >= ? ORDER BY created_ts DESC LIMIT 1",
                        (symbol, direction, now - PAIR_HOURS * 3600))
        if row:
            mins = max(1, int(round((now - float(row[1])) / 60))); ago = f"{mins} хв" if mins < 90 else f"{int(round(mins / 60))} год"
            num = f" №{int(row[0])}" if row[0] else ""
            return f"{ago} тому був протилежний сигнал ІНТРАДЕЙ{num} по {symbol.replace('USDT', '')}. На історії в таких парах частіше правий перший"
    except Exception:  # noqa: BLE001
        pass
    return None


_LINK_PFX = {"ІНТРАДЕЙ": "TD", "СВІНГ": "SW", "ВІДСКОК": "BN"}


def links(db: str, *texts: Optional[str]) -> Dict[str, int]:
    """Для згадок «ІНТРАДЕЙ №N / СВІНГ №N / ВІДСКОК №N» у текстах позначок — номер повідомлення того сигналу в Telegram, щоб картка зробила згадку посиланням (прохання власниці 27.11.2026). Лише показ."""
    import re
    out: Dict[str, int] = {}
    try:
        from office_bridge import _fetchone
        for name, num in set(re.findall(r"(ІНТРАДЕЙ|СВІНГ|ВІДСКОК) №(\d+)", " ".join(t for t in texts if t))):
            row = _fetchone(db, "SELECT msg_id FROM br_test_signal WHERE sig_id LIKE ? AND seq = ? AND msg_id IS NOT NULL ORDER BY created_ts DESC LIMIT 1", (_LINK_PFX[name] + "|%", int(num)))
            if row and row[0]: out[f"{name} №{num}"] = int(row[0])
    except Exception:  # noqa: BLE001
        pass
    return out


def opposite_open(db: str, symbol: str, direction: str, own: str) -> Optional[str]:
    """Якщо інша стратегія (ІНТРАДЕЙ ↔ СВІНГ) вже тримає відкриту угоду по цій монеті у ПРОТИЛЕЖНИЙ бік — короткий текст попередження. Лише показ."""
    if not enabled():
        return None
    try:
        from office_bridge import _fetchone
        other, name = ("SW", "СВІНГ") if own == "TD" else ("TD", "ІНТРАДЕЙ")
        row = _fetchone(db, "SELECT direction, seq FROM br_test_signal WHERE sig_id LIKE ? AND symbol = ? AND direction != ? AND status IN ('NEW', 'SENT') AND (msg_id IS NULL OR msg_id <> -1) ORDER BY created_ts DESC LIMIT 1", (other + "|%", symbol, direction))
        if row:
            num = f" №{int(row[1])}" if row[1] else ""
            if own == "TD":                                   # пам'ятка (прохання власниці 01.12.2026; журнал CV): СВІНГ тримати, половину — за бажанням
                return (f"{name}{num} уже тримає {row[0]} по {symbol.replace('USDT', '')} — протилежно. Пам'ятка: СВІНГ тримайте; "
                        "якщо нервуєте — можна закрити половину СВІНГ (на історії майже те саме)")
            return f"{name}{num} уже тримає {row[0]} по {symbol.replace('USDT', '')} — протилежно"
    except Exception:  # noqa: BLE001
        pass
    return None


REPEAT_TEXT = "повторний сигнал після стопа цієї ж монети за останню добу, історично слабший"


def recent_stop(db: str, symbol: str, direction: str, now: Optional[float] = None, hours: float = 24.0) -> Optional[str]:
    """СВІНГ: якщо угоду по ЦІЙ ЖЕ монеті в ТОЙ САМИЙ бік вибило по стопу за останні `hours` годин — текст позначки. Лише показ, сигнал не блокується.
    Історія (durations_sw_60, 42 монети, 5 років, одна позиція на монету): повтор ≤1 доби після стопа ≈ $+0.08 на угоду (Bollinger −$0.72), проти $+1.33 у середньому."""
    if not enabled():
        return None
    try:
        import time as _t
        from office_bridge import _fetchone
        t = float(now if now is not None else _t.time())
        row = _fetchone(db, "SELECT 1 FROM br_test_event e JOIN br_test_signal s ON s.sig_id = e.sig_id WHERE e.level = 'SL' AND s.sig_id LIKE 'SW|%' AND s.symbol = ? AND s.direction = ? AND e.touched_ts >= ? AND e.touched_ts <= ? LIMIT 1", (symbol, direction, t - hours * 3600.0, t))
        if row:
            return REPEAT_TEXT
    except Exception:  # noqa: BLE001
        pass
    return None


def time_mark(sig_id: str, ts: float) -> Optional[tuple]:
    """Рядок «сильний / слабкий час» для картки (рішення власниці 28.11.2026: і в апці, і на картках у Telegram). Лише підказка, сигнал не блокується.
    СВІНГ і ПРОБІЙ — день тижня (ср–пт сильні; журнал BW, BY, CC); ІНТРАДЕЙ — вечір 16:00–24:00 за Києвом (журнал CD, гіпотеза до живої перевірки).
    Повертає (сильний?, заголовок, довідка з історії) або None."""
    if not enabled():
        return None
    try:
        from datetime import datetime, timezone
        try:
            from zoneinfo import ZoneInfo
            k = datetime.fromtimestamp(float(ts), ZoneInfo("Europe/Kyiv"))
        except Exception:  # noqa: BLE001
            k = datetime.fromtimestamp(float(ts) + 7200, timezone.utc)
        sid = str(sig_id)
        if sid.startswith(("SW|", "IM|")):
            name = ("Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця", "Субота", "Неділя")[k.weekday()]; strong = k.weekday() in (2, 3, 4)
            if sid.startswith("SW|"):
                hist = "На історії в середньому +$2,40 на сигнал при ризику $10." if strong else "На історії в середньому +$0,70 на сигнал при ризику $10, більше стопів."
            else:
                hist = "На історії в середньому +$3,40 на сигнал при ризику $10." if strong else "На історії в середньому +$1,90 на сигнал при ризику $10, провали більші."
            return strong, (f"{name} — сильний день. Брати." if strong else f"{name} — слабкий день. Краще пропустити."), hist
        if sid.startswith("TD|"):
            strong = k.hour >= 16; hm = f"{k.hour:02d}:{k.minute:02d}"
            return strong, (f"Сигнал о {hm} — сильний час (з 16:00 до 24:00). Брати." if strong else f"Сигнал о {hm} — слабший час. Сильний час: з 16:00 до 24:00."), \
                ("На історії вечірні в середньому +$2,40 на сигнал при ризику $10." if strong else "На історії в середньому +$0,20 на сигнал при ризику $10 і більшість провалів.")
    except Exception:  # noqa: BLE001
        pass
    return None


_BTC_DAYS: Dict[str, Any] = {"ts": 0.0, "rows": None}


def market_context(fetch, sym: str) -> Dict[str, Any]:
    """ТИХИЙ запис у момент сигналу (журнал CS, market_lab): 'tk1h' — частка ринкових покупок за останню годину (taker buy / об'єм, 5-хвилинки);
    'ls' — рахунки лонг/шорт Binance (globalLongShortAccountRatio, 5 хв). Сирі значення, без напряму. На картці НЕ показується, доки власниця не погодить."""
    out: Dict[str, Any] = {}
    try:
        r = fetch(sym, "5m", 12, closed_only=True)
        if isinstance(r, list) and len(r) >= 10 and all("taker_buy" in x for x in r):
            v = sum(float(x["volume"]) for x in r)
            if v > 0: out["tk1h"] = round(sum(float(x["taker_buy"]) for x in r) / v, 4)
    except Exception:  # noqa: BLE001
        pass
    try:                                                                     # монета за 24 год, % — для ⭐ TOP ІНТРАДЕЮ (журнал DO/DV: «кишеня» +2,1…4,0% у бік угоди)
        r = fetch(sym, "1h", 30, closed_only=True)
        if isinstance(r, list) and len(r) >= 26 and float(r[-25]["close"]) > 0: out["coin24"] = round(100.0 * (float(r[-1]["close"]) / float(r[-25]["close"]) - 1.0), 2)
    except Exception:  # noqa: BLE001
        pass
    try:
        from office_market_data import _http_get_json
        j = _http_get_json("https://fapi.binance.com/futures/data/globalLongShortAccountRatio", {"symbol": sym, "period": "5m", "limit": 1})
        if isinstance(j, list) and j: out["ls"] = round(float(j[-1]["longShortRatio"]), 4)
    except Exception:  # noqa: BLE001
        pass
    try:                                                    # місце монети за зростанням за 24 год серед монет СВІНГу (як вкладка Binance; журнал EG, all_lab v21)
        from office_market_data import _http_get_json
        from office_td.swing import SYMBOLS as _SY, COMMODITIES as _CM
        j = _http_get_json("https://fapi.binance.com/fapi/v1/ticker/24hr", {})
        if isinstance(j, list):
            uni = {s for s in _SY if s not in _CM and s != "BTCUSDT"}
            ch = sorted(((float(x["priceChangePercent"]), x["symbol"]) for x in j if x.get("symbol") in uni), reverse=True)
            if len(ch) >= 20 and sym in {s for _, s in ch}:
                out["rank24"] = 1 + [s for _, s in ch].index(sym); out["rank24_n"] = len(ch)
    except Exception:  # noqa: BLE001
        pass
    try:                                                    # «стіни» у стакані (≥ $500 тис.): кількість і найбільша з кожного боку — лише тихий запис
        from office_market_data import fetch_order_book_walls
        w = fetch_order_book_walls(sym)
        if isinstance(w, dict) and "total_whale_bids" in w:
            out["walls"] = {"bids": int(w.get("total_whale_bids") or 0), "asks": int(w.get("total_whale_asks") or 0), "sup": w.get("biggest_support"), "res": w.get("biggest_resistance")}
    except Exception:  # noqa: BLE001
        pass
    return out


def btc_context(fetch, side: int, now: Optional[float] = None) -> Dict[str, Any]:
    """У момент сигналу: {'btc24': BTC за добу, %; 'btc_lv': ціна сильної денної зони BTC ПОЗАДУ нас, якої він торкнувся за останні 4 год (LONG — підлога, SHORT — стеля)}.
    Те саме визначення, що в signal_life_lab (журнал CJ/CM/CO). Лише для рядків-підказок на картці; ніколи не кидає і нічого не блокує."""
    out: Dict[str, Any] = {}
    try:
        now = time.time() if now is None else now
        h = fetch("BTCUSDT", "1h", 30, closed_only=True)
        if not isinstance(h, list) or len(h) < 26: return out
        c = [float(x["close"]) for x in h]
        if c[-25] > 0: out["btc24"] = round(100.0 * (c[-1] / c[-25] - 1.0), 2)
        if c[-5] > 0: out["btc4"] = round(100.0 * (c[-1] / c[-5] - 1.0), 2)      # BTC за 4 год — для ⭐ TOP ІНТРАДЕЮ (журнал DV)
        import office_day_levels as ol
        if not _BTC_DAYS["rows"] or now - _BTC_DAYS["ts"] > 6 * 3600:
            d = fetch("BTCUSDT", "1d", 800, closed_only=True)
            if isinstance(d, list) and len(d) >= 60: _BTC_DAYS.update({"ts": now, "rows": [{"t": ol._ts(r), "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])} for r in d]})
        if _BTC_DAYS["rows"]:
            lv = [z for z in ol.find_levels(_BTC_DAYS["rows"]) if z["touch"] >= 10 or z["w"] >= 3]
            for i in range(len(h) - 4, len(h)):
                pc, hi, lo = float(h[i - 1]["close"]), float(h[i]["high"]), float(h[i]["low"])
                for z in lv:
                    if side > 0 and pc > z["hi"] and lo <= z["hi"]: out["btc_lv"] = float(z["hi"])
                    if side < 0 and pc < z["lo"] and hi >= z["lo"]: out["btc_lv"] = float(z["lo"])
    except Exception:  # noqa: BLE001
        pass
    return out


def _pct(v: float) -> str:
    return f"{float(v):+.1f}%".replace(".", ",").replace("-", "−")


def signal_marks(row: Dict[str, Any], hy: Dict[str, Any]) -> List[Dict[str, str]]:
    """Усі рядки-підказки сигналу в одному місці (картка в Telegram, плитка й деталі в апці). Рішення власниці 29.11.2026: кожній підказці свій значок, колір — лише на головному.
    Кожен пункт: {ico: 📅 / ₿ / 👥, st: ok / warn / stop, title, hist}. Числа — з історії (журнал BW, BY, CC, CD, CJ, CM, CO); усе це ГІПОТЕЗИ нашої автоматизації, лише показ.
    Вимкнути нові рядки (біткоїн, пачка): SIGNAL_BTC_MARK=0."""
    if not enabled(): return []
    out: List[Dict[str, str]] = []; sid = str(row.get("sig_id", "")); d = str(row.get("direction", "")).upper()
    if sid.startswith("SW|") and (hy or {}).get("reentry"):                          # 🔁 ПОВТОРНИЙ ВХІД (журнал FO, FV): лише свій рядок, фільтри дня/біткоїна до нього не застосовуємо
        out.append({"ico": "🔁", "st": "ok", "title": f"Повторний вхід: угоду СВІНГ №{(hy or {}).get('reentry_seq', '')} вибило стопом, а ціна повернулась нижче її входу. Брати.",
                    "hist": "На історії +$2,05 на вхід, 59% у плюсі. Не надсилаємо, якщо перед першим входом була бичача дивергенція CVD."})
        return out
    if sid.startswith("CV|"):                                                       # 💠 ДИВЕРГЕНЦІЯ: сила дивергенції (журнал FR, 18.12.2026)
        hy_ = hy or {}; t_ = hy_.get("cv_tier"); hh_ = hy_.get("hh_pct"); cd_ = hy_.get("cvdrop")
        if t_ is None and hh_ is not None and cd_ is not None:
            from office_td.cvd import tier as _tier
            t_ = _tier(float(hh_) / 100, float(cd_))
        det = (f"вершина +{float(hh_):.1f}% вище попередньої, покупці слабшають на {float(cd_):.2f}".replace(".", ",") if hh_ is not None and cd_ is not None else "")
        M = {"strong": ("💪", "ok", "Найсильніша дивергенція. Брати.", "На історії +$8,97 на угоду, 56% у плюсі (2022–24 і 2025–26 однаково)."),
             "good": ("💠", "ok", "Добра дивергенція. Брати.", "На історії +$4,32 на угоду, 42% у плюсі."),
             "weak": ("💠", "warn", "Слабка дивергенція — Офіс такі не надсилає.", "На історії +$1,32 на угоду."),
             "extreme": ("💠", "stop", "Покупці вже «вигоріли» — після такого часто відскок. Офіс такі не надсилає.", "На історії в боковику біткоїна −$1,73 на угоду.")}
        if t_ in M:
            ico, st, tt, hs = M[t_]; out.append({"ico": ico, "st": st, "title": tt + (f" ({det})" if det else ""), "hist": hs})
        return out
    try:
        ts = row.get("created_ts") or row.get("confirm_ts")
        tm = time_mark(sid, ts) if ts else None
        if tm: out.append({"ico": "📅", "st": "ok" if tm[0] else "warn", "title": tm[1], "hist": tm[2]})
    except Exception:  # noqa: BLE001
        pass
    if os.getenv("SIGNAL_BTC_MARK", "1").strip().lower() not in ("1", "true", "yes", "on"): return out
    nc = NONCRYPTO.get(str(row.get("symbol", "")).upper())
    if nc:                                                   # не криптомонета: правило біткоїна не застосовуємо (журнал CZ; рішення власниці 01.12.2026)
        out.append({"ico": "🔗", "st": "ok", "title": nc[0], "hist": nc[1]})
        return out
    try:
        v = (hy or {}).get("btc24")
        if v is not None and sid.startswith("BN|") and float(v) * (1 if d == "LONG" else -1) < -2:      # ВІДСКОК: журнал DL — на ЖИВИХ правилах «BTC проти > 2%» НЕ гірше (ранішній ⛔ був з широкого журналу CQ) → лише довідка
            out.append({"ico": "₿", "st": "warn", "title": f"Біткоїн за добу {_pct(v)}. Для ВІДСКОКУ це звично — він і ловить відскок після зливу. Рішення за вами.",
                        "hist": "На історії саме цих правил такі сигнали в плюсі в 2020–2025 (+$2,40…+$4,50 на сигнал при ризику $10), але у 2026 — у мінусі (−$3,12), як і решта ВІДСКОКІВ 2026 року."})
        if v is not None and sid.startswith(("SW|", "TD|")):
            rel = float(v) * (1 if d == "LONG" else -1); pct = _pct(v)
            if sid.startswith("TD|"):
                if rel < -2: out.append({"ico": "₿", "st": "stop", "title": f"Біткоїн проти нас ({pct} за добу). Не брати.", "hist": "На історії в середньому −$2,70 на сигнал при ризику $10."})
                elif rel > 0: out.append({"ico": "₿", "st": "ok", "title": f"Біткоїн за нас ({pct} за добу). Брати.", "hist": "На історії в середньому +$1,80 на сигнал при ризику $10."})
            else:
                if rel > 0: out.append({"ico": "₿", "st": "ok", "title": f"Біткоїн за нас ({pct} за добу). Брати.", "hist": "На історії в середньому +$2,40 на сигнал при ризику $10." if rel > 2 else "На історії в середньому +$1,90 на сигнал при ризику $10."})
                else: out.append({"ico": "₿", "st": "warn", "title": f"Біткоїн проти нас ({pct} за добу). Обережно: можна брати.", "hist": "На історії в середньому +$0,90 на сигнал при ризику $10: слабше, ніж коли біткоїн за нас (+$1,90), але в плюсі."})
        lv = (hy or {}).get("btc_lv")
        if lv is not None and sid.startswith("TD|"):
            px = f"{float(lv):,.0f}".replace(",", " ")
            out.append({"ico": "₿", "st": "ok", "title": f"Біткоїн відбився від своєї {'підлоги' if d == 'LONG' else 'стелі'} {px}. Брати.", "hist": "На історії в середньому +$2,00 на сигнал при ризику $10."})
        if sid.startswith("TD|"):
            cl = (hy or {}).get("cluster") or {}; n = int(cl.get("n") or 0) + 1; syms = set(cl.get("syms") or []) | {str(row.get("symbol", "")).replace("USDT", "")}
            w = "монета" if n % 10 == 1 and n % 100 != 11 else ("монети" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "монет")
            if n >= 4:
                out.append({"ico": "👥", "st": "warn", "title": f"Разом {n} {w} — весь ринок смикнувся одразу. Пропустити.", "hist": "На історії в середньому −$2,60 на сигнал при ризику $10. Обережно."})
            elif {"BTC", "ETH"} <= syms:
                out.append({"ico": "👥", "st": "warn", "title": "Разом із біткоїном та ефіром — весь ринок смикнувся одразу. Пропустити.", "hist": "На історії в середньому −$3,60 на сигнал при ризику $10. Обережно."})
            elif n >= 2:
                out.append({"ico": "👥", "st": "ok", "title": f"Разом {n} {w} в один бік. Брати.", "hist": "На історії в середньому +$2,50 на сигнал при ризику $10."})
        tk = (hy or {}).get("tk1h")
        if tk is not None and sid.startswith("TD|"):                       # «хто тисне» за годину до сигналу (журнал CS; згода власниці 01.12.2026)
            share = float(tk) if d == "LONG" else 1.0 - float(tk); who = "Покупці" if d == "LONG" else "Продавці"
            if share >= 0.5: out.append({"ico": "👊", "st": "ok", "title": f"{who} тиснуть у наш бік ({100 * share:.0f}% угод за годину). Брати.", "hist": "На історії в середньому +$1,29 на сигнал при ризику $10 (решта +$0,32)."})
            else: out.append({"ico": "👊", "st": "warn", "title": f"{who} тиснуть проти нас ({100 * share:.0f}% угод за годину на наш бік). Брати можна, але сигнал слабший.", "hist": "На історії в середньому +$0,35 на сигнал при ризику $10 (сильніші — +$1,29)."})
    except Exception:  # noqa: BLE001
        pass
    if sid.startswith("SW|") and (hy or {}).get("flip"):               # перевернутий СВІНГ: правила днів і біткоїна звичайного СВІНГ до нього не підходять (журнал DL)
        out = [m for m in out if m["ico"] not in ("📅", "₿")]
        try: mon = time.gmtime(float(row.get("created_ts") or row.get("confirm_ts"))).tm_wday == 0
        except Exception: mon = False
        if mon: out.insert(0, {"ico": "🔄", "st": "warn", "title": "Перевернутий СВІНГ у понеділок. Пропустити.",       # рішення власниці 05.12.2026 (журнал DL: пн −$0,70 на 97 угодах; по роках НЕ ПІДТВЕРДЖЕНО)
                               "hist": "На історії понеділок — єдиний мінусовий день (−$0,70 на угоду, 97 угод); інші дні +$1,46…+$4,48."})
        else: out.insert(0, {"ico": "🔄", "st": "ok", "title": "Перевернутий СВІНГ: беремо в будь-який день, крім понеділка, і незалежно від біткоїна за добу. Брати.",
                             "hist": "На історії +$2,38 на угоду при ризику $10; у плюсі всі дні тижня, крім понеділка (−$0,70); біткоїн за добу на результат не впливає."})
    return out


ST_ICON = {"ok": "✅", "warn": "⚠️", "stop": "⛔"}

# Як інструменти не-крипто ходять відносно біткоїна (журнал CZ, Binance з дати лістингу; історія коротка). Правило «біткоїн проти нас» — лише для криптомонет.
NONCRYPTO = {
    "NATGASUSDT": ("Газ живе своїм життям — біткоїн на нього не впливає. Брати за сигналом.", "На історії Binance у сильні дні біткоїна (±3%) газ ішов у той самий бік лише в 46% днів."),
    "CLUSDT": ("Нафта ходить трохи навпаки біткоїну — його падіння їй не шкодить. Брати за сигналом.", "На історії Binance: біткоїн −3% за день → нафта в середньому +1,6%; біткоїн +3% → нафта −3,2%."),
    "BZUSDT": ("Нафта ходить трохи навпаки біткоїну — його падіння їй не шкодить. Брати за сигналом.", "На історії Binance: біткоїн −3% за день → нафта в середньому +1,5%; біткоїн +3% → нафта −2,9%."),
    "XAUUSDT": ("Золото лише трохи залежить від біткоїна — фільтр біткоїна до нього не застосовуємо.", "На історії Binance золото рухається приблизно на третину руху біткоїна (біткоїн ±1% → золото ±0,3%)."),
    "XAGUSDT": ("Срібло лише трохи залежить від біткоїна — фільтр біткоїна до нього не застосовуємо.", "На історії Binance: біткоїн ±1% за день → срібло в середньому ±0,7%."),
    "NVDAUSDT": ("NVIDIA лише трохи залежить від біткоїна — фільтр біткоїна до неї не застосовуємо.", "На історії Binance: біткоїн ±1% за день → NVIDIA в середньому ±0,5%."),
    "SPCXUSDT": ("SpaceX лише трохи залежить від біткоїна — фільтр біткоїна до неї не застосовуємо.", "На історії Binance: біткоїн ±1% за день → SpaceX в середньому ±0,5%."),
}


def is_top(row: Dict[str, Any], hy: Dict[str, Any], marks: Optional[List[Dict[str, str]]] = None) -> bool:
    """⭐ TOP = сигнал проходить найкращий перевірений набір правил (журнал CP, P5: +$352/міс при просадці 26% депозиту проти +$268 і 62% у «брати все»):
    СВІНГ — середа–п'ятниця І біткоїн за добу за нас; ПРОБІЙ — середа–п'ятниця; ІНТРАДЕЙ — біткоїн за добу НЕ проти більш ніж на 2% і НЕ велика пачка (4+ монет або BTC разом з ETH).
    Якщо даних про біткоїн на сигналі немає — не TOP (не вгадуємо). Лише позначка."""
    try:
        if not enabled() or os.getenv("SIGNAL_BTC_MARK", "1").strip().lower() not in ("1", "true", "yes", "on"): return False
        sid = str(row.get("sig_id", "")); ms = marks if marks is not None else signal_marks(row, hy)
        day = next((m for m in ms if m["ico"] == "📅"), None); btc = [m for m in ms if m["ico"] == "₿"]; pack = next((m for m in ms if m["ico"] == "👥"), None)
        if sid.startswith("IM|"): return bool(day and day["st"] == "ok")
        if str(row.get("symbol", "")).upper() in NONCRYPTO: return False        # TOP перевірено лише на криптомонетах
        if (hy or {}).get("btc24") is None: return False
        if sid.startswith("SW|"): return bool(day and day["st"] == "ok" and btc and btc[0]["st"] == "ok")
        if sid.startswith("TD|"):
            base = not any(m["st"] == "stop" for m in btc) and not (pack and pack["st"] == "warn")
            if os.getenv("TD_TOP_V2", "1").strip().lower() not in ("1", "true", "yes", "on"): return base
            # Рішення власниці 06.12.2026 (журнал DV): ⭐ TOP ІНТРАДЕЮ лише коли біткоїн і за добу, і за 4 год іде в бік угоди, і монета за добу НЕ пройшла вже +2,1…4,0% у бік угоди.
            # На історії 2024–2026: +$7,31 на угоду (528), плюс щороку; решта ІНТРАДЕЮ слабша. Немає даних — не TOP.
            sd = 1 if str(row.get("direction", "")).upper() == "LONG" else -1; hy_ = hy or {}
            if hy_.get("btc4") is None or hy_.get("coin24") is None: return False
            c24 = sd * float(hy_["coin24"])
            return base and sd * float(hy_["btc24"]) > 0 and sd * float(hy_["btc4"]) > 0 and not (2.1 < c24 <= 4.0)
    except Exception:  # noqa: BLE001
        pass
    return False


def btc_mark(sig_id: str, hyp: Dict[str, Any], direction: str) -> Optional[tuple]:
    """СВІНГ: рядок «біткоїн за добу в наш бік / проти нас» (рішення власниці 29.11.2026; вигляд показано до ввімкнення). Лише підказка, сигнал не блокується.
    Історія (журнал CJ, G; 42 монети, 2020–2026, 11 888 сигналів): BTC за добу за нас +$1,94 на сигнал, за нас > 2% +$2,36, проти нас +$0,87 — різниця в усі 3 періоди. ГІПОТЕЗА (наша автоматизація).
    Повертає (сильний?, заголовок, довідка) або None. Вигляд ще погоджується з власницею → типово ВИМКНЕНО; увімкнути: SIGNAL_BTC_MARK=1."""
    if not enabled() or os.getenv("SIGNAL_BTC_MARK", "1").strip().lower() not in ("1", "true", "yes", "on") or not str(sig_id).startswith("SW|"):
        return None
    try:
        v = (hyp or {}).get("btc24")
        if v is None: return None
        rel = float(v) * (1 if str(direction).upper() == "LONG" else -1); pct = f"{float(v):+.1f}%".replace(".", ",").replace("-", "−")
        if rel > 0:
            return True, f"Біткоїн за добу в наш бік ({pct}).", ("На історії такі угоди: +$2,40." if rel > 2 else "На історії такі угоди: +$1,90.")
        return False, f"Біткоїн за добу проти нас ({pct}).", "На історії такі угоди: +$0,90 — слабше, але в плюсі."
    except Exception:  # noqa: BLE001
        return None



def verdict(row: Dict[str, Any], hy: Dict[str, Any], marks: Optional[List[Dict[str, str]]] = None) -> Optional[tuple]:
    """Один верхній рядок на кожній картці, щоб нічого не тримати в голові (прохання власниці 29.11.2026): ('top' | 'stop' | 'skip', текст із причиною) або None, якщо даних замало.
    Той самий найкращий набір правил, що в is_top (журнал CP, P5). Сигнал усе одно надсилається й записується — це лише підказка."""
    try:
        if not enabled() or os.getenv("SIGNAL_BTC_MARK", "1").strip().lower() not in ("1", "true", "yes", "on"): return None
        sid = str(row.get("sig_id", "")); ms = marks if marks is not None else signal_marks(row, hy)
        if sid.startswith("BN|"): return ("top", "ВІДСКОК TOP — БРАТИ") if (hy or {}).get("bn_top") else None   # ВІДСКОК: без «НЕ БРАТИ» (журнал DL); TOP — журнал EH
        if sid.startswith("SW|") and (hy or {}).get("flip"):                       # перевернутий СВІНГ: біткоїна за добу не враховуємо; понеділок — пропустити (журнал DL)
            return ("skip", "ПРОПУСТИТИ — перевернутий СВІНГ у понеділок") if any(m["ico"] == "🔄" and m["st"] == "warn" for m in ms) else None
        if sid.startswith("SW|") and (hy or {}).get("reentry"): return None             # 🔁 повторний вхід: без «пропустити/обережно» від фільтрів СВІНГу
        if sid.startswith("CV|"):
            _strong = any(m.get("ico") == "💪" for m in (ms or []))
            return ("top", "TOP — БРАТИ") if ((hy or {}).get("cv_top") or _strong) else None   # 💠 ДИВЕРГЕНЦІЯ: TOP — біткоїн за добу −1%+ і сильна дивергенція (журнал FH)
        if not sid.startswith(("SW|", "TD|", "IM|")): return None
        if is_top(row, hy, ms): return "top", "TOP — БРАТИ"
        day = next((m for m in ms if m["ico"] == "📅"), None); btc = [m for m in ms if m["ico"] == "₿"]; pack = next((m for m in ms if m["ico"] == "👥"), None)
        if sid.startswith("TD|"):
            if any(m["st"] == "stop" for m in btc): return "stop", "НЕ БРАТИ — біткоїн за добу проти нас більш ніж на 2%"
            if pack and pack["st"] == "warn": return "skip", "ПРОПУСТИТИ — прийшло багато монет одразу, весь ринок смикнувся"
            return None
        name = "СВІНГ" if sid.startswith("SW|") else "ПРОБІЙ"
        if day and day["st"] != "ok": return "skip", f"ПРОПУСТИТИ — {name} беремо лише в середу, четвер і п'ятницю"
        if sid.startswith("SW|") and btc and btc[0]["st"] != "ok": return "care", "ОБЕРЕЖНО — біткоїн за добу проти нас. Можна брати, але на історії слабше (+$0,90 замість +$1,90)"   # рішення власниці 16.12.2026: не «пропустити», а «обережно»
    except Exception:  # noqa: BLE001
        pass
    return None


def avg_note(row: Dict[str, Any], hy: Dict[str, Any]) -> Optional[tuple]:
    """Скільки в середньому дає така угода на історії при ризику $10: (сума $, частка в плюсі %) або None (прохання власниці 18.12.2026: «пиши, скільки брати і скільки в середньому заробляємо»).
    Лише для видів, де середнє перевірене саме для цього відбору: 💠 ДИВЕРГЕНЦІЯ (журнал FH, FR)."""
    sid = str(row.get("sig_id", "")); hy = hy or {}
    if sid.startswith("SW|") and hy.get("reentry"): return 2.05, 59
    if sid.startswith("CV|"):
        t_ = hy.get("cv_tier")
        if t_ is None and hy.get("hh_pct") is not None and hy.get("cvdrop") is not None:
            from office_td.cvd import tier as _tier
            t_ = _tier(float(hy["hh_pct"]) / 100, float(hy["cvdrop"]))
        if t_ == "strong": return 8.97, 56
        if hy.get("cv_top"): return 7.00, 51
        if t_ == "good": return 4.32, 42
        return 3.08, 40
    return None


VERDICT_ICON = {"top": "⭐⭐⭐", "stop": "⛔", "skip": "⚠️", "care": "🟡"}


def side30_usd(db: str, direction: str, now: Optional[float] = None) -> Optional[float]:
    """Скільки за 30 днів дали ЗАКРИТІ надіслані сигнали Офісу в цей бік (усі види), $ при ризику $10: стоп −10, тейк +10×відстань, за часом — за ціною події. None — немає даних."""
    try:
        from office_bridge import _fetchall
        now = time.time() if now is None else now; tot = 0.0; n = 0
        rows = _fetchall(db, "SELECT s.sig_id, s.entry, s.sl, s.targets_json, s.status, e.price, e.touched_ts FROM br_test_signal s JOIN br_test_event e ON e.sig_id = s.sig_id AND e.level = s.status "
                             "WHERE s.direction = ? AND s.status IN ('SL', 'TP1', 'TP3', 'TIMEOUT') AND s.msg_id > 0 AND e.touched_ts >= ? "
                             "AND (s.sig_id LIKE 'SW|%' OR s.sig_id LIKE 'TD|%' OR s.sig_id LIKE 'BN|%' OR s.sig_id LIKE 'IM|%' OR s.sig_id LIKE 'RP|%' OR s.sig_id LIKE 'TR|%' OR s.sig_id LIKE 'PR|%' OR s.sig_id LIKE 'DP|%')", (direction, now - 30 * 86400))
        for sid, e, sl, tj, st, px, _t in rows:
            e, sl = float(e), float(sl); risk = abs(e - sl); sd = 1 if direction == "LONG" else -1
            if risk <= 0: continue
            if st == "SL": tot -= 10.0
            elif st in ("TP1", "TP3"): tot += 10.0 * abs(float(json.loads(tj)[0]["p"]) - e) / risk
            elif px is not None: tot += 10.0 * sd * (float(px) - e) / risk
            n += 1
        return round(tot, 0) if n else 0.0
    except Exception:  # noqa: BLE001
        return None


def apply_half_risk(db: str, hyp: Dict[str, Any], direction: str, now: Optional[float] = None) -> None:
    """RULES_V2 (журнал DY): якщо угоди в цей бік за 30 днів уже −$300 і гірше — ризик $5 (hyp.risk_usd = 5, hyp.side30). Лише розмір, сигнал надсилається."""
    if not rules_v2() or os.getenv("HALF_AFTER_LOSS", "1").strip().lower() not in ("1", "true", "yes", "on"): return
    v = side30_usd(db, direction, now)
    if v is not None and v <= -300: hyp["risk_usd"] = 5; hyp["side30"] = v


_STEPS: Dict[str, Any] = {"day": -1, "v": None}


def btc_steps(now: Optional[float] = None, fetch=None) -> Optional[str]:
    """«Сходинки» BTC у боковику (журнал EB, all_lab v12–v14): на останньому закритому дні BTC іде боком (btc_flat30) і за 10 днів
    мінімуми ростуть, а максимуми майже рівні → 'up' (дзеркально 'down'); інакше ''. None — немає даних. Раз на добу (кеш)."""
    now = time.time() if now is None else now; day = int(now // 86400)
    if _STEPS["day"] == day: return _STEPS["v"]
    v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        r = fetch("BTCUSDT", "1d", 60, closed_only=True)
        if isinstance(r, list) and len(r) >= 41:
            import numpy as _np
            from office_td.swing import btc_flat30
            h = _np.array([float(x["high"]) for x in r]); l = _np.array([float(x["low"]) for x in r]); c = _np.array([float(x["close"]) for x in r])
            flat = btc_flat30(list(c))
            xs = _np.arange(10); ls = _np.polyfit(xs, l[-10:], 1)[0] / c[-1] * 10; hs = _np.polyfit(xs, h[-10:], 1)[0] / c[-1] * 10
            v = ""
            if flat:
                if ls > 0.02 and abs(hs) < ls / 2: v = "up"
                elif hs < -0.02 and abs(ls) < abs(hs) / 2: v = "down"
    except Exception:  # noqa: BLE001
        v = None
    if v is not None: _STEPS.update({"day": day, "v": v})
    return v


STEPS_WHY = "НЕ НАДІСЛАНО — біткоїн стоїть боком, але його мінімуми ростуть, а стеля рівна («сходинки вгору»): часто виходить угору. SHORT у такі дні на історії −$2,54 на угоду."


def steps_block(direction: str, now: Optional[float] = None) -> bool:
    """Крок 4 (рішення власниці 07.12.2026): SHORT не надсилаємо, коли BTC у боковику робить «сходинки вгору». Вимкнути: STEPS_MUTE=0."""
    if direction != "SHORT" or not rules_v2() or os.getenv("STEPS_MUTE", "1").strip().lower() not in ("1", "true", "yes", "on"): return False
    return btc_steps(now) == "up"


_TREND: Dict[str, Any] = {"day": -1, "v": None}


def btc_trend(now: Optional[float] = None, fetch=None) -> Optional[Dict[str, Any]]:
    """BTC на останньому закритому дні (журнал EF, all_lab v16/v18/v19): c20 — зміна за 20 днів; rally — MA20 росте (проти 5 днів тому), а ціна під MA50. Кеш на добу."""
    now = time.time() if now is None else now; day = int(now // 86400)
    if _TREND["day"] == day: return _TREND["v"]
    v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        r = fetch("BTCUSDT", "1d", 260, closed_only=True)
        if isinstance(r, list) and len(r) >= 60:
            c = [float(x["close"]) for x in r]; hh = [float(x["high"]) for x in r]; ll = [float(x["low"]) for x in r]
            ma = lambda n, k=0: sum(c[len(c) - n - k:len(c) - k]) / n
            ag = al = 0.0
            for i in range(1, len(c)):                                                        # RSI14 Вайлдера (як у all_lab v18)
                d_ = c[i] - c[i - 1]; ag += (max(d_, 0.0) - ag) / 14.0; al += (max(-d_, 0.0) - al) / 14.0
            rsi = 100.0 - 100.0 / (1.0 + ag / al) if al > 0 else 100.0
            v = {"c20": c[-1] / c[-21] - 1.0, "rally": ma(20) > ma(20, 5) and c[-1] < ma(50), "rsi": rsi}
            if len(c) >= 201: v["above200"] = c[-1] > ma(200)
            try:
                from office_td.swing import btc_flat30
                v["flat"] = bool(btc_flat30(c))
            except Exception:  # noqa: BLE001
                pass
            w = ll[-30:]; v["dsl"] = 29 - w.index(min(w))                                   # днів від 30-денного мінімуму (як all_lab v18)
            tr = pd_ = md_ = 0.0; atr = pdi = mdi = adx = None
            for i in range(1, len(c)):                                                        # ADX14 Вайлдера
                t_ = max(hh[i] - ll[i], abs(hh[i] - c[i - 1]), abs(ll[i] - c[i - 1])); up = hh[i] - hh[i - 1]; dn = ll[i - 1] - ll[i]
                p_ = up if (up > dn and up > 0) else 0.0; m_ = dn if (dn > up and dn > 0) else 0.0
                tr += (t_ - tr) / 14.0; pd_ += (p_ - pd_) / 14.0; md_ += (m_ - md_) / 14.0
                if tr > 0:
                    pdi, mdi = 100 * pd_ / tr, 100 * md_ / tr; dx = 100 * abs(pdi - mdi) / (pdi + mdi) if (pdi + mdi) > 0 else 0.0
                    adx = dx if adx is None else adx + (dx - adx) / 14.0
            v["adx"], v["pdi"], v["mdi"] = adx, pdi, mdi
    except Exception:  # noqa: BLE001
        v = None
    if v is not None: _TREND.update({"day": day, "v": v})
    return v


BLOCK_WHY = {"STEPS": STEPS_WHY,
             "LATE": "НЕ НАДІСЛАНО — біткоїн за 20 днів уже впав на 15%+: SHORT запізнілий. На історії −$3,74 (2022–24) і −$1,13 (2025–26) на угоду.",
             "BTCHOT": "НЕ НАДІСЛАНО — біткоїн перегрітий угору (RSI понад 70), але ще росте: SHORT вибиває. На історії −$7,20 (2022–24) і −$7,40 (2025–26) на угоду.",
             "ALTRUN": "НЕ НАДІСЛАНО — альти за 7 днів уже на 3%+ сильніші за біткоїн: LONG запізнілий. На історії +$3,0 (2022–24) і −$1,3 (2025–26) на угоду.",
             "RALLY": "НЕ НАДІСЛАНО — біткоїн під MA50, а MA20 повертає вгору: відскок усередині падіння, LONG часто вибиває. На історії −$2,66 на угоду (мінус в обох періодах)."}


def block_reason(direction: str, now: Optional[float] = None, sym: Optional[str] = None) -> Optional[str]:
    """Тихий запис замість надсилання (RULES_V2): STEPS (крок 4), LATE (R7, згода 07.12.2026), BTCHOT (R8), RALLY (R9, згода 07.12.2026). Вимикачі: STEPS_MUTE, R7_MUTE, R9_MUTE."""
    if not rules_v2(): return None
    on = lambda k: os.getenv(k, "1").strip().lower() in ("1", "true", "yes", "on")
    if direction == "SHORT" and steps_block("SHORT", now): return "STEPS"
    t = btc_trend(now)
    if t:
        if direction == "SHORT" and on("R7_MUTE") and t["c20"] <= -0.15: return "LATE"
        if direction == "SHORT" and on("R8_MUTE") and float(t.get("rsi") or 0) > 70: return "BTCHOT"
        if direction == "LONG" and on("R9_MUTE") and t["rally"] and not eth_open(sym, now): return "RALLY"
    if direction == "LONG" and on("ALT_RUN_MUTE") and not _commodity(sym):                # A (згода власниці 10.12.2026, журнал EN)
        a = alts_run(now)
        if a is not None and a > 0.03: return "ALTRUN"
    return None



def bn_top(now: Optional[float] = None) -> bool:
    """⭐ ВІДСКОК TOP (журнал EH, all_lab v23; згода власниці 08.12.2026): BTC над MA200 і (нове 30-денне дно за 0–3 дні АБО ADX > 30 з −DI сильнішим).
    Вибрано на 2024 (92–98% у плюсі), перевірено на 2025–26 (73–87%). Лише позначка. Вимикач BN_TOP=0."""
    if os.getenv("BN_TOP", "1").strip() == "0": return False
    t = btc_trend(now)
    if not t or not t.get("above200"): return False
    return (t.get("dsl") is not None and t["dsl"] <= 3) or (t.get("adx") is not None and t["adx"] > 30 and (t.get("mdi") or 0) > (t.get("pdi") or 0))



_RS: Dict[str, Any] = {}


def rs30(sym: str, now: Optional[float] = None, fetch=None) -> Optional[float]:
    """Сила монети відносно BTC за 30 днів: (монета зараз / 30 днів тому) / (BTC зараз / 30 днів тому) − 1 (журнал EK, all_lab v24 N3). Кеш на 4 год. None — немає даних."""
    now = time.time() if now is None else now; key = (sym, int(now // 14400))
    if key in _RS: return _RS[key]
    v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        a = fetch(sym, "1d", 32, closed_only=True); b = fetch("BTCUSDT", "1d", 32, closed_only=True)
        if isinstance(a, list) and isinstance(b, list) and len(a) >= 31 and len(b) >= 31:
            v = (float(a[-1]["close"]) / float(a[-31]["close"])) / (float(b[-1]["close"]) / float(b[-31]["close"])) - 1.0
    except Exception:  # noqa: BLE001
        v = None
    if len(_RS) > 2000: _RS.clear()
    _RS[key] = v
    return v


def apply_rs_risk(hyp: Dict[str, Any], direction: str, sym: str, now: Optional[float] = None) -> None:
    """V3 (рішення власниці 08.12.2026, журнал EK, all_lab v26): LONG на монеті, що за 30 днів обігнала BTC → ризик $5; відстала → $15.
    Лише монети СВІНГу (на історії перевірено на них). Правило «$5 після −$300» має пріоритет (менший ризик). Вимикач RS_RISK=0."""
    if not rules_v2() or os.getenv("RS_RISK", "1").strip() == "0": return
    try:
        from office_td.swing import SYMBOLS as _SY, COMMODITIES as _CM
        if sym not in _SY or sym in _CM or sym == "BTCUSDT": return
    except Exception:  # noqa: BLE001
        return
    if direction == "SHORT":                                                                # 10.12.2026 (згода власниці, журнал EN): SHORT на монеті з бетою > 1,3 → $15
        if os.getenv("BETA_RISK", "1").strip() == "0": return
        b = beta60(sym, now)
        if b is None: return
        hyp["beta60"] = round(b, 2)
        if b > 1.3 and not (hyp.get("risk_usd") and float(hyp["risk_usd"]) < 10): hyp["risk_usd"] = 15; hyp["risk_why"] = "beta_hi"
        return
    if direction != "LONG": return
    v = rs30(sym, now)
    if v is None: return
    hyp["rs30"] = round(100 * v, 1)
    if hyp.get("risk_usd") and float(hyp["risk_usd"]) < 10: return                      # уже $5 після −$300 — лишаємо менший
    hyp["risk_usd"] = 5 if v > 0 else 15; hyp["risk_why"] = "rs_strong" if v > 0 else "rs_weak"



_ETH: Dict[str, Any] = {"day": -1, "v": None}


def ethbtc_low(now: Optional[float] = None, fetch=None) -> Optional[bool]:
    """ETH/BTC за 3 дні у нижніх 20% за ~2 роки (на вчорашньому закритті) — «гроші от-от перетечуть в альти» (журнал EM, all_lab v29–v33). Кеш на добу."""
    now = time.time() if now is None else now; day = int(now // 86400)
    if _ETH["day"] == day: return _ETH["v"]
    v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        e = fetch("ETHUSDT", "1d", 760, closed_only=True); b = fetch("BTCUSDT", "1d", 760, closed_only=True)
        if isinstance(e, list) and isinstance(b, list) and len(e) >= 200 and len(b) >= 200:
            n = min(len(e), len(b)); r = [float(e[-n + i]["close"]) / float(b[-n + i]["close"]) for i in range(n)]
            ch = [r[i] / r[i - 3] - 1 for i in range(3, n)]; q = sorted(ch)[int(0.2 * len(ch))]
            v = ch[-1] <= q
    except Exception:  # noqa: BLE001
        v = None
    if v is not None: _ETH.update({"day": day, "v": v})
    return v


def eth_open(sym: Optional[str], now: Optional[float] = None) -> bool:
    """Відкривач (згода власниці 10.12.2026): LONG по альту (не BTC/ETH) пропускаємо через блоки СВІНГ пн/вт/вихідні, R9, болінджер у боковику, коли ETH/BTC різко впав.
    На історії 2024–26: +160 угод (≈5/міс.), +$241, падіння не більше. Вимикач ETH_OPEN=0."""
    if not sym or sym in ("BTCUSDT", "ETHUSDT") or os.getenv("ETH_OPEN", "1").strip() == "0": return False
    return bool(ethbtc_low(now))


def _commodity(sym: Optional[str]) -> bool:
    try:
        from office_td.swing import COMMODITIES as _CM
        return bool(sym) and sym in _CM
    except Exception:  # noqa: BLE001
        return False


_ALT: Dict[str, Any] = {"day": -1, "v": None}


def alts_run(now: Optional[float] = None, fetch=None) -> Optional[float]:
    """A (журнал EN, all_lab v34/v36): медіана зміни за 7 днів монет СВІНГу (без BTC і сировини) мінус зміна BTC, на вчорашньому закритті. Кеш на добу.
    > 0,03 — «альти вже сильно виросли»: LONG не надсилаємо (тихий запис ALTRUN). Вимикач ALT_RUN_MUTE=0."""
    now = time.time() if now is None else now; day = int(now // 86400)
    if _ALT["day"] == day: return _ALT["v"]
    if now - float(_ALT.get("tried") or 0) < 3600: return None                              # невдала спроба — повтор не частіше ніж раз на годину
    _ALT["tried"] = now; v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        from office_td.swing import SYMBOLS as _SY, COMMODITIES as _CM
        ch = lambda r: float(r[-1]["close"]) / float(r[-8]["close"]) - 1.0
        b = fetch("BTCUSDT", "1d", 10, closed_only=True); rs = []
        for s in _SY:
            if s in _CM or s == "BTCUSDT": continue
            try:
                a = fetch(s, "1d", 10, closed_only=True)
                if isinstance(a, list) and len(a) >= 8: rs.append(ch(a))
            except Exception:  # noqa: BLE001
                pass
        if isinstance(b, list) and len(b) >= 8 and len(rs) >= 10:
            rs.sort(); m = rs[len(rs) // 2] if len(rs) % 2 else 0.5 * (rs[len(rs) // 2 - 1] + rs[len(rs) // 2])
            v = m - ch(b)
    except Exception:  # noqa: BLE001
        v = None
    if v is not None: _ALT.update({"day": day, "v": v})
    return v


_BETA: Dict[Any, Any] = {}


def beta60(sym: str, now: Optional[float] = None, fetch=None) -> Optional[float]:
    """Бета монети до BTC за 60 денних змін (як all_lab v34 U3). Кеш на добу. None — немає даних."""
    now = time.time() if now is None else now; key = (sym, int(now // 86400))
    if key in _BETA: return _BETA[key]
    v = None
    try:
        if fetch is None:
            from office_market_data import fetch_candles_futures as fetch
        a = fetch(sym, "1d", 62, closed_only=True); b = fetch("BTCUSDT", "1d", 62, closed_only=True)
        if isinstance(a, list) and isinstance(b, list) and len(a) >= 61 and len(b) >= 61:
            ca = [float(x["close"]) for x in a[-61:]]; cb = [float(x["close"]) for x in b[-61:]]
            ra = [ca[i] / ca[i - 1] - 1 for i in range(1, 61)]; rb = [cb[i] / cb[i - 1] - 1 for i in range(1, 61)]
            ma, mb = sum(ra) / 60, sum(rb) / 60
            cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / 59; var = sum((y - mb) ** 2 for y in rb) / 59
            v = cov / var if var > 0 else None
    except Exception:  # noqa: BLE001
        v = None
    if len(_BETA) > 2000: _BETA.clear()
    _BETA[key] = v
    return v


PACK_N = 11


def pack24(db: str, direction: str, now: Optional[float] = None) -> int:
    """Скільки НАДІСЛАНИХ сигналів Офісу (усі стратегії) у цей бік за останні 24 год."""
    from office_bridge import _fetchone
    now = time.time() if now is None else now
    r = _fetchone(db, "SELECT COUNT(*) FROM br_test_signal WHERE direction = ? AND created_ts >= ? AND created_ts < ? AND COALESCE(seq, 0) > 0 "
                      "AND (hyp_json IS NULL OR hyp_json NOT LIKE ?) AND (sig_id LIKE 'SW|%' OR sig_id LIKE 'TD|%' OR sig_id LIKE 'BN|%' OR sig_id LIKE 'IM|%' "
                      "OR sig_id LIKE 'RP|%' OR sig_id LIKE 'TR|%' OR sig_id LIKE 'PR|%' OR sig_id LIKE 'DP|%')", (direction, now - 86400, now, '%"mute"%'))   # 💠 CV не рахуємо: правило пачки перевірено без нього (18.12.2026)
    return int(r[0]) if r and r[0] is not None else 0


def apply_pack_risk(db: str, hyp: Dict[str, Any], direction: str, now: Optional[float] = None) -> None:
    """Згода власниці 10.12.2026 (журнал EN, all_lab v38–v39): якщо за добу вже 11+ наших сигналів у цей бік — ризик ×1,5 (не більше $15).
    На історії такі угоди +$10,31 проти +$4–5; за 2024–26 +$621, падіння −$1 029 замість −$1 005. Вимикач PACK_RISK=0."""
    if not rules_v2() or os.getenv("PACK_RISK", "1").strip() == "0" or hyp.get("mute"): return
    try:
        n = pack24(db, direction, now)
    except Exception:  # noqa: BLE001
        return
    if n < PACK_N: return
    r0 = float(hyp.get("risk_usd") or 10.0); r1 = min(r0 * 1.5, 15.0)
    hyp["pack24"] = n
    if r1 <= r0: return
    hyp["risk_usd"] = round(r1, 1)
    if hyp.get("risk_why"): hyp["risk_why0"] = hyp["risk_why"]
    hyp["risk_why"] = "pack"

"""Telegram-картка B&R · TEST: явно тестова, окрема нумерація «B&R-№», не плутається з основним Office2 («AI Office · №N»)."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional


def _n(x: float, sym: str) -> str:
    try:
        from office_price_format import format_px

        return format_px(float(x), sym).replace(".", ",")
    except Exception:  # noqa: BLE001
        return f"{float(x):.6g}".replace(".", ",")


def tag(seq: Any) -> str:
    return f"B&R-{int(seq)}" if seq else "B&R"


TD_TAG = "#ТЕСТ"


def is_td(row: Dict[str, Any]) -> bool:
    return str(row.get("sig_id", "")).startswith(("TD|", "SW|", "BN|", "IM|", "RP|", "TR|", "PR|", "DP|", "CV|"))


STRATS = {"TD": ("ІНТРАДЕЙ", "🟨", "#ffd500", "#2a2200", "15 хв · угоди до 2 діб"), "SW": ("СВІНГ", "🟦", "#0057b7", "#ffffff", "4 год · угоди до 10 діб"),
          "BN": ("ВІДСКОК", "🩷", "#EC4899", "#ffffff", "1 год · угоди до 2 діб"),     # рожевий (прохання власниці 06.12.2026: золотий плутався з жовтим ІНТРАДЕЄМ)
          "IM": ("ПРОБІЙ", "🟪", "#7C5CFF", "#ffffff", "1 год · угоди до 3 діб"),
          "RP": ("ПОВТОР", "🟥", "#E11D48", "#ffffff", "4 год · угоди до 60 діб"),
          "TR": ("ВИХІД З КАНАЛУ", "🔀", "#0891B2", "#ffffff", "1 день · угоди до 20 діб"),        # рішення власниці 07.12.2026: вихід після хибного виносу (колишній BOXF), бірюзовий
          "PR": ("ПРЯМОКУТНИК", "🟫", "#8B5E34", "#ffffff", "1 день · угоди до 20 діб"),
          "DP": ("ГЛИБОКИЙ ПРОКОЛ", "🎣", "#0F766E", "#ffffff", "1 день · угоди до 20 діб"),
          "CV": ("ДИВЕРГЕНЦІЯ", "💠", "#0891B2", "#ffffff", "4 год · угоди до 8 діб")}   # рішення власниці 07.12.2026: пробій великої коробки / другий вхід, коричневий   # п'ятий вид (рішення власниці 06.12.2026: новий колір): SHORT після видихлого відскоку сильного СВІНГу   # третій вид сигналу (рішення власниці 27.11.2026): лонг після глибокого зливу, на перевірці


FLIP_STRAT = ("СВІНГ", "🟩", "#15803D", "#ffffff", "4 год · угоди до 10 діб · ПЕРЕВЕРНУТО")    # перевернутий СВІНГ (рішення власниці 05.12.2026: інший колір, не помаранчевий)


def is_flip(row: Dict[str, Any]) -> bool:
    return str(row.get("sig_id", "")).startswith("SW|") and bool(_td_hyp(row).get("flip"))


TOP5_STRAT = ("ІНТРАДЕЙ ТОП-5", "🔥", "#C2410C", "#ffffff", "15 хв · угоди до 2 діб")   # рішення власниці 07.12.2026: окремий вигляд


def is_top5(row: Dict[str, Any]) -> bool:
    """ІНТРАДЕЙ SHORT на монеті з ТОП-5 зростання за 24 год (журнал EG: +$13 на угоду проти +$5). Вимикач MARK_TOP24=0."""
    if not str(row.get("sig_id", "")).startswith("TD|") or row.get("direction") != "SHORT": return False
    if __import__("os").getenv("MARK_TOP24", "1").strip() == "0": return False
    try: return 0 < int(_td_hyp(row).get("rank24") or 0) <= 5
    except (TypeError, ValueError): return False


def strat(row: Dict[str, Any]):
    """(назва, емодзі, колір шапки, колір тексту на шапці, підпис) за префіксом sig_id: TD → ІНТРАДЕЙ, SW → СВІНГ (перевернутий — зелений)."""
    if is_flip(row): return FLIP_STRAT
    if is_top5(row): return TOP5_STRAT
    return STRATS.get(str(row.get("sig_id", "")).split("|", 1)[0], STRATS["TD"])


def is_swing(row: Dict[str, Any]) -> bool:
    return str(row.get("sig_id", "")).startswith("SW|")


def is_h4(row: Dict[str, Any]) -> bool:
    """Сигнали на 4-год свічках (СВІНГ і ПОВТОР): вхід на закритті 4-год бару, картинка на 4-год свічках."""
    return str(row.get("sig_id", "")).startswith(("SW|", "RP|", "TR|", "PR|", "DP|", "CV|"))


def hold_hours(row: Dict[str, Any]) -> int:
    """Скільки тримати: ІНТРАДЕЙ — до 48 год, СВІНГ — до 10 діб."""
    if str(row.get("sig_id", "")).startswith("RP|"): return 1440
    if str(row.get("sig_id", "")).startswith("TR|"): return 480
    if str(row.get("sig_id", "")).startswith(("PR|", "DP|")): return 480
    if str(row.get("sig_id", "")).startswith("CV|"): return 192
    return 240 if is_swing(row) else (72 if str(row.get("sig_id", "")).startswith("IM|") else 48)


def hold_text(row: Dict[str, Any]) -> str:
    if str(row.get("sig_id", "")).startswith("RP|"): return "до 60 діб"
    if str(row.get("sig_id", "")).startswith("TR|"): return "до 20 діб"
    if str(row.get("sig_id", "")).startswith(("PR|", "DP|")): return "до 20 діб"
    if str(row.get("sig_id", "")).startswith("CV|"): return "до 8 діб"
    return "до 10 діб" if is_swing(row) else ("до 3 діб" if str(row.get("sig_id", "")).startswith("IM|") else "до 48 год")


def head(row: Dict[str, Any]) -> str:
    """Префікс повідомлень: «B&R LIVE · B&R-n» або «ІНТРАДЕЙ №n» / «СВІНГ №n»."""
    return f"{strat(row)[0]} №{int(row['seq'])}" if is_td(row) else f"B&R LIVE · B&R-{row['seq']}"


def _td_hyp(row: Dict[str, Any]) -> Dict[str, Any]:
    raw = row.get("hyp_json")
    try:
        return json.loads(raw) if isinstance(raw, str) else (raw or {})
    except Exception:  # noqa: BLE001
        return {}


def cluster_line(row: Dict[str, Any]) -> str | None:
    """Скільки інших монет дали сигнал у той самий бік тієї ж години (один рух, ризик складається). Немає даних або 0 — рядка немає."""
    c = _td_hyp(row).get("cluster") or {}
    try:
        n = int(c.get("n") or 0)
    except Exception:  # noqa: BLE001
        return None
    if n < 1: return None
    word = "монета" if n % 10 == 1 and n % 100 != 11 else ("монети" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "монет")
    verb = "дала" if n % 10 == 1 and n % 100 != 11 else "дали"
    syms = ", ".join(c.get("syms") or [])
    return f"Ще {n} {word}" + (f" ({syms})" if syms else "") + f" {verb} сигнал у той самий бік цієї години. Це один рух, ризик складається."


def warn_line(row: Dict[str, Any]) -> str | None:
    """Попередження: «Слабкий сигнал» (ГІПОТЕЗА, історія 2024-2026; hyp['warn']) або «Обережно» (hyp['caution'] — напр. акції в СВІНГу: історії лише ~10 міс.). Немає — рядка немає."""
    h = _td_hyp(row)
    w = [str(x) for x in (h.get("warn") or []) if x]
    c = [str(x) for x in (h.get("caution") or []) if x]
    if w:
        return "Слабкий сигнал: " + "; ".join(w + c)
    return ("Обережно: " + "; ".join(c)) if c else None


CALM_ATR_PCT = 0.023
CALM_TEXT = "🪶 ✅ Спокійна монета — такі сигнали на історії кращі"


def calm_line(row: Dict[str, Any]) -> str | None:
    """СВІНГ: «спокійна монета», якщо ATR(H4) < 2,3% ціни входу. Історія 2022–2026 (журнал, розділ AA): такі угоди дали +$2,2…2,4 на угоду проти +$0,5…0,7 у найрухливіших, в обох періодах. Лише показ."""
    if not is_swing(row):
        return None
    try:
        atr = float(_td_hyp(row).get("atr") or 0); entry = float(row["entry"])
        return CALM_TEXT if atr > 0 and entry > 0 and atr / entry < CALM_ATR_PCT else None
    except Exception:  # noqa: BLE001
        return None


def risk_of(row: Dict[str, Any]) -> float:
    """Ризик угоди в $: 10, або 5 — якщо угоди в цей бік за 30 днів уже −$300 (RULES_V2, журнал DY; hyp.risk_usd)."""
    try: return float(_td_hyp(row).get("risk_usd") or 10.0)
    except Exception: return 10.0  # noqa: BLE001


def risk_line(row: Dict[str, Any], hy: Optional[Dict[str, Any]] = None) -> str:
    """«💵 Ризик: $10 на угоду · у середньому +$4,32 (+0,4 ризику), у плюсі 42%» (прохання власниці 18.12.2026)."""
    R = risk_of(row); t = f"💵 <b>Ризик: ${R:.0f}</b> на угоду (стільки втратите, якщо спрацює Stop Loss)"
    why = {"cv_not_top": "не TOP — половинний ризик (на історії так падіння на чверть менше)", "rs_strong": "монета вже обігнала біткоїн", "rs_weak": "монета відстала від біткоїна",
           "beta_hi": "монета скаче сильніше за біткоїн", "pack": "за добу вже багато наших сигналів у цей бік"}.get(str(_td_hyp(row).get("risk_why") or ""))
    if why and R != 10: t += f"\n   ↳ ${R:.0f}, а не $10: {why}"
    try:
        import office_marks as _mk
        a = _mk.avg_note(row, hy if hy is not None else _td_hyp(row))
        if a: v = a[0] * R / 10.0; t += f"\n📊 На історії такі угоди в середньому <b>+${v:.2f}</b> (+{v / R:.1f} ризику), у плюсі {a[1]}%".replace(".", ",")
    except Exception:  # noqa: BLE001
        pass
    return t


def td_size(row: Dict[str, Any]) -> float:
    """Сума позиції в USDT (без плеча), щоб стоп коштував рівно ризик ($10 або $5): ризик / відстань до стопа."""
    entry, sl = float(row["entry"]), float(row["sl"])
    return risk_of(row) * entry / abs(entry - sl) if entry != sl else 0.0


def usd_fmt(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def build_td_card(row: Dict[str, Any]) -> str:
    """Проста картка TD: вхід, стоп, ціль у ціні, % і $ (при ризику $10 на угоду). Без службових термінів."""
    sym, d = row["symbol"], row["direction"]
    entry, sl = float(row["entry"]), float(row["sl"])
    risk = abs(entry - sl)
    tg = json.loads(row["targets_json"]) if isinstance(row.get("targets_json"), str) else row.get("targets") or []
    pc = lambda p: f"{abs(p - entry) / entry * 100:.2f}".replace(".", ",")
    hy = _td_hyp(row)
    L = [
        f"{strat(row)[1]} {strat(row)[0]} №{int(row['seq'])} · {sym} {'📈 LONG' if d == 'LONG' else '📉 SHORT'}",
        f"💰 Сума ${usd_fmt(td_size(row))}",
        f"🟡 Вхід {_n(entry, sym)} (ліміт)",
        f"🔴 Стоп {_n(sl, sym)} · −{pc(sl)}% = −$10",
    ]
    for t in tg[:1]:
        usd = 10 * abs(float(t["p"]) - entry) / risk if risk > 0 else 0.0
        L.append(f"🟢 Ціль {_n(t['p'], sym)} · +{pc(t['p'])}% = +${usd:.0f} (ліміт)")
    wl = warn_line(row)
    if wl: L.append("⚠️ " + wl.split(" (", 1)[0])
    if calm_line(row): L.append(calm_line(row))
    if hy.get("opp"): L.append("⚠️ " + str(hy["opp"]))
    if hy.get("pair"): L.append("⚠️ " + str(hy["pair"]))
    if hy.get("rep"): L.append("⚠️ " + str(hy["rep"]))
    n = (hy.get("cluster") or {}).get("n") or 0
    if n:
        syms = ", ".join((hy.get("cluster") or {}).get("syms") or [])
        word = "монета" if n % 10 == 1 and n % 100 != 11 else ("монети" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "монет")
        L.append(f"➕ Ще {n} {word}" + (f" ({syms})" if syms else "") + " у той самий бік — це один рух")
    if hy.get("why"): L.append("📌 " + str(hy["why"]))
    L.append("⏱ тримати " + str(hy.get("hold") or hold_text(row)))
    L.append(TD_TAG)
    return "\n".join(L)


def r_levels(row: Dict[str, Any]) -> list:
    """Ціни, на яких угода має +1R/+2R/+3R (від входу, за відстанню до стопа): лише орієнтири; справжня ціль — окремий рядок. ІНТРАДЕЙ ціль 3R → показуємо +1R, +2R; СВІНГ ціль 6R → +1R, +2R, +3R (🔒 на +2R = можна беззбиток)."""
    try:
        e, sl = float(row["entry"]), float(row["sl"]); risk = abs(e - sl)
        if risk <= 0: return []
        side = 1 if row["direction"] == "LONG" else -1
        top = 3 if is_swing(row) else 2
        out = [(k, e + side * k * risk) for k in range(1, top + 1)]
        try:                                                                                   # орієнтир за ціллю не показуємо (ПОВТОР: ціль ≈ 1 стоп)
            tp = float((json.loads(row["targets_json"]) if isinstance(row.get("targets_json"), str) else row.get("targets_json") or [{}])[0]["p"])
            out = [(k, p) for k, p in out if side * (p - tp) <= 1e-12]
        except Exception:  # noqa: BLE001
            pass
        return out
    except Exception:  # noqa: BLE001
        return []


HOLD_V2 = {"SW": "до тейку або 10 діб · стоп у беззбиток не переносити", "TD": "до тейку або 48 год",
           "BN": "до тейку або 2 доби · не закривати рано і не ставити беззбиток", "IM": "до тейку або 3 доби", "RP": "до тейку або 60 діб",
           "TR": "до тейку або 20 діб · стоп у беззбиток не переносити", "PR": "до тейку або 20 діб · стоп у беззбиток не переносити",
           "DP": "до тейку або 20 діб · стоп у беззбиток не переносити",
           "CV": "до тейку або 8 діб · стоп у беззбиток не переносити"}


def build_caption_v2(row: Dict[str, Any]) -> str:
    """Картка без пояснень (рішення власниці 06.12.2026): назва, напрям, ⭐ TOP, пачка, вхід/стоп/тейк, орієнтири, попередження про протилежні угоди, «як тримати».
    Пояснення (чому, позначки, історія) — лише в апці."""
    import html, re
    hy = _td_hyp(row); sym, d = row["symbol"], row["direction"]; pfx = str(row.get("sig_id", "")).split("|", 1)[0]
    plain = lambda x: re.sub(r"[\s\u00a0\u202f]", "", _n(x, sym)).replace(",", ".")
    tg = json.loads(row["targets_json"]) if isinstance(row.get("targets_json"), str) else row.get("targets") or []
    L = []
    try:
        import office_marks as _mk
        _vd = _mk.verdict(row, hy, _mk.signal_marks(row, hy))
        if _vd and _vd[0] == "top":
            L.append("⭐⭐⭐ <b>TOP — БРАТИ</b> ⭐⭐⭐")
            if pfx == "TD": L.append("<i>На історії такі ІНТРАДЕЇ: +$7 на угоду</i>")
            if pfx == "BN": L.append("<i>На історії такі ВІДСКОКИ: ~9 з 10 у плюсі</i>")
    except Exception:  # noqa: BLE001
        pass
    L += [f"{strat(row)[1]} <b>{html.escape(strat(row)[0])} №{int(row['seq'])}</b> · {html.escape(sym)}",
          ("📈 <b>LONG</b>" if d == "LONG" else "📉 <b>SHORT</b>") + (" · 🔄 <b>ПЕРЕВЕРНУТО</b>" if is_flip(row) else "")]
    pk = hy.get("pack") or {}
    if pk.get("no"): L.append(f"📦 <b>ПАЧКА №{int(pk['no'])}</b> · {int(pk.get('n') or 0)} СВІНГів в один бік")
    L += [f"🟡 Entry  <code>{plain(row['entry'])}</code> (ліміт)", f"🔴 Stop Loss  <code>{plain(row['sl'])}</code>"]
    if tg: L.append(f"🟢 Take Profit  <code>{plain(tg[0]['p'])}</code> (ліміт)")
    lv = r_levels(row)
    if lv: L.append("📍 орієнтири: " + " · ".join(f"+${10 * k} → <code>{plain(p)}</code>" for k, p in lv))
    for k_ in ("opp", "pair", "rep"):
        if hy.get(k_): L.append("⚠️ " + linkify(hy[k_], hy))
    if hy.get("risk_why") == "pack": L.append(f"🔺 <b>Ризик ${float(hy.get('risk_usd') or 10):g}, а не ${float(hy.get('risk_usd') or 10) / 1.5:g}</b> — за добу вже {int(hy.get('pack24') or 0)} наших сигналів у цей бік, такі угоди на історії найкращі")   # 10.12.2026
    elif hy.get("risk_why") == "rs_strong": L.append("🔻 <b>Ризик $5, а не $10</b> — монета вже обігнала біткоїн")            # V3 (08.12.2026)
    elif hy.get("risk_why") == "beta_hi": L.append("🔺 <b>Ризик $15, а не $10</b> — монета скаче сильніше за біткоїн, такі SHORT на історії кращі")   # 10.12.2026
    elif hy.get("risk_why") == "rs_weak": L.append("🔺 <b>Ризик $15, а не $10</b> — монета відстала від біткоїна")
    elif hy.get("risk_usd") and float(hy["risk_usd"]) < 10: L.append(f"🔻 <b>Ризик ${float(hy['risk_usd']):.0f}, а не $10</b>: угоди в цей бік за місяць уже −${abs(float(hy.get('side30') or 0)):.0f}")
    if pfx == "BN": L.append("📉 Після різкого падіння")
    if pfx == "RP":
        if hy.get("why"): L.append("📌 " + html.escape(str(hy["why"])))
        L.append("💪 На історії 70% таких угод у плюсі" if float(hy.get("mfe_r") or 5) >= 5 else "↘️ Менший рух (3–5 стопів) — на історії 6 з 10 у плюсі")
    if is_top5(row): L.append("🔥 Монета в ТОП-5 зростання за добу — такі SHORT на історії +$13")      # журнал EG (07.12.2026, згода власниці)
    if pfx == "SW" and hy.get("bigbox") and d == "LONG": L.append("📦 Монета нещодавно пробила велику коробку вгору")
    if pfx == "TR": L.append("🔀 Очікується: хибний винос " + ("униз → рух угору" if d == "LONG" else "угору → рух униз"))
    if pfx == "PR": L.append("📦 Очікується: " + (("вихід з коробки " if hy.get("kind") != "E2" else "після повернення до рівня — рух ") + ("угору" if d == "LONG" else "униз")))
    if pfx == "DP": L.append("🎣 Очікується: після вибивання стопів — рух угору")
    if pfx == "CV": L.append("💠 Ціна зробила вищий максимум, а покупці ринком слабшають (CVD нижче) — очікується розворот униз")
    L.append("⏱ тримати " + html.escape(HOLD_V2.get(pfx, hold_text(row))))
    if pfx not in ("TR", "PR", "DP", "CV"): L.append(TD_TAG)       # нові види — без #ТЕСТ (прохання власниці 07.12.2026)
    return "\n".join(L)


def build_td_caption_html(row: Dict[str, Any]) -> str:
    """Підпис під картинкою (HTML): назва, вхід/стоп/ціль стовпчиком із кружечками (ціни копіюються дотиком), «ще монети», скільки тримати, #ТЕСТ.
    Попередження «слабкий сигнал», сума та $/% — на картинці, не дублюються."""
    try:
        import office_marks as _mk0
        if _mk0.rules_v2(): return build_caption_v2(row)
    except Exception:  # noqa: BLE001
        pass
    import html, re
    hy = _td_hyp(row); sym, d = row["symbol"], row["direction"]
    plain = lambda x: re.sub(r"[\s\u00a0\u202f]", "", _n(x, sym)).replace(",", ".")
    tg = json.loads(row["targets_json"]) if isinstance(row.get("targets_json"), str) else row.get("targets") or []
    L = [f"{strat(row)[1]} <b>{html.escape(strat(row)[0])} №{int(row['seq'])}</b> · {html.escape(sym)}",
         ("📈 <b>LONG</b>" if d == "LONG" else "📉 <b>SHORT</b>") + (" · 🔄 <b>ПЕРЕВЕРНУТО</b>" if is_flip(row) else ""),   # вигляд погоджено власницею 29.11.2026: напрям окремим рядком і кольором
         risk_line(row, hy),
         f"🟡 Entry  <code>{plain(row['entry'])}</code> (ліміт)",
         f"🔴 Stop Loss  <code>{plain(row['sl'])}</code>"]
    if tg: L.append(f"🟢 Take Profit  <code>{plain(tg[0]['p'])}</code> (ліміт)")
    lv = r_levels(row)
    if lv: L.append("📍 орієнтири: " + " · ".join(f"+${10 * k} → <code>{plain(p)}</code>" + (" 🔒 беззбиток" if k == 2 and is_swing(row) else "") for k, p in lv))
    try:                                            # підказки: день/час, біткоїн, пачка — кожна зі своїм значком (щоб не зливались у три зелені кружки)
        import office_marks as _mk
        _ms = _mk.signal_marks(row, hy)
        _vd = _mk.verdict(row, hy, _ms)
        if _vd: L.insert(0, ("⭐⭐⭐ <b>TOP — БРАТИ</b> ⭐⭐⭐" if _vd[0] == "top" else f"{_mk.VERDICT_ICON[_vd[0]]} <b>{html.escape(_vd[1])}</b>"))      # один верхній рядок: брати / пропустити / не брати — і чому
        if _ms: L.append("➖➖➖")
        for _m in _ms: L.append(f"{_m['ico']} {_mk.ST_ICON[_m['st']]} <b>{html.escape(_m['title'])}</b>\n<i>{html.escape(_m['hist'])}</i>")
    except Exception:  # noqa: BLE001
        pass
    if calm_line(row): L.append(calm_line(row))
    if hy.get("opp"): L.append("⚠️ " + linkify(hy["opp"], hy))
    if hy.get("pair"): L.append("⚠️ " + linkify(hy["pair"], hy))
    if hy.get("rep"): L.append("⚠️ " + linkify(hy["rep"], hy))
    n = (hy.get("cluster") or {}).get("n") or 0
    if n:
        syms = ", ".join((hy.get("cluster") or {}).get("syms") or [])
        if syms: L.append("➕ Разом із цим: " + html.escape(syms))
    if hy.get("flip"): L.append("🔄 " + html.escape(str(hy["flip"])))
    if hy.get("why"): L.append("📌 " + html.escape(str(hy["why"])))
    if hy.get("note"): L.append("⚠️ " + html.escape(str(hy["note"])))
    if not str(row.get("sig_id", "")).startswith(("BN|", "IM|")): L.append("⏱ тримати " + html.escape(str(hy.get("hold") or hold_text(row))))   # ВІДСКОК: строк уже є на картинці (прохання власниці 27.11.2026)
    L.append(TD_TAG)
    return "\n".join(L)


def linkify(text: Any, hy: Dict[str, Any]) -> str:
    """Текст позначки для HTML-підпису; згадки інших сигналів («СВІНГ №27») стають посиланнями на їхні картки в чаті Офісу, якщо відомі hy["links"] і OFFICE_CHAT_ID (прохання власниці 27.11.2026)."""
    import html, os
    txt = html.escape(str(text or "")); chat = os.getenv("OFFICE_CHAT_ID", "").strip(); lk = hy.get("links") or {}
    if not (isinstance(lk, dict) and chat.startswith("-100") and chat[4:].isdigit()): return txt
    for name in sorted(lk, key=len, reverse=True):
        nm = html.escape(str(name))
        try: txt = txt.replace(nm, f'<a href="https://t.me/c/{chat[4:]}/{int(lk[name])}">{nm}</a>', 1)
        except (TypeError, ValueError): pass
    return txt


def trend_line(direction: str, up4: bool | None, up1: bool | None) -> str | None:
    """B&R: напрям тренду на 4 год і 1 год (ціна вище/нижче середньої за 200 свічок). Лише підказка, не фільтр: на історії 2022–2026 напрям тренду майже не міняє
    результат B&R на M15 (журнал, розділ AP). Вигляд погоджено власницею 25.11.2026. None — якщо даних немає."""
    if up4 is None or up1 is None: return None
    f = lambda u: "🟢 вгору" if u else "🔴 вниз"
    long_ = direction == "LONG"
    tail = "тренди різні" if up4 != up1 else ("сигнал ЗА трендом" if up4 == long_ else "сигнал ПРОТИ тренду")
    return f"🧭 Тренд: 4 год {f(up4)} · 1 год {f(up1)} — {tail}"


def build_caption(row: Dict[str, Any], v2_line: str | None = None, trend: str | None = None):
    """(текст, parse_mode) підпису під зображенням: для ІНТРАДЕЙ/СВІНГ — HTML, для B&R — як було."""
    if is_td(row):
        return build_td_caption_html(row), "HTML"
    return build_card(row, v2_line, trend), None


def build_card(row: Dict[str, Any], v2_line: str | None = None, trend: str | None = None) -> str:
    if is_td(row):
        return build_td_card(row)
    sym, d = row["symbol"], row["direction"]
    long_ = d == "LONG"
    entry, sl = float(row["entry"]), float(row["sl"])
    risk = abs(entry - sl)
    tg = json.loads(row["targets_json"]) if isinstance(row.get("targets_json"), str) else row.get("targets") or []
    pc = lambda p: f"{abs(p - entry) / entry * 100:.2f}".replace(".", ",")
    rr = lambda p: f"{abs(p - entry) / risk:.2f}".replace(".", ",") if risk > 0 else "—"
    L = [
        f"B&R LIVE · {tag(row.get('seq'))} · {sym} · {d}",
        *([trend] if trend else []),
        f"Пробій: {_n(row['level'], sym)} — закриття {'вище' if long_ else 'нижче'} підтверджено",
        f"🟡 ВХІД {_n(entry, sym)}",
        f"🔴 SL {_n(sl, sym)} (−{pc(sl)}%)",
    ]
    for i, t in enumerate(tg[:3], 1):
        L.append(f"🟢 TP{i}  {_n(t['p'], sym)}  (+{pc(t['p'])}% · {rr(t['p'])}R){' · ' + t['src'] if t.get('src', '').startswith('R') else ''}")
    L.append(f"❌ Скасування: закриття {'нижче' if long_ else 'вище'} {_n(row['level'], sym)} до входу")
    if v2_line:
        L.append(v2_line)
    L.append("⚠️ Replay V1/V2 збитковий · тільки ручне рішення. Office не відкриває ордерів.")
    return "\n".join(L)


def event_text(row: Dict[str, Any], level: str, price: Any = None) -> str:
    names = {"ENTRY": "вхід досягнуто", "TP1": "TP1 досягнуто", "TP2": "TP2 досягнуто", "TP3": "TP3 досягнуто", "SL": "стоп-лосс", "CANCEL": "скасовано"}
    px = f" ({_n(price, row['symbol'])})" if price is not None else ""
    return f"{head(row)} · {row['symbol'].replace('USDT', '')} {row['direction']}: {names.get(level, level)}{px}"


def reminder_text(row: Dict[str, Any], level: str) -> str:
    """Price-triggered manual-action prompt, never an assertion of an executed order."""
    base = f"{head(row)} · {row['symbol'].replace('USDT', '')} {row['direction']}"
    tag_ = (" " + TD_TAG) if is_td(row) else ""
    actions = {
        "ENTRY": "🟡 Ціну входу торкнуто",
        "TP1": "🟢 TP1 досягнуто",
        "TP2": "🟢 TP2 досягнуто",
        "TP3": "🟢 TP3 досягнуто",
        "SL": "🔴 SL досягнуто",
    }
    return base + " · " + actions.get(level, level) + tag_


def _br_tag(row: Dict[str, Any]) -> str:
    """Короткий заголовок супроводу: «BTC LONG · B&R-2390» (монета і напрям першими)."""
    h = head(row); num = h.split(" · ")[-1] if " · " in h else h
    return f"{row['symbol'].replace('USDT', '')} {row['direction']} · {num}"


def cancel_text(row: Dict[str, Any], why: str = "TP") -> str:
    """B&R: вхід не відбувся, а ціна вже пішла до першої цілі — сигнал скасовано. Лише повідомлення."""
    return f"⚪ {_br_tag(row)} · скасовано: ціна пішла до цілі без входу"


def timeout_text(row: Dict[str, Any], entered: bool, tail: str = "") -> str:
    """Час утримання вийшов. B&R: коротко, без «підсумок не визначено» (вигляд погоджено власницею 25.11.2026). ІНТРАДЕЙ/СВІНГ: результат за ринком у доларах (tail)."""
    hrs = hold_text(row).replace("до ", "")
    if is_td(row):
        return f"{head(row)} · {row['symbol']}: {hrs} минуло.{tail or ' Закрий угоду за ринком.'}"
    if not entered:
        return f"⚪ {_br_tag(row)} · закрито: за {hrs} входу не було"
    return f"⚪ {_br_tag(row)} · {hrs} минуло: ні цілі, ні стопа. Закрий за ринком"


def prestop_text(row: Dict[str, Any]) -> str:
    """B&R: ціна зачепила рівень стопа ДО входу — сигнал лишається чинним. Цифри — історія 15.10–23.11.2026, 152 угоди (журнал, розділ AH): ціль 3 — 24%, ціль 1–2 і стоп — 15%, стоп — 51%. Лише повідомлення."""
    return (f"⚠️ {_br_tag(row)} · стоп зачепило до входу, сигнал діє"
            + f"\n🟡 вхід {_n(float(row['entry']), row['symbol'])}"
            + f"\n🔴 стоп {_n(float(row['sl']), row['symbol'])} — той самий"
            + "\n📊 4 з 10 доходять до цілі 1+, половина — стоп")

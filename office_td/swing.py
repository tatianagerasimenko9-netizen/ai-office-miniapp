"""СВІНГ (ТЕСТ, гіпотеза): трендова стратегія на 4-годинному графіку. Лише спостереження: ордерів немає.
Походження: широкий пошук на історії 2022-2026 (docs/handoff/br-profitability/IMPROVEMENTS_LOG_UA.md, розділ G; strategy_search/discover.py). Три «рукави», усі за трендом (MA200 на H4):
  1) Пробій каналу: закриття вище максимуму 20 попередніх свічок (лонг) / нижче мінімуму (шорт);
  2) RSI(2) повернення: RSI(2) < 10 (лонг) / > 90 (шорт);
  3) Боллінджер(20, 2) повернення: закриття нижче нижньої смуги (лонг) / вище верхньої (шорт).
Вхід — на закритті сигнальної свічки (у бектесті: відкриття наступної), стоп 3 ATR(14), ціль 6 стопів, тримати до 10 діб. Одна позиція на монету. Подія = умова щойно стала істинною.
Сигнал пишеться в br_test_signal з sig_id 'SW|…'; доставку й супровід (ENTRY/TP/SL) робить контур office_br.live. Вимкнути: SW_LIVE=0."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "BNBUSDT", "LTCUSDT", "DOTUSDT", "ATOMUSDT")
# 30 нових крипто-монет (рішення власниці 16.11.2026; тест 2022–2026: +$17 613, 27 з 30 у плюсі — docs/handoff/br-profitability/IMPROVEMENTS_LOG_UA.md, розділ K)
EXTRA_CRYPTO = ("TRXUSDT", "NEARUSDT", "OPUSDT", "FILUSDT", "ETCUSDT", "UNIUSDT", "AAVEUSDT", "MKRUSDT", "SANDUSDT", "MANAUSDT", "AXSUSDT", "GALAUSDT", "RUNEUSDT", "LDOUSDT", "CRVUSDT", "SNXUSDT", "ICPUSDT", "XLMUSDT", "BCHUSDT", "ALGOUSDT", "VETUSDT", "GRTUSDT", "APEUSDT", "IMXUSDT", "INJUSDT", "APTUSDT", "EOSUSDT", "HBARUSDT", "THETAUSDT", "DYDXUSDT")
if os.getenv("SW_EXTRA_CRYPTO", "1").strip().lower() in ("1", "true", "yes", "on"):
    SYMBOLS = SYMBOLS + EXTRA_CRYPTO
# метали, нафта, газ, акції (за рішенням власниці 16.11.2026; історія лише з січня 2026 → спостереження): ТЕСТ СВІНГ +$857 на 437 угодах, CL у мінусі, NVDA/SPCX слабше
COMMODITIES = ("XAUUSDT", "XAGUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "NVDAUSDT", "SPCXUSDT")
CAUTION = {"NVDAUSDT": "акція, історії лише ~10 міс., результат на тесті невеликий", "SPCXUSDT": "акція, історії лише ~10 міс., результат на тесті невеликий",
           "CLUSDT": "нафта на тесті була в мінусі"}
if os.getenv("SW_COMMODITIES", "1").strip().lower() in ("1", "true", "yes", "on"):
    SYMBOLS = SYMBOLS + COMMODITIES
H1_BARS = 1500
PER = 14400
STOP_ATR, TP_R, MIN_SP = 3.0, 6.0, 0.0005
MAX_AGE_S = 1200
_LAST_H4 = 0
RULE_NAMES = {"breakout": "пробій каналу 20 свічок", "rsi2": "RSI(2) повернення", "bollinger": "Боллінджер повернення"}


def enabled() -> bool:
    return os.getenv("SW_LIVE", "1").strip().lower() in ("1", "true", "yes", "on")


def _epoch(x: dict) -> float:
    return datetime.fromisoformat(str(x["ts"]).replace("Z", "+00:00")).timestamp()


def h4_from_h1(rows: List[dict]) -> Optional[Dict[str, np.ndarray]]:
    """4-годинні бари з годинних (лише повні: 4 години). Повертає масиви open_time/open/high/low/close."""
    if not isinstance(rows, list) or len(rows) < 800: return None
    t = np.array([_epoch(x) for x in rows]); g = lambda k: np.array([float(x[k]) for x in rows])
    d = pd.DataFrame({"t": t, "o": g("open"), "h": g("high"), "l": g("low"), "c": g("close")}); d["b"] = (d.t // PER * PER).astype(float)
    d["v"] = [float(x.get("volume") or 0.0) for x in rows]; d["tb"] = [float(x["taker_buy"]) if x.get("taker_buy") is not None else np.nan for x in rows]   # для 💠 ДИВЕРГЕНЦІЇ (CVD)
    a = d.groupby("b").agg(n=("t", "size"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", lambda x: x.sum(min_count=len(x)))).reset_index()
    a = a[a.n == 4]
    return {"t": a.b.to_numpy(float), "o": a.o.to_numpy(float), "h": a.h.to_numpy(float), "l": a.l.to_numpy(float), "c": a.c.to_numpy(float), "v": a.v.to_numpy(float), "tb": a.tb.to_numpy(float)}


HOT_ATR = 8.0      # «перегрів»: ціна далі ніж 8 ATR(14, H4) від 200-середньої в бік угоди (журнал BZ; ГІПОТЕЗА, рішення власниці 28.11.2026 — не надсилати)


def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); return pd.Series(tr).rolling(n).mean().to_numpy()


def _rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def _ev(state: np.ndarray) -> np.ndarray:
    s = np.nan_to_num(state.astype(float)) > 0; return s & ~np.r_[False, s[:-1]]


def signals(b: Dict[str, np.ndarray]):
    """Сигнали на ОСТАННЬОМУ закритому барі: [(напрям +1/-1, ключ рукава)], ATR, ціна закриття. Та сама логіка, що в discover.py."""
    h, l, c = b["h"], b["l"], b["c"]; ser = pd.Series
    m200 = ser(c).rolling(200).mean().to_numpy(); up, dn = c > m200, c < m200
    hi20 = ser(h).rolling(20).max().shift(1).to_numpy(); lo20 = ser(l).rolling(20).min().shift(1).to_numpy()
    r2 = _rsi(c, 2); mb = ser(c).rolling(20).mean().to_numpy(); sb = ser(c).rolling(20).std().to_numpy(); ub, lb = mb + 2 * sb, mb - 2 * sb
    rules = {"breakout": (_ev(c > hi20) & up, _ev(c < lo20) & dn), "rsi2": (_ev((r2 < 10) & up), _ev((r2 > 90) & dn)), "bollinger": (_ev((c < lb) & up), _ev((c > ub) & dn))}
    A = _atr(h, l, c); i = len(c) - 1; out = []
    for key, (L_, S_) in rules.items():
        if L_[i]: out.append((1, key))
        if S_[i]: out.append((-1, key))
    return out, float(A[i]) if np.isfinite(A[i]) else float("nan"), float(c[i])


def _open_symbol(db: str, sym: str) -> bool:
    from office_bridge import _fetchone
    return bool(_fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE 'SW|%' AND symbol = ? AND status IN ('NEW', 'SENT') LIMIT 1", (sym,)))


def btc_flat30(closes: List[float]) -> Optional[bool]:
    """BTC 30 днів іде боком (журнал DH, side_flip_lab): |зміна за 30 днів| < 8% або прямота руху < 0,15. closes — денні закриття, останнє — учорашнє."""
    if len(closes) < 31: return None
    c = [float(x) for x in closes[-31:]]
    if min(c) <= 0: return None
    ch = c[-1] / c[0] - 1.0; path = sum(abs(np.log(c[i + 1] / c[i])) for i in range(30))
    return bool(abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15))


FLIP_WHY = ("Офіс бачив LONG на відкаті (RSI2), але біткоїн 30 днів іде боком — у такі місяці ці LONG програють, а протилежна угода заробляє. "
            "На історії 2022–2026: LONG −$2,23, SHORT +$2,38 на угоду, плюс щороку.")


def is_flip(side: int, why_keys: List[str], flat: Optional[bool]) -> bool:
    """Умова перевертання (журнал DI): LONG «RSI(2) повернення» без пробою, коли BTC 30 днів іде боком."""
    return bool(side > 0 and flat and "rsi2" in why_keys and "breakout" not in why_keys)


def flip_live() -> bool:
    """Рішення власниці 05.12.2026: перевернуті СВІНГ надсилати в Телеграм (окрема зелена картка). Вимкнути: SW_FLIP_LIVE=0 (тоді лише тихий запис)."""
    return os.getenv("SW_FLIP_LIVE", "1").strip().lower() in ("1", "true", "yes", "on")


def flip_shadow(db: str, sym: str, side: int, why_keys: List[str], bar_open: float, entry: float, atr: float, now: float, flat: Optional[bool], kind: str = "SW_FLIP") -> Optional[str]:
    """Тихий запис «ПЕРЕВЕРНУТИЙ СВІНГ» (журнал DH/DI, згода власниці 05.12.2026): LONG «RSI(2) повернення» (без пробою), коли BTC 30 днів іде боком →
    записуємо SHORT з тією самою відстанню стопа і ціллю 6R. На історії 2022–2026: LONG −$2,23, перевернуто +$2,38 на угоду, плюс щороку. Повідомлень немає. Вимкнути: SW_FLIP_SHADOW=0."""
    if os.getenv("SW_FLIP_SHADOW", "1").strip().lower() not in ("1", "true", "yes", "on"): return None
    if not is_flip(side, why_keys, flat): return None
    from office_bridge import _execute
    from office_td import shadow_wave as _sw
    risk = STOP_ATR * atr; _execute(db, _sw.DDL, ())
    if kind == "SW_FLIP_L":       # перевернутий SHORT надіслано — тихо записуємо LONG, від якого відмовились (щоб Звірка показала, чи правильно перевернули)
        sid = f"SWL|{sym}|LONG|{int(bar_open)}"; row = (sid, kind, sym, "LONG", bar_open, entry, entry - risk, entry + TP_R * risk, now)
    else:
        sid = f"SWF|{sym}|SHORT|{int(bar_open)}"; row = (sid, kind, sym, "SHORT", bar_open, entry, entry + risk, entry - TP_R * risk, now)
    _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", row)
    print(f"[swing] {sym}: LONG RSI(2) у боковику BTC — тихий запис {kind}", flush=True)
    return sid


def record(db: str, sym: str, side: int, why_keys: List[str], bar_open: float, entry: float, atr: float, now: float, hot: bool = False, btc24: Optional[float] = None, flip: bool = False, pack: Optional[Dict[str, int]] = None, bigbox: bool = False) -> Optional[str]:
    from office_bridge import _execute, _fetchone
    direction = "LONG" if side > 0 else "SHORT"; sid = f"SW|{sym}|{direction}|{int(bar_open)}"
    if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id = ?", (sid,)): return None
    risk = STOP_ATR * atr; sl = entry - side * risk; tp = entry + side * TP_R * risk
    if tp <= 0: tp = entry * 0.1                                                          # SHORT з дуже широким стопом: ціль 6R нижче нуля → ціль −90% (10.12.2026)
    nxt = _fetchone(db, "SELECT COALESCE(MAX(seq), 0) + 1 FROM br_test_signal WHERE sig_id LIKE 'SW|%'"); seq = int(nxt[0]) if nxt else 1
    names = "; ".join(RULE_NAMES[k] for k in why_keys)
    trend = "вище" if side > 0 else "нижче"
    why = f"Тренд {'вгору' if side > 0 else 'вниз'}: ціна {trend} 200-середньої (4 год). Сигнал: {names}."
    hyp = {"strategy": "SW_TEST", "rules": why_keys, "why": why, "hold": "до 10 діб", "tf_s": PER, "stop_atr": STOP_ATR, "tp_r": TP_R, "atr": atr, "model": "SWING_H4_TREND"}
    if flip:
        hyp.update({"flip": FLIP_WHY, "why": "Перевернуто: сигнал був LONG «RSI(2) повернення», біткоїн 30 днів іде боком.", "sub": "4 год · до 10 діб · ПЕРЕВЕРНУТО"})
    if bigbox: hyp["bigbox"] = True                                                          # 07.12.2026: монета нещодавно пробила велику коробку вгору (LONG +$4,80 проти +$2,57; журнал EF)
    if pack: hyp["pack"] = pack                                                              # пачка СВІНГу: номер і скільки в один бік (журнал DV)
    if sym in CAUTION: hyp["caution"] = [CAUTION[sym]]
    if btc24 is not None: hyp["btc24"] = round(float(btc24), 2)                               # BTC за добу до сигналу, % (журнал CJ, розділ G) — лише для рядка-підказки на картці
    try:
        import office_marks as _mk
        _opp = _mk.opposite_open(db, sym, direction, "SW")
        if _opp: hyp["opp"] = _opp
        _rep = _mk.recent_stop(db, sym, direction, now)
        if _rep: hyp["rep"] = _rep
        hyp["caution"] = (hyp.get("caution") or []) + _mk.news_marks(_mk.record(db, sid, sym, now), now)
        if not hyp["caution"]: hyp.pop("caution")
        _lk = _mk.links(db, hyp.get("opp"), hyp.get("rep"))
        if _lk: hyp["links"] = _lk
    except Exception: pass
    _on = lambda k: os.getenv(k, "1").strip().lower() in ("1", "true", "yes", "on")
    _mute = "SW_HOT" if (hot and _on("SW_MUTE_HOT")) else ("SW_REP" if (hyp.get("rep") and _on("SW_MUTE_REP")) else None)
    if _mute:
        # Рішення власниці 28.11.2026: повтор у той самий бік за добу після стопа (на історії ≈ $0 на сигнал, журнал Z) НЕ надсилати.
        # Тихо записуємо в sw_shadow (kind=SW_REP), щоб звірити на живих даних; повернути надсилання: SW_MUTE_REP=0.
        # Те саме для «перегріву» (ціна далі ніж HOT_ATR × ATR від 200-середньої в бік угоди; журнал BZ: 1 з 10 сигналів, −$1,11 на сигнал): kind=SW_HOT, SW_MUTE_HOT=0.
        try:
            from office_td import shadow_wave as _sw
            _execute(db, _sw.DDL, ())
            _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING", (sid, _mute, sym, direction, bar_open, entry, sl, tp, now))
            print(f"[swing] {sym} {direction}: {'перегрів' if _mute == 'SW_HOT' else 'повтор після стопа'} — не надіслано, тихий запис", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[swing] SW_REP shadow: {type(exc).__name__}: {exc}", flush=True)
        return None
    try:                                                                              # RULES_V2: ризик $5 після −$300 у цей бік за 30 днів (журнал DY)
        import office_marks as _mkh; _mkh.apply_half_risk(db, hyp, direction, now); _mkh.apply_rs_risk(hyp, direction, sym, now); _mkh.apply_pack_risk(db, hyp, direction, now)
    except Exception:  # noqa: BLE001
        pass
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
             (sid, seq, sym, direction, entry, bar_open, bar_open + PER, bar_open, entry, sl, json.dumps([{"p": tp, "src": "SW"}]), json.dumps(hyp, default=str), now, "NEW"))
    return sid


def _resolve_muted(db: str, sym: str, b: Dict[str, np.ndarray]) -> None:
    """Результат НЕнадісланих сигналів (SW_HOT, SW_REP) — на тих самих барах H4: стоп першим, ціль, або закриття через 60 барів. Лише для звірки."""
    from office_bridge import _execute, _fetchall
    for sid, direction, bar_ts, e, sl, tp in _fetchall(db, "SELECT sid, direction, bar_ts, entry, sl, tp FROM sw_shadow WHERE kind IN ('SW_HOT', 'SW_REP', 'SW_FLIP', 'SW_FLIP_L', 'SW_DAY', 'SW_PACKDAY', 'SW_FLIP_MON', 'SW_BOLL_FLAT', 'SW_STEPS', 'SW_LATE', 'SW_RALLY', 'SW_BTCHOT', 'SW_ALTRUN', 'SW_SWEPT', 'CVCONV') AND symbol = ? AND status = 'OPEN'", (sym,)):
        sd = 1 if direction == "LONG" else -1; risk = abs(e - sl); idx = [i for i in range(len(b["t"])) if b["t"][i] > bar_ts][:60]; res = None
        if risk <= 0: continue
        for i in idx:
            if (b["l"][i] <= sl) if sd > 0 else (b["h"][i] >= sl): res = ("SL", -1.0, sl, b["t"][i]); break
            if (b["h"][i] >= tp) if sd > 0 else (b["l"][i] <= tp): res = ("TP", TP_R, tp, b["t"][i]); break
        if res is None and len(idx) >= 60: i = idx[-1]; res = ("TIME", sd * (b["c"][i] - e) / risk, float(b["c"][i]), b["t"][i])
        if res: _execute(db, "UPDATE sw_shadow SET status = ?, r = ?, exit_px = ?, exit_ts = ? WHERE sid = ?", (res[0], float(res[1]), float(res[2]), float(res[3]) + PER, sid))


PACK_N = int(os.getenv("SW_PACK_N", "10"))
PACK_DDL = "CREATE TABLE IF NOT EXISTS sw_pack (bar_ts REAL NOT NULL, side INTEGER NOT NULL, n INTEGER, no INTEGER, PRIMARY KEY (bar_ts, side))"


def _pack_no(db: str, bar_ts: float, side: int, n: int) -> int:
    """Номер пачки СВІНГу (10+ в один бік на одному барі): 1, 2, 3… — щоб на картках було видно, які сигнали з однієї пачки."""
    from office_bridge import _execute, _fetchone
    _execute(db, PACK_DDL, ())
    r = _fetchone(db, "SELECT no FROM sw_pack WHERE bar_ts = ? AND side = ?", (float(bar_ts), int(side)))
    if r: return int(r[0])
    m = _fetchone(db, "SELECT COALESCE(MAX(no), 0) + 1 FROM sw_pack", ()); no = int(m[0]) if m else 1
    _execute(db, "INSERT INTO sw_pack(bar_ts, side, n, no) VALUES (?,?,?,?) ON CONFLICT DO NOTHING", (float(bar_ts), int(side), int(n), no))
    return no


def _shadow_mute(db: str, kind: str, c: Dict[str, Any], now: float) -> None:
    from office_bridge import _execute
    from office_td import shadow_wave as _sw
    _execute(db, _sw.DDL, ()); sd = c["side"]; risk = STOP_ATR * c["atr"]; e = c["close"]
    sid = f"SW|{c['sym']}|{'LONG' if sd > 0 else 'SHORT'}|{int(c['bar_open'])}"
    _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
             (sid, kind, c["sym"], "LONG" if sd > 0 else "SHORT", c["bar_open"], e, e - sd * risk, e + sd * TP_R * risk, now))
    print(f"[swing] {c['sym']} {'LONG' if sd > 0 else 'SHORT'}: {kind} — не надіслано, тихий запис", flush=True)


def swept_long(b: Dict[str, np.ndarray]) -> bool:
    """C (журнал EN, all_lab v35 S3): за останні 6 закритих 4-год барів ціна проколола 20-барний мінімум і закрилась назад вище (і не було такого проколу максимуму).
    СВІНГ LONG після цього на історії ≈ $0 в обох періодах — тихий запис SW_SWEPT."""
    h, l, c = b["h"], b["l"], b["c"]; n = len(c); fav = adv = False
    for j in range(max(20, n - 6), n):
        lo, hi = float(np.min(l[j - 20:j])), float(np.max(h[j - 20:j]))
        if l[j] < lo and c[j] > lo: fav = True
        if h[j] > hi and c[j] < hi: adv = True
    return fav and not adv


def _decide(db: str, cands: List[Dict[str, Any]], now: float, btc24: Callable, flat: Optional[Callable] = None) -> int:
    """Рішення власниці 06.12.2026 (RULES_V2, журнал DU–DV): СВІНГ надсилаємо в ср–пт (UTC, день закриття бару); у пн/вт/сб/нд — тихий запис (пачки 10+ теж — з 18.12.2026, SW_MUTE_PACKDAY);
    перевернутий СВІНГ — будь-коли, крім понеділка. Решта — тихий запис (sw_shadow: SW_DAY / SW_FLIP_MON). Без RULES_V2 — як було: надсилаємо всі."""
    from collections import Counter
    try:
        import office_marks as _mk; v2 = _mk.rules_v2()
    except Exception:  # noqa: BLE001
        v2 = False
    cnt = Counter(c["side"] for c in cands); made = 0
    for c in cands:
        try:
            k = cnt[c["side"]]; pack = None
            if v2 and k >= PACK_N: pack = {"no": _pack_no(db, c["bar_open"], c["side"], k), "n": k}
            if v2:
                if c["flip"] and time.gmtime(now).tm_wday == 0: _shadow_mute(db, "SW_FLIP_MON", c, now); continue
                eo = c["side"] > 0 and c["sym"] not in COMMODITIES and _mk.eth_open(c["sym"], now)      # відкривач ETH/BTC (10.12.2026)
                if eo: c["eth_open"] = True
                if not c["flip"] and not eo and time.gmtime(c["bar_open"] + PER).tm_wday not in (2, 3, 4):
                    if k < PACK_N: _shadow_mute(db, "SW_DAY", c, now); continue
                    # крок 4 (згода власниці 18.12.2026, журнал FX): пачки в пн/вт/сб/нд теж не надсилаємо — на картці вони «ПРОПУСТИТИ»;
                    # all_lab v55: 257 угод за 2024–26 дали лише +$228, без них падіння −$799 замість −$967. Повернути: SW_MUTE_PACKDAY=0.
                    if os.getenv("SW_MUTE_PACKDAY", "1").strip().lower() in ("1", "true", "yes", "on"): _shadow_mute(db, "SW_PACKDAY", c, now); continue
                # кроки 1 і 4 (рішення власниці 07.12.2026, журнал EA/EB): у боковику BTC — без СВІНГ-болінджера; SHORT — не при «сходинках угору»
                if not c["flip"] and not eo and set(c["keys"]) == {"bollinger"} and flat is not None and flat() and os.getenv("SW_MUTE_BOLL_FLAT", "1").strip().lower() in ("1", "true", "yes", "on"):
                    _shadow_mute(db, "SW_BOLL_FLAT", c, now); continue
                _br = None if c["sym"] in COMMODITIES else _mk.block_reason("SHORT" if c["side"] < 0 else "LONG", now, c["sym"])   # метали/нафта/газ/акції — без правил біткоїна (журнал CZ)
                if _br: _shadow_mute(db, "SW_" + _br, c, now); continue          # крок 4, R7, R9 (07.12.2026)
                if c.get("swept") and os.getenv("SW_MUTE_SWEPT", "1").strip().lower() in ("1", "true", "yes", "on"):   # C (згода власниці 10.12.2026, журнал EN)
                    _shadow_mute(db, "SW_SWEPT", c, now); continue
            sid = record(db, c["sym"], c["side"], c["keys"], c["bar_open"], c["close"], c["atr"], now, hot=c["hot"], btc24=(None if c["sym"] == "BTCUSDT" else btc24()), flip=c["flip"], pack=pack, bigbox=bool(c.get("bigbox")))
            if sid: made += 1; print(f"[sw] СИГНАЛ {sid} entry={c['close']:.6g} atr={c['atr']:.6g} правила={c['keys']}" + (f" пачка №{pack['no']} ({k})" if pack else ""), flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[sw] decide {c.get('sym')}: {type(exc).__name__}: {exc}", flush=True)
    return made


def scan(db: str, fetch: Callable, now: Optional[float] = None, symbols: tuple = SYMBOLS) -> int:
    """Один прохід після закриття 4-годинного бару. Повертає кількість нових сигналів, -1 — дані недоступні (повтор у цю ж годину)."""
    from office_br import store
    store.init(db); now = time.time() if now is None else now; n = 0; seen = 0; btc24: list = []; flat: list = []; cands: list = []
    def _flat() -> Optional[bool]:
        if not flat:
            try:
                r = fetch("BTCUSDT", "1d", 40, closed_only=True); flat.append(btc_flat30([float(x["close"]) for x in r]))
            except Exception:  # noqa: BLE001
                flat.append(None)
        return flat[0]
    def _btc24() -> Optional[float]:
        if not btc24:
            try:
                r = fetch("BTCUSDT", "1h", 30, closed_only=True); c = [float(x["close"]) for x in r]
                btc24.append(100.0 * (c[-1] / c[-25] - 1.0) if len(c) >= 26 and c[-25] > 0 else None)
            except Exception:  # noqa: BLE001
                btc24.append(None)
        return btc24[0]
    for sym in symbols:
        try:
            rows = fetch(sym, "1h", H1_BARS, closed_only=True)
            b = h4_from_h1(rows)
            if b is None or len(b["c"]) < 230: continue
            bar_open = float(b["t"][-1])
            if bar_open + PER > now or now - (bar_open + PER) > MAX_AGE_S: continue      # лише свіжозакритий H4-бар
            seen += 1
            try: _resolve_muted(db, sym, b)
            except Exception as exc:  # noqa: BLE001
                print(f"[swing] muted resolve {sym}: {type(exc).__name__}: {exc}", flush=True)
            try:                                                                            # тихий журнал «вхід у хвилю 3» (без повідомлень і без впливу на сигнали)
                from office_td import shadow_wave as _sh
                _sh.step(db, sym, b, now)
            except Exception as exc:  # noqa: BLE001
                print(f"[sw-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)
            try:                                                                            # тихий журнал «B&R на 4 годинах за трендом» (без повідомлень і без впливу на сигнали)
                from office_td import shadow_br4 as _b4
                _b4.step(db, sym, b, now)
            except Exception as exc:  # noqa: BLE001
                print(f"[br4-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)
            try:                                                                            # тихий журнал «усі дивергенції RSI на 4 годинах» (без повідомлень і без впливу на сигнали)
                from office_td import shadow_div as _dv
                _dv.step(db, sym, b, now)
            except Exception as exc:  # noqa: BLE001
                print(f"[div-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)
            if sym not in COMMODITIES:
                try:                                                                        # 💠 «ДИВЕРГЕНЦІЯ» (CV): SHORT за ведмежою дивергенцією CVD (рішення власниці 17.12.2026; журнал FH)
                    from office_td import cvd as _cv
                    _cv.step(db, sym, b, now, _btc24())
                except Exception as exc:  # noqa: BLE001
                    print(f"[cvd] {sym}: {type(exc).__name__}: {exc}", flush=True)
                try:                                                                        # 🟡 конвергенція CVD на BTC/ETH — лише тихий запис (журнал GG, 19.12.2026)
                    from office_td import cvd as _cv
                    _cv.conv_step(db, sym, b, now)
                except Exception as exc:  # noqa: BLE001
                    print(f"[cvd-conv] {sym}: {type(exc).__name__}: {exc}", flush=True)
            try:                                                                            # «ПОВТОР» (RP): SHORT після видихлого відскоку сильного СВІНГу (рішення власниці 06.12.2026)
                from office_td import repeat as _rp
                _rp.step(db, sym, b, now)
            except Exception as exc:  # noqa: BLE001
                print(f"[rp] {sym}: {type(exc).__name__}: {exc}", flush=True)
            sg, atr, close = signals(b)
            if not sg or not atr > 0 or (STOP_ATR * atr) / close < MIN_SP: continue
            sides = {s for s, _ in sg}
            if len(sides) != 1 or _open_symbol(db, sym): continue                          # одна позиція на монету; суперечливі сигнали пропускаємо
            side = sides.pop(); m200 = float(np.mean(b["c"][-200:])); hot = side * (close - m200) / atr > HOT_ATR
            keys = [k for _, k in sg]; flip = False
            try:
                if side > 0 and "rsi2" in keys and is_flip(side, keys, _flat()):
                    if flip_live(): flip = True; flip_shadow(db, sym, side, keys, bar_open, close, atr, now, True, kind="SW_FLIP_L")
                    else: flip_shadow(db, sym, side, keys, bar_open, close, atr, now, True)
            except Exception as exc:  # noqa: BLE001
                print(f"[swing] flip {sym}: {type(exc).__name__}: {exc}", flush=True)
            if flip: side, hot = -1, False                                                   # ПЕРЕВЕРНУТИЙ СВІНГ: SHORT замість LONG (журнал DI)
            bigbox = False
            if side > 0 and not flip:
                try:
                    from office_td import boxes as _bxx
                    bigbox = _bxx.big_exit_up(fetch, sym)
                except Exception:  # noqa: BLE001
                    bigbox = False
            swept = side > 0 and not flip and sym not in COMMODITIES and swept_long(b)
            cands.append(dict(sym=sym, side=side, keys=keys, bar_open=bar_open, close=close, atr=atr, hot=hot, flip=flip, bigbox=bigbox, swept=swept))
        except Exception as exc:  # noqa: BLE001
            print(f"[sw] scan {sym}: {type(exc).__name__}: {exc}", flush=True)
    n += _decide(db, cands, now, _btc24, _flat)
    if seen == 0: return -1
    print(f"[sw] H4-скан: перевірено {seen} із {len(symbols)} монет; нових сигналів {n}", flush=True)
    return n


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> Dict[str, int]:
    """Викликається з фонового потоку раз на ~45 с; скан — раз на 4 год, через 20+ секунд після закриття бару."""
    global _LAST_H4
    now = time.time() if now is None else now; out = {"sw_signals": 0}
    try:                                                   # тихий журнал «тижнева карта монет» (раз на тиждень, без повідомлень)
        from office_td import shadow_tsm as _tsm
        _tsm.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[tsm-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # 🔁 ПОВТОРНИЙ ВХІД SHORT після стопа СВІНГу (раз на годину; рішення власниці 18.12.2026, журнал FV)
        from office_td import reentry as _re
        _re.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[reentry] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «SHORT після мегазлету» (раз на добу, окремий потік, без повідомлень; журнал EV)
        from office_td import shadow_mega as _mg
        _mg.cycle(db, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[mega-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «пробійний бар з довгого боковика» (раз на добу, окремий потік; журнал GY, згода 30.12.2026)
        from office_td import shadow_brk as _bk
        _bk.cycle(db, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[brk-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал карток ранкового плану (раз на годину; журнал HH)
        from office_td import shadow_plan as _sp
        _sp.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[plan-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «відскок після зливу» (раз на годину, без повідомлень)
        from office_td import shadow_bounce as _bn
        _bn.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[bnc-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # «ПРОБІЙ» (IM): пробій рівня ривком, раз на годину; IMP_LIVE=1 — сигнал, інакше тихий запис
        from office_td import impulse as _im
        _im.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[imp] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «довше тримати СВІНГ» (раз на годину, без повідомлень; журнал CX, CY)
        from office_td import shadow_hold as _hold
        _hold.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[sw-hold] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «дзеркальний рівень» (раз на годину, без повідомлень; журнал CH)
        from office_td import shadow_mirror as _mir
        _mir.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[mirror-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий журнал «стиск → вихід» у боковику BTC (раз на добу; журнал DZ; без повідомлень)
        from office_td import shadow_squeeze as _sq
        _sq.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[sqz-shadow] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # 🔀 ВИХІД З КАНАЛУ і 🟫 ПРЯМОКУТНИК (раз на добу; рішення власниці 07.12.2026)
        from office_td import boxes as _bx
        _bx.cycle(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[boxes] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # тихий запис стакану раз на 15 хв (журнал DM; без повідомлень)
        from office_td import book_shadow as _bk
        _bk.cycle(db, now=now)
    except Exception as exc:  # noqa: BLE001
        print(f"[book] {type(exc).__name__}: {exc}", flush=True)
    try:                                                   # події рівнів раз на добу (нагадування; без сигналів)
        import office_day_levels as _ol
        _ol.daily(db, fetch, now)
        _ol.hourly(db, fetch, now)
    except Exception as exc:  # noqa: BLE001
        print(f"[levels] {type(exc).__name__}: {exc}", flush=True)
    k = int(now // PER)
    if k > _LAST_H4 and now - k * PER >= 20:
        got = scan(db, fetch, now)
        if got >= 0: out["sw_signals"] = got; _LAST_H4 = k
    return out

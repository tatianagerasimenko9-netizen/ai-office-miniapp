"""«ДИВЕРГЕНЦІЯ» (CV) — SHORT за ведмежою дивергенцією CVD на 4-годинних свічках. Ордерів не відкриває.
Джерело ідеї: матеріал власниці (канал Sync & Trade, скриншот 17.12.2026 «бичача дивергенція CVD»); числа — наші (ГІПОТЕЗА), перевірка cvd_lab.py / all_lab v53 / cvd_feat (журнал FF, FG, FH).
ПРАВИЛО (без змін проти перевірки): CVD = накопичена сума (купівлі ринком − продажі ринком) з taker_buy свічок Binance; H4; свінг-максимуми k=3 (підтвердження через 3 бари);
  два сусідні максимуми за 5–60 барів: ціна — вищий максимум, CVD — нижчий; ціна нижче MA200 (тренд униз); сигнал на барі підтвердження; вхід = закриття;
  стоп = вхід + 2×ATR(14); ціль = 6 × ризик; утримання до 48 барів (8 діб); одна угода на монету.
ВІДБІР (обрано на 2022–24, перевірено на 2025–26): біткоїн за добу виріс більш ніж на 0,44% → не надсилаємо (тихий запис, mute BTCUP): на історії −$1,90 на угоду.
  ⭐ TOP: біткоїн за добу впав на 1%+ І (новий максимум ціни ≥3% вище попереднього АБО спад CVD ≥ 0,177 середнього 4-год обсягу): +$7,00 на угоду, 51% у плюсі (2022–24 +$5,67, 2025–26 +$8,30).
Рішення власниці 17.12.2026: «хай надсилає… найкращі — позначка». Вимкнути: CV_LIVE=0 (тоді лише тихий запис)."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

PER = 14400; K = 3; GAP = (5, 60); STOP_ATR = 2.0; TP_R = 6.0; HOLD = 48
BTC_UP = 0.44; TOP_BTC = -1.0; TOP_HH = 0.03; TOP_CVD = 0.177
CVD_EXT = 0.5; STRONG_HH = 0.06      # 18.12.2026 (журнал FR): спад CVD > 0,5 — найгірші, вершина <3% і спад <0,177 — слабкі (обидва — тихий запис); вершина ≥6% і спад 0,177–0,5 — найсильніші


def tier(hh: float, cvdrop: float) -> str:
    """Сила дивергенції за історією (2022–26, лише ті, що надсилаються): strong +$8,97/угоду (56% у плюсі), good +$4,32, weak +$1,32, extreme +$2,43 (у боковику BTC −$1,73)."""
    if cvdrop > CVD_EXT: return "extreme"
    if hh < TOP_HH and cvdrop < TOP_CVD: return "weak"
    if hh >= STRONG_HH and cvdrop >= TOP_CVD: return "strong"
    return "good"


def live() -> bool:
    return os.getenv("CV_LIVE", "1").strip().lower() in ("1", "true", "yes", "on")


def detect(b: Dict[str, np.ndarray]) -> Optional[Dict[str, Any]]:
    """Сигнал на ОСТАННЬОМУ закритому H4-барі або None. b: t, o, h, l, c, v, tb (за зростанням часу)."""
    if "tb" not in b or "v" not in b: return None
    t, h, l, c, v, tb = b["t"], b["h"], b["l"], b["c"], b["v"], b["tb"]; n = len(c); i = n - 1
    if n < 230 or not np.all(np.isfinite(tb)): return None
    bi = i - K                                                                    # максимум, що підтвердився саме на цьому барі
    if not h[bi] == h[bi - K:bi + K + 1].max(): return None
    prev = [j for j in range(bi - 1, max(K, bi - GAP[1]) - 1, -1) if h[j] == h[j - K:j + K + 1].max()]
    if not prev: return None
    ai = prev[0]
    if not GAP[0] <= bi - ai <= GAP[1] or not h[bi] > h[ai]: return None
    cv = np.cumsum(2 * tb - v)
    if not cv[bi] < cv[ai]: return None
    m200 = float(np.mean(c[-200:]))
    if not c[i] < m200: return None
    pc = np.r_[c[0], c[:-1]]; A = float(pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().iloc[-1])
    e = float(c[i]); risk = STOP_ATR * A
    if not A > 0 or not 0.003 <= risk / e <= 0.25 or e - TP_R * risk <= 0: return None
    vm = float(np.mean(v[-60:])) or 1.0
    return {"entry": e, "sl": e + risk, "tp": e - TP_R * risk, "bar_ts": float(t[i]),
            "a_t": float(t[ai]), "a_px": float(h[ai]), "b_t": float(t[bi]), "b_px": float(h[bi]),
            "hh": float(h[bi] / h[ai] - 1), "cvdrop": float((cv[ai] - cv[bi]) / vm)}


def step(db: str, sym: str, b: Dict[str, np.ndarray], now: float, btc24: Optional[float]) -> Optional[str]:
    """Один крок на свіжозакритому H4-барі монети: новий сигнал (або тихий запис), якщо є дивергенція і немає відкритої угоди CV на монеті."""
    d = detect(b)
    if not d: return None
    from office_bridge import _execute, _fetchone
    from office_br import store
    store.init(db); te = d["bar_ts"] + PER; sid = f"CV|{sym}|SHORT|{int(te)}"
    if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id = ?", (sid,)): return None
    if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE 'CV|%' AND symbol = ? AND created_ts >= ?", (sym, now - HOLD * PER)): return None
    tr = tier(d["hh"], d["cvdrop"])
    top = (btc24 is not None and btc24 <= TOP_BTC and (d["hh"] >= TOP_HH or d["cvdrop"] >= TOP_CVD) and tr != "extreme") or tr == "strong"
    hyp: Dict[str, Any] = {"strategy": "CVD", "tf_s": PER, "hold": "до 8 діб", "btc24": None if btc24 is None else round(btc24, 2), "cv_top": bool(top),
                           "div": {"a_t": d["a_t"], "a_px": d["a_px"], "b_t": d["b_t"], "b_px": d["b_px"]}, "hh_pct": round(100 * d["hh"], 1), "cvdrop": round(d["cvdrop"], 3), "cv_tier": tr,
                           "why": "ціна зробила вищий максимум, а покупці ринком слабшають (CVD нижче) — ведмежа дивергенція на тренді вниз"}
    if btc24 is None or btc24 > BTC_UP: hyp["mute"] = "BTCUP"                     # біткоїн за добу росте (або невідомо) — на історії −$1,90 на угоду
    if tr == "extreme" and os.getenv("CV_MUTE_EXT", "1") == "1": hyp["mute"] = hyp.get("mute") or "CV_EXT"     # рішення власниці 18.12.2026
    if tr == "weak" and os.getenv("CV_MUTE_WEAK", "1") == "1": hyp["mute"] = hyp.get("mute") or "CV_WEAK"
    if not live(): hyp["mute"] = hyp.get("mute") or "CV_OFF"
    if not top and os.getenv("CV_HALF", "1") == "1": hyp["risk_usd"] = 5; hyp["risk_why"] = "cv_not_top"   # рішення власниці 18.12.2026: TOP $10, решта $5 (журнал FU)
    seq = 0
    if not hyp.get("mute"):
        nxt = _fetchone(db, "SELECT COALESCE(MAX(seq), 0) + 1 FROM br_test_signal WHERE sig_id LIKE 'CV|%'"); seq = int(nxt[0]) if nxt else 1
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
             (sid, seq, sym, "SHORT", d["b_px"], d["b_t"], now, te - PER, d["entry"], d["sl"], json.dumps([{"p": d["tp"], "src": "CV"}]), json.dumps(hyp, ensure_ascii=False), now, "NEW"))
    print(f"[cvd] СИГНАЛ {sid} №{seq}{' TOP' if top else ''}{' (тихо: ' + hyp['mute'] + ')' if hyp.get('mute') else ''}: entry={d['entry']:.6g} sl={d['sl']:.6g} tp={d['tp']:.6g}", flush=True)
    return sid


def divs(rows: list, last: int = 150, conv: bool = False) -> list:
    """Для графіка в апці (прохання власниці 17.12.2026: «сяюча лінія, як у автора, без зайвих позначок»): остання бичача і остання ведмежа дивергенція CVD
    серед останніх `last` свічок. Свічки — як із fetch_candles (ts, high, low, volume, taker_buy). Без taker_buy → []. Лише показ; сигнал — окремо (step)."""
    try:
        from office_td.swing import _epoch
        if not isinstance(rows, list) or len(rows) < 40 or any(r.get("taker_buy") is None for r in rows[-last - 70:]): return []
        rs = rows[-last - 70:]; t = np.array([_epoch(r) for r in rs]); h = np.array([float(r["high"]) for r in rs]); l = np.array([float(r["low"]) for r in rs])
        v = np.array([float(r.get("volume") or 0.0) for r in rs]); tb = np.array([float(r["taker_buy"]) for r in rs]); cv = np.cumsum(2 * tb - v); n = len(h); out = []
        kinds = [("bull", l, lambda a, b: cv[b] > cv[a], lambda a, b: l[b] < l[a]), ("bear", h, lambda a, b: cv[b] < cv[a], lambda a, b: h[b] > h[a])]
        if conv: kinds.append(("conv", h, lambda a, b: cv[b] > cv[a], lambda a, b: h[b] < h[a]))   # 🟡 конвергенція: нижча вершина ціни, вищий CVD (журнал GG; лише BTC/ETH)
        for kind, P, better, worse in kinds:
            piv = [i for i in range(K, n - K) if (P[i] == P[i - K:i + K + 1].min() if kind == "bull" else P[i] == P[i - K:i + K + 1].max())]
            for a, b in reversed(list(zip(piv[:-1], piv[1:]))):
                if b < n - last: break
                if GAP[0] <= b - a <= GAP[1] and worse(a, b) and better(a, b):
                    out.append({"k": kind, "t1": float(t[a]), "p1": float(P[a]), "t2": float(t[b]), "p2": float(P[b]), "c1": float(cv[a]), "c2": float(cv[b])}); break
        return out
    except Exception:  # noqa: BLE001
        return []


CONV_SYMS = ("BTCUSDT", "ETHUSDT")


def conv_detect(b: Dict[str, np.ndarray]) -> Optional[Dict[str, Any]]:
    """🟡 «Конвергенція CVD» (журнал GG; ідея — пост Sync & Trade 19.12.2026, ЗОВНІШНЄ): на ОСТАННЬОМУ закритому H4-барі підтвердилась вершина (k=3),
    вона НИЖЧА за попередню (5–60 барів тому), а CVD на ній ВИЩИЙ — покупці ринком сильніші, ніж показує ціна. LONG: стоп 2×ATR, ціль 6R.
    На історії BTC/ETH 2022–26: +$2,06 на угоду (ціль 6R), у тренді вниз +$2,68, n≈2 на місяць; на інших монетах — мінус. Лише тихий запис."""
    if "tb" not in b or "v" not in b: return None
    t, h, l, c, v, tb = b["t"], b["h"], b["l"], b["c"], b["v"], b["tb"]; n = len(c); i = n - 1
    if n < 230 or not np.all(np.isfinite(tb)): return None
    bi = i - K
    if not h[bi] == h[bi - K:bi + K + 1].max(): return None
    prev = [j for j in range(bi - 1, max(K, bi - GAP[1]) - 1, -1) if h[j] == h[j - K:j + K + 1].max()]
    if not prev: return None
    ai = prev[0]; cv = np.cumsum(2 * tb - v)
    if not GAP[0] <= bi - ai <= GAP[1] or not h[bi] < h[ai] or not cv[bi] > cv[ai]: return None
    pc = np.r_[c[0], c[:-1]]; A = float(pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().iloc[-1])
    e = float(c[i]); risk = STOP_ATR * A
    if not A > 0 or not 0.003 <= risk / e <= 0.25: return None
    return {"entry": e, "sl": e - risk, "tp": e + TP_R * risk, "bar_ts": float(t[i]), "a_t": float(t[ai]), "a_px": float(h[ai]), "b_t": float(t[bi]), "b_px": float(h[bi]),
            "down": bool(c[i] < float(np.mean(c[-200:])))}


def conv_step(db: str, sym: str, b: Dict[str, np.ndarray], now: float) -> Optional[str]:
    """Тихий запис 🟡 конвергенції для BTC/ETH у sw_shadow (kind CVCONV), без повідомлень. Вимкнути: CV_CONV_SHADOW=0."""
    if sym not in CONV_SYMS or os.getenv("CV_CONV_SHADOW", "1").strip().lower() not in ("1", "true", "yes", "on"): return None
    d = conv_detect(b)
    if not d: return None
    from office_bridge import _execute
    from office_td import shadow_wave as _sw
    _execute(db, _sw.DDL, ()); sid = f"CVCONV|{sym}|LONG|{int(d['bar_ts'] + PER)}"
    _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
             (sid, "CVCONV", sym, "LONG", d["bar_ts"], d["entry"], d["sl"], d["tp"], now))
    print(f"[cvd-conv] {sym}: конвергенція CVD (вершина {d['b_px']:.6g} < {d['a_px']:.6g}, CVD вищий) — тихий запис LONG {d['entry']:.6g}", flush=True)
    return sid

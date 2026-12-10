"""Два нові види сигналу (рішення власниці 07.12.2026: «вмикай 1–4 на 100%»; журнал EA/EB, strategy_search/all_lab.py v8–v14). ГІПОТЕЗА, перевірка вживу.

🔀 ВИХІД З КАНАЛУ (TR|) — колишній тихий запис BOXF: біткоїн іде боком (btc_flat30); монета 30 днів у каналі (ширина 8–35%, ≥2 дотики кожної межі),
   один раз хибно вибила з каналу й повернулась, а тепер закрилась за протилежною межею. Вхід — денне закриття, стоп — середина каналу,
   ціль — висота каналу від межі, до 20 діб. Історія 2022–26 (лише боковик BTC): 45 угод, +$2,87 на угоду; разом із кроком 1 падіння рахунку менше.
🟫 ПРЯМОКУТНИК (PR|) — джерело: скриншоти Viktor Trade від власниці (WTRG, EURUSD); пороги — наша ГІПОТЕЗА: коробка 60 / 120 / 250 денних свічок,
   ширина 10–60%, 3+ окремі дотики стелі і 2+ дна (зона 10% ширини, розрив 5+ днів).
   E1 «пробій» — денне закриття за межею; E2 «другий вхід» — за 20 днів після пробою ціна повернулась до рівня (до 5% ширини) і закрилась за ним.
   Стоп — чверть коробки всередину від рівня, ціль — висота коробки від рівня, до 20 діб (v17: чистими після фандингу +$5,06 пробій, +$3,66 другий вхід; 61% і 58% у плюсі). Історія 2022–26: E1 69 угод +$5,62, E2 52 угоди +$3,73.
Раз на добу після 00:10 UTC, монети СВІНГу (криптовалюти). Вимкнути: TR_LIVE=0 / PR_LIVE=0 (тоді нічого не пишемо).
Крок 4: SHORT при «сходинках угору» BTC — тихий запис (hyp.mute = STEPS); ризик $5 після −$300 — як в інших сигналах.
🎣 ГЛИБОКИЙ ПРОКОЛ (DP|) — згода власниці 10.12.2026 (журнал EN, all_lab v35–v37). ГІПОТЕЗА (ідея «збору стопів» — ЗОВНІШНЄ):
   доба проколола 60-денний мінімум глибше 0,75 ATR(14) і закрилась назад вище нього → LONG на закритті, стоп під мінімумом доби (−0,2%), ціль 3R, до 20 діб.
   Історія 2021–26: 189 угод, +$3,12 на угоду, 53% у плюсі (2022–24 +$2,70, 2025–26 +$3,90). Без фільтрів біткоїна і без ризику V3 — як на історії. Вимикач DP_LIVE=0."""
from __future__ import annotations

import json
import os
import time
from typing import Callable, Optional

import numpy as np

_LAST_DAY = 0
LS = (60, 120, 250)
HOLD = {"TR": "до 20 діб", "PR": "до 20 діб", "DP": "до 20 діб"}   # 07.12.2026: строк 20 діб (all_lab v17: з фандингом 20 діб краще за 120)


def _on(k: str) -> bool:
    return os.getenv(k, "1").strip().lower() in ("1", "true", "yes", "on")


def _box(h: np.ndarray, l: np.ndarray, c: np.ndarray, k: int, L: int) -> Optional[dict]:
    """Коробка з L денних свічок до дня k (не включно), вчорашнє закриття всередині. None — немає коробки."""
    if k - L < 0 or k < 1: return None
    top = float(h[k - L:k].max()); bot = float(l[k - L:k].min()); w = top - bot
    if not (bot > 0 and 0.10 <= top / bot - 1 <= 0.60 and bot < c[k - 1] < top): return None
    ut = np.where(h[k - L:k] >= top - 0.10 * w)[0]; ub = np.where(l[k - L:k] <= bot + 0.10 * w)[0]
    nt = 1 + int((np.diff(ut) >= 5).sum()) if len(ut) else 0; nb = 1 + int((np.diff(ub) >= 5).sum()) if len(ub) else 0
    if nt < 3 or nb < 2: return None
    return {"top": top, "bot": bot, "w": w, "nt": nt, "nb": nb, "L": L}


def rect(h: np.ndarray, l: np.ndarray, c: np.ndarray) -> Optional[dict]:
    """ПРЯМОКУТНИК на ОСТАННЬОМУ закритому дні: E1 (пробій) або E2 (другий вхід). None — немає."""
    n = len(c); k = n - 1
    for L in LS:
        b = _box(h, l, c, k, L)
        if b and (c[k] > b["top"] or c[k] < b["bot"]):
            sd = 1 if c[k] > b["top"] else -1; lvl = b["top"] if sd > 0 else b["bot"]
            return _sig("E1", sd, float(c[k]), lvl, b)
    for L in LS:
        for k0 in range(max(L + 1, n - 21), n - 1):
            b = _box(h, l, c, k0, L)
            if not b or not (c[k0] > b["top"] or c[k0] < b["bot"]): continue
            sd = 1 if c[k0] > b["top"] else -1; lvl = b["top"] if sd > 0 else b["bot"]; stop = lvl - sd * 0.25 * b["w"]
            for q in range(k0 + 1, min(n, k0 + 21)):
                if sd * (c[q] - stop) <= 0: break
                if (l[q] <= lvl + 0.05 * b["w"] if sd > 0 else h[q] >= lvl - 0.05 * b["w"]) and sd * (c[q] - lvl) > 0:
                    if q == k: return _sig("E2", sd, float(c[q]), lvl, b, days_ago=k - k0)
                    break
    return None


def exit_up(h: np.ndarray, l: np.ndarray, c: np.ndarray, L: int = 120, win: int = 20) -> bool:
    """За останні win денних закриттів монета вийшла вгору з коробки L днів (ширина 10–60%, напередодні всередині) — як у all_lab v20 (EVBIG)."""
    n = len(c)
    for k in range(max(L + 1, n - win), n):
        top = float(h[k - L:k].max()); bot = float(l[k - L:k].min())
        if bot > 0 and 0.10 <= top / bot - 1 <= 0.60 and bot < c[k - 1] < top and c[k] > top: return True
    return False


def big_exit_up(fetch: Callable, sym: str) -> bool:
    from office_td.shadow_squeeze import _rows
    d = _rows(fetch, sym, 160)
    return bool(d) and exit_up(d[1], d[2], d[3])


def deep_sweep(h: np.ndarray, l: np.ndarray, c: np.ndarray) -> Optional[dict]:
    """🎣 на ОСТАННЬОМУ закритому дні (як all_lab v36 deep_sweep). None — немає."""
    n = len(c); k = n - 1
    if n < 75: return None
    tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1]); atr = float(np.mean(tr[k - 14:k]))       # TR днів k−13…k (як rolling(14) у лабораторії)
    lo = float(l[k - 60:k].min())
    if not (atr > 0 and l[k] < lo - 0.75 * atr and c[k] > lo): return None
    e = float(c[k]); sl = float(l[k]) * 0.998; R = e - sl
    if not (0.01 <= R / e <= 0.25): return None
    return {"kind": "DP", "side": 1, "entry": e, "sl": sl, "tp": e + 3 * R, "level": lo, "low": float(l[k]), "depth": (lo - float(l[k])) / atr}


def _sig(kind: str, sd: int, e: float, lvl: float, b: dict, days_ago: int = 0) -> Optional[dict]:
    sl = lvl - sd * 0.25 * b["w"]; tp = lvl + sd * b["w"]
    if abs(e - sl) / e < 0.003 or sd * (e - sl) <= 0 or sd * (tp - e) <= 0: return None
    return {"kind": kind, "side": sd, "entry": e, "sl": float(sl), "tp": float(tp), "level": float(lvl), "top": b["top"], "bot": b["bot"], "L": b["L"], "nt": b["nt"], "days_ago": days_ago}


def _insert(db: str, pfx: str, sym: str, sig: dict, day_ts: float, now: float, hyp: dict) -> Optional[str]:
    from office_bridge import _execute, _fetchone
    direction = "LONG" if sig["side"] > 0 else "SHORT"; sid = f"{pfx}|{sym}|{direction}|{int(day_ts)}"
    if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id = ?", (sid,)): return None
    if pfx == "DP" and _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE ? AND created_ts >= ?", (f"DP|{sym}|%", now - 20 * 86400)): return None
    if pfx == "PR" and sig.get("kind") == "E1" and _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE ? AND created_ts >= ?", (f"PR|{sym}|%", now - 30 * 86400)): return None
    hyp.update({"tf_s": 86400, "hold": HOLD[pfx]})
    try:
        import office_marks as _mk
        _mk.apply_half_risk(db, hyp, direction, now)
        if pfx != "DP":                                                                   # 🎣 — без V3 і без фільтрів біткоїна (так перевірено на історії)
            _mk.apply_rs_risk(hyp, direction, sym, now)
            _br = _mk.block_reason(direction, now, sym)
            if _br: hyp["mute"] = _br
        _mk.apply_pack_risk(db, hyp, direction, now)
        if pfx == "PR" and direction == "SHORT" and os.getenv("PR_SHORT_LIVE", "0").strip() != "1": hyp["mute"] = hyp.get("mute") or "PR_SHORT"   # 07.12.2026: ПРЯМОКУТНИК лише LONG (SHORT 2022–24 у мінусі)
    except Exception:  # noqa: BLE001
        pass
    seq = 0
    if not hyp.get("mute"):
        nxt = _fetchone(db, f"SELECT COALESCE(MAX(seq), 0) + 1 FROM br_test_signal WHERE sig_id LIKE '{pfx}|%'"); seq = int(nxt[0]) if nxt else 1
    # confirm_ts = now − 4 год: доставка й супровід рахують «закриття бару» як момент запису (картинка — на 4-год свічках, як СВІНГ)
    _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
             (sid, seq, sym, direction, sig["level"], float(day_ts), now, now - 14400, sig["entry"], sig["sl"], json.dumps([{"p": sig["tp"], "src": pfx}]), json.dumps(hyp, ensure_ascii=False), now, "NEW"))
    print(f"[boxes] СИГНАЛ {sid} №{seq}{' (тихо: ' + str(hyp.get('mute')) + ')' if hyp.get('mute') else ''}: entry={sig['entry']:.6g} sl={sig['sl']:.6g} tp={sig['tp']:.6g}", flush=True)
    return sid


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на добу (≥ 00:10 UTC). Повертає кількість нових сигналів."""
    global _LAST_DAY
    tr, pr, dp = _on("TR_LIVE"), _on("PR_LIVE"), _on("DP_LIVE")
    if not (tr or pr or dp): return 0
    try:
        import office_marks as _mk
        if not _mk.rules_v2(): return 0
    except Exception:  # noqa: BLE001
        return 0
    now = time.time() if now is None else now; day = int(now // 86400)
    if day <= _LAST_DAY or now - day * 86400 < 600: return 0
    _LAST_DAY = day
    from office_br import store
    from office_td import swing
    from office_td.shadow_squeeze import _rows, box_event
    from office_br.card import _n
    store.init(db); made = 0
    try:
        b = _rows(fetch, "BTCUSDT", 40); flat = swing.btc_flat30(list(b[3])) if b else None
    except Exception:  # noqa: BLE001
        flat = None
    for sym in [s for s in swing.SYMBOLS if s not in swing.COMMODITIES]:
        try:
            d = _rows(fetch, sym)
            if d is None: continue
            t, h, l, c = d
            if tr and flat is True:
                ev = box_event(h, l, c)
                if ev and ev.get("kind") == "BOXF":
                    other = "униз" if ev["side"] > 0 else "угору"
                    hyp = {"strategy": "TRAP", "why": f"Біткоїн іде боком. {sym.replace('USDT', '')} місяць ходила в каналі, один раз хибно вибила {other} і повернулась, "
                                                     f"а тепер закрилась за протилежною межею — ставимо на вихід {'угору' if ev['side'] > 0 else 'униз'}.",
                           "box": {"days": 30}}
                    sig = dict(ev, level=float(ev["entry"]))
                    if _insert(db, "TR", sym, sig, float(t[-1]), now, hyp): made += 1
            if pr:
                sg = rect(h, l, c)
                if sg:
                    up = sg["side"] > 0
                    why = (f"{sym.replace('USDT', '')} {sg['L']} днів ходила в коробці {_n(sg['bot'], sym)}–{_n(sg['top'], sym)}, {'стелю' if up else 'дно'} торкалась "
                           f"{sg['nt'] if up else 'кілька'} разів. " + (f"Закрилась {'вище стелі' if up else 'нижче дна'} — пробій." if sg["kind"] == "E1"
                                                                    else f"{sg['days_ago']} дн. тому пробила, тепер повернулась до рівня {_n(sg['level'], sym)} і втрималась — другий вхід."))
                    hyp = {"strategy": "RECT", "kind": sg["kind"], "why": why, "box": {"days": sg["L"], "top": sg["top"], "bot": sg["bot"], "touches": sg["nt"]}}
                    if _insert(db, "PR", sym, sg, float(t[-1]), now, hyp): made += 1
            if dp:
                sd_ = deep_sweep(h, l, c)
                if sd_:
                    why = (f"{sym.replace('USDT', '')} за добу провалилась нижче 60-денного мінімуму {_n(sd_['level'], sym)} до {_n(sd_['low'], sym)} "
                           f"(глибоко — вибило стопи), але закрилась назад вище. Ставимо на рух угору.")
                    hyp = {"strategy": "DEEP", "why": why, "depth_atr": round(sd_["depth"], 2)}
                    if _insert(db, "DP", sym, sd_, float(t[-1]), now, hyp): made += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[boxes] {sym}: {type(exc).__name__}: {exc}", flush=True)
    return made

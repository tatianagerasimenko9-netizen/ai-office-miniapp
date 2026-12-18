"""🔁 ПОВТОРНИЙ ВХІД SHORT після стопа СВІНГу (рішення власниці 18.12.2026 «Так, пиши оцей повторний вхід шорт»; журнал CI/E2, FN, FO).
ПРАВИЛО (як у перевірці all_lab v54 / sw_reentry_cvd_lab, ГІПОТЕЗА):
  надіслана угода СВІНГ SHORT закрилась стопом → протягом 72 год перше 1-год закриття назад НИЖЧЕ ціни її входу → новий SHORT за цим закриттям;
  стоп = найвища точка від стопа до входу + 0,1×ATR(4 год) першої угоди; ціль = ціль першої угоди; до 10 діб (як СВІНГ); ризик $10; один повтор на одну угоду; повтор повтору не робимо.
  НЕ робимо, якщо за 24 год до ПЕРШОГО входу на 1-год графіку була бичача дивергенція CVD (тоді розворот частіше справжній: на історії −$0,96 на вхід).
Історія разом з набором (2024–26): +$2,05 на вхід, 59% у плюсі, ~3,4/міс.; набір +$22 385 / −$1 029 → +$22 627 / −$969.
Сигнал іде як СВІНГ (той самий супровід, картка, Звірка) з позначкою hyp.reentry. Вимкнути: RE_LIVE=0."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional

import numpy as np

PER1 = 3600; WINDOW = 72 * 3600; _LAST = 0


def live() -> bool:
    return os.getenv("RE_LIVE", "1").strip().lower() in ("1", "true", "yes", "on")


def _bull_div_times(t: np.ndarray, l: np.ndarray, v: np.ndarray, tb: np.ndarray, K: int = 3) -> np.ndarray:
    cv = np.cumsum(2 * tb - v); n = len(l)
    lp = [i for i in range(K, n - K) if l[i] == l[i - K:i + K + 1].min()]
    return np.array([t[b + K] + PER1 for a, b in zip(lp[:-1], lp[1:]) if 5 <= b - a <= 60 and l[b] < l[a] and cv[b] > cv[a]])


def candidate(parent: Dict[str, Any], rows: List[dict], now: float) -> Optional[Dict[str, Any]]:
    """parent: entry, sl_ts (час стопа), t_in (час першого входу), atr, tp. rows — закриті 1-год свічки (ts, high, low, close, volume, taker_buy). Повтор на ОСТАННІЙ свічці або None."""
    from office_td.swing import _epoch
    if not isinstance(rows, list) or len(rows) < 50: return None
    t = np.array([_epoch(r) for r in rows]); h = np.array([float(r["high"]) for r in rows]); l = np.array([float(r["low"]) for r in rows]); c = np.array([float(r["close"]) for r in rows])
    e = float(parent["entry"]); k = int(np.searchsorted(t, parent["sl_ts"] - PER1 + 1))       # свічка, на якій спрацював стоп
    n = len(c); last = n - 1
    if k >= n or t[last] + PER1 > now + 60 or t[last] + PER1 - parent["sl_ts"] > WINDOW: return None
    after = [j for j in range(k + 1, n) if c[j] < e]
    if not after or after[0] != last: return None                                           # повернення сталося саме на останній закритій свічці
    tin = float(parent["t_in"])
    if all(r.get("taker_buy") is not None for r in rows):
        v = np.array([float(r.get("volume") or 0.0) for r in rows]); tb = np.array([float(r["taker_buy"]) for r in rows])
        bd = _bull_div_times(t, l, v, tb)
        if len(bd) and np.any((bd <= tin) & (bd > tin - 86400)): return {"skip": "CVD"}
    A = float(parent["atr"]); ext = float(h[k:last + 1].max()); e2 = float(c[last]); sl2 = ext + 0.1 * A; tp = float(parent["tp"])
    if not (sl2 > e2 > tp > 0) or (sl2 - e2) / e2 > 0.3: return None
    return {"entry": e2, "sl": sl2, "tp": tp, "bar_ts": float(t[last]), "ext": ext}


def scan(db: str, fetch: Callable, now: Optional[float] = None) -> List[str]:
    from office_bridge import _execute, _fetchall, _fetchone
    from office_br import store
    store.init(db); now = time.time() if now is None else now; made: List[str] = []
    q = ("SELECT s.sig_id, s.symbol, s.entry, s.targets_json, s.hyp_json, s.seq, e.touched_ts, (SELECT MIN(x.touched_ts) FROM br_test_event x WHERE x.sig_id = s.sig_id AND x.level = 'ENTRY') "
         "FROM br_test_signal s JOIN br_test_event e ON e.sig_id = s.sig_id AND e.level = 'SL' "
         "WHERE s.sig_id LIKE 'SW|%' AND s.direction = 'SHORT' AND s.msg_id > 0 AND COALESCE(s.seq, 0) > 0 AND e.touched_ts >= ?")
    for sid, sym, e, tj, hj, seq0, sl_ts, tin in _fetchall(db, q, (now - WINDOW - 2 * PER1,)):
        try:
            hy = json.loads(hj or "{}") or {}
            if hy.get("reentry") or tin is None: continue                                     # повтор повтору не робимо
            if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE 'SW|%' AND hyp_json LIKE ? LIMIT 1", (f'%"reentry": "{sid}"%',)): continue
            if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id LIKE 'SW|%' AND symbol = ? AND status IN ('NEW', 'SENT') LIMIT 1", (sym,)): continue   # одна позиція на монету
            tp = float((json.loads(tj) or [{}])[0].get("p")); atr = float(hy.get("atr") or 0.0)
            if not atr > 0: continue
            rows = fetch(sym, "1h", 400, closed_only=True)
            cd = candidate({"entry": float(e), "sl_ts": float(sl_ts), "t_in": float(tin), "atr": atr, "tp": tp}, rows, now)
            if not cd: continue
            if cd.get("skip"):
                from office_td.shadow_wave import DDL
                _execute(db, DDL, ())
                if not _fetchone(db, "SELECT 1 FROM sw_shadow WHERE sid = ?", (f"RE_CVD|{sid}",)):
                    print(f"[reentry] {sym}: повернення нижче входу №{seq0}, але перед першим входом була бичача дивергенція CVD — не надсилаємо", flush=True)
                    _execute(db, "INSERT INTO sw_shadow(sid, kind, symbol, direction, bar_ts, entry, sl, tp, created_ts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                             (f"RE_CVD|{sid}", "RE_CVD", sym, "SHORT", now, float(e), float(e), tp, now))
                continue
            te = cd["bar_ts"] + PER1; nsid = f"SW|{sym}|SHORT|{int(te) + 7}"
            if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id = ?", (nsid,)): continue
            nh = {"strategy": "SW_TEST", "rules": ["reentry"], "tf_s": 14400, "stop_atr": None, "tp_r": None, "atr": atr, "model": "SWING_REENTRY", "reentry": sid, "reentry_seq": seq0,
                  "label": "СВІНГ · ПОВТОР", "why": f"угоду СВІНГ №{seq0} вибило стопом, а ціна повернулась нижче її входу — повторний SHORT",
                  "hold": "до 10 діб"}
            if not live(): nh["mute"] = "RE_OFF"
            seq = 0
            if not nh.get("mute"):
                nx = _fetchone(db, "SELECT COALESCE(MAX(seq), 0) + 1 FROM br_test_signal WHERE sig_id LIKE 'SW|%'"); seq = int(nx[0]) if nx else 1
            _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                     (nsid, seq, sym, "SHORT", float(e), float(sl_ts), now, te - 14400, cd["entry"], cd["sl"], json.dumps([{"p": tp, "src": "SW"}]), json.dumps(nh, ensure_ascii=False), now, "NEW"))
            print(f"[reentry] СИГНАЛ {nsid} №{seq} (повтор №{seq0}): entry={cd['entry']:.6g} sl={cd['sl']:.6g} tp={tp:.6g}", flush=True); made.append(nsid)
        except Exception as exc:  # noqa: BLE001
            print(f"[reentry] {sym}: {type(exc).__name__}: {exc}", flush=True)
    return made


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> None:
    """Раз на годину, через 50+ с після закриття 1-год свічки."""
    global _LAST
    now = time.time() if now is None else now; k = int(now // PER1)
    if k > _LAST and now - k * PER1 >= 50: _LAST = k; scan(db, fetch, now)

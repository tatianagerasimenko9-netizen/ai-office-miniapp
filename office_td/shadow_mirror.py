"""Тихий журнал «ДЗЕРКАЛЬНИЙ РІВЕНЬ» (згода власниці 29.11.2026: «тихий запис дзеркального рівня нехай записується»). Повідомлень немає, сигналів немає.
Правило — те саме, що в mirror_lab.py, розріз «сильний день зламу + ЛІМІТ + ціль наступний рівень» (журнал CH: +$3,15 на історії, але НЕ ПІДТВЕРДЖЕНО — плюс у 5 клітинках з 6). ГІПОТЕЗА.
  1. Рівні — сильні денні зони Офісу (office_day_levels.find_levels за 800 днів ДО дня зламу; touch ≥ 10 або w ≥ 3).
  2. Злам: денне закриття вперше НИЖЧЕ низу зони (SHORT) / ВИЩЕ верху (LONG); день сильний — розмах ≥ 1,5 × середнього за 20 попередніх днів. Потрібен наступний рівень (ціль).
  3. Повернення до 10 діб (годинні свічки): торкнулась ближнього краю — ліміт на ближньому краї, стоп за дальнім краєм + 0,1 ATR(H1, 14). Раніше дійшла до цілі — «пішла без повернення».
  4. Стоп від 0,3% до 6% ціни; ціль не ближче 1R — інакше пропуск. Утримання до 10 діб, стоп першим. Результат у R (без комісії; у Звірці — при ризику $10).
Вимкнути: MIRROR_SHADOW=0."""
from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional

DDL = """CREATE TABLE IF NOT EXISTS mirror_shadow (
    sid TEXT PRIMARY KEY, symbol TEXT NOT NULL, side INTEGER NOT NULL, day_ts DOUBLE PRECISION NOT NULL, near DOUBLE PRECISION NOT NULL, far DOUBLE PRECISION NOT NULL,
    tgt DOUBLE PRECISION NOT NULL, status TEXT NOT NULL DEFAULT 'WAIT', entry_ts DOUBLE PRECISION, entry DOUBLE PRECISION, sl DOUBLE PRECISION, r DOUBLE PRECISION,
    exit_ts DOUBLE PRECISION, created_ts DOUBLE PRECISION NOT NULL)"""
WAIT = 240; HOLD = 240
_LAST = {"hour": 0, "day": 0}


def enabled() -> bool:
    return os.getenv("MIRROR_SHADOW", "1").strip().lower() in ("1", "true", "yes", "on")


def symbols() -> tuple:
    from office_td import swing
    return tuple(dict.fromkeys(swing.SYMBOLS[:12] + swing.EXTRA_CRYPTO))          # 42 наші монети, як на історії (без металів, нафти й акцій)


def breaks(days: List[Dict[str, float]]) -> List[Dict[str, Any]]:
    """Злами останнього закритого дня (days[-1]) за сильними зонами, лише якщо день сильний. → [{side, near, far, tgt, day_ts}]."""
    import office_day_levels as ol
    if len(days) < 60: return []
    di = len(days) - 1; rng = [d["h"] - d["l"] for d in days]; prev = rng[max(0, di - 20):di]
    if not prev or rng[di] < 1.5 * (sum(prev) / len(prev)): return []
    lv = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]
    c0, c1 = days[di - 1]["c"], days[di]["c"]; out = []
    for z in lv:
        sd = -1 if (c0 >= z["lo"] and c1 < z["lo"]) else (1 if (c0 <= z["hi"] and c1 > z["hi"]) else 0)
        if not sd: continue
        near, far = (z["lo"], z["hi"]) if sd < 0 else (z["hi"], z["lo"])
        nx = [q for q in lv if q["hi"] < z["lo"]][-1:] if sd < 0 else [q for q in lv if q["lo"] > z["hi"]][:1]
        if not nx: continue
        out.append({"side": sd, "near": float(near), "far": float(far), "tgt": float(nx[0]["hi"] if sd < 0 else nx[0]["lo"]), "day_ts": float(days[di]["t"])})
    return out


def replay(rec: Dict[str, Any], t: List[float], h: List[float], l: List[float], c: List[float]) -> Dict[str, Any]:
    """Прогін запису по годинних свічках від кінця дня зламу. → {status, entry_ts, entry, sl, r, exit_ts} (status WAIT/OPEN — ще триває)."""
    sd, near, far, tgt = int(rec["side"]), float(rec["near"]), float(rec["far"]), float(rec["tgt"])
    i0 = next((i for i, x in enumerate(t) if x >= rec["day_ts"] + 86400), None)
    if i0 is None: return {"status": "WAIT"}
    rt = None
    for j in range(i0, min(len(c), i0 + WAIT)):
        if (l[j] <= tgt) if sd < 0 else (h[j] >= tgt): return {"status": "GONE", "exit_ts": t[j] + 3600}
        if (h[j] >= near) if sd < 0 else (l[j] <= near): rt = j; break
    if rt is None: return {"status": "EXPIRED" if len(c) - i0 >= WAIT else "WAIT"}
    tr = [max(h[k] - l[k], abs(h[k] - c[k - 1]), abs(l[k] - c[k - 1])) for k in range(max(1, rt - 13), rt + 1)]
    if len(tr) < 14: return {"status": "SKIP"}
    a = sum(tr) / len(tr); e = near; sl = far - sd * 0.1 * a; risk = sd * (e - sl)
    if risk <= 0 or not (0.003 <= risk / e <= 0.06) or sd * (tgt - e) < risk: return {"status": "SKIP", "entry_ts": t[rt]}
    base = {"entry_ts": t[rt], "entry": e, "sl": sl}
    if (h[rt] >= sl) if sd < 0 else (l[rt] <= sl): return dict(base, status="SL", r=-1.0, exit_ts=t[rt] + 3600)
    for j in range(rt + 1, min(len(c), rt + 1 + HOLD)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return dict(base, status="SL", r=-1.0, exit_ts=t[j] + 3600)
        if (h[j] >= tgt) if sd > 0 else (l[j] <= tgt): return dict(base, status="TP", r=sd * (tgt - e) / risk, exit_ts=t[j] + 3600)
    if len(c) - 1 - rt >= HOLD: j = rt + HOLD; return dict(base, status="TIME", r=sd * (c[j] - e) / risk, exit_ts=t[j] + 3600)
    return dict(base, status="OPEN")


def cycle(db: str, fetch: Callable, now: Optional[float] = None) -> int:
    """Раз на годину (через 90+ с після закриття). Нові злами — раз на добу після закриття денної свічки. Повертає кількість нових записів."""
    if not enabled(): return 0
    now = time.time() if now is None else now; hk = int(now // 3600)
    if hk <= _LAST["hour"] or now - hk * 3600 < 90: return 0
    _LAST["hour"] = hk; n = 0
    from office_bridge import _execute, _fetchall
    import office_day_levels as ol
    _execute(db, DDL, ()); dk = int(now // 86400)
    if dk > _LAST["day"]:
        _LAST["day"] = dk
        for sym in symbols():
            try:
                rows = fetch(sym, "1d", 900, closed_only=True)
                if not isinstance(rows, list) or len(rows) < 60: continue
                days = [{"t": ol._ts(r), "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])} for r in rows]
                if days[-1]["t"] + 86400 != dk * 86400: continue                                   # лише щойно закритий день
                for b in breaks(days):
                    sid = f"MIR|{sym}|{'LONG' if b['side'] > 0 else 'SHORT'}|{int(b['day_ts'])}|{b['near']:.8g}"
                    _execute(db, "INSERT INTO mirror_shadow(sid, symbol, side, day_ts, near, far, tgt, status, created_ts) VALUES (?,?,?,?,?,?,?,'WAIT',?) ON CONFLICT DO NOTHING",
                             (sid, sym, b["side"], b["day_ts"], b["near"], b["far"], b["tgt"], now)); n += 1
                    print(f"[mirror-shadow] {sid} ціль {b['tgt']:.6g} (тихий запис)", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[mirror-shadow] {sym}: {type(exc).__name__}: {exc}", flush=True)
    for sid, sym, side, day_ts, near, far, tgt in _fetchall(db, "SELECT sid, symbol, side, day_ts, near, far, tgt FROM mirror_shadow WHERE status IN ('WAIT', 'OPEN')", ()):
        try:
            rows = fetch(sym, "1h", 520, closed_only=True)
            if not isinstance(rows, list) or not rows: continue
            t = [ol._ts(r) for r in rows]; h = [float(r["high"]) for r in rows]; l = [float(r["low"]) for r in rows]; c = [float(r["close"]) for r in rows]
            if t[0] > float(day_ts) + 86400: continue                                                # історії замало (простій) — не вгадуємо
            x = replay({"side": side, "day_ts": float(day_ts), "near": near, "far": far, "tgt": tgt}, t, h, l, c)
            _execute(db, "UPDATE mirror_shadow SET status = ?, entry_ts = ?, entry = ?, sl = ?, r = ?, exit_ts = ? WHERE sid = ?",
                     (x["status"], x.get("entry_ts"), x.get("entry"), x.get("sl"), x.get("r"), x.get("exit_ts"), sid))
        except Exception as exc:  # noqa: BLE001
            print(f"[mirror-shadow] {sid}: {type(exc).__name__}: {exc}", flush=True)
    return n

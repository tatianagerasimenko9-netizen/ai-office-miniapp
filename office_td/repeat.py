"""«ПОВТОР» (RP) — п'ятий вид сигналу (рішення власниці 06.12.2026: «однозначно робимо повтор, новий колір, $10»). Ордерів не відкриває.
Ідея власниці: «перший імпульс сильніший за тимчасовий відскок; ціну виносять вище, а потім усе одно йдуть оновлювати мінімум».
Правило (журнал DR–DS; strategy_search/sw_reentry4_lab.py → swreentry4_out.txt, ЧАСТИНА Б, кандидат «≥5R · рівень 0,618 · повернення ≤3 дн · S2 Z+0,25 · T0 пів шляху»):
  1) СВІНГ SHORT (будь-який, у т.ч. перевернутий) за час угоди пройшов ≥ 5 стопів (+$50 при ризику $10);
  2) ДНО = найнижча ціна за час угоди; ІМПУЛЬС = вхід СВІНГу − дно; РІВЕНЬ Z = дно + 0,618 імпульсу;
  3) після дна (і поки дно не оновлено) перше 4-год закриття ВИЩЕ Z, а потім протягом 3 днів (18 свічок) 4-год закриття знову НИЖЧЕ Z → SHORT за цим закриттям;
  4) Stop Loss = Z + 0,25 імпульсу; ціль = пів шляху від входу до дна; тримати до 60 днів.
Історія 2022–2026 (42 монети): 59 угод, +$3,62 на угоду, 68% у плюс; у 2025–26 (не бачили при виборі) 23 угоди, +$5,67, 78% у плюс. НЕ ПІДТВЕРДЖЕНО суворим порогом (t = 2,9 < 3,5) —
ГІПОТЕЗА, перевірка вживу; ризик $10 як у всіх. LONG-дзеркало на історії не пройшло — не надсилаємо.
Дані: ті самі годинні свічки, що й СВІНГ (≈62 дні) — тому СВІНГ старший за ~60 днів не відстежується.
П'ятниця (UTC, день закриття свічки входу) — тихий запис без надсилання (RP_MUTE_FRI=0 — надсилати).
Увімкнути: RP_LIVE=1 (за замовчуванням вимкнено, доки власниця не погодить картку)."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Optional

import numpy as np

PER = 14400
K_R, TP_R_SW, LIFE_BARS = 5.0, 6.0, 60
FIB, STOP_X, RET_BARS, WIN_BARS = 0.618, 0.25, 18, 360
HOLD_TXT = "до 60 діб"


def enabled() -> bool:
    return os.getenv("RP_LIVE", "0").strip().lower() in ("1", "true", "yes", "on")


def k_rep(now: Optional[float] = None) -> float:
    """Поріг руху СВІНГу (рішення власниці 08.12.2026, журнал EI): BTC не на бичачому ринку → 3 стопи (≈4 ПОВТОРИ на місяць, +$2,09, 62%; разом +$447 проти +$240 за 5 р.),
    на бичачому (над MA200 і не боком) → 5 стопів, як раніше. Немає даних → 5. Вимикач RP_K3=0."""
    if os.getenv("RP_K3", "1").strip() == "0": return K_R
    try:
        import office_marks as _mk
        t = _mk.btc_trend(now)
        if not t or t.get("above200") is None: return K_R
        return K_R if (t["above200"] and not t.get("flat")) else 3.0
    except Exception:  # noqa: BLE001
        return K_R


def detect(b: Dict[str, np.ndarray], entry: float, sl: float, bar_open: float, side: int = -1, k_r: float = K_R) -> Optional[Dict[str, Any]]:
    """Чиста логіка на 4-год барах b (t/h/l/c). Сигнал лише якщо повернення під рівень сталося на ОСТАННЬОМУ закритому барі. Інакше None."""
    t, H, L, C = b["t"], b["h"], b["l"], b["c"]; n = len(C); sd = int(side)
    idx = np.where(t == bar_open)[0]
    if not len(idx) or sd != -1: return None
    i = int(idx[0]); e = float(entry); R = abs(e - float(sl))
    if R <= 0 or i >= n - 2: return None
    sl0, tp0 = e - sd * R, e + sd * TP_R_SW * R
    end = min(n - 1, i + LIFE_BARS)
    for j in range(i + 1, min(n, i + 1 + LIFE_BARS)):
        if ((L[j] <= sl0) if sd > 0 else (H[j] >= sl0)) or ((H[j] >= tp0) if sd > 0 else (L[j] <= tp0)): end = j; break
    m = e; jk = None
    for j in range(i + 1, end + 1):
        m = max(m, H[j]) if sd > 0 else min(m, L[j])
        if sd * (m - e) / R >= k_r: jk = j; break
    if jk is None: return None
    jm, mm = jk, m
    for j in range(jk + 1, end + 1):
        if (H[j] > mm) if sd > 0 else (L[j] < mm): mm, jm = float(H[j] if sd > 0 else L[j]), j
    imp = abs(e - mm); Z = mm - sd * FIB * imp
    jb = None
    for j in range(jm + 1, min(n, jm + 1 + WIN_BARS)):
        if (H[j] > mm) if sd > 0 else (L[j] < mm): return None                       # дно вже оновлено — сценарій скасовано
        if (C[j] < Z) if sd > 0 else (C[j] > Z): jb = j; break
    if jb is None: return None
    je = None
    for q in range(jb + 1, min(n, jb + 1 + RET_BARS)):
        if (C[q] > Z) if sd > 0 else (C[q] < Z): je = q; break
    if je is None or je != n - 1: return None                                         # лише щойно закрита свічка
    ent = float(C[je]); stop = Z - sd * STOP_X * imp; tp = (ent + mm) / 2.0; rp = abs(ent - stop) / ent
    if rp < 0.003 or sd * (ent - stop) <= 0 or sd * (tp - ent) <= 0: return None
    peak = float(max(H[jm + 1:je + 1])) if sd < 0 else float(min(L[jm + 1:je + 1]))
    return {"side": sd, "entry": ent, "sl": float(stop), "tp": float(tp), "bottom": float(mm), "level": float(Z), "imp": float(imp), "peak": peak,
            "mfe_r": float(sd * (mm - e) / R), "bar_ts": float(t[je]), "bottom_ts": float(t[jm]), "stop_pct": 100.0 * rp}


def step(db: str, sym: str, b: Dict[str, np.ndarray], now: Optional[float] = None) -> Optional[str]:
    """Викликається зі скану СВІНГу на кожному щойно закритому 4-год барі монети (ті самі свічки, без додаткових запитів)."""
    if not enabled(): return None
    from office_bridge import _execute, _fetchall, _fetchone
    from office_br import store
    now = time.time() if now is None else now; store.init(db)
    for sw_sid, sw_seq, e, sl, bar_open in _fetchall(db, "SELECT sig_id, seq, entry, sl, break_ts FROM br_test_signal WHERE sig_id LIKE ? AND created_ts >= ? AND status NOT IN ('CANCEL', 'EXPIRED_UNSENT')",
                                                      (f"SW|{sym}|SHORT|%", now - 62 * 86400)):
        try:
            d = detect(b, float(e), float(sl), float(bar_open), -1, k_rep(now))
        except Exception as exc:  # noqa: BLE001
            print(f"[rp] {sym} {sw_sid}: {type(exc).__name__}: {exc}", flush=True); continue
        if not d: continue
        sid = f"RP|{sym}|SHORT|{int(d['bar_ts'])}"
        if _fetchone(db, "SELECT 1 FROM br_test_signal WHERE sig_id = ? OR (sig_id LIKE 'RP|%' AND symbol = ? AND break_ts = ?)", (sid, sym, float(bar_open))): continue
        nxt = _fetchone(db, "SELECT COALESCE(MAX(seq), 0) + 1 FROM br_test_signal WHERE sig_id LIKE 'RP|%'"); seq = int(nxt[0]) if nxt else 1
        from office_br.card import _n
        hyp = {"strategy": "REPEAT", "tf_s": PER, "hold": HOLD_TXT, "mfe_r": round(float(d["mfe_r"]), 2), "base": sw_sid, "base_seq": int(sw_seq or 0), "bottom": d["bottom"], "zlevel": d["level"], "peak": d["peak"],
               "why": (f"СВІНГ №{int(sw_seq or 0)} пройшов {str(round(d['mfe_r'], 1)).replace('.', ',')} стопа (+${10 * d['mfe_r']:.0f}). Ціна відскочила вище {_n(d['level'], sym)} (62% падіння) "
                       f"і закрилась назад нижче — відскок видихся, ставимо на продовження вниз."),
               "note": "НОВИЙ сигнал, перевірка вживу. На історії 2022–26: 59 угод, 68% у плюс; у 2025–26 — 78% у плюс. Ціль — пів шляху до дна."}
        if time.gmtime(d["bar_ts"] + PER).tm_wday == 4 and os.getenv("RP_MUTE_FRI", "1").strip().lower() in ("1", "true", "yes", "on"):
            hyp["mute"] = "FRI"     # рішення власниці 06.12.2026: у п'ятницю ПОВТОР не надсилаємо (журнал DT: п'ятниця в мінусі в обох періодах) — тихий запис з результатом
        try:
            row = _fetchone(db, "SELECT msg_id FROM br_test_signal WHERE sig_id = ?", (sw_sid,))
            if row and row[0] and int(row[0]) > 0: hyp["links"] = {f"СВІНГ №{int(sw_seq or 0)}": int(row[0])}      # посилання на картку СВІНГу в чаті
        except Exception: pass
        try:                                                                              # RULES_V2: ризик $5 після −$300 у цей бік за 30 днів (журнал DY)
            import office_marks as _mkh; _mkh.apply_half_risk(db, hyp, "SHORT", now); _mkh.apply_rs_risk(hyp, "SHORT", sym, now); _mkh.apply_pack_risk(db, hyp, "SHORT", now)
            _br = _mkh.block_reason("SHORT", now, sym)
            if _br: hyp["mute"] = _br       # крок 4, R7 (07.12.2026)
        except Exception:  # noqa: BLE001
            pass
        _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                 (sid, seq, sym, "SHORT", d["level"], float(bar_open), d["bar_ts"] + PER, d["bar_ts"], d["entry"], d["sl"], json.dumps([{"p": d["tp"], "src": "RP"}]), json.dumps(hyp, ensure_ascii=False), now, "NEW"))
        print(f"[rp] СИГНАЛ {sid} №{seq} від {sw_sid}: entry={d['entry']:.6g} sl={d['sl']:.6g} tp={d['tp']:.6g} дно={d['bottom']:.6g} рівень={d['level']:.6g}", flush=True)
        return sid
    return None

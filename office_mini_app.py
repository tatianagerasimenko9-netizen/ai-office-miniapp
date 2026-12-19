from __future__ import annotations

import json
import os
import sqlite3
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from office_bridge import init_office_db, log_event, office_db_identity, tv_signal_insert
from office_desk_state import build_desk_state

try:
    import psycopg
except Exception:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]


DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = os.getenv("OFFICE_DB_PATH", "office_bridge.db")
HOST = os.getenv("OFFICE_MINI_HOST", "127.0.0.1")
PORT = int(os.getenv("OFFICE_MINI_PORT", "8790"))


def _is_pg() -> bool:
    s = str(DATABASE_URL or "").strip().lower()
    return s.startswith("postgres://") or s.startswith("postgresql://")


def _db_target_for_identity() -> str:
    """Той самий рядок підключення, що й у relay (`DATABASE_URL` або шлях SQLite)."""
    if _is_pg():
        return DATABASE_URL
    return DB_PATH


def q(sql: str, params: tuple = ()) -> list[tuple]:
    if _is_pg():
        if psycopg is None:
            raise RuntimeError("psycopg is required when DATABASE_URL is set")
        qry = sql.replace("%", "%%").replace("?", "%s")
        with psycopg.connect(DATABASE_URL) as conn:  # type: ignore[arg-type]
            with conn.cursor() as cur:
                cur.execute(qry, params)
                rows = cur.fetchall()
        return [tuple(r) for r in rows]
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(sql, params).fetchall()


def safe_json_list(raw: str) -> list[str]:
    try:
        arr = json.loads(raw or "[]")
        if isinstance(arr, list):
            return [str(x) for x in arr if str(x).strip()]
    except Exception:
        pass
    return []


def safe_json_objects(raw: str) -> list[dict]:
    try:
        arr = json.loads(raw or "[]")
        if isinstance(arr, list):
            return [x for x in arr if isinstance(x, dict)]
    except Exception:
        pass
    return []


def _parse_ts_close(s: object) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def _tv_webhook_secret_ok(handler: BaseHTTPRequestHandler, u) -> bool:
    """Секрет обов'язковий для не-localhost. Не логуємо секрет."""
    import hmac

    want = os.getenv("TRADINGVIEW_WEBHOOK_SECRET", "").strip()
    host = ""
    try:
        host = str((handler.client_address or ("", 0))[0] or "")
    except Exception:
        host = ""
    loopback = host in ("127.0.0.1", "::1", "localhost")
    qs = parse_qs(u.query)
    qtok = (qs.get("secret") or qs.get("token") or [""])[0].strip()
    hdr = (handler.headers.get("X-TradingView-Secret") or "").strip()
    if not hdr:
        auth = (handler.headers.get("Authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            hdr = auth[7:].strip()
    provided = qtok or hdr
    if not want:
        return bool(loopback)
    if not provided:
        return False
    return hmac.compare_digest(provided, want)


def _parse_json_body(raw: bytes) -> dict:
    if not raw:
        return {}
    s = raw.decode("utf-8", errors="replace").strip()
    if not s:
        return {}
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    try:
        flat = {k: (v[0] if v else "") for k, v in parse_qs(s, keep_blank_values=True).items()}
        return flat
    except Exception:
        return {"message": s}


def _f_or_none(x: object) -> float | None:
    if x is None:
        return None
    try:
        v = float(x)
        if v != v:  # NaN
            return None
        return v
    except Exception:
        return None


def build_live_overlays(chart_symbol: str) -> dict[str, object]:
    """
    Рівні з trade_journal для символу на графіку (backlog: live overlays у Mini App).
    """
    cs = chart_symbol.strip().upper()
    open_trade: dict[str, object] | None = None
    last_closed: dict[str, object] | None = None

    try:
        if cs:
            rows = q(
                """
                SELECT trade_id, symbol, direction, entry_price, stop_loss, take_profit,
                       ts_open_utc, setup_name, timeframe
                FROM trade_journal
                WHERE status = 'OPEN' AND UPPER(symbol) = ?
                ORDER BY ts_open_utc DESC
                LIMIT 1
                """,
                (cs,),
            )
        else:
            rows = q(
                """
                SELECT trade_id, symbol, direction, entry_price, stop_loss, take_profit,
                       ts_open_utc, setup_name, timeframe
                FROM trade_journal
                WHERE status = 'OPEN'
                ORDER BY ts_open_utc DESC
                LIMIT 1
                """,
                (),
            )
        if rows:
            r = rows[0]
            open_trade = {
                "trade_id": str(r[0] or ""),
                "symbol": str(r[1] or ""),
                "direction": str(r[2] or ""),
                "entry_price": _f_or_none(r[3]),
                "stop_loss": _f_or_none(r[4]),
                "take_profit": _f_or_none(r[5]),
                "ts_open_utc": str(r[6] or ""),
                "setup_name": str(r[7] or ""),
                "timeframe": str(r[8] or ""),
            }
    except Exception:
        open_trade = None

    try:
        if cs:
            rows_c = q(
                """
                SELECT trade_id, entry_price, exit_price, stop_loss, take_profit, outcome, ts_close_utc
                FROM trade_journal
                WHERE status = 'CLOSED' AND UPPER(symbol) = ?
                ORDER BY ts_close_utc DESC
                LIMIT 1
                """,
                (cs,),
            )
            if rows_c:
                x = rows_c[0]
                last_closed = {
                    "trade_id": str(x[0] or ""),
                    "entry_price": _f_or_none(x[1]),
                    "exit_price": _f_or_none(x[2]),
                    "stop_loss": _f_or_none(x[3]),
                    "take_profit": _f_or_none(x[4]),
                    "outcome": str(x[5] or ""),
                    "ts_close_utc": str(x[6] or ""),
                }
    except Exception:
        last_closed = None

    return {
        "chart_symbol": cs,
        "open_trade": open_trade,
        "last_closed_hint": last_closed,
    }


def build_review_draft(trade_id: str | None) -> dict[str, object]:
    """
    Чернета stop-review українською (One-Click Review): для Telegram / нотатки / подальшого запису в журнал.
    """
    tid_in = (trade_id or "").strip()
    sel = """
        SELECT trade_id, symbol, direction, status, outcome, pnl_pct, r_multiple,
               entry_price, stop_loss, take_profit, exit_price,
               mistake_tags_json, review_note, ts_open_utc, ts_close_utc,
               setup_name, timeframe, entry_reason, exit_reason
        FROM trade_journal
        """
    row: tuple | None = None
    try:
        if tid_in:
            rows = q(sel + " WHERE trade_id = ? LIMIT 1", (tid_in,))
            row = rows[0] if rows else None
        if row is None:
            rows = q(
                sel + " WHERE status = 'CLOSED' AND UPPER(TRIM(COALESCE(outcome,''))) = 'LOSS' ORDER BY ts_close_utc DESC LIMIT 1",
                (),
            )
            row = rows[0] if rows else None
        if row is None:
            rows = q(sel + " WHERE status = 'CLOSED' ORDER BY ts_close_utc DESC LIMIT 1", ())
            row = rows[0] if rows else None
        if row is None:
            rows = q(sel + " WHERE status = 'OPEN' ORDER BY ts_open_utc DESC LIMIT 1", ())
            row = rows[0] if rows else None
    except Exception:
        row = None

    if row is None:
        return {"ok": False, "error": "no_trade", "draft_ua": "", "trade_id": ""}

    (
        tid,
        symbol,
        direction,
        status,
        outcome,
        pnl_pct,
        r_mult,
        entry_p,
        sl_p,
        tp_p,
        exit_p,
        mist_raw,
        rev_note,
        ts_o,
        ts_c,
        setup_n,
        tf,
        ent_rs,
        ex_rs,
    ) = row
    tags = safe_json_list(str(mist_raw or "[]"))
    tags_txt = ", ".join(tags) if tags else "—"

    def fmtp(label: str, v: object) -> str:
        x = _f_or_none(v)
        from office_price_format import format_px

        return f"{label}: {format_px(x) or x}" if x is not None else f"{label}: —"

    try:
        pnl_s = f"{float(pnl_pct or 0):+.2f}%"
    except Exception:
        pnl_s = str(pnl_pct or "—")
    try:
        r_s = f"{float(r_mult or 0):+.2f}R" if r_mult is not None else "—"
    except Exception:
        r_s = str(r_mult or "—")

    lines = [
        "📋 STOP-REVIEW · чернетка (AI Office Mini App)",
        f"trade_id: {tid}",
        f"Статус: {status} · Символ: {symbol} · Сторона: {direction}",
        f"Результат: {outcome or '—'} · PnL {pnl_s} · R {r_s}",
        f"Відкрито: {ts_o or '—'} · Закрито: {ts_c or '—'}",
        fmtp("Entry", entry_p),
        fmtp("SL", sl_p),
        fmtp("TP", tp_p),
        fmtp("Exit", exit_p),
        f"Сетап / TF: {str(setup_n or '—')} / {str(tf or '—')}",
        f"Причина входу (з журналу): {str(ent_rs or '—')}",
        f"Причина виходу (з журналу): {str(ex_rs or '—')}",
        f"Теги помилок (вже в журналі): {tags_txt}",
        f"Існуюча нотатка review: {str(rev_note or '—')}",
        "",
        "—— Заповни нижче ——",
        "Що пішло не так / що повторилося:",
        "- ",
        "",
        "Що змінюємо наступного разу (1–3 пункти):",
        "1. ",
        "2. ",
        "",
        "(Далі: встав у чат офісу або допиши review_note через процес закриття угоди.)",
    ]
    draft = "\n".join(lines)
    return {
        "ok": True,
        "trade_id": str(tid or ""),
        "draft_ua": draft,
        "had_existing_note": bool(str(rev_note or "").strip()),
    }


def build_risk_heatmap(*, limit_rows: int = 400, min_decided: int = 2, top_n: int = 18) -> dict[str, object]:
    """
    Спрощений risk heatmap: по символам із закритих угод (останні limit_rows записів журналу).
    Чим вища частка LOSS серед WIN+LOSS, тим «гарячіший» ризик у таблиці.
    """
    try:
        rows = q(
            """
            SELECT symbol, outcome, pnl_pct
            FROM trade_journal
            WHERE status = 'CLOSED' AND outcome IS NOT NULL AND TRIM(COALESCE(outcome, '')) <> ''
            ORDER BY ts_close_utc DESC
            LIMIT ?
            """,
            (limit_rows,),
        )
    except Exception:
        rows = []

    agg: dict[str, dict[str, float]] = defaultdict(
        lambda: {"w": 0.0, "l": 0.0, "be": 0.0, "pnl_sum": 0.0, "n": 0.0}
    )
    for sym, outcome, pnl_pct in rows:
        su = str(sym or "").upper().strip()
        if not su:
            continue
        o = str(outcome or "").upper().strip()
        bucket = agg[su]
        bucket["n"] += 1
        try:
            bucket["pnl_sum"] += float(pnl_pct or 0.0)
        except Exception:
            pass
        if o == "WIN":
            bucket["w"] += 1
        elif o == "LOSS":
            bucket["l"] += 1
        elif o == "BE":
            bucket["be"] += 1

    out_rows: list[dict[str, object]] = []
    for sym, st in agg.items():
        w, l, be_ct = int(st["w"]), int(st["l"]), int(st["be"])
        decided = w + l
        if decided < min_decided:
            continue
        loss_share = (l / decided) if decided else 0.0
        wr_pct = (w / decided * 100.0) if decided else 0.0
        ntot = int(st["n"])
        avg_pnl = (st["pnl_sum"] / ntot) if ntot else 0.0
        out_rows.append(
            {
                "symbol": sym,
                "total": ntot,
                "wins": w,
                "losses": l,
                "be": be_ct,
                "wr_pct": round(wr_pct, 1),
                "loss_share": round(loss_share, 3),
                "avg_pnl_pct": round(avg_pnl, 3),
            }
        )

    out_rows.sort(key=lambda x: (-int(x["losses"]), -float(x["loss_share"]), -int(x["total"])))
    out_rows = out_rows[:top_n]

    return {
        "limit_rows": limit_rows,
        "min_decided": min_decided,
        "rows": out_rows,
        "hint_ua": "Зеленіші комірки — менша частка лоссів серед вирішених WIN/LOSS; червоніші — обережніше з символом.",
    }


def get_data(
    *,
    symbol_filter: str = "",
    action_filter: str = "",
    agent_filter: str = "",
    chart_symbol: str = "",
) -> dict:
    sym_f = symbol_filter.strip().upper()
    act_f = action_filter.strip().upper()
    ag_f = agent_filter.strip().lower()

    rows_decisions_raw = q(
        """
        SELECT ts_utc, signal_id, symbol, action, decisions_json
        FROM office_decisions
        ORDER BY id DESC
        LIMIT 120
        """
    )
    rows_journal_raw = q(
        """
        SELECT trade_id, ts_open_utc, ts_close_utc, symbol, direction, status, outcome, pnl_pct, r_multiple, mistake_tags_json, review_note, entry_reason, setup_name
        FROM trade_journal
        ORDER BY ts_open_utc DESC
        LIMIT 100
        """
    )
    rows_events = q(
        """
        SELECT ts_utc, event_type, signal_id, payload_json
        FROM office_events
        ORDER BY id DESC
        LIMIT 40
        """
    )
    try:
        rows_watch = q(
            """
            SELECT signal_id, symbol, direction, entry_low, entry_high, analysis_note
            FROM office_signals
            WHERE status = 'WATCHING'
            ORDER BY ts_updated DESC
            LIMIT 40
            """
        )
    except Exception:
        rows_watch = []
    rows_culture = q(
        """
        SELECT ts_close_utc, symbol, outcome, pnl_pct
        FROM trade_journal
        WHERE status = 'CLOSED' AND ts_close_utc IS NOT NULL AND TRIM(ts_close_utc) <> ''
        ORDER BY ts_close_utc DESC
        LIMIT 220
        """
    )

    agent_stats: dict[str, dict[str, int]] = {}
    for r in rows_decisions_raw:
        for d in safe_json_objects(str(r[4] or "[]")):
            ak = str(d.get("agent") or "").strip().lower()
            if not ak:
                continue
            st = agent_stats.setdefault(ak, {"appeared": 0, "approved": 0, "rejected": 0, "other": 0})
            st["appeared"] += 1
            dec = str(d.get("decision") or "").strip().upper()
            if dec == "APPROVED":
                st["approved"] += 1
            elif dec == "REJECTED":
                st["rejected"] += 1
            else:
                st["other"] += 1

    agent_kpi = sorted(
        (
            {
                "agent": k,
                "appeared": v["appeared"],
                "approved": v["approved"],
                "rejected": v["rejected"],
                "other": v["other"],
            }
            for k, v in agent_stats.items()
        ),
        key=lambda x: (-x["appeared"], x["agent"]),
    )

    rows_decisions: list[tuple] = []
    for r in rows_decisions_raw:
        sym = str(r[2] or "").upper()
        act = str(r[3] or "").upper()
        if sym_f and sym_f not in sym:
            continue
        if act_f and act_f not in act:
            continue
        if ag_f:
            agents_in = [str(x.get("agent") or "").lower() for x in safe_json_objects(str(r[4] or "[]"))]
            if not any(ag_f in a for a in agents_in if a):
                continue
        rows_decisions.append(r)

    rows_journal: list[tuple] = []
    for r in rows_journal_raw:
        if sym_f and sym_f not in str(r[3] or "").upper():
            continue
        rows_journal.append(r)

    wins = 0
    losses = 0
    be = 0
    pnl_sum = 0.0
    r_vals: list[float] = []
    mistakes: dict[str, int] = {}
    for r in rows_journal:
        outcome = str(r[6] or "").upper()
        if outcome == "WIN":
            wins += 1
        elif outcome == "LOSS":
            losses += 1
        elif outcome == "BE":
            be += 1
        try:
            pnl_sum += float(r[7] or 0.0)
        except Exception:
            pass
        try:
            if r[8] is not None:
                r_vals.append(float(r[8]))
        except Exception:
            pass
        for t in safe_json_list(str(r[9] or "[]")):
            k = t.strip().lower()
            if k:
                mistakes[k] = mistakes.get(k, 0) + 1

    total = wins + losses + be
    wr = (wins / (wins + losses) * 100.0) if (wins + losses) > 0 else 0.0
    avg_r = (sum(r_vals) / len(r_vals)) if r_vals else 0.0

    now = datetime.now(timezone.utc)
    d7 = now - timedelta(days=7)
    d14 = now - timedelta(days=14)
    best_trade: dict | None = None
    sym_wins: dict[str, int] = {}
    for ts_c, sym, out, pnl in rows_culture:
        dt = _parse_ts_close(ts_c)
        if dt is None:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        try:
            p = float(pnl or 0.0)
        except Exception:
            p = 0.0
        if dt >= d7:
            if best_trade is None or p > float(best_trade.get("pnl_pct") or 0.0):
                best_trade = {"symbol": str(sym or ""), "pnl_pct": round(p, 4), "ts_close_utc": str(ts_c or "")}
        if dt >= d14 and str(out or "").upper() == "WIN":
            su = str(sym or "").upper().strip()
            if su:
                sym_wins[su] = sym_wins.get(su, 0) + 1

    leaderboard = [
        {"symbol": k, "wins_14d": v} for k, v in sorted(sym_wins.items(), key=lambda x: (-x[1], x[0]))[:10]
    ]

    overlays = build_live_overlays(chart_symbol)
    risk_heatmap = build_risk_heatmap()

    out = {
        "now_utc": datetime.now(timezone.utc).isoformat(),
        "filters": {"symbol": sym_f, "action": act_f, "agent": ag_f, "chart": chart_symbol.strip().upper()},
        "db_identity": office_db_identity(_db_target_for_identity()),
        "git_sha": (os.getenv("RENDER_GIT_COMMIT") or os.getenv("SOURCE_VERSION") or "")[:40],
        "kpi": {
            "total": total,
            "wins": wins,
            "losses": losses,
            "be": be,
            "wr_pct": round(wr, 2),
            "pnl_sum_pct": round(pnl_sum, 2),
            "avg_r": round(avg_r, 2),
        },
        "agent_kpi": agent_kpi,
        "culture": {
            "trade_of_week": best_trade,
            "leaderboard_wins_14d": leaderboard,
        },
        "overlays": overlays,
        "risk_heatmap": risk_heatmap,
        "decisions": [
            {"ts_utc": r[0], "signal_id": r[1], "symbol": r[2], "action": r[3]}
            for r in rows_decisions
        ],
        "journal": [
            {
                "trade_id": str(r[0] or ""),
                "ts_open_utc": r[1],
                "ts_close_utc": r[2],
                "symbol": r[3],
                "direction": r[4],
                "status": r[5],
                "outcome": r[6],
                "pnl_pct": r[7],
                "r_multiple": r[8],
                "mistakes": safe_json_list(str(r[9] or "[]")),
                "review_note": r[10] or "",
            }
            for r in rows_journal
        ],
        "events": [
            {"ts_utc": r[0], "event_type": r[1], "signal_id": r[2], "payload_json": str(r[3] or "{}")}
            for r in rows_events
        ],
        "mistakes_top": [
            {"tag": k, "count": v}
            for k, v in sorted(mistakes.items(), key=lambda x: (-x[1], x[0]))[:8]
        ],
        "desk_state": build_desk_state(
            _db_target_for_identity(),
            watching_rows=[
                {
                    "signal_id": w[0],
                    "symbol": w[1],
                    "direction": w[2],
                    "entry_low": w[3],
                    "entry_high": w[4],
                    "analysis_note": w[5],
                }
                for w in rows_watch
            ],
            journal_rows=[
                {
                    "trade_id": str(r[0] or ""),
                    "symbol": r[3],
                    "direction": r[4],
                    "status": r[5],
                    "entry_reason": r[11] if len(r) > 11 else "",
                    "setup_name": r[12] if len(r) > 12 else "",
                }
                for r in rows_journal_raw
            ],
            force_order_events=[
                {"ts_utc": r[0], "payload_json": r[3]}
                for r in rows_events
                if str(r[1] or "") == "BTC_FORCE_ORDERS"
            ],
        ),
    }
    live = build_live_state(summary_events=out["events"], watching_n=len(rows_watch))
    out["t7_status"] = live.get("t7_status")
    out["last_signal_ago_min"] = live.get("last_signal_ago_min")
    out["live_state"] = live
    return out


def _null_btc() -> dict:
    return {"price": None, "change_24h": None, "regime": None, "dom": None}


_BTC_CACHE: dict = {"ts": 0.0, "val": None, "busy": False}
_BTC_TTL_SEC = 30.0


def _btc_refresh() -> None:
    try:
        from office_market_data import _http_get_json

        raw = _http_get_json("https://fapi.binance.com/fapi/v1/ticker/24hr", {"symbol": "BTCUSDT"})
        if isinstance(raw, dict):
            px, ch = raw.get("lastPrice"), raw.get("priceChangePercent")
            _BTC_CACHE["val"] = {"price": float(px) if px not in (None, "") else None, "change_24h": float(ch) if ch not in (None, "") else None, "regime": None, "dom": None}
    except Exception:  # noqa: BLE001
        pass
    finally:
        _BTC_CACHE["ts"] = time.time()
        _BTC_CACHE["busy"] = False


def _btc_cached() -> dict:
    """BTC для Home. HTTP-запит (health-check Render = /api/summary, ліміт 5 с) НІКОЛИ не чекає на Binance: віддаємо останнє значення з кешу, оновлення — у фоні."""
    if time.time() - float(_BTC_CACHE["ts"]) > _BTC_TTL_SEC and not _BTC_CACHE["busy"]:
        _BTC_CACHE["busy"] = True
        import threading

        threading.Thread(target=_btc_refresh, daemon=True, name="btc-ticker").start()
    v = _BTC_CACHE["val"]
    return dict(v) if isinstance(v, dict) else _null_btc()


_SUMMARY_CACHE: dict = {}
_SUMMARY_LOCK = __import__("threading").Lock()
_SUMMARY_FRESH_SEC = 4.0      # свіжіше — віддаємо як є
_SUMMARY_MAX_STALE_SEC = 120.0  # старіше — рахуємо синхронно (щоб не показувати застарілі дані довго)


def _summary_compute(key: tuple) -> bytes:
    sym, act, agt, chart, kind = key
    t0 = time.time()
    data = get_data(symbol_filter=sym, action_filter=act, agent_filter=agt, chart_symbol=chart)
    if kind == "office_state":
        data = {"now_utc": data.get("now_utc"), "desk_state": data.get("desk_state"), "db_identity": data.get("db_identity")}
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    dt = time.time() - t0
    if dt > 2.0:
        print(f"[summary] get_data {dt:.1f} с (key={kind}/{bool(sym or act or agt or chart)}) — повільно; HTTP відповідає з кешу", flush=True)
    with _SUMMARY_LOCK:
        _SUMMARY_CACHE[key] = {"ts": time.time(), "body": body, "busy": False}
        if len(_SUMMARY_CACHE) > 48:   # довільні query-параметри не роздувають пам'ять
            for k_ in sorted(_SUMMARY_CACHE, key=lambda x: _SUMMARY_CACHE[x]["ts"])[:16]:
                _SUMMARY_CACHE.pop(k_, None)
    return body


def _summary_refresh(key: tuple) -> None:
    try:
        _summary_compute(key)
    except Exception as exc:  # noqa: BLE001
        print(f"[summary] фонове оновлення не вдалось: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
        with _SUMMARY_LOCK:
            ent = _SUMMARY_CACHE.get(key)
            if ent:
                ent["busy"] = False


def summary_body(key: tuple) -> bytes:
    """/api/summary (він же health-check Render, ліміт 5 с): HTTP НІКОЛИ не чекає на БД, якщо є кеш. Кожен get_data відкриває кілька Postgres-з'єднань
    (кожне 0,1–3 с), тож сума інколи > 5 с. Свіже (<4 с) — віддаємо; старіше — віддаємо кеш і оновлюємо в одному фоновому потоці (single-flight); без кешу/дуже старе — рахуємо синхронно."""
    now = time.time()
    with _SUMMARY_LOCK:
        ent = _SUMMARY_CACHE.get(key)
        if ent and now - ent["ts"] <= _SUMMARY_MAX_STALE_SEC:
            if now - ent["ts"] > _SUMMARY_FRESH_SEC and not ent["busy"]:
                ent["busy"] = True
                __import__("threading").Thread(target=_summary_refresh, args=(key,), daemon=True, name="summary-refresh").start()
            return ent["body"]
    return _summary_compute(key)


def build_live_state(
    *,
    summary_events: list | None = None,
    watching_n: int | None = None,
) -> dict:
    """Живий знімок для Home. Немає даних → null, без вигадки greed/OI."""
    from office_session_radar import session_clock
    from office_t7_health import t7_health_payload

    btc = _btc_cached()

    t7_status = None
    last_event_ago = None
    events = summary_events
    if events is None:
        try:
            events = [
                {"ts_utc": r[0], "event_type": r[1], "payload_json": str(r[3] or "{}")}
                for r in q(
                    """
                    SELECT ts_utc, event_type, signal_id, payload_json
                    FROM office_events
                    ORDER BY id DESC
                    LIMIT 40
                    """
                )
            ]
        except Exception:
            events = []
    t7_row = next((e for e in events if str(e.get("event_type") or "") == "BTC_FORCE_ORDERS"), None)
    if t7_row is None:
        for e in events:
            try:
                p = json.loads(str(e.get("payload_json") or "{}"))
            except Exception:
                p = {}
            if isinstance(p, dict) and p.get("source") == "binance_futures_ws:btcusdt@forceOrder":
                t7_row = e
                break
    if t7_row is not None:
        try:
            snap = json.loads(str(t7_row.get("payload_json") or "{}"))
        except Exception:
            snap = {}
        if isinstance(snap, dict) and snap:
            hp = t7_health_payload(snap)
            t7_status = hp.get("t7_status")
            last_event_ago = hp.get("last_event_ago_min")
            if last_event_ago is None and t7_row.get("ts_utc"):
                dt = _parse_ts_close(t7_row.get("ts_utc"))
                if dt is not None:
                    last_event_ago = round(
                        (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).total_seconds() / 60.0,
                        1,
                    )

    watching_count = watching_n
    if watching_count is None:
        try:
            watching_count = len(
                q("SELECT signal_id FROM office_signals WHERE status = 'WATCHING' LIMIT 80")
            )
        except Exception:
            watching_count = None

    last_signal_ago = None
    try:
        rows = q(
            """
            SELECT ts_updated FROM office_signals
            ORDER BY ts_updated DESC
            LIMIT 1
            """
        )
        if rows:
            dt = _parse_ts_close(rows[0][0])
            if dt is not None:
                last_signal_ago = round(
                    (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).total_seconds() / 60.0,
                    1,
                )
    except Exception:
        last_signal_ago = None

    clock = session_clock()
    return {
        "btc": btc,
        "market": {"oi": None, "greed_index": None, "sentiment": None},
        "sessions": {
            "active": clock.get("active"),
            "next": clock.get("next"),
            "next_in_min": clock.get("next_in_min"),
        },
        "t7_status": t7_status,
        "watching_count": watching_count,
        "last_signal_ago_min": last_signal_ago,
        "t7_last_event_ago_min": last_event_ago,
    }


def html() -> str:
    return """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI Office Mini App</title>
  <style>
    body { font-family: Arial, sans-serif; background:#0f172a; color:#e2e8f0; margin:0; }
    .wrap { padding:14px; max-width:1280px; margin:0 auto; }
    h1 { margin:0 0 8px 0; font-size:22px; }
    .row { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:12px; }
    .card { background:#1e293b; border:1px solid #334155; border-radius:10px; padding:10px; min-width:130px; }
    .muted { color:#94a3b8; font-size:12px; }
    .grid { display:grid; grid-template-columns:2fr 1fr; gap:12px; }
    .panel { background:#111827; border:1px solid #334155; border-radius:10px; padding:10px; }
    table { width:100%; border-collapse:collapse; }
    th,td { border:1px solid #334155; padding:6px; font-size:12px; text-align:left; }
    th { background:#1f2937; }
    input,select,button { background:#1f2937; color:#e2e8f0; border:1px solid #334155; border-radius:6px; padding:6px; }
    #tv { height:520px; }
    .ok { color:#22c55e; }
    .bad { color:#ef4444; }
    .overlay-band { font-size:11px; margin-bottom:8px; line-height:1.35; }
    .overlay-ruler-wrap { position:relative; height:14px; background:#1e293b; border-radius:6px; border:1px solid #334155; margin-top:6px; }
    .overlay-mark { position:absolute; top:0; width:3px; height:100%; border-radius:1px; transform:translateX(-50%); }
    .om-sl { background:#ef4444; }
    .om-entry { background:#eab308; }
    .om-tp { background:#22c55e; }
    .om-mark { background:#f8fafc; box-shadow:0 0 0 1px #334155; z-index:2; }
    .overlay-legend { display:flex; flex-wrap:wrap; gap:8px; margin-top:4px; font-size:10px; color:#94a3b8; }
    .ocr-btn { cursor:pointer; font-size:13px; padding:2px 8px; border-radius:6px; background:#334155; border:1px solid #475569; color:#e2e8f0; }
    .ocr-btn:hover { background:#475569; }
    #reviewToast { margin-top:8px; min-height:18px; }
    td.heat-cell { text-align:center; font-weight:600; }
  </style>
</head>
<body>
<div class="wrap">
  <h1>AI Trading Desk · Mini App Live</h1>
  <div class="muted">Живий графік + журнал + помилки (простий режим)</div>
  <div id="dbfinger" class="muted" style="margin-top:6px;">DB …</div>

  <div class="row">
    <div class="card">Символ<br><input id="symbol" value="BTCUSDT" style="width:110px;" /></div>
    <div class="card">TF<br>
      <select id="tf">
        <option value="5">5m</option>
        <option value="15" selected>15m</option>
        <option value="60">1h</option>
        <option value="240">4h</option>
      </select>
    </div>
    <div class="card">BTC 24h<br><b id="btc24">...</b></div>
    <div class="card">SYMBOL 24h<br><b id="sym24">...</b></div>
    <div class="card">Оновити<br><button onclick="reloadAll()">Refresh</button></div>
  </div>

  <div class="row">
    <div class="card">Фільтр символ<br><input id="filterSymbol" placeholder="BTCUSDT" style="width:110px;" /></div>
    <div class="card">Дія<br><input id="filterAction" placeholder="SKIP" style="width:90px;" /></div>
    <div class="card">Агент<br><input id="filterAgent" placeholder="lev" style="width:90px;" /></div>
    <div class="card">Застосувати<br><button onclick="reloadAll()">OK</button></div>
  </div>

  <div class="grid">
    <div class="panel">
      <div><b>Live overlay</b> <span class="muted">(рівні з журналу + mark з Binance)</span></div>
      <div id="overlayBar" class="overlay-band muted">…</div>
      <div id="tv"></div>
    </div>
    <div class="panel">
      <div><b>Desk KPI</b></div>
      <div id="kpi" class="muted">loading...</div>
      <hr />
      <div><b>Top mistakes</b></div>
      <table id="mistakes"></table>
      <hr />
      <div><b>KPI по ролях</b></div>
      <table id="agentkpi"></table>
      <hr />
      <div><b>Культура (7д / 14д)</b></div>
      <div id="culture" class="muted">…</div>
    </div>
  </div>

    <div class="panel" style="margin-top:12px;">
    <b>Ринок зараз</b> <span class="muted">null = немає даних, без вигадки</span>
    <div id="liveState" class="muted">…</div>
  </div>

  <div class="panel" style="margin-top:12px;">
    <b>Desk state</b> <span class="muted">watching / signal / live / paper / T7 — шари не змішуються</span>
    <div id="deskState" class="muted">…</div>
  </div>

  <div class="panel" style="margin-top:12px;">
    <b>Risk heatmap</b> <span class="muted" id="heatmapHint">з журналу (останні закриті)</span>
    <table id="heatmap"></table>
  </div>

  <div class="panel" style="margin-top:12px;">
    <b>Останні рішення</b>
    <table id="decisions"></table>
  </div>

  <div class="panel" style="margin-top:12px;">
    <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
      <b>Журнал угод</b>
      <button type="button" class="ocr-btn" onclick="copyReviewDraft('')" title="Чернета для останнього LOSS (або останньої закритої)">One-click review · останній LOSS</button>
      <span id="reviewToast" class="muted"></span>
    </div>
    <table id="journal"></table>
  </div>
</div>

<script src="https://s3.tradingview.com/tv.js"></script>
<script>
let widget = null;
window._deskOverlays = null;
window._lastMark = null;

function renderOverlayBar() {
  const el = document.getElementById('overlayBar');
  const ov = window._deskOverlays;
  const mark = window._lastMark;
  if (!el) return;
  if (!ov) {
    el.textContent = 'Завантаження overlay…';
    return;
  }
  const ot = ov.open_trade;
  const sym = (document.getElementById('symbol').value || 'BTCUSDT').toUpperCase();
  if (!ot || !ot.entry_price) {
    el.innerHTML =
      '<span class="muted">Немає OPEN угоди з цінами в журналі для <b>' + sym + '</b>. ' +
      'Остання закрита (підказка): ' + formatClosedHint(ov.last_closed_hint) + '</span>';
    return;
  }
  const e = Number(ot.entry_price);
  const sl = ot.stop_loss != null ? Number(ot.stop_loss) : null;
  const tp = ot.take_profit != null ? Number(ot.take_profit) : null;
  const prices = [e];
  if (sl != null && sl > 0) prices.push(sl);
  if (tp != null && tp > 0) prices.push(tp);
  if (mark != null && mark > 0) prices.push(mark);
  let lo = Math.min.apply(null, prices);
  let hi = Math.max.apply(null, prices);
  if (hi <= lo) { hi = lo * 1.001; lo = lo * 0.999; }
  function pct(p) { return ((p - lo) / (hi - lo)) * 100; }
  let ruler =
    '<div class="overlay-ruler-wrap">' +
    (sl != null && sl > 0 ? '<div class="overlay-mark om-sl" style="left:' + pct(sl).toFixed(2) + '%" title="SL"></div>' : '') +
    '<div class="overlay-mark om-entry" style="left:' + pct(e).toFixed(2) + '%" title="Entry"></div>' +
    (tp != null && tp > 0 ? '<div class="overlay-mark om-tp" style="left:' + pct(tp).toFixed(2) + '%" title="TP"></div>' : '') +
    (mark != null && mark > 0 ? '<div class="overlay-mark om-mark" style="left:' + pct(mark).toFixed(2) + '%" title="Mark"></div>' : '') +
    '</div>';
  let leg =
    '<div class="overlay-legend">' +
    '<span>side <b>' + (ot.direction || '') + '</b></span>' +
    '<span>entry <b>' + e.toFixed(4) + '</b></span>' +
    (sl != null ? '<span class="bad">SL ' + sl.toFixed(4) + '</span>' : '') +
    (tp != null ? '<span class="ok">TP ' + tp.toFixed(4) + '</span>' : '') +
    (mark != null && mark > 0 ? '<span>mark <b>' + mark.toFixed(4) + '</b></span>' : '') +
    '</div>';
  el.innerHTML =
    '<div><b>' + (ot.symbol || sym) + '</b> · OPEN <span class="muted">' + (ot.trade_id || '') + '</span></div>' +
    ruler + leg;
}

function formatClosedHint(h) {
  if (!h || !h.ts_close_utc) return '—';
  return (h.outcome || '') + ' @ ' + (h.exit_price != null ? Number(h.exit_price).toFixed(4) : '?');
}

function loadTV() {
  const sym = (document.getElementById('symbol').value || 'BTCUSDT').toUpperCase();
  const tf = document.getElementById('tf').value;
  const tvsym = "BINANCE:" + sym;
  if (widget && widget.remove) {
    widget.remove();
  }
  document.getElementById('tv').innerHTML = "";
  widget = new TradingView.widget({
    autosize: true,
    symbol: tvsym,
    interval: tf,
    timezone: "Etc/UTC",
    theme: "dark",
    style: "1",
    locale: "en",
    container_id: "tv",
    studies: ["BB@tv-basicstudies", "MAExp@tv-basicstudies", "MAExp@tv-basicstudies"]
  });
}

async function fetchTicker(symbol) {
  const url = "https://fapi.binance.com/fapi/v1/ticker/24hr?symbol=" + encodeURIComponent(symbol);
  const r = await fetch(url);
  if (!r.ok) throw new Error("ticker " + r.status);
  return await r.json();
}

function fmtPct(v) {
  const n = Number(v || 0);
  const cls = n >= 0 ? "ok" : "bad";
  return '<span class="' + cls + '">' + (n >= 0 ? '+' : '') + n.toFixed(2) + '%</span>';
}

async function loadTickers() {
  const sym = (document.getElementById('symbol').value || 'BTCUSDT').toUpperCase();
  try {
    const [btc, alt] = await Promise.all([fetchTicker('BTCUSDT'), fetchTicker(sym)]);
    document.getElementById('btc24').innerHTML = fmtPct(btc.priceChangePercent);
    document.getElementById('sym24').innerHTML = fmtPct(alt.priceChangePercent);
    window._lastMark = alt.lastPrice != null ? Number(alt.lastPrice) : null;
    renderOverlayBar();
  } catch (e) {
    document.getElementById('btc24').textContent = 'err';
    document.getElementById('sym24').textContent = 'err';
    window._lastMark = null;
  }
}

function t(id, html) { document.getElementById(id).innerHTML = html; }

function officeApiQuery() {
  const p = new URLSearchParams();
  const fs = (document.getElementById('filterSymbol').value || '').trim();
  const fa = (document.getElementById('filterAction').value || '').trim();
  const fag = (document.getElementById('filterAgent').value || '').trim();
  const chart = (document.getElementById('symbol').value || '').trim();
  if (fs) p.set('symbol', fs);
  if (fa) p.set('action', fa);
  if (fag) p.set('agent', fag);
  if (chart) p.set('chart', chart);
  const s = p.toString();
  return s ? ('?' + s) : '';
}

async function loadOffice() {
  const r = await fetch('/api/summary' + officeApiQuery());
  const d = await r.json();
  window._deskOverlays = d.overlays || null;
  renderOverlayBar();
  const di = d.db_identity || {};
  const fp = di.fingerprint || '?';
  const back = di.backend || '?';
  document.getElementById('dbfinger').textContent =
    'БД: ' + back + ' · fingerprint ' + fp + ' (має збігатися з логом relay [relay] DB identity)';
  t('kpi',
    'Угод: <b>' + d.kpi.total + '</b><br>' +
    'W/L/BE: <b>' + d.kpi.wins + '/' + d.kpi.losses + '/' + d.kpi.be + '</b><br>' +
    'WR: <b>' + d.kpi.wr_pct.toFixed(1) + '%</b><br>' +
    'PnL sum: <b>' + (d.kpi.pnl_sum_pct >= 0 ? '+' : '') + d.kpi.pnl_sum_pct.toFixed(2) + '%</b><br>' +
    'Avg R: <b>' + (d.kpi.avg_r >= 0 ? '+' : '') + d.kpi.avg_r.toFixed(2) + '</b>'
  );
  const ds = d.desk_state || {};
  const c = ds.counts || {};
  const atr = (ds.atr_policy || {}).doc || '';
  t('deskState',
    'WATCHING: <b>' + (c.watching || 0) + '</b> · SIGNAL: <b>' + (c.signals || 0) +
    '</b> · Live /position: <b>' + (c.live_positions || 0) + '</b> · Paper: <b>' + (c.paper || 0) +
    '</b> · T7: <b>' + (c.t7 || 0) + '</b> · t7_status: <b>' + (d.t7_status || 'null') +
    '</b> · last_signal: <b>' + (d.last_signal_ago_min != null ? (d.last_signal_ago_min + ' хв') : 'null') +
    '</b><br><span class="muted">' + atr + '</span>'
  );
  try {
    const st = await fetch('/api/state').then(x => x.json());
    const b = st.btc || {};
    const s = st.sessions || {};
    t('liveState',
      'BTC: <b>' + (b.price != null ? b.price : 'null') + '</b> · 24h: <b>' + (b.change_24h != null ? b.change_24h : 'null') +
      '</b> · session: <b>' + (s.active || 'null') + '</b> → ' + (s.next || 'null') +
      ' (' + (s.next_in_min != null ? s.next_in_min + ' хв' : 'null') + ')' +
      '<br>T7: <b>' + (st.t7_status || 'null') + '</b> · watching: <b>' + (st.watching_count != null ? st.watching_count : 'null') + '</b>'
    );
  } catch (e) {
    t('liveState', 'state unavailable');
  }

  t('mistakes',
    '<tr><th>Тег</th><th>К-сть</th></tr>' +
    (d.mistakes_top || []).map(x => '<tr><td>' + x.tag + '</td><td>' + x.count + '</td></tr>').join('')
  );

  t('agentkpi',
    '<tr><th>Агент</th><th>Реплік</th><th>OK</th><th>Reject</th><th>Інш</th></tr>' +
    (d.agent_kpi || []).map(x =>
      '<tr><td>' + x.agent + '</td><td>' + x.appeared + '</td><td>' + x.approved + '</td><td>' + x.rejected + '</td><td>' + x.other + '</td></tr>'
    ).join('')
  );

  const tw = (d.culture && d.culture.trade_of_week) || null;
  const lb = (d.culture && d.culture.leaderboard_wins_14d) || [];
  const twTxt = tw
    ? ('Trade 7д: ' + tw.symbol + ' · PnL ' + (tw.pnl_pct >= 0 ? '+' : '') + Number(tw.pnl_pct).toFixed(2) + '% · ' + tw.ts_close_utc)
    : 'Trade 7д: немає даних';
  const lbTxt = lb.length
    ? ('Топ WIN 14д: ' + lb.map(x => x.symbol + '×' + x.wins_14d).join(', '))
    : 'Топ WIN 14д: немає';
  t('culture', twTxt + '<br/>' + lbTxt);

  const hm = d.risk_heatmap || {};
  const hmRows = hm.rows || [];
  const hmHint = document.getElementById('heatmapHint');
  if (hmHint && hm.hint_ua) hmHint.textContent = hm.hint_ua;
  function heatStyle(ls) {
    const x = Math.max(0, Math.min(1, Number(ls) || 0));
    const hue = 120 * (1 - x);
    return 'background:hsla(' + hue + ',62%,22%,0.92);color:#f8fafc;';
  }
  t('heatmap',
    '<tr><th>Символ</th><th>Всього</th><th>W</th><th>L</th><th>BE</th><th>WR%</th><th>L/(W+L)</th><th>Avg PnL%</th><th>Ризик</th></tr>' +
    (hmRows.length ? hmRows.map(function(r) {
      const ls = r.loss_share;
      return '<tr><td><b>' + r.symbol + '</b></td><td>' + r.total + '</td><td class="ok">' + r.wins + '</td><td class="bad">' + r.losses + '</td><td>' + r.be + '</td><td>' + r.wr_pct + '</td><td>' + ls + '</td><td>' + r.avg_pnl_pct + '</td>' +
        '<td class="heat-cell" style="' + heatStyle(ls) + '">' + Math.round(100 * ls) + '%</td></tr>';
    }).join('') : '<tr><td colspan="9" class="muted">Недостатньо закритих угод для heatmap (мінімум ' + (hm.min_decided || 2) + ' вирішених WIN/LOSS по символу).</td></tr>')
  );

  t('decisions',
    '<tr><th>Час</th><th>Сигнал</th><th>Символ</th><th>Дія</th></tr>' +
    (d.decisions || []).slice(0, 12).map(x =>
      '<tr><td>' + x.ts_utc + '</td><td>' + x.signal_id + '</td><td>' + x.symbol + '</td><td><b>' + x.action + '</b></td></tr>'
    ).join('')
  );

  t('journal',
    '<tr><th>Review</th><th>Open</th><th>Symbol</th><th>Side</th><th>Outcome</th><th>PnL</th><th>R</th><th>Mistakes</th><th>Нотатка</th></tr>' +
    (d.journal || []).slice(0, 16).map(x =>
      '<tr><td><button type="button" class="ocr-btn" onclick="copyReviewDraft(' + JSON.stringify(x.trade_id || '') + ')">📋</button></td>' +
      '<td>' + (x.ts_open_utc || '') + '</td><td>' + x.symbol + '</td><td>' + x.direction + '</td><td>' + (x.outcome || '') + '</td>' +
      '<td>' + (x.pnl_pct == null ? '' : ((Number(x.pnl_pct)>=0?'+':'') + Number(x.pnl_pct).toFixed(2) + '%')) + '</td>' +
      '<td>' + (x.r_multiple == null ? '' : ((Number(x.r_multiple)>=0?'+':'') + Number(x.r_multiple).toFixed(2) + 'R')) + '</td>' +
      '<td>' + (x.mistakes || []).slice(0,3).join(', ') + '</td><td>' + (x.review_note || '') + '</td></tr>'
    ).join('')
  );
}

async function copyReviewDraft(tradeId) {
  const toast = document.getElementById('reviewToast');
  try {
    const q = tradeId ? ('?trade_id=' + encodeURIComponent(tradeId)) : '';
    const r = await fetch('/api/review_draft' + q);
    const d = await r.json();
    if (!d.ok) {
      if (toast) toast.textContent = 'Немає угоди в журналі для review.';
      return;
    }
    await navigator.clipboard.writeText(d.draft_ua);
    if (toast) toast.textContent = 'Скопійовано в буфер: ' + (d.trade_id || '') + ' (встав у Telegram / нотатки)';
  } catch (e) {
    if (toast) toast.textContent = 'Помилка clipboard або API: ' + e;
  }
}

async function reloadAll() {
  loadTV();
  await loadTickers();
  await loadOffice();
}

document.getElementById('symbol').addEventListener('change', reloadAll);
document.getElementById('tf').addEventListener('change', reloadAll);
reloadAll();
setInterval(loadTickers, 7000);
setInterval(loadOffice, 9000);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self) -> None:
        u = urlparse(self.path)
        if u.path in ("/", "/api/summary", "/api/office_state", "/api/state", "/api/review_draft", "/api/webhook/tradingview"):
            self.send_response(200)
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def _send_json(self, code: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _client_ip(self) -> str:
        # Render (як і більшість проксі) ДОДАЄ реальну адресу клієнта в кінець X-Forwarded-For;
        # початок ланцюжка клієнт може підробити, тому беремо останній елемент.
        fwd = self.headers.get("X-Forwarded-For", "")
        return (fwd.split(",")[-1].strip() if fwd else self.client_address[0]) or "?"

    def _post_trade(self, u) -> None:
        """Ручний облік угод. Авторизація fail-closed; лише JSON; ордерів не створює."""
        from office_mini_v2 import TRADE_ACTIONS, db_alive, trade_action
        from office_write_auth import MAX_BODY, authorize

        action = u.path.rsplit("/", 1)[-1]
        if action not in TRADE_ACTIONS:
            return self._send_json(404, {"ok": False, "error": "unknown_action"})
        ok, why = authorize(dict(self.headers.items()), client_ip=self._client_ip())
        if not ok:
            code = {"write_disabled": 403, "rate_limited": 429}.get(why, 401)
            return self._send_json(code, {"ok": False, "error": why})
        if "application/json" not in (self.headers.get("Content-Type", "") or "").lower():
            return self._send_json(415, {"ok": False, "error": "json_required"})
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self._send_json(413, {"ok": False, "error": "bad_body_size"})
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return self._send_json(400, {"ok": False, "error": "bad_json"})
        if not isinstance(body, dict):
            return self._send_json(400, {"ok": False, "error": "bad_json"})
        if not db_alive():
            return self._send_json(503, {"ok": False, "error": "db_unavailable", "data_status": "DB_UNAVAILABLE"})
        code, data = trade_action(action, body)
        self._send_json(code, data)

    def _post_br_manual(self, u) -> None:
        """Authorized owner acknowledgement; no exchange execution."""
        from office_write_auth import MAX_BODY, authorize
        from office_br import store
        ok, why = authorize(dict(self.headers.items()), client_ip=self._client_ip())
        if not ok:
            return self._send_json({"write_disabled": 403, "rate_limited": 429}.get(why, 401),
                                   {"ok": False, "error": why})
        if "application/json" not in (self.headers.get("Content-Type", "") or "").lower():
            return self._send_json(415, {"ok": False, "error": "json_required"})
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self._send_json(413, {"ok": False, "error": "bad_body_size"})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return self._send_json(400, {"ok": False, "error": "bad_json"})
        if not isinstance(data, dict):
            return self._send_json(400, {"ok": False, "error": "bad_json"})
        sid = str(data.get("sig_id") or "").strip()
        action = str(data.get("action") or "").strip()
        if not sid or len(sid) > 180:
            return self._send_json(400, {"ok": False, "error": "bad_signal"})
        if action not in {"OPENED", "TP1_30", "SL_BE", "TP2_40", "TP3_REST", "CLOSED"}:
            return self._send_json(400, {"ok": False, "error": "bad_action"})
        db = _db_target_for_identity()
        if not store.record_manual_action(db, sid, action):
            return self._send_json(404, {"ok": False, "error": "signal_not_found"})
        return self._send_json(200, {"ok": True, "sig_id": sid,
                                     "manual_actions": store.manual_actions(db, sid),
                                     "exchange_order_sent": False})

    def do_POST(self) -> None:
        u = urlparse(self.path)
        if u.path == "/api/br/manual":
            try:
                return self._post_br_manual(u)
            except (BrokenPipeError, ConnectionResetError):
                raise
            except Exception as exc:
                print(f"[mini] B&R manual action failed: {type(exc).__name__}")
                return self._send_json(500, {"ok": False, "error": "internal_error"})
        if u.path.startswith("/api/v2/trade/"):
            try:
                return self._post_trade(u)
            except (BrokenPipeError, ConnectionResetError):
                raise
            except Exception as exc:  # noqa: BLE001
                print(f"[mini] POST {u.path[:80]} failed: {type(exc).__name__}: {exc}")
                return self._send_json(500, {"ok": False, "error": "internal_error"})
        if u.path != "/api/webhook/tradingview":
            self.send_response(404)
            self.end_headers()
            return
        if not _tv_webhook_secret_ok(self, u):
            b = b'{"ok":false,"error":"unauthorized"}'
            self.send_response(401)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        payload = _parse_json_body(raw)
        sym = str(payload.get("symbol") or payload.get("ticker") or "").strip().upper()
        direction = str(payload.get("direction") or "").strip().upper()
        if not sym or direction not in ("LONG", "SHORT"):
            b = json.dumps(
                {"ok": False, "error": "symbol and direction (LONG|SHORT) required"},
                ensure_ascii=False,
            ).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        pattern = str(payload.get("pattern") or "").strip()
        tf = str(payload.get("timeframe") or payload.get("interval") or "1h").strip()
        strength = str(payload.get("strength") or "").strip()
        msg = str(payload.get("message") or "").strip()
        price_v = _f_or_none(payload.get("price"))
        raw_msg = json.dumps(payload, ensure_ascii=False)
        db = _db_target_for_identity()
        try:
            rid = tv_signal_insert(
                db,
                symbol=sym,
                pattern=pattern,
                timeframe=tf,
                price=price_v,
                direction=direction,
                strength=strength,
                raw_message=raw_msg if raw_msg else msg,
            )
        except Exception as exc:
            b = json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        try:
            log_event(
                db,
                "tradingview_webhook",
                {"id": rid, "symbol": sym, "pattern": pattern, "direction": direction},
                signal_id=str(rid or ""),
            )
        except Exception:
            pass
        body = json.dumps({"ok": True, "id": rid}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        """Будь-яка непередбачена помилка → JSON 500 з чесним станом, а не обірване з'єднання."""
        try:
            self._do_get()
        except (BrokenPipeError, ConnectionResetError):
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"[mini] GET {getattr(self, 'path', '')[:120]} failed: {type(exc).__name__}: {exc}")
            try:
                body = json.dumps({"ok": False, "error": "internal_error", "data_status": "DATA_UNAVAILABLE",
                                   "order_authorized": False}, ensure_ascii=False).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                pass

    def _do_get(self) -> None:
        u = urlparse(self.path)
        if u.path in ("/br", "/br/live"):
            from pathlib import Path as _P
            page = _P(__file__).resolve().parent / "office_web" / "br_live.html"
            if not page.is_file():
                return self._send_json(503, {"ok": False, "error": "br_ui_unavailable"})
            body = page.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path in ("/lev", "/lev/"):                       # екран радника «Лев» (лише читання)
            from pathlib import Path as _P
            import office_lev as _lev
            page = _P(__file__).resolve().parent / "office_web" / "lev.html"
            if not _lev.enabled() or not page.is_file():
                return self._send_json(503, {"ok": False, "error": "lev_ui_unavailable"})
            body = page.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path.startswith("/lev/") and len(u.path) > 5:      # статичні файли застосунку «Лев»: іконки, маніфест, service worker, фото
            from pathlib import Path as _P
            _LEV_FILES = {"manifest.webmanifest": "application/manifest+json; charset=utf-8", "sw.js": "application/javascript; charset=utf-8", "icon-180.png": "image/png", "icon-192.png": "image/png",
                          "icon-512.png": "image/png", "lev.jpg": "image/jpeg", "lw.js": "application/javascript; charset=utf-8"}
            name = u.path[5:]
            f = _P(__file__).resolve().parent / "office_web" / "lev_static" / name
            if name not in _LEV_FILES or not f.is_file():
                return self._send_json(404, {"ok": False, "error": "not_found"})
            body = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", _LEV_FILES[name])
            self.send_header("Cache-Control", "no-cache" if name in ("sw.js", "manifest.webmanifest") else "public, max-age=86400")
            if name == "sw.js": self.send_header("Service-Worker-Allowed", "/lev/")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/api/lev/levels":
            import office_lev as _lev
            import office_day_levels as _lvl
            if not _lev.enabled():
                return self._send_json(503, {"ok": False, "error": "lev_disabled"})
            import re as _re
            sym = (parse_qs(u.query).get("sym", ["BTCUSDT"])[0] or "BTCUSDT").upper()
            if not _re.fullmatch(r"[A-Z0-9]{2,20}USDT", sym):
                return self._send_json(400, {"ok": False, "error": "bad_symbol"})
            try:
                px = (_lev.live_prices().get("val") or {}).get(sym)
                tf = (parse_qs(u.query).get("tf", ["1d"])[0] or "1d").lower()
                return self._send_json(200, _lvl.levels(sym, price=px, tf=tf))
            except Exception as exc:  # noqa: BLE001
                return self._send_json(200, {"ok": False, "sym": sym.replace("USDT", ""), "text": "Не вдалося отримати свічки: " + type(exc).__name__})
        if u.path == "/api/lev/level_events":
            import office_lev as _lev
            import office_day_levels as _lvl
            if not _lev.enabled():
                return self._send_json(503, {"ok": False, "error": "lev_disabled"})
            from office_td import swing as _sw
            coins = [s for s in _sw.SYMBOLS if s in _sw.SYMBOLS[:12] + _sw.EXTRA_CRYPTO]
            return self._send_json(200, {"ok": True, "events": _lvl.events(_db_target_for_identity()), "crosses": _lvl.crosses(_db_target_for_identity()), "coins": coins})
        if u.path == "/api/lev/archive":
            import office_lev as _lev
            if not _lev.enabled():
                return self._send_json(503, {"ok": False, "error": "lev_disabled"})
            try: _days = int(parse_qs(u.query).get("days", ["30"])[0])
            except ValueError: _days = 30
            return self._send_json(200, _lev.archive(_db_target_for_identity(), days=_days))
        if u.path == "/api/lev/bars":                       # історичні свічки для графіка закритої угоди в архіві (лише читання)
            import office_lev as _lev
            import re as _re
            if not _lev.enabled():
                return self._send_json(503, {"ok": False, "error": "lev_disabled"})
            q = parse_qs(u.query); sym = (q.get("sym", [""])[0] or "").upper(); tf = q.get("tf", ["15m"])[0]
            if not _re.fullmatch(r"[A-Z0-9]{2,20}USDT", sym) or tf not in ("15m", "1h", "4h", "1d"):
                return self._send_json(400, {"ok": False, "error": "bad_request"})
            try: end = float(q.get("end", ["0"])[0])
            except ValueError: end = 0.0
            from office_market_data import fetch_candles_history
            import office_day_levels as _lvl
            rows = fetch_candles_history(sym, tf, 500, int(end * 1000) if end > 0 else None)
            bars = [[_lvl._ts(r), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])] for r in rows] if isinstance(rows, list) else []
            try:
                from office_td.cvd import divs as _divs
                _dv = _divs(rows, conv=sym in ("BTCUSDT", "ETHUSDT")) if isinstance(rows, list) else []                       # 💠 дивергенції CVD для сяючої лінії (17.12.2026)
            except Exception:  # noqa: BLE001
                _dv = []
            return self._send_json(200, {"ok": bool(bars), "sym": sym.replace("USDT", ""), "tf": tf, "bars": bars, "div": _dv})
        if u.path == "/api/lev/advice":                         # кнопка «ℹ️ Пояснення» під порадою в Telegram
            import office_advice as _adv
            key = (parse_qs(u.query).get("key") or [""])[0][:200]
            a = _adv.one(_db_target_for_identity(), key) if key else None
            return self._send_json(200 if a else 404, {"ok": bool(a), **(a or {})})
        if u.path in ("/api/lev/state", "/api/lev/zvirka"):
            import office_lev as _lev
            if not _lev.enabled():
                return self._send_json(503, {"ok": False, "error": "lev_disabled"})
            db = _db_target_for_identity()
            return self._send_json(200, _lev.state(db) if u.path.endswith("/state") else _lev.zvirka(db))
        if u.path == "/api/br/signals":
            from office_br import store
            db = _db_target_for_identity()
            signals = store.rows(db)
            signals = list(reversed(signals[-50:]))
            for sig in signals:
                sig["targets"] = safe_json_objects(sig.pop("targets_json", "[]"))
                sig["events"] = store.events(db, sig["sig_id"])
                sig["manual_actions"] = store.manual_actions(db, sig["sig_id"])
            return self._send_json(200, {"ok": True, "signals": signals,
                                         "paper_metrics": store.paper_metrics(db),
                                         "exchange_order_enabled": False})
        if u.path == "/api/review_draft":
            qs = parse_qs(u.query)
            tid = (qs.get("trade_id") or [""])[0].strip()
            body = json.dumps(build_review_draft(tid or None), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/api/state":
            body = json.dumps(build_live_state(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path in ("/api/summary", "/api/office_state"):
            qs = parse_qs(u.query)

            def _first(name: str) -> str:
                v = qs.get(name)
                return (v[0] if v else "").strip()

            key = (_first("symbol"), _first("action"), _first("agent"), _first("chart"), "office_state" if u.path == "/api/office_state" else "summary")
            body = summary_body(key)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/static/lightweight-charts-4.2.3.js":      # локальна копія бібліотеки графіка (Apache-2.0): графік не залежить від CDN у Telegram WebView
            from pathlib import Path as _P

            f = _P(__file__).resolve().parent / "office_web" / "vendor" / "lightweight-charts-4.2.3.js"
            body = f.read_bytes() if f.is_file() else b""
            self.send_response(200 if body else 404)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path in ("/v2/analyst", "/analyst"):
            from pathlib import Path as _PP
            _hp = _PP(__file__).resolve().parent / "office_web" / "analyst.html"
            body = (_hp.read_text(encoding="utf-8") if _hp.is_file() else "<!doctype html><p>analyst.html відсутній</p>").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path in ("/v2/hypotheses", "/hypotheses"):
            from pathlib import Path as _PP
            _hp = _PP(__file__).resolve().parent / "office_web" / "hypotheses.html"
            body = (_hp.read_text(encoding="utf-8") if _hp.is_file() else "<!doctype html><p>hypotheses.html відсутній</p>").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path in ("/v1", "/v2", "/mini"):
            from office_mini_v2 import html_v2

            body = html_v2().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path.startswith("/api/v2/"):
            from office_mini_v2 import (
                candles_payload,
                channel_payload,
                levels_payload,
                chart_context_payload,
                liqmap_payload,
                home_v2,
                journal_payload,
                overview_payload,
                positions_v2,
                risk_payload,
                scanner_v2,
                session_payload,
                scenario_detail,
                scenarios_payload,
                market_payload,
                settings_payload,
                trade_detail,
                trades_payload,
            )

            qs = parse_qs(u.query)
            def _q(name: str, default: str = "") -> str:
                v = qs.get(name)
                return (v[0] if v else default).strip()

            from office_mini_v2 import DB_FREE_PATHS, db_alive

            status_code = 200
            if u.path not in DB_FREE_PATHS and not db_alive():
                status_code = 503
                data = {"ok": False, "error": "db_unavailable", "data_status": "DB_UNAVAILABLE",
                        "order_authorized": False}
            elif u.path == "/api/v2/home":
                data = home_v2()
            elif u.path == "/api/v2/market":
                data = market_payload()
            elif u.path == "/api/v2/scenarios":
                data = scenarios_payload(watching=_q("watching") in ("1", "true"))
            elif u.path == "/api/v2/scenario":
                data = scenario_detail(_q("id"))
            elif u.path == "/api/v2/smc_row":
                from office_mini_v2 import smc_row_payload

                data = smc_row_payload(_q("id"))
            elif u.path == "/api/v2/candles":
                try:
                    lim = int(_q("limit") or "180")
                except ValueError:
                    lim = 180
                try:
                    end_q = int(_q("end") or "0") or None
                except ValueError:
                    end_q = None
                data = candles_payload(_q("symbol") or "BTCUSDT", _q("tf") or "H1", lim, end_q)
            elif u.path == "/api/v2/channel":
                data = channel_payload(_q("symbol") or "BTCUSDT", _q("tf") or "H1")
            elif u.path == "/api/v2/chart_context":
                data = chart_context_payload(_q("symbol") or "BTCUSDT", _q("tf") or "H1", _q("dir") or "", _q("zlo"), _q("zhi"),
                                             [x for x in (_q("tp1"), _q("tp2"), _q("tp3")) if x])
            elif u.path == "/api/v2/levels":
                data = levels_payload(_q("symbol") or "BTCUSDT", _q("tf") or "H1")
            elif u.path == "/api/v2/liqmap":
                data = liqmap_payload(_q("symbol") or "BTCUSDT")
            elif u.path == "/api/v2/paper":
                from office2 import paper as _PP

                data = _PP.summary(_db_target_for_identity())
            elif u.path == "/api/v2/live_radar":
                from office2 import radar_watch as _RW

                data = _RW.summary(_db_target_for_identity(), card_id=_q("card") or None)
            elif u.path == "/api/v2/htf_shadow":
                from office2 import htf_scenario as _HS

                data = _HS.summary(_db_target_for_identity())
            elif u.path == "/api/v2/source_shadow":
                from office2 import source_shadow as _SS

                data = _SS.summary(_db_target_for_identity())
            elif u.path in ("/api/v2/trainer", "/api/v2/trainer_reveal"):
                import re as _re

                from office2 import trainer as _TR

                _sym = (_q("symbol") or "BTCUSDT").upper().strip()
                if not _re.fullmatch(r"[A-Z0-9]{2,20}USDT", _sym):
                    data = {"ok": False, "reason": "символ має бути на кшталт BTCUSDT"}
                elif u.path == "/api/v2/trainer":
                    try:
                        _bh = float(_q("back_h")) if _q("back_h") else None
                    except ValueError:
                        _bh = None
                    data = _TR.decide(_sym, _TR.pick_time(_bh))
                else:
                    try:
                        _t = _TR.align(float(_q("t") or "0"))
                    except ValueError:
                        _t = 0.0
                    data = _TR.reveal(_sym, _t)
            elif u.path == "/api/v2/dynamic_watch":
                from office2 import dynamic_watch as _DW

                data = _DW.summary(_db_target_for_identity())
            elif u.path == "/api/v2/overview":
                data = overview_payload()
            elif u.path == "/api/v2/scanner":
                data = scanner_v2()
            elif u.path == "/api/v2/journal":
                data = journal_payload(kind=_q("kind") or "scenarios")
            elif u.path == "/api/v2/positions":
                data = positions_v2()
            elif u.path == "/api/v2/settings":
                data = settings_payload()
            elif u.path == "/api/v2/risk":
                data = risk_payload()
            elif u.path == "/api/v2/trades":
                data = trades_payload(_q("state") or "open")
            elif u.path == "/api/v2/trade":
                data = trade_detail(_q("id"))
            elif u.path == "/api/v2/auth":
                from office_write_auth import config_status

                data = {"ok": True, **config_status()}
            elif u.path == "/api/v2/watches":
                from office_mini_v2 import watches_payload

                data = watches_payload()
            elif u.path == "/api/v2/lev":
                from office_mini_v2 import lev_payload

                data = lev_payload(_q("q"), _q("symbol"))
            elif u.path == "/api/v2/session":
                data = session_payload(_q("symbol") or "BTCUSDT")
            elif u.path == "/api/v2/radar":
                from office_mini_v2 import radar_payload

                data = radar_payload()
            elif u.path == "/api/v2/office2":
                from office2.webview import payload as _o2_payload

                data = _o2_payload(_db_target_for_identity(), focus=_q("id"))
            elif u.path == "/api/v2/hypotheses":
                from office2 import hypothesis as _HY

                st = (_q("state") or "ACTIVE").upper()
                try:
                    items = _HY.list_hypotheses(_db_target_for_identity(), st if st in ("ACTIVE", "CONFIRMED", "REFUTED", "EXPIRED") else "ACTIVE", 50)
                    data = {"ok": True, "state": st, "count": len(items), "role": "SHADOW", "version": _HY.VERSION, "hypotheses": items,
                            "note": "Гіпотеза не є READY і не дозвіл на угоду; ENTRY/SL/TP — лише з READY-плану."}
                except Exception as exc:  # table absent until the first hypothesis is stored
                    data = {"ok": True, "state": st, "count": 0, "hypotheses": [], "role": "SHADOW", "note": f"немає даних: {type(exc).__name__}"}
            elif u.path == "/api/v2/analyst":
                from office2 import analyst as _AN

                try:
                    if (_q("view") or "") == "weekly":
                        data = {"ok": True, "weekly": _AN.weekly_review(_db_target_for_identity(), time.time(), float(_q("days") or 7))}
                    else:
                        items = _AN.list_records(_db_target_for_identity(), 50)
                        data = {"ok": True, "count": len(items), "version": _AN.VERSION, "mode": _AN.mode(), "items": items}
                except Exception as exc:  # table absent until the first analysed READY
                    data = {"ok": True, "count": 0, "items": [], "note": f"немає даних: {type(exc).__name__}"}
            else:
                data = {"ok": False, "error": "unknown v2 endpoint"}
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path.startswith("/api/v1/"):
            from office_mini_v1 import (
                home_payload,
                positions_payload,
                render_chart_png,
                scanner_payload,
                signals_payload,
                stats_payload,
            )
            if u.path == "/api/v1/home":
                data = home_payload()
            elif u.path == "/api/v1/signals":
                data = signals_payload()
            elif u.path == "/api/v1/scanner":
                data = scanner_payload()
            elif u.path == "/api/v1/positions":
                data = positions_payload()
            elif u.path == "/api/v1/stats":
                data = stats_payload()
            elif u.path == "/api/v1/chart.png":
                qs = parse_qs(u.query)
                sym = (qs.get("symbol") or ["BTCUSDT"])[0]
                sid = (qs.get("signal_id") or [""])[0]
                drawn = render_chart_png(sym, sid)
                if drawn.get("ok") and drawn.get("path") and os.path.isfile(drawn["path"]):
                    with open(drawn["path"], "rb") as fh:
                        raw = fh.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                body = json.dumps(
                    {"ok": False, "data_status": "DATA_UNAVAILABLE", "reason": drawn.get("reason")},
                    ensure_ascii=False,
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            else:
                data = {"ok": False, "error": "unknown v1 endpoint"}
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/office2":   # окремої сторінки Office2 більше немає: старі посилання ведуть у картку/Radar основного Mini App
            from urllib.parse import quote

            ident = (parse_qs(u.query).get("id") or [""])[0]
            self.send_response(302)
            self.send_header("Location", ("/v2?scenario=" + quote(ident, safe="")) if ident else "/v2?tab=radar")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if u.path == "/":
            body = html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()


def auto_migrate_if_enabled(db_target: str) -> str:
    """Адитивна міграція релізу (CREATE TABLE IF NOT EXISTS) при старті web — лише за OFFICE_AUTO_MIGRATE=1.

    Нічого не змінює й не видаляє; ті самі кроки, що `scripts/migrate_release.py --apply`.
    """
    if os.getenv("OFFICE_AUTO_MIGRATE", "").strip().lower() not in ("1", "true", "yes", "on"):
        return "disabled"
    try:
        from office_positions import migrate_positions
        from office_telegram_delivery_ledger import migrate_delivery_ledger

        migrate_delivery_ledger(db_target)
        migrate_positions(db_target)
        print("[migrate] release tables ensured (additive, idempotent)")
        return "applied"
    except Exception as exc:  # noqa: BLE001
        print(f"[migrate] FAILED: {type(exc).__name__}: {exc}")
        return "failed"


def main() -> None:
    try:
        init_office_db(_db_target_for_identity())
    except Exception as exc:
        print(f"[warn] init_office_db: {exc}")
    auto_migrate_if_enabled(_db_target_for_identity())
    if (not _is_pg()) and (not os.path.exists(DB_PATH)):
        print(f"[warn] DB file not found yet: {DB_PATH}")
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    __import__("threading").Thread(target=_summary_refresh, args=(("", "", "", "", "summary"),), daemon=True, name="summary-warm").start()   # перший health-check не чекає на БД
    try:
        from office_td import service as _td_service   # TD-V1 (ТЕСТ): сигнали рахуються тут, не у Worker; вимкнути TD_LIVE=0
        _td_service.start(_db_target_for_identity())
    except Exception as exc_td:  # noqa: BLE001
        print(f"[td] не запущено: {type(exc_td).__name__}: {exc_td}")
    print(f"mini-app: http://{HOST}:{PORT}")
    srv.serve_forever()


if __name__ == "__main__":
    main()


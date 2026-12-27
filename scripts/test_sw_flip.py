"""Офлайн-тест тихого запису «перевернутий СВІНГ» (office_td/swing.flip_shadow, журнал DH/DI). Запуск: python3 scripts/test_sw_flip.py"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from office_td import swing
from office_br import store
from office_bridge import _fetchall


def test_flat():
    assert swing.btc_flat30([100.0] * 10) is None
    assert swing.btc_flat30([100 + (i % 2) for i in range(31)]) is True                       # туди-сюди
    assert swing.btc_flat30([100 * 1.01 ** i for i in range(31)]) is False                     # рівно вгору +35%
    assert swing.btc_flat30([100 * 1.002 ** i for i in range(31)]) is True                     # +6% за 30 днів
    print("ok btc_flat30")


def test_flip_shadow():
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "t.db"); store.init(db)
        assert swing.flip_shadow(db, "ADAUSDT", 1, ["rsi2"], 1000.0, 1.0, 0.01, 2000.0, True)
        assert swing.flip_shadow(db, "ADAUSDT", 1, ["rsi2", "breakout"], 1001.0, 1.0, 0.01, 2000.0, True) is None
        assert swing.flip_shadow(db, "ADAUSDT", 1, ["rsi2"], 1002.0, 1.0, 0.01, 2000.0, False) is None
        assert swing.flip_shadow(db, "ADAUSDT", -1, ["rsi2"], 1003.0, 1.0, 0.01, 2000.0, True) is None
        assert swing.flip_shadow(db, "ADAUSDT", 1, ["bollinger"], 1004.0, 1.0, 0.01, 2000.0, True) is None
        rs = _fetchall(db, "SELECT kind, direction, entry, sl, tp FROM sw_shadow", ())
        assert len(rs) == 1 and rs[0][0] == "SW_FLIP" and rs[0][1] == "SHORT", rs
        k, d, e, sl, tp = rs[0]; risk = swing.STOP_ATR * 0.01
        assert abs(sl - (e + risk)) < 1e-9 and abs(tp - (e - swing.TP_R * risk)) < 1e-9
        os.environ["SW_FLIP_SHADOW"] = "0"; assert swing.flip_shadow(db, "XRPUSDT", 1, ["rsi2"], 1005.0, 1.0, 0.01, 2000.0, True) is None; os.environ.pop("SW_FLIP_SHADOW")
        import office_lev as lv
        z = lv.zvirka(db, prices={}, now=3000.0); m = [x for x in z["muted"] if x["name"] == "перевернутий СВІНГ"]
        assert m and m[0]["strat"] == "ТИХИЙ ЗАПИС" and m[0]["n"] == 1 and m[0]["items"][0]["why"].startswith("ТИХИЙ ЗАПИС"), m
        print("ok flip_shadow + Звірка")


def test_flip_live_card():
    import json
    from office_br import card
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "t.db"); store.init(db)
        assert swing.is_flip(1, ["rsi2"], True) and not swing.is_flip(1, ["rsi2", "breakout"], True) and not swing.is_flip(-1, ["rsi2"], True) and not swing.is_flip(1, ["rsi2"], None)
        sid = swing.record(db, "ADAUSDT", -1, ["rsi2"], 1793000000.0, 1.0, 0.01, 1793014500.0, flip=True)
        assert sid == "SW|ADAUSDT|SHORT|1793000000", sid
        r = store.rows(db, "WHERE sig_id LIKE 'SW|%'")[0]; hy = json.loads(r["hyp_json"])
        assert r["direction"] == "SHORT" and r["sl"] > r["entry"] and hy.get("flip") and "ПЕРЕВЕРНУТО" in hy.get("sub", "")
        assert card.is_flip(r) and card.strat(r)[1] == "🟩" and card.strat(r)[0] == "СВІНГ" and card.head(r).startswith("СВІНГ №")
        cap, pm = card.build_caption(r); assert pm == "HTML" and cap.startswith(("🟩", "⚠️", "⛔", "⭐", "✅")) or "🟩 <b>СВІНГ" in cap, cap
        assert "🟩 <b>СВІНГ №" in cap and "ПЕРЕВЕРНУТО" in cap and "📉 <b>SHORT</b>" in cap, cap
        r2 = dict(r, hyp_json=json.dumps({"why": "x"})); assert not card.is_flip(r2) and card.strat(r2)[1] == "🟦"
        assert swing.flip_shadow(db, "ADAUSDT", 1, ["rsi2"], 1793000000.0, 1.0, 0.01, 1793014500.0, True, kind="SW_FLIP_L")
        rs = _fetchall(db, "SELECT kind, direction FROM sw_shadow", ()); assert rs == [("SW_FLIP_L", "LONG")], rs
        import office_lev as lv
        z = lv.zvirka(db, prices={}, now=1793020000.0); assert any(m["name"].startswith("LONG, замість якого") for m in z["muted"]), [m["name"] for m in z["muted"]]
        from office_br.td_image import render_td
        import numpy as np
        from datetime import datetime, timezone
        rows = [dict(ts=datetime.fromtimestamp(1793000000 - (119 - i) * 14400, timezone.utc).isoformat(), open=1.0 + 0.01 * np.sin(i / 5), high=1.02 + 0.01 * np.sin(i / 5), low=0.98 + 0.01 * np.sin(i / 5), close=1.0 + 0.01 * np.sin((i + 1) / 5)) for i in range(120)]
        png = render_td(r, rows); assert os.path.getsize(png) > 20000; print("картка:", png)
        print("ok flip live card + SW_FLIP_L")


def test_marks_dl():
    import office_marks as mk
    bn = {"sig_id": "BN|CELOUSDT|LONG|1", "symbol": "CELOUSDT", "direction": "LONG", "created_ts": 1796493646.0}
    ms = mk.signal_marks(bn, {"btc24": -11.5}); b = [m for m in ms if m["ico"] == "₿"]
    assert b and b[0]["st"] == "warn" and "2026" in b[0]["hist"] and mk.verdict(bn, {"btc24": -11.5}) is None, ms
    import time as _t
    mon = 1796256000.0 - 86400 * _t.gmtime(1796256000.0).tm_wday; tue = mon + 86400
    sw = {"sig_id": "SW|ADAUSDT|SHORT|1", "symbol": "ADAUSDT", "direction": "SHORT", "created_ts": tue}   # вівторок, BTC за добу +3% (проти SHORT)
    ms = mk.signal_marks(sw, {"btc24": 3.0, "flip": "x"})
    assert ms and ms[0]["ico"] == "🔄" and ms[0]["st"] == "ok" and not any(m["ico"] in ("📅", "₿") for m in ms) and mk.verdict(sw, {"btc24": 3.0, "flip": "x"}) is None, ms
    swm = dict(sw, created_ts=mon); ms = mk.signal_marks(swm, {"btc24": 3.0, "flip": "x"})
    assert ms[0]["st"] == "warn" and "понеділок" in ms[0]["title"] and mk.verdict(swm, {"btc24": 3.0, "flip": "x"})[0] == "skip", ms
    ms2 = mk.signal_marks(sw, {"btc24": 3.0}); assert any(m["ico"] == "₿" for m in ms2) and mk.verdict(sw, {"btc24": 3.0}) is not None   # звичайний СВІНГ — як було
    print("ok marks: ВІДСКОК без «НЕ БРАТИ», перевернутий СВІНГ без днів і біткоїна")


def test_book():
    from office_td import book_shadow as bk
    raw = {"bids": [["100.00", "5"], ["99.95", "1"], ["99.50", "50"], ["98.00", "2"]], "asks": [["100.10", "3"], ["100.50", "40"], ["102.00", "1"]]}
    w = bk.walls(raw); assert w and abs(w["mid"] - 100.05) < 1e-9 and w["lo"] == 98.0 and w["hi"] == 102.0
    assert w["bids"][0][1] == round(99.5 * 50, 2) and w["bids"][0][0] < w["mid"] and w["asks"][0][1] == round(100.5 * 40, 2) and w["asks"][0][0] > w["mid"], w
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "t.db"); store.init(db); bk._LAST["slot"] = 0
        os.environ["BOOK_SYMBOLS"] = "BTCUSDT,ETHUSDT"
        assert bk.cycle(db, now=1796256000.0 + 40, get=lambda url, params: raw) == 0                  # ще рано: знімок через 7 хв після початку слоту
        n = bk.cycle(db, now=1796256000.0 + bk.OFFSET + 10, get=lambda url, params: raw); assert n == 2
        assert bk.cycle(db, now=1796256000.0 + bk.OFFSET + 100, get=lambda url, params: raw) == 0      # той самий 15-хв слот
        assert _fetchall(db, "SELECT MIN(ts) FROM book_walls", ())[0][0] == 1796256000.0 + bk.OFFSET
        rs = _fetchall(db, "SELECT symbol, side, COUNT(*) FROM book_walls GROUP BY symbol, side ORDER BY symbol, side", ())
        assert ("BTCUSDT", "M", 1) in [tuple(r) for r in rs] and ("ETHUSDT", "B", 3) in [tuple(r) for r in rs], rs
        os.environ.pop("BOOK_SYMBOLS")
    print("ok book_shadow")


def test_bn_tile_price():
    """ВІДСКОК на плитці: ціна і результат (раніше «—», бо state() рахував групи лише для СВІНГ та ІНТРАДЕЙ)."""
    import json, office_lev as lv
    from office_bridge import _execute
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "t.db"); store.init(db); now = 1796500000.0
        _execute(db, "INSERT INTO br_test_signal(sig_id, seq, symbol, direction, level, break_ts, retest_ts, confirm_ts, entry, sl, targets_json, hyp_json, created_ts, status, msg_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 ("BN|LINKUSDT|LONG|1", 14, "LINKUSDT", "LONG", 7.376, now - 3600, now - 3600, now - 3600, 7.376, 6.837, json.dumps([{"p": 8.99, "src": "BN"}]), json.dumps({"btc24": -11.5}), now - 3600, "SENT", 23009))
        _execute(db, "INSERT INTO br_test_event(sig_id, level, touched_ts, price, ts) VALUES (?,?,?,?,?)", ("BN|LINKUSDT|LONG|1", "ENTRY", now - 3500, 7.376, now - 3500))
        st = lv.state(db, prices={"LINKUSDT": 7.6}, price_ts=now, now=now)
        t = [x for g in st["groups"] for x in g["trades"] if x["sig_id"] == "BN|LINKUSDT|LONG|1"]
        assert t and t[0]["now"] is not None and t[0]["now"] > 0 and t[0]["price"], st["groups"]
    print("ok ВІДСКОК на плитці: ціна і результат")


if __name__ == "__main__":
    test_flat(); test_flip_shadow(); test_flip_live_card(); test_marks_dl(); test_book(); test_bn_tile_price()

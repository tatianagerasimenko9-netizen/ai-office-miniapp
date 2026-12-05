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


if __name__ == "__main__":
    test_flat(); test_flip_shadow()

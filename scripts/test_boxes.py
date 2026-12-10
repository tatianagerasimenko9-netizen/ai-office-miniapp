"""Кроки 1–4 (рішення власниці 07.12.2026): 🔀 ВИХІД З КАНАЛУ, 🟫 ПРЯМОКУТНИК, СВІНГ-болінджер у боковику і SHORT при «сходинках угору» — тихо."""
import os, sys, tempfile, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.pop("DATABASE_URL", None); os.environ["RULES_V2"] = "1"
import numpy as np
import office_marks as mk
from office_td import boxes, swing
from office_bridge import _fetchall
from office_br import card, store
from office_td.live import mute_reason
# --- прямокутник: 120 днів у коробці 100–120 з дотиками, потім пробій угору
n = 200; c = np.full(n, 110.0)
for i in range(0, 180): c[i] = 110 + 9.5 * np.sin(i / 6.0)
h = c + 0.6; l = c - 0.6; c[-1] = 123.0; h[-1] = 123.5
s = boxes.rect(h, l, c); assert s and s["kind"] == "E1" and s["side"] == 1 and s["nt"] >= 3, s
assert abs(s["sl"] - (s["level"] - 0.25 * (s["top"] - s["bot"]))) < 1e-9 and s["tp"] > s["entry"]
# другий вхід: пробій 5 днів тому, тепер повернулись до рівня й закрились вище
c2 = c.copy(); h2 = h.copy(); l2 = l.copy()
c2 = np.concatenate([c2[:-1], [123.0, 124.0, 125.0, 123.5, 122.0, 121.0]]); h2 = c2 + 0.6; l2 = c2 - 0.6
l2[-1] = s["level"] + 0.2
s2 = boxes.rect(h2, l2, c2); assert s2 and s2["kind"] == "E2" and s2["days_ago"] == 5, s2
assert boxes.rect(h[:-1], l[:-1], c[:-1]) is None                                          # без пробою — нічого
# --- запис і картка
db = os.path.join(tempfile.mkdtemp(), "t.db"); store.init(db); now = 1796000000.0
mk._STEPS.update({"day": int(now // 86400), "v": ""})
sid = boxes._insert(db, "PR", "ADAUSDT", s, now - 86400, now, {"strategy": "RECT", "kind": "E1", "why": "x", "box": {"days": 120, "top": s["top"], "bot": s["bot"], "touches": s["nt"]}})
assert sid and sid.startswith("PR|ADAUSDT|LONG|")
cols = ("sig_id", "seq", "symbol", "direction", "entry", "sl", "targets_json", "hyp_json", "confirm_ts", "created_ts")
r = dict(zip(cols, _fetchall(db, f"SELECT {', '.join(cols)} FROM br_test_signal WHERE sig_id = ?", (sid,))[0]))
assert r["seq"] == 1 and card.is_td(r) and card.is_h4(r) and card.hold_hours(r) == 480 and card.strat(r)[0] == "ПРЯМОКУТНИК"
cap = card.build_td_caption_html(r); assert "🟫 <b>ПРЯМОКУТНИК №1</b>" in cap and "Очікується: вихід з коробки угору" in cap and "#ТЕСТ" not in cap and "до тейку або 20 діб" in cap, cap
tr = dict(kind="BOXF", side=-1, entry=0.5, sl=0.55, tp=0.42, level=0.5)
sid2 = boxes._insert(db, "TR", "XRPUSDT", tr, now - 86400, now, {"strategy": "TRAP", "why": "x"})
r2 = dict(zip(cols, _fetchall(db, f"SELECT {', '.join(cols)} FROM br_test_signal WHERE sig_id = ?", (sid2,))[0]))
cap2 = card.build_td_caption_html(r2); assert "🔀 <b>ВИХІД З КАНАЛУ №1</b>" in cap2 and "Очікується: хибний винос угору → рух униз" in cap2 and card.hold_hours(r2) == 480, cap2
assert boxes._insert(db, "TR", "XRPUSDT", tr, now - 86400, now, {}) is None                # без дублів
# --- «сходинки вгору»: SHORT тихо (нові види без номера)
mk._STEPS.update({"day": int(now // 86400), "v": "up"})
assert mk.steps_block("SHORT", now) and not mk.steps_block("LONG", now)
sid3 = boxes._insert(db, "TR", "DOTUSDT", tr, now - 86400, now, {"why": "x"})
h3 = json.loads(_fetchall(db, "SELECT hyp_json, seq FROM br_test_signal WHERE sig_id = ?", (sid3,))[0][0]); assert h3["mute"] == "STEPS"
mk._STEPS.update({"day": int(time.time() // 86400), "v": "up"}); assert mute_reason({"sig_id": "TD|X|SHORT|1", "symbol": "XUSDT", "direction": "SHORT", "created_ts": now}, {}) == "STEPS"
PER = 14400; wed = 1796000000 - 1796000000 % PER
while time.gmtime(wed + PER).tm_wday != 2: wed += PER
C = lambda sym, side, keys: dict(sym=sym, side=side, keys=keys, bar_open=float(wed), close=100.0, atr=1.0, hot=False, flip=False)
mk._STEPS.update({"day": int((wed + PER + 60) // 86400), "v": "up"})
made = swing._decide(db, [C("AAUSDT", -1, ["breakout"]), C("BBUSDT", 1, ["bollinger"]), C("CCUSDT", 1, ["breakout"])], wed + PER + 60, lambda: 1.0, lambda: True)
assert made == 1, made
assert _fetchall(db, "SELECT 1 FROM sw_shadow WHERE kind = 'SW_STEPS'", ()) and _fetchall(db, "SELECT 1 FROM sw_shadow WHERE kind = 'SW_BOLL_FLAT'", ())
mk._STEPS.update({"v": ""})
assert swing._decide(db, [C("DDUSDT", 1, ["bollinger"])], wed + PER + 60, lambda: 1.0, lambda: False) == 1           # не боковик — болінджер надсилаємо
os.environ["RULES_V2"] = "0"; assert not mk.steps_block("SHORT", now)
print("OK test_boxes")
os.environ["RULES_V2"] = "1"; mk._STEPS.update({"day": int(time.time() // 86400), "v": ""})
assert mute_reason({"sig_id": "TD|X|LONG|1", "symbol": "XUSDT", "direction": "LONG", "created_ts": time.time()}, {"warn": ["немає близького рівня"]}) == "WEAK"
assert mute_reason({"sig_id": "TD|X|LONG|1", "symbol": "XUSDT", "direction": "LONG", "created_ts": time.time()}, {"warn": []}) is None
print("OK weak")
# R7 / R9 (згода власниці 07.12.2026), ПРЯМОКУТНИК лише LONG, позначка великої коробки
os.environ["RULES_V2"] = "1"; dnow = int(time.time() // 86400)
mk._STEPS.update({"day": dnow, "v": ""}); mk._TREND.update({"day": dnow, "v": {"c20": -0.2, "rally": False}})
assert mk.block_reason("SHORT") == "LATE" and mk.block_reason("LONG") is None
mk._TREND.update({"v": {"c20": 0.01, "rally": True}}); assert mk.block_reason("LONG") == "RALLY" and mk.block_reason("SHORT") is None
mk._TREND.update({"v": {"c20": 0.0, "rally": False}})
mk._STEPS.update({"day": int(now // 86400), "v": ""}); mk._TREND.update({"day": int(now // 86400)})
sid5 = boxes._insert(db, "PR", "SOLUSDT", dict(s, side=-1, entry=100.0, sl=105.0, tp=80.0, level=101.0), now - 86400, now, {"kind": "E1"})
assert json.loads(_fetchall(db, "SELECT hyp_json FROM br_test_signal WHERE sig_id = ?", (sid5,))[0][0])["mute"] == "PR_SHORT"
assert boxes.exit_up(h, l, c) and not boxes.exit_up(h[:-1], l[:-1], c[:-1])
rb = dict(r, sig_id="SW|ADAUSDT|LONG|1", hyp_json=json.dumps({"bigbox": True}))
assert "📦 Монета нещодавно пробила велику коробку вгору" in card.build_td_caption_html(rb)
print("OK r7 r9")
mk._TREND.update({"day": int(time.time() // 86400), "v": {"c20": 0.0, "rally": False, "rsi": 75.0}}); mk._STEPS.update({"day": int(time.time() // 86400), "v": ""})
assert mk.block_reason("SHORT") == "BTCHOT" and mk.block_reason("LONG") is None
print("OK r8")
rt = dict(r, sig_id="TD|DOGEUSDT|SHORT|1", direction="SHORT", hyp_json=json.dumps({"rank24": 3}))
assert "🔥 Монета в ТОП-5 зростання за добу" in card.build_td_caption_html(rt)
assert "🔥" not in card.build_td_caption_html(dict(rt, hyp_json=json.dumps({"rank24": 9})))
print("OK top24")
assert card.strat(rt)[0] == "ІНТРАДЕЙ ТОП-5" and "🔥 <b>ІНТРАДЕЙ ТОП-5 №" in card.build_td_caption_html(rt)
assert card.strat(dict(rt, direction="LONG"))[0] == "ІНТРАДЕЙ"
print("OK top5 strat")
mk._TREND.update({"day": int(time.time() // 86400), "v": {"c20": 0.0, "rally": False, "rsi": 50.0, "above200": True, "dsl": 2, "adx": 20, "pdi": 20, "mdi": 10}})
assert mk.bn_top()
mk._TREND["v"].update({"dsl": 12}); assert not mk.bn_top()
mk._TREND["v"].update({"adx": 35, "mdi": 30, "pdi": 10}); assert mk.bn_top()
mk._TREND["v"].update({"above200": False}); assert not mk.bn_top()
rbn = dict(r, sig_id="BN|ADAUSDT|LONG|1", direction="LONG", hyp_json=json.dumps({"bn_top": True}))
cb = card.build_td_caption_html(rbn); assert "TOP — БРАТИ" in cb and "~9 з 10" in cb, cb
print("OK bn top")
from office_td import repeat as rpm
mk._TREND.update({"day": int(time.time() // 86400), "v": {"c20": 0.0, "rally": False, "rsi": 50.0, "above200": True, "flat": False}}); assert rpm.k_rep() == 5.0
mk._TREND["v"].update({"flat": True}); assert rpm.k_rep() == 3.0
mk._TREND["v"].update({"above200": False, "flat": False}); assert rpm.k_rep() == 3.0
rr = dict(r, sig_id="RP|ADAUSDT|SHORT|1", direction="SHORT", hyp_json=json.dumps({"mfe_r": 3.6, "why": "x"}))
assert "Менший рух" in card.build_td_caption_html(rr)
assert "70% таких" in card.build_td_caption_html(dict(rr, hyp_json=json.dumps({"mfe_r": 6.1})))
print("OK rp k3")
# V3 (08.12.2026): ризик LONG від сили монети відносно BTC
os.environ["RULES_V2"] = "1"; key = ("ADAUSDT", int(time.time() // 14400))
mk._RS[key] = 0.12; h_ = {}; mk.apply_rs_risk(h_, "LONG", "ADAUSDT"); assert h_["risk_usd"] == 5 and h_["risk_why"] == "rs_strong", h_
mk._RS[key] = -0.08; h_ = {}; mk.apply_rs_risk(h_, "LONG", "ADAUSDT"); assert h_["risk_usd"] == 15, h_
h_ = {"risk_usd": 5, "side30": -320}; mk.apply_rs_risk(h_, "LONG", "ADAUSDT"); assert h_["risk_usd"] == 5 and "risk_why" not in h_
h_ = {}; mk.apply_rs_risk(h_, "SHORT", "ADAUSDT"); assert h_ == {}
rv = dict(r, sig_id="SW|ADAUSDT|LONG|1", direction="LONG", hyp_json=json.dumps({"risk_usd": 15, "risk_why": "rs_weak"}))
assert "Ризик $15" in card.build_td_caption_html(rv) and card.risk_of(rv) == 15
print("OK v3")
# відкривач ETH/BTC (10.12.2026)
dnow = int(time.time() // 86400)
mk._ETH.update({"day": dnow, "v": True}); mk._STEPS.update({"day": dnow, "v": ""}); mk._TREND.update({"day": dnow, "v": {"c20": 0.0, "rally": True, "rsi": 50.0}})
assert mk.block_reason("LONG", None, "ADAUSDT") is None and mk.block_reason("LONG", None, "ETHUSDT") == "RALLY" and mk.block_reason("LONG") == "RALLY"
mk._ETH.update({"v": False}); assert mk.block_reason("LONG", None, "ADAUSDT") == "RALLY"
mk._TREND["v"].update({"rally": False})
mon = 1796000000 - 1796000000 % 14400
while time.gmtime(mon + 14400).tm_wday != 0: mon += 14400
nowm = mon + 14400 + 60; mk._ETH.update({"day": int(nowm // 86400), "v": True}); mk._STEPS.update({"day": int(nowm // 86400), "v": ""}); mk._TREND.update({"day": int(nowm // 86400), "v": {"c20": 0.0, "rally": False, "rsi": 50.0}})
Cm = lambda sym, side: dict(sym=sym, side=side, keys=["breakout"], bar_open=float(mon), close=100.0, atr=1.0, hot=False, flip=False)
assert swing._decide(db, [Cm("EEUSDT", 1)], nowm, lambda: 1.0, lambda: False) == 1           # LONG по альту в понеділок — відкрито
assert swing._decide(db, [Cm("FFUSDT", -1)], nowm, lambda: 1.0, lambda: False) == 0          # SHORT — як було (SW_DAY)
print("OK eth open")

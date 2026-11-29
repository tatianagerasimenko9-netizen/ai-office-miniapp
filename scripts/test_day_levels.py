"""Рівні для екрана Лева (офлайн): на реальних денних свічках BTC (до 28.11.2026) знаходить мінімум року 57 750 і найнижчу точку 21.11 (55 100), бачить «прокол і повернення», дає наступну сходинку."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import office_day_levels as ol
f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "handoff", "br-profitability", "data", "now_BTC_1Dutc.csv")
days = [{"t": float(r["open_time"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])} for r in csv.DictReader(open(f))]; days.sort(key=lambda d: d["t"])
days = [d for d in days if d["t"] < 1795824000]                                            # до 28.11.2026 00:00 UTC (закриті дні)
A = ol.analyse("BTCUSDT", days, 59400.0); assert A["ok"] and A["state"] == "reclaim", A
labs = " | ".join(x.get("label", "") for x in A["ladder"])
assert any(x.get("now") for x in A["ladder"]) and "мінімум 2026 року" in labs and "найнижча точка 21.11" in labs, labs
assert A["key"] in ("57 750", "57 258", "58 032", "57 695", "58 119") and "проколювали" in A["text"][0] and "найближча ціль 55 100" in " ".join(A["text"]) and "На історії біткоїна" in " ".join(A["text"]) and A["verdict"].startswith("Вірогідніше — вгору"), A["text"]
pc = [x["pct"] for x in A["ladder"] if "pct" in x]; assert all(a > b for a, b in zip(pc, pc[1:])), pc     # сходинки зверху вниз
B = ol.analyse("BTCUSDT", days[:-45]); assert B["ok"] and B["state"] in ("between", "reclaim") and len(B["ladder"]) >= 3, B
assert ol.analyse("XUSDT", days[:10])["ok"] is False
rows = [{"ts": __import__("datetime").datetime.utcfromtimestamp(d["t"]).isoformat() + "+00:00", "open": d["c"], "high": d["h"], "low": d["l"], "close": d["c"]} for d in days]
C = ol.levels("BTCUSDT", fetch=lambda *a, **k: rows, price=59400.0, now=1.0); assert C["ok"] and C["sym"] == "BTC" and len(C["bars"]) >= 90
assert "Герчик" not in labs and "Герчик" not in " ".join(A["text"]) and all("touch" in x and x["lo"] <= x["hi"] for x in A["ladder"] if not x.get("now"))
print("ok levels"); print("\n".join(A["text"])); print([(x.get("p"), x.get("label", "ЗАРАЗ"), x.get("pct")) for x in A["ladder"]])

# --- події рівнів: запис раз на добу, зведення одним повідомленням, список для апки
import tempfile, asyncio, datetime as _d
from office_bridge import _fetchall
dbp = os.path.join(tempfile.mkdtemp(), "l.db"); found = None
for cut in range(len(days) - 1, len(days) - 120, -1):                                       # знайти день з подією на реальній історії
    ev = ol.day_event(days[:cut])
    if ev: found = (cut, ev); break
assert found, "за 120 днів немає жодної події"; cut, ev = found; dd = days[:cut]; day = _d.datetime.utcfromtimestamp(dd[-1]["t"]).strftime("%Y-%m-%d")
rws = [{"ts": _d.datetime.utcfromtimestamp(d["t"]).isoformat() + "+00:00", "open": d["c"], "high": d["h"], "low": d["l"], "close": d["c"]} for d in dd]
now_ = dd[-1]["t"] + 86400 + 1800; ol._LAST_DAY = ""
n1 = ol.daily(dbp, fetch=lambda *a, **k: rws, now=now_, symbols=("BTCUSDT", "ETHUSDT")); assert n1 == 2, n1
assert ol.daily(dbp, fetch=lambda *a, **k: rws, now=now_ + 600, symbols=("BTCUSDT", "ETHUSDT")) == 0                      # повторів немає
ol._LAST_DAY = ""; assert ol.daily(dbp, fetch=lambda *a, **k: rws, now=now_ + 900, symbols=("BTCUSDT",)) == 0             # і після перезапуску
evs = ol.events(dbp, now=now_); assert len(evs) == 2 and evs[0]["sym"] in ("BTC", "ETH") and evs[0]["kind"] == ev["kind"], evs
sent = []
async def _send(text, **kw): sent.append(text); return 1
os.environ.pop("LEVEL_ALERTS_TG", None)
assert asyncio.run(ol.deliver(dbp, _send, now=now_)) == 0 and not sent      # без згоди власниці у Telegram нічого не йде
os.environ["LEVEL_ALERTS_TG"] = "1"
imgs = []
async def _img(path, cap, row): imgs.append((os.path.getsize(path), row["sig_id"])); return 0     # картинку не прийняли -> подія лишається ненадісланою
assert asyncio.run(ol.deliver(dbp, _send, now=now_, send_image=_img)) == 0 and len(imgs) == 1 and imgs[0][0] > 5000 and imgs[0][1].startswith("BOARD|LEVELS|") and not sent
assert asyncio.run(ol.deliver(dbp, _send, now=now_)) == 2 and len(sent) == 1 and sent[0].startswith("📍 Рівні за добу") and "нагадування, не сигнал" in sent[0]
assert asyncio.run(ol.deliver(dbp, _send, now=now_)) == 0 and len(sent) == 1
os.environ["LEVEL_ALERTS"] = "0"; ol._LAST_DAY = ""; assert ol.daily(os.path.join(tempfile.mkdtemp(), "x.db"), fetch=lambda *a, **k: rws, now=now_, symbols=("BTCUSDT",)) == 0; os.environ["LEVEL_ALERTS"] = "1"
print("ok level events:", day, ev["kind"]); print(sent[0])

# рівні малого графіка: ціна на рівні / в повітрі
import math as _m
_b = [[i * 900.0, 100 + 2 * _m.sin(i / 8), 100.4 + 2 * _m.sin(i / 8), 99.6 + 2 * _m.sin(i / 8), 100 + 2 * _m.sin((i + 1) / 8)] for i in range(300)]
_r = ol.local_levels(_b, 102.3, "15m", [])
assert _r["lines"] and any(x["hold"] for x in _r["lines"]) and ("впирається" in _r["text"] or "стоїть на рівні" in _r["text"]), _r
_r2 = ol.local_levels(_b, 100.0, "1h", [])
assert _r2["text"].startswith("Ціна в повітрі") and all(not x["hold"] for x in _r2["lines"]), _r2
assert ol._raz(5, "раз", "рази", "разів") == "5 разів" and ol._raz(3, "раз", "рази", "разів") == "3 рази" and ol.local_levels(_b[:20], 100.0, "1h", [])["lines"] == []
print("ok local levels")

# перетин рівня наживо (щогодини)
import tempfile as _tf
_days = [{"t": 86400.0 * i, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0} for i in range(400)]
for _i in range(300, 330): _days[_i].update(l=90.0, c=95.0, o=96.0, h=101.0)                    # місяць тому — мінімум 90: сильна зона
_lv = [z for z in ol.find_levels(_days) if z["touch"] >= 10 or z["w"] >= 3]; assert _lv, "немає сильних рівнів у тесті"
_z = max(_lv, key=lambda z: z["touch"]); _t0 = 400 * 86400.0
_h1 = [[_t0 + 3600 * i, _z["lo"] + 1, _z["lo"] + 1.2, _z["lo"] + 0.8, _z["lo"] + 1] for i in range(40)]; _h1[-1] = [_h1[-1][0], _z["lo"] + 1, _z["lo"] + 1.1, _z["lo"] - 3.2, _z["lo"] - 3]
_e = ol.hour_cross(_days, _h1); assert _e and _e["kind"] == "DOWN" and abs(_e["level"] - _z["lo"]) < 1e-9 and _e["speed"] >= 4, _e
_txt = ol.cross_text(dict(_e, symbol="BTCUSDT")); assert _txt.startswith("📍 РІВЕНЬ · BTC · пробито ривком вниз") and "Година закрилась нижче" in _txt and "6 з 10" in _txt and "не сигнал" in _txt, _txt
_h2 = [r[:] for r in _h1]; _h2[-1] = [_h2[-1][0], _z["lo"] + 1, _z["lo"] + 1.1, _z["lo"] - 0.5, _z["lo"] + 0.5]; assert ol.hour_cross(_days, _h2) is None     # прокол без закриття — не подія
_db = os.path.join(_tf.mkdtemp(), "c.db"); _now = _h1[-1][0] + 3600 + 120
_rows = lambda bars: [{"ts": __import__("datetime").datetime.fromtimestamp(b[0] if isinstance(b, list) else b["t"], __import__("datetime").timezone.utc).isoformat(), "open": (b[1] if isinstance(b, list) else b["o"]), "high": (b[2] if isinstance(b, list) else b["h"]), "low": (b[3] if isinstance(b, list) else b["l"]), "close": (b[4] if isinstance(b, list) else b["c"])} for b in bars]
_fetch = lambda sym, tf, n, closed_only=True: _rows(_days) if tf == "1d" else _rows(_h1)
ol._CACHE.clear(); ol._LAST_HOUR = 0; ol._CR_READY = False; assert ol.hourly(_db, _fetch, _now, symbols=("BTCUSDT", "SOLUSDT")) == 2
ol._LAST_HOUR = 0; assert ol.hourly(_db, _fetch, _now + 5, symbols=("BTCUSDT",)) == 1 and len(ol.crosses(_db, now=_now)) == 2          # повтор не дублює запис
_cr = ol.crosses(_db, now=_now); assert _cr[0]["live"] and "година закрилась нижче" in _cr[0]["text"] and _cr[0]["hint"], _cr[0]
_sent = []
async def _snd(text, **kw): _sent.append((text, kw.get("symbol"))); return 5
os.environ.pop("LEVEL_CROSS_TG", None); assert asyncio.run(ol.deliver_cross(_db, _snd, now=_now)) == 0 and not _sent        # без згоди — мовчить
assert _cr[0]["fast"] and _cr[0]["badge"] == "⚡ ривком" and _cr[0]["bk"] == "f"
os.environ["LEVEL_CROSS_TG"] = "1"; os.environ["LEVEL_CROSS_COINS"] = "BTCUSDT"; assert asyncio.run(ol.deliver_cross(_db, _snd, now=_now)) == 1 and _sent[0][1] == "BTCUSDT"   # SOL не в списку -> лише BTC
assert asyncio.run(ol.deliver_cross(_db, _snd, now=_now)) == 0 and len(_sent) == 1
from office_bridge import _execute as _exq
_exq(_db, "INSERT INTO lev_cross(id, ts, symbol, kind, level, target, pct, close, speed, created_ts, touch) VALUES (?,?,?,?,?,?,?,?,?,?,?)", ("slow", _now - 60, "BTCUSDT", "UP", 50.0, 55.0, 10.0, 50.5, 1.2, _now, 45))
_exq(_db, "INSERT INTO lev_cross(id, ts, symbol, kind, level, target, pct, close, speed, created_ts, touch) VALUES (?,?,?,?,?,?,?,?,?,?,?)", ("young", _now - 60, "BTCUSDT", "UP", 60.0, 65.0, 8.0, 60.5, 6.0, _now, 12))
assert asyncio.run(ol.deliver_cross(_db, _snd, now=_now)) == 0 and len(_sent) == 1                      # спокійний пробій і молодий рівень у Telegram не йдуть
_c2 = ol.crosses(_db, now=_now); assert any(x["badge"] == "🌊 спокійно" and "5 з 10" in x["hint"] for x in _c2) and not any("60" in x["text"].split("вище")[-1][:6] and x["symbol"] == "BTCUSDT" and "12 дн" in x["hint"] for x in _c2)
print("ok level cross"); print(_sent[0][0])

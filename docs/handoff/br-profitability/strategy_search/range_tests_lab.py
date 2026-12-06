"""READ-ONLY. БОКОВИК: СКІЛЬКИ ДОТИКІВ ДО СТЕЛІ/ПІДЛОГИ ПЕРЕД ВИХОДОМ, ХИБНІ ВИНОСИ, НА ЯКІЙ СПРОБІ ВХОДИТИ (06.12.2026, ідея власниці:
«скільки разів оновлюються хаї/лої перед тим, як стиснеться і вистрелить; на 4-му разі не входити — хибні виноси; повернеться в канал і вистрелить сильніше»). Записано ДО запуску. ГІПОТЕЗА.
БОКОВИК монети (денні свічки): за 30 днів стеля = максимум, підлога = мінімум, ширина 8–35%, ≥2 дотики кожної зони (крайні 15% ширини), дотики ≥5 днів один від одного; закриття вчора всередині.
  Межі фіксуємо на день початку і ведемо до 60 днів (епізод; новий — не раніше кінця попереднього).
СПРОБА ВИХОДУ = денне закриття за межею. ХИБНА = протягом 3 днів закриття знову всередині; СПРАВЖНЯ = 3 дні поспіль за межею (епізод закінчено).
ЧАСТИНА 1. Розподіл: скільки дотиків стелі/підлоги і хибних спроб до справжнього виходу; чи частіше виходять у бік, який частіше тестували; частка хибних за номером спроби (1, 2, 3, 4+).
ЧАСТИНА 2. Угоди (стоп першим, до 20 днів на 4-год свічках, витрати, ризик $10):
  Т1(k) — вхід у бік спроби на її закритті, лише якщо це k-та спроба виходу в епізоді (k = 1, 2, 3, 4+); стоп — середина каналу, ціль — висота каналу від межі.
  Т2 — ПРОТИ хибного виносу: спроба повернулась у канал → вхід у протилежний бік на закритті повернення; стоп — за екстремумом виносу + 10% ширини; ціль — протилежна межа.
  Т3 — після хибного виносу з одного боку перша спроба з ІНШОГО боку → вхід у її бік (як Т1); порівняння з Т1 без попереднього хибного.
  Окремо: BTC іде боком / ні; 2022–24 / 2025–26; по роках.
УВАГА (перевірено ДО запуску на штучних випадкових цінах): «стелю тестували частіше → вийшли вгору» там 69%, «підлогу частіше → вниз» 61% — це механіка, не закономірність;
  справжня перевага — лише якщо на живих даних помітно більше. Хибних виносів на випадкових цінах: 0 — 53%, 1 — 24%, 2 — 12%, 3+ — 11%.
Використання: range_tests_lab.py swmfe_trades.csv"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]).sort_values("ts"); pr = lambda *a: print(*a, flush=True)
FEE, SLP, TPR, HOLD = 0.001, 0.0005, 6.0, 60; SYMS = sorted(set(SW.sym))


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = []
for s in SYMS:
    d = dt.date(2021, 12, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5; t_ = 1638316800 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); H1[s_] = list(zip(t_, c_ * 1.003, c_ * 0.997, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
B4 = {}
for s, v in H1.items():
    if not v: continue
    g = pd.DataFrame(sorted(set(v)), columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    a = g.groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); B4[s] = (a.b.to_numpy(float), a.h.to_numpy(), a.l.to_numpy(), a.c.to_numpy())
pr(f"4-год свічки: {len(B4)} монет")
_bt, _bh, _bl, _bc = B4["BTCUSDT"]; _dd = pd.Series(_bc, index=(_bt // 86400).astype(int)).groupby(level=0).last(); _sma = _dd.rolling(200, min_periods=150).mean()
_reg = (_dd > _sma).astype(int) - (_dd <= _sma).astype(int); _reg[_sma.isna()] = 0
def regime(ts):
    d = int(ts // 86400) - 1; k = _reg.index.searchsorted(d, side="right") - 1
    return int(_reg.iloc[k]) if k >= 0 else 0
P3 = []; P4 = []
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


def walk(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time"

DC = {}
for s in B4:
    t4, H, L, C = B4[s]; d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H, "l": L, "c": C}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); DC[s] = d
BTCc = DC["BTCUSDT"].c if "BTCUSDT" in DC else None
def flat(d):
    if BTCc is None: return None
    k = BTCc.index.searchsorted(d, side="right") - 1
    if k < 31: return None
    c = BTCc.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
    return bool(abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15))
yr = lambda d: pd.Timestamp(int(d) * 86400, unit="s").year
EP = []; TR = []
def trade(kind, s, dday, sd, e, slv, tpv, extra):
    t4, H4, L4, C4 = B4[s]; rp = abs(e - slv) / e
    if rp < 0.003 or sd * (e - slv) <= 0 or sd * (tpv - e) <= 0: return
    j0 = int(np.searchsorted(t4, (int(dday) + 1) * 86400))
    if j0 >= len(C4) - 2: return
    Rv, how = walk(H4, L4, C4, j0, 120, sd, e, slv, tpv); TR.append((kind, s, int(dday), yr(dday), sd, 10 * (Rv - cost(how, rp)), flat(int(dday)), extra))
for s, dd_ in DC.items():
    ix = dd_.index.to_numpy(); h = dd_.h.to_numpy(); l = dd_.l.to_numpy(); c = dd_.c.to_numpy(); k = 31
    while k < len(c) - 5:
        top = h[k - 30:k].max(); bot = l[k - 30:k].min(); w = top - bot
        ok = bot > 0 and 0.08 <= top / bot - 1 <= 0.35 and bot < c[k - 1] < top
        if ok:
            ut = np.where(h[k - 30:k] >= top - 0.15 * w)[0]; ub = np.where(l[k - 30:k] <= bot + 0.15 * w)[0]
            ok = len(ut) >= 2 and len(ub) >= 2 and ut[-1] - ut[0] >= 5 and ub[-1] - ub[0] >= 5
        if not ok: k += 1; continue
        mid = (top + bot) / 2; tt = len(ut); tb = len(ub); att = []; true_dir = 0; end = min(len(c) - 1, k + 60); j = k; last_false = 0
        while j <= end:
            if h[j] >= top - 0.15 * w and c[j] <= top: tt += 1
            if l[j] <= bot + 0.15 * w and c[j] >= bot: tb += 1
            sd = 1 if c[j] > top else (-1 if c[j] < bot else 0)
            if sd:
                n_ = len(att) + 1; back = None
                for q in range(j + 1, min(len(c), j + 4)):
                    if bot <= c[q] <= top: back = q; break
                is_false = back is not None; att.append((sd, is_false))
                kk = "4+" if n_ >= 4 else str(n_)
                trade(f"Т1 вихід на спробі {kk}", s, ix[j], sd, c[j], mid, (top + w) if sd > 0 else (bot - w), (tt, tb))
                if last_false and last_false != sd: trade("Т3 вихід після хибного виносу з іншого боку", s, ix[j], sd, c[j], mid, (top + w) if sd > 0 else (bot - w), (tt, tb))
                elif not last_false: trade("Т3-контроль: вихід без хибного перед ним", s, ix[j], sd, c[j], mid, (top + w) if sd > 0 else (bot - w), (tt, tb))
                if is_false:
                    ext = h[j:back].max() if sd > 0 else l[j:back].min()
                    trade("Т2 проти хибного виносу", s, ix[back], -sd, c[back], ext + sd * 0.1 * w, bot if sd > 0 else top, (tt, tb))
                    last_false = sd; j = back + 1; continue
                true_dir = sd; break
            j += 1
        EP.append((s, int(ix[k]), yr(ix[k]), tt, tb, len(att), sum(1 for a in att if a[1]), true_dir, flat(int(ix[k]))))
        k = max(j, k) + 1
E = pd.DataFrame(EP, columns=["s", "d", "y", "tt", "tb", "att", "fake", "dir", "fl"]); X = pd.DataFrame(TR, columns=["kind", "s", "d", "y", "sd", "u", "fl", "ex"])
pr(f"ЧАСТИНА 1. Боковиків (епізодів): {len(E)} на {E.s.nunique()} монетах · справжній вихід за 60 днів: вгору {100*(E.dir > 0).mean():.0f}%, вниз {100*(E.dir < 0).mean():.0f}%, не вийшли {100*(E.dir == 0).mean():.0f}%")
pr(f"  хибних виносів до справжнього виходу: 0 — {100*(E.fake == 0).mean():.0f}%, 1 — {100*(E.fake == 1).mean():.0f}%, 2 — {100*(E.fake == 2).mean():.0f}%, 3+ — {100*(E.fake >= 3).mean():.0f}% · дотиків стелі медіана {E.tt.median():.0f}, підлоги {E.tb.median():.0f}")
z = E[E.dir != 0]; more_top = z[z.tt > z.tb]; more_bot = z[z.tb > z.tt]
pr(f"  стелю тестували частіше → вийшли вгору {100*(more_top.dir > 0).mean():.0f}% ({len(more_top)}); підлогу частіше → вийшли вниз {100*(more_bot.dir < 0).mean():.0f}% ({len(more_bot)})")
Tk = X[X.kind.str.startswith("Т1")]
for kk in ("1", "2", "3", "4+"):
    zz = Tk[Tk.kind.str.endswith(kk)]
    pr(f"  спроба {kk}: {len(zz)} — у плюсі {100*(zz.u > 0).mean():.0f}%" if len(zz) else f"  спроба {kk}: —")
pr("\nЧАСТИНА 2. УГОДИ ($ на угоду, ризик $10)")
F_ = lambda z: f"${z.u.mean():+.2f} ({len(z)}, {100*(z.u > 0).mean():.0f}%; 2022–24 ${z[z.y <= 2024].u.mean():+.2f} / 2025–26 ${z[z.y >= 2025].u.mean():+.2f})" if len(z) else "—"
for kind in sorted(X.kind.unique()):
    z = X[X.kind == kind]
    pr(f"  {kind}: усі {F_(z)} · BTC боком {F_(z[z.fl == True])} · BTC не боком {F_(z[z.fl == False])} · по роках " + " ".join(f"{y}:{g.u.mean():+.2f}" for y, g in z.groupby("y")))

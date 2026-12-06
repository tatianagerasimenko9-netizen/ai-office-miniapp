"""READ-ONLY. БОКОВИК: ТОРГІВЛЯ ВІД ПІДЛОГИ І СТЕЛІ «ПРЯМОКУТНИКА» НА ДЕННИХ СВІЧКАХ (06.12.2026, власниця: «якщо сформується боковик — верхній і нижній рівень, підлога, стеля,
прямокутник — як в цьому працювати; перевір на історії»). Записано ДО запуску. ГІПОТЕЗА; «прямокутник» — ЗОВНІШНЄ (класичний теханаліз). Попередня перевірка на 4 год (журнал DH) — нічого.
ПРЯМОКУТНИК монети на день d: за 30 попередніх днів стеля = максимум, підлога = мінімум; ширина 8–35%; ≥2 дотики зони стелі (верхні 15% ширини) і ≥2 дотики зони підлоги,
  перший і останній дотик кожної зони ≥5 днів один від одного; закриття вчора — всередині.
ВХОДИ (за денним закриттям; одна угода на монету і бік за 10 днів):
  A «від межі»: мінімум дня ≤ підлога + 10% ширини, закриття вище підлоги → LONG (дзеркально від стелі → SHORT); стоп = мінімум дня − 5% ширини.
  B «хибний пробій»: учора закриття нижче підлоги, сьогодні знову вище → LONG (дзеркально SHORT); стоп = мінімум двох днів − 5% ширини.
  ЦІЛЬ: протилежна межа − 10% ширини (Т-межа) або середина (Т-середина). До 20 днів; стоп першим; витрати; ризик $10.
ФІЛЬТР: усі дні / лише коли BTC іде боком (правило Офісу btc_flat30). КОНТРОЛЬ: той самий бік у випадковий день того самого прямокутника, ті самі % стопа і цілі.
«ПІДТВЕРДЖЕНО» = плюс у кожному році з n ≥ 15, плюс і в 2022–24, і в 2025–26, краще за контроль, t ≥ 3,5.
Використання: range_box_lab.py swmfe_trades.csv"""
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

SYMS2 = sorted(set(SW.sym) | {"BTCUSDT"})
D1 = {}
for s in SYMS2:
    if s not in B4: continue
    t4, H, L, C = B4[s]; d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H, "l": L, "c": C}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    D1[s] = d
bd = D1["BTCUSDT"].c
def flat(dd):
    k = bd.index.searchsorted(dd, side="right") - 1
    if k < 31: return False
    c = bd.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
    return bool(abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15))
RNG = np.random.default_rng(23); T = []
for s, d in D1.items():
    t4, H, L, C = B4[s]; dd_ = d.index.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); last = {}
    for k in range(31, len(c) - 2):
        top = h[k - 30:k].max(); bot = l[k - 30:k].min(); rng = top - bot
        if bot <= 0 or not (0.08 <= top / bot - 1 <= 0.35) or not (bot < c[k - 1] < top): continue
        ut = np.where(h[k - 30:k] >= top - 0.15 * rng)[0]; ub = np.where(l[k - 30:k] <= bot + 0.15 * rng)[0]
        if len(ut) < 2 or len(ub) < 2 or ut[-1] - ut[0] < 5 or ub[-1] - ub[0] < 5: continue
        fl = flat(int(dd_[k]) - 1); y = pd.Timestamp(int(dd_[k]) * 86400, unit="s").year
        for sd in (1, -1):
            if last.get(sd, -99) > k - 10: continue
            mode = None
            if sd > 0:
                if l[k] <= bot + 0.1 * rng and c[k] > bot: mode, slv = "A від межі", l[k] - 0.05 * rng
                elif c[k - 1] < bot and c[k] > bot: mode, slv = "B хибний пробій", min(l[k], l[k - 1]) - 0.05 * rng
            else:
                if h[k] >= top - 0.1 * rng and c[k] < top: mode, slv = "A від межі", h[k] + 0.05 * rng
                elif c[k - 1] > top and c[k] < top: mode, slv = "B хибний пробій", max(h[k], h[k - 1]) + 0.05 * rng
            if mode is None: continue
            last[sd] = k; ent = c[k]; j0 = int(np.searchsorted(t4, (int(dd_[k]) + 1) * 86400))
            if j0 >= len(C) - 2: continue
            for tn, tpv in (("Т-межа", (top - 0.1 * rng) if sd > 0 else (bot + 0.1 * rng)), ("Т-середина", (top + bot) / 2)):
                rp = abs(ent - slv) / ent
                if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: continue
                Rv, how = walk(H, L, C, j0, 120, sd, ent, slv, tpv)
                kr = int(RNG.integers(max(31, k - 25), k + 1)); jr = int(np.searchsorted(t4, (int(dd_[kr]) + 1) * 86400)); ec = c[kr]
                Rc, hc = walk(H, L, C, jr, 120, sd, ec, ec * (1 - sd * rp), ec * (tpv / ent)) if jr < len(C) - 2 else (np.nan, "time")
                T.append((s, y, sd, mode, tn, fl, 10 * (Rv - cost(how, rp)), 10 * (Rc - cost(hc, rp)) if Rc == Rc else np.nan, 100 * rp, 100 * abs(tpv - ent) / ent))
X = pd.DataFrame(T, columns=["s", "y", "sd", "mode", "tn", "flat", "u", "uc", "stop", "tgt"])
pr(f"угод-варіантів {len(X)} · прямокутників з входом: монет {X.s.nunique()}")
for flt, fn in ((None, "усі дні"), (True, "лише коли BTC іде боком")):
    pr(f"\n=== {fn} ===")
    for sd, nm in ((1, "LONG від підлоги"), (-1, "SHORT від стелі")):
        for mode in ("A від межі", "B хибний пробій"):
            for tn in ("Т-межа", "Т-середина"):
                z = X[(X.sd == sd) & (X["mode"] == mode) & (X.tn == tn)]
                if flt is not None: z = z[z.flat == flt]
                if len(z) < 20: continue
                ys = [yy for yy in sorted(z.y.unique()) if (z.y == yy).sum() >= 15]; by = [z[z.y == yy].u.mean() for yy in ys]
                a, b = z[z.y <= 2024].u, z[z.y >= 2025].u; tt = z.u.mean() / (z.u.std() + 1e-9) * np.sqrt(len(z))
                ok = len(ys) >= 3 and all(v > 0 for v in by) and a.mean() > 0 and b.mean() > 0 and z.u.mean() > z.uc.mean() and tt >= 3.5
                pr(f"  {nm} · {mode} · {tn}: {len(z)} угод · ${z.u.mean():+.2f}/угоду (разом ${z.u.sum():+.0f}) · виграшних {100*(z.u > 0).mean():.0f}% · стоп {z.stop.median():.1f}% · ціль {z.tgt.median():.1f}%"
                   f" · навмання ${z.uc.mean():+.2f} · 2022–24 ${a.mean():+.2f} / 2025–26 ${b.mean():+.2f} · t={tt:.1f} · " + " ".join(f"{yy}:{v:+.2f}({(z.y == yy).sum()})" for yy, v in zip(ys, by)) + ("   <<< ПІДТВЕРДЖЕНО" if ok else ""))

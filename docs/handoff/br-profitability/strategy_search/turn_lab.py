"""READ-ONLY. «ТОЧКА РОЗВОРОТУ НА ХВИЛИНКАХ»: що відбувається на M1/M5 у точці, з якої починається сильний рух (29.11.2026, завдання власниці:
«береш сильний рух зі старшого таймфрейма, дивишся на маленькому, що сталося в точці розвороту, прокручуєш по кожній монеті і знаходиш закономірності»).
Записано ДО запуску. Усі числа нижче — ГІПОТЕЗА (наша автоматизація). Нічого не вмикає. Дані: хвилинні свічки Binance USDT-M (з об'ємом, кількістю угод і часткою покупок за ринком),
42 наші монети (група A) + 30 інших (група B), 2020–2026. Періоди: P1 2020–21, P2 2022–23, P3 2024–26.

КАНДИДАТ (видно в живому часі, без підглядання): 5-хвилинка оновила мінімум останніх 4 годин (48 свічок) → протягом наступної години (до 12 свічок) перша 5-хвилинка,
  що ЗАКРИЛАСЬ вище максимуму тієї свічки-мінімуму («повернення»). Вхід LONG на її закритті. Для SHORT усе дзеркально (максимум 4 годин → закриття нижче мінімуму свічки-максимуму).
  Стоп — за точкою розвороту − 0,1 ATR(M5). Стоп від 0,15% до 3% ціни, інакше пропуск. Рахуємо по ХВИЛИНКАХ, до 5 діб, у спірній хвилині стоп першим. Ризик $10, комісія 0,10% за круг.
СИЛЬНИЙ РУХ = після входу ціна пройшла ≥ 2 денних ATR(14) раніше, ніж зачепила стоп. Виплати: ціль 3R, 5R, 10R (головна — 5R).

ОЗНАКИ в точці (усі відомі на момент входу):
  глибина      точка — мінімум лише 4 год / доби / 3 діб / 7 діб / 30 діб
  рівень       точка в сильній денній зоні Офісу (office_day_levels.find_levels за минулими днями, ±0,3%); скільки днів зона тримала; «прокол»: зайшли за дальній край зони і закрились назад
  зняли стопи  точка нижче мінімуму ПОПЕРЕДНЬОГО ДНЯ, а закриття повернулось вище нього; те саме для найближчого локального мінімуму (3 доби, не далі 1 ATR(H1))
  торкання     скільки локальних мінімумів M5 за 3 доби було в межах 0,25 ATR(H1) від точки (подвійне / потрійне дно)
  дивергенція  ціна нижче попереднього мінімуму, а RSI вищий (на 3 п.): RSI(14) на M5; наближення M15 = RSI(42) на M5; наближення H1 = RSI(168) на M5
  об'єм        об'єм свічки-мінімуму / медіана 24 год; об'єм години / середній; найбільша хвилинка за 15 хв / медіана хвилинок за добу
  хто тиснув   частка покупок за ринком у свічці-мінімумі, у свічці повернення, за годину до точки
  хвіст        частка нижнього хвоста у свічці-мінімумі (M5) і в хвилинці-мінімумі (M1)
  швидкість    падіння до точки за 1 / 4 / 24 год в ATR(H1); скільки червоних 5-хвилинок поспіль
  перегрів     відстань точки від середньої за 200 год в ATR(H1); тренд: ціна вище/нижче середньої за 50 діб (угода за трендом чи проти)
  повернення   за скільки свічок повернулась; тіло свічки повернення в ATR(M5); її об'єм
  ринок        BTC за 1 і 4 год у бік угоди; BTC сам щойно зробив 4-годинний екстремум у той самий бік
  час          година і день тижня за Києвом (з переходом на літній час); кругла ціна (±0,15%)

ЯК ШУКАЄМО (щоб не обдурити себе):
  НАВЧАННЯ = група A, 2020–2023. ПЕРЕВІРКА = 4 клітинки, яких пошук не бачив: A·P3 (2024–26), B·P1, B·P2, B·P3 (інші монети).
  1) Кожна ознака окремо: частка сильних рухів і $ на угоду.
  2) Перебір поєднань 1, 2 і 3 ознак «так/ні» на НАВЧАННІ (n ≥ 400); 20 найкращих за $ (ціль 5R) показуємо на ПЕРЕВІРЦІ.
  3) Модель (градієнтний бустинг) на всіх ознаках, навчена на НАВЧАННІ; найкращі 10% / 5% / 2% / 1% кандидатів за її оцінкою — на ПЕРЕВІРЦІ; які ознаки для неї найважливіші.
  «ЗНАХІДКА» = плюс у всіх 4 клітинках ПЕРЕВІРКИ при n ≥ 100 у кожній. Інакше — НЕ ПІДТВЕРДЖЕНО.
ДОПОВНЕННЯ (29.11.2026, після першого запуску; записано ДО другого). Перший запуск: модель давала +$8…10 на угоду на інших монетах у 2020–2023 і ≈ 0 у 2024–2026.
Власниця: «закономірність не зникла, а змінилась — знайди, як вона виглядає тепер». Режим report2 (ті самі рядки, нічого не перераховуємо):
  W) КРОК УПЕРЕД: для кожного року Y = 2022…2026 модель вчиться на монетах групи A за два ПОПЕРЕДНІ роки (Y−2, Y−1) і перевіряється на році Y — окремо на A і на B. Найкращі 5% і 2% за оцінкою.
     Якщо закономірність «змінюється, але є» — модель, навчена на свіжих роках, має давати плюс і в 2024, 2025, 2026. «ПРАЦЮЄ» = плюс у 2024, 2025 і 2026 в обох групах.
  X) ЩО ЗМІНИЛОСЬ: частка сильних рухів і $ по головних ознаках окремо для 2020–2023 і 2024–2026.
  Y) НОВИЙ ПОШУК ПОЄДНАНЬ лише на свіжому ринку: шукаємо на 2024 році (усі монети, n ≥ 300), показуємо на 2025 і 2026 окремо для A і B (4 клітинки, n ≥ 60). «ЗНАХІДКА» = плюс у всіх 4.
  Z) Те саме W, але окремо LONG і SHORT, і при комісії 0,04% (лімітний вхід) — для довідки.
Використання: turn_lab.py rows OUT.csv SYM,SYM,...   |   turn_lab.py report DIR_WITH_CSV S42"""
import io, os, sys, zipfile, urllib.request, urllib.error, time, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
ROOT = os.environ.get("TURN_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
FEE = 0.001; HOLD = 7200


def fetch(sym):
    def get(ym):
        url = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/1m/{sym}-1m-{ym}.zip"
        for a in range(5):
            try: raw = urllib.request.urlopen(url, timeout=120).read(); break
            except urllib.error.HTTPError as e:
                if e.code == 404: return None
                time.sleep(3 * (a + 1))
            except Exception: time.sleep(3 * (a + 1))
        else: return None
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, usecols=[0, 1, 2, 3, 4, 5, 8, 9], names=["t", "o", "h", "l", "c", "v", "n", "tb"], dtype=str)
        x = x[x.t.str.isdigit()].astype(float); x["t"] = np.where(x.t > 1e11, x.t // 1000, x.t)
        return x
    yms = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    with ThreadPoolExecutor(8) as ex: parts = [p for p in ex.map(get, yms) if p is not None]
    if not parts: return None
    return pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def agg(d, sec):
    g = d.groupby(d.t // sec * sec).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index()
    return g


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(n).mean().to_numpy()


def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).to_numpy()


def make_jit():
    from numba import njit

    @njit(cache=False)
    def cands(H, L, C, pm):
        out_k = []; out_i = []; k = -1; armed = False
        for i in range(60, len(C)):
            if L[i] < pm[i]: k = i; armed = True; continue
            if armed and k >= 0:
                if i - k > 12: armed = False
                elif C[i] > H[k]: out_k.append(k); out_i.append(i); armed = False
        return np.array(out_k), np.array(out_i)

    @njit(cache=False)
    def sim(h1, l1, c1, j0, e, sl, hold):
        risk = e - sl; mfe = 0.0; n = len(c1); j1 = min(n, j0 + hold)
        for j in range(j0, j1):
            if l1[j] <= sl: return mfe, 1.0, -1.0, float(j - j0)
            r = (h1[j] - e) / risk
            if r > mfe: mfe = r
        if j1 <= j0: return 0.0, 0.0, 0.0, 0.0
        return mfe, 0.0, (c1[j1 - 1] - e) / risk, float(j1 - j0)
    return cands, sim


def coin(sym, btc, cands, sim, ol):
    from zoneinfo import ZoneInfo
    d = fetch(sym)
    if d is None or len(d) < 400000: return []
    t1, o1, h1, l1, c1, v1, tb1 = (d[k].to_numpy(float) for k in ("t", "o", "h", "l", "c", "v", "tb"))
    g = agg(d, 300); t5, o5, h5, l5, c5, v5, tb5 = (g[k].to_numpy(float) for k in ("t", "o", "h", "l", "c", "v", "tb")); n = len(c5)
    gh = agg(d, 3600); aH = atr(gh.h.to_numpy(), gh.l.to_numpy(), gh.c.to_numpy()); ih = np.searchsorted(gh.t.to_numpy(), t5 - 3600, side="right") - 1; AH = np.where(ih >= 14, aH[np.maximum(ih, 0)], np.nan)
    gd = agg(d, 86400); aD = atr(gd.h.to_numpy(), gd.l.to_numpy(), gd.c.to_numpy()); idd = np.searchsorted(gd.t.to_numpy(), t5 - 86400, side="right") - 1; AD = np.where(idd >= 14, aD[np.maximum(idd, 0)], np.nan)
    days = [{"t": float(a), "h": float(b), "l": float(c_), "c": float(e)} for a, b, c_, e in zip(gd.t, gd.h, gd.l, gd.c)]
    pdl = np.where(idd >= 0, gd.l.to_numpy()[np.maximum(idd, 0)], np.nan); pdh = np.where(idd >= 0, gd.h.to_numpy()[np.maximum(idd, 0)], np.nan)
    A5 = atr(h5, l5, c5); vmed = pd.Series(v5).rolling(288).median().shift(1).to_numpy(); v12 = pd.Series(v5).rolling(12).sum(); v12m = v12.rolling(2016).mean().shift(1).to_numpy(); v12 = v12.to_numpy()
    tb12 = pd.Series(tb5).rolling(12).sum().to_numpy(); ma200 = pd.Series(c5).rolling(2400).mean().to_numpy(); ma50d = pd.Series(c5).rolling(14400).mean().to_numpy()
    v1med = pd.Series(v1).rolling(1440).median().shift(1).to_numpy(); v1max15 = pd.Series(v1).rolling(15).max().to_numpy()
    dt = pd.to_datetime(t5, unit="s", utc=True).tz_convert(ZoneInfo("Europe/Kyiv")); hourK = dt.hour.to_numpy(); wdK = dt.dayofweek.to_numpy(); year = pd.to_datetime(t5, unit="s").year.to_numpy()
    bi = np.searchsorted(btc["t"], t5, side="right") - 1; lvc = {}; rows = []
    for side in (1, -1):
        if side > 0: H, L, C, O = h5, l5, c5, o5; PD = pdl; H1_, L1_, C1_, O1_ = h1, l1, c1, o1
        else: H, L, C, O = -l5, -h5, -c5, -o5; PD = -pdh; H1_, L1_, C1_, O1_ = -l1, -h1, -c1, -o1
        pm = pd.Series(L).rolling(48).min().shift(1).to_numpy(); pm = np.where(pm == pm, pm, -np.inf)
        mins = {w: pd.Series(L).rolling(w).min().shift(1).to_numpy() for w in (288, 864, 2016, 8640)}
        R5, R15, R60 = rsi(C, 14), rsi(C, 42), rsi(C, 168)
        piv6 = (L == pd.Series(L).rolling(13, center=True).min().to_numpy()); piv36 = (L == pd.Series(L).rolling(73, center=True).min().to_numpy())
        red = np.zeros(n);
        for i in range(1, n): red[i] = red[i - 1] + 1 if C[i] < O[i] else 0
        buy = (tb5 / np.maximum(v5, 1e-12)) if side > 0 else (1 - tb5 / np.maximum(v5, 1e-12)); buy12 = (tb12 / np.maximum(v12, 1e-12)) if side > 0 else (1 - tb12 / np.maximum(v12, 1e-12))
        ks, is_ = cands(H, L, C, pm)
        for k, i in zip(ks, is_):
            k = int(k); i = int(i); ah = AH[i]; ad = AD[i]; a5 = A5[i]
            if k < 9000 or not (ah > 0 and ad > 0 and a5 > 0) or vmed[k] != vmed[k] or not vmed[k] > 0: continue
            e = C[i]; sl = L[k] - 0.1 * a5; rp = (e - sl) / abs(e)
            if not 0.0015 <= rp <= 0.03: continue
            j0 = int(np.searchsorted(t1, t5[i] + 300))
            if j0 + 1440 >= len(c1): continue
            mfe, stopped, exr, bars = sim(H1_, L1_, C1_, j0, e, sl, HOLD)
            ext = sum(1 for w in (288, 864, 2016, 8640) if L[k] < mins[w][k])
            ext = 0 if not L[k] < mins[288][k] else (1 if not L[k] < mins[864][k] else (2 if not L[k] < mins[2016][k] else (3 if not L[k] < mins[8640][k] else 4)))
            def div(R, a, b):
                seg = L[k - a:k - b]; p = k - a + int(np.argmin(seg)); return int(L[k] < L[p] and R[k] > R[p] + 3)
            pv = np.nonzero(piv6[k - 864:k - 12])[0] + k - 864; touch = int((abs(L[pv] - L[k]) <= 0.25 * ah).sum())
            pv2 = np.nonzero(piv36[k - 864:k - 36])[0] + k - 864; sw = 0
            if len(pv2):
                P = L[pv2]; m = (P > L[k]) & (P - L[k] <= ah) & (P < C[i]); sw = int(m.any())
            px = l5[k] if side > 0 else h5[k]; di = int(idd[i]) + 1
            if di not in lvc: lvc[di] = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3] if di >= 60 else []
            lvl = 0; lt = 0; pierce = 0
            for z in lvc[di]:
                if z["lo"] * 0.997 <= px <= z["hi"] * 1.003: lvl = 1; lt = max(lt, z["touch"])
                if (side > 0 and px < z["lo"] and c5[i] > z["lo"] and (z["lo"] - px) / px < 0.02) or (side < 0 and px > z["hi"] and c5[i] < z["hi"] and (px - z["hi"]) / px < 0.02): pierce = 1; lt = max(lt, z["touch"])
            step = 10 ** math.floor(math.log10(px)) / 2; rnd = int(abs(px - round(px / step) * step) / px < 0.0015)
            m0 = int(np.searchsorted(t1, t5[k])); m1 = min(len(c1), m0 + 5); mm = m0 + int(np.argmin(L1_[m0:m1])) if m1 > m0 else m0; rg = H1_[mm] - L1_[mm]
            b = int(bi[i]); bc = btc["c"]; b1 = side * (bc[b] - bc[b - 12]) / bc[b - 12] if b >= 48 else 0.0; b4 = side * (bc[b] - bc[b - 48]) / bc[b - 48] if b >= 48 else 0.0
            bl = int(btc["lo4" if side > 0 else "hi4"][max(0, b - 12):b + 1].any()) if b >= 48 else 0
            rows.append((sym, int(t5[i]), side, int(year[i]), rp, mfe, stopped, exr, bars, 2 * ad / (e - sl), ext, lvl, lt, pierce, int(L[k] < PD[k] and C[i] > PD[k]), sw, touch, div(R5, 60, 6), div(R15, 180, 18), div(R60, 720, 72),
                         v5[k] / vmed[k], v12[k] / v12m[k] if v12m[k] > 0 else np.nan, v1max15[min(j0, len(v1) - 1) - 1] / v1med[mm] if v1med[mm] > 0 else np.nan, buy[k], buy[i], buy12[k],
                         (min(O[k], C[k]) - L[k]) / max(H[k] - L[k], 1e-12), (min(O1_[mm], C1_[mm]) - L1_[mm]) / rg if rg > 0 else 0.0,
                         (C[k - 12] - L[k]) / ah, (C[k - 48] - L[k]) / ah, (C[k - 288] - L[k]) / ah, red[k], (ma200[k] - L[k]) / ah, int(C[i] > ma50d[i]) if ma50d[i] == ma50d[i] else -1,
                         i - k, (C[i] - O[i]) / a5, v5[i] / vmed[k], b1, b4, bl, int(hourK[i]), int(wdK[i]), rnd, R5[k], R60[k]))
    return rows


COLS = ["sym", "t", "side", "year", "rp", "mfe", "stopped", "exr", "bars", "bigR", "ext", "lvl", "lvl_touch", "pierce", "sweep_pd", "sweep_sw", "touch", "div5", "div15", "div60", "vol", "vol1h", "vol_m1", "buy_low", "buy_rec", "buy_1h",
        "wick", "wick_m1", "drop1h", "drop4h", "drop24h", "red", "hot", "trend", "rec_bars", "rec_body", "rec_vol", "btc1h", "btc4h", "btc_ext", "hour", "wd", "round", "rsi5", "rsi60"]

if sys.argv[1] == "rows":
    import office_day_levels as ol
    cands, sim = make_jit(); out = sys.argv[2]; syms = sys.argv[3].split(",")
    b = fetch("BTCUSDT"); gb = agg(b, 300); bl = gb.l.to_numpy(); bh = gb.h.to_numpy()
    btc = {"t": gb.t.to_numpy(), "c": gb.c.to_numpy(), "lo4": bl < pd.Series(bl).rolling(48).min().shift(1).to_numpy(), "hi4": bh > pd.Series(bh).rolling(48).max().shift(1).to_numpy()}; del b
    first = True
    for s in syms:
        t0 = time.time()
        try: r = coin(s, btc, cands, sim, ol)
        except Exception as ex: print(s, "ERR", repr(ex)[:200], flush=True); continue
        x = pd.DataFrame(r, columns=COLS)
        for c_ in x.columns[4:]: x[c_] = pd.to_numeric(x[c_]).round(4)
        x.to_csv(out, mode="w" if first else "a", header=first, index=False); first = False
        print(s, len(x), f"{time.time() - t0:.0f}s", flush=True)
    sys.exit(0)

# ---------------- report ----------------
DIR, S42 = sys.argv[2], set(sys.argv[3].split(","))
R2 = sys.argv[1] == "report2"
X = pd.concat([pd.read_csv(f"{DIR}/{f}") for f in sorted(os.listdir(DIR)) if f.endswith(".csv") or f.endswith(".csv.gz")], ignore_index=True)
X["g"] = np.where(X.sym.isin(S42), "A", "B"); X["P"] = np.where(X.year <= 2021, "P1", np.where(X.year <= 2023, "P2", "P3"))
for K in (3, 5, 10): X[f"u{K}"] = 10 * (np.where(X.mfe >= K, K, np.where(X.stopped > 0, -1.0, X.exr)) - FEE / X.rp)
X["big"] = (X.mfe >= X.bigR).astype(int); X["ubig"] = 10 * (np.where(X.big > 0, X.bigR, np.where(X.stopped > 0, -1.0, X.exr)) - FEE / X.rp)
TR = (X.g == "A") & (X.year <= 2023); HO = [("A", "P3"), ("B", "P1"), ("B", "P2"), ("B", "P3")]
months = (X.t.max() - X.t.min()) / 86400 / 30.4
print(f"ТОЧКА РОЗВОРОТУ НА ХВИЛИНКАХ: кандидатів {len(X)}, монет {X.sym.nunique()}, {len(X)/months:.0f} на місяць. Ризик $10, комісія 0,10%.")
print(f"УСІ: сильний рух (≥ 2 денних ATR до стопа) {100*X.big.mean():.1f}% · стоп {100*X.stopped.mean():.0f}% · середній стоп {100*X.rp.mean():.2f}% ціни · $ на угоду: 3R {X.u3.mean():+.2f} · 5R {X.u5.mean():+.2f} · 10R {X.u10.mean():+.2f} · «до сильного руху» {X.ubig.mean():+.2f}")
print(f"  досягли: 1R {100*(X.mfe>=1).mean():.0f}% · 2R {100*(X.mfe>=2).mean():.0f}% · 3R {100*(X.mfe>=3).mean():.0f}% · 5R {100*(X.mfe>=5).mean():.0f}% · 10R {100*(X.mfe>=10).mean():.1f}% · 20R {100*(X.mfe>=20).mean():.1f}%   LONG 5R {X[X.side>0].u5.mean():+.2f} · SHORT 5R {X[X.side<0].u5.mean():+.2f}")


def line(nm, x):
    cs = []; ok = True
    for g, p in HO:
        z = x[(x.g == g) & (x.P == p)].u5
        if len(z) < 100: cs.append(f"— ({len(z)})"); ok = False
        else: cs.append(f"{z.mean():+.2f} ({len(z)})"); ok &= z.mean() > 0
    tr = x[TR.loc[x.index]]; ho = x[~TR.loc[x.index] & ~((x.g == "A") & (x.year <= 2023))]
    return f"  {nm:58s} n={len(x):7d} сильних {100*x.big.mean():5.1f}% | навчання 5R {tr.u5.mean() if len(tr) else float('nan'):+.2f} | ПЕРЕВІРКА A·P3 | B·P1 | B·P2 | B·P3: " + " | ".join(cs) + f" | 3R {x.u3.mean():+.2f} 10R {x.u10.mean():+.2f}" + ("   <<< ЗНАХІДКА" if ok else ""), ok


BK = {"ext": ([-1, 0, 1, 2, 3, 4], ["лише 4 год", "доба", "3 доби", "7 діб", "30 діб"]), "touch": ([-1, 0, 1, 2, 99], ["перше торкання", "друге", "третє", "4+"]), "vol": ([0, 1.5, 3, 6, 1e9], ["<1,5×", "1,5–3×", "3–6×", "6×+"]),
      "vol1h": ([0, 1, 2, 4, 1e9], ["<1×", "1–2×", "2–4×", "4×+"]), "vol_m1": ([0, 5, 15, 40, 1e9], ["<5×", "5–15×", "15–40×", "40×+"]), "buy_low": ([0, .35, .45, .55, 1.01], ["<35%", "35–45%", "45–55%", "55%+"]),
      "buy_rec": ([0, .5, .6, .7, 1.01], ["<50%", "50–60%", "60–70%", "70%+"]), "buy_1h": ([0, .44, .48, .52, 1.01], ["<44%", "44–48%", "48–52%", "52%+"]), "wick": ([-1, .2, .5, .7, 1.01], ["<20%", "20–50%", "50–70%", "70%+"]),
      "wick_m1": ([-1, .2, .5, .7, 1.01], ["<20%", "20–50%", "50–70%", "70%+"]), "drop1h": ([-99, 1, 2, 4, 999], ["<1 ATR", "1–2", "2–4", "4+"]), "drop4h": ([-99, 1.5, 3, 6, 999], ["<1,5 ATR", "1,5–3", "3–6", "6+"]),
      "drop24h": ([-999, 0, 4, 8, 999], ["росла", "0–4 ATR", "4–8", "8+"]), "red": ([-1, 1, 3, 5, 999], ["0–1", "2–3", "4–5", "6+"]), "hot": ([-999, 0, 4, 8, 999], ["вище середньої", "0–4 ATR нижче", "4–8", "8+ (перепродано)"]),
      "rec_bars": ([0, 1, 3, 6, 99], ["наступна свічка", "2–3", "4–6", "7–12"]), "rec_body": ([-99, .5, 1, 2, 999], ["<0,5 ATR", "0,5–1", "1–2", "2+"]), "rec_vol": ([0, 1, 2, 4, 1e9], ["<1×", "1–2×", "2–4×", "4×+"]),
      "btc1h": ([-9, -.005, 0, .005, 9], ["BTC проти >0,5%", "проти", "за", "BTC за >0,5%"]), "btc4h": ([-9, -.01, 0, .01, 9], ["BTC проти >1%", "проти", "за", "BTC за >1%"]), "rp": ([0, .003, .006, .012, 1], ["стоп <0,3%", "0,3–0,6%", "0,6–1,2%", "1,2%+"]),
      "rsi5": ([-1, 20, 30, 40, 101], ["<20", "20–30", "30–40", "40+"]), "rsi60": ([-1, 35, 45, 55, 101], ["<35", "35–45", "45–55", "55+"]), "lvl_touch": ([-1, 0, 29, 99999], ["не на рівні", "рівень <30 днів", "рівень 30+ днів"])}
YN = ["lvl", "pierce", "sweep_pd", "sweep_sw", "div5", "div15", "div60", "trend", "btc_ext", "round"]
print("\n=== 1) КОЖНА ОЗНАКА ОКРЕМО ===")
for f, (edges, names) in BK.items():
    print(f"-- {f}")
    cut = pd.cut(X[f], edges, labels=names)
    for nm in names:
        x = X[cut == nm]
        if len(x) >= 400: print(line(nm, x)[0])
for f in YN:
    print(f"-- {f}")
    for v, nm in ((1, "так"), (0, "ні")):
        x = X[X[f] == v]
        if len(x) >= 400: print(line(nm, x)[0])
print("-- година за Києвом")
for a, b in ((0, 4), (4, 8), (8, 12), (12, 16), (16, 20), (20, 24)): print(line(f"{a:02d}–{b:02d}", X[(X.hour >= a) & (X.hour < b)])[0])
print("-- день тижня")
for w, nm in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]): print(line(nm, X[X.wd == w])[0])
print("-- напрям")
print(line("LONG (розворот угору)", X[X.side > 0])[0]); print(line("SHORT (розворот униз)", X[X.side < 0])[0])

print("\n=== 2) ПОЄДНАННЯ ОЗНАК: пошук на НАВЧАННІ (A, 2020–2023), показ на ПЕРЕВІРЦІ ===")
F = {"точка — мінімум 3+ діб": X.ext >= 2, "мінімум 7+ діб": X.ext >= 3, "лише 4-годинний мінімум": X.ext == 0, "на денному рівні": X.lvl == 1, "рівень 30+ днів": X.lvl_touch >= 30, "прокол рівня і назад": X.pierce == 1,
     "зняли мінімум учорашнього дня": X.sweep_pd == 1, "зняли локальний мінімум": X.sweep_sw == 1, "2+ торкання": X.touch >= 1, "3+ торкання": X.touch >= 2, "перше торкання": X.touch == 0,
     "дивергенція M5": X.div5 == 1, "дивергенція M15": X.div15 == 1, "дивергенція H1": X.div60 == 1, "об'єм свічки 3×+": X.vol >= 3, "об'єм свічки 6×+": X.vol >= 6, "об'єм години 2×+": X.vol1h >= 2, "хвилинка 15×+": X.vol_m1 >= 15,
     "у мінімумі продавали (<40% покупок)": X.buy_low < .4, "повернення покупками 60%+": X.buy_rec >= .6, "годину тиснули продажі (<46%)": X.buy_1h < .46, "хвіст 50%+": X.wick >= .5, "хвіст хвилинки 50%+": X.wick_m1 >= .5,
     "падіння 2+ ATR за годину": X.drop1h >= 2, "падіння 3+ ATR за 4 год": X.drop4h >= 3, "падіння 6+ ATR за добу": X.drop24h >= 6, "повільний підхід (<1 ATR за год)": X.drop1h < 1, "перепродано 6+ ATR": X.hot >= 6,
     "за трендом 50 діб": X.trend == 1, "проти тренду 50 діб": X.trend == 0, "повернення наступною свічкою": X.rec_bars == 1, "сильна свічка повернення (1+ ATR)": X.rec_body >= 1, "об'єм повернення 2×+": X.rec_vol >= 2,
     "BTC теж розвертається": X.btc_ext == 1, "BTC за нас за 4 год": X.btc4h > 0, "BTC проти нас >1% за 4 год": X.btc4h < -.01, "вечір 16–24 Київ": X.hour >= 16, "Ср–Пт": X.wd.isin([2, 3, 4]), "кругла ціна": X["round"] == 1,
     "RSI M5 < 25": X.rsi5 < 25, "RSI H1 < 35": X.rsi60 < 35, "стоп < 0,4%": X.rp < .004, "стоп ≥ 0,8%": X.rp >= .008, "LONG": X.side > 0, "SHORT": X.side < 0}
names = list(F); M = np.column_stack([F[k].to_numpy(bool) for k in names]); tr = TR.to_numpy(); u5 = X.u5.to_numpy(); res = []
import itertools
Mt = M[tr]; ut = u5[tr]
for r in (1, 2, 3):
    for cmb in itertools.combinations(range(len(names)), r):
        m = Mt[:, cmb[0]]
        for j in cmb[1:]: m = m & Mt[:, j]
        nn = int(m.sum())
        if nn >= 400: res.append((float(ut[m].mean()), nn, cmb))
res.sort(reverse=True); print(f"  перебрано поєднань із n ≥ 400 на навчанні: {len(res)}; у плюсі на навчанні: {sum(1 for a in res if a[0] > 0)}")
found = 0
for mu, nn, cmb in res[:20]:
    m = M[:, cmb[0]].copy()
    for j in cmb[1:]: m &= M[:, j]
    s, ok = line(" + ".join(names[j] for j in cmb), X[m]); found += ok; print(s)
print(f"  ЗНАХІДОК серед 20 найкращих: {found}")
print("  контроль чесності — 20 поєднань із середини списку (мають бути близько нуля чи в мінусі):")
mid = len(res) // 2; print("   " + " · ".join(f"{u5[np.logical_and.reduce([M[:, j] for j in c]) & ~tr].mean():+.2f}" for _, _, c in res[mid:mid + 20]))

if sys.argv[1] == "report2":
    from sklearn.ensemble import HistGradientBoostingRegressor
    FE = [c for c in COLS[9:] if c != "bigR"] + ["side", "rp"]; X["u5m"] = X.u5 + 10 * (FEE - 0.0004) / X.rp
    print("\n=== W) КРОК УПЕРЕД: модель вчиться на двох попередніх роках (група A), перевірка на наступному році ===")
    keep = []
    for Y in range(2022, 2027):
        trn = X[(X.g == "A") & (X.year >= Y - 2) & (X.year < Y)]; tst = X[X.year == Y].copy()
        if len(trn) < int(os.environ.get("TURN_MIN", 50000)) or len(tst) < int(os.environ.get("TURN_MIN", 50000)) // 5: continue
        m = HistGradientBoostingRegressor(max_depth=5, learning_rate=0.05, max_iter=300, min_samples_leaf=800, l2_regularization=5.0, random_state=7).fit(trn[FE], trn.u5.clip(-15, 120))
        pt = m.predict(trn[FE]); tst["pred"] = m.predict(tst[FE]); tst["q98"] = tst.pred >= np.quantile(pt, .98); tst["q95"] = tst.pred >= np.quantile(pt, .95); keep.append(tst)
        for q in ("q95", "q98"):
            x = tst[tst[q]]; print(f"  {Y} · найкращі {'5%' if q == 'q95' else '2%'}: " + " · ".join(f"{g}: {z.u5.mean():+.2f} $/угоду (n={len(z)}, сильних {100*z.big.mean():.1f}%, LONG {z[z.side>0].u5.mean():+.2f} / SHORT {z[z.side<0].u5.mean():+.2f}, при комісії 0,04%: {z.u5m.mean():+.2f})" for g, z in x.groupby("g")) + f" · усі кандидати року: {tst.u5.mean():+.2f}")
    K = pd.concat(keep)
    for q in ("q95", "q98"):
        ok = all(len(K[K[q] & (K.year == y) & (K.g == g)]) >= 100 and K[K[q] & (K.year == y) & (K.g == g)].u5.mean() > 0 for y in (2024, 2025, 2026) for g in "AB")
        print(f"  підсумок {'5%' if q == 'q95' else '2%'}: " + ("ПРАЦЮЄ (плюс у 2024, 2025, 2026 в обох групах)" if ok else "НЕ ПІДТВЕРДЖЕНО"))
    print("\n=== X) ЩО ЗМІНИЛОСЬ: 2020–2023 проти 2024–2026 (сильних % · $ ціль 5R) ===")
    OLD = X[X.year <= 2023]; NEW = X[X.year >= 2024]
    print(f"  усі: {100*OLD.big.mean():.1f}% · {OLD.u5.mean():+.2f}  →  {100*NEW.big.mean():.1f}% · {NEW.u5.mean():+.2f}; середній стоп {100*OLD.rp.mean():.2f}% → {100*NEW.rp.mean():.2f}%; досягли 5R {100*(OLD.mfe>=5).mean():.1f}% → {100*(NEW.mfe>=5).mean():.1f}%")
    for nm, fo in F.items():
        a = OLD[fo.loc[OLD.index]]; b = NEW[fo.loc[NEW.index]]
        if len(a) >= 400 and len(b) >= 400: print(f"  {nm:40s} {100*a.big.mean():5.1f}% · {a.u5.mean():+.2f} (n={len(a)})  →  {100*b.big.mean():5.1f}% · {b.u5.mean():+.2f} (n={len(b)})   зміна $ {b.u5.mean()-a.u5.mean():+.2f}")
    print("\n=== Y) НОВИЙ ПОШУК ПОЄДНАНЬ на 2024 році (усі монети), показ на 2025 і 2026 ===")
    tr4 = (X.year == 2024).to_numpy(); M4 = M[tr4]; u4 = u5[tr4]; res = []
    for r in (1, 2, 3):
        for cmb in itertools.combinations(range(len(names)), r):
            m = M4[:, cmb[0]]
            for j in cmb[1:]: m = m & M4[:, j]
            nn = int(m.sum())
            if nn >= 300: res.append((float(u4[m].mean()), nn, cmb))
    res.sort(reverse=True); print(f"  перебрано {len(res)}; у плюсі на 2024: {sum(1 for a in res if a[0] > 0)}"); found = 0; CE = [("A", 2025), ("B", 2025), ("A", 2026), ("B", 2026)]
    for mu, nn, cmb in res[:25]:
        m = M[:, cmb[0]].copy()
        for j in cmb[1:]: m &= M[:, j]
        x = X[m]; cs = []; ok = True
        for g, y in CE:
            z = x[(x.g == g) & (x.year == y)].u5
            if len(z) < 60: cs.append(f"— ({len(z)})"); ok = False
            else: cs.append(f"{z.mean():+.2f} ({len(z)})"); ok &= z.mean() > 0
        found += ok; print(f"  {' + '.join(names[j] for j in cmb):76s} 2024: {mu:+.2f} (n={nn}) | A·2025 | B·2025 | A·2026 | B·2026: " + " | ".join(cs) + ("   <<< ЗНАХІДКА" if ok else ""))
    print(f"  ЗНАХІДОК серед 25 найкращих: {found}")
    mid = len(res) // 2; print("  контроль (25 із середини списку, 2025–2026): " + " · ".join(f"{u5[np.logical_and.reduce([M[:, j] for j in c]) & (X.year >= 2025).to_numpy()].mean():+.2f}" for _, _, c in res[mid:mid + 25]))
    sys.exit(0)

print("\n=== 3) МОДЕЛЬ на всіх ознаках (навчена на A, 2020–2023) ===")
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
FE = [c for c in COLS[9:] if c != "bigR"] + ["side", "rp"]; XT = X[TR]
for tgt in ("u5", "u10"):
    m = HistGradientBoostingRegressor(max_depth=5, learning_rate=0.05, max_iter=300, min_samples_leaf=800, l2_regularization=5.0, random_state=7).fit(XT[FE], XT[tgt].clip(-15, 120))
    X["pred"] = m.predict(X[FE]); pt = X.pred[TR]
    print(f"-- модель на ціль {tgt}")
    for q in (0.90, 0.95, 0.98, 0.99):
        thr = float(np.quantile(pt, q)); x = X[X.pred >= thr]; s, ok = line(f"найкращі {100*(1-q):.0f}% за оцінкою моделі", x); ho = x[~TR.loc[x.index]]
        print(s); print(f"      на ПЕРЕВІРЦІ: n={len(ho)}, {len(ho)/months:.0f} угод/міс на 72 монетах, {tgt} {ho[tgt].mean():+.2f} $/угоду, 3R {ho.u3.mean():+.2f}, стопів {100*ho.stopped.mean():.0f}%, сильних {100*ho.big.mean():.1f}%; по роках: " + " · ".join(f"{y}: {z[tgt].mean():+.2f} ({len(z)})" for y, z in ho.groupby("year")))
    if tgt == "u5":
        ho = X[~TR].sample(min(300000, int((~TR).sum())), random_state=1); pi = permutation_importance(m, ho[FE], ho[tgt].clip(-15, 120), n_repeats=3, random_state=1, scoring="neg_mean_squared_error")
        print("  найважливіші ознаки для моделі: " + " · ".join(f"{FE[j]} {pi.importances_mean[j]:.3f}" for j in np.argsort(-pi.importances_mean)[:12]))

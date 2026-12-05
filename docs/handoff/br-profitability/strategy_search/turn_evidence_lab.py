"""READ-ONLY. ПЕРЕВІРЕНІ ІДЕЇ З МЕРЕЖІ ПРО РОЗВОРОТ ТРЕНДУ І ПРОСАДКИ — НА НАШІЙ ІСТОРІЇ СВІНГ (05.12.2026, власниця: «шукай перевірені правила в мережі — дослідження, хедж-фонди;
за якими умовами міняється тренд; чому системі треба так багато помилок, щоб зрозуміти розворот; яка повторювана помилка дає просадку»). Записано ДО запуску. Усе — ЗОВНІШНЄ, числа — ГІПОТЕЗА.
ДЖЕРЕЛА: E1 «Momentum Turning Points» (Garg, Goulding, Harvey, Mazzoleni; Research Affiliates / AEA 2021): повільний і швидкий імпульс — стани «бик», «ведмідь», «корекція»
  (повільний за, швидкий проти), «відскок» (повільний проти, швидкий за); E2 ширина ринку (Zweig breadth thrust; частка монет вище середньої — CryptoQuant, QuantHedge);
  E3 «volatility-managed portfolios» (Moreira & Muir, 2017): менший ризик у неспокійні періоди; керування за кривою капіталу (практики CTA); E4 «пила» (whipsaw) у боковику —
  головна причина просадок трендових систем (Newfound Research; arXiv 2507.15876).
ДАНІ: swmfe_trades.csv (СВІНГ, 42 монети, 2022-02…2026-11; $ = 10 × r − гірше виконання, як bot_sim); денні свічки Binance 42 монет з 2020-09.
E1. Для кожної угоди на день входу по її монеті: повільний = зміна за 200 днів, швидкий = за 20 днів (у бік угоди): «обидва за», «корекція», «відскок», «обидва проти».
E2. Частка 42 монет вище MA50 на день входу: < 30% / 30–70% / > 70% — для LONG і SHORT. Імпульс ширини: частка була < 40% і за ≤ 10 днів стала > 61,5% → зміна BTC за 30 днів
    проти звичайної; LONG СВІНГ протягом 30 днів після імпульсу.
E3. Розмір ризику (сума за всі угоди, найбільше падіння за закритими угодами, найгірший місяць; по роках):
    S0 $10 завжди · S1 $10 × (медіана ÷ поточна мінливість BTC за 30 днів), у межах 0,5…1,5 · S2 $5, якщо результат СВІНГ за останні 30 днів (закриті угоди) < 0, інакше $10 ·
    S3 $5, якщо BTC 30 днів іде боком (|зміна| < 8% або прямота < 0,15), інакше $10.
    «КРАЩЕ» = відношення прибуток / найбільше падіння вище за S0 і прибуток не менше 70% від S0.
E4. Повторювана помилка: $ на угоду за типом входу (пробій 20-барного максимуму / RSI2 / Боллінджер) × станом BTC за 30 днів до входу (тренд / боковик); по роках.
«ВАРТО ВРАХОВУВАТИ» (E1, E2, E4) = гірше за решту в кожному році з n ≥ 50 і t ≤ −2.
ДОПОВНЕННЯ ДО ЗАПУСКУ (після прогону на випадкових цінах, де t і «щороку» проходили випадково, бо угоди одного дня — фактично одна ставка, а стан ринку триває тижнями):
  замість t — ЧЕСНА ПЕРЕВІРКА ЗСУВОМ: той самий стан, але взятий на 90…(весь період − 90) днів раніше/пізніше (по колу), усі можливі зсуви; p = частка зсувів, де різниця
  не гірша (не краща) за справжню. «ВАРТО ВРАХОВУВАТИ» / «КРАЩЕ ЩОРОКУ» = щороку (n ≥ 50) і p ≤ 0,05 ÷ 45 (поправка на ≈45 перевірок: на випадкових цінах одна з ≈40 проходила випадково). Додано E5: ADX(14) доби < 20 (з range_flip_lab частини C) — тією ж перевіркою.
Використання: turn_evidence_lab.py SW_TRADES"""
import io, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); SYMS = sorted(SW.sym.unique()); pr = lambda *a: print(*a, flush=True)
SW["u"] = 10 * (SW.r - (0.0005 + np.where(SW.why == "SL", 0.0005, 0.0)) / SW.risk_pct); SW["t_in"] = SW.ts + 14400; SW["t_out"] = SW.t_in + SW.hold * 14400
SW["d"] = (SW.t_in // 86400).astype(int) - 1; SW["do"] = (SW.t_out // 86400).astype(int)


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{ym}.zip"); out = []
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1d-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 86400000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = []
for s in SYMS:
    d = dt.date(2020, 1, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
P = {}
if __import__("os").environ.get("RF_FAKE"):
    rg = np.random.default_rng(int(__import__("os").environ.get("RF_FAKE"))); jobs = []
    for s_ in SYMS:
        c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.03, 2550))); P[s_] = list(zip(range(18262, 18262 + 2550), c_ * 1.02, c_ * 0.98, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): P.setdefault(s, []).extend(r)
CL = pd.DataFrame({s: pd.Series({a: c for a, h, l, c in v}) for s, v in P.items() if v}).sort_index()
HI = pd.DataFrame({s: pd.Series({a: h for a, h, l, c in v}) for s, v in P.items() if v}).reindex(CL.index); LO = pd.DataFrame({s: pd.Series({a: l for a, h, l, c in v}) for s, v in P.items() if v}).reindex(CL.index)
D0 = int(CL.index.min()); NDAY = int(CL.index.max()) - D0 + 1; CL = CL.reindex(range(D0, D0 + NDAY)); HI = HI.reindex(CL.index); LO = LO.reindex(CL.index)
SI = {s: i for i, s in enumerate(CL.columns)}; SW = SW[SW.sym.isin(SI)].reset_index(drop=True)
TSI = SW.sym.map(SI).to_numpy(); TDI = (SW.d.to_numpy() - D0); OFFS = np.arange(90, NDAY - 90); KTEST = 45; PMAX = 0.05 / KTEST   # усі можливі зсуви; поправка на кількість перевірок (≈45)
def look(M, off):   # M: масив (днів, монет) або (днів,) — значення для угод зі зсувом off днів по колу
    k = (TDI + off) % NDAY
    return M[k, TSI] if M.ndim == 2 else M[k]
pr(f"денні ціни: {CL.shape[1]} монет, {CL.shape[0]} днів")


def cmp(lab, fn):
    """fn(off) → булева маска по SW (стан, узятий зі зсувом off днів)."""
    m = np.asarray(fn(0), bool); a, b = SW[m], SW[~m]
    if len(a) < 100: pr(f"  {lab:60s} n={len(a)} — замало"); return
    obs = a.u.mean() - b.u.mean(); ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 50]; by = [a[a.y == y].u.mean() - b[b.y == y].u.mean() for y in ys]
    sh = []
    for o in OFFS:
        mm = np.asarray(fn(int(o)), bool)
        if 30 <= mm.sum() <= len(mm) - 30: sh.append(SW.u[mm].mean() - SW.u[~mm].mean())
    sh = np.array(sh)
    if __import__("os").environ.get("RF_DBG") and "RSI2 · BTC проти угоди · SHORT" in lab: pr("DBG", np.percentile(sh, [0, 5, 50, 95, 100]).round(2), len(sh), obs, m.sum())
    p_bad = (sh <= obs).mean() if len(sh) else 1; p_good = (sh >= obs).mean() if len(sh) else 1
    bad = len(ys) >= 4 and p_bad <= PMAX and all(x < 0 for x in by); good = len(ys) >= 4 and p_good <= PMAX and all(x > 0 for x in by)
    pr(f"  {lab:60s} n={len(a):5d} · ${a.u.mean():+.2f} проти решти ${b.u.mean():+.2f} · чесна перевірка: випадково так само або сильніше {100*min(p_bad, p_good):.1f}% · різниця по роках "
       + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + ("   <<< ВАРТО ВРАХОВУВАТИ (гірше)" if bad else ("   <<< КРАЩЕ ЩОРОКУ" if good else "")))


# E1
CA = CL.to_numpy(float); R200 = CA / np.roll(CA, 200, axis=0) - 1; R20 = CA / np.roll(CA, 20, axis=0) - 1; R200[:200] = np.nan; R20[:20] = np.nan; SD = SW.side.to_numpy()
pr("\nE1. ПОВІЛЬНИЙ (200 днів) І ШВИДКИЙ (20 днів) ІМПУЛЬС МОНЕТИ У БІК УГОДИ (Research Affiliates «Momentum Turning Points»)")
for lab, f in (("обидва за угоду", lambda sl, fs: (sl > 0) & (fs > 0)), ("корекція: повільний за, швидкий проти", lambda sl, fs: (sl > 0) & (fs < 0)),
               ("відскок: повільний проти, швидкий за", lambda sl, fs: (sl < 0) & (fs > 0)), ("обидва проти угоди", lambda sl, fs: (sl < 0) & (fs < 0))):
    for sd, sn in ((1, "LONG"), (-1, "SHORT")): cmp(f"{lab} · {sn}", lambda o, f=f, sd=sd: f(SD * look(R200, o), SD * look(R20, o)) & (SD == sd))
# E2
MA = CL.rolling(50).mean(); BR = (CL > MA).sum(axis=1) / CL.notna().sum(axis=1).clip(lower=1); BR[CL.notna().sum(axis=1) < 20] = np.nan; BRA = BR.to_numpy(float)
pr("\nE2. ШИРИНА РИНКУ: частка 42 монет вище своєї MA50 на день входу")
for lo, hi, nm in ((0, 0.3, "< 30% (майже все падає)"), (0.3, 0.7, "30–70%"), (0.7, 1.01, "> 70% (майже все росте)")):
    for sd, sn in ((1, "LONG"), (-1, "SHORT")): cmp(f"ширина {nm} · {sn}", lambda o, lo=lo, hi=hi, sd=sd: (look(BRA, o) >= lo) & (look(BRA, o) < hi) & (SD == sd))
BR = BR.dropna()
b = BR.to_numpy(); idx = BR.index.to_numpy(); th = []; last = -999
for i in range(10, len(b)):
    if b[i] > 0.615 and b[i - 10:i].min() < 0.40 and i - last > 30: th.append(idx[i]); last = i
btc = CL["BTCUSDT"]; f30 = (btc.shift(-30) / btc - 1)
pr(f"  імпульс ширини (з < 40% до > 61,5% за ≤ 10 днів): {len(th)} разів · BTC через 30 днів {100*np.nanmean([f30.get(d, np.nan) for d in th]):+.1f}% (звичайно {100*f30.mean():+.1f}%), "
   f"у плюсі {100*np.nanmean([f30.get(d, np.nan) > 0 for d in th]):.0f}% (звичайно {100*(f30.dropna() > 0).mean():.0f}%) · дати: " + ", ".join(pd.Timestamp(d * 86400, unit='s').strftime('%d.%m.%y') for d in th))
TH = np.zeros(NDAY, bool)
for d in th: TH[max(0, d - D0 + 1):d - D0 + 31] = True
cmp("LONG протягом 30 днів після імпульсу ширини", lambda o: look(TH, o) & (SD == 1))
# E3
bv = np.log(btc).diff().rolling(30).std(); med = bv.median(); SW["bv"] = SW.d.map(bv)
ch30 = btc / btc.shift(30) - 1; er30 = (np.log(btc) - np.log(btc.shift(30))).abs() / np.log(btc).diff().abs().rolling(30).sum()
SW["side_reg"] = SW.d.map(lambda d: (abs(ch30.get(d, np.nan)) < 0.08) or (er30.get(d, np.nan) < 0.15))
SW["trend30"] = SW.d.map(lambda d: np.sign(ch30.get(d, 0)))
S = SW.sort_values("t_in").reset_index(drop=True); closed = S.sort_values("t_out")[["t_out", "u"]].to_numpy()
def recent(t):
    k = np.searchsorted(closed[:, 0], t); j = np.searchsorted(closed[:, 0], t - 30 * 86400); return closed[j:k, 1].sum()
S["eq30"] = [recent(t) for t in S.t_in]
sizes = {"S0 $10 завжди": np.ones(len(S)), "S1 менше ризику, коли BTC неспокійний": np.clip(med / S.bv.fillna(med), 0.5, 1.5).to_numpy(),
         "S2 $5, коли СВІНГ за 30 днів у мінусі": np.where(S.eq30 < 0, 0.5, 1.0), "S3 $5, коли BTC 30 днів іде боком": np.where(S.side_reg, 0.5, 1.0)}
pr("\nE3. РОЗМІР РИЗИКУ: усього $ · найбільше падіння · прибуток / падіння · найгірший місяць · по роках")
base = None
for nm, k in sizes.items():
    u = S.u * k; day = u.groupby(S.do).sum().sort_index(); eq = day.cumsum(); dd = (eq - eq.cummax()).min(); mo = u.groupby(pd.to_datetime(S.t_out, unit="s").dt.to_period("M")).sum()
    ratio = u.sum() / abs(dd); base = (u.sum(), ratio) if base is None else base
    better = nm != "S0 $10 завжди" and ratio > base[1] and u.sum() >= 0.7 * base[0]
    pr(f"  {nm:42s} ${u.sum():+7.0f} · −${abs(dd):.0f} · {ratio:.1f} · найгірший місяць ${mo.min():+.0f} · по роках " + " ".join(f"{y}:{v:+.0f}" for y, v in u.groupby(S.y).sum().items()) + ("   <<< КРАЩЕ" if better else ""))
# E4
BA = CL["BTCUSDT"].to_numpy(float); c30 = BA / np.roll(BA, 30) - 1; lr = np.r_[np.nan, np.abs(np.diff(np.log(BA)))]; e30 = np.abs(np.log(BA) - np.log(np.roll(BA, 30))) / pd.Series(lr).rolling(30).sum().to_numpy()
c30[:30] = np.nan; SIDE = (np.abs(c30) < 0.08) | (e30 < 0.15); TR = np.sign(np.nan_to_num(c30)); SIG = SW.sig.to_numpy()
pr("\nE4. ТИП ВХОДУ × СТАН BTC ЗА 30 ДНІВ (боковик / тренд у бік угоди / тренд проти угоди)")
def st_mask(o, st):
    sr = look(SIDE, o); tr = look(TR, o) * SD
    return sr if st == "боковик" else ((~sr) & (tr > 0) if st == "BTC за угоду" else (~sr) & (tr < 0))
for sig, sn in (("donchian", "пробій 20-барного максимуму/мінімуму"), ("rsi2", "відкат RSI2"), ("boll", "відкат Боллінджер")):
    for st in ("боковик", "BTC за угоду", "BTC проти угоди"):
        for sd, sdn in ((1, "LONG"), (-1, "SHORT")): cmp(f"{sn} · {st} · {sdn}", lambda o, sig=sig, st=st, sd=sd: (SIG == sig) & st_mask(o, st) & (SD == sd))
for st in ("боковик", "BTC за угоду", "BTC проти угоди"):
    for sd, sdn in ((1, "LONG"), (-1, "SHORT")): cmp(f"усі входи · {st} · {sdn}", lambda o, st=st, sd=sd: st_mask(o, st) & (SD == sd))
# E5
HA, LA = HI.to_numpy(float), LO.to_numpy(float)
def adx_all(h, l, c, n=14):
    out = np.full_like(c, np.nan)
    for j in range(c.shape[1]):
        hh, ll, cc = h[:, j], l[:, j], c[:, j]; ok = ~np.isnan(cc)
        if ok.sum() < 60: continue
        hh, ll, cc = (pd.Series(x).ffill().to_numpy(copy=True) for x in (hh, ll, cc))
        up = np.r_[0, np.diff(hh)]; dn = np.r_[0, -np.diff(ll)]; pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
        pc = np.r_[cc[0], cc[:-1]]; tr = pd.Series(np.maximum(hh - ll, np.maximum(abs(hh - pc), abs(ll - pc)))).ewm(alpha=1 / n, adjust=False).mean()
        pdi = pd.Series(pdm).ewm(alpha=1 / n, adjust=False).mean() / tr; mdi = pd.Series(mdm).ewm(alpha=1 / n, adjust=False).mean() / tr
        a = (100 * abs(pdi - mdi) / (pdi + mdi).replace(0, np.nan)).ewm(alpha=1 / n, adjust=False).mean().to_numpy(copy=True); a[~ok] = np.nan; out[:, j] = a
    return out
AD = adx_all(HA, LA, CA)
pr("\nE5. ADX(14) ДОБИ МОНЕТИ НА ДЕНЬ ВХОДУ")
cmp("ADX < 20 (боковик за ADX) · усі", lambda o: look(AD, o) < 20)
for sd, sn in ((1, "LONG"), (-1, "SHORT")): cmp(f"ADX < 20 · {sn}", lambda o, sd=sd: (look(AD, o) < 20) & (SD == sd))
cmp("ADX > 30 (сильний тренд) · усі", lambda o: look(AD, o) > 30)


# ---------- duet v56 ТЕ, ЧОГО ЖУРНАЛ НЕ ПЕРЕВІРЯВ (14.12.2026, власниця: «шукай те, що ми не перевіряли») — записано ДО запуску ----------
# A. Кореляція одночасних угод: наскільки нова угода ДУБЛЮЄ вже відкриті в той самий бік (кореляція 30 днів монети з кошиком відкритих монет).
#    Ідея: падіння = багато однакових ставок разом. Дублікатам менший ризик, «незалежним» більший.
# B1. Експірація опціонів (останній п'ятниця місяця 08:00 UTC): години до експірації в момент входу.
# B2. Геп CME на вихідних (BTC, ETH): CME закривається пт 16:00 Чикаго, відкривається нд 17:00. Якщо ціна за вихідні відійшла ≥ поріг,
#     угода в бік закриття гепу від відкриття CME; ціль = ціна закриття пт, стоп = k × геп за входом, до H год. Окремий сигнал, $10 ризику.
# C. Індекс очікуваної волатильності Binance BVOL (опціони BTC): рівень і різниця з фактичною волатильністю BTC за 30 днів у момент входу.
# Для A, B1, C: третини за навчальними роками; ×0,5 / не брати гірші, ×1,5 кращі; вибір на 2024, наживо 2025 ← 2024, 2026 ← 2024–25.
# Для B2: вибір на 2022–24 (тижневий сигнал, мало угод), перевірка 2025–26.
pr("\n=== v56 НОВЕ: КОРЕЛЯЦІЯ ОДНОЧАСНИХ УГОД, ЕКСПІРАЦІЯ, ГЕП CME, BVOL ===")
def _ydd(d_, Y):
    o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
    return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
def _yst(d_): return {Y: (float(d_[d_.yr == Y].u.sum()), _ydd(d_, Y)) for Y in (2024, 2025, 2026)}
_ACTS = {"half": "гірша третина ×0,5", "skip": "гірша третина не брати", "best": "краща третина ×1,5", "both": "×0,5 гірша і ×1,5 краща"}
def evalfeat(X, FEAT, title):
    base_ = _yst(X)
    pr(f"  [{title}] база: " + " ".join(f"{Y}:{base_[Y][0]:+.0f}/{base_[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
    for f in FEAT:
        v = X[X[f].notna()]
        if len(v) < 100: pr(f"    {f}: замало даних ({len(v)})"); continue
        q1, q2 = np.quantile(v[f], [1 / 3, 2 / 3]); grp = np.where(v[f] <= q1, "нижня", np.where(v[f] >= q2, "верхня", "середня"))
        pr(f"    {f} [{len(v)} угод; пороги {q1:+.3f}/{q2:+.3f}, опис]: " + " · ".join(
            f"{g_}: " + " ".join(f"{y}:${g.u.mean():+.2f}({100*(g.u > 0).mean():.0f}%)" for y, g in v[grp == g_].groupby("yr")) for g_ in ("нижня", "середня", "верхня")))
    def apply(f, act, lo, hi, worst, years=None):
        x = X[f].to_numpy(dtype=float); ok = np.isfinite(x)
        if years is not None: ok = ok & np.isin(X.yr.to_numpy(), years)
        bad = ok & ((x <= lo) if worst == "нижня" else (x >= hi)); good = ok & ((x >= hi) if worst == "нижня" else (x <= lo))
        d_ = X
        if act in ("half", "both"): d_ = scale(d_, bad, 0.5)
        if act in ("best", "both"): d_ = scale(d_, good, 1.5)
        if act == "skip": d_ = d_[~bad]
        return d_
    def rule(f, tr):
        v = X[X[f].notna() & X.yr.isin(tr)]
        if len(v) < 60: return None
        lo, hi = np.quantile(v[f], [1 / 3, 2 / 3]); return (lo, hi, "нижня" if v[v[f] <= lo].u.mean() < v[v[f] >= hi].u.mean() else "верхня")
    def sc(st, Ys): return sum((st[Y][0] - base_[Y][0]) + 2 * (st[Y][1] - base_[Y][1]) for Y in Ys)
    C1, C2 = [], []
    for f in FEAT:
        r1 = rule(f, [2024]); r2 = rule(f, [2024, 2025])
        if r1 is None or r2 is None: continue
        for a in _ACTS:
            st = _yst(apply(f, a, *r1)); C1.append((sc(st, (2024,)), f, a, r1))
            pr(f"    {f} {_ACTS[a]} (гірша {r1[2]}): " + " ".join(f"{Y}:{st[Y][0]:+.0f}/{st[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
            C2.append((sc(_yst(apply(f, a, *r2)), (2024, 2025)), f, a, r2))
    if not C1: return None
    _, f1, a1, r1 = max(C1, key=lambda z: z[0]); _, f2, a2, r2 = max(C2, key=lambda z: z[0])
    L25 = apply(f1, a1, *r1, years=[2025]); L26 = apply(f2, a2, *r2, years=[2026])
    LV = pd.concat([X[X.yr == 2024], L25[L25.yr == 2025], L26[L26.yr == 2026]], ignore_index=True); st = _yst(LV)
    pr(f"    наживо: 2025 ← {f1} {_ACTS[a1]}; 2026 ← {f2} {_ACTS[a2]}")
    pr("    НАЖИВО: " + " · ".join(f"{Y}: {st[Y][0]:+.0f} / {st[Y][1]:.0f} (база {base_[Y][0]:+.0f} / {base_[Y][1]:.0f})" for Y in (2025, 2026)))
    pr("    прибуток/падіння наживо: " + " · ".join(f"{Y}: {st[Y][0]/max(1,-st[Y][1]):.2f} (база {base_[Y][0]/max(1,-base_[Y][1]):.2f})" for Y in (2025, 2026)))
    show(f"НАЖИВО {title} (2024 як є)", LV)
    return LV
X = B0.reset_index(drop=True).copy()
try:
    # денні закриття всіх монет
    DCL = {}
    for s_, a_ in H1.items():
        g = pd.Series(a_[:, 3], index=(a_[:, 0] // 86400).astype(int)).groupby(level=0).last(); DCL[s_] = g
    DCL = pd.DataFrame(DCL).sort_index(); DR = np.log(DCL).diff()
    dr_idx = DR.index.to_numpy(); DRv = DR.to_numpy(); colix = {s_: i for i, s_ in enumerate(DR.columns)}
    # ---------- A ----------
    tin, tout, sd, sy = X.t_in.to_numpy(), X.t_out.to_numpy(), X.side.to_numpy(), X.sym.to_numpy()
    rho = np.full(len(X), np.nan); nopen = np.zeros(len(X), int)
    for k in range(len(X)):
        if sy[k] not in colix: continue
        m = (tin < tin[k]) & (tout > tin[k]) & (sd == sd[k]) & (sy != sy[k])
        cs = sorted({colix[s_] for s_ in sy[m] if s_ in colix}); nopen[k] = len(cs)
        if len(cs) < 3: continue
        d = int(tin[k] // 86400) - 1; j = np.searchsorted(dr_idx, d, side="right")
        if j < 31: continue
        w = DRv[j - 30:j]; bk = np.nanmean(w[:, cs], axis=1); x = w[:, colix[sy[k]]]
        ok = np.isfinite(bk) & np.isfinite(x)
        if ok.sum() >= 20: rho[k] = np.corrcoef(x[ok], bk[ok])[0, 1]
    X["RHO"] = rho; X["NOPEN"] = np.where(nopen >= 3, nopen, np.nan)
    pr(f"  A: кореляцію пораховано для {np.isfinite(rho).sum()} з {len(X)} угод; медіана {np.nanmedian(rho):+.2f}; відкритих в той самий бік (інші монети) медіана {np.median(nopen):.0f}")
    evalfeat(X, ["RHO"], "A кореляція з відкритими")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v56 A:", exc); traceback.print_exc()
try:
    # ---------- B1 експірація ----------
    def last_fri_8(y, m):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.dayofweek != 4: d -= pd.Timedelta(days=1)
        return int((d + pd.Timedelta(hours=8)).timestamp())
    EXPS = np.array(sorted(last_fri_8(y, m) for y in range(2023, 2028) for m in range(1, 13)))
    nx = EXPS[np.searchsorted(EXPS, X.t_in.to_numpy(), side="left")]
    X["EXPH"] = (nx - X.t_in.to_numpy()) / 3600.0
    QEXP = np.array([e for e in EXPS if pd.Timestamp(e, unit="s").month in (3, 6, 9, 12)])
    nq = QEXP[np.searchsorted(QEXP, X.t_in.to_numpy(), side="left")]; X["QEXPH"] = (nq - X.t_in.to_numpy()) / 3600.0
    w7 = X[X.EXPH <= 168]; pr(f"  B1: угод за тиждень до місячної експірації {len(w7)}: " + " ".join(f"{y}:${g.u.mean():+.2f}" for y, g in w7.groupby("yr")) +
       " · інші: " + " ".join(f"{y}:${g.u.mean():+.2f}" for y, g in X[X.EXPH > 168].groupby("yr")))
    evalfeat(X, ["EXPH", "QEXPH"], "B1 експірація")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v56 B1:", exc); traceback.print_exc()
try:
    # ---------- B2 геп CME ----------
    rowsG = []
    for s_ in ("BTCUSDT", "ETHUSDT"):
        if s_ not in H1: continue
        a_ = H1[s_]; t_, h_, l_, c_ = a_[:, 0].astype(np.int64), a_[:, 1], a_[:, 2], a_[:, 3]
        fr = pd.date_range("2022-01-07", "2026-11-27", freq="W-FRI")
        for f_ in fr:
            fc = pd.Timestamp(f_.date()).tz_localize("America/Chicago") + pd.Timedelta(hours=16)
            so = fc + pd.Timedelta(days=2, hours=1)
            tf, ts_ = int(fc.tz_convert("UTC").timestamp()), int(so.tz_convert("UTC").timestamp())
            i_f = np.searchsorted(t_, tf) - 1; i_s = np.searchsorted(t_, ts_)   # закриття години перед CME-закриттям; вхід на відкритті години CME
            if i_f < 0 or i_s + 2 >= len(t_) or abs(t_[i_s] - ts_) > 60: continue
            pf, ps = c_[i_f], c_[i_s - 1]; g = ps / pf - 1
            rowsG.append((s_, ts_, pf, ps, g, i_s))
    G = pd.DataFrame(rowsG, columns=["sym", "t_in", "pf", "ps", "gap", "i"])
    pr(f"  B2: вихідних {len(G)}; |геп| медіана {100*G.gap.abs().median():.2f}%, ≥1% у {100*(G.gap.abs() >= .01).mean():.0f}%")
    def gsim(thr, k, H, syms):
        out = []
        for r in G[(G.gap.abs() >= thr) & G.sym.isin(syms)].itertuples():
            a_ = H1[r.sym]; t_, h_, l_, c_ = a_[:, 0], a_[:, 1], a_[:, 2], a_[:, 3]
            sd_ = -1 if r.gap > 0 else 1; e = r.ps; risk = k * abs(r.ps - r.pf); sl = e - sd_ * risk; tp = r.pf
            R, how = walk(h_, l_, c_, r.i, H, sd_, e, sl, tp); rp = risk / e
            j = min(len(t_) - 1, r.i + H)
            out.append(dict(src="ГЕП CME", sym=r.sym, side=sd_, t_in=r.t_in, t_out=int(t_[j]), u=10 * (R - cost(how, rp)), yr=pd.Timestamp(r.t_in, unit="s").year, w2=1.0))
        return pd.DataFrame(out)
    VG = []
    for thr in (0.005, 0.01, 0.02):
        for k in (1.0, 2.0):
            for H in (48, 120):
                for syms in (("BTCUSDT",), ("ETHUSDT",), ("BTCUSDT", "ETHUSDT")):
                    d_ = gsim(thr, k, H, syms)
                    if len(d_) == 0: continue
                    tr = d_[d_.yr <= 2024]; te = d_[d_.yr >= 2025]
                    VG.append((thr, k, H, syms, len(tr), tr.u.sum(), tr.u.mean() if len(tr) else 0, len(te), te.u.sum(), d_))
    pr(f"  B2 варіантів: {len(VG)}; у плюсі на 2022–24: {sum(1 for v in VG if v[5] > 0)}; з них і на 2025–26: {sum(1 for v in VG if v[5] > 0 and v[8] > 0)}")
    for v in sorted(VG, key=lambda v: -v[5])[:8]:
        yy = v[9].groupby("yr").u.sum()
        pr(f"    поріг {100*v[0]:.1f}% стоп {v[1]:g}×геп до {v[2]} год {'+'.join(s[:3] for s in v[3])}: 2022–24 {v[4]} угод ${v[5]:+.0f} (${v[6]:+.2f}) · 2025–26 {v[7]} угод ${v[8]:+.0f} · по роках "
           + " ".join(f"{y}:{x:+.0f}" for y, x in yy.items()) + f" · у плюсі {100*(v[9].u > 0).mean():.0f}%")
    VG2 = [v for v in VG if v[4] >= 30]
    if VG2:
        b = max(VG2, key=lambda v: v[5]); d_ = b[9]; L = d_[d_.yr >= 2024]
        pr(f"    вибір на 2022–24: поріг {100*b[0]:.1f}% стоп {b[1]:g}×геп до {b[2]} год {'+'.join(s[:3] for s in b[3])}; 2025–26: {b[7]} угод ${b[8]:+.0f}")
        cols_ = ["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]
        show("0 як тепер у боті", B0)
        show("+ ГЕП CME (2024–26)", pd.concat([B0[cols_], L[cols_]], ignore_index=True))
        show("+ ГЕП CME лише наживо 2025–26", pd.concat([B0[cols_], d_[d_.yr >= 2025][cols_]], ignore_index=True))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v56 B2:", exc); traceback.print_exc()
try:
    # ---------- C BVOL ----------
    def _get1(url):                                     # одна спроба, 20 с — щоб недоступний розділ не тримав розрахунок годинами
        try: return urllib.request.urlopen(url, timeout=20).read()
        except Exception as e_: return ("ERR", str(e_)[:80])
    def _bv(d):
        raw = _get1(f"https://data.binance.vision/data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-{d}.zip"); out = []
        if isinstance(raw, tuple): raw = None
        if raw:
            try:
                z = zipfile.ZipFile(io.BytesIO(raw)); df = pd.read_csv(z.open(z.namelist()[0]))
                tc = [c for c in df.columns if "time" in c.lower()][0]; vc = [c for c in df.columns if "index" in c.lower() and "value" in c.lower()] or [df.columns[-1]]
                tt = pd.to_numeric(df[tc], errors="coerce")
                if tt.notna().all() and tt.median() > 1e11: tt = tt // 1000
                else: tt = (pd.to_datetime(df[tc]) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
                out = list(zip(tt.astype("int64"), pd.to_numeric(df[vc[0]], errors="coerce")))
            except Exception: pass
        return out
    days_l = [d.strftime("%Y-%m-%d") for d in pd.date_range("2023-12-01", "2026-11-30")]
    probe = [_get1(f"https://data.binance.vision/data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-{d}.zip") for d in ("2024-06-03", "2025-06-02", "2026-06-01")]
    pr("  C: пробні дні BVOL: " + " · ".join(("є" if isinstance(r_, bytes) else f"немає ({r_[1] if isinstance(r_, tuple) else '404'})") for r_ in probe))
    if not any(isinstance(r_, bytes) for r_ in probe): days_l = []
    BV = []
    with ThreadPoolExecutor(24) as ex:
        for r in ex.map(_bv, days_l): BV.extend(r)
    if len(BV) < 1000: pr(f"  C: BVOL не знайдено на data.binance.vision ({len(BV)} записів) — не пораховано")
    else:
        BV = np.array(sorted(BV), dtype=float); BV = BV[np.isfinite(BV[:, 1])]
        pr(f"  C: BVOL записів {len(BV)}, від {pd.Timestamp(int(BV[0, 0]), unit='s').date()} до {pd.Timestamp(int(BV[-1, 0]), unit='s').date()}; медіана {np.median(BV[:, 1]):.1f}")
        j = np.searchsorted(BV[:, 0], X.t_in.to_numpy(), side="right") - 1
        iv = np.where((j >= 0) & (X.t_in.to_numpy() - BV[np.maximum(j, 0), 0] <= 3 * 3600), BV[np.maximum(j, 0), 1], np.nan)
        btc_ = DR["BTCUSDT"]; rv = (btc_.rolling(30).std() * np.sqrt(365) * 100)
        dd_ = (X.t_in // 86400).astype(int) - 1; X["IV"] = iv; X["VRP"] = iv - rv.reindex(dd_).to_numpy()
        X["IVch"] = iv - np.interp(X.t_in.to_numpy() - 7 * 86400, BV[:, 0], BV[:, 1])
        evalfeat(X, ["IV", "VRP", "IVch"], "C BVOL")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v56 C:", exc); traceback.print_exc()

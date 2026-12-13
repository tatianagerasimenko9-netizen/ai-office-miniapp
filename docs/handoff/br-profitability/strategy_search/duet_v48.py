
# ---------- v48 НОВІ ОКРЕМІ СИГНАЛИ (13.12.2026, власниця: «шукати далі», «реально працююча система») — записано ДО запуску ----------
# Не фільтри до наявних угод, а нові угоди. Монети = усі монети бази B0 + BTC; годинні свічки Binance з обсягом, купівлями ринком (taker) і премією.
# Сигнал рахуємо на закритій годинній свічці i; вхід за відкриттям свічки i+1; стоп = s×ATR(24 год), ціль = t×стоп, вихід за часом через H годин.
# Ціна: комісія + проковзування (cost), фандинг 0,03%/добу. Одна угода по монеті в одній сім'ї одночасно. Ризик $10 на угоду.
# Сім'ї (жодна не перевірялась як окремий сигнал у журналі):
#  G1 ПОГЛИНАННЯ: ціна робить новий 7-денний мінімум, а купівлі ринком за 24 год у верхніх 20/10% за 30 днів → LONG (дзеркально SHORT).
#  G2 КУЛЬМІНАЦІЯ ОБСЯГУ: годинний обсяг ≥ k× медіани 30 днів, свічка ≥2 ATR, новий мінімум доби і закриття у верхніх 40% свічки → LONG (дзеркально).
#  G3 ПРЕМІЯ ЗЛАМАЛАСЬ: премія ф'ючерса до спота нижче 5/2% своїх значень за 30 днів і < 0 → LONG (дзеркально SHORT).
#  G4 СИЛА ДО BTC ПОПЕРЕДУ ЦІНИ: монета/BTC на новому максимумі 14/30 днів, а сама ціна ще ≥3% нижче свого максимуму → LONG (дзеркально).
#  G5 СТИСНЕННЯ + ПОТІК: волатильність у нижніх 10% за 90 днів; пробій 24-год діапазону в бік купівель ринком за 24 год → угода в бік пробою.
#  G6 РИНОК КУПУЄ, ВІДСТАЮЧІ ДОГАНЯЮТЬ: купівлі ринком по всіх монетах за 24 год уперше у верхніх 10% за 30 днів → LONG 3/5 найслабших монет за 7 днів
#     (дзеркально SHORT найсильніших, коли ринок продає). Це ознаки F17 і F8, що пройшли перевірку як посилення, але тепер як окремий сигнал.
# Протокол: для кожної сім'ї параметри і вихід обираємо на 2024 (≥20 угод, найбільший $); сім'я проходить, якщо в 2025 вибраний варіант у плюсі; 2026 — перевірка.
# «Наживо»: варіант щороку обирається лише на минулих роках (2025 ← 2024, 2026 ← 2024–25), у портфель додаються лише угоди 2025–26.
pr("\n=== v48 НОВІ ОКРЕМІ СИГНАЛИ ===")
try:
    US8 = sorted(set(B0.sym.dropna()) | {"BTCUSDT"})
    def kl8(j):
        s, ym, kind = j
        url = (f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip" if kind == "k"
               else f"https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/{s}/1h/{s}-1h-{ym}.zip")
        raw = get(url); out = []
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines():
                p = ln.split(",")
                try:
                    if kind == "k": out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[9])))
                    else: out.append((int(p[0]) // 1000, float(p[4])))
                except Exception: pass
        return s, kind, out
    jb = []
    for s in US8:
        d = dt.date(2023, 7, 1)
        while d <= dt.date(2026, 11, 1):
            jb += [(s, d.strftime("%Y-%m"), "k"), (s, d.strftime("%Y-%m"), "p")]; d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    KK, PP = {}, {}
    with ThreadPoolExecutor(32) as ex:
        for s, kind, r in ex.map(kl8, jb): (KK if kind == "k" else PP).setdefault(s, []).extend(r)
    T0 = int(pd.Timestamp("2023-07-01").timestamp())
    DF = {}
    for s, v in KK.items():
        if not v: continue
        a = np.array(sorted(set(v))); d_ = pd.DataFrame(a[:, 1:], index=a[:, 0].astype(int), columns=["o", "h", "l", "c", "v", "tb"])
        d_ = d_[~d_.index.duplicated()]
        if s in PP and PP[s]:
            p = np.array(sorted(set(PP[s]))); ps = pd.Series(p[:, 1], index=p[:, 0].astype(int)); d_["pr"] = ps[~ps.index.duplicated()].reindex(d_.index)
        else: d_["pr"] = np.nan
        if len(d_) > 24 * 120: DF[s] = d_
    pr(f"  свічки: {len(DF)} монет з {len(US8)}")
    IDX = sorted(set().union(*[set(d_.index) for d_ in DF.values()])); IDX = pd.Index(IDX)
    CLm = pd.DataFrame({s: d_.c for s, d_ in DF.items()}).reindex(IDX)
    Vm = pd.DataFrame({s: d_.v * d_.c for s, d_ in DF.items()}).reindex(IDX); TBm = pd.DataFrame({s: d_.tb * d_.c for s, d_ in DF.items()}).reindex(IDX)
    MKT = (TBm.rolling(24, min_periods=20).sum().sum(axis=1) / Vm.rolling(24, min_periods=20).sum().sum(axis=1))
    MKq90 = MKT.rolling(720, min_periods=500).quantile(0.9).shift(1); MKq10 = MKT.rolling(720, min_periods=500).quantile(0.1).shift(1)
    R7m = (CLm / CLm.shift(168) - 1).rank(axis=1, pct=True)
    BTCc = DF["BTCUSDT"].c
    def prep(s):
        d_ = DF[s].copy(); h, l, c = d_.h, d_.l, d_.c
        tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); d_["atr"] = tr.ewm(alpha=1 / 24, adjust=False).mean()
        d_["tr24"] = d_.tb.rolling(24).sum() / d_.v.rolling(24).sum()
        for q in (0.8, 0.9): d_[f"tq{int(q*100)}"] = d_.tr24.rolling(720, min_periods=500).quantile(q).shift(1); d_[f"tq{int(100 - q*100)}"] = d_.tr24.rolling(720, min_periods=500).quantile(1 - q).shift(1)
        d_["lo7"] = l.shift(1).rolling(167).min(); d_["hi7"] = h.shift(1).rolling(167).max()
        d_["lo24"] = l.shift(1).rolling(23).min(); d_["hi24"] = h.shift(1).rolling(23).max()
        d_["vmed"] = d_.v.shift(1).rolling(720, min_periods=500).median()
        d_["pq05"] = d_.pr.rolling(720, min_periods=400).quantile(0.05).shift(1); d_["pq95"] = d_.pr.rolling(720, min_periods=400).quantile(0.95).shift(1)
        d_["pq02"] = d_.pr.rolling(720, min_periods=400).quantile(0.02).shift(1); d_["pq98"] = d_.pr.rolling(720, min_periods=400).quantile(0.98).shift(1)
        rt = c / BTCc.reindex(d_.index)
        for w in (336, 720):
            d_[f"rh{w}"] = rt.shift(1).rolling(w - 1).max(); d_[f"rl{w}"] = rt.shift(1).rolling(w - 1).min()
            d_[f"ph{w}"] = h.rolling(w).max(); d_[f"pl{w}"] = l.rolling(w).min()
        d_["rt"] = rt; d_["natr"] = d_.atr / c; d_["nq10"] = d_.natr.rolling(2160, min_periods=1500).quantile(0.1).shift(1)
        return d_
    PD = {s: prep(s) for s in DF}
    pr("  ознаки пораховано")
    from numba import njit
    @njit(cache=False)
    def core(o, h, l, c, at, si, ss, s_atr, tR, hold, fee, slp):
        n = len(c); m = len(si); oi = np.empty(m, np.int64); oj = np.empty(m, np.int64); osd = np.empty(m, np.int64); ou = np.empty(m, np.float64); k = 0; busy = -1
        for q in range(m):
            i = si[q]; sd = ss[q]
            if i + 1 >= n or i + 1 <= busy or not (at[i] > 0): continue
            e = o[i + 1]; risk = s_atr * at[i]; rp = risk / e
            if rp < 0.003 or rp > 0.25: continue
            sl = e - sd * risk; tp = e + sd * tR * risk; r = 0.0; how = 2; jj = min(n, i + 1 + hold) - 1
            for j in range(i + 1, min(n, i + 1 + hold)):
                if (l[j] <= sl) if sd > 0 else (h[j] >= sl):
                    r = -1.0; how = 0; jj = j; break
                if (h[j] >= tp) if sd > 0 else (l[j] <= tp):
                    r = tR; how = 1; jj = j; break
            if how == 2: r = sd * (c[jj] - e) / risk
            cs = (fee + slp + (slp if how == 0 else 0.0)) / rp
            busy = jj; oi[k] = i; oj[k] = jj; osd[k] = sd; ou[k] = 10.0 * (r - cs - 0.0003 * (jj - i) / 24.0 / rp); k += 1
        return oi[:k], oj[:k], osd[:k], ou[:k]
    ARR = {s: (d_.o.to_numpy(), d_.h.to_numpy(), d_.l.to_numpy(), d_.c.to_numpy(), np.nan_to_num(d_.atr.to_numpy()), d_.index.to_numpy()) for s, d_ in PD.items()}
    def sim(sigs, s_atr, tR, hold, fam):
        parts = []
        for s, lst in sigs.items():
            o, h, l, c, at, tt = ARR[s]; lst = sorted(set(lst))
            si = np.array([a for a, _ in lst], np.int64); ss = np.array([b for _, b in lst], np.int64)
            oi, oj, osd, ou = core(o, h, l, c, at, si, ss, float(s_atr), float(tR), int(hold), FEE, SLP)
            if len(oi): parts.append(pd.DataFrame({"src": fam, "sym": s, "side": osd, "t_in": tt[oi + 1], "t_out": tt[oj] + 3600, "u": ou}))
        x = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["src", "sym", "side", "t_in", "t_out", "u"])
        x["yr"] = pd.to_datetime(x.t_in.astype("int64"), unit="s").dt.year
        x = x[(x.t_in >= pd.Timestamp("2024-01-01").timestamp()) & (x.t_in <= B0.t_in.max())].copy(); x["w2"] = 1.0; return x
    def idx(m): return np.where(np.nan_to_num(m.to_numpy().astype(float)) > 0)[0]
    FAM = {}
    # G1
    for q in (80, 90):
        sg = {}
        for s, d_ in PD.items():
            L = [(i, 1) for i in idx((d_.l < d_.lo7) & (d_.tr24 >= d_[f"tq{q}"]))] + [(i, -1) for i in idx((d_.h > d_.hi7) & (d_.tr24 <= d_[f"tq{100 - q}"]))]
            if L: sg[s] = L
        FAM[("G1 поглинання", f"верхні {100 - q}%")] = sg
    # G2
    for k in (5, 8):
        sg = {}
        for s, d_ in PD.items():
            rg = (d_.h - d_.l); pos = (d_.c - d_.l) / rg.replace(0, np.nan); big = (d_.v >= k * d_.vmed) & (rg >= 2 * d_.atr.shift(1))
            L = [(i, 1) for i in idx(big & (d_.l < d_.lo24) & (pos >= 0.6))] + [(i, -1) for i in idx(big & (d_.h > d_.hi24) & (pos <= 0.4))]
            if L: sg[s] = L
        FAM[("G2 кульмінація обсягу", f"обсяг ≥{k}×")] = sg
    # G3
    for q in ("05", "02"):
        sg = {}
        for s, d_ in PD.items():
            hi = {"05": "95", "02": "98"}[q]
            m1 = (d_.pr <= d_[f"pq{q}"]) & (d_.pr < 0); m2 = (d_.pr >= d_[f"pq{hi}"]) & (d_.pr > 0)
            m1 = m1 & ~m1.shift(1, fill_value=False); m2 = m2 & ~m2.shift(1, fill_value=False)
            L = [(i, 1) for i in idx(m1)] + [(i, -1) for i in idx(m2)]
            if L: sg[s] = L
        FAM[("G3 премія зламалась", f"край {q}%")] = sg
    # G4
    for w in (336, 720):
        sg = {}
        for s, d_ in PD.items():
            if s == "BTCUSDT": continue
            m1 = (d_.rt > d_[f"rh{w}"]) & (d_.c <= 0.97 * d_[f"ph{w}"]); m2 = (d_.rt < d_[f"rl{w}"]) & (d_.c >= 1.03 * d_[f"pl{w}"])
            L = [(i, 1) for i in idx(m1)] + [(i, -1) for i in idx(m2)]
            if L: sg[s] = L
        FAM[("G4 сила до BTC попереду ціни", f"{w // 24} днів")] = sg
    # G5
    for th in (0.0, 0.02):
        sg = {}
        for s, d_ in PD.items():
            sq = d_.natr.shift(1) <= d_.nq10
            m1 = sq & (d_.c > d_.hi24) & (d_.tr24 > 0.5 + th); m2 = sq & (d_.c < d_.lo24) & (d_.tr24 < 0.5 - th)
            L = [(i, 1) for i in idx(m1)] + [(i, -1) for i in idx(m2)]
            if L: sg[s] = L
        FAM[("G5 стиснення + потік", f"перевага купівель ≥{th:.2f}")] = sg
    # G6
    pos_ = {s: pd.Series(np.arange(len(d_)), index=d_.index) for s, d_ in PD.items()}
    up = (MKT >= MKq90); dn = (MKT <= MKq10); up = up & ~up.shift(1, fill_value=False); dn = dn & ~dn.shift(1, fill_value=False)
    for N in (3, 5):
        sg = {}
        for ts in IDX[up.to_numpy()]:
            rk = R7m.loc[ts].drop("BTCUSDT", errors="ignore").dropna().sort_values()
            for s in rk.index[:N]:
                if ts in pos_[s].index: sg.setdefault(s, []).append((int(pos_[s][ts]), 1))
        for ts in IDX[dn.to_numpy()]:
            rk = R7m.loc[ts].drop("BTCUSDT", errors="ignore").dropna().sort_values()
            for s in rk.index[-N:]:
                if ts in pos_[s].index: sg.setdefault(s, []).append((int(pos_[s][ts]), -1))
        FAM[("G6 ринок купує, відстаючі доганяють", f"{N} монети")] = sg
    pr("  сигнали: " + " · ".join(f"{f}/{p}: {sum(len(v) for v in sg.values())}" for (f, p), sg in FAM.items()))
    EXITS = [(s_, t_, hh) for s_ in (1.0, 2.0, 3.0) for t_ in (0.5, 1.0, 2.0, 3.0) for hh in (24, 72)]
    RES = {}
    for (f, p), sg in FAM.items():
        for ex_ in EXITS: RES[(f, p, ex_)] = sim(sg, *ex_, f)
    pr(f"  пораховано варіантів: {len(RES)}")
    def ystat(x, y):
        g = x[x.yr == y]; return len(g), g.u.sum(), 100 * (g.u > 0).mean() if len(g) else 0.0
    def pick(f, years):
        best = None
        for (ff, p, ex_), x in RES.items():
            if ff != f: continue
            g = x[x.yr.isin(years)]
            if len(g) < 20 * len(years): continue
            if best is None or g.u.sum() > best[0]: best = (g.u.sum(), p, ex_)
        return best
    fams = sorted(set(f for f, _ in FAM))
    LIVE = []
    for f in fams:
        b = pick(f, (2024,))
        if b is None: pr(f"  {f}: замало угод"); continue
        _, p, ex_ = b; x = RES[(f, p, ex_)]
        st = [ystat(x, y) for y in (2024, 2025, 2026)]
        pr(f"  {f} [{p}, стоп {ex_[0]} ATR, ціль {ex_[1]}R, до {ex_[2]} год] · " + " · ".join(f"{y}: {n} угод ${u:+.0f} у плюсі {w:.0f}%" for y, (n, u, w) in zip((2024, 2025, 2026), st))
           + (" ✅ пройшла 2025" + (" і 2026" if st[2][1] > 0 else ", ❌ 2026 у мінусі") if st[1][1] > 0 else " ❌ 2025 у мінусі"))
        # найкращий варіант кожної сім'ї за 2024 + перевірка, скільки варіантів сім'ї в плюсі в усіх трьох роках (стійкість, а не випадок)
        allp = sum(1 for (ff, pp, ee), xx in RES.items() if ff == f and len(xx) >= 30 and all(ystat(xx, y)[1] > 0 for y in (2024, 2025, 2026)))
        tot = sum(1 for (ff, pp, ee), xx in RES.items() if ff == f and len(xx) >= 30)
        pr(f"     варіантів сім'ї в плюсі в усіх трьох роках: {allp} з {tot}")
        parts = []
        for Y, tr in ((2025, (2024,)), (2026, (2024, 2025))):
            bb = pick(f, tr)
            if bb is None: continue
            xx = RES[(f, bb[1], bb[2])]; parts.append(xx[xx.yr == Y])
        lv = pd.concat(parts, ignore_index=True) if parts else None
        if lv is not None and len(lv):
            LIVE.append(lv)
            pr(f"     наживо 2025–26: {len(lv)} угод ${lv.u.sum():+.0f} у плюсі {100*(lv.u > 0).mean():.0f}% · 2025 ${lv[lv.yr == 2025].u.sum():+.0f} · 2026 ${lv[lv.yr == 2026].u.sum():+.0f}")
            show(f"     як є + {f} наживо", pd.concat([B0[["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]], lv], ignore_index=True))
    # усі варіанти, що в плюсі кожного року (для довідки: найвищий відсоток виграшних)
    rows_ = []
    for (f, p, ex_), x in RES.items():
        st = [ystat(x, y) for y in (2024, 2025, 2026)]
        if all(n >= 15 for n, _, _ in st) and all(u > 0 for _, u, _ in st): rows_.append((f, p, ex_, sum(u for _, u, _ in st), sum(n for n, _, _ in st), 100 * (x.u > 0).mean(), st))
    rows_.sort(key=lambda r: -r[3])
    pr(f"  варіанти в плюсі кожного з трьох років: {len(rows_)} з {len(RES)}")
    for f, p, ex_, tot, n, w, st in rows_[:15]:
        pr(f"    {f} [{p}, стоп {ex_[0]} ATR, ціль {ex_[1]}R, до {ex_[2]} год]: {n} угод ${tot:+.0f} у плюсі {w:.0f}% · " + " ".join(f"{u:+.0f}" for _, u, _ in st))
    hw = sorted([r for r in rows_], key=lambda r: -r[5])[:5]
    for f, p, ex_, tot, n, w, st in hw: pr(f"    найвищий % виграшних: {f} [{p}, стоп {ex_[0]} ATR, ціль {ex_[1]}R, до {ex_[2]} год]: {w:.0f}% · {n} угод ${tot:+.0f}")
    pr(f"  як є: {eqline(B0)}")
    if LIVE:
        good = [lv for lv in LIVE if lv.u.sum() > 0]
        if good:
            show("як є + усі нові сім'ї, що наживо в плюсі за 2025–26 (довідка, вибір по факту)", pd.concat([B0[["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]]] + good, ignore_index=True))
        show("як є + усі нові сім'ї наживо (чесно, без вибору по факту)", pd.concat([B0[["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]]] + LIVE, ignore_index=True))
except Exception as exc:
    import traceback; pr(f"  v48: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v48 КІНЕЦЬ ===")

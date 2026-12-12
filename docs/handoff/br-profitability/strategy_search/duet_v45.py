
# ---------- v45 НОВІ ЗАКОНОМІРНОСТІ НА ВСЬОМУ РАХУНКУ (11.12.2026, власниця: «шукай, не зупиняючись, перевіряй на моїй історії») — записано ДО запуску ----------
# База B0 = «як тепер у боті» (v43). Для кожної угоди рахуємо ознаку ЛИШЕ з даних до входу (закриті годинні свічки до t_in, угоди, що вже закрились).
# Протокол: межі п'ятих (квінтилів) і правило беремо ЛИШЕ з 2024; 2025 — вибір (валідація); 2026 — перевірка, якої правило не бачило.
# Правило: S = не брати найгіршу п'яту (якщо в 2024 вона в мінусі); B = найкраща п'ята ×1,5 (якщо в 2024 вона ≥1,5× середнього); SB = обидва.
# Ознаки (усі зі знаком угоди: «+» = на користь напрямку угоди):
#  F1 премія ф'ючерса до спота (premiumIndex) · F2 зміна премії за 24 год · F3 частка купівель ринком (taker) за 24 год · F4 обсяг 24 год до середнього за 30 днів
#  F5 волатильність 24 год до 30 днів · F6 BTC за 3 год проти монети за 3 год (відставання) · F7 ціна від відкриття тижня · F8 місце монети серед усіх за 7 днів
#  F9 наші угоди того самого виду за 14 днів (результат) · F10 останні 5 угод по цій монеті · F11 скільки угод відкрито · F12 частка відкритих у протилежний бік
pr("\n=== v45 НОВІ ЗАКОНОМІРНОСТІ ===")
try:
    US = sorted(set(B0.sym.dropna()) | {"BTCUSDT"})
    def kl2(j):
        s, ym, kind = j
        if kind == "k": url = f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"
        else: url = f"https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/{s}/1h/{s}-1h-{ym}.zip"
        raw = get(url); out = []
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines():
                p = ln.split(",")
                try:
                    if kind == "k": out.append((int(p[0]) // 1000, float(p[1]), float(p[4]), float(p[5]), float(p[9])))
                    else: out.append((int(p[0]) // 1000, float(p[4])))
                except Exception: pass
        return s, kind, out
    jb = []
    for s in US:
        d = dt.date(2023, 9, 1)
        while d <= dt.date(2026, 11, 1):
            jb += [(s, d.strftime("%Y-%m"), "k"), (s, d.strftime("%Y-%m"), "p")]; d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    KX, PX = {}, {}
    with ThreadPoolExecutor(32) as ex:
        for s, kind, r in ex.map(kl2, jb): (KX if kind == "k" else PX).setdefault(s, []).extend(r)
    KX = {s: np.array(sorted(set(v))) for s, v in KX.items() if v}; PX = {s: np.array(sorted(set(v))) for s, v in PX.items() if v}
    pr(f"  свічки з обсягом: {len(KX)} монет, премія: {len(PX)} монет (з {len(US)})")
    CL = pd.DataFrame({s: pd.Series(a[:, 2], index=a[:, 0].astype(int)) for s, a in KX.items()}).sort_index()
    R7 = CL / CL.shift(168) - 1; RK = R7.rank(axis=1, pct=True); RKt = RK.index.to_numpy()
    bk = KX["BTCUSDT"]; bt_, bc_ = bk[:, 0], bk[:, 2]
    def lastbar(t, x): return int(np.searchsorted(t, x - 3600, side="right")) - 1        # остання годинна свічка, що закрилась до входу
    F = {k: [] for k in ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8")}
    for r in B0.itertuples():
        sd = int(r.side); v = dict.fromkeys(F, np.nan)
        a = KX.get(r.sym)
        if a is not None:
            t, o, c, vo, tb = a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4]; i = lastbar(t, r.t_in)
            if i >= 720:
                v["F3"] = sd * (tb[i - 23:i + 1].sum() / max(1e-12, vo[i - 23:i + 1].sum()) - 0.5)
                v["F4"] = vo[i - 23:i + 1].sum() / max(1e-12, vo[i - 719:i + 1].sum() / 30)
                lr = np.diff(np.log(c[i - 720:i + 1])); v["F5"] = lr[-24:].std() / max(1e-12, lr.std())
                j = int(np.searchsorted(bt_, t[i])); 
                if r.sym != "BTCUSDT" and j < len(bt_) and bt_[j] == t[i] and j >= 3: v["F6"] = sd * ((bc_[j] / bc_[j - 3] - 1) - (c[i] / c[i - 3] - 1))
                d0 = int(r.t_in // 86400); wk0 = (d0 - (d0 + 3) % 7) * 86400; k = int(np.searchsorted(t, wk0))
                if k < len(t) and t[k] == wk0 and k <= i: v["F7"] = sd * (c[i] / o[k] - 1)
                q = int(np.searchsorted(RKt, t[i])) 
                if q < len(RKt) and RKt[q] == t[i] and r.sym in RK.columns:
                    x = RK.iat[q, RK.columns.get_loc(r.sym)]; v["F8"] = x if sd > 0 else 1 - x
        p = PX.get(r.sym)
        if p is not None:
            i = lastbar(p[:, 0], r.t_in)
            if i >= 48: v["F1"] = sd * p[i, 1]; v["F2"] = sd * (p[i, 1] - p[i - 24, 1])
        for k in F: F[k].append(v[k])
    for k in F: B0[k] = F[k]
    B0["unit"] = B0.u / B0.w2
    ti_, to_, sr_, sy_, sd_, un_ = (B0[c_].to_numpy() for c_ in ("t_in", "t_out", "src", "sym", "side", "unit"))
    f9, f10, f11, f12 = [], [], [], []
    for n in range(len(B0)):
        m = (sr_ == sr_[n]) & (to_ < ti_[n]) & (to_ >= ti_[n] - 14 * 86400); f9.append(un_[m].mean() if m.sum() >= 5 else np.nan)
        m = (sy_ == sy_[n]) & (to_ < ti_[n]); idx = np.where(m)[0]
        f10.append(un_[idx[np.argsort(to_[idx])[-5:]]].mean() if len(idx) >= 5 else np.nan)
        op = (ti_ < ti_[n]) & (to_ > ti_[n]); f11.append(int(op.sum())); f12.append((op & (sd_ != sd_[n])).sum() / (op.sum() + 1))
    B0["F9"], B0["F10"], B0["F11"], B0["F12"] = f9, f10, f11, f12
    NAMES = {"F1": "премія ф'ючерса до спота", "F2": "зміна премії за 24 год", "F3": "купівлі ринком за 24 год", "F4": "обсяг 24 год / 30 днів",
             "F5": "волатильність 24 год / 30 днів", "F6": "відставання монети від BTC за 3 год", "F7": "ціна від відкриття тижня", "F8": "місце монети серед усіх за 7 днів",
             "F9": "наші угоди цього виду за 14 днів", "F10": "останні 5 угод по монеті", "F11": "скільки угод відкрито", "F12": "частка відкритих у протилежний бік"}
    def dd_(d_):
        o = d_.sort_values("t_out"); e = o.u.cumsum().to_numpy(); return (e - np.maximum.accumulate(np.r_[0, e])[1:]).min()
    def yrs(d_): return {y: d_[d_.yr == y].u.sum() for y in (2024, 2025, 2026)}
    base_y = yrs(B0); base_dd = dd_(B0)
    def line(nm_, d_):
        y = yrs(d_); return (f"  {nm_}: УСЬОГО ${d_.u.sum():+,.0f} · падіння ${dd_(d_):,.0f} · угод {len(d_)} · у плюсі {100*(d_.u > 0).mean():.0f}% · "
                            f"2024 {y[2024] - base_y[2024]:+,.0f} (навчання) · 2025 {y[2025] - base_y[2025]:+,.0f} (вибір) · 2026 {y[2026] - base_y[2026]:+,.0f} (перевірка)").replace(",", " ")
    pr(line("0 як є", B0))
    def rule(d_, k, mode, tr_years=(2024,)):
        tr = d_[d_.yr.isin(tr_years) & d_[k].notna()]
        if len(tr) < 200: return None, None
        ed = np.quantile(tr[k], [0.2, 0.4, 0.6, 0.8]); bins = lambda x: np.where(np.isnan(x), -1, np.digitize(x, ed))
        mb = tr.groupby(bins(tr[k].to_numpy())).unit.mean(); allm = tr.unit.mean()
        sk = int(mb.idxmin()) if mb.min() < 0 and "S" in mode else None
        bo = int(mb.idxmax()) if mb.max() > 1.5 * max(allm, 0.01) and "B" in mode else None
        return (ed, sk, bo), mb
    def apply(d_, k, ed, sk, bo):
        b = np.where(d_[k].isna(), -1, np.digitize(d_[k].fillna(0).to_numpy(), ed)); keep = (b != sk) if sk is not None else np.ones(len(d_), bool)
        x = d_[keep].copy(); bb = b[keep]
        if bo is not None:
            nw = np.where(bb == bo, np.minimum(x.w2 * 1.5, 1.5), x.w2); x["u"] = x.unit * nw; x["w2"] = nw
        return x, keep, bb
    picked = {}
    for k in NAMES:
        best = None
        for mode in ("S", "B", "SB"):
            rr, mb = rule(B0, k, mode)
            if rr is None: continue
            ed, sk, bo = rr
            if sk is None and bo is None: continue
            x, _, _ = apply(B0, k, ed, sk, bo); y = yrs(x); dv = y[2025] - base_y[2025]
            if best is None or dv > best[0]: best = (dv, mode, rr, x, mb)
        if best is None: pr(f"  {k} {NAMES[k]}: правила немає (у 2024 жодна п'ята не в мінусі й не виділяється)"); continue
        dv, mode, rr, x, mb = best
        pr(f"  {k} {NAMES[k]}: п'яті у 2024 $/угоду " + " ".join(f"{m_:+.2f}" for m_ in mb.to_numpy()) + f" · межі {np.round(rr[0], 4).tolist()} · правило {mode}")
        pr(line(f"  {k} {mode}", x))
        y = yrs(x)
        if y[2025] > base_y[2025]: picked[k] = rr; pr(f"     → пройшов вибір 2025; перевірка 2026: {'✅ краще' if y[2026] > base_y[2026] else '❌ гірше'}")
    pr(f"  пройшли вибір 2025: {', '.join(picked) or 'жодна'}")
    if picked:
        x = B0.copy(); keep = np.ones(len(x), bool); boost = np.zeros(len(x), bool)
        for k, (ed, sk, bo) in picked.items():
            b = np.where(x[k].isna(), -1, np.digitize(x[k].fillna(0).to_numpy(), ed))
            if sk is not None: keep &= b != sk
            if bo is not None: boost |= b == bo
        nw = np.where(boost, np.minimum(x.w2 * 1.5, 1.5), x.w2); x["u"] = x.unit * nw; x["w2"] = nw; x = x[keep]
        pr(line("РАЗОМ усі, що пройшли вибір 2025", x)); pr(f"  разом: {eqline(x)}")
    # те саме по видах сигналів окремо (СВІНГ / ІНТРАДЕЙ / решта): правило вчиться лише на своїх угодах 2024
    for grp, gm in (("СВІНГ", B0.src == "СВІНГ"), ("ІНТРАДЕЙ", B0.src == "ІНТРАДЕЙ"), ("решта", ~B0.src.isin(["СВІНГ", "ІНТРАДЕЙ"]))):
        G = B0[gm]; okk = []
        for k in NAMES:
            rr, mb = rule(G, k, "S")
            if rr is None or rr[1] is None: continue
            ed, sk, bo = rr; b = np.where(G[k].isna(), -1, np.digitize(G[k].fillna(0).to_numpy(), ed)); out = G[b == sk]
            d25, d26 = -out[out.yr == 2025].u.sum(), -out[out.yr == 2026].u.sum()
            if d25 > 0: okk.append((k, rr))
            pr(f"  {grp} · {k} без найгіршої п'ятої: прибрано {len(out)} угод · 2024 {-out[out.yr == 2024].u.sum():+.0f} · 2025 {d25:+.0f} · 2026 {d26:+.0f}{' ✅' if d25 > 0 and d26 > 0 else ''}")
        pr(f"  {grp}: пройшли вибір 2025: {', '.join(k for k, _ in okk) or 'жодна'}")
except Exception as exc:
    import traceback; pr(f"  v45: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v45 КІНЕЦЬ ===")

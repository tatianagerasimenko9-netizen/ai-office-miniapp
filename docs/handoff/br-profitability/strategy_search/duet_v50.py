
# ---------- v50 ЛІСТИНГИ SHORT: ЧЕСНИЙ ВИБІР «НАЖИВО» ЗА СТІЙКІСТЮ (13.12.2026) — записано ДО запуску ----------
# v49: SHORT нових лістингів — 59 з 648 варіантів у плюсі всі три роки (майже всі SHORT «будь-яка»), але вибір «найкращий за 2024» наживо дав −$14.
# Тут правило вибору інше, теж лише на минулих роках: група (через D днів, умова, напрям) з найбільшою часткою з 27 виходів у плюсі за навчальні роки
# (при рівності — більший сумарний $ групи), у ній — вихід з найбільшим $ за навчальні роки. 2025 ← 2024, 2026 ← 2024–25. Ризик $10 і $5.

# ---------- v49 НОВІ ЛІСТИНГИ НА Ф'ЮЧЕРСАХ BINANCE (13.12.2026, власниця: «шукати далі») — записано ДО запуску ----------
# Журнал цього не перевіряв (спот-лабораторія AI дивилась на «ікси» і роки, не на вік монети на ф'ючерсах).
# Монети: усі USDT-ф'ючерси з архіву Binance, перша годинна свічка яких з 01.11.2023 (тобто справжній новий лістинг, історія ≥ 2 місяців до 2024).
# Сигнал: через D днів після першої свічки (D = 1, 3, 7, 14) — вхід за відкриттям години. Напрям: SHORT (нові монети після лістингу дешевшають) і для контролю LONG.
# Умова-варіант: «уже злетіла» (ціна вища за ціну першої свічки на 20%+) або «уже впала» (нижча на 20%+), або будь-яка.
# Стоп = s × ATR(24 год), s = 2, 4, 6; ціль = t × стоп, t = 1, 2, 3; вихід за часом 72 / 168 / 336 год. Ризик $10, комісія + проковзування, фандинг 0,03%/добу.
# Протокол той самий: варіант обираємо на 2024 (≥20 угод), сім'я проходить, якщо в 2025 у плюсі; 2026 — перевірка; «наживо» 2025–26 з вибором лише на минулих роках.
pr("\n=== v50 ЛІСТИНГИ SHORT НАЖИВО ===")
try:
    import re
    from numba import njit
    syms = set(); marker = ""
    for _ in range(40):
        x = get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/" + (f"&marker={marker}" if marker else ""))
        if not x: break
        x = x.decode(); syms |= set(re.findall(r"<Prefix>data/futures/um/monthly/klines/([A-Z0-9]+)/</Prefix>", x))
        m = re.search(r"<NextMarker>(.*?)</NextMarker>", x)
        if not m: break
        marker = m.group(1)
    syms = sorted(s for s in syms if s.endswith("USDT") and "_" not in s)
    pr(f"  усього USDT-ф'ючерсів в архіві: {len(syms)}")
    def first_month(s):
        raw = get(f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/{s}/1d/")
        if not raw: return s, None
        ms = re.findall(r"-1d-(\d{4})-(\d{2})\.zip<", raw.decode())
        if not ms: return s, None
        y, m = min((int(a_), int(b_)) for a_, b_ in ms); return s, dt.date(y, m, 1)
    with ThreadPoolExecutor(32) as ex: FM = dict(ex.map(first_month, syms))
    NEW = {s: d for s, d in FM.items() if d is not None and d >= dt.date(2023, 11, 1)}
    pr(f"  нових лістингів з 11.2023: {len(NEW)}")
    def kl9(j):
        s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines():
                p = ln.split(",")
                try: out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
                except Exception: pass
        return s, out
    jb = []
    for s, d in NEW.items():
        for k in range(4):
            if d > dt.date(2026, 11, 1): break
            jb.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    HH = {}
    with ThreadPoolExecutor(32) as ex:
        for s, r in ex.map(kl9, jb): HH.setdefault(s, []).extend(r)
    AR = {}
    for s, v in HH.items():
        if len(v) < 24 * 20: continue
        a = np.array(sorted(set(v))); d_ = pd.DataFrame(a[:, 1:], index=a[:, 0].astype(int), columns=["o", "h", "l", "c"]); d_ = d_[~d_.index.duplicated()]
        tr = pd.concat([d_.h - d_.l, (d_.h - d_.c.shift()).abs(), (d_.l - d_.c.shift()).abs()], axis=1).max(axis=1)
        AR[s] = (d_.o.to_numpy(), d_.h.to_numpy(), d_.l.to_numpy(), d_.c.to_numpy(), np.nan_to_num(tr.ewm(alpha=1 / 24, adjust=False).mean().to_numpy()), d_.index.to_numpy())
    pr(f"  з годинними свічками: {len(AR)}; за роком лістингу: " + " ".join(f"{y}: {sum(1 for s in AR if pd.to_datetime(AR[s][5][0], unit='s').year == y)}" for y in (2023, 2024, 2025, 2026)))
    @njit(cache=False)
    def core9(o, h, l, c, at, i, sd, s_atr, tR, hold, fee, slp):
        n = len(c)
        if i + 1 >= n or not (at[i] > 0): return -1, 0.0
        e = o[i + 1]; risk = s_atr * at[i]; rp = risk / e
        if rp < 0.003 or rp > 0.6: return -1, 0.0
        sl = e - sd * risk; tp = e + sd * tR * risk; r = 0.0; how = 2; jj = min(n, i + 1 + hold) - 1
        for j in range(i + 1, min(n, i + 1 + hold)):
            if (l[j] <= sl) if sd > 0 else (h[j] >= sl):
                r = -1.0; how = 0; jj = j; break
            if (h[j] >= tp) if sd > 0 else (l[j] <= tp):
                r = tR; how = 1; jj = j; break
        if how == 2: r = sd * (c[jj] - e) / risk
        cs = (fee + slp + (slp if how == 0 else 0.0)) / rp
        return jj, 10.0 * (r - cs - 0.0003 * (jj - i) / 24.0 / rp)
    RES = {}
    for D in (1, 3, 7, 14):
        for cond in ("будь-яка", "уже злетіла 20%+", "уже впала 20%+"):
            for sd in (-1, 1):
                for s_atr in (2.0, 4.0, 6.0):
                    for tR in (1.0, 2.0, 3.0):
                        for hold in (72, 168, 336):
                            rows = []
                            for s, (o, h, l, c, at, tt) in AR.items():
                                i = 24 * D - 1
                                if i + 2 >= len(c): continue
                                ch = c[i] / o[0] - 1
                                if cond == "уже злетіла 20%+" and ch < 0.2: continue
                                if cond == "уже впала 20%+" and ch > -0.2: continue
                                jj, u = core9(o, h, l, c, at, i, sd, s_atr, tR, hold, FEE, SLP)
                                if jj < 0: continue
                                rows.append(("ЛІСТИНГ", s, sd, int(tt[i + 1]), int(tt[jj]) + 3600, u))
                            x = pd.DataFrame(rows, columns=["src", "sym", "side", "t_in", "t_out", "u"])
                            x["yr"] = pd.to_datetime(x.t_in.astype("int64"), unit="s").dt.year if len(x) else []
                            x = x[(x.t_in >= pd.Timestamp("2024-01-01").timestamp()) & (x.t_in <= B0.t_in.max())].copy(); x["w2"] = 1.0
                            RES[(D, cond, sd, s_atr, tR, hold)] = x
    pr(f"  варіантів: {len(RES)}")
    def ys(x, y):
        g = x[x.yr == y]; return len(g), g.u.sum(), (100 * (g.u > 0).mean() if len(g) else 0.0)
    nm9 = lambda k: f"через {k[0]} дн, {k[1]}, {'SHORT' if k[2] < 0 else 'LONG'}, стоп {k[3]:.0f} ATR, ціль {k[4]:.0f}R, до {k[5]} год"
    groups = sorted(set(k[:3] for k in RES))
    def choose(train):
        best = None
        for g in groups:
            ks = [k for k in RES if k[:3] == g]; tot = [RES[k][RES[k].yr.isin(train)].u.sum() for k in ks]; n = [len(RES[k][RES[k].yr.isin(train)]) for k in ks]
            if min(n) < 15 * len(train): continue
            sc = (np.mean([t > 0 for t in tot]), np.sum(tot))
            if best is None or sc > best[0]: best = (sc, g, ks[int(np.argmax(tot))])
        return best
    parts = []
    for Y, tr in ((2025, (2024,)), (2026, (2024, 2025))):
        b = choose(tr)
        if b is None: continue
        pr(f"  {Y} ← {'-'.join(map(str, tr))}: група [через {b[1][0]} дн, {b[1][1]}, {'SHORT' if b[1][2] < 0 else 'LONG'}] ({100*b[0][0]:.0f}% виходів у плюсі, ${b[0][1]:+.0f}) · вихід [{nm9(b[2])}]")
        x = RES[b[2]]; parts.append(x[x.yr == Y]); n_, u_, w_ = ys(x, Y); pr(f"     {Y}: {n_} угод ${u_:+.0f} у плюсі {w_:.0f}%")
    if parts:
        lv = pd.concat(parts, ignore_index=True); cols9 = ["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]
        pr(f"  наживо 2025–26: {len(lv)} угод ${lv.u.sum():+.0f} у плюсі {100*(lv.u > 0).mean():.0f}% · середня ${lv.u.mean():+.2f}")
        show("як є", B0)
        show("як є + лістинги SHORT наживо, $10", pd.concat([B0[cols9], lv], ignore_index=True))
        l5 = lv.copy(); l5["u"] = l5.u / 2; l5["w2"] = 0.5
        show("як є + лістинги SHORT наживо, $5", pd.concat([B0[cols9], l5], ignore_index=True))
        mo = lambda d_: d_.groupby(pd.to_datetime(d_.t_out, unit="s").dt.to_period("M")).u.sum()
        m0 = mo(B0[B0.yr >= 2025]); m1 = mo(lv).reindex(m0.index).fillna(0)
        pr(f"  місяці 2025–26, коли «як є» у мінусі ({(m0 < 0).sum()}): лістинги в ці місяці ${m1[m0 < 0].sum():+.0f} ({' '.join(f'{p}:{v:+.0f}' for p, v in m1[m0 < 0].items())})")
except Exception as exc:
    import traceback; pr(f"  v50: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v50 КІНЕЦЬ ===")

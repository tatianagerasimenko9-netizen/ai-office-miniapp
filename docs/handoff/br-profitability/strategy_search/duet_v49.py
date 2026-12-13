
# ---------- v49 НОВІ ЛІСТИНГИ НА Ф'ЮЧЕРСАХ BINANCE (13.12.2026, власниця: «шукати далі») — записано ДО запуску ----------
# Журнал цього не перевіряв (спот-лабораторія AI дивилась на «ікси» і роки, не на вік монети на ф'ючерсах).
# Монети: усі USDT-ф'ючерси з архіву Binance, перша годинна свічка яких з 01.11.2023 (тобто справжній новий лістинг, історія ≥ 2 місяців до 2024).
# Сигнал: через D днів після першої свічки (D = 1, 3, 7, 14) — вхід за відкриттям години. Напрям: SHORT (нові монети після лістингу дешевшають) і для контролю LONG.
# Умова-варіант: «уже злетіла» (ціна вища за ціну першої свічки на 20%+) або «уже впала» (нижча на 20%+), або будь-яка.
# Стоп = s × ATR(24 год), s = 2, 4, 6; ціль = t × стоп, t = 1, 2, 3; вихід за часом 72 / 168 / 336 год. Ризик $10, комісія + проковзування, фандинг 0,03%/добу.
# Протокол той самий: варіант обираємо на 2024 (≥20 угод), сім'я проходить, якщо в 2025 у плюсі; 2026 — перевірка; «наживо» 2025–26 з вибором лише на минулих роках.
pr("\n=== v49 НОВІ ЛІСТИНГИ ===")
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
    for side in (-1, 1):
        pr(f"  --- {'SHORT' if side < 0 else 'LONG'} ---")
        for D in (1, 3, 7, 14):
            for cond in ("будь-яка", "уже злетіла 20%+", "уже впала 20%+"):
                ks = [k for k in RES if k[0] == D and k[1] == cond and k[2] == side]
                ok = [k for k in ks if all(ys(RES[k], y)[1] > 0 and ys(RES[k], y)[0] >= 10 for y in (2024, 2025, 2026))]
                b = max(ks, key=lambda k: ys(RES[k], 2024)[1] if ys(RES[k], 2024)[0] >= 20 else -1e9)
                st = [ys(RES[b], y) for y in (2024, 2025, 2026)]
                pr(f"    {D} дн · {cond}: найкращий за 2024 [{nm9(b)}] · " + " · ".join(f"{y}: {n} угод ${u:+.0f} {w:.0f}%" for y, (n, u, w) in zip((2024, 2025, 2026), st))
                   + f" · варіантів у плюсі всі 3 роки: {len(ok)} з {len(ks)}")
    def pick(years, side=None):
        best = None
        for k, x in RES.items():
            if side is not None and k[2] != side: continue
            g = x[x.yr.isin(years)]
            if len(g) < 15 * len(years): continue
            if best is None or g.u.sum() > best[0]: best = (g.u.sum(), k)
        return best
    b = pick((2024,))
    if b: x = RES[b[1]]; pr(f"  ВИБІР НА 2024 (будь-який напрям): [{nm9(b[1])}] · " + " · ".join(f"{y}: {n} угод ${u:+.0f} {w:.0f}%" for y, (n, u, w) in zip((2024, 2025, 2026), [ys(x, y) for y in (2024, 2025, 2026)])))
    for side in (-1, 1, None):
        parts = []
        for Y, tr in ((2025, (2024,)), (2026, (2024, 2025))):
            bb = pick(tr, side)
            if bb: parts.append(RES[bb[1]][RES[bb[1]].yr == Y]); pr(f"    наживо {Y} ({'SHORT' if side == -1 else 'LONG' if side == 1 else 'будь-який'}): обрано [{nm9(bb[1])}]")
        if parts:
            lv = pd.concat(parts, ignore_index=True)
            pr(f"    наживо 2025–26: {len(lv)} угод ${lv.u.sum():+.0f} у плюсі {100*(lv.u > 0).mean():.0f}% · 2025 ${lv[lv.yr == 2025].u.sum():+.0f} · 2026 ${lv[lv.yr == 2026].u.sum():+.0f}")
            show(f"    як є + лістинги наживо ({'SHORT' if side == -1 else 'LONG' if side == 1 else 'будь-який'})", pd.concat([B0[["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]], lv], ignore_index=True))
    allok = sorted([k for k in RES if all(ys(RES[k], y)[1] > 0 and ys(RES[k], y)[0] >= 10 for y in (2024, 2025, 2026))], key=lambda k: -RES[k].u.sum())
    pr(f"  варіанти в плюсі кожного з трьох років: {len(allok)} з {len(RES)}")
    for k in allok[:12]:
        x = RES[k]; pr(f"    [{nm9(k)}]: {len(x)} угод ${x.u.sum():+.0f} у плюсі {100*(x.u > 0).mean():.0f}% · " + " ".join(f"{ys(x, y)[1]:+.0f}" for y in (2024, 2025, 2026)))
except Exception as exc:
    import traceback; pr(f"  v49: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v49 КІНЕЦЬ ===")

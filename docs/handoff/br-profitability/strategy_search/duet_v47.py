
# ---------- v47 ЯК ПРАЦЮВАЛО Б НАЖИВО (11.12.2026) — записано ДО запуску ----------
# Набори з v46: A = три ознаки, що були кращі і в 2025, і в 2026 (F8, F11, F17); A2 = F8 і F17 (без F11, бо він близький до вже ввімкненої «пачки»);
# C = сім, що пройшли вибір 2025. Правило щороку вчиться лише на минулих роках: 2025 ← 2024, 2026 ← 2024–2025; 2024 без змін (минулого немає).
pr("\n=== v47 НАЖИВО ===")
try:
    def learn(k, yrs_):
        tr = B0[B0.yr.isin(yrs_) & B0[k].notna()]
        ed = np.unique(np.quantile(tr[k], [0.2, 0.4, 0.6, 0.8])); mb = tr.groupby(np.digitize(tr[k].to_numpy(), ed)).unit.mean(); allm = tr.unit.mean()
        mode = None
        for kk, (ed_, sk_, hf_, bo_) in passed.items():
            if kk == k: mode = (sk_ is not None, hf_ is not None, bo_ is not None)
        sk = int(mb.idxmin()) if mode[0] and mb.min() < 0 else None; hf = int(mb.idxmin()) if mode[1] and mb.min() < 0.5 * allm else None
        bo = int(mb.idxmax()) if mode[2] and mb.max() > 1.5 * max(allm, 0.01) else None
        return ed, sk, hf, bo
    def live(keys):
        x = B0.copy(); f = np.ones(len(x)); keep = np.ones(len(x), bool)
        for Y, tr in ((2025, (2024,)), (2026, (2024, 2025))):
            ym = (x.yr == Y).to_numpy()
            for k in keys:
                ed, sk, hf, bo = learn(k, tr); b = np.where(x[k].isna(), -1, np.digitize(x[k].fillna(0).to_numpy(), ed))
                if sk is not None: keep &= ~(ym & (b == sk))
                if hf is not None: f = np.where(ym & (b == hf), np.minimum(f, 0.5), f)
                if bo is not None: f = np.where(ym & (b == bo) & (f >= 1), 1.5, f)
        nw = np.where(f < 1, x.w2 * f, np.minimum(x.w2 * f, 1.5)); x["u"] = x.unit * nw; x["w2"] = nw; return x[keep]
    for nm_, keys in (("A F8+F11+F17", ["F8", "F11", "F17"]), ("A2 F8+F17", ["F8", "F17"]), ("C усі сім", [k for k in passed]), ("F20 лише (половинний ризик)", ["F20"]), ("F8", ["F8"]), ("F17", ["F17"])):
        keys = [k for k in keys if k in passed]
        if not keys: continue
        x = live(keys); pr(f"  {nm_}: {eqline(x)}")
        pr("     " + " · ".join(f"{y}: прибуток {yrs(x)[y] - bs[y][0]:+.0f}, просадка року {ydd(x, y) - bs[y][1]:+.0f}, у плюсі {100*(x[x.yr == y].u > 0).mean():.0f}%" for y in (2024, 2025, 2026)))
    pr(f"  як є: {eqline(B0)}")
except Exception as exc:
    import traceback; pr(f"  v47: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v47 КІНЕЦЬ ===")

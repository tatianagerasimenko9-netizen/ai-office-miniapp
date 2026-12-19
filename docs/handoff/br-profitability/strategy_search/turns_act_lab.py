"""Перевірка дії: перед годинами розворотів (02–03 і 17–18 Київ) захищати прибуток угоди СВІНГ, якщо вона ≥ +1R (або ≥ +2R).
V0 тримати; V1 закрити все на закритті 01:00/16:00 Київ; V2 стоп у вхід з цієї години; V3 закрити половину. Комісія 0,10%. ГІПОТЕЗА."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); SW = pd.read_csv(sys.argv[2]); KY = 7200
D = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    d = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t")
    D[s if s.endswith("USDT") else s + "USDT"] = {k: d[k].to_numpy() for k in ("t","o","h","l","c")}
for TH in (1.0, 2.0):
  for HRS, nm in (((1, 16), "01:00 і 16:00"), ((1,), "лише 01:00"), ((16,), "лише 16:00"), ((5, 9, 12), "контроль 05/09/12")):
    res = []
    for r in SW.itertuples():
        X = D.get(r.sym)
        if X is None: continue
        t = X["t"]; k0 = int(np.searchsorted(t, r.ts)); sd = int(r.side)
        if k0 + 240 >= len(t): continue
        e = X["o"][k0]; R = e * float(r.risk_pct); sl = e - sd * R; tp = e + sd * 6 * R; fee = 0.001 * e / R
        def run(mode):
            s_ = sl; half = None
            for j in range(k0, k0 + 240):
                hi, lo, cl = X["h"][j], X["l"][j], X["c"][j]
                if (hi >= s_) if sd < 0 else (lo <= s_): x = sd * (s_ - e) / R; return (x if half is None else (half + x) / 2) - fee
                if (lo <= tp) if sd < 0 else (hi >= tp): return (6.0 if half is None else (half + 6.0) / 2) - fee
                hr = ((int(t[j]) + KY) // 3600) % 24; un = sd * (cl - e) / R
                if mode and hr in HRS and un >= TH:
                    if mode == 1: return un - fee
                    if mode == 2 and s_ == sl: s_ = e
                    if mode == 3 and half is None: half = un
            un = sd * (X["c"][k0 + 239] - e) / R; return (un if half is None else (half + un) / 2) - fee
        res.append((pd.to_datetime(r.ts, unit="s").year, run(0), run(1), run(2), run(3)))
    Q = pd.DataFrame(res, columns=["yr", "V0", "V1", "V2", "V3"]); p = Q.yr <= 2024
    print(f"\nпоріг +{TH:.0f}R, години {nm} ({len(Q)} угод, $ на угоду при $10; 22–24 | 25–26):")
    for k, lab in (("V0", "тримати"), ("V1", "закрити все"), ("V2", "стоп у вхід"), ("V3", "закрити половину")):
        print(f"  {lab:<17} ${10*Q[k].mean():+.2f} ({10*Q[k][p].mean():+.2f} | {10*Q[k][~p].mean():+.2f})")

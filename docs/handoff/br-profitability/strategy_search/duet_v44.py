
# ---------- v44 ПОВНИЙ ПЕРЕРАХУНОК ДЛЯ ВЛАСНИЦІ (11.12.2026, «Пиши, запускай») — записано ДО запуску ----------
# Усе на тих самих справжніх свічках Binance, що й база; база = «0 як тепер у боті» з v43 (B0). Рахунок $4000, ризик як у боті.
#  Q1 LONG з високою бетою (>1,3) → ризик $5 (SHORT з високою бетою вже $15).
#  Q2 пачка 6+ → ×1,5 (замість 11+).
#  Q3 СВІНГ тримати до 14 днів замість 10 (той самий стоп і ціль). Для чесного порівняння і 10, і 14 днів перераховано з часом виходу з самих свічок.
#  Q4 ІНТРАДЕЙ лімітним входом на 0,25 / 0,5 ризику кращою ціною; чекаємо 4 год (16 свічок по 15 хв); не заповнився — угоди немає;
#     якщо на свічці заповнення ціна дійшла і до стопу — рахуємо збиток (обережно).
#  Q5 поєднання пунктів v43.
pr("\n=== v44 ПОВНИЙ ПЕРЕРАХУНОК ===")
def rew(d_, w_):
    d_ = d_.copy(); unit = d_.u / d_.w2; w2_ = np.where(d_.cr >= 11, np.minimum(w_ * 1.5, 1.5), w_); d_["u"] = unit * w2_; d_["w2"] = w2_; return d_
try:
    hbk = {(src, s, int(sd), int(t)) for src, s, sd, t, u3 in zip(P0.src, P0.sym, P0.side, P0.t_in, P0.U3) if u3 == "висока >1,3"}
    mLH = np.array([(sd > 0) and ((src, s, int(sd), int(t)) in hbk) for src, s, sd, t in zip(B0.src, B0.sym, B0.side, B0.t_in)])
    g = B0[mLH]; pr(f"  Q1 LONG з високою бетою в базі: {len(g)} угод, ${g.u.sum():+.0f} разом, {100*(g.u > 0).mean():.0f}% у плюсі")
    Q1 = rew(B0, np.where(mLH, np.minimum(B0.w, .5), B0.w)); show("Q1 LONG з високою бетою → $5", Q1)
except Exception as exc:
    pr(f"  Q1: помилка {type(exc).__name__}: {exc}"); Q1 = None
try:
    d_ = B0.copy(); unit = d_.u / d_.w2; w2_ = np.where(d_.cr >= 6, np.minimum(d_.w * 1.5, 1.5), d_.w); d_["u"] = unit * w2_; d_["w2"] = w2_
    Q2 = d_; show("Q2 пачка 6+ → ×1,5 (замість 11+)", Q2)
except Exception as exc:
    pr(f"  Q2: помилка {type(exc).__name__}: {exc}"); Q2 = None
try:
    rk = {(s, int(t), int(sd)): rp for s, t, sd, rp in zip(SW.sym, SW.t_in, SW.side_f, SW.risk_pct)}
    out10, out14, keep, bad = [], [], [], 0
    for ix, r in B0[B0.src == "СВІНГ"].iterrows():
        rp = rk.get((r.sym, int(r.t_in), int(r.side)))
        if rp is None or r.sym not in H1: bad += 1; continue
        a = H1[r.sym]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; i = int(np.searchsorted(t, r.t_in))
        if i < 1 or i + 2 >= len(t) or abs(t[i] - r.t_in) > 60: bad += 1; continue
        sd = int(r.side); e = c[i - 1]; risk = e * rp; sl = e - sd * risk; tp = e + sd * 6 * risk
        R1, h1, j1 = walk2(h, l, c, i, 240, sd, e, sl, tp); R2, h2, j2 = walk2(h, l, c, i, 336, sd, e, sl, tp)
        out10.append((ix, 10 * (R1 - cost(h1, rp)) * r.w2, t[j1])); out14.append((ix, 10 * (R2 - cost(h2, rp)) * r.w2, t[j2])); keep.append(ix)
    o10 = pd.DataFrame(out10, columns=["ix", "u", "t_out"]).set_index("ix"); o14 = pd.DataFrame(out14, columns=["ix", "u", "t_out"]).set_index("ix")
    sw0 = B0.loc[keep]; same = np.isclose(sw0.u.to_numpy(), o10.u.reindex(keep).to_numpy(), atol=0.02).mean()
    pr(f"  Q3 СВІНГ у базі: {(B0.src == 'СВІНГ').sum()}, перераховано {len(keep)}, не знайдено {bad}; перевірка: 10 днів збігається з базою в {100*same:.1f}% угод")
    def put(o):
        d_ = B0.copy(); d_.loc[o.index, "u"] = o.u; d_.loc[o.index, "t_out"] = o.t_out; return d_
    show("Q3a СВІНГ 10 днів, вихід за свічками (база для порівняння)", put(o10)); show("Q3b СВІНГ до 14 днів", put(o14))
except Exception as exc:
    pr(f"  Q3: помилка {type(exc).__name__}: {exc}")
try:
    sg = {(s, int(ts_), int(sd)): (e, sl, tp) for s, ts_, sd, e, sl, tp in zip(TDS.sym, TDS.ts, TDS.side, TDS.e, TDS.sl, TDS.tp)}
    tdr = B0[B0.src == "ІНТРАДЕЙ"]; res = {k: {} for k in ("m", 0.25, 0.5)}; bad = 0
    for s, G in tdr.groupby("sym"):
        try: d = pd.read_csv(f"{CD15}/{s}/15m.csv").drop_duplicates("open_time").sort_values("open_time")
        except Exception: bad += len(G); continue
        t = d.open_time.to_numpy(float); h, l, c = (d[k].to_numpy(float) for k in ("high", "low", "close"))
        for ix, r in G.iterrows():
            q = sg.get((s, int(r.t_in), int(r.side)))
            i = int(np.searchsorted(t, r.t_in)) if q else -1
            if not q or i >= len(t) - 2 or abs(t[i] - r.t_in) > 900: bad += 1; continue
            sd = int(r.side); e, sl, tp = q; risk = sd * (e - sl); rp = risk / e
            R, how = walk(h, l, c, i, 192, sd, e, sl, tp); res["m"][ix] = 10 * (R - cost(how, rp)) * r.w2
            for k in (0.25, 0.5):
                L = e - sd * k * risk; fill = None
                for j in range(i, min(len(c), i + 16)):
                    if (h[j] >= tp) if sd > 0 else (l[j] <= tp): break
                    if (l[j] <= L) if sd > 0 else (h[j] >= L): fill = j; break
                if fill is None: continue
                r2 = abs(L - sl) / L
                if (l[fill] <= sl) if sd > 0 else (h[fill] >= sl): res[k][ix] = 10 * (-1.0 - cost("sl", r2)) * r.w2; continue
                R2, h2 = walk(h, l, c, fill + 1, 192 - (fill - i), sd, L, sl, tp); res[k][ix] = 10 * (R2 - cost(h2, r2)) * r.w2
    mm = pd.Series(res["m"]); same = np.isclose(tdr.u.reindex(mm.index).to_numpy(), mm.to_numpy(), atol=0.02).mean()
    pr(f"  Q4 ІНТРАДЕЙ у базі: {len(tdr)}, перераховано {len(mm)}, не знайдено {bad}; перевірка: ринковий вхід збігається з базою в {100*same:.1f}% угод")
    for k in (0.25, 0.5):
        sr = pd.Series(res[k]); d_ = B0.drop(index=[x for x in tdr.index if x not in sr.index]).copy(); d_.loc[sr.index, "u"] = sr
        g = d_[d_.src == "ІНТРАДЕЙ"]; pr(f"  Q4 ліміт {k}: заповнилось {len(sr)} з {len(mm)} ({100*len(sr)/max(1, len(mm)):.0f}%), ІНТРАДЕЙ ${g.u.sum():+.0f}, {100*(g.u > 0).mean():.0f}% у плюсі (ринком ${mm.sum():+.0f}, {100*(mm > 0).mean():.0f}%)")
        show(f"Q4 ІНТРАДЕЙ лімітом на {k} ризику, чекати 4 год", d_)
except Exception as exc:
    pr(f"  Q4: помилка {type(exc).__name__}: {exc}")
try:
    mTs = pd.Series(mT, index=B0.index)
    if P1 is not None:
        d_ = P1.copy(); show("Q5a P1 + P3 (суддя і ⭐ TOP ІНТРАДЕЙ)", scale(d_, mTs.loc[d_.index].to_numpy(), 1.5))
        show("Q5b P1 + P6 (суддя і не більше 20 в один бік)", cap20(P1))
        d2 = scale(d_, mTs.loc[d_.index].to_numpy(), 1.5); show("Q5c P1 + P3 + P6", cap20(d2))
        if os.path.exists(CP): show("Q5d P1 + P3 + P2 (докупівля)", pd.concat([d2[cols + ["w2"]], AD[cols + ["w2"]]]))
    show("Q5e P3 + P6", cap20(P3))
except Exception as exc:
    pr(f"  Q5: помилка {type(exc).__name__}: {exc}")
pr("=== v44 КІНЕЦЬ ===")

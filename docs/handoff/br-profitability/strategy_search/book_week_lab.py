"""Звіт стакану №2 (журнал GE): той самий тест, що EO. Вхід: JSON-файли з рядками SYM|ts|mid|B p:u;...|A p:u;..."""
import json, sys, numpy as np, random, collections
snap = collections.defaultdict(list)
for f in sys.argv[1:]:
    d = json.load(open(f))[0]["d"]
    for ln in d.split("\n"):
        s, ts, mid, b, a = ln.split("|")
        if not mid: continue
        pw = lambda x: [(float(p), float(u)) for p, u in (q.split(":") for q in x.split(";") if q)]
        snap[s].append((int(ts), float(mid), pw(b), pw(a)))
print("1. ЗАПИС: знімків з 672 можливих:", ", ".join(f"{s.replace('USDT','')} {len(v)}" for s, v in sorted(snap.items())))
random.seed(7)
def test(side):
    ev = []; 
    for s, L in snap.items():
        L.sort(); ts = np.array([x[0] for x in L]); m = np.array([x[1] for x in L])
        for i in range(len(L)):
            j = np.searchsorted(ts, ts[i] - 4 * 3600)
            if j >= i or ts[i] - ts[j] > 4.5 * 3600: continue
            ch = m[i] / m[j] - 1
            if (side == "B" and ch > -0.02) or (side == "A" and ch < 0.02): continue
            W = L[i][2] if side == "B" else L[i][3]
            W = [w for w in W if (w[0] < m[i] if side == "B" else w[0] > m[i])]
            if not W: continue
            wp, wu = max(W, key=lambda w: w[1]); edge = min(w[0] for w in W) if side == "B" else max(w[0] for w in W)
            cp = random.uniform(edge, m[i]) if side == "B" else random.uniform(m[i], edge)
            def run(lv):
                k = i + 1; touched = False
                while k < len(L) and ts[k] - ts[i] <= 24 * 3600:
                    x = m[k]
                    if not touched:
                        if (x <= lv * 1.0005) if side == "B" else (x >= lv * 0.9995): touched = True
                    else:
                        if (x >= lv * 1.005) if side == "B" else (x <= lv * 0.995): return "held"
                        if (x <= lv * 0.995) if side == "B" else (x >= lv * 1.005): return "broke"
                    k += 1
                return "touch" if touched else "no"
            ev.append((s, ts[i] // 86400, wu, abs(wp / m[i] - 1), run(wp), run(cp)))
    return ev
for side, nm in (("B", "Падіння ≥ 2% за 4 год — найбільша заявка на КУПІВЛЮ"), ("A", "Ріст ≥ 2% за 4 год — найбільша заявка на ПРОДАЖ")):
    E = test(side)
    if not E: print(f"\n{nm}: подій 0"); continue
    t1 = sum(e[4] != "no" for e in E); h1 = sum(e[4] == "held" for e in E); t2 = sum(e[5] != "no" for e in E); h2 = sum(e[5] == "held" for e in E)
    print(f"\n2. {nm}: подій {len(E)} ({len(set(e[0] for e in E))} монет, {len(set(e[1] for e in E))} днів) · заявка ≈ ${np.median([e[2] for e in E])/1e6:.1f} млн, {100*np.median([e[3] for e in E]):.1f}% від ціни")
    print(f"   заявка: торкнулась {t1}, втримала {h1} ({100*h1/max(t1,1):.0f}%) · контроль: торкнулась {t2}, втримала {h2} ({100*h2/max(t2,1):.0f}%)")
# 3. знімання
for side, nm in (("B", "купівлю"), ("A", "продаж")):
    near = gone = arrived = stayed = 0
    for s, L in snap.items():
        for i in range(len(L) - 1):
            m = L[i][1]; W = sorted(L[i][2] if side == "B" else L[i][3], key=lambda w: -w[1])[:3]
            nxt = L[i + 1]; Wn = nxt[2] if side == "B" else nxt[3]
            if nxt[0] - L[i][0] > 1200: continue
            for wp, wu in W:
                if abs(wp / m - 1) >= 0.003: continue
                reached = (nxt[1] <= wp) if side == "B" else (nxt[1] >= wp)
                present = any(abs(p / wp - 1) <= 0.001 for p, _ in Wn)
                if reached: arrived += 1; stayed += present
                else: near += 1; gone += not present
    print(f"3. Заявки на {nm} ближче 0,3% (топ-3): зникли до підходу ціни {gone} з {near} ({100*gone/max(near,1):.0f}%); коли ціна дійшла — лишились {stayed} з {arrived} ({100*stayed/max(arrived,1):.0f}%)")

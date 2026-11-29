"""READ-ONLY. «ЖИТТЯ СИГНАЛУ»: що робить ціна ПІСЛЯ нашого сигналу, хвилина за хвилиною, і чим угоди, що дійшли до цілі, відрізняються від тих, що вибило стопом
(29.11.2026, завдання власниці: «ціна не йде одразу, топчеться, йде проти — що відбувається; яка точка неповернення; у чому помилка, коли вибило стоп»).
Записано ДО запуску. Числа — ГІПОТЕЗА (наша автоматизація). Нічого не вмикає.
СИГНАЛИ — за живими правилами Офісу, відтворені на історії з хвилинних свічок Binance, 42 наші монети, 2020–2026:
  СВІНГ  (office_td/swing.signals: H4, пробій 20 свічок / RSI2 / Боллінджер за трендом MA200; стоп 3 ATR; ціль 6R; до 10 діб; одна угода на монету)
  ПРОБІЙ (office_td/impulse.detect: H1, рівень 240 год, ривок ≥ 4 ATR за 6 год; стоп за 3 барами; ціль 2R; до 3 діб)
Результат рахується по ХВИЛИНКАХ; у спірній хвилині стоп першим. Ризик $10, комісія 0,10%. Періоди: P1 2020–21, P2 2022–23, P3 2024–26.
ЩО МІРЯЄМО
 A. ОДРАЗУ ПІСЛЯ ВХОДУ: що було раніше — +0,25R чи −0,25R (і ±0,5R); наскільки глибоко ціна ходила ПРОТИ у тих угодах, що потім дійшли до цілі («струс»);
    через скільки годин виграшна угода востаннє була нижче ціни входу («точка неповернення»).
 B. СТАН НА КОНТРОЛЬНИХ ТОЧКАХ (1, 4, 12, 24, 48 год після входу; угода ще жива): де зараз ціна (нижче −0,5R / −0,5…0 / 0…+0,5 / +0,5…+1 / вище +1R) →
    скільки з таких доходять до цілі і що вигідніше: ТРИМАТИ чи ЗАКРИТИ ЗАРАЗ.
 C. ПОВЕДІНКА в перші години (СВІНГ — 4 год, ПРОБІЙ — 1 год): скільки разів ціна перетнула ціну входу («топчеться»); об'єм проти середнього за добу до сигналу;
    хто тисне (частка ринкових угод у наш бік); що зробив BTC; розмах у R.
 D. ЧОМУ ВИБИЛО СТОП: (1) угода жодного разу не була в плюсі ≥ 0,25R; (2) була в плюсі ≥ 1R і розвернулась; (3) після стопа ціна за час угоди все одно дійшла до цілі («вибили і пішли»);
    (4) BTC за час угоди пішов проти більш ніж на 2%.
 E. ПРАВИЛА, які з цього випливають, проти «як зараз»:
    E1 вхід із підтвердженням: входимо лише коли ціна пройшла +0,25R (або +0,5R) у наш бік протягом 24 год; стоп і ціль — ті самі ЦІНИ;
    E2 повторний вхід після стопа: якщо протягом 3 діб хвилинка закрилась назад за ціною входу — входимо знову, стоп за крайньою точкою після стопа (−0,05R), ціль — та сама ціна;
    E3 стоп у нуль після +1R (і після +2R);
    E4 вихід за часом: якщо через N годин (4/12/24/48) угода в мінусі — закрити.
 «ПРАЦЮЄ» = краще за «як зараз» у КОЖНОМУ з трьох періодів (у кожному ≥ 100 угод).
ДОПОВНЕННЯ (29.11.2026, після першого запуску; записано ДО другого запуску). Перший запуск показав: у перші години після входу об'єм, «хто тисне» і BTC відрізняють сильні угоди від слабких.
 Але частина цього плюса вже «з'їдена» рухом ціни за ці години. Тому перевіряємо чесно, від ціни НА МОМЕНТ РІШЕННЯ (СВІНГ — через 4 год, ПРОБІЙ та ІНТРАДЕЙ — через 1 год; угода ще жива):
 F. k = скільки з трьох умов виконано: BTC за цей час пішов у наш бік (> 0) · частка ринкових угод у наш бік ≥ 50% · об'єм ≥ 1,2× від доби до сигналу.
    F1 «ДОКУПИТИ»: як зараз + друга угода за поточною ціною (стоп і ціль — ті самі ЦІНИ, ризик $10 від нової ціни), якщо k = 3 (і окремо k ≥ 2);
    F2 «ПІЗНІЙ ВХІД»: не входити одразу; увійти через 4 год (1 год) лише якщо k ≥ 2 (окремо k = 3); інакше пропуск;
    F3 «ВИЙТИ»: як зараз, але закрити за поточною ціною, якщо k = 0.
 G. Те саме ДО входу (щоб не чекати): BTC за 4 год і 24 год до сигналу в наш бік; частка ринкових угод і об'єм за 4 год до сигналу. Фільтр «брати лише якщо…» проти «як зараз».
 «ПРАЦЮЄ» — як вище: краще за «як зараз» у кожному з трьох періодів (для F1 — докупівля в плюсі в кожному періоді).
ДОПОВНЕННЯ 2 (29.11.2026, питання власниці: «біткоїн зупинився на своєму рівні — це ж треба використовувати у веденні угоди: фіксувати чи добирати»). Записано ДО запуску.
 H. ПОДІЯ: під час нашої угоди BTC на годинному графіку ВПЕРШЕ за день торкнувся своєї сильної денної зони Офісу (office_day_levels.find_levels за минулими днями; зони з touch ≥ 10 або w ≥ 3):
      «СТІНА ПОПЕРЕДУ» — BTC дійшов до зони в бік нашої угоди (ми в LONG, BTC підійшов знизу до опору; ми в SHORT — зверху до підтримки);
      «СТІНА ПОЗАДУ»   — BTC дійшов до зони проти нашої угоди (ми в LONG, BTC впав до підтримки; ми в SHORT — виріс до опору).
    Момент рішення — закриття тієї години. Беремо першу таку подію за угоду. Порівнюємо: ТРИМАТИ / ЗАКРИТИ ЗАРАЗ / ДОКУПИТИ за поточною ціною (стоп і ціль — ті самі ціни).
    Окремо: угода в цей момент у плюсі чи в мінусі. «ПРАЦЮЄ» — різниця одного знака в усіх трьох періодах (n ≥ 100 у кожному).
ДОПОВНЕННЯ 3 (29.11.2026, питання власниці: «заходити не на $10 одразу, а $5 + докупити $5 — який прибуток і втрата; чи завжди дають докупити; якщо ціна повертається — фіксувати частину?»). Записано ДО запуску.
 I. ВАРІАНТИ ВХОДУ (ризик у $ — відстань до того самого стопа; стоп і ціль — ті самі ЦІНИ). Для кожного: $ на сигнал, середній ризик, $ на місяць, найглибша просадка, найгірший місяць, на $1 ризику.
    V0 як зараз $10 · V1 лише $5 · V2 $5 + $5 через 4 год (1 год для ПРОБОЮ/ІНТРАДЕЮ) завжди · V3 $5 + $5 якщо 3 з 3 · V4 $5 + $5 якщо ≥ 2 з 3 ·
    V5 $5 + $5 лімітом на відкаті −0,25R · V6 … на відкаті −0,5R · V7 $5 + $5 коли ціна пройшла +0,5R · V8 … +1R · V9 $10 + $5 якщо 3 з 3.
    Для докупівель: як часто вдається докупити (частка сигналів) і результат самої докупівлі.
 J. ФІКСАЦІЯ ЧАСТИНИ: як часто угода, що була в плюсі +0,5R / +1R / +2R / +3R, потім ПОВЕРТАЄТЬСЯ до ціни входу; варіанти: половину закрити на +1R / +2R / +3R, решту до цілі;
    половину на +1R і стоп решти в нуль. Проти «як зараз».
 «КРАЩЕ» = більше $ на сигнал, ніж V0, у кожному з трьох періодів; окремо показуємо, що дає меншу просадку на $1 прибутку.
ДОПОВНЕННЯ 4 (29.11.2026, питання власниці: «ціна пройшла +$10 — зафіксувала більшу частину; якщо ціна повернулась до входу — добрала назад. Який прибуток?»). Записано ДО запуску.
 K. ЗАФІКСУВАТИ І ДОБРАТИ НАЗАД. На +1R (або +2R) закриваємо частку f позиції; якщо потім ціна повертається до ціни входу — купуємо знову частку a за ціною входу (стоп і ціль ті самі; за докупівлю платимо комісію ще раз).
    K1 f=70%, без добору · K2 f=70%, добір 70% (знову повна позиція) · K3 f=70%, добір на повні $10 (разом 1,3 позиції) · K4 f=100%, добір 100% · K5 те саме що K2, але на +2R · K6 f=50%, добір 50%.
    Проти «як зараз». «КРАЩЕ» = більше $ на сигнал у кожному з трьох періодів.
ДОПОВНЕННЯ 5 (29.11.2026, гіпотеза власниці: «сигнали ІНТРАДЕЙ, що прийшли одночасно з сигналом самого біткоїна, коли біткоїн стоїть на своїй підлозі/стелі, підсилюються біткоїном — це і є скальп від рівня»). Записано ДО запуску.
 L. Лише ІНТРАДЕЙ. Ознаки В МОМЕНТ сигналу:
    «пачка»        скільки сигналів ІНТРАДЕЙ у той самий бік прийшло за ±20 хв (1 / 2–3 / 4+);
    «з біткоїном»  серед них є сигнал по BTC у той самий бік (±30 хв); «з ефіром» — те саме по ETH (уточнення власниці: «там не лише біткоїн, там і ефір»); «обидва» — і BTC, і ETH;
    «BTC на рівні» за останні 4 год BTC торкнувся сильної денної зони Офісу ПОЗАДУ нас (LONG — підтримки зверху; SHORT — опору знизу);
    «BTC на місцевій підлозі/стелі» за останні 4 год мінімум (максимум) години BTC був у межах 0,3% від ДВОХ і більше попередніх розворотів за 10 діб (розворот = найнижча/найвища година серед ±3);
    «BTC уперся попереду» те саме, але рівень ПОПЕРЕДУ (LONG — опір/стеля).
    Окремо в поєднанні з «BTC за добу проти нас > 2%» (червоний фільтр) і «проти нас 0–2%» (жовтий).
    «ПРАЦЮЄ» = краще за всі сигнали в кожному з років 2024, 2025, 2026 (n ≥ 50 у кожному).
ДОПОВНЕННЯ 6 (29.11.2026, питання власниці: «що може врятувати депозит — перевір, прожени»). Записано ДО запуску.
 M. ДЕПОЗИТ: усі три стратегії разом на спільному відрізку 2024–2026 (ІНТРАДЕЙ є лише там), ризик $10 на сигнал, депозит $4 000. Угоди впорядковані за часом ЗАКРИТТЯ.
    Для кожного набору правил: $ на місяць · найглибша просадка ($ і % депозиту) · найгірший день · найгірший місяць · найдовша серія стопів поспіль · скільки угод відкрито одночасно (найбільше і зазвичай).
    P0 усе як є · P1 ІНТРАДЕЙ без «червоних» (BTC за добу проти > 2%) · P2 = P1 і без великої пачки (4+ монет або BTC разом з ETH) · P3 = P2 + СВІНГ і ПРОБІЙ лише ср–пт ·
    P4 = P2 + СВІНГ лише коли BTC за добу за нас · P5 = P2 + СВІНГ ср–пт І BTC за нас · P6 = P2 + СВІНГ: $10 коли BTC за нас, $5 коли проти ·
    P7 = P3 + ІНТРАДЕЙ лише ввечері 16–24 Київ · P8 = P2 + не більше 6 відкритих угод одночасно (нові пропускаємо) · P9 = P3 + не більше 6 одночасно.
    «РЯТУЄ ДЕПОЗИТ» = просадка менша за P0 щонайменше на третину, а $ на місяць не менші за P0.
Використання: signal_life_lab.py rows OUT.csv SYM,...  |  signal_life_lab.py report DIR"""
import io, os, sys, zipfile, urllib.request, urllib.error, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
FEE = 0.001; CPS = (60, 240, 720, 1440, 2880)


def fetch(sym):
    def get(ym):
        url = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/1m/{sym}-1m-{ym}.zip"
        for a in range(5):
            try: raw = urllib.request.urlopen(url, timeout=120).read(); break
            except urllib.error.HTTPError as e:
                if e.code == 404: return None
                time.sleep(3 * (a + 1))
            except Exception: time.sleep(3 * (a + 1))
        else: return None
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, usecols=[0, 1, 2, 3, 4, 5, 9], names=["t", "o", "h", "l", "c", "v", "tb"], dtype=str)
        x = x[x.t.str.isdigit()].astype(float); x["t"] = np.where(x.t > 1e11, x.t // 1000, x.t)
        return x
    yms = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    with ThreadPoolExecutor(8) as ex: parts = [p for p in ex.map(get, yms) if p is not None]
    return pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True) if parts else None


def agg(d, sec, need):
    g = d.groupby(d.t // sec * sec).agg(n=("c", "size"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index()
    return g[g.n >= need].reset_index(drop=True)


def atr(h, l, c):
    pc = np.r_[c[0], c[:-1]]; return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()


def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def ev(s):
    s = np.nan_to_num(s.astype(float)) > 0; return s & ~np.r_[False, s[:-1]]


def sw_signals(g):
    t, h, l, c = (g[k].to_numpy(float) for k in ("t", "h", "l", "c")); S = pd.Series
    m200 = S(c).rolling(200).mean().to_numpy(); up, dn = c > m200, c < m200
    hi20 = S(h).rolling(20).max().shift(1).to_numpy(); lo20 = S(l).rolling(20).min().shift(1).to_numpy(); r2 = rsi(c, 2); mb = S(c).rolling(20).mean().to_numpy(); sb = S(c).rolling(20).std().to_numpy()
    rules = {"пробій": (ev(c > hi20) & up, ev(c < lo20) & dn), "повернення": (ev((r2 < 10) & up) | ev((c < mb - 2 * sb) & up), ev((r2 > 90) & dn) | ev((c > mb + 2 * sb) & dn))}
    A = atr(h, l, c); out = []
    for i in range(230, len(c)):
        if not A[i] > 0: continue
        for arm, (L_, S_) in rules.items():
            sd = 1 if L_[i] else (-1 if S_[i] else 0)
            if sd: out.append((t[i] + 14400, sd, c[i], c[i] - sd * 3 * A[i], c[i] + sd * 18 * A[i], arm)); break
    return out


def im_signals(g):
    t, h, l, c = (g[k].to_numpy(float) for k in ("t", "h", "l", "c")); n = len(c); A = atr(h, l, c); out = []
    for side in (1, -1):
        H, L, C = (h, l, c) if side > 0 else (-l, -h, -c)
        lvl = pd.Series(H).rolling(240).max().shift(1).to_numpy(); brk = (C > lvl) & (lvl == lvl); last = -10 ** 9; set_i = 0
        for i in range(300, n):
            if lvl[i] != lvl[i - 1]: set_i = i - 1
            if not brk[i]: continue
            ok = (i - last > 24) and (i - set_i >= 12) and A[i] > 0 and (C[i] - C[i - 6]) / A[i] >= 4.0; last = i
            if not ok: continue
            e = c[i]; slT = L[i - 2:i + 1].min() - 0.1 * A[i]; sl = slT if side > 0 else -slT; rp = abs(e - sl) / e
            if 0.003 <= rp <= 0.05: out.append((t[i] + 3600, side, e, sl, e + side * 2 * abs(e - sl), "пробій"))
    return sorted(out)


def life(strat, sig, hold, W, t1, o1, h1, l1, c1, v1, tb1, btc_t, btc_c, busy_until):
    ts, sd, e, sl, tp, arm = sig
    if ts < busy_until: return None
    j0 = int(np.searchsorted(t1, ts));
    if j0 < 1500 or j0 + hold + 4400 >= len(c1) or abs(t1[j0] - ts) > 600: return None
    n = hold + 4320 + hold; n = min(n, len(c1) - j0)
    H, L, C = (h1[j0:j0 + n], l1[j0:j0 + n], c1[j0:j0 + n]) if sd > 0 else (-l1[j0:j0 + n], -h1[j0:j0 + n], -c1[j0:j0 + n]); E = e * sd; SL = sl * sd; TP = tp * sd; risk = E - SL; rp = risk / e
    if risk <= 0: return None
    st = np.nonzero(L[:hold] <= SL)[0]; tg = np.nonzero(H[:hold] >= TP)[0]; s_i = int(st[0]) if len(st) else 10 ** 9; t_i = int(tg[0]) if len(tg) else 10 ** 9
    if s_i <= t_i and s_i < 10 ** 9: out, end, R = "стоп", s_i, -1.0
    elif t_i < 10 ** 9: out, end, R = "ціль", t_i, (TP - E) / risk
    else: out, end, R = "час", hold - 1, (C[hold - 1] - E) / risk
    rh = (np.maximum.accumulate(H[:end + 1]) - E) / risk; rl = (np.minimum.accumulate(L[:end + 1]) - E) / risk; rc = (C[:end + 1] - E) / risk
    def first(arr, cond):
        k = np.nonzero(cond)[0]; return int(k[0]) if len(k) else 10 ** 9
    race = {}
    for q in (0.25, 0.5):
        a = first(rh, rh >= q); b = first(rl, rl <= -q); race[q] = 1 if a < b else (-1 if b < 10 ** 9 else 0)
    below = np.nonzero(rc < 0)[0]; last_below = int(below[-1]) if len(below) else 0
    cps = []
    for m in CPS: cps.append(float(rc[m]) if m < end else np.nan)
    w = min(W, end + 1); cw = rc[:w]; sg = np.sign(cw); sg = sg[sg != 0]; cross = int((sg[1:] != sg[:-1]).sum()) if len(sg) > 1 else 0
    vpre = v1[j0 - 1440:j0].mean(); vw = v1[j0:j0 + w].mean() / vpre if vpre > 0 else np.nan; bs = tb1[j0:j0 + w].sum() / max(v1[j0:j0 + w].sum(), 1e-12); bs = bs if sd > 0 else 1 - bs
    def btc(a, b):
        ia = int(np.searchsorted(btc_t, t1[j0] + 60 * a)); ib = int(np.searchsorted(btc_t, t1[j0] + 60 * b)); ib = min(ib, len(btc_c) - 1); ia = min(ia, ib)
        return sd * (btc_c[ib] - btc_c[ia]) / btc_c[ia]
    rngw = float(rh[w - 1] - rl[w - 1])
    # E1 підтвердження
    e1 = {}
    for q in (0.25, 0.5):
        k = first(rh, rh >= q); val = np.nan
        if k < min(1440, 10 ** 9) and k <= end:
            e2 = E + q * risk; r2 = e2 - SL; hh = H[k + 1:k + 1 + hold]; ll = L[k + 1:k + 1 + hold]; a = first(ll, ll <= SL); b = first(hh, hh >= TP)
            x = -1.0 if (a <= b and a < 10 ** 9) else ((TP - e2) / r2 if b < 10 ** 9 else (C[min(n - 1, k + hold)] - e2) / r2); val = 10 * (x - FEE * e / r2)
        e1[q] = val
    # E2 повторний вхід після стопа
    e2u = np.nan; went = np.nan
    if out == "стоп":
        went = int((H[s_i:hold] >= TP).any()) if s_i < hold else 0
        seg = C[s_i + 1:s_i + 1 + 4320]; k = first(seg, seg > E)
        if k < 10 ** 9:
            q = s_i + 1 + k; en = C[q]; sl2 = L[s_i:q + 1].min() - 0.05 * risk; r2 = en - sl2
            if r2 / abs(en) >= 0.0015 and TP - en >= r2:
                hh = H[q + 1:q + 1 + hold]; ll = L[q + 1:q + 1 + hold]; a = first(ll, ll <= sl2); b = first(hh, hh >= TP)
                x = -1.0 if (a <= b and a < 10 ** 9) else ((TP - en) / r2 if b < 10 ** 9 else (C[min(n - 1, q + hold)] - en) / r2); e2u = 10 * (x - FEE * abs(en) / r2)
    # E3 стоп у нуль
    be = {}
    for q in (1.0, 2.0):
        k = first(rh, rh >= q)
        if k >= end or k == 10 ** 9: be[q] = R
        else:
            z = np.nonzero(L[k + 1:end + 1] <= E)[0]; be[q] = 0.0 if len(z) else R
    # E4 вихід за часом
    tx = {m: (float(rc[m]) if (m < end and rc[m] < 0) else R) for m in CPS}
    def late_at(W):
        if not W < end: return np.nan
        e2 = C[W - 1]; r2 = e2 - SL
        if not (r2 / abs(e2) >= 0.0015 and TP > e2): return np.nan
        hh = H[W:W + hold]; ll = L[W:W + hold]; a = first(ll, ll <= SL); b = first(hh, hh >= TP)
        x = -1.0 if (a <= b and a < 10 ** 9) else ((TP - e2) / r2 if b < 10 ** 9 else (C[min(n - 1, W + hold - 1)] - e2) / r2); return 10 * (x - FEE * abs(e2) / r2)
    def add_px(q):                                                                           # докупівля за ціною E + q·risk, коли ціна вперше туди дійшла (до кінця угоди); $ на $10 ризику
        m = first(rl, rl <= q) if q < 0 else first(rh, rh >= q)
        if m >= end: return np.nan
        e2 = E + q * risk; r2 = e2 - SL
        if not (r2 / abs(e2) >= 0.0015 and TP > e2): return np.nan
        hh = H[m + 1:m + 1 + hold]; ll = L[m + 1:m + 1 + hold]; a = first(ll, ll <= SL); b = first(hh, hh >= TP)
        x = -1.0 if (a <= b and a < 10 ** 9) else ((TP - e2) / r2 if b < 10 ** 9 else (C[min(n - 1, m + hold)] - e2) / r2); return 10 * (x - FEE * abs(e2) / r2)
    adds = [add_px(q) for q in (-0.25, -0.5, 0.5, 1.0)]; hits = []; rets = []
    for q in (0.5, 1.0, 2.0, 3.0):
        m = first(rh, rh >= q); h_ = m < end; hits.append(int(h_)); rets.append(int(h_ and (L[m + 1:end + 1] <= E).any()))
    late = late_at(W); evk = 0; evr = np.nan; evl = np.nan
    if BTC_EV is not None:
        q = int(np.searchsorted(BTC_EV[0], t1[j0] + 60))
        if q < len(BTC_EV[0]):
            m = int((BTC_EV[0][q] - t1[j0]) // 60)
            if 1 <= m < end: evk = 1 if BTC_EV[1][q] * sd > 0 else -1; evr = float(rc[m - 1]); evl = late_at(m)
    cpw = float(rc[W - 1]) if W < end else np.nan
    vp = v1[j0 - 240:j0].mean() / vpre if vpre > 0 else np.nan; bp = tb1[j0 - 240:j0].sum() / max(v1[j0 - 240:j0].sum(), 1e-12); bp = bp if sd > 0 else 1 - bp
    y = pd.Timestamp(ts, unit="s").year
    return (strat, arm, sd, int(ts), y, rp, out, R, end, float(rh[-1]), float(rl[-1]), float(rl[:t_i + 1].min()) if out == "ціль" else np.nan, last_below, race[0.25], race[0.5], *cps, cross, vw, bs, btc(0, w), btc(0, end), rngw,
            e1[0.25], e1[0.5], e2u, went, be[1.0], be[2.0], *[tx[m] for m in CPS], late, cpw, btc(-240, 0), btc(-1440, 0), bp, vp, evk, evr, evl, *adds, *hits, *rets), ts + 60 * (end + 1)


COLS = ["strat", "arm", "side", "ts", "year", "rp", "out", "R", "end", "mfe", "mae", "mae_win", "last_below", "race25", "race50", "cp1", "cp4", "cp12", "cp24", "cp48", "cross", "volw", "buyw", "btcw", "btc_all", "rngw",
        "e1_25", "e1_50", "e2", "went", "be1", "be2", "tx1", "tx4", "tx12", "tx24", "tx48", "late", "cpw", "btc_p4", "btc_p24", "buy_pre", "vol_pre", "evk", "evr", "evl", "add_m25", "add_m50", "add_p50", "add_p100", "hit05", "hit1", "hit2", "hit3", "ret05", "ret1", "ret2", "ret3"]
BTC_EV = None


def btc_events(b):
    """(час закриття години, +1 = BTC підійшов знизу до опору / -1 = зверху до підтримки)"""
    sys.path.insert(0, os.environ.get("LIFE_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
    import office_day_levels as ol
    gd = b.groupby(b.t // 86400 * 86400).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); gh = b.groupby(b.t // 3600 * 3600).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index()
    days = [{"t": float(a), "h": float(x), "l": float(y), "c": float(z)} for a, x, y, z in zip(gd.t, gd.h, gd.l, gd.c)]; th, hh, lh, ch = (gh[k].to_numpy(float) for k in ("t", "h", "l", "c")); T = []; K = []
    for di in range(60, len(days)):
        lv = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]; a = int(np.searchsorted(th, days[di]["t"])); e = int(np.searchsorted(th, days[di]["t"] + 86400)); done = set()
        for i in range(max(a, 1), e):
            for zi, z in enumerate(lv):
                k = 1 if (ch[i - 1] < z["lo"] and hh[i] >= z["lo"]) else (-1 if (ch[i - 1] > z["hi"] and lh[i] <= z["hi"]) else 0)
                if k and (zi, k) not in done: done.add((zi, k)); T.append(th[i] + 3600); K.append(k)
    o = np.argsort(T); return np.array(T)[o], np.array(K)[o]


def btc_local(b):
    """Місцеві підлоги/стелі BTC: година, чий мінімум (максимум) у межах 0,3% від ≥ 2 попередніх розворотів за 240 год. (час закриття години, -1 підлога / +1 стеля)"""
    gh = b.groupby(b.t // 3600 * 3600).agg(h=("h", "max"), l=("l", "min")).reset_index(); th, hh, lh = (gh[k].to_numpy(float) for k in ("t", "h", "l")); n = len(th); T = []; K = []
    pl = np.array([i >= 3 and i + 3 < n and lh[i] == lh[i - 3:i + 4].min() for i in range(n)]); ph = np.array([i >= 3 and i + 3 < n and hh[i] == hh[i - 3:i + 4].max() for i in range(n)])
    for i in range(250, n):
        a = np.nonzero(pl[i - 240:i - 3])[0] + i - 240                                       # розворот відомий лише через 3 год після нього
        if len(a) and (abs(lh[a] / lh[i] - 1) <= 0.003).sum() >= 2: T.append(th[i] + 3600); K.append(-1)
        a = np.nonzero(ph[i - 240:i - 3])[0] + i - 240
        if len(a) and (abs(hh[a] / hh[i] - 1) <= 0.003).sum() >= 2: T.append(th[i] + 3600); K.append(1)
    return np.array(T), np.array(K)

if sys.argv[1] == "rows":
    out = sys.argv[2]; syms = sys.argv[3].split(","); b = fetch("BTCUSDT"); btc_t = b.t.to_numpy(); btc_c = b.c.to_numpy(); BTC_EV = btc_events(b); print("подій BTC біля рівня:", len(BTC_EV[0]), flush=True); del b; first_ = True
    for s in syms:
        t0 = time.time(); d = fetch(s)
        if d is None or len(d) < 400000: print(s, "нема даних"); continue
        t1, o1, h1, l1, c1, v1, tb1 = (d[k].to_numpy(float) for k in ("t", "o", "h", "l", "c", "v", "tb")); rows = []
        for strat, sigs, hold, W in (("СВІНГ", sw_signals(agg(d, 14400, 200)), 14400, 240), ("ПРОБІЙ", im_signals(agg(d, 3600, 50)), 4320, 60)):
            busy = 0
            for sig in sigs:
                r = life(strat, sig, hold, W, t1, o1, h1, l1, c1, v1, tb1, btc_t, btc_c, busy if strat == "СВІНГ" else 0)
                if r: rows.append((s,) + r[0]); busy = r[1]
        x = pd.DataFrame(rows, columns=["sym"] + COLS); x.to_csv(out, mode="w" if first_ else "a", header=first_, index=False); first_ = False
        print(s, len(x), x.groupby("strat").size().to_dict(), f"{time.time() - t0:.0f}s", flush=True)
    sys.exit(0)

if sys.argv[1] == "tdrows":
    out = sys.argv[2]; G = pd.read_csv(sys.argv[3]); b = fetch("BTCUSDT"); btc_t = b.t.to_numpy(); btc_c = b.c.to_numpy(); BTC_EV = btc_events(b); LOC = btc_local(b); del b; rows = []
    def near(ev, ts, kind):
        a = int(np.searchsorted(ev[0], ts - 14400)); e = int(np.searchsorted(ev[0], ts, side="right")); return int((ev[1][a:e] == kind).any())
    def extra(q):
        w = G[(G.side == q.side) & (abs(G.ts - q.ts) <= 1200)]; wb = G[(G.side == q.side) & (abs(G.ts - q.ts) <= 1800) & (G.sym == "BTCUSDT")]; we = G[(G.side == q.side) & (abs(G.ts - q.ts) <= 1800) & (G.sym == "ETHUSDT")]; sd = int(q.side)
        return (int(len(we) > 0), int(w.sym.nunique()), int(len(wb) > 0), near(BTC_EV, q.ts, -sd), near(LOC, q.ts, -sd), int(near(BTC_EV, q.ts, sd) or near(LOC, q.ts, sd)))
    for s, g in G.groupby("sym"):
        d = fetch(s); t1, o1, h1, l1, c1, v1, tb1 = (d[k].to_numpy(float) for k in ("t", "o", "h", "l", "c", "v", "tb"))
        for q in g.sort_values("ts").itertuples():
            r = life("ІНТРАДЕЙ", (q.ts, int(q.side), q.e, q.sl, q.tp, "модель"), 2880, 60, t1, o1, h1, l1, c1, v1, tb1, btc_t, btc_c, 0)
            if r: rows.append((s,) + r[0] + extra(q))
        print(s, len(g), flush=True)
    pd.DataFrame(rows, columns=["sym"] + COLS + ["cl_eth", "cl_n", "cl_btc", "btc_lv", "btc_loc", "btc_ahead"]).to_csv(out, index=False); sys.exit(0)

DIR = sys.argv[2]; X = pd.concat([pd.read_csv(f"{DIR}/{f}") for f in sorted(os.listdir(DIR)) if ".csv" in f], ignore_index=True)
X["P"] = np.where(X.year <= 2021, "P1", np.where(X.year <= 2023, "P2", "P3")); X.loc[X.strat == "ІНТРАДЕЙ", "P"] = X.year.map({2024: "P1", 2025: "P2", 2026: "P3"})   # ІНТРАДЕЙ: модель навчена до 2023, тому періоди = роки 2024 | 2025 | 2026
X["u"] = 10 * (X.R - FEE / X.rp); PS = ("P1", "P2", "P3")
def per(x, col="u"): return " | ".join(f"{x[x.P == p][col].mean():+.2f} ({(x.P == p).sum()})" if (x.P == p).sum() >= 30 else f"— ({(x.P == p).sum()})" for p in PS)
def winp(x): return f"{100 * (x.out == 'ціль').mean():.0f}%"
for strat, T in X.groupby("strat", sort=False):
    W = T[T.out == "ціль"]; S = T[T.out == "стоп"]; months = (T.ts.max() - T.ts.min()) / 86400 / 30.4
    print(f"\n################ {strat}: угод {len(T)} ({len(T)/months:.0f}/міс на 42 монетах) · до цілі {winp(T)} · стоп {100*len(S)/len(T):.0f}% · за часом {100*(T.out=='час').mean():.0f}% · $ на угоду {T.u.mean():+.2f} · по періодах P1 | P2 | P3: {per(T)}")
    print("== A. ОДРАЗУ ПІСЛЯ ВХОДУ")
    for q, col in ((0.25, "race25"), (0.5, "race50")):
        a = T[T[col] == 1]; b = T[T[col] == -1]
        print(f"  спершу +{q}R (пішла одразу в наш бік): {100*len(a)/len(T):.0f}% угод → до цілі {winp(a)}, ${a.u.mean():+.2f} [{per(a)}]   ||   спершу −{q}R (пішла проти): {100*len(b)/len(T):.0f}% → до цілі {winp(b)}, ${b.u.mean():+.2f} [{per(b)}]")
    print("  угоди, що ДІЙШЛИ ДО ЦІЛІ — наскільки глибоко перед цим ходили проти нас: " + " · ".join(f"{nm} {100*((W.mae_win <= lo) & (W.mae_win > hi)).mean():.0f}%" for nm, lo, hi in (("майже не ходили (до −0,1R)", 9, -0.1), ("−0,1…−0,25R", -0.1, -0.25), ("−0,25…−0,5R", -0.25, -0.5), ("−0,5…−0,75R", -0.5, -0.75), ("глибше −0,75R", -0.75, -9))))
    lb = W.last_below / 60; print(f"  «точка неповернення» виграшних: востаннє нижче входу — медіана {lb.median():.1f} год; у 25% — до {lb.quantile(.25):.1f} год; у 75% — до {lb.quantile(.75):.1f} год; у 90% — до {lb.quantile(.9):.1f} год. До цілі в середньому {W.end.median()/60:.0f} год.")
    print(f"  угоди, що ВИБИЛО СТОПОМ: найкращий плюс перед стопом — медіана {S.mfe.median():+.2f}R; стоп у середньому через {S.end.median()/60:.0f} год")
    print("== B. СТАН НА КОНТРОЛЬНИХ ТОЧКАХ (угода ще жива): до цілі / ТРИМАТИ $ / ЗАКРИТИ ЗАРАЗ $ [різниця «тримати − закрити» по періодах]")
    for m, col in zip(CPS, ("cp1", "cp4", "cp12", "cp24", "cp48")):
        for nm, lo, hi in (("нижче −0,5R", -99, -0.5), ("−0,5…0", -0.5, 0), ("0…+0,5R", 0, 0.5), ("+0,5…+1R", 0.5, 1), ("вище +1R", 1, 99)):
            x = T[(T[col] > lo) & (T[col] <= hi)]
            if len(x) < 100: continue
            x = x.assign(d=10 * (x.R - x[col])); print(f"  через {m//60:2d} год · {nm:12s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) до цілі {winp(x)} · стоп {100*(x.out=='стоп').mean():.0f}% · тримати {x.u.mean():+.2f} · закрити {(10*(x[col]-FEE/x.rp)).mean():+.2f} [{per(x, 'd')}]")
    print("== C. ПОВЕДІНКА В ПЕРШІ ГОДИНИ")
    for nm, col, edges, labs in (("перетинів ціни входу (топчеться)", "cross", [-1, 0, 2, 6, 9999], ["0", "1–2", "3–6", "7+"]), ("об'єм проти доби до сигналу", "volw", [0, .7, 1.2, 2, 1e9], ["<0,7×", "0,7–1,2×", "1,2–2×", "2×+"]),
                                 ("частка ринкових угод у наш бік", "buyw", [0, .47, .5, .53, 1.01], ["<47%", "47–50%", "50–53%", "53%+"]), ("BTC у наш бік", "btcw", [-9, -.005, 0, .005, 9], ["проти >0,5%", "проти", "за", "за >0,5%"]),
                                 ("розмах у R", "rngw", [0, .3, .6, 1, 99], ["<0,3R", "0,3–0,6R", "0,6–1R", "1R+"])):
        print(f"  -- {nm}"); cut = pd.cut(T[col], edges, labels=labs)
        for lab in labs:
            x = T[cut == lab]
            if len(x) >= 100: print(f"     {lab:12s} n={len(x):5d} до цілі {winp(x)} · ${x.u.mean():+.2f} [{per(x)}]")
    print("== D. ЧОМУ ВИБИЛО СТОП (частка від усіх стопів)")
    print(f"  жодного разу не була в плюсі ≥ 0,25R (сигнал не спрацював із самого початку): {100*(S.mfe < .25).mean():.0f}%")
    print(f"  була в плюсі 0,25–1R і розвернулась: {100*((S.mfe >= .25) & (S.mfe < 1)).mean():.0f}% · була в плюсі ≥ 1R і розвернулась: {100*(S.mfe >= 1).mean():.0f}% · ≥ 2R: {100*(S.mfe >= 2).mean():.0f}%")
    print(f"  після стопа ціна все одно дійшла до цілі за час угоди («вибили і пішли»): {100*S.went.mean():.0f}%")
    print(f"  BTC за час угоди пішов проти більш ніж на 2%: {100*(S.btc_all < -.02).mean():.0f}% стопів (серед угод, що дійшли до цілі: {100*(W.btc_all < -.02).mean():.0f}%); BTC пішов ЗА більш ніж на 2%: стопи {100*(S.btc_all > .02).mean():.0f}%, цілі {100*(W.btc_all > .02).mean():.0f}%")
    print("== E. ПРАВИЛА проти «як зараз» ($ на ОДИН СИГНАЛ; пропущений сигнал = $0) по періодах P1 | P2 | P3")
    def rule(nm, v):
        v = v.fillna(0.0); d = [(v[T.P == p].mean() - T.u[T.P == p].mean()) for p in PS]; ok = all(x > 0 for x in d) and all((T.P == p).sum() >= 100 for p in PS)
        print(f"  {nm:52s} ${v.mean():+.2f} на сигнал (як зараз {T.u.mean():+.2f}) · різниця по періодах: " + " | ".join(f"{x:+.2f}" for x in d) + ("   <<< ПРАЦЮЄ" if ok else ""))
    rule("E1 вхід після +0,25R у наш бік", T.e1_25); rule("E1 вхід після +0,5R у наш бік", T.e1_50)
    rule("E2 як зараз + повторний вхід після стопа", T.u + T.e2.fillna(0)); print(f"      сам повторний вхід: n={T.e2.notna().sum()}, ${T.e2.mean():+.2f} на вхід [{per(T[T.e2.notna()], 'e2')}]")
    rule("E3 стоп у нуль після +1R", 10 * (T.be1 - FEE / T.rp)); rule("E3 стоп у нуль після +2R", 10 * (T.be2 - FEE / T.rp))
    for m in CPS: rule(f"E4 через {m//60} год у мінусі → закрити", 10 * (T[f'tx{m//60}'] - FEE / T.rp))
    print("== F. РІШЕННЯ ЧЕРЕЗ КІЛЬКА ГОДИН ПІСЛЯ ВХОДУ (від ціни на той момент). k = скільки з 3 умов: BTC за нас · ринкові угоди за нас ≥ 50% · об'єм ≥ 1,2×")
    T = T.assign(k=(T.btcw > 0).astype(int) + (T.buyw >= .5).astype(int) + (T.volw >= 1.2).astype(int)); Lv = T[T.late.notna()]
    for k in (0, 1, 2, 3):
        x = Lv[Lv.k == k]
        if len(x): print(f"  k={k}: n={len(x):5d} ({100*len(x)/len(T):2.0f}% сигналів) · зараз ціна в середньому {x.cpw.mean():+.2f}R від входу · вхід ЗА ПОТОЧНОЮ ЦІНОЮ дає ${x.late.mean():+.2f} [{per(x, 'late')}] · а перша угода загалом ${x.u.mean():+.2f}")
    for nm, m in (("F1 докупити, якщо k = 3", Lv.k == 3), ("F1 докупити, якщо k ≥ 2", Lv.k >= 2)):
        x = Lv[m]; ok = all((x.P == p).sum() >= 100 and x[x.P == p].late.mean() > 0 for p in PS)
        print(f"  {nm:34s} докупівель {len(x)} ({len(x)/months:.0f}/міс) · ${x.late.mean():+.2f} на докупівлю [{per(x, 'late')}] · разом за місяць {x.late.sum()/months:+.0f} $" + ("   <<< ПРАЦЮЄ" if ok else ""))
    rule("F2 пізній вхід лише якщо k ≥ 2", T.late.where(T.k >= 2)); rule("F2 пізній вхід лише якщо k = 3", T.late.where(T.k == 3))
    rule("F3 вийти, якщо k = 0", pd.Series(np.where((T.k == 0) & T.cpw.notna(), 10 * (T.cpw - FEE / T.rp), T.u), index=T.index))
    print("== G. ТЕ САМЕ ДО ВХОДУ (фільтр у момент сигналу): $ на взяту угоду [по періодах] · частка сигналів")
    for nm, m in (("BTC за 4 год до сигналу — за нас", T.btc_p4 > 0), ("BTC за 4 год — проти нас", T.btc_p4 <= 0), ("BTC за 4 год за нас > 0,5%", T.btc_p4 > .005), ("BTC за 4 год проти > 0,5%", T.btc_p4 < -.005),
                  ("BTC за добу — за нас", T.btc_p24 > 0), ("BTC за добу — проти нас", T.btc_p24 <= 0), ("BTC за добу за нас > 2%", T.btc_p24 > .02), ("BTC за добу проти > 2%", T.btc_p24 < -.02),
                  ("ринкові угоди за нас ≥ 52% (4 год до)", T.buy_pre >= .52), ("ринкові угоди за нас < 48%", T.buy_pre < .48), ("об'єм 4 год до сигналу ≥ 1,5×", T.vol_pre >= 1.5), ("об'єм < 0,8×", T.vol_pre < .8),
                  ("BTC за 4 год за нас + угоди ≥ 50% + об'єм ≥ 1,2×", (T.btc_p4 > 0) & (T.buy_pre >= .5) & (T.vol_pre >= 1.2)), ("жодної з трьох", (T.btc_p4 <= 0) & (T.buy_pre < .5) & (T.vol_pre < 1.2))):
        x = T[m]
        if len(x) < 100: continue
        d = [x[x.P == p].u.mean() - T[T.P == p].u.mean() for p in PS]; tag = "   <<< краще в усі 3 періоди" if all(v > 0 for v in d) else ("   <<< гірше в усі 3 періоди" if all(v < 0 for v in d) else "")
        print(f"  {nm:52s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) до цілі {winp(x)} · ${x.u.mean():+.2f} [{per(x)}] · за місяць {x.u.sum()/months:+.0f} $ (усі: {T.u.sum()/months:+.0f} $){tag}")
    print("== H. BTC ДІЙШОВ ДО СВОГО СИЛЬНОГО ДЕННОГО РІВНЯ під час нашої угоди (перша подія за угоду; рішення на закритті тієї години)")
    for nm, m in (("СТІНА ПОПЕРЕДУ (BTC уперся в рівень у наш бік)", T.evk == 1), ("  … і угода в цей момент у плюсі", (T.evk == 1) & (T.evr > 0)), ("  … у плюсі більше +1R", (T.evk == 1) & (T.evr > 1)), ("  … і угода в мінусі", (T.evk == 1) & (T.evr <= 0)),
                  ("СТІНА ПОЗАДУ (BTC дійшов до рівня проти нас)", T.evk == -1), ("  … і угода в цей момент у плюсі", (T.evk == -1) & (T.evr > 0)), ("  … і угода в мінусі", (T.evk == -1) & (T.evr <= 0)), ("  … у мінусі глибше −0,5R", (T.evk == -1) & (T.evr <= -.5)),
                  ("подій не було за всю угоду", T.evk == 0)):
        x = T[m]
        if len(x) < 100: continue
        if nm.startswith("подій"): print(f"  {nm:50s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) · угода загалом ${x.u.mean():+.2f} [{per(x)}]"); continue
        x = x.assign(d=10 * (x.R - x.evr)); d = [x[x.P == p].d.mean() for p in PS]; tag = "   <<< ТРИМАТИ краще в усі 3" if all(v > 0 for v in d) else ("   <<< ЗАКРИТИ краще в усі 3" if all(v < 0 for v in d) else "")
        la = x[x.evl.notna()]; dl = [la[la.P == p].evl.mean() for p in PS]; tag2 = "   <<< ДОКУПИТИ в плюсі в усі 3" if all(v > 0 for v in dl) and all((la.P == p).sum() >= 100 for p in PS) else ""
        print(f"  {nm:50s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) · зараз {x.evr.mean():+.2f}R · до цілі {winp(x)} · стоп {100*(x.out=='стоп').mean():.0f}% · ТРИМАТИ − ЗАКРИТИ = ${x.d.mean():+.2f} [{per(x, 'd')}]{tag} · ДОКУПИТИ ${la.evl.mean():+.2f} [{per(la, 'evl')}]{tag2}")
    print("== I. ВАРІАНТИ ВХОДУ: $5 + докупівля $5 (стоп і ціль — ті самі ціни)")
    T = T.sort_values("ts").reset_index(drop=True); mon = pd.to_datetime(T.ts, unit="s").dt.to_period("M"); h = lambda c: T[c].fillna(0.0) / 2; hr = lambda c: T[c].notna() * 5.0
    k3 = (T.k == 3) & T.late.notna(); k2 = (T.k >= 2) & T.late.notna()
    VAR = [("V0 як зараз: $10 одразу", T.u, 10.0 + 0 * T.u), ("V1 лише $5 одразу", T.u / 2, 5.0 + 0 * T.u), ("V2 $5 + $5 через кілька годин завжди", T.u / 2 + h("late"), 5 + hr("late")),
           ("V3 $5 + $5 якщо 3 з 3", T.u / 2 + (T.late.where(k3)).fillna(0) / 2, 5 + k3 * 5.0), ("V4 $5 + $5 якщо 2–3 з 3", T.u / 2 + (T.late.where(k2)).fillna(0) / 2, 5 + k2 * 5.0),
           ("V5 $5 + $5 на відкаті −0,25R", T.u / 2 + h("add_m25"), 5 + hr("add_m25")), ("V6 $5 + $5 на відкаті −0,5R", T.u / 2 + h("add_m50"), 5 + hr("add_m50")),
           ("V7 $5 + $5 після +0,5R у наш бік", T.u / 2 + h("add_p50"), 5 + hr("add_p50")), ("V8 $5 + $5 після +1R у наш бік", T.u / 2 + h("add_p100"), 5 + hr("add_p100")),
           ("V9 $10 + $5 якщо 3 з 3", T.u + (T.late.where(k3)).fillna(0) / 2, 10 + k3 * 5.0)]
    for nm, v, rk in VAR:
        eq = v.cumsum(); dd = (eq - eq.cummax()).min(); bm = v.groupby(mon).sum(); d = [v[T.P == p].mean() - T.u[T.P == p].mean() for p in PS]
        print(f"  {nm:38s} ${v.mean():+.2f} на сигнал · ризик у середньому ${rk.mean():.2f} · на $1 ризику {v.mean()/rk.mean():+.3f} · за місяць {v.sum()/months:+.0f} $ · найглибша просадка {dd:+.0f} $ · найгірший місяць {bm.min():+.0f} $ · місяців у плюсі {100*(bm>0).mean():.0f}% · прибуток/просадка {v.sum()/max(-dd,1):.1f}" + ("   <<< більше за V0 в усі 3" if all(x > 0 for x in d) and nm[:2] != "V0" else ""))
    for nm, c in (("через кілька годин (будь-яка)", "late"), ("на відкаті −0,25R", "add_m25"), ("на відкаті −0,5R", "add_m50"), ("після +0,5R", "add_p50"), ("після +1R", "add_p100")):
        x = T[T[c].notna()]; print(f"  докупівля {nm:30s} вдається у {100*len(x)/len(T):.0f}% сигналів · на $5 ризику: ${x[c].mean()/2:+.2f} [{' | '.join(f'{x[x.P==p][c].mean()/2:+.2f}' for p in PS)}] · у плюс {100*(x[c]>0).mean():.0f}% · у стоп {100*(x[c]<-9).mean():.0f}%")
    print("== J. ЦІНА ПОВЕРТАЄТЬСЯ? ФІКСАЦІЯ ЧАСТИНИ")
    for q, hc, rc_ in ((0.5, "hit05", "ret05"), (1, "hit1", "ret1"), (2, "hit2", "ret2"), (3, "hit3", "ret3")):
        x = T[T[hc] == 1]
        if len(x): print(f"  була в плюсі +{q}R (+${10*q:.0f}): {100*len(x)/len(T):.0f}% угод · з них потім ПОВЕРНУЛИСЬ до ціни входу {100*x[rc_].mean():.0f}% · закінчили стопом {100*(x.out=='стоп').mean():.0f}% · дійшли до цілі {100*(x.out=='ціль').mean():.0f}% · у середньому закінчили ${x.u.mean():+.2f}")
    fee = FEE / T.rp
    for nm, v in (("половину закрити на +1R, решту до цілі", np.where(T.hit1 == 1, 0.5 * 1 + 0.5 * T.R, T.R)), ("половину на +2R, решту до цілі", np.where(T.hit2 == 1, 0.5 * 2 + 0.5 * T.R, T.R)), ("половину на +3R, решту до цілі", np.where(T.hit3 == 1, 0.5 * 3 + 0.5 * T.R, T.R)),
                  ("половину на +0,5R, решту до цілі", np.where(T.hit05 == 1, 0.5 * 0.5 + 0.5 * T.R, T.R)), ("половину на +1R і стоп решти в нуль", np.where(T.hit1 == 1, 0.5 * 1 + 0.5 * T.be1, T.R)), ("усе закрити на +1R", np.where(T.hit1 == 1, 1.0, T.R)), ("усе закрити на +2R", np.where(T.hit2 == 1, 2.0, T.R))):
        v = pd.Series(10 * (v - fee), index=T.index); eq = v.cumsum(); dd = (eq - eq.cummax()).min(); d = [v[T.P == p].mean() - T.u[T.P == p].mean() for p in PS]
        print(f"  {nm:38s} ${v.mean():+.2f} на сигнал (як зараз {T.u.mean():+.2f}) · різниця по періодах {' | '.join(f'{x:+.2f}' for x in d)} · у плюс закрито {100*(v>0).mean():.0f}% угод (зараз {100*(T.u>0).mean():.0f}%) · просадка {dd:+.0f} $ (зараз {((T.u.cumsum()-T.u.cumsum().cummax()).min()):+.0f}) · за місяць {v.sum()/months:+.0f} $" + ("   <<< КРАЩЕ в усі 3" if all(x > 0 for x in d) else ""))
    print("== K. ЗАФІКСУВАТИ НА +$10 І ДОБРАТИ НАЗАД, ЯКЩО ЦІНА ПОВЕРНУЛАСЬ ДО ВХОДУ")
    for q, hc, rc_ in ((1, "hit1", "ret1"), (2, "hit2", "ret2")):
        a = T[(T[hc] == 1) & (T[rc_] == 1)]; b = T[(T[hc] == 1) & (T[rc_] == 0)]
        print(f"  була +{q}R і ПОВЕРНУЛАСЬ до входу: n={len(a)} ({100*len(a)/len(T):.0f}% усіх) → далі від ціни входу: до цілі {winp(a)}, стоп {100*(a.out=='стоп').mean():.0f}%, у середньому ${a.u.mean():+.2f} [{per(a)}]   ||   була +{q}R і НЕ повернулась: n={len(b)} → у середньому ${b.u.mean():+.2f}")
    base_dd = (T.u.cumsum() - T.u.cumsum().cummax()).min()
    for nm, q, f, a in (("K1 70% закрити на +$10, без добору", 1, .7, 0), ("K2 70% закрити на +$10, добрати 70% на поверненні", 1, .7, .7), ("K3 70% закрити на +$10, добрати на $10 на поверненні", 1, .7, 1.0),
                        ("K4 усе закрити на +$10, зайти знову на поверненні", 1, 1.0, 1.0), ("K5 70% закрити на +$20, добрати 70% на поверненні", 2, .7, .7), ("K6 50% закрити на +$10, добрати 50% на поверненні", 1, .5, .5)):
        hc = "hit1" if q == 1 else "hit2"; rc_ = "ret1" if q == 1 else "ret2"; hit = T[hc] == 1; ret = hit & (T[rc_] == 1)
        r = np.where(hit, f * q + (1 - f) * T.R, T.R) + np.where(ret, a * (T.R - fee), 0.0); v = pd.Series(10 * (r - fee), index=T.index); eq = v.cumsum(); dd = (eq - eq.cummax()).min(); d = [v[T.P == p].mean() - T.u[T.P == p].mean() for p in PS]
        print(f"  {nm:52s} ${v.mean():+.2f} на сигнал (як зараз {T.u.mean():+.2f}) · різниця по періодах {' | '.join(f'{x:+.2f}' for x in d)} · за місяць {v.sum()/months:+.0f} $ (зараз {T.u.sum()/months:+.0f}) · просадка {dd:+.0f} $ (зараз {base_dd:+.0f}) · угод у плюс {100*(v>0).mean():.0f}%" + ("   <<< КРАЩЕ в усі 3" if all(x > 0 for x in d) else ""))
    if "cl_n" in T.columns and T.cl_n.notna().any():
        print("== L. ІНТРАДЕЙ: сигнал разом із біткоїном, біткоїн на своїй підлозі/стелі (у момент сигналу)")
        red = T.btc_p24 < -.02; yel = (T.btc_p24 <= 0) & ~red; grn = T.btc_p24 > 0; base = T.btc_lv.astype(bool) | T.btc_loc.astype(bool)
        for nm, m in (("сигнал один (без пачки)", T.cl_n == 1), ("пачка 2–3 монети", (T.cl_n >= 2) & (T.cl_n <= 3)), ("пачка 4+ монет", T.cl_n >= 4), ("у пачці є сигнал BTC", T.cl_btc == 1), ("у пачці немає BTC", T.cl_btc == 0), ("у пачці є сигнал ETH", T.cl_eth == 1), ("у пачці є і BTC, і ETH", (T.cl_btc == 1) & (T.cl_eth == 1)), ("у пачці немає ні BTC, ні ETH", (T.cl_btc == 0) & (T.cl_eth == 0)),
                      ("BTC на рівні позаду + у пачці BTC і ETH", base & (T.cl_btc == 1) & (T.cl_eth == 1)), ("ЖОВТІ + BTC на рівні + BTC і ETH", yel & base & (T.cl_btc == 1) & (T.cl_eth == 1)), ("ЖОВТІ + у пачці BTC і ETH", yel & (T.cl_btc == 1) & (T.cl_eth == 1)), ("ЧЕРВОНІ + у пачці BTC і ETH", red & (T.cl_btc == 1) & (T.cl_eth == 1)),
                      ("BTC на денному рівні позаду нас (4 год)", T.btc_lv == 1), ("BTC на місцевій підлозі/стелі позаду нас (4 год)", T.btc_loc == 1), ("BTC на будь-якому рівні позаду нас", base), ("BTC НЕ на рівні", ~base),
                      ("BTC уперся в рівень ПОПЕРЕДУ нас", T.btc_ahead == 1), ("BTC на рівні позаду + сигнал BTC у пачці", base & (T.cl_btc == 1)), ("BTC на рівні позаду + пачка 4+", base & (T.cl_n >= 4)),
                      ("BTC на рівні позаду + сигнал BTC + пачка 4+", base & (T.cl_btc == 1) & (T.cl_n >= 4)), ("BTC на рівні позаду і попереду вільно", base & (T.btc_ahead == 0)),
                      ("ЧЕРВОНІ (BTC за добу проти > 2%) — усі", red), ("ЧЕРВОНІ + BTC на рівні позаду", red & base), ("ЧЕРВОНІ + BTC на рівні + сигнал BTC", red & base & (T.cl_btc == 1)), ("ЧЕРВОНІ + BTC НЕ на рівні", red & ~base),
                      ("ЖОВТІ (BTC проти 0–2%) — усі", yel), ("ЖОВТІ + BTC на рівні позаду", yel & base), ("ЖОВТІ + BTC на рівні + сигнал BTC", yel & base & (T.cl_btc == 1)), ("ЖОВТІ + BTC на рівні + пачка 4+", yel & base & (T.cl_n >= 4)), ("ЖОВТІ + BTC НЕ на рівні", yel & ~base),
                      ("ЗЕЛЕНІ (BTC за добу за нас) — усі", grn), ("ЗЕЛЕНІ + BTC на рівні позаду", grn & base), ("ЗЕЛЕНІ + BTC НЕ на рівні", grn & ~base)):
            x = T[m]
            if len(x) < 30: print(f"  {nm:52s} n={len(x)} — замало"); continue
            d = [x[x.P == p].u.mean() - T[T.P == p].u.mean() for p in PS]; ok = all((x.P == p).sum() >= 50 for p in PS)
            tag = "   <<< краще в усі 3 роки" if ok and all(v > 0 for v in d) else ("   <<< гірше в усі 3 роки" if ok and all(v < 0 for v in d) else "")
            print(f"  {nm:52s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) до цілі {winp(x)} · стоп {100*(x.out=='стоп').mean():.0f}% · ${x.u.mean():+.2f} [{per(x)}] · за місяць {x.u.sum()/months:+.0f} ${tag}")

if X.strat.nunique() >= 2:
    from zoneinfo import ZoneInfo
    Z = X[X.year >= 2024].copy(); Z["close_ts"] = Z.ts + 60 * (Z.end + 1); kd = pd.to_datetime(Z.ts, unit="s", utc=True).dt.tz_convert(ZoneInfo("Europe/Kyiv")); Z["wd"] = kd.dt.dayofweek; Z["hr"] = kd.dt.hour
    for c in ("cl_n", "cl_btc", "cl_eth"):
        if c not in Z.columns: Z[c] = np.nan
    td = Z.strat == "ІНТРАДЕЙ"; sw = Z.strat == "СВІНГ"; im = Z.strat == "ПРОБІЙ"; red = td & (Z.btc_p24 < -.02); pack = td & ((Z.cl_n >= 4) | ((Z.cl_btc == 1) & (Z.cl_eth == 1))); wf = Z.wd.isin([2, 3, 4]); bfor = Z.btc_p24 > 0
    mths = (Z.ts.max() - Z.ts.min()) / 86400 / 30.4; DEP = 4000.0
    def cap(keep, n):                                                                        # не більше n відкритих одночасно: нові сигнали пропускаємо
        z = Z[keep].sort_values("ts"); open_ = []; ok = []
        for t, c, i in zip(z.ts.to_numpy(), z.close_ts.to_numpy(), z.index):
            open_ = [x for x in open_ if x > t]
            if len(open_) < n: open_.append(c); ok.append(i)
        m = pd.Series(False, index=Z.index); m.loc[ok] = True; return m
    def show(nm, keep, w=None):
        z = Z[keep].sort_values("close_ts"); v = z.u * (w[keep].loc[z.index] if w is not None else 1.0); eq = v.cumsum(); dd = (eq - eq.cummax()).min()
        day = v.groupby(pd.to_datetime(z.close_ts, unit="s").dt.date).sum(); mon = v.groupby(pd.to_datetime(z.close_ts, unit="s").dt.to_period("M")).sum()
        st = (z.out == "стоп").to_numpy(); best = cur = 0
        for b in st: cur = cur + 1 if b else 0; best = max(best, cur)
        ev = sorted([(t, 1) for t in z.ts] + [(t, -1) for t in z.close_ts]); c = 0; mx = 0; samples = []
        for _, d in ev: c += d; mx = max(mx, c); samples.append(c)
        print(f"  {nm:62s} сигналів {len(z)/mths:4.0f}/міс · {v.sum()/mths:+5.0f} $/міс · просадка {dd:+6.0f} $ ({100*dd/DEP:+.0f}% депозиту) · найгірший день {day.min():+5.0f} $ · найгірший місяць {mon.min():+5.0f} $ · місяців у плюсі {100*(mon>0).mean():.0f}% · стопів поспіль до {best} · відкрито одночасно: зазвичай {int(np.median(samples))}, найбільше {mx} (= ${10*mx} під ризиком)")
        return v.sum() / mths, dd
    print("\n################ M. ДЕПОЗИТ: СВІНГ + ПРОБІЙ + ІНТРАДЕЙ разом, 2024–2026, ризик $10 на сигнал, депозит $4 000")
    allk = pd.Series(True, index=Z.index); k1 = ~red; k2 = k1 & ~pack; k3 = k2 & ~((sw | im) & ~wf); k4 = k2 & ~(sw & ~bfor); k5 = k2 & ~(sw & ~(wf & bfor)); k7 = k3 & ~(td & (Z.hr < 16))
    w6 = pd.Series(1.0, index=Z.index); w6[sw & ~bfor] = 0.5
    base = show("P0 усе як є", allk)
    for nm, k, w in (("окремо: лише СВІНГ", sw, None), ("окремо: лише ІНТРАДЕЙ", td, None), ("окремо: лише ПРОБІЙ", im, None), ("P1 ІНТРАДЕЙ без «червоних»", k1, None), ("P2 = P1 і без великої пачки (4+ або BTC разом з ETH)", k2, None),
                     ("P3 = P2 + СВІНГ і ПРОБІЙ лише ср–пт", k3, None), ("P4 = P2 + СВІНГ лише коли BTC за добу за нас", k4, None), ("P5 = P2 + СВІНГ ср–пт І BTC за нас", k5, None),
                     ("P6 = P2 + СВІНГ: $10 коли BTC за нас, $5 коли проти", k2, w6), ("P7 = P3 + ІНТРАДЕЙ лише ввечері 16–24", k7, None), ("P8 = P2 + не більше 6 відкритих одночасно", cap(k2, 6), None),
                     ("P9 = P3 + не більше 6 відкритих одночасно", cap(k3, 6), None), ("P10 = P3 + не більше 10 відкритих одночасно", cap(k3, 10), None), ("P11 = P0 + не більше 6 відкритих одночасно", cap(allk, 6), None)):
        r = show(nm, k, w)
        if nm.startswith("P") and r[1] > base[1] * 2 / 3 and r[0] >= base[0]: print("      <<< РЯТУЄ ДЕПОЗИТ: просадка менша щонайменше на третину, заробіток не менший")

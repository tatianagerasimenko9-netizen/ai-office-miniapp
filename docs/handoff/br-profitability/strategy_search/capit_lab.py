"""READ-ONLY. «КАПІТУЛЯЦІЯ» BTC: ЩО БУЛО ПІСЛЯ СХОЖИХ ВИПАДКІВ (06.12.2026, власниця: пост SYNC & TRADE «подія лише 3 рази за історію, капітуляція, значення дна 8,2 (зазвичай +5)»).
Формула індикатора автора закрита (A, B, Stbl, CBPr) — перевіряємо СХОЖЕ означення на відкритих даних. Записано ДО запуску. ГІПОТЕЗА (числа наші).
ДАНІ: денні свічки BTCUSDT (Binance spot, з 2017-08), індекс страху і жадібності (api.alternative.me, з 2018-02).
ПОДІЯ «КАПІТУЛЯЦІЯ»: ціна нижче максимуму за 90 днів на ≥ 40% І (закриття дня ≤ −8% АБО зміна за 3 дні ≤ −15%); не частіше раз на 60 днів.
  Варіант Б: те саме, але ще й індекс страху ≤ 15.
ЩО ПОКАЗУЄМО: кожна подія — дата, ціна, падіння від максимуму; через 7/30/90/180 днів; скільки ще впала до дна (мінімум за 90 днів після); за скільки днів дно.
  Для порівняння — усі дні, коли ціна була нижче максимуму 90 днів на ≥ 40% (без умови різкого дня).
Використання: capit_lab.py"""
import io, json, zipfile, time, urllib.request, datetime as dt
import numpy as np, pandas as pd
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except Exception: time.sleep(2 * (k + 1))
rows = []; d = dt.date(2017, 8, 1)
while d <= dt.date(2026, 11, 1):
    raw = get(f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{d:%Y-%m}.zip")
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"BTCUSDT-1d-{d:%Y-%m}.csv").decode().splitlines():
            p = ln.split(","); t = int(p[0]); t = t // 1000 if t > 1e14 else t
            rows.append((t // 86400000, float(p[2]), float(p[3]), float(p[4])))
    d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
d = dt.date(2026, 11, 1)
while d <= dt.date(2026, 12, 5):
    raw = get(f"https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1d/BTCUSDT-1d-{d:%Y-%m-%d}.zip")
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"BTCUSDT-1d-{d:%Y-%m-%d}.csv").decode().splitlines():
            p = ln.split(","); t = int(p[0]); t = t // 1000 if t > 1e14 else t
            rows.append((t // 86400000, float(p[2]), float(p[3]), float(p[4])))
    d += dt.timedelta(days=1)
B = pd.DataFrame(sorted(set(rows)), columns=["d", "h", "l", "c"]).drop_duplicates("d").set_index("d")
fg = {}
try:
    for r in json.loads(get("https://api.alternative.me/fng/?limit=0&format=json"))["data"]: fg[int(r["timestamp"]) // 86400] = int(r["value"])
except Exception: pass
c = B.c; hi90 = B.h.rolling(90, min_periods=30).max(); dd = c / hi90 - 1; r1 = c.pct_change(); r3 = c.pct_change(3)
fw = lambda k: c.shift(-k) / c - 1
low90 = B.l[::-1].rolling(90, min_periods=1).min()[::-1].shift(-1)
print(f"BTC: {len(B)} днів, {pd.Timestamp(B.index[0] * 86400, unit='s'):%d.%m.%Y} — {pd.Timestamp(B.index[-1] * 86400, unit='s'):%d.%m.%Y}; індекс страху: {len(fg)} днів")
def events(extra=lambda i: True):
    ev = []; last = -999
    for i in B.index:
        if dd.get(i, 0) <= -0.40 and (r1.get(i, 0) <= -0.08 or r3.get(i, 0) <= -0.15) and extra(i) and i - last >= 60: ev.append(i); last = i
    return ev
for nm, ev in (("КАПІТУЛЯЦІЯ (−40% від максимуму 90 днів + різкий день)", events()), ("Б: те саме + індекс страху ≤ 15", events(lambda i: fg.get(i, 100) <= 15))):
    print(f"\n== {nm}: {len(ev)} подій")
    for i in ev:
        lo = low90.get(i, np.nan); j = B.l.loc[i + 1:i + 90].idxmin() if i + 1 in B.index else i
        print(f"  {pd.Timestamp(i * 86400, unit='s'):%d.%m.%Y} · ціна {c[i]:,.0f} · від максимуму {100*dd[i]:+.0f}% · страх {fg.get(i, '—')} · через 7 дн {100*fw(7).get(i, np.nan):+.0f}% · 30 дн {100*fw(30).get(i, np.nan):+.0f}% · 90 дн {100*fw(90).get(i, np.nan):+.0f}% · 180 дн {100*fw(180).get(i, np.nan):+.0f}%"
              f" · ще впала до {lo:,.0f} ({100*(lo / c[i] - 1):+.0f}%) за {int(j - i)} дн".replace(",", " "))
    if ev:
        f30 = np.array([fw(30).get(i, np.nan) for i in ev]); f90 = np.array([fw(90).get(i, np.nan) for i in ev])
        print(f"  в середньому: 30 дн {100*np.nanmean(f30):+.0f}% (у плюсі {np.nansum(f30 > 0)} з {np.sum(~np.isnan(f30))}) · 90 дн {100*np.nanmean(f90):+.0f}% (у плюсі {np.nansum(f90 > 0)} з {np.sum(~np.isnan(f90))})")
m = dd <= -0.40
print(f"\nДля порівняння — усі дні з падінням ≥ 40% від максимуму 90 днів ({int(m.sum())} днів): через 30 дн {100*fw(30)[m].mean():+.0f}% (у плюсі {100*(fw(30)[m] > 0).mean():.0f}%) · 90 дн {100*fw(90)[m].mean():+.0f}% (у плюсі {100*(fw(90)[m] > 0).mean():.0f}%)")
print(f"Усі дні взагалі: через 30 дн {100*fw(30).mean():+.1f}% (у плюсі {100*(fw(30) > 0).mean():.0f}%) · 90 дн {100*fw(90).mean():+.1f}%")
i = B.index[-1]; print(f"\nЗАРАЗ ({pd.Timestamp(i * 86400, unit='s'):%d.%m.%Y}): ціна {c[i]:,.0f}, від максимуму 90 днів {100*dd[i]:+.0f}%, за 3 дні {100*r3[i]:+.0f}%, страх {fg.get(i, '—')}".replace(",", " "))

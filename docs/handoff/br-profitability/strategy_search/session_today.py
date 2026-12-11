"""Сесії СЬОГОДНІ для BTC і ETH (11.12.2026, власниця): діапазон Азії (00–07 UTC) і Лондона (07–12 UTC), чи був свіп, контекст старшого таймфрейму
(денний тренд MA50/MA200, учорашній максимум/мінімум, 20-денний максимум/мінімум, де ціна в 20-денному діапазоні), рівні сценарію за параметрами з all_lab v45/v46.
Лише читання ринкових даних Binance USDT-M; ордерів немає. Використання: session_today.py OUT [STOP_FRAC] [TARGET]"""
import json, sys, time, urllib.request
OUT = sys.argv[1]; STOP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25; TGT = sys.argv[3] if len(sys.argv) > 3 else "mid"


SRC = {}


def kl(sym, tf, n):
    """Ф'ючерси Binance; якщо недоступні (сервери GitHub у США) — спот із дзеркала ринкових даних Binance (data-api.binance.vision)."""
    for src, base in (("ф'ючерси", "https://fapi.binance.com/fapi/v1/klines"), ("спот", "https://data-api.binance.vision/api/v3/klines")):
        u = f"{base}?symbol={sym}&interval={tf}&limit={n}"
        for k in range(2):
            try:
                r = [(int(x[0]) // 1000, float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in json.loads(urllib.request.urlopen(u, timeout=30).read())]
                if r: SRC[sym] = src; return r
            except Exception: time.sleep(2)
    return []


L = []; now = time.time(); d0 = int(now // 86400) * 86400
for sym in ("BTCUSDT", "ETHUSDT"):
    h1 = [r for r in kl(sym, "1h", 48) if r[0] >= d0 and r[0] + 3600 <= now]
    dd = [r for r in kl(sym, "1d", 260) if r[0] < d0]
    if len(dd) < 201 or not h1: L.append(f"{sym}: немає даних"); continue
    c = [r[4] for r in dd]; ma = lambda n: sum(c[-n:]) / n; p0 = c[-1]
    trend = "тренд угору" if p0 > ma(50) > ma(200) else ("тренд униз" if p0 < ma(50) < ma(200) else "без тренду")
    pdh, pdl = dd[-1][2], dd[-1][3]; h20, l20 = max(r[2] for r in dd[-20:]), min(r[3] for r in dd[-20:]); pos = (p0 - l20) / (h20 - l20)
    tr = [max(dd[i][2], dd[i - 1][4]) - min(dd[i][3], dd[i - 1][4]) for i in range(len(dd) - 14, len(dd))]; atr = sum(tr) / 14
    hr = {int(r[0] % 86400 // 3600): r for r in h1}
    A = [hr[k] for k in range(0, 7) if k in hr]; Lo = [hr[k] for k in range(7, 12) if k in hr]; NY = [hr[k] for k in range(13, 16) if k in hr]
    L.append(f"=== {sym} ({SRC.get(sym)}) · ціна зараз {h1[-1][4]:.2f} · {trend} · учора max {pdh:.2f} / min {pdl:.2f} · 20 дн max {h20:.2f} / min {l20:.2f} · у 20-денному діапазоні {100 * pos:.0f}% · ATR(14д) {atr:.2f}")
    if len(A) == 7:
        AH, AL = max(r[2] for r in A), min(r[3] for r in A); L.append(f"Азія 00–07 UTC: {AL:.2f} – {AH:.2f} (середина {(AH + AL) / 2:.2f})")
        if len(Lo) == 5:
            LH, LL = max(r[2] for r in Lo), min(r[3] for r in Lo); c12 = Lo[-1][4]
            L.append(f"Лондон 07–12 UTC: {LL:.2f} – {LH:.2f}, закриття 12:00 {c12:.2f} · зняв максимум Азії: {'ТАК' if LH > AH else 'ні'} · мінімум Азії: {'ТАК' if LL < AL else 'ні'}")
            if NY:
                NH, NL = max(r[2] for r in NY), min(r[3] for r in NY); cl = NY[-1][4]
                L.append(f"Нью-Йорк 13–{13 + len(NY)} UTC: {NL:.2f} – {NH:.2f}, остання година закрилась {cl:.2f} · зняв максимум Лондона: {'ТАК' if NH > LH else 'ні'} · мінімум Лондона: {'ТАК' if NL < LL else 'ні'}")
                rng = LH - LL; mid = (LH + LL) / 2
                for sd, ext, ok in ((-1, NH, NH > LH and cl < LH), (1, NL, NL < LL and cl > LL)):
                    if not ok: continue
                    sl = ext - sd * STOP * rng; tp = mid if TGT == "mid" else ((LL if sd < 0 else LH) if TGT == "edge" else cl + sd * 1.5 * abs(cl - sl))
                    L.append(f"СЦЕНАРІЙ {'SHORT' if sd < 0 else 'LONG'}: вхід {cl:.2f} · стоп {sl:.2f} ({100 * abs(cl - sl) / cl:.2f}%) · тейк {tp:.2f} · свіп {'зняв і учорашній ' + ('максимум' if sd < 0 else 'мінімум') if ((ext > pdh) if sd < 0 else (ext < pdl)) else 'учорашній рівень не знято'}"
                             f" · свіп {'У БІК' if (trend == 'тренд угору' and sd > 0) or (trend == 'тренд униз' and sd < 0) else ('ПРОТИ' if trend != 'без тренду' else 'без')} тренду")
open(OUT, "w").write("\n".join(L) + "\n"); print("\n".join(L))

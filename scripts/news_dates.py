"""Дати важливих новин США з офіційних сторінок (для лабораторії; запускається в GitHub Actions).
CPI і звіт про зайнятість (NFP) — архів випусків Бюро статистики праці (bls.gov), 8:30 за Нью-Йорком;
FOMC (рішення про ставку) — календар ФРС (federalreserve.gov), 14:00 за Нью-Йорком в останній день засідання.
Вихід: CSV kind,date,ts_utc,source. Чого не вдалось завантажити — немає в файлі (лабораторія пише, скільки подій знайдено)."""
import csv, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York"); UA = {"User-Agent": "Mozilla/5.0 (research script; contact via repository)", "Accept-Language": "en-US"}
MON = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}


def get(url):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
        except Exception as e: print(f"  {url}: {type(e).__name__} {e}", flush=True); time.sleep(3 * (k + 1))
    return ""


def ts(y, m, d, hh, mm): return int(datetime(y, m, d, hh, mm, tzinfo=NY).timestamp())


rows = []
for kind, page, pat in (("CPI", "https://www.bls.gov/bls/news-release/cpi.htm", r"archives/cpi_(\d{2})(\d{2})(\d{4})\.htm"),
                        ("NFP", "https://www.bls.gov/bls/news-release/empsit.htm", r"archives/empsit_(\d{2})(\d{2})(\d{4})\.htm")):
    html = get(page); got = set()
    for mm, dd, yy in re.findall(pat, html):
        y, m, d = int(yy), int(mm), int(dd)
        if y >= 2021 and (y, m, d) not in got: got.add((y, m, d)); rows.append((kind, f"{y}-{m:02d}-{d:02d}", ts(y, m, d, 8, 30), page))
    print(f"{kind}: {len(got)} дат з {page}", flush=True)
for kind, rid in (("CPI", 10), ("NFP", 50)):                                      # якщо bls.gov не віддав: ті самі дати з календаря FRED (ФРБ Сент-Луїса)
    if any(r[0] == kind for r in rows): continue
    got = set()
    for y in range(2021, 2027):
        url = f"https://fred.stlouisfed.org/releases/calendar?rid={rid}&y={y}"; html = get(url)
        for mon, dd, yy in re.findall(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(20\d\d)", html):
            if int(yy) == y and (y, MON[mon], int(dd)) not in got:
                got.add((y, MON[mon], int(dd))); rows.append((kind, f"{y}-{MON[mon]:02d}-{int(dd):02d}", ts(y, MON[mon], int(dd), 8, 30), url))
        time.sleep(1)
    print(f"{kind}: {len(got)} дат з календаря FRED", flush=True)
fed = get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")
for y in range(2021, 2022):
    fed += get(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm")
n0 = len(rows)
for blk in re.split(r"(?=\b(20\d\d) FOMC Meetings)", fed):
    my = re.match(r"(20\d\d) FOMC Meetings", blk)
    if not my: continue
    y = int(my.group(1))
    for mon, days in re.findall(r'fomc-meeting__month[^>]*>\s*<strong>([A-Za-z/]+)</strong>.*?fomc-meeting__date[^>]*>\s*([0-9]+(?:-[0-9]+)?)', blk, flags=re.S):
        last = mon.split("/")[-1]; m = MON.get(last) or next((v for k, v in MON.items() if k.startswith(last[:3])), None); d = int(days.split("-")[-1])
        if m and y >= 2021: rows.append(("FOMC", f"{y}-{m:02d}-{d:02d}", ts(y, m, d, 14, 0), "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"))
print(f"FOMC: {len(rows) - n0} дат", flush=True)
rows = sorted(set(rows), key=lambda r: r[2])
with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["kind", "date", "ts_utc", "source"]); w.writerows(rows)
print(f"усього {len(rows)} → {sys.argv[1]}")

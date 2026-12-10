# يسحب قائمة الأدوية المحلية الموافق على طرحها من موقع وزارة الصحة السورية
# ويحفظها في catalog.json  (بدون أي مكتبات خارجية)
import json, sys, time, urllib.request, urllib.error
from html.parser import HTMLParser

ROOT = "https://moh.gov.sy/%D8%A7%D9%84%D8%A3%D8%AF%D9%88%D9%8A%D8%A9"
BASE = ROOT + "?page={}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/124.0 Mobile Safari/537.36",
    "Accept-Language": "ar,en;q=0.8",
}
MAX_PAGES = 1500
DELAY = 0.6

class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell, self._in_td = [], None, [], False
    def handle_starttag(self, tag, attrs):
        if tag == "tr": self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._in_td, self._cell = True, []
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._row is not None and self._in_td:
            self._row.append(" ".join("".join(self._cell).split())); self._in_td = False
        elif tag == "tr" and self._row is not None:
            if len(self._row) >= 6: self.rows.append(self._row[:6])
            self._row = None
    def handle_data(self, data):
        if self._in_td: self._cell.append(data)

def fetch(page):
    url = ROOT if page == 1 else BASE.format(page)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            print(f"page {page}: HTTP {e.code}", flush=True)
            if e.code in (403, 404, 451): return None
        except Exception as e:
            print(f"page {page}: {type(e).__name__} {e}", flush=True)
        time.sleep(3 * (attempt + 1))
    return None

def parse(html):
    p = Rows(); p.feed(html)
    return [r for r in p.rows if r[0] and r[0] != "الاسم التجاري"]

seen, out = set(), []
for page in range(1, MAX_PAGES + 1):
    html = fetch(page)
    if html is None:
        print("تعذر جلب الصفحة", page); break
    rows = parse(html)
    if not rows:
        print("لا صفوف في الصفحة", page, "- انتهى")
        print("عدد <tr> في الصفحة:", html.count("<tr"), "| طول الصفحة:", len(html))
        print(html[:500].replace("\n", " "))
        break
    new = 0
    for name, factory, comp, strength, pack, form in rows:
        key = (name, factory, comp, strength, pack, form)
        if key in seen: continue
        seen.add(key); new += 1
        out.append({"name": name, "manufacturer": factory, "activeIngredient": comp,
                    "strength": strength, "pack": pack, "dosageForm": form})
    if page % 20 == 0 or page == 1: print(f"page {page}: total {len(out)}", flush=True)
    if new == 0: print("صفحة مكررة - انتهى"); break
    time.sleep(DELAY)

if len(out) < 100:
    print("فشل: عدد الأدوية قليل جداً:", len(out)); sys.exit(1)
with open("catalog.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print("تم. عدد الأدوية:", len(out))

import json, re, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin
from html import unescape
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
H = "https://www.thehindu.com/"
FEEDS = {
 "Tamil Nadu": H+"news/national/tamil-nadu/feeder/default.rss",
 "India": H+"news/national/feeder/default.rss",
 "World": H+"news/international/feeder/default.rss",
 "Economy": H+"business/Economy/feeder/default.rss",
 "Science": H+"sci-tech/science/feeder/default.rss",
 "Government (PIB)": "https://news.google.com/rss/search?hl=en-IN&gl=IN&ceid=IN:en&q=site:pib.gov.in+when:2d",
 "Dinamani": "https://news.google.com/rss/search?q=site:dinamani.com+when:2d&hl=ta&gl=IN&ceid=IN:ta",
}
G = "https://news.google.com/rss/search?hl=ta&gl=IN&ceid=IN:ta&q="
for q in ["site:dailythanthi.com", "site:dinamalar.com", "site:hindutamil.in", "தமிழ்நாடு"]:
    FEEDS["TN Live|" + q] = G + quote(q + " when:1d")
FEEDS["India|ie"] = "https://indianexpress.com/section/india/feed/"
FEEDS["India|ndtv"] = "https://feeds.feedburner.com/ndtvnews-india-news"
E = "https://news.google.com/rss/search?hl=en-IN&gl=IN&ceid=IN:en&q="
FEEDS["India|all"] = E + "India+when:1d"
FEEDS["Tamil Nadu|all"] = E + "Tamil+Nadu+when:1d"
for s in ["dtnext.in", "newindianexpress.com", "vikatan.com", "maalaimalar.com", "tamil.news18.com", "puthiyathalaimurai.com", "ddnews.gov.in", "tn.gov.in"]:
    FEEDS["Tamil Nadu|" + s] = E + quote("site:" + s + " Tamil Nadu when:1d") if s in ("dtnext.in", "newindianexpress.com", "ddnews.gov.in", "tn.gov.in") else G + quote("site:" + s + " when:1d")
IST = timezone(timedelta(hours=5, minutes=30))

TP = "https://www.tnpscthervupettagam.com/"

def get(url):
    req = urllib.request.Request(quote(url, safe=":/?&=%#"), headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")

class Links(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base, self.href, self.text, self.date, self.out = base, None, "", None, []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href, self.text = dict(attrs).get("href"), ""
    def handle_data(self, data):
        m = re.search(r"\d{1,2}, [A-Z][a-z]{2} \d{4}", data)
        if m:
            self.date = datetime.strptime(m.group(), "%d, %b %Y").strftime("%Y-%m-%d")
        if self.href:
            self.text += data
    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            link = urljoin(self.base, self.href.strip()).replace(".com//", ".com/")
            self.out.append((link, " ".join(self.text.split()), self.date))
            self.href = None

def links(url):
    p = Links(url)
    p.feed(get(url))
    return p.out

def thervupettagam():
    found, pages, today = {}, set(), datetime.now(IST).strftime("%Y-%m-%d")
    def add(cat, link, title, date):
        name = unquote(link.rstrip("/").split("/")[-1]).replace("-", " ")
        found.setdefault(link, {"cat": cat, "title": title or name, "link": link, "date": date or today})
    for page in ["", "currentaffairs", "downloads"]:
        try:
            for link, title, date in links(TP + page):
                if link.lower().endswith(".pdf"):
                    add("PDFs", link, title, date)
                elif "downloads-detail/" in link:
                    pages.add(link)
                    if title:
                        add("Current Affairs", link, title, date)
                elif ("currentaffairs-detail/" in link or "articles-detail/" in link) and title:
                    add("Current Affairs", link, title, date)
            print("OK Thervupettagam", page or "home")
        except Exception as e:
            print("FAILED Thervupettagam", page, e)
    for page in list(pages)[:30]:
        try:
            for link, title, _ in links(page):
                if link.lower().endswith(".pdf"):
                    name = page.rstrip("/").split("/")[-1].replace("-", " ")
                    add("PDFs", link, name, None)
        except Exception as e:
            print("FAILED", page, e)
    print("Thervupettagam links:", len(found))
    return list(found.values())

try:
    old = json.load(open("news.json", encoding="utf-8"))["items"]
except Exception:
    old = []
new = []
for cat, url in FEEDS.items():
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read().strip())
        for i in root.iter("item"):
            try:
                date = parsedate_to_datetime(i.findtext("pubDate")).astimezone(IST)
            except Exception:
                date = datetime.now(IST)
            link = (i.findtext("link") or "").strip()
            desc = "" if "news.google.com" in link else re.sub(r"<[^>]+>", " ", unescape(i.findtext("description") or ""))
            desc = " ".join(desc.split())
            if len(desc) > 220:
                desc = desc[:220].rsplit(" ", 1)[0] + "…"
            src = i.findtext("source") or link.split("/")[2:3][0].replace("www.", "") if link else ""
            new.append({"s": desc, "src": src, "cat": cat.split("|")[0], "title": (i.findtext("title") or "").strip(),
                        "link": (i.findtext("link") or "").strip(), "date": date.strftime("%Y-%m-%d %H:%M")})
        print("OK", cat)
    except Exception as e:
        print("FAILED", cat, e)
TPC = ("Current Affairs", "PDFs")
items = {n["link"]: n for n in old + new}
for n in thervupettagam():
    items.setdefault(n["link"], n)  # keep the first date seen
items = {k: n for k, n in items.items() if not re.search(r"[\u0900-\u097F]", n["title"])}  # no Hindi
items = sorted(items.values(), key=lambda n: n["date"], reverse=True)
items = [n for n in items if n["cat"] not in TPC][:1800] + [n for n in items if n["cat"] in TPC][:1000]
items.sort(key=lambda n: n["date"], reverse=True)
json.dump({"updated": datetime.now(IST).strftime("%d-%m-%Y %H:%M IST"), "items": items},
          open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)

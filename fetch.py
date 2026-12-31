import json, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
H = "https://www.thehindu.com/"
FEEDS = {
 "Tamil Nadu": H+"news/national/tamil-nadu/feeder/default.rss",
 "India": H+"news/national/feeder/default.rss",
 "World": H+"news/international/feeder/default.rss",
 "Economy": H+"business/Economy/feeder/default.rss",
 "Science": H+"sci-tech/science/feeder/default.rss",
 "Government (PIB)": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3",
}
IST = timezone(timedelta(hours=5, minutes=30))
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
            new.append({"cat": cat, "title": (i.findtext("title") or "").strip(),
                        "link": (i.findtext("link") or "").strip(), "date": date.strftime("%Y-%m-%d")})
        print("OK", cat)
    except Exception as e:
        print("FAILED", cat, e)
items = {n["link"]: n for n in old + new}.values()
items = sorted(items, key=lambda n: n["date"], reverse=True)[:1500]
json.dump({"updated": datetime.now(IST).strftime("%d-%m-%Y %H:%M IST"), "items": items},
          open("news.json", "w", encoding="utf-8"), ensure_ascii=False)

import json, re, sys, collections, html as H, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
API = "https://lumber-tycoon-2.fandom.com/api.php"
WIKI = "https://lumber-tycoon-2.fandom.com/wiki/"
page = open("index.html", encoding="utf-8").read()
a = page.index("const items=")
line = page[a:page.index("\n", a)]
names = sorted({i["name"] for i in json.loads(line[len("const items="):].rstrip(";"))})
HEAD = {"User-Agent": "LT2VaultDescriptions/1.0 (fan project; GitHub Actions)"}
dbg = []

def api(**p):
    p["format"] = "json"
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers=HEAD)
    return json.load(urllib.request.urlopen(req, timeout=10))

def short(t, n=3):
    t = re.sub(r"\s+", " ", t).strip()
    return " ".join(re.split(r"(?<=[.!?])\s+", t)[:n])

def lead(h):
    h = re.sub(r"(?is)<(aside|table|style|script|sup|figure)\b.*?</\1>", "", h)
    for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", h):
        t = re.sub(r"\s+", " ", H.unescape(re.sub(r"(?s)<[^>]+>", "", p))).strip()
        if len(t) > 25:
            return t
    for ln in H.unescape(re.sub(r"(?s)<[^>]+>", "\n", h)).split("\n"):
        ln = re.sub(r"\s+", " ", ln).strip()
        if len(ln) > 25:
            return ln
    return ""

def fetch(title):
    d = api(action="parse", page=title, prop="text", section=0, redirects=1, disableeditsection=1)
    if "error" in d:
        return None, "api:" + d["error"].get("code", "?")
    txt = lead(d["parse"]["text"]["*"])
    if not txt:
        d2 = api(action="parse", page=title, prop="text", redirects=1, disableeditsection=1)
        if "parse" in d2:
            txt = lead(d2["parse"]["text"]["*"])
    if not txt:
        if len(dbg) < 2:
            dbg.append((title, d["parse"]["text"]["*"][:400]))
        return None, "no-paragraph"
    return {"text": short(txt), "url": WIKI + urllib.parse.quote(d["parse"]["title"].replace(" ", "_"))}, "ok"

def find_title(name):
    d = api(action="opensearch", search=name, limit=5, namespace=0)
    for t in d[1]:
        if t.lower() == name.lower():
            return t
    return None

cache = {}
def get(name):
    title = re.sub(r"(?i)\s*\(boxed\)\s*$", "", name).strip()
    if title in cache:
        return cache[title]
    res, why = fetch(title)
    if not res and why.startswith("api:"):
        alt = find_title(title)
        if alt and alt != title:
            res, why = fetch(alt)
        elif not alt:
            why = "not-found"
    cache[title] = (res, why)
    return cache[title]

try:
    print("Test:", names[0], "->", get(names[0]), flush=True)
except Exception as e:
    sys.exit("Wiki unreachable from this server: " + repr(e)[:300])

out, reasons = {}, {}
def job(n):
    try:
        r, why = get(n)
    except Exception as e:
        r, why = None, "error:" + type(e).__name__
    return n, r, why

with ThreadPoolExecutor(4) as ex:
    for i, (n, r, why) in enumerate(ex.map(job, names), 1):
        if r:
            out[n] = r
        else:
            reasons[n] = why
        if i % 60 == 0 or i == len(names):
            print(i, "/", len(names), "found:", len(out), flush=True)

print("WHY:", dict(collections.Counter(reasons.values())))
for t, raw in dbg:
    print("RAW", t, "=>", raw.replace("\n", " ")[:400])
json.dump(out, open("descriptions.json", "w", encoding="utf-8"), ensure_ascii=False)
page = re.sub(r"/\*D\*/.*?/\*D\*/", lambda m: "/*D*/" + json.dumps(out, ensure_ascii=False) + "/*D*/", page, count=1, flags=re.S)
open("index.html", "w", encoding="utf-8").write(page)
print("Done:", len(out), "of", len(names), "items with description")

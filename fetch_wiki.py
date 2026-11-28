import json, re, sys, html as H, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
API = "https://lumber-tycoon-2.fandom.com/api.php"
WIKI = "https://lumber-tycoon-2.fandom.com/wiki/"
page = open("index.html", encoding="utf-8").read()
a = page.index("const items=")
line = page[a:page.index("\n", a)]
names = sorted({i["name"] for i in json.loads(line[len("const items="):].rstrip(";"))})
HEAD = {"User-Agent": "LT2VaultDescriptions/1.0 (fan project; GitHub Actions)"}

def short(t, n=3):
    t = re.sub(r"\s+", " ", t).strip()
    return " ".join(re.split(r"(?<=[.!?])\s+", t)[:n])

def lead(h):
    h = re.sub(r"(?is)<(aside|table|style|script|sup)\b.*?</\1>", "", h)
    for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", h):
        t = H.unescape(re.sub(r"(?s)<[^>]+>", "", p))
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) > 40:
            return t
    return ""

cache = {}
def get(name):
    title = re.sub(r"\s*\(Boxed\)\s*$", "", name)
    if title in cache:
        return cache[title]
    q = urllib.parse.urlencode({"action": "parse", "page": title, "prop": "text",
        "section": 0, "redirects": 1, "disableeditsection": 1, "format": "json"})
    req = urllib.request.Request(API + "?" + q, headers=HEAD)
    d = json.load(urllib.request.urlopen(req, timeout=10))
    res = None
    if "error" not in d:
        txt = lead(d["parse"]["text"]["*"])
        if txt:
            res = {"text": short(txt), "url": WIKI + urllib.parse.quote(d["parse"]["title"].replace(" ", "_"))}
    cache[title] = res
    return res

try:
    print("Test:", names[0], "->", get(names[0]), flush=True)
except Exception as e:
    sys.exit("Wiki unreachable from this server: " + repr(e)[:300])

out = {}
errs = 0
def job(n):
    global errs
    try:
        return n, get(n)
    except Exception:
        errs += 1
        return n, None

with ThreadPoolExecutor(4) as ex:
    for i, (n, r) in enumerate(ex.map(job, names), 1):
        if r:
            out[n] = r
        if i % 40 == 0 or i == len(names):
            print(i, "/", len(names), "found:", len(out), "errors:", errs, flush=True)

missing = [n for n in names if n not in out]
print("MISSING (%d):" % len(missing), " | ".join(missing[:60]))
json.dump(out, open("descriptions.json", "w", encoding="utf-8"), ensure_ascii=False)
page = re.sub(r"/\*D\*/.*?/\*D\*/", lambda m: "/*D*/" + json.dumps(out, ensure_ascii=False) + "/*D*/", page, count=1, flags=re.S)
open("index.html", "w", encoding="utf-8").write(page)
print("Done:", len(out), "of", len(names), "items with description")

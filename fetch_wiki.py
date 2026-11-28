import json, re, time, html as H, urllib.parse, urllib.request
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

out = {}
for n, name in enumerate(names, 1):
    q = urllib.parse.urlencode({"action": "parse", "page": name, "prop": "text",
        "section": 0, "redirects": 1, "disableeditsection": 1, "format": "json"})
    try:
        req = urllib.request.Request(API + "?" + q, headers=HEAD)
        d = json.load(urllib.request.urlopen(req, timeout=30))
        if "error" in d:
            if n <= 3: print("API said:", d["error"].get("info"))
        else:
            txt = lead(d["parse"]["text"]["*"])
            if txt:
                out[name] = {"text": short(txt),
                    "url": WIKI + urllib.parse.quote(d["parse"]["title"].replace(" ", "_"))}
    except Exception as e:
        if n <= 3: print("Request failed:", repr(e)[:200])
    if n % 20 == 0 or n == len(names):
        print(n, "/", len(names), "found:", len(out), flush=True)
    time.sleep(0.3)

json.dump(out, open("descriptions.json", "w", encoding="utf-8"), ensure_ascii=False)
page = re.sub(r"/\*D\*/.*?/\*D\*/", lambda m: "/*D*/" + json.dumps(out, ensure_ascii=False) + "/*D*/", page, count=1, flags=re.S)
open("index.html", "w", encoding="utf-8").write(page)
print("Done:", len(out), "of", len(names), "items with description")

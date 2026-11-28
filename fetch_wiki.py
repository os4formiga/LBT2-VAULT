import json, re, time, urllib.parse, urllib.request
API = "https://lumber-tycoon-2.fandom.com/api.php"
WIKI = "https://lumber-tycoon-2.fandom.com/wiki/"
html = open("index.html", encoding="utf-8").read()
a = html.index("const items=")
line = html[a:html.index("\n", a)]
names = sorted({i["name"] for i in json.loads(line[len("const items="):].rstrip(";"))})
out = {}
def short(t, n=3):
    t = re.sub(r"\s+", " ", t).strip()
    return " ".join(re.split(r"(?<=[.!?])\s+", t)[:n])
for i in range(0, len(names), 20):
    batch = names[i:i + 20]
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
        "exlimit": 20, "redirects": 1, "format": "json", "titles": "|".join(batch)})
    req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "LT2VaultDescriptions/1.0"})
    data = json.load(urllib.request.urlopen(req, timeout=30))["query"]
    alias = {}
    for k in ("normalized", "redirects"):
        for r in data.get(k, []):
            alias[r["from"]] = r["to"]
    pages = {p["title"]: p for p in data["pages"].values()}
    for n in batch:
        t = n
        while t in alias:
            t = alias[t]
        p = pages.get(t)
        if p and p.get("extract"):
            out[n] = {"text": short(p["extract"]), "url": WIKI + urllib.parse.quote(t.replace(" ", "_"))}
    print(min(i + 20, len(names)), "/", len(names), flush=True)
    time.sleep(0.5)
json.dump(out, open("descriptions.json", "w", encoding="utf-8"), ensure_ascii=False)
html = re.sub(r"/\*D\*/.*?/\*D\*/", lambda m: "/*D*/" + json.dumps(out, ensure_ascii=False) + "/*D*/", html, count=1, flags=re.S)
open("index.html", "w", encoding="utf-8").write(html)
print("Done:", len(out), "of", len(names), "items with description")

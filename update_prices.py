import csv, io, json, re, sys, datetime, urllib.request
SHEET = "1zWvtEj0_Lp6dpk1yapMZ0pX_u6P58MN3u9znnPqjRxY"
URL = "https://docs.google.com/spreadsheets/d/%s/export?format=csv&gid=%s"
ITEM_GID, WOOD_GID = "1798480138", "1131854172"
HEAD = {"User-Agent": "LT2VaultPrices/1.0 (fan project; GitHub Actions)"}
clean = lambda s: re.sub(r"\s+", " ", s or "").strip()
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def load(gid, local):
    if local:
        return open(local, encoding="utf-8").read()
    req = urllib.request.Request(URL % (SHEET, gid), headers=HEAD)
    txt = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    if txt.lstrip().lower().startswith(("<!doctype", "<html")):
        sys.exit("Sheet not readable as CSV (gid %s). Check that link sharing is on." % gid)
    return txt

def cell(r, i):
    return clean(r[i]) if 0 <= i < len(r) else ""

def parse_items(R):
    hdr = next(i for i, r in enumerate(R) if any(clean(c).lower() == "gift name" for c in r))
    H = [clean(c).lower() for c in R[hdr]]
    cols = {t: H.index(k) for t, k in (("Gift", "gift name"), ("Boxed", "boxed item name"), ("Loose", "loose item name"))}
    out = []
    for r in R[hdr + 1:]:
        for t, c in cols.items():
            name = cell(r, c)
            if not name or "object does not exist" in name.lower() or re.fullmatch(r"<.*>", name):
                continue
            price, truck, posts = cell(r, c + 1), cell(r, c + 2), cell(r, c + 3)
            if price or truck:
                out.append((t, name, price, truck, posts))
    return out

def update_items(html, rows):
    a = html.index("const items=")
    b = html.index("\n", a)
    items = json.loads(html[a + len("const items="):b].rstrip(";"))
    blank = -1 if isinstance(items[0].get("image"), int) else ""
    idx = {(norm(i["name"]), i["type"]): i for i in items}
    seen, changed, new = set(), [], []
    for t, name, price, truck, posts in rows:
        k = (norm(name), t)
        seen.add(k)
        it = idx.get(k)
        if it is None:
            it = {"section": "General", "type": t, "name": name, "price": price, "truck": truck, "posts": posts, "image": blank}
            items.append(it); idx[k] = it; new.append("%s: %s" % (t, name))
        elif (it["price"], it["truck"], it["posts"]) != (price, truck, posts):
            changed.append("%s: %s -> %s | %s -> %s" % (name, it["price"], price, it["truck"], truck))
            it["price"], it["truck"], it["posts"] = price, truck, posts
    missing = [i["name"] for i in items if (norm(i["name"]), i["type"]) not in seen]
    print("ITEMS: %d in sheet | %d changed | %d new | %d on site but not found in sheet" % (len(rows), len(changed), len(new), len(missing)))
    for x in changed[:15]: print("  changed:", x)
    for x in new[:20]: print("  NEW:", x)
    if missing: print("  not in sheet:", " | ".join(missing[:25]))
    line = "const items=" + json.dumps(items, separators=(",", ":"), ensure_ascii=False) + ";"
    return html[:a] + line + html[b:]

def update_wood(html, R):
    hdr = next(i for i, r in enumerate(R) if any(clean(c).lower() == "name" for c in r) and any("truckload" in c.lower() for c in r))
    n = [clean(c).lower() for c in R[hdr]].index("name")
    done, new = 0, []
    for r in R[hdr + 1:]:
        name = cell(r, n)
        if not name or re.fullmatch(r"<.*>", name):
            continue
        tl, t1, po = cell(r, n + 1), cell(r, n + 2), (cell(r, n + 3).split() or [""])[0]
        pat = re.compile(r'\["%s","[^"]*","[^"]*","[^"]*"' % re.escape(name))
        if pat.search(html) and '"' not in tl + t1 + po:
            html = pat.sub(lambda m: '["%s","%s","%s","%s"' % (name, tl, t1, po), html, 1); done += 1
        else:
            new.append(name)
    print("WOOD: %d updated | not on the site (add manually): %s" % (done, ", ".join(new) or "none"))
    return html

args = sys.argv[1:]
html = open("index.html", encoding="utf-8").read()
rows = parse_items(list(csv.reader(io.StringIO(load(ITEM_GID, args[0] if args else None)))))
if len(rows) < 50 and not args:
    sys.exit("Only %d items read from the sheet. Aborting without changes." % len(rows))
html = update_items(html, rows)
try:
    html = update_wood(html, list(csv.reader(io.StringIO(load(WOOD_GID, args[1] if len(args) > 1 else None)))))
except Exception as e:
    print("WOOD skipped:", repr(e)[:200])
today = datetime.date.today().isoformat()
if 'id="priceDate"' not in html:
    html = html.replace("</header>", '<p class="subtle" style="margin:8px 0 0;font-size:12px">Prices updated: <b id="priceDate">-</b></p></header>', 1)
html = re.sub(r'(<b id="priceDate">)[^<]*(</b>)', lambda m: m.group(1) + today + m.group(2), html)
open("index.html", "w", encoding="utf-8").write(html)
print("Done. Prices date:", today)

import json, io, os, urllib.parse, urllib.request
from PIL import Image
API = "https://lumber-tycoon-2.fandom.com/api.php"
HEAD = {"User-Agent": "LT2VaultImages/1.0 (fan project; GitHub Actions)"}
WOODS = ["Oak", "Elm", "Walnut", "Cherry", "Pine", "Fir", "Lava", "Birch", "Zombie", "Gold", "Koa", "Frost",
         "Cavecrawler", "Snowglow", "Palm", "Phantom", "Blue Spruce", "Spook", "Sinister", "Maple"]
ALIAS = {"Lava": ["Volcano Wood", "Volcano"], "Frost": ["Ice Wood"], "Cavecrawler": ["Blue Wood"],
         "Phantom": ["End Times Wood", "Lone Cave Wood"], "Pine": ["Fir/Pine"]}
os.makedirs("wood", exist_ok=True)

def api(**p):
    p["format"] = "json"
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers=HEAD)
    return json.load(urllib.request.urlopen(req, timeout=20))

def find(name):
    for c in [name + " Wood", name, name + " Tree"] + ALIAS.get(name, []):
        try:
            d = api(action="parse", page=c, prop="images", redirects=1)
        except Exception:
            continue
        if "parse" in d:
            return d["parse"]["title"], d["parse"]["images"]
    return None, []

def pick(images, name):
    key = name.lower().split()[0]
    low = [(f, f.lower()) for f in images if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif"))]
    out = {}
    for kind in ("tree", "log", "plank"):
        c = [f for f, l in low if kind in l and key in l]
        if c:
            out[kind] = c[0]
    return out, [f for f, l in low if key in l]

def urls(files):
    out = {}
    for i in range(0, len(files), 20):
        d = api(action="query", prop="imageinfo", iiprop="url",
                titles="|".join("File:" + f.replace("_", " ") for f in files[i:i + 20]))
        for p in d["query"]["pages"].values():
            if p.get("imageinfo"):
                out[p["title"]] = p["imageinfo"][0]["url"]
    return out

def save(url, path):
    req = urllib.request.Request(url, headers=HEAD)
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGBA")
    im.thumbnail((160, 160))
    im.save(path, "WEBP", quality=85, method=6)

saved = 0
for name in WOODS:
    slug = name.lower().replace(" ", "-")
    try:
        title, imgs = find(name)
        got, named = pick(imgs, name)
        print(name, "| page:", title, "| picked:", got, "| images with name:", named[:6], flush=True)
        if not got:
            continue
        u = urls(list(got.values()))
        for kind, f in got.items():
            url = u.get("File:" + f.replace("_", " "))
            if url:
                save(url, "wood/%s-%s.webp" % (slug, kind))
                saved += 1
    except Exception as e:
        print(name, "| ERROR:", repr(e)[:160], flush=True)
print("Done:", saved, "images saved")

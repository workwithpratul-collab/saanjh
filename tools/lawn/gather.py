"""Takes the finished render layers and the card from one folder into the site.
python3 tools/lawn/gather.py <folder>   (needs: pip install pillow numpy)"""
import json, os, re, shutil, sys
import numpy as np
from PIL import Image
src = sys.argv[1]; out = "public/lawn"; os.makedirs(out, exist_ok=True); os.makedirs("public/card", exist_ok=True)
plates = json.load(open("src/data/plates.json")); L = ["nat", "strings", "diya", "stage", "house"]
for f in sorted(os.listdir(src)):
    m = re.fullmatch(r"((dusk|haldi|sangeet|pheras|reception|hall)-\d+-[dp])\.json", f)
    if m:
        d = json.load(open(f"{src}/{f}"))
        if "max" not in d or not os.path.exists(f"{src}/{m[1]}-nat.webp"): continue
        kept = {}
        for k, v in d["max"].items():   # a layer with next to no light in it is left out
            if k == "stage" and not os.path.exists(f"{src}/{m[1]}-{k}.webp"): kept[k] = 0; continue   # no stage at dusk
            x = np.asarray(Image.open(f"{src}/{m[1]}-{k}.webp").convert("L")) / 255.0
            kept[k] = v if np.percentile(x * x * v, 99.5) > .002 else 0
        plates[m[1]] = {"max": kept, "board": [[round(x, 5) for x in p] for p in d["board"]]}
        for k in L + ["depth"]:
            a = f"{src}/{m[1]}-{k}.webp"; b = f"{out}/{m[1]}-{k}.webp"
            if k != "depth" and not kept[k]:
                if os.path.exists(b): os.remove(b)
            elif os.path.exists(a): shutil.copy(a, b)
    m = re.fullmatch(r"pass-([dp])-f(\d+)\.webp", f)
    if m:
        i = int(m[2]); to = f"{out}/pass-{m[1]}-{m[2]}.webp"
        if i < 32: shutil.copy(f"{src}/{f}", to)
        else:   # the blue hour: less violet, and darker towards night
            e = min(1, (i - 31) / 4); q = (i - 32) / 15; g = 1 + e * (np.array([.86 - .2 * q, 1.0 - .28 * q, .9 - .42 * q]) - 1)
            Image.fromarray((np.asarray(Image.open(f"{src}/{f}").convert("RGB")) * g).clip(0, 255).astype(np.uint8)).save(to, quality=82, method=6)
json.dump(plates, open("src/data/plates.json", "w"), separators=(",", ":"))
for k in "dp":
    p = f"{src}/card-{k}.png"
    if os.path.exists(p):
        i = Image.open(p).convert("RGBA"); w, h = i.size; a = np.asarray(i).copy(); a[a[..., 3] < 6] = 0; i = Image.fromarray(a)
        for s, x in (("l", 0), ("r", w // 2)): i.crop((x, 0, x + w // 2, h)).save(f"public/card/card-{k}-{s}.webp", quality=84, alpha_quality=80, method=6)
if os.path.exists(f"{src}/seal.png"): Image.open(f"{src}/seal.png").save("public/card/seal.webp", quality=88, method=6)
print(len(plates), "scenes", sum(os.path.getsize(f"{out}/{f}") for f in os.listdir(out)) // 2**20, "MB")

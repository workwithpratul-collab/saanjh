# Turns each rendered light layer into a small picture. args: names... [look]
import OpenImageIO as oi, numpy as np, json, os, sys
OUT = os.path.join(D, "..", "out", "saanjh"); G = ["nat", "strings", "diya", "stage", "house"]
def read(p):
    f = oi.ImageInput.open(p); A, N, k = [], [], 0
    while f.seek_subimage(k, 0):
        s = f.spec(); part = s.getattribute("oiio:subimagename") or s.getattribute("name") or ""
        A.append(np.asarray(f.read_image(k, 0, 0, s.nchannels, "float")).reshape(s.height, s.width, s.nchannels)); N += [c if "." in c else f"{part}.{c}" for c in s.channelnames]; k += 1
    f.close(); return np.concatenate(A, 2), [".".join(c.split(".")[-2:]) for c in N]
def write(p, a, q=90):
    a = np.ascontiguousarray(a); s = oi.ImageSpec(a.shape[1], a.shape[0], a.shape[2], "uint8"); s.attribute("Compression", f"webp:{q}" if p.endswith("webp") else f"jpeg:{q}"); s.attribute("CompressionQuality", q); s.attribute("oiio:ColorSpace", "sRGB"); f = oi.ImageOutput.create(p); f.open(p, s); f.write_image(a); f.close()
def tone(c):
    c = np.maximum(c, 0); x = c.min(2, keepdims=True); p = c.max(2, keepdims=True); t = np.where(p < .72, p, 1 - .28 ** 2 / (p + .28 - .72 + 1e-9)); c = c * t / np.maximum(p, 1e-6); g = 1 - 1 / (.12 * (p - t) + 1); return np.clip(c * (1 - g) + t * g, 0, 1) ** (1 / 2.2)
names = [a for a in sys.argv[sys.argv.index("--") + 1:]]
rng = np.random.default_rng(3)
for n in names:
    fs = sorted(f for f in os.listdir(os.path.join(OUT, "exr", n)) if f.startswith("f"))
    if fs:   # a time-lapse: plain small pictures
        base = None
        for i, f in enumerate(fs):   # after sunset the eye adapts: the picture darkens slowly and turns blue, instead of falling to black
            a, ch = read(os.path.join(OUT, "exr", n, f)); a = a[..., [[c.split(".")[-1] for c in ch].index(c) for c in "RGB"]]; m = float(a.mean()); t = i / max(1, len(fs) - 1)
            if t <= .60: base = m
            elif base: k = min(1, (t - .60) / .40); g = base * (.05 / base) ** (k ** .8) / max(m, 1e-6); a = a * max(g, .2) * (1 - k * np.array([.35, .12, -.35]) * 1.0)
            write(os.path.join(OUT, n + "-" + f[:4] + ".webp"), (tone(a) * 255 + rng.random(a.shape)).clip(0, 255).astype(np.uint8), 80)
        S = [oi.ImageBuf(os.path.join(OUT, n + "-" + f[:4] + ".webp")).get_pixels(oi.UINT8) for f in fs[::max(1, len(fs) // 6)]][:6]; write(os.path.join(OUT, n + ".jpg"), np.vstack([np.hstack(S[i:i + 3]) for i in range(0, len(S) - len(S) % 3, 3)]), 88); print(n, len(fs), flush=True); continue
    a, ch = read(os.path.join(OUT, "exr", n, "x.exr")); L = {}; meta = json.load(open(os.path.join(OUT, n + ".json"))); meta["max"] = {}
    for g in G:
        ix = [ch.index(f"{g}.{c}") for c in "RGB"]; x = np.nan_to_num(np.maximum(a[..., ix], 0)); L[g] = x; hi = float(max(np.percentile(x.max(2), 99.8 if g in ("nat", "stage") else 99.985), .02)); hi = min(max(hi, .05), 6.); meta["max"][g] = round(hi, 4)
        write(os.path.join(OUT, f"{n}-{g}.webp"), (np.clip(np.sqrt(np.clip(x / hi, 0, 1)) * 255 + rng.random(x.shape), 0, 255)).astype(np.uint8), 86)
    d = a[..., [i for i, c in enumerate(ch) if c.lower().startswith("depth")][0]]; z = np.clip(1.5 / np.maximum(d, 1.5), 0, 1); write(os.path.join(OUT, f"{n}-depth.webp"), np.repeat((z[..., None] * 255 + .5).astype(np.uint8), 3, 2), 90)
    json.dump(meta, open(os.path.join(OUT, n + ".json"), "w")); al = sum(L.values()); ev = meta.get("ev", 1.0); rows = [al] + [L[g] for g in G]
    write(os.path.join(OUT, n + ".jpg"), (tone(al * ev) * 255).astype(np.uint8), 90); s = max(1, a.shape[1] // 480); write(os.path.join(OUT, n + "-each.jpg"), (np.hstack([tone(x[::s, ::s] * ev) for x in rows[1:]]) * 255).astype(np.uint8), 85)
    print(n, meta["max"], {g: round(float(L[g].mean()), 4) for g in G}, flush=True)

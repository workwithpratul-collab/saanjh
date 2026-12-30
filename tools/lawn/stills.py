"""Photographs the finished evenings from the site itself: for browsers without 3D, the lawns page and link previews.
npm run build && npm run preview, then python3 tools/lawn/stills.py   (needs: pip install playwright pillow)"""
import io, sys
from PIL import Image
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4173/"
HIDE = "body.eve > :not(#lawn) { display: none !important } #lawn { opacity: 1 !important; transition: none !important }"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for kind, w, h in (("d", 1600, 900), ("p", 720, 1440)):
        g = b.new_context(viewport={"width": w, "height": h}).new_page(); g.goto(URL); g.wait_for_selector("html.ready", timeout=60000); g.click("[data-open]"); g.click("[data-all]"); g.wait_for_selector("body[data-step=evening]", timeout=60000); g.wait_for_timeout(5000)
        def shot(name, *extra):
            t = g.add_style_tag(content=HIDE); g.wait_for_timeout(400); i = Image.open(io.BytesIO(g.screenshot())).convert("RGB"); t.evaluate("e => e.remove()")
            i.save(f"public/lawn/still-{name}-{kind}.webp", quality=80, method=6)
            for f, size in extra: k = i.resize(size, Image.LANCZOS) if i.width * size[1] == i.height * size[0] else i.crop((0, (i.height - i.width * size[1] // size[0]) // 2, i.width, (i.height + i.width * size[1] // size[0]) // 2)).resize(size, Image.LANCZOS); k.save(f, quality=84)
        shot("dusk", *([("public/share.jpg", (1200, 630))] if kind == "d" else []))
        for s in ("haldi", "sangeet", "pheras", "reception"):
            g.evaluate(f"document.querySelector('[data-set={s}]').click()"); g.wait_for_timeout(14000); shot(s, *([("public/lawn/wide-reception.webp", (960, 540))] if kind == "d" and s == "reception" else []))
        g.evaluate("document.querySelector('[data-if=rain]').click()"); g.wait_for_timeout(16000); shot("hall", *([("public/lawn/wide-hall.webp", (960, 540))] if kind == "d" else []))
    b.close()

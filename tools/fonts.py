"""Cuts the fonts down to the letters this site uses. Run it again after changing Hindi words.
python3 tools/fonts.py   (needs: pip install fonttools brotli)"""
import json, os, subprocess
T = "node_modules/@fontsource/tiro-devanagari-hindi/files/tiro-devanagari-hindi-"
R = "node_modules/@fontsource/rozha-one/files/rozha-one-"
words = "".join(v["hi"] for v in json.load(open("src/data/words.json", encoding="utf8")).values()) + "जनवरीफ़रवरीमार्चअप्रैलमईजूनजुलाईअगस्तसितंबरअक्टूबरनवंबरदिसंबर"
hindi = ",".join(f"U+{ord(c):04X}" for c in sorted(set(words)) if 0x900 <= ord(c) <= 0x97F or ord(c) in (0x200C, 0x200D))
latin = "U+0020-007E,U+00A0,U+00B7,U+00D7,U+2013,U+2014,U+2018-201D,U+2026"
two = ",".join(f"U+{ord(c):04X}" for c in "साँझहिन्दी")
for src, out, codes in [
    (T + "devanagari-400-normal", "tiro-hi", hindi), (T + "latin-400-normal", "tiro-latin", latin), (T + "latin-ext-400-normal", "rupee", "U+20B9"), (T + "latin-400-italic", "tiro-latin-i", latin),
    (T + "devanagari-400-normal", "two", two), (R + "devanagari-400-normal", "rozha-hi", hindi), (R + "latin-400-normal", "rozha-latin", latin), (R + "devanagari-400-normal", "rozha-two", two),
]:
    subprocess.run(["pyftsubset", src + ".woff2", f"--unicodes={codes}", "--flavor=woff2", "--layout-features=*", "--no-hinting", f"--output-file=src/fonts/{out}.woff2"], check=True)
    print(out, os.path.getsize(f"src/fonts/{out}.woff2") // 1024, "KB")

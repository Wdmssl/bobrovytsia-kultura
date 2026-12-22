"""Додає до посилань на assets/site.css і assets/site.js мітку версії (?v=…),
щоб браузери після оновлення сайту одразу брали нові файли, а не старі з кешу."""
import glob, hashlib, re

for asset in ["assets/site.css", "assets/site.js"]:
    v = hashlib.md5(open(asset, "rb").read()).hexdigest()[:8]
    for page in glob.glob("*.html"):
        s = open(page, encoding="utf-8").read()
        n = re.sub(re.escape(asset) + r'(\?v=[0-9a-f]+)?"', f'{asset}?v={v}"', s)
        if n != s:
            open(page, "w", encoding="utf-8").write(n)
            print(page, asset, v)

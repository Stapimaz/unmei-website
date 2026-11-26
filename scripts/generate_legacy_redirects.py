#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ESKI SITE (Blogger) URL YONLENDIRMELERI
GitHub Pages sunucu tarafli 301 desteklemedigi icin, eski adreslerin (/2024/01/jujutsu-kaisen.html)
oldugu yerde kucuk yonlendirme sayfalari uretir: canonical + meta refresh(0) + JS.
Google bunu kalici yonlendirme gibi isler ve eski sayfanin sinyalini yeni sayfaya aktarir.

Eski URL listesi: data/legacy_urls.txt (satir basina bir yol, ornek: /2024/01/jujutsu-kaisen.html)
Eslesme bulunamazsa anasayfaya degil, ilgili animeye ya da (en kotu) ana sayfaya gider.
Yeni URL eklemek icin dosyaya satir ekleyip scripts/generate_legacy_redirects.py calistirin.
"""
import os, re, json, html, difflib

BASE_URL = "https://unmei.net"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Eski blog yazi adi -> yeni slug (otomatik eslesmeyenler icin elle duzeltmeler)
MANUAL = {
    "isekai-maou-to-shoukan-shoujou-no-dorei": "isekai-maou-to-shoukan-shoujo-no-dorei-majutsu",
    "majo-no-takkyubin-kikis-delivery-service": "majo-no-takkyuubin",
    "yahari-ore-no-seishun-love-come-wa": "yahari-ore-no-seishun-love-comedy-wa-machigatteiru-kan",
    "tokyo-ghoulre-2": "tokyo-ghoul-re-2nd-season",
}

def resolve(old_slug, slugs):
    if old_slug in MANUAL:
        return MANUAL[old_slug]
    if old_slug in slugs:
        return old_slug
    # Blogger slug'lari kisaltir; onek eslesmesi, sonra benzerlik
    pref = [s for s in slugs if s.startswith(old_slug) or old_slug.startswith(s)]
    if pref:
        return min(pref, key=len) if len(pref) == 1 else sorted(pref, key=lambda s: abs(len(s) - len(old_slug)))[0]
    m = difflib.get_close_matches(old_slug, slugs, n=1, cutoff=0.8)
    return m[0] if m else None

def main():
    with open(os.path.join(ROOT, "data", "catalog.json"), encoding="utf-8") as f:
        slugs = [i["slug"] for i in json.load(f)["items"] if i.get("slug")]
    with open(os.path.join(ROOT, "data", "legacy_urls.txt"), encoding="utf-8-sig") as f:
        paths = [l.strip() for l in f if l.strip().startswith("/")]

    for p in paths:
        m = re.match(r"^/(\d{4})/(\d{2})/([^/]+)\.html$", p)
        if not m:
            continue
        slug = resolve(m.group(3), slugs)
        target = f"{BASE_URL}/anime/{slug}/" if slug else f"{BASE_URL}/"
        out_dir = os.path.join(ROOT, m.group(1), m.group(2))
        os.makedirs(out_dir, exist_ok=True)
        page = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>Yönlendiriliyor… - Unmei Çeviri</title>
  <link rel="canonical" href="{html.escape(target)}">
  <meta http-equiv="refresh" content="0; url={html.escape(target)}">
  <script>window.location.replace({json.dumps(target)});</script>
</head>
<body>
  <p>Bu sayfa taşındı: <a href="{html.escape(target)}">{html.escape(target)}</a></p>
</body>
</html>
"""
        with open(os.path.join(out_dir, m.group(3) + ".html"), "w", encoding="utf-8") as f:
            f.write(page)
        print(f"{p}  ->  {target}")

if __name__ == "__main__":
    main()

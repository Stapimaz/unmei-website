#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UNMEI CEVIRI - MANGA / LIGHT NOVEL DETAY SAYFALARI
Her manga ve light novel icin kendi URL'sine sahip statik sayfa uretir:
  /manga/<slug>/          (data/manga.json)
  /light-novel/<slug>/    (data/light-novel.json)

Sayfa, anime detay sayfalariyla ayni yapidadir (kapak, bilgiler, ozet, bolum listesi, Disqus).
Manga listesindeki kart tiklaninca `<slug>/#oku` acilir ve okuyucu aninda otomatik acilir
(onceki deneyimle ayni). Okuyucu kapatilinca detay sayfasi gorunur.

Header / footer / okuyucu modallari manga/index.html dosyasindan okunur, boylece
tasarim tek yerden yonetilir.
"""

import os
import re
import json
import html

BASE_URL = "https://unmei.net"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KINDS = {
    "manga": {
        "data": "manga.json",
        "dir": "manga",
        "label": "Manga",
        "title_suffix": "Türkçe Manga Oku",
        "opener": "MangaReader.openManga",
        "ld_type": "ComicSeries",
        "unit": "Bölüm",
    },
    "light-novel": {
        "data": "light-novel.json",
        "dir": "light-novel",
        "label": "Light Novel",
        "title_suffix": "Türkçe Light Novel Oku",
        "opener": "LNReader.openNovel",
        "ld_type": "Book",
        "unit": "Bölüm",
    },
}


def short_text(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:-–— ")
    return cut + "…"


def load_json(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def read_shared_blocks():
    """manga/index.html icinden header, footer + okuyucu modallarini alir."""
    with open(os.path.join(ROOT, "manga", "index.html"), encoding="utf-8") as f:
        src = f.read()
    header = src[src.index("  <!-- Header -->"):src.index("  <!-- Main Content Wrapper -->")]
    footer_and_modals = src[src.index("  <!-- Footer -->"):src.index("  <!-- Scripts -->")]
    # manga/ (1 seviye) -> manga/<slug>/ (2 seviye)
    fix = lambda s: s.replace('"../', '"../../')
    return fix(header), fix(footer_and_modals)


def all_book_pages():
    """(kind, item) listesi - sitemap icin de kullanilir."""
    out = []
    for kind, cfg in KINDS.items():
        try:
            items = load_json(cfg["data"])
        except FileNotFoundError:
            continue
        for it in items:
            if it.get("slug"):
                out.append((kind, it))
    return out


def book_url(kind, slug):
    return f"{BASE_URL}/{KINDS[kind]['dir']}/{slug}/"


def generate_page(kind, item, all_pages, header, footer_modals):
    cfg = KINDS[kind]
    slug = item["slug"]
    title = item.get("title") or slug
    native = item.get("japanese_title") or item.get("romaji_title") or ""
    author = item.get("author") or ""
    artist = item.get("artist") or ""
    status = item.get("status") or ""
    year = item.get("year") or ""
    genres = item.get("genres") or []
    if isinstance(genres, str):  # olasi "['a', 'b']" bicimi
        genres = re.findall(r"'([^']+)'", genres)
    chapters = item.get("chapters") or []
    n_chapters = len(chapters) or item.get("total_chapters") or 0
    synopsis = (item.get("synopsis") or "Bu eser için Türkçe özet bilgisi yakında eklenecektir.").strip()
    cover = "../../" + (item.get("cover_image") or "assets/placeholder_poster.svg")
    abs_cover = f"{BASE_URL}/{item.get('cover_image')}" if item.get("cover_image") else ""
    url = book_url(kind, slug)

    page_title = f"{title} {cfg['title_suffix']} - Unmei Çeviri"
    facts = " · ".join(x for x in [cfg["label"], str(year) if year else "", f"{n_chapters} bölüm" if n_chapters else ""] if x)
    meta_desc = short_text(f"{title} ({facts}) Türkçe çevirisi Unmei Çeviri'de. " + synopsis, 158)
    keywords = f"{title} türkçe, {title} türkçe {cfg['label'].lower()}, {title} oku, {title} unmei, unmei çeviri"

    # --- JSON-LD ---
    work = {
        "@type": cfg["ld_type"],
        "@id": f"{url}#work",
        "name": title,
        "description": short_text(synopsis, 300),
        "inLanguage": "tr",
        "genre": genres,
        "url": url,
    }
    if abs_cover:
        work["image"] = abs_cover
    if native:
        work["alternateName"] = native
    if author:
        work["author"] = {"@type": "Person", "name": author}
    if artist and artist != author:
        work["illustrator"] = {"@type": "Person", "name": artist}
    if year:
        work["datePublished"] = str(year)
    if cfg["ld_type"] == "Book":
        work["bookFormat"] = "https://schema.org/EBook"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            work,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Manga ve LN", "item": f"{BASE_URL}/manga/"},
                    {"@type": "ListItem", "position": 2, "name": title, "item": url},
                ],
            },
        ],
    }
    jsonld = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")

    # --- Govde parcalari ---
    esc = html.escape
    opener = cfg["opener"]
    slug_js = "'" + slug + "'"  # onclick="..." icinde cift tirnak kullanilamaz

    meta_items = []
    if author:
        meta_items.append(f'<span class="detail-meta-item">Yazar: <strong>{esc(author)}</strong></span>')
    if artist and artist != author:
        meta_items.append(f'<span class="detail-meta-item">Çizer: <strong>{esc(artist)}</strong></span>')
    meta_items.append(f'<span class="detail-meta-item">{esc(cfg["label"])}</span>')
    if year:
        meta_items.append(f'<span class="detail-meta-item">{esc(str(year))}</span>')
    meta_items.append(f'<span class="detail-meta-item">{n_chapters} Bölüm</span>')
    if status:
        meta_items.append(f'<span class="detail-meta-item">{esc(status)}</span>')

    genre_chips = "".join(f'<span class="genre-tag">{esc(g)}</span>' for g in genres)

    rows = []
    for ch in chapters:
        num = ch.get("chapter_num")
        ch_title = esc(ch.get("title") or f"Bölüm {num}")
        extra = ""
        if kind == "manga":
            extra = f'<td class="col-size">{len(ch.get("pages") or [])} sayfa</td>'
        rows.append(
            f'<tr><td class="col-ep">#{esc(str(num))}</td>'
            f'<td class="col-name"><a class="chapter-link" href="/{cfg["dir"]}/{slug}/#oku" '
            f'onclick="{opener}({slug_js}, {json.dumps(num)}); return false;">{ch_title}</a></td>{extra}</tr>'
        )
    extra_th = '<th style="width: 90px;">Sayfa</th>' if kind == "manga" else ""
    chapters_block = f"""
          <div class="section-block" id="detail-episodes-section">
            <div class="episodes-top-bar">
              <h3 class="section-heading mb-0">Bölümler ({n_chapters})</h3>
            </div>
            <div class="episodes-table-wrapper">
              <table class="episodes-table">
                <thead>
                  <tr>
                    <th style="width: 60px;">Bölüm</th>
                    <th>Başlık</th>
                    {extra_th}
                  </tr>
                </thead>
                <tbody>
                  {''.join(rows)}
                </tbody>
              </table>
            </div>
          </div>
"""

    others = [(k, it) for k, it in all_pages if not (k == kind and it["slug"] == slug)]
    related_block = ""
    if others:
        links = "".join(
            f'<a class="genre-tag" href="/{KINDS[k]["dir"]}/{it["slug"]}/">{esc(it.get("title", ""))}</a> '
            for k, it in others
        )
        related_block = f"""
          <div class="section-block" id="detail-related-section">
            <h3 class="section-heading">Diğer Manga ve Light Novel Çevirilerimiz</h3>
            <div class="detail-genres">{links}</div>
          </div>
"""

    page = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(meta_desc)}">
  <meta name="keywords" content="{esc(keywords)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">

  <!-- Open Graph / Twitter -->
  <meta property="og:type" content="book">
  <meta property="og:site_name" content="Unmei Çeviri">
  <meta property="og:locale" content="tr_TR">
  <meta property="og:title" content="{esc(page_title)}">
  <meta property="og:description" content="{esc(meta_desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{esc(abs_cover)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(page_title)}">
  <meta name="twitter:description" content="{esc(meta_desc)}">
  <meta name="twitter:image" content="{esc(abs_cover)}">

  <link rel="icon" type="image/png" sizes="180x180" href="../../assets/favicon.png?v=2">
  <link rel="shortcut icon" href="../../favicon.ico?v=2">

  <!-- Google Fonts -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Pacifico&family=Outfit:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">

  <!-- CSS -->
  <link rel="stylesheet" href="../../css/style.css">

  <!-- Schema.org Structured Data -->
  <script type="application/ld+json">
  {jsonld}
  </script>

  <script>
    window.UNMEI_ROOT = "../../";
    window.UNMEI_BOOK = {{ kind: {json.dumps(kind)}, slug: {slug_js} }};
  </script>
</head>
<body>

{header}
  <!-- Main Content Wrapper -->
  <main class="container">

    <div id="view-catalog" class="hidden"></div>

    <!-- {esc(cfg['label'])} DETAY SAYFASI -->
    <div id="view-detail" class="active">
      <div class="detail-nav-bar">
        <a href="/manga/" class="back-btn" id="book-back-link">
          <svg width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
          </svg>
          Manga ve LN
        </a>
      </div>

      <div class="detail-content-layout">
        <!-- Sol Kolon: Kapak -->
        <div class="detail-sidebar">
          <div class="detail-poster-box">
            <img src="{esc(cover)}" alt="{esc(title)} Kapağı" id="detail-poster">
          </div>
          <a href="/{cfg['dir']}/{slug}/#oku" class="gdrive-folder-btn book-read-btn" onclick="{opener}({slug_js}, 1); return false;">
            <span>Okumaya Başla</span>
          </a>
        </div>

        <!-- Sağ Kolon -->
        <div class="detail-main-info">
          <div class="detail-title-section">
            <h1 id="detail-title">{esc(title)}</h1>
            <div class="detail-native-title" id="detail-native-title">{esc(native)}</div>
          </div>

          <div class="detail-meta-list" id="detail-meta-list">
            {''.join(meta_items)}
          </div>

          <div class="detail-genres" id="detail-genres">
            {genre_chips}
          </div>

          <!-- Özet -->
          <div class="section-block">
            <h3 class="section-heading">Özet</h3>
            <p class="synopsis-text" id="detail-synopsis-text">{esc(synopsis)}</p>
          </div>
{chapters_block}{related_block}
          <!-- Yorumlar -->
          <div class="section-block">
            <h3 class="section-heading">Yorumlar</h3>
            <div class="comments-container">
              <div id="disqus_thread"></div>
            </div>
          </div>

        </div>
      </div>
    </div>

  </main>

{footer_modals}
  <!-- Scripts -->
  <script src="../../js/rating.js"></script>
  <script src="../../js/disqus.js"></script>
  <script src="../../js/leaderboard.js"></script>
  <script src="../../js/flappy.js"></script>
  <script src="../../js/manga-reader.js"></script>
  <script src="../../js/ln-reader.js"></script>
  <script src="../../js/app.js"></script>
  <script>
    // Listeden gelen tiklama (#oku): okuyucuyu aninda ac (onceki deneyimle ayni).
    // Dogrudan ziyaretlerde (ör. Google) detay sayfasi gorunur.
    document.addEventListener('DOMContentLoaded', function () {{
      if (window.location.hash === '#oku') {{
        {opener}({slug_js}, 1);
      }}
      if (window.DisqusManager) {{
        DisqusManager.loadComments({slug_js}, {json.dumps(title)}, {json.dumps(kind)});
      }}
    }});
  </script>
</body>
</html>
"""
    out_dir = os.path.join(ROOT, cfg["dir"], slug)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"[OK] {cfg['dir']}/{slug}/index.html")


def main():
    header, footer_modals = read_shared_blocks()
    pages = all_book_pages()
    for kind, item in pages:
        generate_page(kind, item, pages, header, footer_modals)
    print(f"[SUCCESS] {len(pages)} manga/light novel sayfasi uretildi")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UNMEI ÇEVİRİ - SEO STATIC PAGE & SITEMAP GENERATOR
Generates clean, pre-rendered static HTML files for all anime series,
as well as sitemap.xml and robots.txt for Google Search Console.
"""

import os
import json
import re
import html
import datetime
from xml.sax.saxutils import escape as xml_escape

BASE_URL = "https://unmei.net"
WORKSPACE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(WORKSPACE_DIR, "data", "catalog.json")
INDEX_PATH = os.path.join(WORKSPACE_DIR, "index.html")

def clean_title(title):
    if not title:
        return ""
    return re.sub(r'\s*\((?:TV|Film)\)', '', title, flags=re.IGNORECASE).strip()

def clean_synopsis(syn):
    if not syn:
        return "Bu anime için Türkçe özet bilgisi yakında eklenecektir."
    # catalog.json'da satir sonlari "\r\n" yerine duz "rn" olarak kaydedilmis.
    # Kelime icindeki "rn" (Modern, Infernal, Tilarna...) bozulmasin diye sadece
    # bir sonraki karakter buyuk harf / tirnak / rakam ise satir sonu say.
    syn = re.sub(r'(?:rn)+(?=[A-ZÇĞİÖŞÜ“"\'(\[\d])', '\n\n', syn)
    return syn.strip()

def short_text(text, limit):
    """Metni kelime ortasinda kesmeden limit karaktere indirir."""
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(',;:-–— ')
    return cut + "…"

def format_size(size_mb):
    if not size_mb or size_mb <= 0:
        return "-"
    if size_mb >= 1024:
        return f"{round(size_mb / 1024)} GB"
    return f"{round(size_mb)} MB"

def generate_sitemap(items):
    # Google changefreq/priority degerlerini yok sayar; guvendigi tek sinyal <lastmod>.
    sitemap_path = os.path.join(WORKSPACE_DIR, "sitemap.xml")
    today = datetime.date.today().isoformat()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        '  <url>',
        f'    <loc>{BASE_URL}/</loc>',
        f'    <lastmod>{today}</lastmod>',
        '  </url>',
        '  <url>',
        f'    <loc>{BASE_URL}/hakkimizda/</loc>',
        f'    <lastmod>{today}</lastmod>',
        '  </url>',
        '  <url>',
        f'    <loc>{BASE_URL}/manga/</loc>',
        f'    <lastmod>{today}</lastmod>',
        '  </url>'
    ]
    for item in items:
        slug = item.get("slug")
        if not slug:
            continue
        lines.append('  <url>')
        lines.append(f'    <loc>{BASE_URL}/anime/{slug}/</loc>')
        lines.append(f'    <lastmod>{today}</lastmod>')
        lines.append('  </url>')

    # Manga / Light Novel detay sayfaları (scripts/generate_manga_pages.py)
    book_count = 0
    for data_file, url_dir in (("manga.json", "manga"), ("light-novel.json", "light-novel")):
        path = os.path.join(WORKSPACE_DIR, "data", data_file)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as bf:
            for book in json.load(bf):
                if not book.get("slug"):
                    continue
                lines.append('  <url>')
                lines.append(f'    <loc>{BASE_URL}/{url_dir}/{book["slug"]}/</loc>')
                lines.append(f'    <lastmod>{today}</lastmod>')
                lines.append('  </url>')
                book_count += 1

    lines.append('</urlset>\n')

    with open(sitemap_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[OK] sitemap.xml created ({len(items) + book_count + 3} URLs)")

def generate_robots():
    robots_path = os.path.join(WORKSPACE_DIR, "robots.txt")
    content = f"""User-agent: *
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
"""
    with open(robots_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("[OK] robots.txt created")

def related_items(item, all_items, limit=8):
    """Ayni turleri / studyoyu paylasan animeleri bulur (ic baglanti icin)."""
    my_genres = set(item.get("genres_tr") or [])
    my_studio = item.get("studio")
    scored = []
    for other in all_items:
        if other.get("slug") == item.get("slug") or not other.get("slug"):
            continue
        score = len(my_genres & set(other.get("genres_tr") or []))
        if my_studio and other.get("studio") == my_studio:
            score += 2
        if score > 0:
            scored.append((-score, other.get("title", ""), other))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in scored[:limit]]

def generate_anime_page(item, all_items=()):
    slug = item.get("slug")
    if not slug:
        return

    out_dir = os.path.join(WORKSPACE_DIR, "anime", slug)
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "index.html")

    title = clean_title(item.get("title", ""))
    native_title = item.get("japanese_title") or item.get("romaji_title") or ""
    studio = item.get("studio") or "Bilinmiyor"
    category = item.get("category") or "TV"
    year = item.get("year") or ""
    episodes_count = item.get("episodes_count") or len(item.get("episodes", [])) or 0
    synopsis = clean_synopsis(item.get("synopsis"))
    cover_image = item.get("cover_image") or "../../assets/placeholder_poster.svg"
    banner_image = item.get("banner_image") or cover_image
    genres = item.get("genres_tr") or []
    episodes = item.get("episodes") or []
    gdrive_url = item.get("gdrive_url") or "#"

    # Meta keywords
    keywords = f"{title} türkçe, {title} türkçe altyazı, {title} türkçe izle, {title} unmei, {title} unmei çeviri, unmei çeviri"

    # Pre-render episodes table rows
    ep_rows = []
    for ep in episodes:
        num = ep.get("episode_num", 1)
        name = html.escape(ep.get("filename") or f"{title} {num}. Bölüm")
        codec = html.escape(ep.get("codec") or "x264")
        res = html.escape(ep.get("resolution") or "1080p")
        sz = format_size(ep.get("size_mb", 0))
        ep_rows.append(f"""
          <tr>
            <td class="col-ep">#{num}</td>
            <td class="col-name" title="{name}">{name}</td>
            <td class="col-codec">{codec}</td>
            <td class="col-res">{res}</td>
            <td class="col-size">{sz}</td>
          </tr>
        """)
    episodes_html = "".join(ep_rows)

    # Genre chips
    genre_chips = "".join([f'<span class="genre-tag">{html.escape(g)}</span>' for g in genres])

    # Check if special YouTube embed
    youtube_id = item.get("youtube_id")
    if slug == "yeon-ae-halujeon" or youtube_id:
        vid = youtube_id or "AYxgS9FDRY4"
        youtube_url = item.get("youtube_url") or f"https://youtu.be/{vid}"
        episodes_block = f"""
          <!-- YouTube Özel Video Bölümü -->
          <div class="section-block" id="detail-youtube-section">
            <div class="episodes-top-bar">
              <h3 class="section-heading mb-0">Bölümler ({episodes_count} Bölüm - YouTube Tek Parça)</h3>
            </div>
            <div class="youtube-player-wrapper">
              <iframe id="detail-youtube-iframe" src="https://www.youtube-nocookie.com/embed/{vid}" title="{html.escape(title)} Türkçe Altyazılı Tek Parça" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>
            </div>
            <div class="youtube-note-box">
              <div class="youtube-note-text">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" style="color: #ff0033; flex-shrink: 0;">
                  <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                </svg>
                <span>Tüm kısa bölümler tek parça halinde YouTube üzerinden izlenebilir.</span>
              </div>
              <a id="detail-youtube-link" href="{youtube_url}" target="_blank" rel="noopener noreferrer" class="youtube-open-link">
                <span>YouTube'da Aç</span>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                  <polyline points="15 3 21 3 21 9"></polyline>
                  <line x1="10" y1="14" x2="21" y2="3"></line>
                </svg>
              </a>
            </div>
          </div>
"""
    else:
        episodes_block = f"""
          <!-- Bölümler Tablosu -->
          <div class="section-block" id="detail-episodes-section">
            <div class="episodes-top-bar">
              <h3 class="section-heading mb-0">Bölümler (<span id="detail-episodes-count">{episodes_count}</span>)</h3>
              <a id="detail-gdrive-btn" href="{html.escape(gdrive_url)}" target="_blank" rel="noopener noreferrer" class="gdrive-folder-btn" title="Google Drive Klasörü">
                <svg class="gdrive-btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
                </svg>
                <span>Klasör Bağlantısı</span>
              </a>
            </div>

            <div class="episodes-table-wrapper">
              <table class="episodes-table">
                <thead>
                  <tr>
                    <th style="width: 60px;">Bölüm</th>
                    <th>Dosya Adı</th>
                    <th style="width: 90px;">Codec</th>
                    <th style="width: 80px;">Kalite</th>
                    <th style="width: 90px;">Boyut</th>
                  </tr>
                </thead>
                <tbody id="detail-episodes-body">
                  {episodes_html}
                </tbody>
              </table>
            </div>
          </div>
"""

    page_title = f"{title} Türkçe Altyazılı - Unmei Çeviri"
    facts = " · ".join(x for x in [str(year) if year else "", studio if studio != "Bilinmiyor" else "", f"{episodes_count} bölüm" if episodes_count else ""] if x)
    meta_desc = short_text(f"{title} ({facts}) Türkçe altyazılı anime arşivi. " + synopsis.replace("\n", " "), 158)

    def absolute(url):
        if url.startswith("http"):
            return url
        return BASE_URL + "/" + url.lstrip("./")
    abs_image = absolute(cover_image)

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "TVSeries",
                "@id": f"{BASE_URL}/anime/{slug}/#series",
                "name": title,
                "description": short_text(synopsis.replace("\n", " "), 300),
                "image": abs_image,
                "genre": genres,
                "numberOfEpisodes": episodes_count,
                "inLanguage": "ja",
                "url": f"{BASE_URL}/anime/{slug}/",
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Anime", "item": f"{BASE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": title, "item": f"{BASE_URL}/anime/{slug}/"},
                ],
            },
        ],
    }
    if native_title and native_title != title:
        ld["@graph"][0]["alternateName"] = native_title
    if studio and studio != "Bilinmiyor":
        ld["@graph"][0]["productionCompany"] = {"@type": "Organization", "name": studio}
    # "</" dizisi <script> blogunu erken kapatmasin diye kacirilir
    jsonld = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")

    related = related_items(item, all_items)
    if related:
        links = "".join(
            f'<a class="genre-tag" href="/anime/{o["slug"]}/">{html.escape(clean_title(o.get("title", "")))}</a> '
            for o in related
        )
        related_block = f"""<!-- Benzer Animeler (ic baglanti) -->
          <div class="section-block" id="detail-related-section">
            <h3 class="section-heading">Benzer Animeler</h3>
            <div class="detail-genres">{links}</div>
          </div>
"""
    else:
        related_block = ""

    page_html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <meta name="keywords" content="{html.escape(keywords)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{BASE_URL}/anime/{slug}/">

  <!-- Open Graph / Twitter -->
  <meta property="og:type" content="video.tv_show">
  <meta property="og:site_name" content="Unmei Çeviri">
  <meta property="og:locale" content="tr_TR">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{html.escape(meta_desc)}">
  <meta property="og:url" content="{BASE_URL}/anime/{slug}/">
  <meta property="og:image" content="{html.escape(abs_image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(page_title)}">
  <meta name="twitter:description" content="{html.escape(meta_desc)}">
  <meta name="twitter:image" content="{html.escape(abs_image)}">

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
    window.UNMEI_SLUG = "{slug}";
  </script>
</head>
<body>

  <!-- Header -->
  <header class="site-header">
    <div class="container header-inner">
      <a href="/" class="brand-wrapper" id="brand-link" aria-label="Unmei Çeviri">
        <img src="../../assets/header_logo.png" alt="Unmei Çeviri" class="header-logo-img">
      </a>

      <nav class="main-nav">
        <a href="/" class="nav-link active" id="nav-anime">Anime</a>
        <a href="/manga/" class="nav-link" id="nav-manga">Manga ve LN</a>
        <a href="/hakkimizda/" class="nav-link" id="nav-about">Hakkımızda</a>
      </nav>
    </div>
  </header>

  <!-- Main Content Wrapper -->
  <main class="container">

    <!-- 1. CATALOG VIEW (HIDDEN IN DIRECT ANIME URL) -->
    <div id="view-catalog" class="hidden">
      <section class="trending-section" id="trending-section" style="display: none;"></section>
      <div class="anime-grid" id="anime-grid"></div>
    </div>

    <!-- 2. FULL-PAGE ANIME DETAIL VIEW -->
    <div id="view-detail" class="active">
      <!-- Full-Width Letterboxd Backdrop -->
      <div class="letterboxd-backdrop-container" id="detail-banner" style="background-image: url('{banner_image}');"></div>

      <div class="detail-nav-bar">
        <button class="back-btn" id="detail-back-btn">
          <svg width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
          </svg>
          Animeler
        </button>
      </div>

      <!-- Detail Layout (2 Columns) -->
      <div class="detail-content-layout">
        <!-- Sol Kolon: Afiş -->
        <div class="detail-sidebar">
          <div class="detail-poster-box">
            <img src="{cover_image}" alt="{html.escape(title)} Afişi" id="detail-poster">
          </div>
        </div>

        <!-- Sağ Kolon: Başlık, Bilgiler, Özet, Oylama, Bölümler, Yorumlar -->
        <div class="detail-main-info">
          <div class="detail-title-section">
            <h1 id="detail-title">{html.escape(title)}</h1>
            <div class="detail-native-title" id="detail-native-title">{html.escape(native_title)}</div>
          </div>

          <div class="detail-meta-list" id="detail-meta-list">
            <span class="detail-meta-item">Stüdyo: <strong>{html.escape(studio)}</strong></span>
            <span class="detail-meta-item">{html.escape(category)}</span>
            <span class="detail-meta-item">{html.escape(str(year))}</span>
            <span class="detail-meta-item">{episodes_count} Bölüm</span>
          </div>

          <div class="detail-genres" id="detail-genres">
            {genre_chips}
          </div>

          <!-- Özet -->
          <div class="section-block">
            <h3 class="section-heading">Özet</h3>
            <p class="synopsis-text" id="detail-synopsis-text">{html.escape(synopsis)}</p>
          </div>

          <!-- Oylama (Dual Rating) -->
          <div class="section-block">
            <h3 class="section-heading">Değerlendirme</h3>
            <div class="ratings-panel">
              <div id="rating-anime-container"></div>
              <div class="ratings-divider"></div>
              <div id="rating-translation-container"></div>
            </div>
          </div>

          {episodes_block}

          {related_block}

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

    <!-- 3. MANGA VIEW -->
    <div id="view-manga" class="hidden static-page-view">
      <div class="static-page-header">
        <h1 class="static-page-title">Manga</h1>
      </div>
      <div class="static-page-body">
        <div class="manga-notice-card">
          <p>Manga arşivimiz yakında paylaşılacaktır.</p>
        </div>
      </div>
    </div>

    <!-- 4. HAKKIMIZDA VIEW -->
    <div id="view-about" class="hidden static-page-view">
      <div class="static-page-header">
        <h1 class="static-page-title">Hakkımızda</h1>
      </div>
      <div class="static-page-body">
        <div class="about-hero-card">
          <h2 class="about-hero-title">Bir Tutkunun Dijital Mirası</h2>
          <p class="about-hero-text">
            <strong>Unmei Çeviri</strong>, 6 Ekim 2017 tarihinde kurulan ve 2022 yılına kadar anime dünyasında kesintisiz Türkçe çeviriler üreten bağımsız bir fansub oluşumudur.
          </p>
        </div>
      </div>
    </div>

  </main>

  <!-- Footer -->
  <footer class="site-footer">
    <div class="container footer-content">
      <div class="footer-brand-section">
        <img src="../../assets/logo.png" alt="Unmei Çeviri" class="footer-logo">
      </div>
      <div class="footer-links">
        <a href="/" class="footer-link">Anime</a>
        <span class="footer-dot">•</span>
        <a href="/manga/" class="footer-link">Manga ve LN</a>
        <span class="footer-dot">•</span>
        <a href="/hakkimizda/" class="footer-link">Hakkımızda</a>
      </div>
      <!-- Social Media Links (Monochrome Icons) -->
      <div class="footer-socials">
        <a href="https://discord.gg/S4MUGXsqsd" target="_blank" rel="noopener noreferrer" class="footer-social-link" title="Discord" aria-label="Discord">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
            <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994.021-.041.001-.09-.041-.106a13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.929 1.793 8.18 1.793 12.061 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.893.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.028zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z"/>
          </svg>
        </a>
        <a href="https://www.instagram.com/unmeifansubb/" target="_blank" rel="noopener noreferrer" class="footer-social-link" title="Instagram" aria-label="Instagram">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>
            <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>
            <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>
          </svg>
        </a>
        <a href="https://www.youtube.com/@unmeifansub9267" target="_blank" rel="noopener noreferrer" class="footer-social-link" title="YouTube" aria-label="YouTube">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
            <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
          </svg>
        </a>
      </div>
      <div class="footer-bottom">
        <p class="footer-copy">© 2017 – 2026 Unmei Çeviri. Tüm hakları saklıdır.</p>
      </div>
    </div>
  </footer>

  <!-- Scripts -->
  <script src="../../js/rating.js"></script>
  <script src="../../js/disqus.js"></script>
  <script src="../../js/leaderboard.js"></script>
  <script src="../../js/flappy.js"></script>
  <script src="../../js/app.js"></script>
</body>
</html>
"""
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(page_html)

def generate_subpage(slug, title, desc):
    out_dir = os.path.join(WORKSPACE_DIR, slug)
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "index.html")

    is_about = (slug == "hakkimizda")
    is_manga = (slug == "manga")

    about_class = "active" if is_about else "hidden"
    manga_class = "active" if is_manga else "hidden"

    page_html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} - Unmei Çeviri</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="{BASE_URL}/{slug}/">

  <link rel="icon" type="image/png" sizes="180x180" href="../assets/favicon.png?v=2">
  <link rel="shortcut icon" href="../favicon.ico?v=2">

  <!-- Google Fonts -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Pacifico&family=Outfit:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">

  <!-- CSS -->
  <link rel="stylesheet" href="../css/style.css">

  <script>
    window.UNMEI_ROOT = "../";
  </script>
</head>
<body>

  <!-- Header -->
  <header class="site-header">
    <div class="container header-inner">
      <a href="../#/anime" class="brand-wrapper" id="brand-link" aria-label="Unmei Çeviri">
        <img src="../assets/header_logo.png" alt="Unmei Çeviri" class="header-logo-img">
      </a>

      <nav class="main-nav">
        <a href="../#/anime" class="nav-link" id="nav-anime">Anime</a>
        <a href="../#/manga" class="nav-link {'active' if is_manga else ''}" id="nav-manga">Manga</a>
        <a href="../#/hakkimizda" class="nav-link {'active' if is_about else ''}" id="nav-about">Hakkımızda</a>
      </nav>
    </div>
  </header>

  <!-- Main Content Wrapper -->
  <main class="container">

    <div id="view-catalog" class="hidden"></div>
    <div id="view-detail" class="hidden"></div>

    <!-- MANGA VIEW -->
    <div id="view-manga" class="{manga_class} static-page-view">
      <div class="static-page-header">
        <h1 class="static-page-title">Manga</h1>
      </div>
      <div class="static-page-body">
        <div class="manga-notice-card">
          <p>Manga arşivimiz yakında paylaşılacaktır.</p>
        </div>
      </div>
    </div>

    <!-- HAKKIMIZDA VIEW -->
    <div id="view-about" class="{about_class} static-page-view">
      <div class="static-page-header">
        <h1 class="static-page-title">Hakkımızda</h1>
      </div>
      <div class="static-page-body">
        <div class="about-hero-card">
          <h2 class="about-hero-title">Bir Tutkunun Dijital Mirası</h2>
          <p class="about-hero-text">
            <strong>Unmei Çeviri</strong>, 6 Ekim 2017 tarihinde kurulan ve 2022 yılına kadar anime dünyasında kesintisiz Türkçe çeviriler üreten bağımsız bir fansub oluşumudur.
          </p>
        </div>
      </div>
    </div>

  </main>

  <!-- Footer -->
  <footer class="site-footer">
    <div class="container footer-content">
      <div class="footer-brand-section">
        <img src="../assets/logo.png" alt="Unmei Çeviri" class="footer-logo">
      </div>
      <div class="footer-links">
        <a href="../#/anime" class="footer-link">Anime</a>
        <span class="footer-dot">•</span>
        <a href="../#/manga" class="footer-link">Manga</a>
        <span class="footer-dot">•</span>
        <a href="../#/hakkimizda" class="footer-link">Hakkımızda</a>
      </div>
      <div class="footer-bottom">
        <p class="footer-copy">© 2017 – 2026 Unmei Çeviri. Tüm hakları saklıdır.</p>
      </div>
    </div>
  </footer>

  <!-- Scripts -->
  <script src="../js/rating.js"></script>
  <script src="../js/disqus.js"></script>
  <script src="../js/leaderboard.js"></script>
  <script src="../js/flappy.js"></script>
  <script src="../js/app.js"></script>
</body>
</html>
"""
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"[OK] {slug}/index.html created")

def main():
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: {CATALOG_PATH} not found.")
        return

    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    items = catalog.get("items", [])
    print(f"Found {len(items)} catalog items. Generating SEO pages...")

    generate_sitemap(items)
    generate_robots()

    for it in items:
        generate_anime_page(it, items)

    print(f"[SUCCESS] All {len(items)} anime static pages generated successfully!")

if __name__ == "__main__":
    main()

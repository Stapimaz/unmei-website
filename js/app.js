/**
 * UNMEI FANSUB - MINIMAL CATALOG & FULL-PAGE NAVIGATION APPLICATION
 */

const API_BASE = "https://unmei-rating-api.stapimazgraphics.workers.dev";
let catalogData = null;
let isCatalogManuallyExpanded = sessionStorage.getItem("unmei_catalog_expanded") === "true";
let savedCatalogScrollY = parseInt(sessionStorage.getItem("unmei_catalog_scroll") || "0", 10);
let currentFilters = {
  search: "",
  status: "all",
  format: "all",
  sort: "name_asc"
};

document.addEventListener("DOMContentLoaded", () => {
  initApp();
});

async function initApp() {
  setupEventListeners();
  updateTrendingBadge();

  // Support ?q= or ?search= query parameter from redirects or direct links
  try {
    const urlParams = new URLSearchParams(window.location.search);
    const q = urlParams.get("q") || urlParams.get("search");
    if (q) {
      currentFilters.search = q.trim();
      const searchInput = document.getElementById("search-input");
      if (searchInput) searchInput.value = q.trim();
    }
  } catch (e) {}

  try {
    const rootPath = window.UNMEI_ROOT || "";
    const res = await fetch(rootPath + "data/catalog.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    catalogData = await res.json();
    renderTrending();
    renderCatalog();
    handleRouting();
  } catch (err) {
    console.error("Catalog load error:", err);
    const grid = document.getElementById("anime-grid");
    if (grid) {
      grid.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; color: var(--text-muted);">
          Katalog verisi yüklenemedi. Lütfen sayfayı yenileyin.
        </div>
      `;
    }
  }
}

function filterAndSortItems() {
  if (!catalogData || !catalogData.items) return [];

  let items = [...catalogData.items];

  // Arama
  if (currentFilters.search.trim()) {
    const q = currentFilters.search.toLowerCase().trim();
    items = items.filter(it => {
      const matchTitle = (it.title || "").toLowerCase().includes(q);
      const matchRomaji = (it.romaji_title || "").toLowerCase().includes(q);
      const matchEnglish = (it.english_title || "").toLowerCase().includes(q);
      const matchNative = (it.japanese_title || "").toLowerCase().includes(q);
      const matchStudio = (it.studio || "").toLowerCase().includes(q);
      const matchGenres = (it.genres_tr || []).some(g => g.toLowerCase().includes(q));
      return matchTitle || matchRomaji || matchEnglish || matchNative || matchStudio || matchGenres;
    });
  }

  // Durum
  if (currentFilters.status !== "all") {
    if (currentFilters.status === "TAMAMLANDI") {
      items = items.filter(it => it.status === "TAMAMLANDI");
    } else if (currentFilters.status === "YARIM_KALAN") {
      items = items.filter(it => it.status !== "TAMAMLANDI");
    } else {
      items = items.filter(it => it.status === currentFilters.status);
    }
  }

  // Format
  if (currentFilters.format !== "all") {
    items = items.filter(it => it.category === currentFilters.format);
  }

  // Sıralama
  items.sort((a, b) => {
    switch (currentFilters.sort) {
      case "name_asc":
        return a.title.localeCompare(b.title, 'tr');
      case "name_desc":
        return b.title.localeCompare(a.title, 'tr');
      case "episodes_desc":
        return b.episodes_count - a.episodes_count;
      case "score_anilist":
        return (b.anilist_score || 0) - (a.anilist_score || 0);
      case "year_desc":
        return (b.year || 0) - (a.year || 0);
      default:
        return 0;
    }
  });

  return items;
}

function updateTrendingBadge() {
  const badge = document.getElementById("trending-badge");
  if (!badge) return;
  const now = new Date();
  const month = now.toLocaleDateString("tr-TR", { month: "long" });
  const capitalizedMonth = month.charAt(0).toLocaleUpperCase("tr-TR") + month.slice(1);
  badge.textContent = `${capitalizedMonth} ${now.getFullYear()}`;
}

function renderTrending() {
  updateTrendingBadge();
  const track = document.getElementById("trending-track");
  if (!track || !catalogData || !catalogData.items) return;

  const eyeIconSvg = `
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
      <circle cx="12" cy="12" r="3"></circle>
    </svg>
  `;

  const cleanTitle = (t) => (t || "").replace(/\s*\((?:TV|Film)\)/gi, '').trim();

  const formatViews = (v) => {
    const num = Number(v) || 0;
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return String(num);
  };

  function buildTrendingHtml(itemsWithViews) {
    if (!itemsWithViews || itemsWithViews.length === 0) return "";
    const top1 = itemsWithViews[0];
    const others = itemsWithViews.slice(1, 5);

    const top1Html = `
      <a href="/anime/${top1.anime.slug}/" class="spotlight-card" data-slug="${top1.anime.slug}">
        <span class="rank-badge">#1</span>
        <div class="card-backdrop" style="background-image: url('${top1.anime.banner_image || top1.anime.cover_image}');"></div>
        <div class="card-overlay"></div>
        <div class="card-inner-content">
          <div class="card-top-row">
            <div class="trending-views-pill">
              ${eyeIconSvg}
              <span>${formatViews(top1.views)}</span>
            </div>
          </div>
          <div class="spotlight-bottom-info">
            <h3 class="spotlight-title">${cleanTitle(top1.anime.title)}</h3>
          </div>
        </div>
      </a>
    `;

    const othersHtml = `
      <div class="trending-side-grid">
        ${others.map((item, idx) => {
          const rank = idx + 2;
          const bgImg = item.anime.banner_image || item.anime.cover_image || "assets/placeholder_poster.svg";

          return `
            <a href="/anime/${item.anime.slug}/" class="side-trending-card" data-slug="${item.anime.slug}">
              <span class="rank-badge">#${rank}</span>
              <div class="card-backdrop" style="background-image: url('${bgImg}');"></div>
              <div class="card-overlay"></div>
              <div class="card-inner-content">
                <div class="card-top-row">
                  <div class="trending-views-pill">
                    ${eyeIconSvg}
                    <span>${formatViews(item.views)}</span>
                  </div>
                </div>
                <div class="side-bottom-info">
                  <h4 class="side-card-title" title="${item.anime.title}">${cleanTitle(item.anime.title)}</h4>
                </div>
              </div>
            </a>
          `;
        }).join('')}
      </div>
    `;

    return top1Html + othersHtml;
  }

  // Alfabetik tamamlama fonksiyonu:
  // Görüntülenmesi olmayan yerler veya API yanıtı gelene kadarki boşluklar katalogdaki animelerle alfabetik doldurulur
  function getAlphabeticalFillers(excludeSlugs = [], count = 5) {
    return catalogData.items
      .filter(it => !excludeSlugs.includes(it.slug) && (it.episodes_count || 0) > 0)
      .sort((a, b) => (a.title || "").localeCompare(b.title || "", "tr"))
      .slice(0, count)
      .map(it => ({ anime: it, views: 0 }));
  }

  // İlk render: Alfabetik animeler ve 0 izlenme (gerçek sıfır başlangıç)
  const initialList = getAlphabeticalFillers([], 5);
  if (initialList.length > 0) {
    track.innerHTML = buildTrendingHtml(initialList);
  }

  // Cloudflare D1'den canlı görüntülenmeleri çek
  if (API_BASE) {
    fetch(`${API_BASE}/trending`)
      .then(res => res.ok ? res.json() : null)
      .then(data => {
        if (data && data.trending) {
          const liveList = [];
          const usedSlugs = [];

          for (const entry of data.trending) {
            const found = catalogData.items.find(it => it.slug === entry.slug);
            if (found) {
              liveList.push({ anime: found, views: entry.total_views || 0 });
              usedSlugs.push(found.slug);
            }
          }

          // 5'ten az ise kalanları alfabetik ve 0 izlenme ile tamamla
          if (liveList.length < 5) {
            const fillers = getAlphabeticalFillers(usedSlugs, 5 - liveList.length);
            liveList.push(...fillers);
          }

          if (liveList.length > 0) {
            track.innerHTML = buildTrendingHtml(liveList);
          }
        }
      })
      .catch((err) => {
        console.warn("Canli trending alinamadi:", err);
      });
  }
}

function renderCatalog() {
  const grid = document.getElementById("anime-grid");
  const countEl = document.getElementById("results-count-display");
  const trendingSec = document.getElementById("trending-section");
  const wrapper = document.getElementById("anime-catalog-wrapper");
  const expandBtnText = document.getElementById("grid-expand-btn-text");
  if (!grid) return;

  if (trendingSec) {
    trendingSec.style.display = currentFilters.search.trim() ? "none" : "block";
  }

  const items = filterAndSortItems();

  if (countEl) {
    countEl.textContent = `${items.length} seri listeleniyor`;
  }

  // 2.5 Satır Önizleme & Hepsini Göster mantığı
  // Arama yapılmadıysa ve 15'ten fazla anime varsa başlangıçta 2.5 satır ile sınırla
  const shouldCollapse = !isCatalogManuallyExpanded && !currentFilters.search.trim() && items.length > 15;
  if (wrapper) {
    if (shouldCollapse) {
      wrapper.classList.add("collapsed");
      wrapper.classList.remove("expanded");
      if (expandBtnText) {
        expandBtnText.textContent = "Tümünü Gör";
      }
    } else {
      wrapper.classList.remove("collapsed");
      wrapper.classList.add("expanded");
    }
  }

  if (items.length === 0) {
    grid.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; color: var(--text-muted);">
        Aramanızla eşleşen anime bulunamadı.
      </div>
    `;
    return;
  }

  // FRAMELESS CLEAN ITEM: Sadece afiş ve altında clean isim (Kart kutusu yok!)
  grid.innerHTML = items.map(anime => {
    const isCompleted = anime.status === "TAMAMLANDI";
    const statusLabel = isCompleted ? "Tamamlandı" : "Yarım Kaldı";
    const statusClass = isCompleted ? "completed" : "incomplete";
    const posterSrc = anime.cover_image || "assets/placeholder_poster.svg";

    return `
      <a href="/anime/${anime.slug}/" class="anime-item" data-slug="${anime.slug}">
        <div class="poster-wrapper">
          <img src="${posterSrc}" alt="${anime.title}" class="poster-img" loading="lazy" onerror="this.src='assets/placeholder_poster.svg'"/>
          <span class="status-badge ${statusClass}">${statusLabel}</span>
        </div>
        <div class="item-title" title="${anime.title}">${anime.title}</div>
      </a>
    `;
  }).join('');
}

function navigateToAnime(slug) {
  const currentY = window.scrollY || window.pageYOffset || 0;
  if (currentY > 0) {
    savedCatalogScrollY = currentY;
    sessionStorage.setItem("unmei_catalog_scroll", String(currentY));
    if (isCatalogManuallyExpanded) {
      sessionStorage.setItem("unmei_catalog_expanded", "true");
    }
  }
  window.location.hash = `/anime/${slug}`;
}

function showView(viewId) {
  // view-catalog'dan başka bir sayfaya geçiliyorsa mevcut scroll'u kaydet
  const catalogEl = document.getElementById('view-catalog');
  if (catalogEl && !catalogEl.classList.contains('hidden') && viewId !== 'view-catalog') {
    const currentY = window.scrollY || window.pageYOffset || 0;
    if (currentY > 0) {
      savedCatalogScrollY = currentY;
      sessionStorage.setItem('unmei_catalog_scroll', String(currentY));
      if (isCatalogManuallyExpanded) {
        sessionStorage.setItem('unmei_catalog_expanded', 'true');
      }
    }
  }

  // Detay sayfasından ayrılınıyorsa YouTube videosunu durdur
  if (viewId !== 'view-detail') {
    const ytIframe = document.getElementById('detail-youtube-iframe');
    if (ytIframe) ytIframe.src = "";
  }

  const views = ['view-catalog', 'view-detail', 'view-manga', 'view-about'];
  views.forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      if (id === viewId) {
        el.classList.add('active');
        el.classList.remove('hidden');
      } else {
        el.classList.remove('active');
        el.classList.add('hidden');
      }
    }
  });

  const navAnime = document.getElementById('nav-anime');
  const navManga = document.getElementById('nav-manga');
  const navAbout = document.getElementById('nav-about');

  if (navAnime) navAnime.classList.toggle('active', viewId === 'view-catalog' || viewId === 'view-detail');
  if (navManga) navManga.classList.toggle('active', viewId === 'view-manga');
  if (navAbout) navAbout.classList.toggle('active', viewId === 'view-about');

  // Kataloğa dönüldüğünde önceki scroll konumunu geri yükle
  if (viewId === 'view-catalog') {
    const storedScroll = sessionStorage.getItem('unmei_catalog_scroll');
    const targetY = savedCatalogScrollY || (storedScroll ? parseInt(storedScroll, 10) : 0);
    if (targetY > 0) {
      requestAnimationFrame(() => {
        window.scrollTo({ top: targetY, behavior: 'instant' });
        setTimeout(() => {
          window.scrollTo({ top: targetY, behavior: 'instant' });
        }, 40);
      });
      return;
    }
  }

  window.scrollTo(0, 0);
}

function handleRouting() {
  // Manga / Light Novel detay sayfaları tamamen statiktir; görünümü HTML belirler.
  if (window.UNMEI_BOOK) return;

  if (window.UNMEI_SLUG && !window.location.hash) {
    renderAnimeDetail(window.UNMEI_SLUG);
    showView('view-detail');
    return;
  }

  // /manga/ ve /hakkimizda/ ayri statik sayfalardir; hash yoksa kendi gorunumlerini
  // goster (aksi halde bos katalog gorunumu bunlari gizliyordu).
  if (!window.location.hash) {
    const path = (window.location.pathname || "").toLowerCase();
    if (/^\/manga(\/|\/index\.html)?$/.test(path) && document.getElementById('view-manga')) {
      showView('view-manga');
      return;
    }
    if (/^\/hakkimizda(\/|\/index\.html)?$/.test(path) && document.getElementById('view-about')) {
      showView('view-about');
      return;
    }
  }

  const hash = window.location.hash || "#/anime";

  if (hash.startsWith("#/anime/")) {
    const slug = hash.replace("#/anime/", "").trim();
    if (slug) {
      renderAnimeDetail(slug);
      showView('view-detail');
      return;
    }
  }

  if (hash === "#/manga") {
    window.location.replace("/manga/");
    return;
  }

  if (hash === "#/hakkimizda") {
    window.location.replace("/hakkimizda/");
    return;
  }

  document.title = "Unmei Çeviri";
  renderTrending();
  showView('view-catalog');
}

function formatEpisodeSize(sizeMb) {
  if (!sizeMb || sizeMb <= 0) return '-';
  if (sizeMb >= 1024) {
    return Math.round(sizeMb / 1024) + ' GB';
  }
  return Math.round(sizeMb) + ' MB';
}

function recordPageView(slug) {
  if (!API_BASE || !slug) return;
  const storageKey = `unmei_hit_${slug}`;
  const lastHit = localStorage.getItem(storageKey);
  const now = Date.now();
  if (!lastHit || now - parseInt(lastHit, 10) > 30 * 60 * 1000) {
    localStorage.setItem(storageKey, String(now));
    fetch(`${API_BASE}/hit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ slug })
    }).catch(() => {});
  }
}

function renderAnimeDetail(slug) {
  if (!catalogData || !catalogData.items) return;
  const anime = catalogData.items.find(it => it.slug === slug);
  if (!anime) return;

  recordPageView(slug);
  const cleanTitle = (t) => (t || "").replace(/\s*\((?:TV|Film)\)/gi, '').trim();
  document.title = `${cleanTitle(anime.title)} - Unmei Çeviri`;

  const banner = document.getElementById("detail-banner");
  const poster = document.getElementById("detail-poster");
  const title = document.getElementById("detail-title");
  const nativeTitle = document.getElementById("detail-native-title");
  const metaList = document.getElementById("detail-meta-list");
  const genresBox = document.getElementById("detail-genres");
  const synopsisText = document.getElementById("detail-synopsis-text");
  const episodesBody = document.getElementById("detail-episodes-body");
  const episodesCount = document.getElementById("detail-episodes-count");
  const gdriveBtn = document.getElementById("detail-gdrive-btn");

  // Full-width Letterboxd Backdrop
  const bannerSrc = anime.banner_image || anime.cover_image || "";
  banner.style.backgroundImage = bannerSrc ? `url('${bannerSrc}')` : "none";
  poster.src = anime.cover_image || "assets/placeholder_poster.svg";

  // Titles
  title.textContent = anime.title;
  nativeTitle.textContent = [anime.romaji_title, anime.japanese_title].filter(Boolean).join(" • ");

  // Status & Meta
  const isCompleted = anime.status === "TAMAMLANDI";
  const statusClass = isCompleted ? "status-text-completed" : "status-text-incomplete";
  const statusLabel = isCompleted ? "Tamamlandı" : (anime.ceviri_durumu || "Yarım Kaldı");

  metaList.innerHTML = `
    <div class="meta-item">Stüdyo: <strong>${anime.studio || "Bilinmiyor"}</strong></div>
    <div class="meta-item">Yayın Yılı: <strong>${anime.year || "-"}</strong></div>
    <div class="meta-item">Bölüm: <strong>${anime.translated_episodes} / ${anime.total_episodes}</strong></div>
    <div class="meta-item">Format: <strong>${anime.category || "TV"}</strong></div>
    <div class="meta-item">Çeviri Durumu: <strong class="${statusClass}">${statusLabel}</strong></div>
  `;

  // Genres
  const allGenres = anime.genres_tr && anime.genres_tr.length ? anime.genres_tr : anime.genres_en;
  genresBox.innerHTML = (allGenres || []).map(g => `<span class="genre-tag">${g}</span>`).join('');

  // Özet
  // catalog.json'da satır sonları düz "rn" olarak kayıtlı; kelime içindeki "rn" bozulmasın
  const cleanSynopsis = (anime.synopsis || "").replace(/(?:rn)+(?=[A-ZÇĞİÖŞÜ“"'(\[\d])/g, "\n\n").trim();
  synopsisText.textContent = cleanSynopsis || "Bu seri için henüz özet bulunmuyor.";

  // Arşiv Durumu Bilgilendirme Kartı (Yalnızca arşivi eksik olan seriler için: Grup B ve D)
  const archiveCard = document.getElementById("detail-archive-card");
  const archiveCardTitle = document.getElementById("archive-card-title");
  const archiveCardBadge = document.getElementById("archive-card-badge");
  const archiveCardDesc = document.getElementById("archive-card-desc");
  const archiveCardMissingList = document.getElementById("archive-card-missing-list");
  const archiveCardMissingRow = document.getElementById("archive-card-missing-row");

  if (archiveCard) {
    const isEksiksiz = anime.group_code === 'A' || anime.group_code === 'C' || anime.arsiv_durumu === 'Eksiksiz';
    if (!isEksiksiz) {
      archiveCard.style.display = "flex";
      const isRot = (anime.arsiv_durumu && (anime.arsiv_durumu.includes("0 Bolum") || anime.arsiv_durumu.includes("Link Rot (0"))) || anime.archived_count === 0;

      if (isRot) {
        archiveCardTitle.textContent = "Arşiv Kurtarılamadı (Link Rot)";
        archiveCardBadge.textContent = "0 Bölüm";
        archiveCardDesc.textContent = "Orijinal fansub indirme linkleri ve tüm internet aynaları silinmiş olduğundan bu serinin bölümleri kurtarılamamıştır.";
      } else {
        archiveCardTitle.textContent = "Arşiv Eksiktir";
        const totalRef = anime.translated_episodes || anime.total_episodes || anime.episodes_count || 0;
        archiveCardBadge.textContent = `${anime.archived_count} / ${totalRef} Bölüm`;
        archiveCardDesc.textContent = "Orijinal fansub kaynaklarındaki link kaybı (link rot) nedeniyle bu serinin bazı bölümleri yerel arşivde eksiktir.";
      }

      if (anime.missing_episodes && anime.missing_episodes !== "-") {
        if (archiveCardMissingRow) archiveCardMissingRow.style.display = "flex";
        if (archiveCardMissingList) archiveCardMissingList.textContent = anime.missing_episodes;
      } else {
        if (archiveCardMissingRow) archiveCardMissingRow.style.display = "none";
      }
    } else {
      archiveCard.style.display = "none";
    }
  }

  // Google Drive Klasör Butonu
  if (gdriveBtn) {
    if (anime.gdrive_url) {
      gdriveBtn.href = anime.gdrive_url;
      gdriveBtn.classList.remove("disabled");
      gdriveBtn.removeAttribute("aria-disabled");
      gdriveBtn.setAttribute("target", "_blank");
      gdriveBtn.style.pointerEvents = "auto";
      gdriveBtn.style.opacity = "1";
    } else {
      gdriveBtn.href = "javascript:void(0)";
      gdriveBtn.classList.add("disabled");
      gdriveBtn.setAttribute("aria-disabled", "true");
      gdriveBtn.style.pointerEvents = "none";
      gdriveBtn.style.opacity = "0.5";
    }
  }

  // Dual Ratings
  RatingManager.renderRatingWidget("rating-anime-container", anime, "anime", "Anime Puanı");
  RatingManager.renderRatingWidget("rating-translation-container", anime, "translation", "Çeviri Kalitesi");

  // Bölümler vs YouTube Özel Video Bölümü
  const episodesSection = document.getElementById("detail-episodes-section");
  const youtubeSection = document.getElementById("detail-youtube-section");
  const youtubeIframe = document.getElementById("detail-youtube-iframe");
  const youtubeLink = document.getElementById("detail-youtube-link");
  const youtubeHeading = document.getElementById("detail-youtube-heading");

  if (anime.youtube_id || anime.slug === "yeon-ae-halujeon") {
    const videoId = anime.youtube_id || "AYxgS9FDRY4";
    if (episodesSection) episodesSection.style.display = "none";
    if (youtubeSection) {
      youtubeSection.style.display = "block";
      if (youtubeIframe) youtubeIframe.src = `https://www.youtube-nocookie.com/embed/${videoId}`;
      if (youtubeLink) youtubeLink.href = anime.youtube_url || `https://youtu.be/${videoId}`;
      if (youtubeHeading) {
        youtubeHeading.textContent = `Bölümler (${anime.total_episodes || 10} Bölüm - YouTube Tek Parça)`;
      }
    }
    if (archiveCard) archiveCard.style.display = "none";
  } else {
    if (episodesSection) episodesSection.style.display = "block";
    if (youtubeSection) {
      youtubeSection.style.display = "none";
      if (youtubeIframe) youtubeIframe.src = "";
    }

    if (episodesCount) episodesCount.textContent = anime.episodes_count;
    if (!anime.episodes || anime.episodes.length === 0) {
      episodesBody.innerHTML = `
        <tr>
          <td colspan="5" style="text-align: center; color: var(--text-muted); padding: 32px 16px;">
            ${anime.arsiv_durumu && (anime.arsiv_durumu.includes('Link Rot') || anime.archived_count === 0) ? 'Bu serinin bölümleri link rot sebebiyle henüz arşivlenememiştir.' : 'Kayıtlı bölüm bulunamadı.'}
          </td>
        </tr>
      `;
    } else {
      episodesBody.innerHTML = (anime.episodes || []).map(ep => {
        let epLabel = ep.label || String(ep.ep_no).padStart(2, '0');
        if (anime.category === 'Film' || ep.ep_type === 'movie' || (ep.file_name && ep.file_name.includes('_Movie_'))) {
          epLabel = '<span class="ep-badge-special">Film</span>';
        } else if (ep.ep_type === 'special' || (ep.file_name && ep.file_name.includes('_Special_'))) {
          epLabel = '<span class="ep-badge-special">Özel</span>';
        }

        return `
          <tr>
            <td style="font-weight: 600; color: #fff;">${epLabel}</td>
            <td class="ep-file-name">${ep.file_name || '-'}</td>
            <td><span class="codec-badge">${ep.codec || 'H.264'}</span></td>
            <td>${ep.quality || '-'}</td>
            <td style="font-variant-numeric: tabular-nums;">${formatEpisodeSize(ep.size_mb)}</td>
          </tr>
        `;
      }).join('');
    }
  }

  // Disqus
  DisqusManager.loadComments(anime.slug, anime.title);
}

function setupEventListeners() {
  const searchInput = document.getElementById("search-input");
  if (searchInput) {
    let debounceTimer;
    searchInput.addEventListener("input", (e) => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        savedCatalogScrollY = 0;
        sessionStorage.removeItem("unmei_catalog_scroll");
        currentFilters.search = e.target.value;
        renderCatalog();
      }, 120);
    });

    window.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== searchInput) {
        e.preventDefault();
        searchInput.focus();
      } else if (e.key === "Escape" && document.activeElement === searchInput) {
        searchInput.value = "";
        currentFilters.search = "";
        savedCatalogScrollY = 0;
        sessionStorage.removeItem("unmei_catalog_scroll");
        renderCatalog();
        searchInput.blur();
      }
    });
  }

  document.querySelectorAll("[data-filter-status]").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-filter-status]").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      savedCatalogScrollY = 0;
      sessionStorage.removeItem("unmei_catalog_scroll");
      currentFilters.status = btn.getAttribute("data-filter-status");
      renderCatalog();
    });
  });

  document.querySelectorAll("[data-filter-format]").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-filter-format]").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      savedCatalogScrollY = 0;
      sessionStorage.removeItem("unmei_catalog_scroll");
      currentFilters.format = btn.getAttribute("data-filter-format");
      renderCatalog();
    });
  });

  const expandBtn = document.getElementById("grid-expand-btn");
  if (expandBtn) {
    expandBtn.addEventListener("click", () => {
      isCatalogManuallyExpanded = true;
      sessionStorage.setItem("unmei_catalog_expanded", "true");
      const wrapper = document.getElementById("anime-catalog-wrapper");
      if (wrapper) {
        wrapper.classList.remove("collapsed");
        wrapper.classList.add("expanded");
      }
    });
  }

  // Katalogta gezinirken anlık scroll konumunu kaydet
  window.addEventListener("scroll", () => {
    const catalogView = document.getElementById("view-catalog");
    if (catalogView && !catalogView.classList.contains("hidden")) {
      const y = window.scrollY || window.pageYOffset || 0;
      if (y > 0) {
        savedCatalogScrollY = y;
        sessionStorage.setItem("unmei_catalog_scroll", String(y));
      }
    }
  }, { passive: true });

  const resetToCatalogTop = () => {
    savedCatalogScrollY = 0;
    sessionStorage.removeItem("unmei_catalog_scroll");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const brandLink = document.getElementById("brand-link");
  if (brandLink) {
    brandLink.addEventListener("click", (e) => {
      if (!window.UNMEI_ROOT) {
        e.preventDefault();
        window.location.hash = "#/anime";
        resetToCatalogTop();
      }
    });
  }

  const navAnime = document.getElementById("nav-anime");
  if (navAnime) {
    navAnime.addEventListener("click", (e) => {
      if (!window.UNMEI_ROOT) {
        e.preventDefault();
        window.location.hash = "#/anime";
        resetToCatalogTop();
      }
    });
  }

  // Seamless SPA navigation for anime cards while preserving real crawlable <a> hrefs for SEO
  const handleAnimeLinkClick = (e) => {
    const link = e.target.closest(".anime-item, .spotlight-card, .side-trending-card");
    if (!link) return;
    // Allow users to middle-click or Ctrl/Cmd/Shift click to open in new tab
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return;

    if (!window.UNMEI_ROOT) {
      e.preventDefault();
      const slug = link.getAttribute("data-slug");
      if (slug) navigateToAnime(slug);
    }
  };

  const gridEl = document.getElementById("anime-grid");
  if (gridEl) gridEl.addEventListener("click", handleAnimeLinkClick);

  const trendingEl = document.getElementById("trending-track");
  if (trendingEl) trendingEl.addEventListener("click", handleAnimeLinkClick);

  const sortToggleBtn = document.getElementById("sort-toggle-btn");
  const sortToggleText = document.getElementById("sort-toggle-text");
  if (sortToggleBtn) {
    sortToggleBtn.addEventListener("click", () => {
      savedCatalogScrollY = 0;
      sessionStorage.removeItem("unmei_catalog_scroll");

      if (currentFilters.sort === "name_asc") {
        currentFilters.sort = "name_desc";
        if (sortToggleText) sortToggleText.textContent = "Z-A";
        sortToggleBtn.classList.add("descending");
        sortToggleBtn.setAttribute("title", "Z'den A'ya sıralı (A-Z için tıklayın)");
      } else {
        currentFilters.sort = "name_asc";
        if (sortToggleText) sortToggleText.textContent = "A-Z";
        sortToggleBtn.classList.remove("descending");
        sortToggleBtn.setAttribute("title", "A'dan Z'ye sıralı (Z-A için tıklayın)");
      }

      renderCatalog();
    });
  }

  const backBtn = document.getElementById("detail-back-btn");
  if (backBtn) {
    backBtn.addEventListener("click", () => {
      if (window.UNMEI_ROOT) {
        window.location.href = "/";
      } else {
        window.location.hash = "#/anime";
      }
    });
  }

  window.addEventListener("hashchange", handleRouting);
}

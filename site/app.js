(() => {
  const $ = (sel) => document.querySelector(sel);

  let photoData = null;
  let activePortrait = null;
  let activeStageIdx = 0;
  let playTimer = null;

  async function init() {
    const [contentRes, photosRes, moviesRes] = await Promise.all([
      fetch("content.json"),
      fetch("data/photos.json"),
      fetch("data/movies.json").catch(() => null),
    ]);
    const content = await contentRes.json();
    photoData = await photosRes.json();
    const moviesData = moviesRes && moviesRes.ok ? await moviesRes.json() : null;

    renderHero(content, photoData);
    renderNote(content.hero, photoData);
    renderFamilyVideo(content.familyVideo);
    renderPizza(content.pizza);
    renderMontage(content.montage);
    renderSalonWall(photoData);
    renderCandids(photoData.candids);
    renderPlaylists(content.playlists || []);
    if (moviesData) renderMoviesSection(moviesData);
    wireGalleryToggles();
    wireModal();
    wireVideoModal();
  }

  function renderHero(content, photos) {
    document.title = content.meta.siteTitle;
    $("#nav-edition").textContent = content.meta.edition;
    $("#hero-kicker").textContent = content.hero.kicker;
    $("#hero-headline").textContent = content.hero.headline;
    const sub = $("#hero-subline");
    if (sub) sub.textContent = content.hero.subline || "";

    const featuredIds = ["elena", "dave", "jesse", "marisa", "amparo"];
    const collage = $("#hero-collage");
    collage.innerHTML = "";
    featuredIds.forEach((id) => {
      const p = photos.portraits.find((x) => x.id === id);
      if (!p) return;
      const card = document.createElement("div");
      card.className = "collage-card";
      card.innerHTML = `
        <img src="${p.final.thumb}" alt="Painted portrait of ${p.name}" loading="eager" />
        <span>${p.name}</span>
      `;
      collage.appendChild(card);
    });
  }

  function renderNote(hero, photos) {
    const headerRow = $("#letter-header-row");
    if (hero.noteTitle) {
      $("#note-title").textContent = hero.noteTitle;
      if (headerRow) headerRow.classList.remove("hidden");
    } else if (headerRow) {
      headerRow.classList.add("hidden");
    }
    if (hero.noteIsPlaceholder) {
      $("#note-placeholder-badge").classList.remove("hidden");
    }
    $("#note-paragraphs").innerHTML = hero.noteParagraphs
      .map((t) => `<p>${escapeHtml(t)}</p>`)
      .join("");
    $("#note-signoff").textContent = hero.noteSignoff;
    const psEl = $("#note-ps");
    if (psEl) {
      psEl.textContent = hero.notePS || "";
      psEl.classList.toggle("hidden", !hero.notePS);
    }

    const artWrap = $("#letter-signoff-art");
    if (artWrap && photos) {
      artWrap.innerHTML = "";
      ["jesse", "amparo"].forEach((id) => {
        const p = photos.portraits.find((x) => x.id === id);
        if (!p) return;
        const fig = document.createElement("div");
        fig.className = "signoff-mini-frame";
        fig.innerHTML = `<img src="${p.final.thumb}" alt="Painted portrait of ${p.name}" loading="lazy" />`;
        artWrap.appendChild(fig);
      });
    }
  }

  function renderFamilyVideo(fv) {
    const block = $("#family-video-block");
    const grid = block ? block.closest(".top-card-grid") : null;
    if (!fv || !fv.streamUrl) {
      if (block) block.classList.add("hidden");
      if (grid) grid.classList.add("note-only");
      return;
    }
    if (block) block.classList.remove("hidden");
    if (grid) grid.classList.remove("note-only");
    $("#family-video-mount").innerHTML = buildEmbedHtml(
      fv.streamUrl,
      fv.title || "Family Video",
      fv.caption || ""
    );
    const actions = $("#family-video-actions");
    const dl = resolveDownloadUrl(fv.streamUrl, fv.downloadUrl);
    actions.innerHTML = dl
      ? `<a href="${escapeAttr(dl)}" target="_blank" rel="noopener" download class="btn btn-outline btn-sm">Download Video</a>`
      : "";
  }

  function renderMontage(m) {
    $("#montage-title").textContent = m.title;
    const vid = $("#montage-video");
    vid.poster = m.posterSrc;
    vid.querySelector("source").src = m.videoSrc;
    vid.load();
    const dl = $("#montage-download");
    dl.href = m.videoSrc;
    dl.download = m.downloadFilename;
    $("#all-photos-zip").href = m.allPhotosZip;
    $("#all-photos-zip-label").textContent = m.allPhotosLabel;
  }

  function renderSalonWall(photos) {
    const grid = $("#salon-grid");
    grid.innerHTML = "";

    photos.portraits.forEach((p) => {
      const card = document.createElement("article");
      card.className = "portrait-card";
      card.tabIndex = 0;

      card.innerHTML = `
        <div class="portrait-mat">
          <div class="portrait-single">
            <img class="img-final" src="${p.final.thumb}" alt="Finished painting of ${p.name}" loading="lazy" />
            <img class="img-ref" src="${p.reference.thumb}" alt="Prompt for ${p.name}" loading="lazy" />
          </div>
          <div class="portrait-split">
            <img src="${p.reference.thumb}" alt="${p.name} prompt" loading="lazy" />
            <img src="${p.final.thumb}" alt="${p.name} finished painting" loading="lazy" />
          </div>
        </div>
        <div class="portrait-meta">
          <h4 class="portrait-name">${escapeHtml(p.name)}</h4>
        </div>
      `;

      card.addEventListener("click", () => openPortraitModal(p));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openPortraitModal(p);
        }
      });
      grid.appendChild(card);
    });
  }

  function renderCandids(candids) {
    const strip = $("#candids-strip");
    strip.innerHTML = "";
    candids.forEach((c, idx) => {
      const tile = document.createElement("button");
      tile.type = "button";
      tile.className = "candid-tile";
      tile.setAttribute("aria-label", `View photo ${idx + 1}`);
      tile.innerHTML = `<img src="${c.thumb}" alt="Behind the easels ${idx + 1}" loading="lazy" />`;
      tile.addEventListener("click", () => openCandidModal(candids, idx));
      strip.appendChild(tile);
    });
  }

  function buildEmbedHtml(url, fallbackTitle, fallbackNote, posterUrl = "") {
    if (!url) {
      return `
        <div class="video-placeholder">
          <svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" stroke-width="1.6">
            <rect x="2.5" y="4.5" width="19" height="15" rx="2.5"/>
            <path d="M10 9.5l5 2.5-5 2.5z" fill="currentColor" stroke="none"/>
          </svg>
          <h4>${escapeHtml(fallbackTitle)}</h4>
          <p>${escapeHtml(fallbackNote)}</p>
        </div>
      `;
    }
    const driveMatch = url.match(/drive\.google\.com\/file\/d\/([^/]+)/) || url.match(/[?&]id=([^&]+)/);
    if (driveMatch && url.includes("drive.google.com")) {
      return `<iframe src="https://drive.google.com/file/d/${driveMatch[1]}/preview" allow="autoplay; fullscreen" allowfullscreen title="${escapeHtml(fallbackTitle)}"></iframe>`;
    }
    const ytMatch = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/shorts\/)([\w-]{11})/);
    if (ytMatch) {
      return `<iframe src="https://www.youtube.com/embed/${ytMatch[1]}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen title="${escapeHtml(fallbackTitle)}"></iframe>`;
    }
    const vimeoMatch = url.match(/vimeo\.com\/(\d+)/);
    if (vimeoMatch) {
      return `<iframe src="https://player.vimeo.com/video/${vimeoMatch[1]}" allow="autoplay; fullscreen" allowfullscreen title="${escapeHtml(fallbackTitle)}"></iframe>`;
    }
    const posterAttr = posterUrl ? ` poster="${escapeAttr(posterUrl)}"` : "";
    return `<video controls playsinline preload="metadata"${posterAttr} src="${escapeAttr(url)}"></video>`;
  }

  function resolveDownloadUrl(streamUrl, explicitDownloadUrl) {
    if (explicitDownloadUrl) return explicitDownloadUrl;
    if (!streamUrl) return "";
    const driveMatch = streamUrl.match(/drive\.google\.com\/file\/d\/([^/]+)/);
    if (driveMatch) return `https://drive.google.com/uc?export=download&id=${driveMatch[1]}`;
    if (/\.(mp4|mov|webm)(\?|$)/i.test(streamUrl)) return streamUrl;
    return "";
  }

  function renderPizza(pizza) {
    $("#pizza-name").textContent = pizza.name;
    const mount = $("#pizza-video-mount");
    mount.classList.toggle("media-box-portrait", Boolean(pizza.video.portrait));
    mount.innerHTML = buildEmbedHtml(
      pizza.video.streamUrl,
      pizza.name,
      pizza.video.placeholderNote || "Video coming soon.",
      pizza.video.posterUrl || ""
    );

    const actions = $("#pizza-video-actions");
    const dlUrl = resolveDownloadUrl(pizza.video.streamUrl, pizza.video.downloadUrl);
    const dlName = pizza.video.downloadFilename || "Cast-Iron-Pizza.mp4";
    actions.innerHTML = dlUrl
      ? `<a href="${escapeAttr(dlUrl)}" download="${escapeAttr(dlName)}" class="btn btn-secondary" style="width:100%">
           <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12m0 0l-4-4m4 4l4-4M4 17v2a2 2 0 002 2h12a2 2 0 002-2v-2"/></svg>
           Download Pizza Video
         </a>`
      : "";

    const pdfLink = $("#recipe-pdf-download");
    if (pizza.recipePdfUrl && pdfLink) {
      pdfLink.href = pizza.recipePdfUrl;
    }

    const recipes = pizza.recipes || [];
    const tabsEl = $("#recipe-tabs");
    const cardEl = $("#recipe-card");

    function showRecipe(idx) {
      const r = recipes[idx];
      if (!r) return;
      cardEl.classList.remove("accent-cranberry", "accent-spruce");
      cardEl.classList.add(r.accent === "spruce" ? "accent-spruce" : "accent-cranberry");
      $("#recipe-title").textContent = r.title;
      $("#recipe-stats").innerHTML = (r.stats || [])
        .map((s) => `<span>${escapeHtml(s)}</span>`)
        .join("");
      $("#recipe-ingredients").innerHTML = r.ingredients
        .map((ing) => `<li><label><input type="checkbox" /><span>${escapeHtml(ing)}</span></label></li>`)
        .join("");
      $("#recipe-steps").innerHTML = r.steps.map((st) => `<li>${escapeHtml(st)}</li>`).join("");
      $("#recipe-footnote").textContent = r.footnote || "";
      tabsEl.querySelectorAll(".recipe-tab").forEach((btn, i) => {
        btn.classList.toggle("active", i === idx);
        btn.setAttribute("aria-selected", i === idx ? "true" : "false");
      });
    }

    tabsEl.innerHTML = "";
    recipes.forEach((r, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.role = "tab";
      btn.className = `recipe-tab tab-${r.accent === "spruce" ? "spruce" : "cranberry"}`;
      btn.textContent = r.title;
      btn.addEventListener("click", () => showRecipe(idx));
      tabsEl.appendChild(btn);
    });
    if (recipes.length) showRecipe(0);
  }

  function spotifyToEmbed(url) {
    if (!url) return "";
    const m = url.match(/open\.spotify\.com\/(playlist|album|track)\/([a-zA-Z0-9]+)/);
    if (!m) return "";
    return `https://open.spotify.com/embed/${m[1]}/${m[2]}?utm_source=generator&theme=0`;
  }

  function renderPlaylists(playlists) {
    const grid = $("#playlists-grid");
    grid.innerHTML = playlists
      .map((pl) => {
        const embedUrl = spotifyToEmbed(pl.spotifyUrl);
        const altBtns = [
          pl.spotifyUrl && `<a class="btn btn-secondary btn-sm" href="${escapeAttr(pl.spotifyUrl)}" target="_blank" rel="noopener">Open in Spotify</a>`,
          pl.appleMusicUrl && `<a class="btn btn-outline btn-sm" href="${escapeAttr(pl.appleMusicUrl)}" target="_blank" rel="noopener">Apple Music</a>`,
          pl.youtubeMusicUrl && `<a class="btn btn-outline btn-sm" href="${escapeAttr(pl.youtubeMusicUrl)}" target="_blank" rel="noopener">YouTube Music</a>`,
          pl.universalUrl && `<a class="btn btn-outline btn-sm" href="${escapeAttr(pl.universalUrl)}" target="_blank" rel="noopener">Transfer Playlist</a>`,
        ].filter(Boolean);

        const renderTrack = (t) => {
          if (typeof t === "string") return `<li>${escapeHtml(t)}</li>`;
          const q = encodeURIComponent(`${t.title} ${t.artist}`);
          return `
            <li class="track-row">
              <span class="track-text"><strong>${escapeHtml(t.title)}</strong> <span class="track-artist">by ${escapeHtml(t.artist)}</span></span>
              <span class="track-links">
                <a href="https://music.apple.com/us/search?term=${q}" target="_blank" rel="noopener">Apple</a>
                <a href="https://music.youtube.com/search?q=${q}" target="_blank" rel="noopener">YT</a>
              </span>
            </li>
          `;
        };

        return `
          <article class="playlist-card">
            <div class="playlist-top">
              <h3>${escapeHtml(pl.title)}</h3>
            </div>
            ${pl.description ? `<p class="playlist-desc">${escapeHtml(pl.description)}</p>` : ""}
            ${
              embedUrl
                ? `<iframe class="spotify-embed" src="${embedUrl}" loading="lazy" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" title="${escapeAttr(pl.title)}"></iframe>`
                : ""
            }
            ${altBtns.length ? `<div class="playlist-alt-links">${altBtns.join("")}</div>` : ""}
            ${
              pl.tracks && pl.tracks.length
                ? `
                  <details class="tracklist-details">
                    <summary>Tracklist (${pl.tracks.length} songs · Apple &amp; YouTube links)</summary>
                    <ol>${pl.tracks.map(renderTrack).join("")}</ol>
                  </details>
                `
                : ""
            }
          </article>
        `;
      })
      .join("");
  }

  function wireGalleryToggles() {
    const grid = $("#salon-grid");
    document.querySelectorAll(".toggle-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".toggle-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        grid.dataset.view = btn.dataset.view;
      });
    });
  }

  function openPortraitModal(portrait) {
    stopAutoPlay();
    activePortrait = { mode: "portrait", portrait };
    const stages = portrait.stages.length ? portrait.stages : [portrait.reference];
    activeStageIdx = stages.length - 1;

    $("#modal-person-name").textContent = portrait.name;
    $("#modal-stage").classList.remove("single-mode");
    $("#modal-ref-panel").classList.remove("hidden");
    $("#modal-ref-img").src = portrait.reference.web;
    $("#modal-ref-img").alt = `${portrait.name} prompt`;
    $("#modal-ref-download").href = portrait.reference.full;
    $("#modal-ref-download").download = portrait.reference.file;
    $("#modal-play-btn").classList.toggle("hidden", portrait.stages.length < 2);

    renderScrubber(stages, true);
    setModalStage(activeStageIdx);
    showModal();
  }

  function openCandidModal(candids, idx) {
    stopAutoPlay();
    activePortrait = { mode: "candid", stages: candids };
    activeStageIdx = idx;

    $("#modal-person-name").textContent = "Behind the Easels";
    $("#modal-stage").classList.add("single-mode");
    $("#modal-ref-panel").classList.add("hidden");
    $("#modal-play-btn").classList.add("hidden");

    renderScrubber(candids, false);
    setModalStage(idx);
    showModal();
  }

  function renderScrubber(items, isPortrait) {
    const scrubber = $("#modal-scrubber");
    scrubber.innerHTML = "";
    items.forEach((it, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "scrub-thumb";
      btn.innerHTML = `
        <img src="${it.thumb}" alt="" />
        <span>${isPortrait ? (it.role === "reference" ? "Prompt" : `${it.round} · ${it.artist}`) : `${idx + 1}`}</span>
      `;
      btn.addEventListener("click", () => {
        stopAutoPlay();
        setModalStage(idx);
      });
      scrubber.appendChild(btn);
    });
  }

  function setModalStage(idx) {
    if (!activePortrait) return;
    const items =
      activePortrait.mode === "portrait"
        ? activePortrait.portrait.stages.length
          ? activePortrait.portrait.stages
          : [activePortrait.portrait.reference]
        : activePortrait.stages;
    activeStageIdx = ((idx % items.length) + items.length) % items.length;
    const item = items[activeStageIdx];

    $("#modal-main-img").src = item.web;
    $("#modal-main-img").alt = item.file;
    $("#modal-download-current").href = item.full;
    $("#modal-download-current").download = item.file;
    $("#modal-stage-counter").textContent = `${activeStageIdx + 1} / ${items.length}`;

    const avatarEl = $("#modal-artist-avatar");
    if (activePortrait.mode === "portrait") {
      const isFinal = activeStageIdx === items.length - 1 && items.length > 1;
      $("#modal-stage-label").textContent =
        item.role === "reference"
          ? "Prompt"
          : `${item.round} · ${item.artist}${isFinal ? " (Finished)" : ""}`;
      if (item.artistAvatar && item.role !== "reference") {
        avatarEl.src = item.artistAvatar;
        avatarEl.alt = item.artist;
        avatarEl.classList.remove("hidden");
      } else {
        avatarEl.classList.add("hidden");
      }
    } else {
      $("#modal-stage-label").textContent = `${activeStageIdx + 1} of ${items.length}`;
      avatarEl.classList.add("hidden");
    }

    document.querySelectorAll(".scrub-thumb").forEach((el, i) => {
      el.classList.toggle("active", i === activeStageIdx);
    });
  }

  function toggleAutoPlay() {
    if (playTimer) {
      stopAutoPlay();
      return;
    }
    setModalStage(0);
    $("#modal-play-btn span").textContent = "Pause";
    playTimer = setInterval(() => {
      const items = activePortrait.portrait.stages;
      if (activeStageIdx >= items.length - 1) {
        stopAutoPlay();
      } else {
        setModalStage(activeStageIdx + 1);
      }
    }, 900);
  }

  function stopAutoPlay() {
    if (playTimer) {
      clearInterval(playTimer);
      playTimer = null;
    }
    const label = $("#modal-play-btn span");
    if (label) label.textContent = "Play";
  }

  function showModal() {
    $("#portrait-modal").classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    stopAutoPlay();
    $("#portrait-modal").classList.add("hidden");
    document.body.style.overflow = "";
  }

  function wireModal() {
    $("#modal-close").addEventListener("click", closeModal);
    $("#portrait-modal").addEventListener("click", (e) => {
      if (e.target.id === "portrait-modal") closeModal();
    });
    $("#modal-play-btn").addEventListener("click", toggleAutoPlay);

    let touchStartX = 0;
    const swipeArea = $("#modal-swipe-area");
    if (swipeArea) {
      swipeArea.addEventListener("touchstart", (e) => {
        touchStartX = e.changedTouches[0].clientX;
      }, { passive: true });
      swipeArea.addEventListener("touchend", (e) => {
        const dx = e.changedTouches[0].clientX - touchStartX;
        if (Math.abs(dx) > 40) {
          stopAutoPlay();
          setModalStage(dx < 0 ? activeStageIdx + 1 : activeStageIdx - 1);
        }
      }, { passive: true });
    }

    window.addEventListener("keydown", (e) => {
      if ($("#portrait-modal").classList.contains("hidden")) return;
      if (e.key === "Escape") closeModal();
      if (e.key === "ArrowRight") { stopAutoPlay(); setModalStage(activeStageIdx + 1); }
      if (e.key === "ArrowLeft") { stopAutoPlay(); setModalStage(activeStageIdx - 1); }
    });
  }

  /* ---------------- BONUS: FAMILY HOME MOVIES VAULT ---------------- */
  function renderMoviesSection(data) {
    const folderBtn = $("#movies-drive-folder");
    if (folderBtn && data.folderUrl) folderBtn.href = data.folderUrl;

    // 1. Featured embedded double feature (Christmas 1989 + Camping 1991)
    const featGrid = $("#featured-movies-grid");
    featGrid.innerHTML = (data.featured || [])
      .map(
        (m) => `
        <article class="featured-movie-card">
          <div class="media-box">
            <video controls playsinline preload="metadata" poster="${escapeAttr(m.posterUrl)}" src="${escapeAttr(m.streamUrl)}"></video>
          </div>
          <div class="featured-movie-meta">
            <h3>${escapeHtml(m.title)}</h3>
            <span class="movie-dur-pill">${escapeHtml(m.duration)}</span>
          </div>
          <p class="featured-movie-desc">${escapeHtml(m.description)}</p>
          <div>
            <a href="${escapeAttr(m.downloadUrl)}" download="${escapeAttr(m.downloadFilename)}" class="btn btn-secondary btn-sm">Download Video</a>
          </div>
        </article>
      `
      )
      .join("");

    // 2. Full searchable & categorized 117-video archive
    let activeCat = "All";
    let query = "";
    let limit = 18;

    const catsWrap = $("#movies-cats");
    const grid = $("#movies-grid");
    const moreBtn = $("#movies-more-btn");
    const countEl = $("#movies-count");
    const searchEl = $("#movies-search");

    function renderCats() {
      catsWrap.innerHTML = "";
      (data.categories || ["All"]).forEach((cat) => {
        const n = cat === "All" ? data.videos.length : data.videos.filter((v) => v.category === cat).length;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `cat-pill${cat === activeCat ? " active" : ""}`;
        btn.textContent = `${cat} (${n})`;
        btn.addEventListener("click", () => {
          activeCat = cat;
          limit = 18;
          renderCats();
          renderGrid();
        });
        catsWrap.appendChild(btn);
      });
    }

    function renderGrid() {
      const q = query.trim().toLowerCase();
      const filtered = data.videos.filter((v) => {
        if (activeCat !== "All" && v.category !== activeCat) return false;
        if (q && !`${v.title} ${v.description} ${v.category} ${v.year}`.toLowerCase().includes(q)) return false;
        return true;
      });
      if (countEl) countEl.textContent = filtered.length;

      const slice = filtered.slice(0, limit);
      grid.innerHTML = "";

      slice.forEach((v) => {
        const card = document.createElement("article");
        card.className = "vault-card";
        const thumbSrc = v.poster || v.driveThumb;
        card.innerHTML = `
          <div class="vault-thumb" role="button" tabindex="0" aria-label="Watch ${escapeAttr(v.title)}">
            <div class="vault-thumb-fallback">
              <span>${escapeHtml(v.year || "VHS")}</span>
              <small>${escapeHtml(v.category)}</small>
            </div>
            <img src="${escapeAttr(thumbSrc)}" alt="${escapeAttr(v.title)}" loading="lazy" onerror="this.style.display='none'" />
            ${v.year ? `<span class="vault-year-tag">${escapeHtml(v.year)}</span>` : ""}
            <span class="vault-play-badge" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
            </span>
          </div>
          <div class="vault-card-body">
            <h4>${escapeHtml(v.title)}</h4>
            <p>${escapeHtml(v.description)}</p>
            <div class="vault-card-actions">
              <span class="vault-size">${v.sizeMb} MB</span>
              <div class="vault-btn-group">
                <button type="button" class="btn btn-secondary btn-sm btn-watch-clip">Watch</button>
                <a class="btn btn-outline btn-sm" href="${escapeAttr(v.downloadUrl)}" target="_blank" rel="noopener" download>Download</a>
              </div>
            </div>
          </div>
        `;
        const openFn = () => openVideoModal(v);
        card.querySelector(".vault-thumb").addEventListener("click", openFn);
        card.querySelector(".btn-watch-clip").addEventListener("click", openFn);
        grid.appendChild(card);
      });

      if (filtered.length > limit) {
        moreBtn.classList.remove("hidden");
        moreBtn.textContent = `Show More (${filtered.length - limit} remaining)`;
      } else {
        moreBtn.classList.add("hidden");
      }
    }

    moreBtn.addEventListener("click", () => {
      limit += 24;
      renderGrid();
    });

    searchEl.addEventListener("input", (e) => {
      query = e.target.value;
      limit = 24;
      renderGrid();
    });

    renderCats();
    renderGrid();
  }

  function openVideoModal(v) {
    $("#video-modal-title").textContent = v.title;
    $("#video-modal-desc").textContent = v.description;
    $("#video-modal-download").href = v.downloadUrl;
    $("#video-modal-open").href = v.viewUrl;
    $("#video-modal-mount").innerHTML = `<iframe src="${escapeAttr(v.previewUrl)}" allow="autoplay; fullscreen" allowfullscreen title="${escapeAttr(v.title)}"></iframe>`;
    $("#video-modal").classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeVideoModal() {
    $("#video-modal-mount").innerHTML = "";
    $("#video-modal").classList.add("hidden");
    document.body.style.overflow = "";
  }

  function wireVideoModal() {
    const closeBtn = $("#video-modal-close");
    const backdrop = $("#video-modal");
    if (closeBtn) closeBtn.addEventListener("click", closeVideoModal);
    if (backdrop) {
      backdrop.addEventListener("click", (e) => {
        if (e.target.id === "video-modal") closeVideoModal();
      });
    }
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && backdrop && !backdrop.classList.contains("hidden")) {
        closeVideoModal();
      }
    });
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function escapeAttr(s) {
    return escapeHtml(s);
  }

  init().catch((err) => console.error("Failed to initialize holiday page:", err));
})();

(() => {
  const $ = (sel) => document.querySelector(sel);

  let photoData = null;
  let activePortrait = null;
  let activeStageIdx = 0;
  let playTimer = null;

  async function init() {
    const [contentRes, photosRes] = await Promise.all([
      fetch("content.json"),
      fetch("data/photos.json"),
    ]);
    const content = await contentRes.json();
    photoData = await photosRes.json();

    renderHero(content, photoData);
    renderNote(content.hero, photoData);
    renderFamilyVideo(content.familyVideo);
    renderPizza(content.pizza);
    renderMontage(content.montage);
    renderSalonWall(photoData);
    renderCandids(photoData.candids);
    renderPlaylists(content.playlists || []);
    wireGalleryToggles();
    wireModal();
  }

  function renderHero(content, photos) {
    document.title = content.meta.siteTitle;
    $("#nav-edition").textContent = `${content.meta.edition} · ${content.meta.from}`;
    $("#hero-kicker").textContent = content.hero.kicker;
    $("#hero-headline").textContent = content.hero.headline;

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
    $("#note-title").textContent = hero.noteTitle;
    if (hero.noteIsPlaceholder) {
      $("#note-placeholder-badge").classList.remove("hidden");
    }
    $("#note-paragraphs").innerHTML = hero.noteParagraphs
      .map((t) => `<p>${escapeHtml(t)}</p>`)
      .join("");
    $("#note-signoff").textContent = hero.noteSignoff;

    const artWrap = $("#letter-signoff-art");
    if (artWrap && photos) {
      artWrap.innerHTML = "";
      ["amparo", "jesse"].forEach((id) => {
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
              <span class="track-text"><strong>${escapeHtml(t.title)}</strong> <span class="track-artist">— ${escapeHtml(t.artist)}</span></span>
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

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function escapeAttr(s) {
    return escapeHtml(s);
  }

  init().catch((err) => console.error("Failed to initialize holiday page:", err));
})();

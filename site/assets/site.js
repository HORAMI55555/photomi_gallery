(() => {
  "use strict";
  const cfg = JSON.parse(document.querySelector("#page-config").textContent);
  const lang = document.documentElement.lang;
  const ja = lang === "ja";
  // Explicit columns keep lazy images in ordinary flow, including Safari history restores.
  const narrow = matchMedia("(max-width:700px)");
  const relatedLayouts = [];
  let onlySavedRelated = false;
  for (const feed of document.querySelectorAll(".related-feed")) {
    const tiles = Array.from(feed.children);
    const related = !!feed.closest("#related");
    function arrange() {
      const count = narrow.matches ? 2 : 3;
      const heights = Array(count).fill(0);
      const columns = heights.map(() => Object.assign(document.createElement("div"),{className:"masonry-col"}));
      for (const tile of tiles) {
        if (related && onlySavedRelated && !window.photomiFavorites?.has(tile.dataset.id)) continue;
        const img = tile.querySelector("img");
        const col = heights.indexOf(Math.min(...heights));
        columns[col].append(tile);
        heights[col] += Number(img.getAttribute("height")) / Number(img.getAttribute("width")) + .045;
      }
      feed.replaceChildren(...columns);
      feed.classList.add("arranged");
    }
    relatedLayouts.push({feed, tiles, related, arrange});
    arrange();
    narrow.addEventListener("change",arrange);
  }
  // Keep the recommendation order, independent of how Masonry distributes it.
  const slugOf = href => new URL(href, location.href).pathname.split("/").filter(Boolean).at(-1);
  function writeList(list) {
    try { sessionStorage.setItem("photomi.list", JSON.stringify({...list, at:Date.now()})); } catch {}
  }
  document.addEventListener("click", e => {
    const link = e.target.closest(".related-feed .photo-tile a");
    if (!link || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const source = relatedLayouts.find(row => row.feed.contains(link));
    if (!source) return;
    const rows = source.related ? relatedLayouts.filter(row => row.related) : [source];
    const all = rows.flatMap(row => row.tiles).filter(tile => !source.related || !onlySavedRelated || window.photomiFavorites?.has(tile.dataset.id));
    const previews = {}, ids = [];
    for (const tile of all) {
      const anchor = tile.querySelector("a"), img = tile.querySelector("img");
      if (!anchor) continue;
      const slug = slugOf(anchor.href);
      const src = img?.getAttribute("srcset")?.split(",").at(-1)?.trim().split(/\s+/)[0] || img?.getAttribute("src");
      ids.push(slug);
      if (src) previews[slug] = new URL(src, location.href).href;
    }
    const url = new URL(location.href);
    if (source.related) url.hash = "related";
    writeList({url:url.href, target:slugOf(link.href), ids, previews,
      label:source.related ? (ja ? "似ている写真" : "More Like This") : document.querySelector("h1")?.textContent,
      y:scrollY});
  });
  const attempts = new WeakMap();
  function recover(img) {
    if (!img.matches?.("img[srcset],img[data-recover]")) return;
    let remaining = attempts.get(img);
    if (!remaining) {
      const current = img.currentSrc || img.src;
      const urls = img.srcset.split(",").map(part => part.trim().split(/\s+/)[0]).filter(Boolean);
      if (img.getAttribute("src")) urls.push(img.src);
      remaining = [...new Set(urls.map(url => new URL(url,document.baseURI).href))].filter(url => url !== current);
      remaining.push(current);
      attempts.set(img,remaining);
      img.dataset.recover = "";
      img.removeAttribute("srcset");
    }
    if (remaining.length) { img.src = remaining.shift(); return; }
    img.hidden = true;
    const tile = img.closest(".photo-tile");
    if (tile) tile.hidden = true;
    else if (img.alt) img.after(document.createTextNode(img.alt));
  }
  document.addEventListener("error",e => recover(e.target),true);
  function checkImages() {
    document.querySelectorAll("img[srcset]").forEach(img => {
      if (img.complete && !img.naturalWidth) recover(img);
    });
  }
  checkImages();
  window.addEventListener("pageshow",checkImages);
  if ("IntersectionObserver" in window) {
    const nearby = new IntersectionObserver(entries => {
      for (const {target,isIntersecting} of entries) if (isIntersecting) {
        target.loading = "eager";
        nearby.unobserve(target);
      }
    },{rootMargin:"420px"});
    document.querySelectorAll(".related-feed img").forEach(img => nearby.observe(img));
  }
  const params = new URLSearchParams(location.search);
  function store(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch {}
  }
  function stored(key) {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  }
  const switcher = document.querySelector("#language");
  switcher.addEventListener("click", () => store("photomi.language", switcher.hreflang));
  function syncLanguage() {
    const next = new URL(switcher.href);
    next.search = location.search;
    next.searchParams.delete("lang");
    next.hash = location.hash;
    switcher.href = next.href;
  }
  syncLanguage();
  document.addEventListener("photomi:filters", syncLanguage);
  window.addEventListener("popstate", syncLanguage);
  window.addEventListener("hashchange", syncLanguage);
  const trigger = document.querySelector("#menu-trigger");
  const menu = document.querySelector("#main-menu");
  function openMenu(show) {
    trigger.setAttribute("aria-expanded", String(show));
    menu.classList.toggle("open", show);
  }
  trigger.addEventListener("click", () =>
    openMenu(trigger.getAttribute("aria-expanded") !== "true"),
  );
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.classList.contains("open")) {
      openMenu(false);
      trigger.focus();
    }
  });
  document.addEventListener("pointerdown", (e) => {
    if (menu.classList.contains("open") && !menu.contains(e.target) && !trigger.contains(e.target))
      openMenu(false);
  });
  matchMedia("(max-width:825px)").addEventListener("change", () =>
    openMenu(false),
  );

  const event = name => window.photomiEvent?.(name);
  const key = "photomi.favorites.v1";
  function readFavorites() {
    try {
      const list = JSON.parse(stored(key) || "[]");
      return new Set(Array.isArray(list) ? list.filter(id => typeof id === "string") : []);
    } catch { return new Set(); }
  }
  let favorites = readFavorites();
  window.photomiFavorites = {has: id => favorites.has(id), ids: () => Array.from(favorites)};
  function paint(button) {
    const saved = favorites.has(button.dataset.save);
    const label = saved ? (ja ? "お気に入りから外す" : "Remove from favorites") : (ja ? "お気に入りに保存" : "Save to favorites");
    button.hidden = false;
    button.setAttribute("aria-pressed", String(saved));
    button.setAttribute("aria-label", button.dataset.title + " · " + label);
    const caption = button.querySelector("span");
    if (caption) caption.textContent = label;
  }
  const previous = history.state?.discovery;
  let incoming = previous;
  try {
    const key="photomi.discovery";
    const pending=JSON.parse(sessionStorage.getItem(key) || "null");
    if (pending && pending.url===location.href) {
      incoming=pending.event;
      history.replaceState({...history.state, discovery:incoming},"");
    }
    sessionStorage.removeItem(key);
  } catch {}
  const more=document.getElementById("more-related");
  if(more && history.state?.expanded) more.open=true;
  document.addEventListener("click", e=>{
    const link=e.target.closest('a[data-event^="discovery_click/"]');
    if(!link)return;
    history.replaceState({...history.state,expanded:!!more?.open,y:scrollY},"");
    try{sessionStorage.setItem("photomi.discovery",JSON.stringify({url:link.href,from:location.href.split("?")[0],event:link.dataset.event}));}catch{}
  });
  if(history.state?.y)requestAnimationFrame(()=>scrollTo(0,history.state.y));
  const saveButtons = Array.from(document.querySelectorAll("[data-save]"));
  const extraPhotos = document.getElementById("more-photos");
  if (extraPhotos) saveButtons.push(...extraPhotos.content.querySelectorAll("[data-save]"));
  function refresh() {
    saveButtons.forEach(paint);
    document.dispatchEvent(new Event("photomi:favorites"));
  }
  saveButtons.forEach(paint);
  document.addEventListener("photomi:capsule-result",() => {
    const button = document.getElementById("capsule-save");
    if (button) paint(button);
  });
  document.addEventListener("click", e => {
    const button = e.target.closest("[data-save]");
    if (!button) return;
    const id = button.dataset.save;
    const saved = favorites.has(id);
    if (saved) favorites.delete(id); else favorites.add(id);
    store(key, JSON.stringify(Array.from(favorites)));
    refresh();
    const referral=button.closest(".photo-tile")?.querySelector('a[data-event^="discovery_click/"]')?.dataset.event || (id===cfg.workId ? incoming : "");
    if(!saved && referral)event(referral.replace("discovery_click/","discovery_save/"));
    event((saved ? "favorite_remove/" : "favorite_add/") + id);
  });
  window.addEventListener("storage", e => {
    if (e.key === key || !e.key) { favorites = readFavorites(); refresh(); }
  });
  window.addEventListener("pageshow", e => {
    if (e.persisted) { favorites = readFavorites(); refresh(); }
  });
  const relatedSaved = document.querySelector("[data-related-saved]");
  if (relatedSaved) {
    const rows = relatedLayouts.filter(row => row.related);
    let wasExpanded = false;
    function updateRelated(force = false) {
      const wasFiltered = onlySavedRelated;
      const count = rows.flatMap(row => row.tiles).filter(tile => favorites.has(tile.dataset.id)).length;
      if (!count && onlySavedRelated) {
        onlySavedRelated = false;
        if (more) more.open = wasExpanded;
      }
      relatedSaved.closest(".related-saved-bar").hidden = !count;
      relatedSaved.setAttribute("aria-pressed", String(onlySavedRelated));
      relatedSaved.querySelector("[data-related-count]").textContent = String(count);
      if (force || wasFiltered) rows.forEach(row => row.arrange());
      if (more) {
        const moreRow = rows.find(row => more.contains(row.feed));
        more.hidden = onlySavedRelated && !moreRow?.tiles.some(tile => favorites.has(tile.dataset.id));
        if (onlySavedRelated && !more.hidden) more.open = true;
      }
    }
    relatedSaved.addEventListener("click", () => {
      if (!onlySavedRelated) wasExpanded = !!more?.open;
      onlySavedRelated = !onlySavedRelated;
      if (!onlySavedRelated && more) more.open = wasExpanded;
      updateRelated(true);
    });
    document.addEventListener("photomi:favorites", () => updateRelated());
    updateRelated();
  }
  const copyEmail = document.querySelector("[data-copy-email]");
  copyEmail?.addEventListener("click", async () => {
    const feedback = document.getElementById("copy-status");
    try {
      await navigator.clipboard.writeText(copyEmail.dataset.copyEmail);
      feedback.textContent = ja ? "アドレスをコピーしました。" : "Email address copied.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.getElementById(copyEmail.dataset.copySource));
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      feedback.textContent = ja ? "選択したアドレスをコピーしてください。" : "Copy the selected email address.";
    }
  });

  const share = document.getElementById("share");
  if (share) share.addEventListener("click", async () => {
    const url = document.querySelector('link[rel="canonical"]').href;
    const status = document.getElementById("share-status");
    try {
      if (navigator.share) {
        await navigator.share({title: document.title, url});
      } else if (navigator.clipboard) {
        await navigator.clipboard.writeText(url);
        status.textContent = ja ? "URLをコピーしました。" : "Link copied.";
      } else {
        status.textContent = url;
      }
    } catch (err) {
      if (err.name !== "AbortError") status.textContent = url;
    }
  });

  const light = document.querySelector("#lightbox");
  if (light) {
    const slug = slugOf(location.href);
    const project = new URL(document.body.dataset.base, location.href);
    let context;
    function validList(list) {
      try {
        const source = new URL(list.url);
        return Array.isArray(list.ids) && list.ids.includes(slug)
          && list.ids.every(id => typeof id === "string" && /^[a-z0-9][a-z0-9-]*$/.test(id))
          && source.origin === location.origin && source.pathname.startsWith(project.pathname + lang + "/");
      } catch { return false; }
    }
    try {
      const pending = JSON.parse(sessionStorage.getItem("photomi.list") || "null");
      sessionStorage.removeItem("photomi.list");
      const previousList = history.state?.photomiViewList;
      if (pending?.target === slug && (!pending.at || Date.now()-pending.at < 120000) && validList(pending)) {
        context = pending;
        history.replaceState({...history.state, photomiViewList:context}, "");
      } else if (validList(previousList)) context = previousList;
    } catch {}
    if (context) {
      const back = document.querySelector(".crumb a");
      back.href = context.url;
      if (context.label && back.lastChild?.nodeType === Node.TEXT_NODE) back.lastChild.textContent = context.label;
      back.addEventListener("click", () => {
        try { sessionStorage.setItem("photomi.return", JSON.stringify(context)); } catch {}
      });
      const index = context.ids.indexOf(slug);
      for (const [dir,step] of [["prev",-1],["next",1]]) {
        const next = context.ids[(index+step+context.ids.length)%context.ids.length];
        for (const key of ["art","light"]) {
          const arrow = document.getElementById(key+"-"+dir);
          if (!arrow) continue;
          arrow.hidden = context.ids.length < 2;
          if (!arrow.hidden) {
            arrow.href = "../"+next+"/"+(key === "light" ? "?view=zoom" : "");
            if (context.previews?.[next]) arrow.dataset.preview = context.previews[next];
            else delete arrow.dataset.preview;
          }
        }
      }
      light.querySelector(".light-position").textContent = ja
        ? (index+1)+" / "+context.ids.length+"作品"
        : (index+1)+" of "+context.ids.length+" photographs";
    }
    function nextContext(link) {
      if (context) writeList({...context,target:slugOf(link.href)});
    }
    function navigate(link) {
      if (!link || link.hidden) return;
      nextContext(link);
      location.assign(link.href);
    }
    for (const link of document.querySelectorAll("#art-prev,#art-next,#light-prev,#light-next")) {
      link.addEventListener("click", e => {
        if (!e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) nextContext(link);
      });
    }
    const opener = document.querySelector("#open-light");
    const zoomButton = document.getElementById("zoom-button");
    const quietToggle = document.getElementById("quiet-toggle");
    const img = light.querySelector("img");
    let returnFocus = opener;
    let preload;
    let quiet = false;
    try { quiet = sessionStorage.getItem("photomi.viewTheme") === "quiet"; } catch {}
    function theme() {
      light.classList.toggle("quiet-view",quiet);
      quietToggle.setAttribute("aria-pressed",String(quiet));
    }
    theme();
    quietToggle.addEventListener("click", () => {
      quiet = !quiet;
      theme();
      try { sessionStorage.setItem("photomi.viewTheme",quiet ? "quiet" : "standard"); } catch {}
    });
    // On confirmed fast connections, warm at most the next existing image,
    // after the selected image is decoded. No speculative images on slow/unknown connections.
    async function warmNext() {
      const connection = navigator.connection;
      if (preload || !connection || connection.saveData || connection.effectiveType !== "4g" || connection.downlink < 2) return;
      const next = document.getElementById("light-next");
      if (!next || next.hidden || !next.dataset.preview) return;
      try {
        await img.decode();
        if (!light.open || preload) return;
        const src = new URL(next.dataset.preview,location.href);
        if (src.origin !== location.origin || !src.pathname.startsWith(project.pathname+"media/")) return;
        preload = new Image();
        preload.fetchPriority = "low";
        preload.src = src.href;
      } catch {}
    }
    function open(trigger = opener) {
      if (light.open) return;
      returnFocus = trigger;
      img.src = img.dataset.src;
      light.showModal();
      document.documentElement.classList.add("photomi-view-open");
      warmNext();
    }
    for (const trigger of [opener, zoomButton]) trigger.addEventListener("click", e => {
      if (light.showModal) {
        e.preventDefault();
        open(trigger);
      }
    });
    document.querySelector("#close-light").addEventListener("click", () => light.close());
    light.addEventListener("click", e => {
      if (e.target === light) {
        const r = light.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) light.close();
      }
    });
    light.addEventListener("close", () => {
      document.documentElement.classList.remove("photomi-view-open");
      const u = new URL(location.href);
      u.searchParams.delete("view");
      history.replaceState(history.state, "", u);
      syncLanguage();
      returnFocus.focus({preventScroll:true});
    });
    function arrowKey(e, prefix) {
      if (e.altKey || e.metaKey || e.ctrlKey || e.shiftKey || !["ArrowLeft","ArrowRight"].includes(e.key)
          || e.target.matches?.("input,textarea,select,[contenteditable]") || window.visualViewport?.scale > 1) return;
      const link = document.getElementById(prefix + (e.key === "ArrowLeft" ? "-prev" : "-next"));
      if (link && !link.hidden) { e.preventDefault(); navigate(link); }
    }
    light.addEventListener("keydown", e => arrowKey(e,"light"));
    if (params.get("view") === "zoom" && light.showModal) open();
    for (const surface of [light.querySelector(".light-image"), opener]) {
      let start;
      const prefix = surface === opener ? "art" : "light";
      surface.addEventListener("touchstart", e => {
        start = e.touches.length === 1 && !(window.visualViewport?.scale > 1)
          ? [e.touches[0].clientX, e.touches[0].clientY] : null;
      }, {passive:true});
      surface.addEventListener("touchmove", e => {
        if (e.touches.length !== 1 || window.visualViewport?.scale > 1) start = null;
      }, {passive:true});
      surface.addEventListener("touchend", e => {
        const origin = start; start = null;
        if (!origin || e.touches.length || !e.changedTouches.length || window.visualViewport?.scale > 1) return;
        const dx = e.changedTouches[0].clientX-origin[0], dy=e.changedTouches[0].clientY-origin[1];
        if (Math.abs(dx) < 60 || Math.abs(dx) < 1.7*Math.abs(dy)) return;
        navigate(document.getElementById(prefix+(dx < 0 ? "-next" : "-prev")));
      }, {passive:true});
      surface.addEventListener("touchcancel", () => { start = null; }, {passive:true});
    }
    document.addEventListener("keydown", e => {
      if (!light.open) arrowKey(e,"art");
    });
  }
  const photoEnquiry = document.querySelector("[data-photo-enquiry]");
  const service = params.get("service");
  if (photoEnquiry && cfg.workServices?.includes(service)) {
    const href = new URL(photoEnquiry.href);
    href.searchParams.set("service", service);
    photoEnquiry.href = href.href;
  }
  const contact = document.querySelector("#contact-form");
  const photoId = cfg.photoIds?.includes(params.get("photo")) ? params.get("photo") : "";
  const externalPhoto = document.querySelector("#contact-photo");
  if (externalPhoto && photoId) {
    externalPhoto.hidden = false;
    externalPhoto.textContent = (ja ? "お問い合わせ作品ID：" : "Photograph ID: ") + photoId;
    const mail = document.getElementById("contact-mail");
    if (mail) {
      const url = new URL(mail.href);
      const query = new URLSearchParams(url.search);
      query.set("subject", "PHOTOMI GALLERY · " + photoId);
      url.search = query.toString().replace(/\+/g,"%20");
      mail.href = url.href;
    }
  }
  if (contact) {
    const mode = contact.dataset.mode;
    const status = document.querySelector("#contact-status");
    const submit = contact.querySelector("[type=submit]");
    contact.querySelector("fieldset").disabled = mode === "off";
    contact.elements.photo.value = photoId;
    if (photoId) contact.elements.type.selectedIndex = 1;
    let pending = false;
    contact.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (pending || mode === "off" || !contact.reportValidity()) return;
      const data = Object.fromEntries(new FormData(contact));
      event("inquiry_click/" + (mode === "mail" ? "email" : "submit"));
      if (mode === "mail") {
        const labels = ja
          ? [
              "お名前",
              "会社名",
              "メール",
              "相談種別",
              "希望時期",
              "予算",
              "作品ID",
              "ご相談内容",
            ]
          : [
              "Name",
              "Company",
              "Email",
              "Enquiry type",
              "Timing",
              "Budget",
              "Photo ID",
              "Message",
            ];
        const keys = [
          "name",
          "company",
          "email",
          "type",
          "timing",
          "budget",
          "photo",
          "message",
        ];
        const body = keys
          .map((k, i) => (data[k] ? labels[i] + " — " + data[k] : ""))
          .filter(Boolean)
          .join("\n");
        location.href =
          "mailto:" +
          contact.dataset.dest +
          "?subject=" +
          encodeURIComponent("PHOTOMI GALLERY · " + data.type) +
          "&body=" +
          encodeURIComponent(body);
        status.textContent = ja
          ? "メールアプリで内容を確認して送信してください。"
          : "Review and send your draft in your mail app.";
        return;
      }
      pending = true;
      submit.disabled = true;
      status.textContent = ja ? "送信中…" : "Sending…";
      try {
        const reply = await fetch(contact.dataset.dest, {
          method: "POST",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
          },
          body: JSON.stringify(data),
          referrerPolicy: "no-referrer",
          credentials: "omit",
        });
        const result = await reply.json();
        if (
          !reply.ok ||
          reply.redirected ||
          result.ok !== true ||
          result.errors ||
          result.error
        )
          throw new Error("unconfirmed");
        event("inquiry_success");
        contact.reset();
        contact.elements.photo.value = photoId;
        status.textContent = ja
          ? "専用フォームが受け付けました。お問い合わせありがとうございます。"
          : "The form service accepted your enquiry. Thank you.";
      } catch {
        status.textContent = ja
          ? "受付を確認できませんでした。入力内容を残しています。通信状況を確認して再度お試しください。"
          : "Acceptance could not be confirmed. Your entries have been kept. Check the connection and try again.";
      } finally {
        pending = false;
        submit.disabled = false;
      }
    });
  }
})();

(() => {
  "use strict";
  const cfg = JSON.parse(document.querySelector("#page-config").textContent);
  const lang = document.documentElement.lang;
  const ja = lang === "ja";
  // Explicit columns keep lazy images in ordinary flow, including Safari history restores.
  const narrow = matchMedia("(max-width:700px)");
  for (const feed of document.querySelectorAll(".related-feed")) {
    const tiles = Array.from(feed.children);
    function arrange() {
      const count = narrow.matches ? 2 : 3;
      const heights = Array(count).fill(0);
      const columns = heights.map(() => Object.assign(document.createElement("div"),{className:"masonry-col"}));
      for (const tile of tiles) {
        const img = tile.querySelector("img");
        const col = heights.indexOf(Math.min(...heights));
        columns[col].append(tile);
        heights[col] += Number(img.getAttribute("height")) / Number(img.getAttribute("width")) + .045;
      }
      feed.replaceChildren(...columns);
      feed.classList.add("arranged");
    }
    arrange();
    narrow.addEventListener("change",arrange);
  }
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
  window.photomiFavorites = {has: id => favorites.has(id)};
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
  const copyEmail = document.querySelector("[data-copy-email]");
  copyEmail?.addEventListener("click", async () => {
    const feedback = document.getElementById("copy-status");
    try {
      await navigator.clipboard.writeText(copyEmail.dataset.copyEmail);
      feedback.textContent = ja ? "アドレスをコピーしました。" : "Email address copied.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(copyEmail.closest(".contact-actions").querySelector("strong"));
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
    try {
      const list = JSON.parse(sessionStorage.getItem("photomi.list") || "null");
      const slug = location.pathname.split("/").filter(Boolean).pop();
      const index = list?.ids?.indexOf(slug) ?? -1;
      const listUrl = list && new URL(list.url);
      const project = new URL(document.body.dataset.base,location.href);
      if (index >= 0 && listUrl.origin === location.origin && listUrl.pathname.startsWith(project.pathname + lang + "/")) {
        const back = document.querySelector(".crumb a");
        back.href = listUrl.href;
        back.addEventListener("click", () => sessionStorage.setItem("photomi.return",JSON.stringify(list)));
        if (list.ids.length > 1) for (const [dir,step] of [["prev",-1],["next",1]]) {
          const next = list.ids[(index+step+list.ids.length)%list.ids.length];
          if (!/^[a-z0-9][a-z0-9-]*$/.test(next)) continue;
          for (const key of ["art","light"]) {
            const arrow = document.getElementById(key+"-"+dir);
            if (arrow) arrow.href = "../"+next+"/"+(key === "light" ? "?view=zoom" : "");
          }
        }
      }
    } catch {}
    const opener = document.querySelector("#open-light");
    function open() {
      const img = light.querySelector("img");
      img.src = img.dataset.src;
      light.showModal();
    }
    for (const trigger of [opener, document.getElementById("zoom-button")]) trigger.addEventListener("click", (e) => {
      if (light.showModal) {
        e.preventDefault();
        open();
      }
    });
    document
      .querySelector("#close-light")
      .addEventListener("click", () => light.close());
    light.addEventListener("click", (e) => {
      if (e.target === light) {
        const r = light.getBoundingClientRect();
        if (
          e.clientX < r.left ||
          e.clientX > r.right ||
          e.clientY < r.top ||
          e.clientY > r.bottom
        )
          light.close();
      }
    });
    light.addEventListener("close", () => {
      const u = new URL(location.href);
      u.searchParams.delete("view");
      history.replaceState(null, "", u);
      syncLanguage();
      opener.focus();
    });
    light.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        const el = light.querySelector(
          e.key === "ArrowLeft" ? "#light-prev" : "#light-next",
        );
        if (el) {
          e.preventDefault();
          location.assign(el.href);
        }
      }
    });
    if (params.get("view") === "zoom" && light.showModal) open();

    let start;
    const art = document.querySelector(".art-image");
    for (const surface of [light, art]) {
      surface.addEventListener("touchstart", e => {
        start = e.touches.length === 1 ? [e.touches[0].clientX, e.touches[0].clientY] : null;
      }, {passive:true});
      surface.addEventListener("touchend", e => {
        if (!start || e.touches.length || !e.changedTouches.length || window.visualViewport?.scale > 1) return;
        const dx = e.changedTouches[0].clientX - start[0], dy = e.changedTouches[0].clientY - start[1];
        start = null;
        if (Math.abs(dx) < 60 || Math.abs(dx) < 1.7 * Math.abs(dy)) return;
        const link = document.getElementById((surface === light ? "light-" : "art-") + (dx < 0 ? "next" : "prev"));
        if (link) location.assign(link.href);
      }, {passive:true});
      surface.addEventListener("touchcancel", () => { start = null; });
    }
    document.addEventListener("keydown", e => {
      if (light.open || e.altKey || e.metaKey || e.ctrlKey || !["ArrowLeft","ArrowRight"].includes(e.key)) return;
      const link = document.getElementById(e.key === "ArrowLeft" ? "art-prev" : "art-next");
      if (link) { e.preventDefault(); location.assign(link.href); }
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

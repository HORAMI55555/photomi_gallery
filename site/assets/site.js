(() => {
  "use strict";
  const cfg = JSON.parse(document.querySelector("#page-config").textContent);
  const lang = document.documentElement.lang;
  const ja = lang === "ja";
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
  const surprise = document.getElementById("surprise");
  if (surprise) {
    const data = JSON.parse(document.getElementById("explorer-data").textContent);
    surprise.addEventListener("click", () => {
      const previous = stored("photomi.lastSurprise");
      const pool = data.photos.length > 1 ? data.photos.filter(p => p.id !== previous) : data.photos;
      if (!pool.length) return;
      const photo = pool[Math.floor(Math.random() * pool.length)];
      store("photomi.lastSurprise", photo.id);
      location.assign(document.body.dataset.base + lang + "/photos/" + photo.slug + "/");
    });
  }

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
  const contact = document.querySelector("#contact-form");
  const photoId = /^ph-[a-f0-9]{12}$/.test(params.get("photo") || "")
    ? params.get("photo")
    : "";
  const externalPhoto = document.querySelector("#contact-photo");
  if (externalPhoto && photoId) {
    externalPhoto.hidden = false;
    externalPhoto.textContent = (ja ? "お問い合わせ作品ID：" : "Photograph ID: ") + photoId;
    const mail = document.getElementById("contact-mail");
    if (mail) mail.href += "?subject=" + encodeURIComponent("PHOTOMI GALLERY · " + photoId);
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

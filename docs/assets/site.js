(() => {
  "use strict";
  const cfg = JSON.parse(document.querySelector("#page-config").textContent);
  const lang = document.documentElement.lang;
  const ja = lang === "ja";
  const page = document.body.dataset.page;
  const params = new URLSearchParams(location.search);
  const base = cfg.base ? new URL(cfg.base) : null;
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
  matchMedia("(max-width:1099px)").addEventListener("change", () =>
    openMenu(false),
  );

  const canCount =
    base &&
    location.protocol === "https:" &&
    location.origin === base.origin &&
    location.pathname.startsWith(base.pathname) &&
    !/^(localhost|127\.|0\.|10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.|\[::1\])/.test(
      location.hostname,
    ) &&
    window.top === window.self &&
    !navigator.webdriver &&
    !navigator.globalPrivacyControl &&
    navigator.doNotTrack !== "1" &&
    stored("skipgc") !== "t" &&
    /^https:\/\/[a-z0-9-]+\.goatcounter\.com\/count$/.test(cfg.endpoint) &&
    cfg.endpoint !== "https://horami-cinema.goatcounter.com/count";
  function safeReferrer() {
    if (!document.referrer) return "";
    try {
      const r = new URL(document.referrer);
      for (const [brand, address] of Object.entries(cfg.sisters || {})) {
        const sibling = new URL(address);
        if (
          r.origin === sibling.origin &&
          r.pathname.startsWith(sibling.pathname)
        )
          return brand;
      }
      if (r.origin === location.origin && base) {
        if (!r.pathname.startsWith(base.pathname)) return "same-host";
        const parts = r.pathname.slice(base.pathname.length).split("/");
        const allowed = [
          "gallery",
          "collections",
          "photos",
          "work-with-me",
          "contact",
          "about",
          "privacy",
        ];
        return ["ja", "en"].includes(parts[0])
          ? "internal/" +
              parts[0] +
              "/" +
              (allowed.includes(parts[1]) ? parts[1] : "home")
          : "internal/home";
      }
      if (/(^|\.)instagram\.com$/.test(r.hostname))
        return "https://www.instagram.com/";
      if (
        /^(www\.)?(google\.[a-z.]+|bing\.com|duckduckgo\.com)$/.test(r.hostname)
      )
        return "search-engine";
      return "external";
    } catch {
      return "";
    }
  }
  const approvedUtm = new URLSearchParams();
  for (const [key, allowed] of Object.entries(cfg.campaignValues)) {
    const value = params.get(key);
    if (allowed.includes(value)) approvedUtm.set(key, value);
  }
  function count(path, event = false) {
    if (!canCount || document.prerendering) return;
    const url = new URL(cfg.endpoint);
    url.searchParams.set("p", path);
    url.searchParams.set("t", event ? path.split("/")[0] : page);
    if (event) url.searchParams.set("e", "true");
    const ref = safeReferrer();
    if (ref) url.searchParams.set("r", ref);
    if (!event && approvedUtm.size)
      url.searchParams.set("q", "?" + approvedUtm.toString());
    url.searchParams.set("rnd", Math.random().toString(36).slice(2, 10));
    fetch(url, {
      mode: "no-cors",
      credentials: "omit",
      referrerPolicy: "no-referrer",
      keepalive: true,
      cache: "no-store",
    }).catch(() => {});
  }
  let viewed = false;
  function pageview() {
    if (viewed || document.prerendering) return;
    viewed = true;
    count(
      "/" + (cfg.workId ? lang + "/photos/" + cfg.workId + "/" : cfg.route),
    );
  }
  if (document.prerendering)
    document.addEventListener("prerenderingchange", pageview, { once: true });
  else pageview();
  function event(name) {
    count(name + "/" + lang, true);
  }
  window.photomiEvent = event;
  document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-event]");
    if (el) event(el.dataset.event);
  });

  const content = document.querySelector("#slide-content");
  if (content) {
    const first = document.createElement("template");
    first.innerHTML = content.innerHTML;
    const slides = [
      first,
      ...document.querySelectorAll("template[data-slide]"),
    ];
    const dots = [...document.querySelectorAll("[data-slide-index]")];
    let index = 0;
    function showSlide(next) {
      if (next === index) return;
      index = (next + slides.length) % slides.length;
      const slide = slides[index].content.cloneNode(true);
      slide.querySelector("img").loading = "eager";
      content.replaceChildren(slide);
      document.querySelector("#slide-num").textContent = String(index + 1).padStart(2, "0");
      dots.forEach((dot, i) => dot.setAttribute("aria-current", String(i === index)));
    }
    for (const button of document.querySelectorAll("[data-slide-dir]")) {
      button.addEventListener("click", () => showSlide(index + Number(button.dataset.slideDir)));
    }
    dots.forEach((dot, i) => dot.addEventListener("click", () => showSlide(i)));
  }
  const light = document.querySelector("#lightbox");
  if (light) {
    const opener = document.querySelector("#open-light");
    function open() {
      const img = light.querySelector("img");
      img.src = img.dataset.src;
      light.showModal();
    }
    opener.addEventListener("click", (e) => {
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
    document.querySelector("#share").addEventListener("click", async () => {
      event("share_click/" + cfg.workId);
      const url = new URL(document.querySelector("link[rel=canonical]").href);
      url.search = "";
      url.hash = "";
      const status = document.querySelector("#share-status");
      try {
        if (navigator.share) {
          await navigator.share({ title: document.title, url: url.href });
          return;
        }
        await navigator.clipboard.writeText(url.href);
        status.textContent = ja
          ? "作品URLをコピーしました。"
          : "Photograph link copied.";
      } catch (error) {
        if (error.name !== "AbortError") {
          status.textContent = (ja ? "共有用URL：" : "Share link: ") + url.href;
        }
      }
    });
  }
  const contact = document.querySelector("#contact-form");
  const photoId = /^ph-[a-f0-9]{12}$/.test(params.get("photo") || "")
    ? params.get("photo")
    : "";
  const externalPhoto = document.querySelector("#contact-photo");
  if (externalPhoto && photoId) {
    externalPhoto.hidden = false;
    externalPhoto.textContent =
      (ja ? "フォームに記入する作品ID：" : "Photo ID for the form: ") + photoId;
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

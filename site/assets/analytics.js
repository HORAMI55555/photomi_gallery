(() => {
  "use strict";
  if (window.photomiEvent) return;
  window.photomiEvent = () => {};

  const cfg = JSON.parse(document.getElementById("page-config").textContent);
  const lang = document.documentElement.lang;
  const endpoint = cfg.endpoint;
  if (!cfg.base || !/^(ja|en)$/.test(lang) ||
      !/^https:\/\/[a-z0-9-]+\.goatcounter\.com\/count$/.test(endpoint) ||
      endpoint === "https://horami-cinema.goatcounter.com/count") return;

  const base = new URL(cfg.base);
  if (location.protocol !== "https:" || location.origin !== base.origin ||
      (location.pathname.replace(/index\.html$/, "") !== new URL(cfg.route, base).pathname &&
       !(document.body.dataset.page === "404" && cfg.route === "ja/404/" && location.pathname.startsWith(base.pathname))) ||
      !cfg.route.startsWith(lang + "/") || window.top !== window.self ||
      /(^|\.)localhost$|^127\.|^10\.|^192\.168\.|^172\.(1[6-9]|2\d|3[01])\.|^0\.|^\[::1\]$/.test(location.hostname) ||
      navigator.webdriver || navigator.globalPrivacyControl || navigator.doNotTrack === "1") return;
  try {
    if (localStorage.getItem("skipgc") === "t" && location.hash !== "#toggle-goatcounter") return;
  } catch { return; }

  // Only the generator's route or immutable work ID identifies a page.
  const photoId = /^(?:ph-[a-f0-9]{12}|northern-img[0-9]{4})$/;
  const workId = photoId.test(cfg.workId) ? cfg.workId : "";
  const pagePath = "/" + (workId ? lang + "/photos/" + workId + "/" : cfg.route);
  const pageTitle = document.body.dataset.page || "page";
  const parameters = new URLSearchParams(location.search);
  const campaign = new URLSearchParams();
  for (const key of ["utm_source", "utm_medium", "utm_campaign"]) {
    const value = parameters.get(key);
    if (cfg.campaignValues?.[key]?.includes(value)) campaign.set(key, value);
  }

  const campaignQuery = campaign.toString();

  function referral() {
    if (!document.referrer) return "";
    try {
      const r = new URL(document.referrer);
      for (const [code, href] of Object.entries(cfg.sisters || {})) {
        const sister = new URL(href);
        if (r.origin === sister.origin && r.pathname.startsWith(sister.pathname)) return code;
      }
      if (r.origin === base.origin) return r.pathname.startsWith(base.pathname) ? "internal" : "same-host";
      if (/(^|\.)instagram\.com$/.test(r.hostname)) return "https://www.instagram.com/";
      if (/^(www\.)?(google\.[a-z.]+|bing\.com|duckduckgo\.com)$/.test(r.hostname)) return "search-engine";
      return "external";
    } catch { return ""; }
  }

  const knownAxes = new Set(["area", "country", "city", "cat", "subject", "mood", "tag", "year", "collection", "destination", "trip", "favorites", "motif"]);
  const singleEvents = new Set(["search", "filter_reset", "filter_remove", "surprise_me", "latest_drop",
    "instagram_click", "work_click", "story_share", "inquiry_click", "share_click", "capsule_draw", "capsule_redraw", "home_load_more", "portfolio_view"]);
  const photoActions = new Set(["favorite_add", "favorite_remove", "capsule_open", "capsule_detail", "capsule_related", "related_click", "home_photo", "portfolio_photo", "photo_details", "journal_click"]);
  const services = new Set(["hotels-resorts", "tourism-destinations", "brand-photography", "photo-licensing", "content-creation", "animals-nature", "pets"]);
  const referrer = referral();
  const pending = [];
  let ready = false;
  let viewed = false;

  function publicOption(axis, value) {
    if (!value || value === "all") return "all";
    if (value === "selected") return value;
    if (!/^[a-zA-Z0-9_-]{1,80}$/.test(value)) return "selected";
    if (cfg.analyticsValues?.[axis]?.includes(value)) return value;
    const fields = document.querySelectorAll(
      'select[name="' + axis + '"] option,input[type="checkbox"][name="' + axis + '"],input[type="radio"][name="' + axis + '"]'
    );
    return Array.from(fields).some(field => field.value === value) ? value : "selected";
  }

  // Event dimensions may come from fixed controls or the catalogue. Never use search/form text.
  function eventPath(name) {
    if (typeof name !== "string") return "";
    if (/^drop_(impression|click)\/(ja|en)\/(mobile|desktop)\/[1-3]\/(?:[1-9]|[12][0-9]|30)\/[a-z0-9-]{1,60}\/[a-z0-9-]{1,120}$/.test(name)) return name;
    if (singleEvents.has(name)) return name;
    const [action, axis, value, state, ...rest] = name.split("/");
    if (["discovery_click","discovery_save"].includes(action) && !rest.length &&
        photoId.test(axis) && photoId.test(value) && /^(?:[1-9]|[12][0-9]|3[0-6])$/.test(state) &&
        (axis===workId || value===workId)) return name;
    if (rest.length) return "";
    if (action === "filter_apply" && knownAxes.has(axis)) {
      const suffix = state === "on" || state === "off" ? "/" + state : "";
      return action + "/" + axis + "/" + publicOption(axis, value) + suffix;
    }
    if (photoActions.has(action) && photoId.test(axis) && value === undefined) return action + "/" + axis;
    if (action === "feature" && /^[a-z0-9-]{1,60}$/.test(axis) && !value && Array.from(document.querySelectorAll(".drop-card")).some(a => a.dataset.event === name)) return name;
    if (action === "cta" && ["gallery", "capsule", "favorites"].includes(axis) && value === undefined) return name;
    if (action === "inquiry_photo" && axis === workId && workId && state === undefined && (value === "general" || services.has(value))) return name;
    if (["service_enquiry","service_click"].includes(action) && services.has(axis) && value === undefined) return name;
    if (action === "share_click" && axis === workId && workId) return "share_click/" + workId;
    if (action === "latest_drop" && axis) return "latest_drop";
    if (action === "sort" && ["curated", "new", "latest", "capture", "date", "taken", "title", "featured", "saved"].includes(axis)) return action + "/" + axis;
    if (action === "sister_click" && ["horami", "torami"].includes(axis) && state === undefined) {
      if (value === undefined) return action + "/" + axis;
      if (value === "site" || value === "instagram") return name;
    }
    if (action === "inquiry_click" && ["email", "copy", "work", "photo", "contact", "form", "submit", "instagram"].includes(axis)) return action + "/" + axis;
    if (name === "inquiry_success" && document.querySelector('#contact-form[data-mode="post"]')) return name;
    return "";
  }

  function flush() {
    if (!ready || document.prerendering || document.visibilityState === "prerender") return;
    if (!viewed) {
      if (document.visibilityState === "hidden") return;
      viewed = true;
      window.goatcounter.count({path: pagePath, title: pageTitle, referrer});
    }
    for (const path of pending.splice(0))
      window.goatcounter.count({path: path + "/" + lang, title: path.split("/")[0], event: true, no_session: true, referrer: ""});
  }

  window.photomiEvent = name => {
    const path = eventPath(name);
    if (path && pending.length < 50) {
      pending.push(path);
      flush();
    }
  };
  const seenDrops = new Map();
  const clickedDrops = new Set();
  function dropKey(card) {
    const feature = card.dataset.feature;
    if (!seenDrops.has(feature)) {
      const device = matchMedia("(max-width: 700px)").matches ? "mobile" : "desktop";
      const key = [lang, device, card.dataset.slot, card.dataset.position, card.dataset.theme, feature].join("/");
      seenDrops.set(feature, key);

    }
    return seenDrops.get(feature);
  }
  if ("IntersectionObserver" in window) {
    const impressions = new Set();
    const timers = new Map();
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        const card = entry.target;
        clearTimeout(timers.get(card));
        if (document.hidden || entry.intersectionRatio < .5 || impressions.has(card)) continue;
        timers.set(card, setTimeout(() => {
          if (document.hidden || !card.isConnected || impressions.has(card)) return;
          impressions.add(card);
          window.photomiEvent("drop_impression/" + dropKey(card));
          observer.unobserve(card);
        }, 1000));
      }
    }, {threshold: .5});
    function observeDrops() {
      observer.disconnect();
      for (const timer of timers.values()) clearTimeout(timer);
      timers.clear();
      if (document.hidden) return;
      for (const card of document.querySelectorAll(".drop-card[data-slot]")) {
        if (!impressions.has(card)) observer.observe(card);
      }
    }
    document.addEventListener("photomi:drops", observeDrops);
    document.addEventListener("visibilitychange", observeDrops);
  }
  function click(event) {
    const drop = event.target.closest?.(".drop-card[data-slot]");
    if (drop) {
      if (!clickedDrops.has(drop)) {
        clickedDrops.add(drop);
        window.photomiEvent("drop_click/" + dropKey(drop));
      }
      return;
    }
    const link = event.target.closest?.("[data-event], a[href]");
    if (!link) return;
    if (link.hasAttribute("data-photo-enquiry")) {
      window.photomiEvent("inquiry_photo/" + workId + "/" + (new URL(link.href).searchParams.get("service") ?? "general"));
      return;
    }
    if (link.dataset.event) {
      window.photomiEvent(link.dataset.event);
      return;
    }
    if (link.matches("a[href]")) {
      const url = new URL(link.href, location.href);
      if (url.protocol === "mailto:") window.photomiEvent("inquiry_click/email");
      else if (url.origin === base.origin && url.pathname === new URL(lang + "/work-with-me/", base).pathname) window.photomiEvent("work_click");
    }
  }
  document.addEventListener("click", click);
  document.addEventListener("auxclick", event => { if (event.button === 1) click(event); });
  document.querySelector(".capture-info")?.addEventListener("toggle", event => {
    if (event.target.open && workId) window.photomiEvent("photo_details/" + workId);
  });
  const portfolio = document.querySelector(".portfolio-grid");
  if (portfolio && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        window.photomiEvent("portfolio_view");
        observer.disconnect();
      }
    });
    observer.observe(portfolio);
  }
  document.addEventListener("visibilitychange", flush);
  document.addEventListener("prerenderingchange", flush, {once: true});

  window.goatcounter = {no_onload: true, no_events: true};
  const script = document.createElement("script");
  script.dataset.goatcounter = endpoint;
  script.async = true;
  script.referrerPolicy = "no-referrer";
  script.src = "https://gc.zgo.at/count.js";
  script.addEventListener("load", () => {
    const counter = window.goatcounter;
    if (typeof counter.url !== "function" || typeof counter.count !== "function") return;
    const makeURL = counter.url;
    // The official SDK puts location.search into q independently of the path override.
    // Rebuild its outgoing URL so search text, form data and arbitrary campaigns cannot travel.
    counter.url = vars => {
      const raw = makeURL(vars);
      if (!raw) return;
      const data = new URL(raw).searchParams;
      const clean = new URL(endpoint);
      for (const key of ["p", "t", "r", "e", "s", "b", "rnd", "ns"]) {
        if (data.has(key)) clean.searchParams.set(key, data.get(key));
      }
      if (!vars?.event && campaignQuery) clean.searchParams.set("q", "?" + campaignQuery);
      return clean.href;
    };
    ready = true;
    flush();
  }, {once: true});
  document.head.append(script);
})();

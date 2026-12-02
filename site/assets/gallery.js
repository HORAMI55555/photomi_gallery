(() => {
  "use strict";
  const explorer = document.getElementById("explorer");
  if (!explorer) return;

  const $ = selector => explorer.querySelector(selector);
  const $$ = selector => Array.from(explorer.querySelectorAll(selector));
  const data = JSON.parse(document.getElementById("explorer-data").textContent);
  const form = $("#filters");
  const grid = $("#gallery-results");
  const capsuleCard = $(".capsule-edit");
  const candidates = $$(".feature-option")
    .map(template => template.content?.querySelector(".drop-card"))
    .filter(Boolean);
  const drops = [];
  const recentKey = "photomi.recentDrops";
  const slotRanges = [[0, 3], [9, 15], [20, 27]];
  function fits(card) {
    return !drops.some(other => ["feature", "theme", "members", "cover"].some(
      key => card.dataset[key] && card.dataset[key] === other.dataset[key]
    ));
  }
  function saveHistory(patch) {
    try { history.replaceState({...history.state, ...patch}, ""); } catch {}
  }
  let slots = [];
  if (candidates.length) {
    const state = history.state;
    const ids = state?.photomiDrops;
    const restored = Array.isArray(ids)
      && ids.length > 0 && ids.length <= slotRanges.length
      && ids.every(id => candidates.some(card => card.dataset.feature === id));
    if (restored) {
      for (const id of ids) {
        const card = candidates.find(card => card.dataset.feature === id);
        if (fits(card)) drops.push(card);
      }
    } else {
      let recent = [];
      try {
        const saved = JSON.parse(localStorage.getItem(recentKey) || "[]");
        if (Array.isArray(saved)) recent = saved;
      } catch {}
      const month = String(new Date().getMonth() + 1);
      while (drops.length < slotRanges.length) {
        const eligible = candidates.filter(fits);
        if (!eligible.length) break;
        const fresh = eligible.filter(card => !recent.includes(card.dataset.feature));
        const pool = fresh.length ? fresh : eligible;
        const latest = !drops.length && pool.find(card => card.dataset.theme === "latest-drops");
        const seasonal = pool.filter(card => card.dataset.months?.split(",").includes(month));
        const choices = seasonal.length && Math.random() < .25 ? seasonal : pool;
        drops.push(latest && Math.random() < .45 ? latest : choices[Math.floor(Math.random() * choices.length)]);
      }
      try { localStorage.setItem(recentKey, JSON.stringify(drops.map(card => card.dataset.feature))); } catch {}
    }
    slots = slotRanges.map(([first, last], i) => {
      const saved = restored ? state.photomiDropSlots?.[i] : undefined;
      return Number.isInteger(saved) && saved >= first && saved <= last
        ? saved : first + Math.floor(Math.random() * (last - first + 1));
    });
    saveHistory({photomiDrops: drops.map(card => card.dataset.feature), photomiDropSlots: slots});
  }
  const isHome = explorer.dataset.home === "1";
  const lang = document.documentElement.lang;
  const ja = lang === "ja";
  const collator = new Intl.Collator(lang, {numeric: true, sensitivity: "base"});
  const small = matchMedia("(max-width: 700px)");
  const sort = $("#sort");
  const pageSize = isHome ? 30 : 24;
  const fields = ["q", "area", "country", "city", "trip", "year", "tag"];
  const groups = ["cat", "mood", "motif"];
  const choice = name => form.elements.namedItem(name);
  const buttons = $$("button[data-panel]");
  const panels = $$("[data-filter-panel]");
  const tiles = new Map($$(".photo-tile[data-id]").map(tile => [tile.dataset.id, tile]));
  const byId = new Map(data.photos.map(photo => [photo.id, photo]));
  const photoIds = data.ids || data.photos.map(photo => photo.id);
  const photos = photoIds.map(id => byId.get(id)).filter(Boolean);
  const local = labels => labels?.[lang] || labels?.en || "";
  const text = value => String(value ?? "").normalize("NFKC").toLocaleLowerCase().replace(/[\u00c0-\u024f]/gu, c => c.normalize("NFD").replace(/\p{M}/gu, "")).trim();
  const values = item => Object.values(item || {});
  const tracked = name => window.photomiEvent?.(name);
  const frontOrder = new Map((data.homeOrder || []).map((id, i) => [id, i]));
  const columns = $$(".masonry-col");
  const favoriteToggle = $("[data-favorites]");
  let favoritesOnly = false;
  let visibleCount = pageSize;
  let filteredPhotos = [];
  let explicitSort = false;
  let inputTimer;
  let typingEntry = false;
  let composing = false;
  let lastConfirmed = "";
  let openButton = null;

  function rememberList() {
    saveHistory({photomiCount:visibleCount, photomiScroll:window.scrollY});
    try {
      sessionStorage.setItem("photomi.list", JSON.stringify({url:location.href, count:visibleCount, y:window.scrollY, ids:filteredPhotos.map(p => p.slug)}));
    } catch {}
  }
  function restoreList() {
    try {
      const handoff = JSON.parse(sessionStorage.getItem("photomi.return") || "null");
      sessionStorage.removeItem("photomi.return");
      if (handoff?.url === location.href) history.replaceState({...history.state, photomiCount:handoff.count, photomiScroll:handoff.y}, "");
    } catch {}
  }
  grid.addEventListener("click", event => {
    if (event.target.closest(".photo-tile a, .drop-card, .capsule-edit")) rememberList();
  });
  if (small.addEventListener) small.addEventListener("change", layout);
  else small.addListener(layout);
  restoreList();

  if (isHome) {
    for (const tile of $("#more-photos").content.children) tiles.set(tile.dataset.id, tile);
    // Keep the featured photograph for later, and alternate destinations within editorial priority.
    const pools = new Map();
    for (const photo of photos) {
      if (photo.id === drops[0]?.dataset.cover) continue;
      const key = photo.trip || photo.country || "";
      if (!pools.has(key)) pools.set(key, []);
      pools.get(key).push(photo);
    }
    const recommended = [];
    for (let row = 0; recommended.length < photos.length; row++) {
      const batch = [...pools.values()].map(pool => pool[row]).filter(Boolean);
      if (!batch.length) break;
      recommended.push(...batch);
    }
    const cover = byId.get(drops[0]?.dataset.cover);
    if (cover) recommended.push(cover);
    function homeView() {
      filteredPhotos = recommended;
      visibleCount = Math.max(pageSize, history.state?.photomiCount || 0);
      layout();
      if (history.state?.photomiScroll) requestAnimationFrame(() => scrollTo(0,history.state.photomiScroll));
    }
    form.addEventListener("submit", () => { if (choice("q").value.trim()) tracked("search"); });
    $("#load-more").addEventListener("click", () => {
      const first = filteredPhotos[visibleCount];
      visibleCount += pageSize;
      layout();
      tiles.get(first?.id)?.querySelector("a")?.focus({preventScroll:true});
      tracked("home_load_more");
    });
    window.addEventListener("popstate",homeView);
    homeView();
    return;
  }
  const blankLabels = new Map(["country", "city", "trip"].map(key => [
    key, choice(key).options[0]?.text || (ja ? "すべて" : "All")
  ]));

  // Preserve legacy custom: URLs while presenting one option per bilingual concept.
  const tagKeys = new Map();
  const canonical = value => tagKeys.get(text(value)) || value;
  for (const [key,labels] of Object.entries(data.tags)) {
    for (const name of [key,...values(labels),...(data.aliases?.tags?.[key] || [])]) tagKeys.set(text(name),key);
  }
  for (const photo of photos) {
    for (const tag of photo.extraTags || []) {
      const key = values(tag).map(name => tagKeys.get(text(name))).find(Boolean) || "custom:"+tag.en;
      for (const name of [...values(tag),"custom:"+tag.en]) tagKeys.set(text(name),key);
    }
  }
  const photoTags = new Map(photos.map(p => [p.id,new Set([...(p.tags || []),...(p.extraTags || []).map(tag => "custom:"+tag.en)].map(canonical))]));
  const tagSelect = choice("tag");
  const optionsSeen = new Set();
  for (const option of Array.from(tagSelect.options)) {
    const key = canonical(option.value);
    if (optionsSeen.has(key)) option.remove();
    else { option.value = key; optionsSeen.add(key); }
  }
  const photoArea = photo => data.areas[photo.id];
  const searchIndex = new Map();
  for (const photo of photos) {
    const terms = [photo.id, photo.slug, photo.country, ...(data.terms?.[photo.id] || []), ...values(data.countries[photo.country]), ...values(photoArea(photo))];
    if (photo.country === "US") terms.push("USA", "United States of America", "米国");
    for (const key of ["title", "description", "alt", "city", "region", "place", "animal", "story"]) {
      terms.push(...values(photo[key]));
    }
    for (const key of ["categories", "moods", "tags"]) {
      for (const id of photo[key] || []) terms.push(id, ...values(data[key]?.[id]));
    }
    for (const tag of photo.extraTags || []) terms.push(...values(tag));
    terms.push(...(data.aliases?.trips?.[photo.trip] || []));
    for (const tag of photo.tags || []) terms.push(...(data.aliases?.tags?.[tag] || []));
    searchIndex.set(photo.id, text(terms.filter(Boolean).join(" ")));
  }

  function inArea(photo, area) {
    if (!area) return true;
    if (!photo.country) return false;
    return area === "japan" || area === "domestic" ? photo.country === "JP" : photo.country !== "JP";
  }
  function setOptions(key, entries, selected) {
    const select = choice(key);
    const options = [...entries].sort((a, b) => collator.compare(a[1], b[1]));
    select.replaceChildren(new Option(blankLabels.get(key), ""), ...options.map(([value, label]) => new Option(label, value)));
    select.value = entries.has(selected) ? selected : "";
    select.disabled = !entries.size;
  }
  function places(wantedCountry, wantedCity, wantedTrip = choice("trip").value) {
    const inRegion = photos.filter(photo => inArea(photo, choice("area").value));
    const countries = new Map();
    for (const photo of inRegion) {
      if (photo.country) countries.set(photo.country, data.countries[photo.country]?.en || photo.country);
    }
    setOptions("country", countries, wantedCountry);
    const country = choice("country").value;
    const availableTrips = new Map();
    const regionPhotos = inRegion.filter(photo => !country || country === photo.country);
    for (const photo of regionPhotos) {
      if (photo.trip) availableTrips.set(photo.trip, data.trips[photo.trip]?.en || photo.trip);
    }
    setOptions("trip", availableTrips, wantedTrip);
    const trip = choice("trip").value;
    const cities = new Map();
    for (const photo of inRegion) {
      const name = photoArea(photo)?.en;
      if (name && (!country || photo.country === country) && (!trip || trip === photo.trip)) cities.set(name, name);
    }
    setOptions("city", cities, wantedCity);
  }
  function checks(name) {
    return Array.from(form.querySelectorAll('input[name="' + name + '"]:checked'));
  }
  function selections() {
    const state = Object.fromEntries(fields.map(key => [key, choice(key).value.trim()]));
    for (const key of groups) state[key] = checks(key).map(input => input.value);
    return state;
  }
  function writeURL(replace) {
    const url = new URL(location.href);
    const state = selections();
    for (const key of [...fields, ...groups, "sort", "latest"]) url.searchParams.delete(key);
    for (const key of fields) if (state[key]) url.searchParams.set(key, state[key]);
    for (const key of groups) for (const value of state[key]) url.searchParams.append(key, value);
    url.searchParams.delete("favorites");
    if (favoritesOnly) url.searchParams.set("favorites","1");
    if (explicitSort || sort.value !== "curated") url.searchParams.set("sort", sort.value);
    if (url.href === location.href) return false;
    if (replace) history.replaceState(history.state, "", url);
    else history.pushState(null, "", url);
    document.dispatchEvent(new Event("photomi:filters"));
    return true;
  }
  function restore() {
    clearTimeout(inputTimer);
    typingEntry = false;
    const query = new URLSearchParams(location.search);
    form.reset();
    for (const key of fields) choice(key).value = query.get(key) || "";
    choice("tag").value = canonical(query.get("tag") || "");
    places(query.get("country"), query.get("city"), query.get("trip"));
    favoritesOnly = !!favoriteToggle && query.get("favorites") === "1";
    for (const key of groups) {
      const checked = new Set(query.getAll(key));
      for (const input of form.querySelectorAll('input[name="' + key + '"]')) input.checked = checked.has(input.value);
    }
    const value = query.get("sort") || (query.get("latest") === "1" ? "new" : "");
    explicitSort = Array.from(sort.options).some(option => option.value === value);
    sort.value = explicitSort ? value : "curated";
    lastConfirmed = text(choice("q").value);
    visibleCount = Math.max(pageSize, history.state?.photomiCount || 0);
    closePanel();
    render();
    if (history.state?.photomiScroll) requestAnimationFrame(() => scrollTo(0, history.state.photomiScroll));
  }
  function matches(photo, state, words) {
    const query = text(state.q);
    const exactTrip = Object.entries(data.aliases?.trips || {}).find(([,aliases]) => aliases.some(alias => text(alias) === query));
    const exactTag = Object.entries(data.aliases?.tags || {}).find(([,aliases]) => aliases.some(alias => text(alias) === query));
    const wordMatches = word => {
      const trip = Object.entries(data.aliases?.trips || {}).find(([,aliases]) => aliases.some(alias => text(alias) === word));
      return trip ? photo.trip === trip[0] : searchIndex.get(photo.id).includes(word);
    };
    return (!favoritesOnly || window.photomiFavorites?.has(photo.id)) &&
      state.motif.every(tag => photo.tags.includes(tag)) &&
      inArea(photo, state.area) &&
      (!state.country || photo.country === state.country) &&
      (!state.city || photoArea(photo)?.en === state.city) &&
      (!state.trip || photo.trip === state.trip) &&
      (!state.year || photo.captureDate?.startsWith(state.year)) &&
      (!state.tag || photoTags.get(photo.id).has(state.tag)) &&
      (!state.cat.length || state.cat.some(id => photo.categories?.includes(id))) &&
      (!state.mood.length || state.mood.some(id => photo.moods?.includes(id))) &&
      (exactTrip ? photo.trip === exactTrip[0] : exactTag ? photoTags.get(photo.id).has(canonical(exactTag[0])) : words.every(wordMatches));
  }
  function compare(a, b) {
    if (sort.value === "title") return collator.compare(local(a.title), local(b.title));
    if (sort.value === "featured" && !!a.featured !== !!b.featured) return Number(!!b.featured) - Number(!!a.featured);
    if (sort.value === "date") {
      const delta = (b.captureDate || "").localeCompare(a.captureDate || "");
      if (delta) return delta;
    }
    return (b.publishedAt || "").localeCompare(a.publishedAt || "");
  }
  function layout() {
    // Move the existing image elements so that the browser can reuse loaded sources.
    const n = small.matches ? 2 : 3;
    while (columns.length < n) {
      const column = document.createElement("div");
      column.className = "masonry-col";
      grid.append(column);
      columns.push(column);
    }
    const fragments = Array.from({length: n}, () => document.createDocumentFragment());
    const heights = Array(n).fill(0);
    const visible = filteredPhotos.slice(0, visibleCount);
    for (const [index, photo] of visible.entries()) {
      drops.forEach((card, rank) => {
        if (index !== Math.min(slots[rank], visible.length - 1)) return;
        const col = heights.indexOf(Math.min(...heights));
        card.dataset.slot = String(rank + 1);
        card.dataset.position = String(index + 1);
        fragments[col].append(card);
        heights[col] += 1;
      });
      if (capsuleCard && index === Math.min(5, visible.length-1)) {
        const col = heights.indexOf(Math.min(...heights));
        fragments[col].append(capsuleCard);
        heights[col] += 1.15;
      }
      const tile = tiles.get(photo.id);
      if (!tile) continue;
      const column = heights.indexOf(Math.min(...heights));
      fragments[column].append(tile);
      heights[column] += (photo.height && photo.width ? photo.height / photo.width : 1) + 0.045;
    }
    columns.forEach((column, i) => {
      column.hidden = i >= n;
      column.replaceChildren(...(i < n ? [fragments[i]] : []));
    });
    $("#load-more").hidden = visibleCount >= filteredPhotos.length;
    if (drops.length) document.dispatchEvent(new Event("photomi:drops"));
  }
  function rank(photo) {
    return frontOrder.get(photo.id) ?? frontOrder.get(photo.slug) ?? Number.MAX_SAFE_INTEGER;
  }
  function addChip(label, remove) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip active-chip";
    chip.textContent = label + " ×";
    chip.setAttribute("aria-label", (ja ? "解除：" : "Remove ") + label);
    chip.addEventListener("click", () => {
      remove();
      change();
      tracked("filter_remove");
      const target = $("#active-filters button") || choice("q");
      target.focus({preventScroll: true});
    });
    $("#active-filters").append(chip);
  }
  function render() {
    const state = selections();
    const words = text(state.q).split(/\s+/u).filter(Boolean);
    const filtered = fields.some(key => !!state[key]) || groups.some(key => state[key].length);
    const customized = filtered || explicitSort || favoritesOnly;
    filteredPhotos = photos.filter(photo => matches(photo, state, words));
    if (sort.value === "curated" && frontOrder.size) filteredPhotos.sort((a, b) => rank(a) - rank(b));
    else filteredPhotos.sort(compare);
    layout();

    if (favoriteToggle) favoriteToggle.setAttribute("aria-pressed", String(favoritesOnly));
    $(".favorite-note").hidden = !favoritesOnly;
    for (const a of document.querySelectorAll("[data-gallery-link]")) {
      const target = new URL(a.href);
      target.search = location.search;
      a.href = target.href;
    }
    const amount = filteredPhotos.length;
    $("#result-count").textContent = ja ? amount + "作品" : amount + (amount === 1 ? " photograph" : " photographs");
    $("#no-results").hidden = amount !== 0;
    $(".gallery-toolbar").hidden = isHome && !customized;
    $("#reset-filters").hidden = !customized;
    $("#active-filters").replaceChildren();
    for (const key of fields) {
      if (!state[key]) continue;
      const input = choice(key);
      const label = key === "q" ? input.value : input.selectedOptions[0]?.textContent;
      addChip(label || state[key], () => {
        input.value = "";
        if (key === "q") lastConfirmed = "";
        if (key === "area" || key === "country" || key === "trip") places(choice("country").value, choice("city").value);
      });
    }
    for (const key of groups) {
      const dictionary = key === "cat" ? data.categories : key === "motif" ? data.tags : data.moods;
      for (const input of checks(key)) addChip(local(dictionary[input.value]) || input.value, () => {input.checked = false;});
    }
    const pressed = {
      all: !customized,
      latest: explicitSort && sort.value === "new",
      destinations: !!(state.area || state.country || state.city || state.trip),
      subjects: !!state.cat.length,
      moods: !!state.mood.length,
      advanced: !!(state.year || state.tag || state.motif.length)
    };
    for (const button of $$("button[data-action],button[data-panel]")) {
      const on = !!pressed[button.dataset.action || button.dataset.panel];
      button.classList.toggle("is-active", on);
      if (button.dataset.action) button.setAttribute("aria-pressed", String(on));
    }
  }
  function change() {
    clearTimeout(inputTimer);
    typingEntry = false;
    visibleCount = pageSize;
    writeURL(false);
    render();
  }
  function reset() {
    closePanel();
    form.reset();
    places("", "");
    favoritesOnly = false;
    sort.value = "curated";
    explicitSort = false;
    lastConfirmed = "";
    const changed = $("#reset-filters").hidden === false;
    change();
    if (changed) tracked("filter_reset");
  }
  function closePanel(refocus = false) {
    for (const panel of panels) panel.hidden = true;
    for (const button of buttons) button.setAttribute("aria-expanded", "false");
    if (refocus) openButton?.focus({preventScroll: true});
    openButton = null;
  }
  for (const button of buttons) {
    button.addEventListener("click", () => {
      const panel = panels.find(item => item.dataset.filterPanel === button.dataset.panel);
      const wasOpen = panel && !panel.hidden;
      closePanel();
      if (!panel || wasOpen) return;
      panel.hidden = false;
      button.setAttribute("aria-expanded", "true");
      openButton = button;
    });
  }
  document.addEventListener("pointerdown", event => {
    if (openButton && !event.target.closest("[data-filter-panel],button[data-panel]")) closePanel();
  });
  document.addEventListener("focusin", event => {
    if (openButton && !form.contains(event.target)) closePanel();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && openButton) {
      event.preventDefault();
      closePanel(true);
    }
  });
  $('[data-action="all"]').addEventListener("click", reset);
  $("#reset-filters").addEventListener("click", reset);
  $("[data-clear]").addEventListener("click", reset);
  $('[data-action="latest"]').addEventListener("click", () => {
    closePanel();
    const changed = !explicitSort || sort.value !== "new";
    sort.value = "new";
    explicitSort = true;
    change();
    if (changed) tracked("sort/new");
  });
  sort.addEventListener("change", () => {
    explicitSort = true;
    change();
    tracked("sort/" + sort.value);
  });
  form.addEventListener("change", event => {
    const input = event.target;
    const name = input.name;
    if (name === "q" || ![...fields, ...groups].includes(name)) return;
    if (name === "area" || name === "country" || name === "trip") places(choice("country").value, choice("city").value);
    change();
    // An arbitrary city name or a freeform studio tag never enters an analytics path.
    const value = !input.value ? "all" : ["city", "tag"].includes(name) ? "selected" : input.value;
    const toggle = groups.includes(name) ? (input.checked ? "/on" : "/off") : "";
    tracked("filter_apply/" + name + "/" + value + toggle);
  });

  const search = choice("q");
  function searchNow() {
    clearTimeout(inputTimer);
    visibleCount = pageSize;
    if (writeURL(typingEntry)) typingEntry = true;
    render();
  }
  function queueSearch() {
    clearTimeout(inputTimer);
    if (!composing) inputTimer = setTimeout(searchNow, 180);
  }
  function confirmSearch() {
    if (composing) return;
    searchNow();
    const term = text(search.value);
    if (term && term !== lastConfirmed) tracked("search");
    lastConfirmed = term;
    typingEntry = false;
  }
  search.addEventListener("input", queueSearch);
  search.addEventListener("compositionstart", () => {composing = true; clearTimeout(inputTimer);});
  search.addEventListener("compositionend", () => {composing = false; queueSearch();});
  search.addEventListener("change", confirmSearch);
  form.addEventListener("submit", event => {
    event.preventDefault();
    confirmSearch();
    closePanel();
  });
  $("#load-more").addEventListener("click", () => {
    const first = filteredPhotos[visibleCount];
    visibleCount += pageSize;
    layout();
    if (first) tiles.get(first.id)?.querySelector("a")?.focus({preventScroll: true});
  });
  favoriteToggle?.addEventListener("click", () => {
    favoritesOnly = !favoritesOnly;
    change();
    if (favoritesOnly) tracked("cta/favorites");
  });
  document.addEventListener("photomi:favorites", render);
  window.addEventListener("popstate", restore);
  for (const key of ["year", "tag"]) choice(key).disabled = choice(key).options.length < 2;
  restore();
})();

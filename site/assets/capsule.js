(() => {
  "use strict";
  const pool = JSON.parse(document.getElementById("capsule-data").textContent);
  const machine = document.querySelector(".photo-capsule-machine");
  const handle = machine.querySelector(".capsule-handle");
  const action = document.getElementById("capsule-action");
  const result = document.getElementById("capsule-result");
  const status = document.getElementById("capsule-status");
  const ja = document.documentElement.lang === "ja";
  const turn = action.textContent;
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let state = "idle", previous = "", timer, recent = [];
  try { previous = localStorage.getItem("photomi.lastCapsule") || ""; } catch {}
  try {
    const saved = JSON.parse(sessionStorage.getItem("photomi.recentCapsules") || "[]");
    if (Array.isArray(saved)) recent = saved.filter(id => pool.some(p => p.id === id)).slice(-3);
  } catch {}
  function control(next, caption, locked) {
    state = next;
    handle.disabled = locked;
    action.setAttribute("aria-disabled", String(locked));
    action.textContent = caption;
  }
  function later(fn, ms) { timer = setTimeout(fn, motion.matches ? 0 : ms); }
  function draw() {
    if (!["idle", "revealed"].includes(state) || !pool.length) return;
    const repeat = state === "revealed";
    const eligible = pool.length > 1 ? pool.filter(p => p.id !== previous) : pool;
    const fresh = eligible.filter(p => !recent.includes(p.id));
    const choices = fresh.length ? fresh : eligible;
    const photo = choices[Math.floor(Math.random() * choices.length)];
    machine.querySelector(".prize-photo").src = photo.thumb;
    result.hidden = true;
    action.classList.add("primary");
    control("turning", ja ? "回転中…" : "Turning…", true);
    action.focus({preventScroll:true});
    // On redraw, keep the same action visible after the previous result collapses.
    if (repeat && (action.getBoundingClientRect().top < 0 || action.getBoundingClientRect().bottom > innerHeight)) {
      action.scrollIntoView({block:"nearest",behavior:"instant"});
    }
    machine.dataset.phase = "turning";
    status.textContent = ja ? "ハンドルが回っています。" : "The handle is turning.";
    window.photomiEvent?.(repeat ? "capsule_redraw" : "capsule_draw");
    later(() => {
      machine.dataset.phase = "dispensing";
      later(() => {
        reveal(photo);
      }, 700);
    }, 850);
  }
  function reveal(photo) {
    control("opening", ja ? "開封中…" : "Opening…", true);
    machine.dataset.phase = "opening";
    previous = photo.id;
    try { localStorage.setItem("photomi.lastCapsule", previous); } catch {}
    recent = [...recent.filter(id => id !== photo.id), photo.id].slice(-3);
    try { sessionStorage.setItem("photomi.recentCapsules", JSON.stringify(recent)); } catch {}
    later(() => {
      machine.dataset.phase = "revealed";
      result.querySelector("h2").textContent = photo.title;
      result.querySelector(".capsule-place").textContent = photo.location;
      document.getElementById("capsule-image").innerHTML = photo.image;
      for (const key of ["detail", "related"]) {
        const link = document.getElementById("capsule-" + key);
        link.href = photo.url + (key === "related" ? "#related" : "");
        link.dataset.event = "capsule_" + key + "/" + photo.id;
      }
      result.querySelector(".capsule-description").textContent = photo.description;
      const save = document.getElementById("capsule-save");
      save.dataset.save = photo.id;
      save.dataset.title = photo.title;
      document.dispatchEvent(new Event("photomi:capsule-result"));
      result.hidden = false;
      status.textContent = ja ? "写真が届きました。" : "A photograph has been revealed.";
      action.classList.remove("primary");
      window.photomiEvent?.("capsule_open/" + photo.id);
      control("revealed", ja ? "もう一度回す" : "Spin again", false);
      result.focus({preventScroll:true});
      // Reveal the upper edge without jumping past the photograph or the machine.
      const top = result.getBoundingClientRect().top;
      if (top > innerHeight - 90) window.scrollBy({top:Math.min(top-innerHeight*.5,innerHeight*.5),
        behavior:motion.matches ? "instant" : "smooth"});
    }, 550);
  }
  handle.addEventListener("click", draw);
  action.addEventListener("click", draw);

  window.addEventListener("pagehide", () => {
    clearTimeout(timer);
    machine.dataset.phase = "idle";
    result.hidden = true;
    status.textContent = "";
    action.classList.add("primary");
    control("idle", turn, !pool.length);
  });
  if (!pool.length) {
    action.disabled = handle.disabled = true;
    status.textContent = ja ? "作品を準備しています。" : "Photographs are being prepared.";
  }
})();

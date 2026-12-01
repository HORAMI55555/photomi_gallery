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
  let state = "idle", previous = "", timer;
  try { previous = localStorage.getItem("photomi.lastCapsule") || ""; } catch {}
  function control(next, caption, locked) {
    state = next;
    handle.disabled = locked;
    action.setAttribute("aria-disabled", String(locked));
    action.textContent = caption;
  }
  function later(fn, ms) { timer = setTimeout(fn, motion.matches ? 0 : ms); }
  function draw() {
    if (!["idle", "revealed"].includes(state) || !pool.length) return;
    action.focus({preventScroll:true});
    const repeat = state === "revealed";
    const eligible = pool.length > 1 ? pool.filter(p => p.id !== previous) : pool;
    const photo = eligible[Math.floor(Math.random() * eligible.length)];
    machine.querySelector(".prize-photo").src = photo.thumb;
    result.hidden = true;
    control("turning", turn, true);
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
    control("opening", turn, true);
    machine.dataset.phase = "opening";
    previous = photo.id;
    try { localStorage.setItem("photomi.lastCapsule", previous); } catch {}
    later(() => {
      machine.dataset.phase = "revealed";
      result.querySelector("h2").textContent = photo.title;
      result.querySelector("p").textContent = photo.location;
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
      status.textContent = photo.title;
      document.getElementById("capsule-detail").focus({preventScroll:true});
      result.scrollIntoView({block:"nearest",behavior:motion.matches ? "instant" : "smooth"});
      window.photomiEvent?.("capsule_open/" + photo.id);
      control("revealed", ja ? "もう一度回す" : "Spin again", false);
    }, 550);
  }
  handle.addEventListener("click", draw);
  action.addEventListener("click", draw);

  window.addEventListener("pagehide", () => {
    clearTimeout(timer);
    machine.dataset.phase = "idle";
    result.hidden = true;
    status.textContent = "";
    control("idle", turn, !pool.length);
  });
  if (!pool.length) {
    action.disabled = handle.disabled = true;
    status.textContent = ja ? "作品を準備しています。" : "Photographs are being prepared.";
  }
})();

// ZombieOutbreak: the browser game.
// All the rules live in Python (zombie/game.py), run in the browser by Pyodide.
// This file draws the campus, animates what Python reports and handles clicks.

const PY_FILES = [
  "zombie/__init__.py", "zombie/campus.py", "zombie/simulation.py", "zombie/events.py",
  "zombie/strategy.py", "zombie/debrief.py", "zombie/game.py", "zombie/web_api.py", "data/campus.json", "data/events.json", "data/levels.json",
];
const SVG = "http://www.w3.org/2000/svg";
const OFFSET = { x: 40, y: 50 };      // shift campus.json coordinates into the map
const AUTO_MS = 4000;                 // one hour in "Auto play" mode
const BITE_MS = 900;                  // how long a bite takes to travel along a road
const SAVE_KEY = "zombieoutbreak-stars";
const STRATEGY_COLORS = ["#d0101e", "#8d8d8d", "#8ee59e"];

let api = null;
let campus = null;
let nodes = {};                       // id -> building data
const byId = {};                      // id -> SVG group
let levels = [];                      // the campaign, from data/levels.json
let game = { phase: "loading", level: null, snap: null, hidden: new Set(), timer: null, beat: null, busy: false, armed: false };

const $ = (id) => document.getElementById(id);

// ---------- Startup ----------

async function boot() {
  const pyodide = await loadPyodide();
  $("loading-text").textContent = "Digging up the graph library...";
  await pyodide.loadPackage(new URL("web/vendor/networkx-3.3-py3-none-any.whl", location.href).href);
  $("loading-text").textContent = "Waking the dead...";
  const home = "/home/pyodide/";
  pyodide.FS.mkdirTree(home + "zombie");
  pyodide.FS.mkdirTree(home + "data");
  for (const path of PY_FILES) {
    pyodide.FS.writeFile(home + path, await (await fetch(path)).text());
  }
  pyodide.runPython(`import os, sys\nos.chdir("${home}")\nsys.path.insert(0, "${home}")`);
  api = pyodide.pyimport("zombie.web_api");
  campus = JSON.parse(api.campus());
  nodes = Object.fromEntries(campus.nodes.map((n) => [n.id, n]));
  levels = JSON.parse(api.levels());
  drawMap();
  game.level = levels[0];
  newNight();
  $("loading").classList.add("hidden");
  renderDossier();
  showLevels();
}

// ---------- Drawing the map ----------

function el(name, attrs = {}, parent = null) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}
const pos = (id) => ({ x: nodes[id].x + OFFSET.x, y: nodes[id].y + OFFSET.y });
const size = (id) => 14 + nodes[id].students / 14;

function drawMap() {
  const svg = $("map");
  svg.innerHTML = "";
  drawDefs(svg);
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#ground)", class: "frame" }, svg);
  el("rect", { id: "dawn", x: 0, y: 0, width: 1000, height: 720, fill: "url(#dawnSky)", opacity: 0, class: "frame" }, svg);
  const moon = el("g", { id: "moon" }, svg);
  el("circle", { cx: 905, cy: 70, r: 70, fill: "url(#moonGlow)" }, moon);
  el("circle", { cx: 905, cy: 70, r: 30, fill: "#efe6cf" }, moon);
  el("circle", { cx: 893, cy: 62, r: 6, fill: "#d8ccb0" }, moon);
  el("circle", { cx: 915, cy: 82, r: 4, fill: "#d8ccb0" }, moon);
  drawBats(svg);
  el("rect", { id: "fence", x: 18, y: 18, width: 964, height: 684, rx: 26, fill: "none",
               stroke: "#2b2622", "stroke-width": 3, "stroke-dasharray": "2 9" }, svg);
  drawScenery(svg);

  el("g", { id: "zones" }, svg);
  const zoneNames = { entrance: [430, 95], academic: [110, 170], "campus life": [735, 300],
                      dorms: [900, 215], sports: [520, 705] };
  for (const [name, [x, y]] of Object.entries(zoneNames)) {
    el("text", { x, y, class: "zone-name", "text-anchor": "middle" }, $("zones")).textContent = name.toUpperCase();
  }

  const roads = el("g", { id: "roads" }, svg);
  for (const [a, b] of campus.edges) {
    const A = pos(a), B = pos(b);
    const g = el("g", { "data-edge": `${a}|${b}` }, roads);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-line" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-blood", visibility: "hidden" }, g);
    el("text", { x: (A.x + B.x) / 2, y: (A.y + B.y) / 2, class: "road-x", visibility: "hidden" }, g).textContent = "✖";
  }

  const layer = el("g", { id: "buildings" }, svg);
  campus.nodes.forEach((n, i) => drawBuilding(layer, n.id, i));
  el("g", { id: "effects" }, svg);

  el("ellipse", { cx: 300, cy: 520, rx: 420, ry: 110, fill: "url(#fog)", class: "fog", "pointer-events": "none" }, svg);
  el("ellipse", { cx: 760, cy: 260, rx: 380, ry: 90, fill: "url(#fog)", class: "fog two", "pointer-events": "none" }, svg);
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#vignette)", "pointer-events": "none", class: "frame" }, svg);
}

function drawDefs(svg) {
  el("defs", {}, svg).innerHTML = `
    <radialGradient id="ground" cx="50%" cy="40%" r="75%">
      <stop offset="0" stop-color="#17171d"/><stop offset=".6" stop-color="#0d0d11"/><stop offset="1" stop-color="#050507"/>
    </radialGradient>
    <linearGradient id="dawnSky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ff9a5a" stop-opacity=".55"/><stop offset=".5" stop-color="#6b4a7a" stop-opacity=".25"/><stop offset="1" stop-color="#1b2540" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="moonGlow"><stop offset="0" stop-color="rgba(239,230,207,.35)"/><stop offset="1" stop-color="rgba(239,230,207,0)"/></radialGradient>
    <radialGradient id="bloodAura"><stop offset="0" stop-color="rgba(255,30,40,.55)"/><stop offset=".55" stop-color="rgba(208,16,30,.18)"/><stop offset="1" stop-color="rgba(208,16,30,0)"/></radialGradient>
    <radialGradient id="fog"><stop offset="0" stop-color="rgba(190,190,210,.10)"/><stop offset="1" stop-color="rgba(190,190,210,0)"/></radialGradient>
    <radialGradient id="vignette" cx="50%" cy="50%" r="70%"><stop offset=".6" stop-color="rgba(0,0,0,0)"/><stop offset="1" stop-color="rgba(0,0,0,.75)"/></radialGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="glow-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
}

function drawBats(svg) {
  const g = el("g", { class: "bats", "pointer-events": "none" }, svg);
  [[0, 0], [30, 14], [-22, 22]].forEach(([dx, dy], i) => {
    const bat = el("path", { d: "M0 0 q6 -7 12 0 q3 -3 4 0 q1 -3 4 0 q6 -7 12 0 q-8 4 -16 6 q-8 -2 -16 -6z",
                             class: "bat", style: `animation-delay:${i * 0.6}s`, transform: `translate(${dx} ${dy})` }, g);
    bat.setAttribute("fill", "#0a0a0d");
  });
}

function drawScenery(svg) {
  const g = el("g", { opacity: 0.9 }, svg);
  for (const [x, y, s] of [[60, 80, 1], [250, 70, .8], [985, 575, .9], [40, 690, 1.1], [960, 640, 1], [400, 700, .8], [780, 150, .7]]) {
    el("path", { d: `M${x} ${y} l0 -${34 * s} M${x} ${y - 20 * s} l-${12 * s} -${12 * s} M${x} ${y - 26 * s} l${11 * s} -${13 * s} M${x - 6 * s} ${y - 26 * s} l-${5 * s} -${8 * s}`,
                 stroke: "#25211d", "stroke-width": 3 * s, "stroke-linecap": "round", fill: "none" }, g);
  }
  for (const [x, y] of [[820, 690], [850, 696], [880, 688], [835, 670], [865, 674]]) {
    el("path", { d: `M${x - 7} ${y} v-14 a7 7 0 0 1 14 0 v14 z`, fill: "#26242b", stroke: "#34313a" }, g);
  }
}

function drawBuilding(layer, id, index) {
  const { x, y } = pos(id);
  const s = size(id);
  const g = el("g", { class: "building", transform: `translate(${x} ${y})`, "data-id": id }, layer);
  const inner = el("g", { class: "house" }, g);
  el("circle", { r: s * 2.4, class: "aura" }, inner);
  el("rect", { x: -s, y: -s * 0.6, width: 2 * s, height: 1.3 * s, rx: 2, class: "body" }, inner);
  el("polygon", { points: `${-s - 4},${-s * 0.6} 0,${-s * 1.35} ${s + 4},${-s * 0.6}`, class: "roof" }, inner);
  const cols = [-s * 0.62, s * 0.22], rows = [-s * 0.32, s * 0.2];
  rows.forEach((wy, r) => cols.forEach((wx, c) => {
    const dark = (index + r * 2 + c) % 5 === 0;
    el("rect", { x: wx, y: wy, width: s * 0.4, height: s * 0.32, class: "win", style: dark ? "opacity:.15" : "" }, inner);
  }));
  el("rect", { x: -s - 6, y: -4, width: 2 * s + 12, height: 7, class: "plank", transform: "rotate(-14)" }, inner);
  el("rect", { x: -s - 6, y: -4, width: 2 * s + 12, height: 7, class: "plank", transform: "rotate(14)" }, inner);
  el("g", { class: "pips", transform: `translate(0 ${-s * 1.35 - 10})` }, g);
  el("text", { y: -s * 1.55, class: "zed" }, g).textContent = "🧟";
  el("text", { y: s * 0.7 + 16, class: "name" }, g).textContent = nodes[id].name;
  el("text", { y: s * 0.7 + 29, class: "count" }, g).textContent = `${nodes[id].students} students`;
  el("title", {}, g).textContent = `${nodes[id].name} · ${nodes[id].students} students · click to barricade`;
  g.addEventListener("click", () => onBuildingClick(id));
  byId[id] = g;
}

// ---------- Levels and stars ----------

function loadStars() {
  try { return JSON.parse(localStorage.getItem(SAVE_KEY)) || {}; } catch { return {}; }
}
function saveStars(id, stars) {
  const all = loadStars();
  all[id] = Math.max(all[id] || 0, stars);
  try { localStorage.setItem(SAVE_KEY, JSON.stringify(all)); } catch { /* private mode: no saving */ }
}
const starsFor = (pct, goal) => (pct >= goal + 30 ? 3 : pct >= goal + 15 ? 2 : pct >= goal ? 1 : 0);
const starText = (n) => "★".repeat(n) + "☆".repeat(3 - n);

function showLevels() {
  stopAuto();
  const stars = loadStars();
  const list = $("level-list");
  list.innerHTML = "";
  levels.forEach((level, i) => {
    const open = i === 0 || stars[levels[i - 1].id] > 0;
    const card = document.createElement("button");
    card.className = "level-card";
    card.disabled = !open;
    card.innerHTML = `<span class="lv-name">${open ? "" : "🔒 "}${level.name}</span>
      <span class="lv-map">${level.map} · ${level.rules.dawn} hours · goal ${level.goal}%</span>
      <span class="lv-stars">${starText(stars[level.id] || 0)}</span>`;
    card.onclick = () => { Sound.start(); $("levels").classList.add("hidden"); startLevel(level); };
    list.appendChild(card);
  });
  $("end").classList.add("hidden");
  $("levels").classList.remove("hidden");
}

function startLevel(level) {
  game.level = level;
  newNight();
  $("lesson-map").textContent = `${level.map} · ${level.rules.dawn} hours until dawn`;
  $("lesson-title").textContent = level.name;
  $("lesson-text").textContent = level.lesson;
  $("lesson-goal").textContent = `Win: keep ${level.goal}% of the students human.`;
  $("note").replaceWith(noteElement(level.note, "note"));
  markNoteFound(level.id);
  $("lesson").classList.remove("hidden");
}

// ---------- The story: one piece of evidence per level ----------

const NOTES_KEY = "zombieoutbreak-notes";

function noteElement(note, id = "") {
  const box = document.createElement("div");
  if (id) box.id = id;
  if (!note) { box.className = "hidden-page"; return box; }
  box.className = `note ${note.kind}`;
  const add = (text, cls = "") => {
    const p = document.createElement("p");
    p.textContent = text;
    if (cls) p.className = cls;
    box.appendChild(p);
  };
  add(note.title, "note-title");
  note.lines.forEach((line) => add(line));
  add(`💡 ${note.hint}`, "note-hint");
  return box;
}

function foundNotes() {
  try { return new Set(JSON.parse(localStorage.getItem(NOTES_KEY)) || []); } catch { return new Set(); }
}

function markNoteFound(id) {
  const found = foundNotes();
  found.add(id);
  try { localStorage.setItem(NOTES_KEY, JSON.stringify([...found])); } catch { /* no storage */ }
  renderDossier(found);
}

function renderDossier(found = foundNotes()) {
  const box = $("dossier");
  box.innerHTML = "";
  levels.forEach((level) => {
    if (!level.note) return;
    if (found.has(level.id)) box.appendChild(noteElement(level.note));
    else {
      const p = document.createElement("p");
      p.className = "locked";
      p.textContent = `🔒 ${level.name}: not found yet`;
      box.appendChild(p);
    }
  });
}

function showEnding() {
  $("end").classList.add("hidden");
  $("ending").classList.remove("hidden");
  Sound.scream(0.2, 0.12);
  lightning();
}

// Show only this level's buildings, and zoom the map on them.
function frameLevel() {
  const ids = Object.keys(game.snap.status);
  const inLevel = new Set(ids);
  for (const id of Object.keys(nodes)) byId[id].classList.toggle("offmap", !inLevel.has(id));
  for (const g of document.querySelectorAll("[data-edge]")) {
    const [a, b] = g.dataset.edge.split("|");
    g.classList.toggle("offmap", !(inLevel.has(a) && inLevel.has(b)));
  }
  const whole = ids.length === campus.nodes.length;
  $("zones").classList.toggle("offmap", !whole);
  $("fence").classList.toggle("offmap", !whole);
  const setBox = (x, y, w, h) => {
    $("map").setAttribute("viewBox", `${x} ${y} ${w} ${h}`);
    // Ground and vignette follow the zoom; a wide margin covers any screen shape.
    document.querySelectorAll(".frame").forEach((r) => {
      r.setAttribute("x", x - w); r.setAttribute("y", y - h / 2);
      r.setAttribute("width", 3 * w); r.setAttribute("height", 2 * h);
    });
  };
  if (whole) { setBox(0, 0, 1000, 720); return; }
  const xs = ids.map((id) => pos(id).x), ys = ids.map((id) => pos(id).y);
  const pad = 90;
  const x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad - 30;
  const w = Math.max(...xs) - Math.min(...xs) + 2 * pad, h = Math.max(...ys) - Math.min(...ys) + 2 * pad + 30;
  setBox(x0, y0, w, h);
}

// ---------- Game flow ----------

function newNight() {
  stopAuto();
  clearTimeout(game.replayTimer);
  game.advice = null;
  $("twist").classList.add("hidden");
  $("board").classList.remove("blackout", "covered");
  game.snap = JSON.parse(api.new_night(Math.floor(Math.random() * 1e6), game.level.id));
  game.phase = "night";
  game.hidden = new Set();
  game.busy = false;
  $("log").innerHTML = "";
  $("compare").innerHTML = "";
  $("end").classList.add("hidden");
  $("board").classList.toggle("no-strength", game.level.rules.break_chance === 0);
  frameLevel();
  openReport("Before the first hour");
  say(game.snap.patient_zero
    ? `11 p.m. A zombie is loose in the ${nodes[game.snap.patient_zero].name}!`
    : "11 p.m. Someone was bitten on campus. Nobody knows where.", "bad");
  game.reportOpen = false;
  render();
}

function toggleAuto() {
  if (game.phase !== "night") return;
  Sound.start();
  if (game.timer) stopAuto();
  else { game.timer = setInterval(nextHour, AUTO_MS); nextHour(); }
  render();
}

function stopAuto() {
  clearInterval(game.timer);
  game.timer = null;
}

function onBuildingClick(id) {
  if (game.phase !== "night" || game.busy || !(id in game.snap.status)) return;   // off-map buildings are not part of this level
  Sound.start();
  if (game.armed) {
    // Medic-kit mode: cure the clicked building.
    const snap = JSON.parse(api.heal_building(id));
    game.armed = false;
    game.snap = snap;
    if (snap.result === "cured") {
      pulse(byId[id], "cured");
      Sound.cure();
      say(`💉 Cure administered at the ${nodes[id].name}. It's holding!`, "good");
    } else {
      toast(snap.result);
    }
    render();
    return;
  }
  const snap = JSON.parse(api.place_barricade(id));
  if (snap.result === "barricaded" || snap.result === "reinforced") {
    game.snap = snap;
    Sound.hammer();
    pulse(byId[id], "nailed");
    say(`${snap.result === "barricaded" ? "Barricade up at" : "Reinforced"} the ${nodes[id].name}.`);
    render();
  } else if (snap.result === "removed") {
    game.snap = snap;
    Sound.plank();
    say(`Planks taken back from the ${nodes[id].name}.`);
    render();
  } else {
    toast(snap.result);
  }
}

function onMedicKit() {
  /** Toggle the medic-kit armed state and re-render. */
  game.armed = !game.armed;
  render();
}

function nextHour() {
  if (game.phase !== "night" || game.busy) return;
  Sound.start();
  game.busy = true;                   // no clicks while the hour is animated
  setTimeout(() => { game.busy = false; render(); }, BITE_MS + 250);
  const snap = JSON.parse(api.next_hour());
  openReport(`Hour ${snap.hour} report`);
  const report = snap.report;
  game.snap = snap;

  if (snap.message) {
    Sound.radio();
    say(`📻 ${snap.message}`, "event");
    if (report.crowded) { setTimeout(() => Sound.crowd(), 450); pulse(byId[report.crowded], "crowd", 2600); }
  }
  if (report.warning) { Sound.radio(); say(`📻 ${report.warning}`, "event"); }
  if (report.kits_lost) say("💉 The Infirmary fell. The medic kits are lost.", "bad");
  if (report.twist) {
    say(`⚠ ${report.twist.text}`, "bad");
    setTimeout(() => showTwist(report.twist), BITE_MS + 150);
  }
  // Now and then on the big map: lightning and thunder.
  if (Object.keys(snap.status).length === campus.nodes.length && Math.random() < 0.18) lightning();

  // Buildings that turn: shake, flash, growl.
  if (report.turned.length) {
    Sound.growl();
    shake();
    report.turned.forEach((id) => { pulse(byId[id], "turning"); splatter(id); });
    const first = report.turned.includes(snap.patient_zero) && snap.hour === 1;
    say(first ? `Patient zero was in the ${nodes[snap.patient_zero].name}! It has turned.`
              : `${report.turned.map((id) => nodes[id].name).join(", ")} turned.`, "bad");
  }
  // Bites travel along the roads before the target looks infected.
  game.hidden = new Set(report.bites.map(([, to]) => to));
  report.bites.forEach(([from, to], i) => travel(from, to, i * 120));
  report.bites.slice(0, 3).forEach((_, i) => Sound.scream(BITE_MS / 1000 + i * 0.35, 0.08 - i * 0.015));
  setTimeout(() => { game.hidden = new Set(); render(); }, BITE_MS + report.bites.length * 120);
  if (report.bites.length) say(`Screams near the ${report.bites.map(([, to]) => nodes[to].name).join(", ")}.`, "bad");

  // Barricades under attack.
  report.attacks.slice(0, 4).forEach((pair, i) => {
    const target = pair.find((id) => id in snap.barricades || report.broken.includes(id)) || pair[1];
    setTimeout(() => { Sound.thud(); pulse(byId[target], "hit"); }, 200 + i * 180);
  });
  const hammered = [...new Set(report.attacks.map((pair) => pair.find((id) => id in snap.barricades)).filter(Boolean))];
  if (hammered.length) say(`🔨 Zombies hammer the barricade at the ${hammered.map((id) => nodes[id].name).join(", ")}. It holds${game.level.rules.break_chance === 0 ? "" : " for now"}.`);
  report.broken.forEach((id) => {
    setTimeout(() => { Sound.crack(); pulse(byId[id], "breaking"); }, 500);
    say(`The barricade at the ${nodes[id].name} broke!`, "bad");
  });
  if (report.new_planks) { setTimeout(() => Sound.plank(), 300); say("📦 A box of planks was dropped near the gate.", "good"); }

  render();
  heartbeat();
  if (!$("report-lines").children.length) say("A quiet hour. Too quiet.");
  game.reportOpen = false;
  if (snap.over) setTimeout(finish, BITE_MS + 400);
}

const TWIST_TITLES = { outbreak: "Second outbreak", open_door: "A door opens", cover_up: "Cover-up",
                       blackout: "Blackout", hunt: "The hunt" };

// The level's scripted surprise: a big banner, thunder, and the buildings it touched.
function showTwist(twist) {
  $("twist-title").textContent = TWIST_TITLES[twist.type] || "Something is wrong";
  $("twist-text").textContent = twist.text;
  $("twist").classList.remove("hidden");
  lightning();
  shake();
  Sound.scream(0.1, 0.1);
  if (twist.type === "blackout") {
    $("board").classList.remove("blackout");
    void $("board").offsetWidth;
    $("board").classList.add("blackout");
  }
  twist.nodes.forEach((id) => { pulse(byId[id], "turning", 1600); if (twist.type !== "open_door") splatter(id); });
  clearTimeout(showTwist.timer);
  showTwist.timer = setTimeout(() => $("twist").classList.add("hidden"), 4200);
  render();
}

function finish() {
  stopAuto();
  game.phase = "over";
  render();
  const { saved, total, hour, dawn, goal } = game.snap;
  const pct = Math.round((100 * saved) / total);
  // Use the star count computed by Python (Requirement 9.2); fall back to the
  // local starsFor only if the snapshot is missing the field (shouldn't happen).
  const stars = game.snap.stars ?? starsFor(pct, goal);
  const index = levels.indexOf(game.level);
  if (stars) saveStars(game.level.id, stars);
  stars ? Sound.win() : Sound.lose();
  $("end-kicker").textContent = hour >= dawn ? "Dawn breaks" : "The outbreak is over";
  $("end-title").textContent = stars ? "You held the line" : "The campus fell";
  $("end-text").textContent = `${pct}% of the students are still human (goal: ${goal}%). ` +
    (game.snap.patient_zero && game.level.rules.hidden ? `Patient zero was in the ${nodes[game.snap.patient_zero].name}.` : "");
  $("end-rank").textContent = starText(stars);
  const last = index === levels.length - 1;
  $("btn-onward").textContent = stars && !last ? "Next level ▶" : stars && last ? "Read the last page ▶" : "Levels";
  $("btn-onward").onclick = () => (stars && !last ? startLevel(levels[index + 1]) : stars && last ? showEnding() : showLevels());
  showDebrief();
  setTimeout(() => $("end").classList.remove("hidden"), 500);
}

// ---------- Dawn debrief ----------

// Draw the 3 curves (you, best defense, doing nothing) and the key moments.
function showDebrief() {
  const d = JSON.parse(api.dawn_debrief());
  game.debrief = d;
  const svg = $("chart");
  svg.innerHTML = "";
  const W = 440, H = 200, L = 34, R = 12, T = 10, B = 26;
  const hours = Math.max(d.mine.length, d.best.length, d.nothing.length) - 1;
  const x = (h) => L + ((W - L - R) * h) / Math.max(1, hours);
  const y = (v) => T + (H - T - B) * (1 - v / d.total);
  for (const pct of [0, 50, 100]) {
    el("line", { x1: L, x2: W - R, y1: y((d.total * pct) / 100), y2: y((d.total * pct) / 100), class: "axis" }, svg);
    el("text", { x: L - 6, y: y((d.total * pct) / 100) + 3, "text-anchor": "end" }, svg).textContent = `${pct}%`;
  }
  for (let h = 0; h <= hours; h += Math.ceil(hours / 6)) {
    el("text", { x: x(h), y: H - 8, "text-anchor": "middle" }, svg).textContent = `${h}h`;
  }
  const draw = (values, color, extra = {}) => {
    const line = el("polyline", { points: values.map((v, h) => `${x(h)},${y(v)}`).join(" "), class: "line", stroke: color, ...extra }, svg);
    const length = line.getTotalLength ? line.getTotalLength() : 600;
    line.style.strokeDasharray = extra["stroke-dasharray"] || `${length}`;
    if (!extra["stroke-dasharray"]) {
      line.animate([{ strokeDashoffset: length }, { strokeDashoffset: 0 }], { duration: 1400, easing: "ease-out" });
    }
  };
  draw(d.nothing, "#d0101e", { "stroke-dasharray": "5 4", opacity: 0.8 });
  draw(d.best, "#ffd36b");
  draw(d.mine, "#5fd17a", { "stroke-width": 3.5 });
  const pct = (v) => Math.round((100 * v) / d.total);
  $("moments").innerHTML = "";
  const lines = [`You saved ${pct(d.mine.at(-1))}%. The best defense found saved ${pct(d.best.at(-1))}% on average ` +
                 `(strategy: ${d.policy}). Doing nothing: ${pct(d.nothing.at(-1))}%.`, ...d.moments];
  for (const text of lines) {
    const li = document.createElement("li");
    li.textContent = text;
    $("moments").appendChild(li);
  }
  $("debrief").classList.remove("hidden-page");
}

// Replay one night played by the best strategy, fast, with its barricades flashing yellow.
function replayBest() {
  const frames = game.debrief?.replay;
  if (!frames) return;
  $("end").classList.add("hidden");
  game.phase = "replay";
  openReport("Replay: the best defense");
  say(`👁 Replay of a night played by the computer (${game.debrief.policy}).`, "good");
  game.reportOpen = false;
  let i = 0, before = {};
  const step = () => {
    const f = frames[i];
    game.advice = new Set(Object.keys(f.barricades).filter((id) => !(id in before)));
    before = f.barricades;
    const saved = Object.entries(f.status).filter(([, st]) => st !== "zombie").reduce((n, [id]) => n + nodes[id].students, 0);
    game.snap = { ...game.snap, status: f.status, barricades: f.barricades, hour: f.hour, saved };
    if (game.advice.size) Sound.hammer();
    render();
    i += 1;
    if (i < frames.length) game.replayTimer = setTimeout(step, 900);
    else game.replayTimer = setTimeout(() => { game.advice = null; game.phase = "over"; render(); $("end").classList.remove("hidden"); }, 1500);
  };
  step();
}

// ---------- Effects ----------

function travel(from, to, delay) {
  const A = pos(from), B = pos(to);
  const orb = el("circle", { r: 7, class: "orb", cx: A.x, cy: A.y }, $("effects"));
  const begin = performance.now() + delay;
  setTimeout(() => Sound.bite(), delay + BITE_MS - 100);
  function frame(now) {
    const t = Math.min(1, Math.max(0, (now - begin) / BITE_MS));
    const e = t * t * (3 - 2 * t);
    orb.setAttribute("cx", A.x + (B.x - A.x) * e);
    orb.setAttribute("cy", A.y + (B.y - A.y) * e);
    if (t < 1) requestAnimationFrame(frame);
    else { orb.remove(); pulse(byId[to], "bitten"); }
  }
  requestAnimationFrame(frame);
}

function pulse(node, cls, ms = 1000) {
  node.classList.remove(cls);
  void node.getBBox();
  node.classList.add(cls);
  setTimeout(() => node.classList.remove(cls), ms);
}

// Drops of blood fly out of a building when it turns.
function splatter(id) {
  const { x, y } = pos(id);
  for (let i = 0; i < 14; i++) {
    const angle = Math.random() * Math.PI * 2, dist = 25 + Math.random() * 45;
    const drop = el("circle", { cx: x, cy: y, r: 2 + Math.random() * 4, class: "blood" }, $("effects"));
    drop.animate([{ transform: "translate(0,0)", opacity: 1 },
                  { transform: `translate(${Math.cos(angle) * dist}px, ${Math.sin(angle) * dist + 18}px)`, opacity: 0 }],
                 { duration: 900 + Math.random() * 400, easing: "cubic-bezier(.2,.7,.4,1)" }).onfinish = () => drop.remove();
  }
}

function lightning() {
  const l = $("lightning");
  l.classList.remove("on");
  void l.offsetWidth;
  l.classList.add("on");
  Sound.thunder();
}

function shake() {
  $("board").classList.remove("shake");
  void $("board").offsetWidth;
  $("board").classList.add("shake");
  $("flash").classList.remove("on");
  void $("flash").offsetWidth;
  $("flash").classList.add("on");
}

function heartbeat() {
  const share = zombieShare();
  Sound.heartbeat(0.15 + 0.35 * share);
}

function zombieShare() {
  const status = game.snap.status;
  return Object.values(status).filter((s) => s === "zombie").length / Object.keys(status).length;
}

// ---------- Screen updates ----------

function render() {
  const snap = game.snap;
  const threatened = new Set();
  for (const [a, b] of campus.edges) {
    if (snap.blocked.some(([x, y]) => (x === a && y === b) || (x === b && y === a))) continue;
    if (snap.status[a] === "zombie" && snap.status[b] === "human") threatened.add(b);
    if (snap.status[b] === "zombie" && snap.status[a] === "human") threatened.add(a);
  }
  for (const id of Object.keys(snap.status)) {
    let status = snap.status[id];
    if (game.hidden.has(id)) status = "human";
    const g = byId[id];
    const keep = ["turning", "bitten", "hit", "breaking", "nailed"].filter((c) => g.classList.contains(c));
    const danger = threatened.has(id) && !(id in snap.barricades) && !game.hidden.has(id) && game.phase === "night";
    g.setAttribute("class", ["building", status, id in snap.barricades ? "barricaded" : "", danger ? "danger" : "",
      snap.hunted === id ? "hunted" : "", game.advice?.has(id) ? "advice" : "", ...keep].join(" "));
    drawPips(g, snap.barricades[id] || 0);
  }
  const blocked = new Set(snap.blocked.flatMap(([a, b]) => [`${a}|${b}`, `${b}|${a}`]));
  for (const g of document.querySelectorAll("[data-edge]")) {
    const [a, b] = g.dataset.edge.split("|");
    if (!(a in snap.status && b in snap.status)) continue;
    const infected = snap.status[a] === "zombie" && snap.status[b] === "zombie";
    g.querySelector(".road").setAttribute("class", `road ${blocked.has(g.dataset.edge) ? "blocked" : ""}`);
    g.querySelector(".road-blood").setAttribute("visibility", infected ? "visible" : "hidden");
    g.querySelector(".road-x").setAttribute("visibility", blocked.has(g.dataset.edge) ? "visible" : "hidden");
  }

  $("board").classList.toggle("covered", !!snap.dark && game.phase === "night");

  // The music gets faster and darker as the campus falls.
  Music.setTension(game.phase === "night" ? zombieShare() * 2 : 0);

  // Night slowly turns into dawn.
  const progress = snap.hour / snap.dawn;
  $("dawn").setAttribute("opacity", (progress * 0.9).toFixed(2));
  $("moon").setAttribute("transform", `translate(0 ${progress * 120})`);

  $("survivors").textContent = `${snap.saved} / ${snap.total}`;
  $("bar-fill").style.width = `${(100 * snap.saved) / snap.total}%`;
  $("bar-fill").style.background = 100 * snap.saved / snap.total >= snap.goal ? "" : "linear-gradient(90deg,#a3261f,#e0662f)";
  $("goal").textContent = snap.goal;
  renderMission(snap);
  $("clock").textContent = `${snap.dawn - snap.hour}h`;
  $("planks").textContent = `🪵 ${snap.planks}`;
  $("kits").textContent = snap.medkits;
  const kitsEnabled = snap.medkits > 0 && game.phase === "night";
  $("btn-medkit").disabled = !kitsEnabled;
  $("btn-medkit").style.opacity = kitsEnabled ? "1" : "0.4";
  $("map").style.cursor = game.armed ? "crosshair" : "";
  if (snap.medkits !== undefined && game.level.rules.medkits > 0) {
    $("guide-medkit").classList.remove("hidden");
  } else {
    $("guide-medkit").classList.add("hidden");
  }

  const night = game.phase === "night";
  $("btn-next").disabled = !night || game.busy;
  $("btn-next").classList.toggle("ready", night && snap.planks === 0 && !game.timer);
  $("btn-auto").disabled = !night;
  $("btn-auto").textContent = `Auto play: ${game.timer ? "on" : "off"}`;
  $("btn-auto").classList.toggle("on", !!game.timer);
  $("level-name").textContent = game.level.name;
  const breakable = game.level.rules.break_chance !== 0;
  $("briefing").textContent = !night ? "The night is over. Count the survivors."
    : snap.hour === 0 ? "Take your time: nothing moves until you press Next hour. Spend your planks first."
    : "Red dashed buildings are next to a zombie. Protect them, then press Next hour.";
  $("hint").textContent = !night ? ""
    : game.armed ? "Click a bitten (orange) building to cure it"
    : snap.planks === 0 ? "No planks left · press Next hour ⏭"
    : `Click = 🪵 barricade · click again = undo${breakable ? " · next hours: click = stronger" : ""} · then Next hour ⏭`;
  $("hint").classList.toggle("hidden", !night);
}

// The 3 star targets of the level, lit up while the player is above them.
function renderMission(snap) {
  const pct = Math.round((100 * snap.saved) / snap.total);
  const targets = snap.targets || [0, 15, 30].map((extra) => Math.min(100, snap.goal + extra));
  const labels = ["", " · near best", " · beat the best"];
  $("mission").innerHTML = targets.map((need, i) => {
    return `<div class="mission-row ${pct >= need ? "ok" : ""}"><span>Keep <b>${need}%</b> human<small class="muted">${labels[i]}</small></span>
      <span class="st">${"★".repeat(i + 1)}</span></div>`;
  }).join("");
  $("mission-tip").textContent = `Now: ${pct}% human · ${snap.dawn - snap.hour} hours until dawn`;
}

function drawPips(g, strength) {
  const pips = g.querySelector(".pips");
  if (Number(pips.dataset.n || 0) === strength) return;
  pips.dataset.n = strength;
  pips.innerHTML = "";
  for (let i = 0; i < strength; i++) {
    el("rect", { x: i * 9 - strength * 4.5, y: -4, width: 7, height: 7, rx: 1.5, class: "pip" }, pips);
  }
}

function say(text, kind = "") {
  const p = document.createElement("p");
  p.className = kind;
  p.textContent = text;
  $("log").prepend(p);
  if (!document.querySelector('.tab[data-tab="radio"]').classList.contains("active")) $("radio-dot").classList.remove("hidden");
  // Also show it in the report under the map, which stays until the next hour.
  if (game.reportOpen) $("report-lines").appendChild(p.cloneNode(true));
}

function openReport(title) {
  $("report-title").textContent = title;
  $("report-lines").innerHTML = "";
  $("report").classList.remove("hidden");
  game.reportOpen = true;
}

let toastTimer = null;
function toast(text) {
  $("toast").textContent = text;
  $("toast").classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.add("hidden"), 2600);
}

// ---------- The science panel ----------

function showTip() {
  const tip = JSON.parse(api.tip(null));
  tip.forEach((id) => pulse(byId[id], "tip"));
  tip.forEach((id) => setTimeout(() => pulse(byId[id], "tip"), 1000));
  say(`Most shortest paths go through ${tip.map((id) => nodes[id].name).join(", ")}.`, "good");
}

function runComparison() {
  const start = game.snap.patient_zero || "amphis";
  $("compare").innerHTML = "<p class='small-text'>Simulating 300 nights...</p>";
  setTimeout(() => {
    const results = JSON.parse(api.simulate_strategies(start in nodes ? start : "amphis", game.level.rules.p, 1));
    $("compare").innerHTML = `<p class='small-text'>Outbreak from the ${nodes[start].name}, no plank limit, barricades never break:</p>`;
    Object.entries(results).forEach(([name, saved], i) => {
      const row = document.createElement("div");
      row.className = "cmp-row";
      row.innerHTML = `${name}: <b>${saved}</b> saved
        <div class="cmp-bar" style="width:0;background:${STRATEGY_COLORS[i]}"></div>`;
      $("compare").appendChild(row);
      requestAnimationFrame(() => { row.querySelector(".cmp-bar").style.width = `${(100 * saved) / campus.total}%`; });
    });
  }, 50);
}

// ---------- Buttons ----------

$("btn-next").onclick = nextHour;
$("btn-replay").onclick = replayBest;
$("btn-ending").onclick = () => { $("ending").classList.add("hidden"); showLevels(); };
$("btn-auto").onclick = toggleAuto;
$("btn-restart").onclick = newNight;
$("btn-levels").onclick = showLevels;
$("btn-again").onclick = newNight;
$("btn-close").onclick = () => $("end").classList.add("hidden");
$("btn-play").onclick = () => { Sound.start(); $("lesson").classList.add("hidden"); };
$("btn-medkit").onclick = onMedicKit;
// Drag the bar between the map and the panel to resize the panel (remembered).
try { const w = localStorage.getItem("zombieoutbreak-panel"); if (w) document.body.style.setProperty("--panel-w", w); } catch { /* no storage */ }
$("resizer").addEventListener("pointerdown", (e) => {
  e.preventDefault();
  document.body.classList.add("resizing");
  const move = (ev) => {
    const width = Math.min(Math.max(window.innerWidth - ev.clientX - 14, 280), window.innerWidth * 0.5);
    document.body.style.setProperty("--panel-w", `${width}px`);
  };
  const up = () => {
    document.body.classList.remove("resizing");
    removeEventListener("pointermove", move);
    try { localStorage.setItem("zombieoutbreak-panel", document.body.style.getPropertyValue("--panel-w")); } catch { /* no storage */ }
  };
  addEventListener("pointermove", move);
  addEventListener("pointerup", up, { once: true });
});

for (const tab of document.querySelectorAll(".tab")) {
  tab.onclick = () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    document.querySelectorAll(".tab-page").forEach((p) => p.classList.toggle("hidden-page", p.dataset.page !== tab.dataset.tab));
    if (tab.dataset.tab === "radio") $("radio-dot").classList.add("hidden");
  };
}
$("btn-tip").onclick = showTip;
$("btn-compare").onclick = runComparison;
$("btn-sound").onclick = () => { Sound.muted = !Sound.muted; $("btn-sound").textContent = Sound.muted ? "🔇" : "🔊"; Music.refresh(); };
$("btn-music").onclick = () => { Sound.start(); Music.on = !Music.on; $("btn-music").classList.toggle("off", !Music.on); Music.refresh(); };
document.addEventListener("keydown", (e) => {
  if (e.code !== "Space" || document.querySelector(".overlay:not(.hidden)")) return;
  e.preventDefault();
  nextHour();
});

boot().catch((err) => {
  $("loading-text").textContent = "The dead refused to rise: " + err.message;
  console.error(err);
});

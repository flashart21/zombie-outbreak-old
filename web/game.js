// ZombieOutbreak: the browser game.
// All the rules live in Python (zombie/), run in the browser by Pyodide.
// This file only draws the campus and reacts to clicks.

const PY_FILES = [
  "zombie/__init__.py", "zombie/campus.py", "zombie/simulation.py", "zombie/events.py",
  "zombie/strategy.py", "zombie/web_api.py", "data/campus.json", "data/events.json",
];
const SVG = "http://www.w3.org/2000/svg";
const OFFSET = { x: 40, y: 50 };          // shift campus.json coordinates into the map
const MAX_BARRICADES = 3;
const STRATEGY_COLORS = ["#d0101e", "#8d8d8d", "#8ee59e"];

let api = null;            // the Python module zombie.web_api
let campus = null;         // { nodes, edges, total }
let game = { phase: "loading", p: 0.4, seed: 0, patient: null, closed: new Set(), snap: null, tip: [] };
let autoTimer = null;

const $ = (id) => document.getElementById(id);
const byId = {};           // building id -> its SVG group

// ---------- Startup ----------

async function boot() {
  const pyodide = await loadPyodide();
  $("loading-text").textContent = "Digging up the graph library...";
  await pyodide.loadPackage(new URL("web/vendor/networkx-3.3-py3-none-any.whl", location.href).href);
  $("loading-text").textContent = "Waking patient zero...";
  // Copy our Python package and data into the browser's virtual file system.
  const home = "/home/pyodide/";
  pyodide.FS.mkdirTree(home + "zombie");
  pyodide.FS.mkdirTree(home + "data");
  for (const path of PY_FILES) {
    const text = await (await fetch(path)).text();
    pyodide.FS.writeFile(home + path, text);
  }
  pyodide.runPython(`import os, sys\nos.chdir("${home}")\nsys.path.insert(0, "${home}")`);
  api = pyodide.pyimport("zombie.web_api");
  campus = JSON.parse(api.campus());
  drawMap();
  newNight();
  $("loading").classList.add("hidden");
}

// ---------- Drawing the map ----------

function el(name, attrs = {}, parent = null) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

function pos(n) { return { x: n.x + OFFSET.x, y: n.y + OFFSET.y }; }
function size(n) { return 14 + n.students / 14; }

function drawMap() {
  const svg = $("map");
  svg.innerHTML = "";
  drawDefs(svg);

  // Ground, moon and scenery.
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#ground)" }, svg);
  el("circle", { cx: 905, cy: 70, r: 70, fill: "url(#moonGlow)" }, svg);
  el("circle", { cx: 905, cy: 70, r: 30, fill: "#efe6cf" }, svg);
  el("circle", { cx: 893, cy: 62, r: 6, fill: "#d8ccb0" }, svg);
  el("circle", { cx: 915, cy: 82, r: 4, fill: "#d8ccb0" }, svg);
  el("rect", { x: 18, y: 18, width: 964, height: 684, rx: 26, fill: "none",
               stroke: "#2b2622", "stroke-width": 3, "stroke-dasharray": "2 9" }, svg);
  drawScenery(svg);

  const zoneNames = { entrance: [430, 95], academic: [110, 170], "campus life": [735, 300],
                      dorms: [900, 215], sports: [520, 705] };
  for (const [name, [x, y]] of Object.entries(zoneNames)) {
    el("text", { x, y, class: "zone-name", "text-anchor": "middle" }, svg).textContent = name.toUpperCase();
  }

  // Roads.
  const roads = el("g", { id: "roads" }, svg);
  const nodes = Object.fromEntries(campus.nodes.map((n) => [n.id, n]));
  for (const [a, b] of campus.edges) {
    const A = pos(nodes[a]), B = pos(nodes[b]);
    const g = el("g", { "data-edge": `${a}|${b}` }, roads);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-line" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-blood", visibility: "hidden" }, g);
  }

  // Buildings.
  const layer = el("g", { id: "buildings" }, svg);
  campus.nodes.forEach((n, i) => drawBuilding(layer, n, i));

  // Drifting fog on top of everything.
  el("ellipse", { cx: 300, cy: 520, rx: 420, ry: 110, fill: "url(#fog)", class: "fog", "pointer-events": "none" }, svg);
  el("ellipse", { cx: 760, cy: 260, rx: 380, ry: 90, fill: "url(#fog)", class: "fog two", "pointer-events": "none" }, svg);
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#vignette)", "pointer-events": "none" }, svg);
}

function drawDefs(svg) {
  const defs = el("defs", {}, svg);
  defs.innerHTML = `
    <radialGradient id="ground" cx="50%" cy="40%" r="75%">
      <stop offset="0" stop-color="#17171d"/><stop offset=".6" stop-color="#0d0d11"/><stop offset="1" stop-color="#050507"/>
    </radialGradient>
    <radialGradient id="moonGlow"><stop offset="0" stop-color="rgba(239,230,207,.35)"/><stop offset="1" stop-color="rgba(239,230,207,0)"/></radialGradient>
    <radialGradient id="bloodAura"><stop offset="0" stop-color="rgba(255,30,40,.55)"/><stop offset=".55" stop-color="rgba(208,16,30,.18)"/><stop offset="1" stop-color="rgba(208,16,30,0)"/></radialGradient>
    <radialGradient id="fog"><stop offset="0" stop-color="rgba(190,190,210,.10)"/><stop offset="1" stop-color="rgba(190,190,210,0)"/></radialGradient>
    <radialGradient id="vignette" cx="50%" cy="50%" r="70%"><stop offset=".6" stop-color="rgba(0,0,0,0)"/><stop offset="1" stop-color="rgba(0,0,0,.75)"/></radialGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="glow-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
}

function drawScenery(svg) {
  const g = el("g", { opacity: 0.9 }, svg);
  // Dead trees in empty corners.
  for (const [x, y, s] of [[60, 80, 1], [250, 70, .8], [985, 575, .9], [40, 690, 1.1], [960, 640, 1], [400, 700, .8], [780, 150, .7]]) {
    el("path", { d: `M${x} ${y} l0 -${34 * s} M${x} ${y - 20 * s} l-${12 * s} -${12 * s} M${x} ${y - 26 * s} l${11 * s} -${13 * s} M${x - 6 * s} ${y - 26 * s} l-${5 * s} -${8 * s}`,
                 stroke: "#25211d", "stroke-width": 3 * s, "stroke-linecap": "round", fill: "none" }, g);
  }
  // A small graveyard near the sports fields.
  for (const [x, y] of [[820, 690], [850, 696], [880, 688], [835, 670], [865, 674]]) {
    el("path", { d: `M${x - 7} ${y} v-14 a7 7 0 0 1 14 0 v14 z`, fill: "#26242b", stroke: "#34313a" }, g);
  }
}

function drawBuilding(layer, n, index) {
  const { x, y } = pos(n);
  const s = size(n);
  const g = el("g", { class: "building", transform: `translate(${x} ${y})`, "data-id": n.id }, layer);
  el("circle", { r: s * 2.4, class: "aura" }, g);
  el("rect", { x: -s, y: -s * 0.6, width: 2 * s, height: 1.3 * s, rx: 2, class: "body" }, g);
  el("polygon", { points: `${-s - 4},${-s * 0.6} 0,${-s * 1.35} ${s + 4},${-s * 0.6}`, class: "roof" }, g);
  // Windows: a few stay dark so each building looks different.
  const cols = [-s * 0.62, s * 0.22], rows = [-s * 0.32, s * 0.2];
  rows.forEach((wy, r) => cols.forEach((wx, c) => {
    const dark = (index + r * 2 + c) % 5 === 0;
    el("rect", { x: wx, y: wy, width: s * 0.4, height: s * 0.32, class: dark ? "win dark" : "win",
                 style: dark ? "opacity:.15" : "" }, g);
  }));
  // Barricade planks, shown only when quarantined.
  el("rect", { x: -s - 6, y: -4, width: 2 * s + 12, height: 7, class: "plank", transform: "rotate(-14)" }, g);
  el("rect", { x: -s - 6, y: -4, width: 2 * s + 12, height: 7, class: "plank", transform: "rotate(14)" }, g);
  el("text", { y: -s * 1.55, class: "zed" }, g).textContent = "🧟";
  el("text", { y: s * 0.7 + 16, class: "name" }, g).textContent = n.name;
  el("text", { y: s * 0.7 + 29, class: "count" }, g).textContent = `${n.students} students`;
  el("title", {}, g).textContent = `${n.name} · ${n.students} students`;
  g.addEventListener("click", () => onBuildingClick(n.id));
  byId[n.id] = g;
}

// ---------- Game flow ----------

function newNight() {
  stopAuto();
  game.seed = Math.floor(Math.random() * 1e6);
  game.patient = JSON.parse(api.patient_zero(game.seed));
  game.closed = new Set();
  game.snap = null;
  game.tip = [];
  game.phase = "setup";
  $("log").innerHTML = "";
  $("tip").textContent = "";
  $("compare").innerHTML = "";
  $("end").classList.add("hidden");
  say(`Reports of a bite in the ${nameOf(game.patient)}. The night is about to begin.`);
  render();
}

function onBuildingClick(id) {
  if (game.phase !== "setup") return toast("Too late to barricade: the night has started.");
  if (id === game.patient) return toast("Patient zero is already inside. Barricade the others.");
  if (game.closed.has(id)) game.closed.delete(id);
  else if (game.closed.size >= MAX_BARRICADES) return toast("You only have 3 barricades.");
  else game.closed.add(id);
  render();
}

function startNight() {
  game.snap = JSON.parse(api.start(game.patient, game.p, [...game.closed], game.seed));
  game.phase = "playing";
  say(game.closed.size
      ? `Barricades up at ${[...game.closed].map(nameOf).join(", ")}. Lights out.`
      : "No barricades. Good luck.");
  render();
  if (game.snap.over) finish();
}

function nextHour() {
  if (game.phase !== "playing") return;
  const snap = JSON.parse(api.next_turn());
  game.snap = snap;
  if (snap.message) { say(snap.message, true); toast(snap.message); }
  say(snap.new.length ? `Hour ${snap.turn}: ${snap.new.map(nameOf).join(", ")} fell.`
                      : `Hour ${snap.turn}: the barricades hold.`);
  render();
  if (snap.over) finish();
}

function toggleAuto() {
  if (autoTimer) return stopAuto();
  if (game.phase === "setup") startNight();
  autoTimer = setInterval(() => (game.phase === "playing" ? nextHour() : stopAuto()), 700);
  render();
}

function stopAuto() { clearInterval(autoTimer); autoTimer = null; }

function finish() {
  stopAuto();
  game.phase = "over";
  render();
  const { saved, total, turn } = game.snap;
  const pct = Math.round((100 * saved) / total);
  $("end-title").textContent = pct < 20 ? "The campus fell" : "You held the line";
  $("end-text").textContent = `${saved} of ${total} students (${pct}%) survived ${turn} hours of horror.`;
  $("end-rank").textContent = pct >= 80 ? "Rank: Legend" : pct >= 60 ? "Rank: Hero"
                            : pct >= 30 ? "Rank: Survivor" : "Rank: Zombie food";
  setTimeout(() => $("end").classList.remove("hidden"), 900);
}

// ---------- Survivor's guide ----------

function showTip() {
  game.tip = JSON.parse(api.tip(game.patient));
  $("tip").textContent = `Barricade ${game.tip.map(nameOf).join(", ")} (outlined in gold). ` +
    "Most shortest paths between buildings go through them: this is their betweenness centrality.";
  render();
}

function runComparison() {
  $("compare").innerHTML = "<p class='small-text'>Simulating 300 nights...</p>";
  setTimeout(() => {
    const results = JSON.parse(api.simulate_strategies(game.patient, game.p, game.seed));
    $("compare").innerHTML = "";
    Object.entries(results).forEach(([name, saved], i) => {
      const row = document.createElement("div");
      row.className = "cmp-row";
      row.innerHTML = `${name}: <b style="color:var(--bone)">${saved}</b> saved on average
        <div class="cmp-bar" style="width:0;background:${STRATEGY_COLORS[i]}"></div>`;
      $("compare").appendChild(row);
      requestAnimationFrame(() => { row.querySelector(".cmp-bar").style.width = `${(100 * saved) / campus.total}%`; });
    });
  }, 50);
}

// ---------- Screen updates ----------

function render() {
  const snap = game.snap;
  const state = snap ? snap.state : {};
  const fresh = new Set(snap ? snap.new : []);
  for (const n of campus.nodes) {
    const g = byId[n.id];
    const status = snap ? state[n.id] : game.closed.has(n.id) ? "quarantine" : "human";
    g.setAttribute("class", ["building", status,
      fresh.has(n.id) ? "fresh" : "", n.id === game.patient ? "patient" : "",
      game.tip.includes(n.id) ? "tip" : ""].join(" "));
  }
  const blocked = new Set((snap ? snap.blocked : []).map((e) => e.join("|")));
  for (const g of document.querySelectorAll("[data-edge]")) {
    const [a, b] = g.dataset.edge.split("|");
    const infected = snap && state[a] === "zombie" && state[b] === "zombie";
    g.querySelector(".road").setAttribute("class", `road ${infected ? "infected" : ""} ${blocked.has(g.dataset.edge) ? "blocked" : ""}`);
    g.querySelector(".road-blood").setAttribute("visibility", infected ? "visible" : "hidden");
  }

  const saved = snap ? snap.saved : campus.total;
  $("survivors").textContent = `${saved} / ${campus.total}`;
  $("bar-fill").style.width = `${(100 * saved) / campus.total}%`;
  $("turn").textContent = snap ? snap.turn : 0;
  $("planks").textContent = "🪵".repeat(MAX_BARRICADES - game.closed.size) || "none";

  const setup = game.phase === "setup", playing = game.phase === "playing";
  $("btn-start").disabled = !setup;
  $("btn-next").disabled = !playing || !!autoTimer;
  $("btn-auto").disabled = game.phase === "over";
  $("btn-auto").textContent = autoTimer ? "Pause" : "Let it spread";
  $("btn-tip").disabled = !setup;
  $("briefing").textContent = setup
    ? `Patient zero is in the ${nameOf(game.patient)}. Click up to 3 buildings on the map to barricade them, then start the night.`
    : playing ? "The infection is spreading. Watch the roads." : "Dawn. Count the survivors.";
  $("hint").textContent = setup ? `🪵 Click a building to barricade it (${MAX_BARRICADES - game.closed.size} left)` : "";
  $("hint").classList.toggle("hidden", !setup);
}

function say(text, isEvent = false) {
  const p = document.createElement("p");
  if (isEvent) p.className = "event";
  p.textContent = (isEvent ? "📻 " : "") + text;
  $("log").prepend(p);
}

let toastTimer = null;
function toast(text) {
  $("toast").textContent = text;
  $("toast").classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.add("hidden"), 2600);
}

function nameOf(id) { return campus.nodes.find((n) => n.id === id).name; }

// ---------- Buttons ----------

$("btn-start").onclick = startNight;
$("btn-next").onclick = nextHour;
$("btn-auto").onclick = toggleAuto;
$("btn-new").onclick = newNight;
$("btn-again").onclick = newNight;
$("btn-close").onclick = () => $("end").classList.add("hidden");
$("btn-tip").onclick = showTip;
$("btn-compare").onclick = runComparison;
for (const b of document.querySelectorAll("#difficulty button")) {
  b.onclick = () => {
    if (game.phase === "playing") return toast("Change the difficulty before the night starts.");
    game.p = Number(b.dataset.p);
    document.querySelectorAll("#difficulty button").forEach((x) => x.classList.toggle("active", x === b));
  };
}

boot().catch((err) => {
  $("loading-text").textContent = "The dead refused to rise: " + err.message;
  console.error(err);
});

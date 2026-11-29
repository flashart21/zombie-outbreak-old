// ZombieOutbreak: the browser game.
// All the rules live in Python (zombie/game.py), run in the browser by Pyodide.
// This file draws the campus, animates what Python reports and handles clicks.

const PY_FILES = [
  "zombie/__init__.py", "zombie/campus.py", "zombie/simulation.py", "zombie/events.py",
  "zombie/strategy.py", "zombie/game.py", "zombie/web_api.py", "data/campus.json", "data/events.json",
];
const SVG = "http://www.w3.org/2000/svg";
const OFFSET = { x: 40, y: 50 };      // shift campus.json coordinates into the map
const HOUR_MS = 2600;                 // one hour of the night in real time
const BITE_MS = 900;                  // how long a bite takes to travel along a road
const P_BY_LEVEL = { easy: 0.3, normal: 0.45, nightmare: 0.55 };
const STRATEGY_COLORS = ["#d0101e", "#8d8d8d", "#8ee59e"];

let api = null;
let campus = null;
let nodes = {};                       // id -> building data
const byId = {};                      // id -> SVG group
let game = { phase: "loading", level: "normal", snap: null, hidden: new Set(), timer: null, beat: null };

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
  drawMap();
  newNight();
  $("loading").classList.add("hidden");
  $("intro").classList.remove("hidden");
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
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#ground)" }, svg);
  el("rect", { id: "dawn", x: 0, y: 0, width: 1000, height: 720, fill: "url(#dawnSky)", opacity: 0 }, svg);
  const moon = el("g", { id: "moon" }, svg);
  el("circle", { cx: 905, cy: 70, r: 70, fill: "url(#moonGlow)" }, moon);
  el("circle", { cx: 905, cy: 70, r: 30, fill: "#efe6cf" }, moon);
  el("circle", { cx: 893, cy: 62, r: 6, fill: "#d8ccb0" }, moon);
  el("circle", { cx: 915, cy: 82, r: 4, fill: "#d8ccb0" }, moon);
  drawBats(svg);
  el("rect", { x: 18, y: 18, width: 964, height: 684, rx: 26, fill: "none",
               stroke: "#2b2622", "stroke-width": 3, "stroke-dasharray": "2 9" }, svg);
  drawScenery(svg);

  const zoneNames = { entrance: [430, 95], academic: [110, 170], "campus life": [735, 300],
                      dorms: [900, 215], sports: [520, 705] };
  for (const [name, [x, y]] of Object.entries(zoneNames)) {
    el("text", { x, y, class: "zone-name", "text-anchor": "middle" }, svg).textContent = name.toUpperCase();
  }

  const roads = el("g", { id: "roads" }, svg);
  for (const [a, b] of campus.edges) {
    const A = pos(a), B = pos(b);
    const g = el("g", { "data-edge": `${a}|${b}` }, roads);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-line" }, g);
    el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "road-blood", visibility: "hidden" }, g);
  }

  const layer = el("g", { id: "buildings" }, svg);
  campus.nodes.forEach((n, i) => drawBuilding(layer, n.id, i));
  el("g", { id: "effects" }, svg);

  el("ellipse", { cx: 300, cy: 520, rx: 420, ry: 110, fill: "url(#fog)", class: "fog", "pointer-events": "none" }, svg);
  el("ellipse", { cx: 760, cy: 260, rx: 380, ry: 90, fill: "url(#fog)", class: "fog two", "pointer-events": "none" }, svg);
  el("rect", { x: 0, y: 0, width: 1000, height: 720, fill: "url(#vignette)", "pointer-events": "none" }, svg);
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

// ---------- Game flow ----------

function newNight() {
  stopClock();
  game.snap = JSON.parse(api.new_night(Math.floor(Math.random() * 1e6), game.level));
  game.phase = "ready";
  game.hidden = new Set();
  $("log").innerHTML = "";
  $("compare").innerHTML = "";
  $("end").classList.add("hidden");
  say("11 p.m. Someone was bitten on campus. Nobody knows where.");
  render();
}

function startNight() {
  if (game.phase !== "ready") return;
  Sound.start();
  game.phase = "night";
  say("Lights out. The night begins.");
  startClock();
  render();
}

function startClock() {
  stopClock();
  game.timer = setInterval(nextHour, HOUR_MS);
  heartbeat();
}

function stopClock() {
  clearInterval(game.timer);
  clearTimeout(game.beat);
  game.timer = null;
}

function togglePause() {
  if (game.phase !== "night") return;
  if (game.timer) { stopClock(); say("Paused. Catch your breath."); }
  else startClock();
  render();
}

function onBuildingClick(id) {
  if (game.phase === "over") return;
  Sound.start();
  const snap = JSON.parse(api.place_barricade(id));
  if (snap.result === "barricaded" || snap.result === "reinforced") {
    game.snap = snap;
    Sound.hammer();
    pulse(byId[id], "nailed");
    say(`${snap.result === "barricaded" ? "Barricade up at" : "Reinforced"} the ${nodes[id].name}.`);
    render();
  } else {
    toast(snap.result);
  }
}

function nextHour() {
  if (game.phase !== "night") return;
  const snap = JSON.parse(api.next_hour());
  const report = snap.report;
  game.snap = snap;

  if (snap.message) { Sound.radio(); say(snap.message, "event"); toast(`📻 ${snap.message}`); }

  // Buildings that turn: shake, flash, growl.
  if (report.turned.length) {
    Sound.growl();
    shake();
    report.turned.forEach((id) => pulse(byId[id], "turning"));
    const first = report.turned.includes(snap.patient_zero) && snap.hour === 1;
    say(first ? `Patient zero was in the ${nodes[snap.patient_zero].name}! It has turned.`
              : `${report.turned.map((id) => nodes[id].name).join(", ")} turned.`, "bad");
  }
  // Bites travel along the roads before the target looks infected.
  game.hidden = new Set(report.bites.map(([, to]) => to));
  report.bites.forEach(([from, to], i) => travel(from, to, i * 120));
  setTimeout(() => { game.hidden = new Set(); render(); }, BITE_MS + report.bites.length * 120);
  if (report.bites.length) say(`Screams near the ${report.bites.map(([, to]) => nodes[to].name).join(", ")}.`, "bad");

  // Barricades under attack.
  report.attacks.slice(0, 4).forEach((pair, i) => {
    const target = pair.find((id) => id in snap.barricades || report.broken.includes(id)) || pair[1];
    setTimeout(() => { Sound.thud(); pulse(byId[target], "hit"); }, 200 + i * 180);
  });
  report.broken.forEach((id) => {
    setTimeout(() => { Sound.crack(); pulse(byId[id], "breaking"); }, 500);
    say(`The barricade at the ${nodes[id].name} broke!`, "bad");
    toast(`💥 The barricade at the ${nodes[id].name} broke!`);
  });
  if (report.new_planks) { setTimeout(() => Sound.plank(), 300); say("📦 A box of planks was dropped near the gate.", "good"); }

  render();
  if (snap.over) setTimeout(finish, BITE_MS + 400);
}

function finish() {
  stopClock();
  game.phase = "over";
  render();
  const { saved, total, hour } = game.snap;
  const pct = Math.round((100 * saved) / total);
  const won = pct >= 50;
  won ? Sound.win() : Sound.lose();
  $("end-kicker").textContent = hour >= campus.dawn ? "Dawn breaks" : "The outbreak is over";
  $("end-title").textContent = won ? "You held the line" : "The campus fell";
  $("end-text").textContent = `${saved} of ${total} students (${pct}%) are still human. ` +
    (game.snap.patient_zero ? `Patient zero was in the ${nodes[game.snap.patient_zero].name}.` : "");
  $("end-rank").textContent = pct >= 70 ? "Rank: Legend" : pct >= 50 ? "Rank: Hero"
                            : pct >= 25 ? "Rank: Survivor" : "Rank: Zombie food";
  setTimeout(() => $("end").classList.remove("hidden"), 500);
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

function pulse(node, cls) {
  node.classList.remove(cls);
  void node.getBBox();
  node.classList.add(cls);
  setTimeout(() => node.classList.remove(cls), 1000);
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
  if (!game.timer) return;
  const share = zombieShare();
  Sound.heartbeat(0.15 + 0.35 * share);
  game.beat = setTimeout(heartbeat, 1500 - 900 * share);
}

function zombieShare() {
  const status = game.snap.status;
  return Object.values(status).filter((s) => s === "zombie").length / campus.nodes.length;
}

// ---------- Screen updates ----------

function render() {
  const snap = game.snap;
  for (const id of Object.keys(nodes)) {
    let status = snap.status[id];
    if (game.hidden.has(id)) status = "human";
    const g = byId[id];
    const keep = ["turning", "bitten", "hit", "breaking", "nailed"].filter((c) => g.classList.contains(c));
    g.setAttribute("class", ["building", status, id in snap.barricades ? "barricaded" : "", ...keep].join(" "));
    drawPips(g, snap.barricades[id] || 0);
  }
  const blocked = new Set(snap.blocked.map((e) => e.join("|")));
  for (const g of document.querySelectorAll("[data-edge]")) {
    const [a, b] = g.dataset.edge.split("|");
    const infected = snap.status[a] === "zombie" && snap.status[b] === "zombie";
    g.querySelector(".road").setAttribute("class", `road ${blocked.has(g.dataset.edge) ? "blocked" : ""}`);
    g.querySelector(".road-blood").setAttribute("visibility", infected ? "visible" : "hidden");
  }

  // Night slowly turns into dawn.
  const progress = snap.hour / campus.dawn;
  $("dawn").setAttribute("opacity", (progress * 0.9).toFixed(2));
  $("moon").setAttribute("transform", `translate(0 ${progress * 120})`);

  $("survivors").textContent = `${snap.saved} / ${snap.total}`;
  $("bar-fill").style.width = `${(100 * snap.saved) / snap.total}%`;
  $("clock").textContent = `${campus.dawn - snap.hour}h`;
  $("planks").textContent = `🪵 ${snap.planks}`;

  const ready = game.phase === "ready", night = game.phase === "night";
  $("btn-start").disabled = !ready;
  $("btn-pause").disabled = !night;
  $("btn-pause").textContent = night && !game.timer ? "Resume" : "Pause";
  document.querySelectorAll("#difficulty button").forEach((b) => (b.disabled = !ready));
  $("briefing").textContent = ready
    ? "Patient zero is hidden somewhere on campus. Spend your planks on the buildings you want to protect, then start the night."
    : night ? "Watch the roads. Click buildings to barricade or reinforce them before the zombies reach them."
    : "The night is over. Count the survivors.";
  $("hint").textContent = ready ? "🪵 Click buildings to barricade them, then press Start the night"
                        : night ? "Click a building: 1 plank = barricade or +1 strength" : "";
  $("hint").classList.toggle("hidden", game.phase === "over");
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
    const results = JSON.parse(api.simulate_strategies(start, P_BY_LEVEL[game.level], 1));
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

$("btn-start").onclick = startNight;
$("btn-pause").onclick = togglePause;
$("btn-new").onclick = newNight;
$("btn-again").onclick = newNight;
$("btn-close").onclick = () => $("end").classList.add("hidden");
$("btn-intro").onclick = () => { Sound.start(); $("intro").classList.add("hidden"); };
$("btn-tip").onclick = showTip;
$("btn-compare").onclick = runComparison;
$("btn-sound").onclick = () => { Sound.muted = !Sound.muted; $("btn-sound").textContent = Sound.muted ? "🔇" : "🔊"; };
document.addEventListener("keydown", (e) => { if (e.code === "Space") { e.preventDefault(); game.phase === "ready" ? startNight() : togglePause(); } });
for (const b of document.querySelectorAll("#difficulty button")) {
  b.onclick = () => {
    game.level = b.dataset.level;
    document.querySelectorAll("#difficulty button").forEach((x) => x.classList.toggle("active", x === b));
    newNight();
  };
}

boot().catch((err) => {
  $("loading-text").textContent = "The dead refused to rise: " + err.message;
  console.error(err);
});

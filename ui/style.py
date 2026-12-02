"""The look of the game (colors, layout, animations), added to the page by Python.

The rules are written in CSS syntax, the language browsers use for styling,
and grouped here so the whole interface lives in the Python package `ui`.
"""

from js import document

CSS = r"""
:root {
  --night: #07070a;
  --panel: rgba(18, 16, 20, 0.86);
  --line: rgba(255, 255, 255, 0.08);
  --blood: #d0101e;
  --blood-dark: #6d0a12;
  --human: #ffd36b;
  --infected: #ff9b3d;
  --green: #8ee59e;
  --bone: #e9e3d3;
  --muted: #9b958a;
  --wood: #8a5a32;
  --hud-h: 64px;
}

* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; }
body {
  background: radial-gradient(ellipse at 50% -10%, #2a0d12 0%, var(--night) 55%);
  color: var(--bone);
  font: 14px/1.4 Inter, system-ui, sans-serif;
  overflow: hidden;
}
button { font: inherit; cursor: pointer; }

.logo {
  font-family: Creepster, cursive; color: var(--blood); letter-spacing: 3px; margin: 0; font-weight: 400;
  text-shadow: 0 0 18px rgba(208, 16, 30, .65), 0 2px 0 #300; font-size: clamp(2.2rem, 5vw, 3.8rem);
}
.logo.small { font-size: 1.6rem; animation: flicker 7s infinite; white-space: nowrap; }
@keyframes flicker { 0%, 17%, 21%, 60%, 63%, 100% { opacity: 1; } 19%, 61.5% { opacity: .3; } }

/* HUD */
.hud { height: var(--hud-h); display: flex; align-items: center; gap: 22px; padding: 0 20px; }
.stat { display: flex; flex-direction: column; }
.stat.wide { flex: 1; }
.label { font-size: .65rem; text-transform: uppercase; letter-spacing: 2px; color: var(--muted); }
.value { font-family: Creepster, cursive; font-size: 1.55rem; line-height: 1.05; white-space: nowrap; }
.value.green { color: var(--green); text-shadow: 0 0 12px rgba(142,229,158,.45); }
.value.wood { font-family: Inter, sans-serif; font-size: 1.15rem; font-weight: 600; }
.bar { height: 10px; background: var(--blood-dark); border-radius: 5px; overflow: hidden; box-shadow: inset 0 0 6px #000; }
#bar-fill { height: 100%; width: 100%; background: linear-gradient(90deg, #3fae5d, var(--green)); transition: width .6s ease; }
.icon-btn.off { opacity: .35; text-decoration: line-through; }
.icon-btn { background: none; border: 1px solid var(--line); border-radius: 8px; color: var(--bone); padding: 6px 9px; }

/* Layout: the map takes all the room the screen gives it */
.layout { height: calc(100vh - var(--hud-h)); display: grid; grid-template-columns: minmax(0, 1fr) 14px var(--panel-w, clamp(330px, 25vw, 440px));
          gap: 0; padding: 0 14px 14px; }
.board { position: relative; min-height: 0; border-radius: 14px; overflow: hidden; border: 1px solid var(--line);
         background: #050507; box-shadow: 0 30px 80px rgba(0,0,0,.6); }
#map { display: block; width: 100%; height: 100%; }
.panel { display: flex; flex-direction: column; gap: 10px; overflow-y: auto; min-height: 0; padding-right: 2px; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
.card h2 { font-family: Creepster, cursive; font-weight: 400; color: var(--blood); margin: 0 0 6px;
           letter-spacing: 2px; font-size: 1.3em; }
.briefing { font-family: 'Special Elite', monospace; font-size: .85em; margin: 0 0 10px; }
.small-text { color: var(--muted); font-size: .8em; margin: 0 0 6px; }
.small-text b { color: var(--bone); }

/* Buttons */
.actions { display: grid; gap: 6px; margin-top: 8px; }
.actions.row { grid-template-columns: 1fr 1fr; }
.panel button, .end-box button {
  width: 100%; padding: 8px 10px; border-radius: 9px; border: 1px solid #3a2a2c;
  background: #1a1114; color: var(--bone); transition: .15s;
}
.panel button:hover:not(:disabled), .end-box button:hover { border-color: var(--blood); box-shadow: 0 0 14px rgba(208,16,30,.45); }
button.primary { background: linear-gradient(180deg, #b30f1b, #6d0a12); border-color: #e3303d; font-weight: 600; }
button.ghost { background: transparent; }
button:disabled { opacity: .35; cursor: not-allowed; }
.difficulty { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; }
.difficulty button { padding: 6px 2px; font-size: .78rem; }
.difficulty button.active { border-color: var(--blood); color: #fff; background: #2a0d12; opacity: 1; }
.panel .card > button { margin-top: 6px; }

/* Radio log */
.log { max-height: 190px; overflow-y: auto; display: flex; flex-direction: column; gap: 5px; }
.log p { margin: 0; padding: 6px 9px; border-left: 3px solid #555; background: rgba(0,0,0,.35);
         font-family: 'Special Elite', monospace; font-size: .78em; line-height: 1.3; animation: in .4s ease; }
.log p.bad { border-color: var(--blood); }
.log p.event { border-color: var(--human); }
.log p.good { border-color: var(--green); }
@keyframes in { from { opacity: 0; transform: translateY(-4px); } }

.compare { display: grid; gap: 6px; margin-top: 8px; }
.cmp-row { font-size: .76em; color: var(--muted); }
.cmp-row b { color: var(--bone); }
.cmp-bar { height: 8px; border-radius: 4px; margin-top: 2px; transition: width .8s ease; }

/* Map pieces */
.road { stroke: #1d1a17; stroke-width: 16; stroke-linecap: round; }
.road-line { stroke: #3a332a; stroke-width: 1.5; stroke-dasharray: 6 8; }
.road.blocked { stroke: #2c241c; stroke-dasharray: 4 10; }
.road-blood { stroke: var(--blood); stroke-width: 3; stroke-linecap: round; opacity: .55; filter: url(#glow); }
.building { cursor: pointer; }
.building .house { transform-box: fill-box; transform-origin: center bottom; }
.building:hover .body { stroke: var(--bone); }
.building .body { fill: #1b1a21; stroke: #3a3844; stroke-width: 1.5; }
.building .roof { fill: #121117; stroke: #3a3844; stroke-width: 1.5; }
.building .win { fill: var(--human); filter: url(#glow-soft); }
.building .name { font-family: 'Special Elite', monospace; font-size: 13px; fill: var(--bone); text-anchor: middle;
                  paint-order: stroke; stroke: #000; stroke-width: 3px; pointer-events: none; }
.building .count { font-size: 10px; fill: var(--muted); text-anchor: middle; paint-order: stroke; stroke: #000;
                   stroke-width: 3px; pointer-events: none; }
.building .aura { fill: url(#bloodAura); opacity: 0; transform-box: fill-box; transform-origin: center; }
.building .zed { font-size: 22px; text-anchor: middle; opacity: 0; pointer-events: none; }
.building .plank { fill: var(--wood); stroke: #3b2512; stroke-width: 1; display: none; }
.building .pip { fill: #c89a5a; stroke: #3b2512; }

.building.infected .win { fill: var(--infected); animation: blink .5s steps(2) infinite; }
.building.infected .body { stroke: var(--infected); }
.building.zombie .body { fill: #2a070c; stroke: var(--blood); }
.building.zombie .roof { fill: #1a0408; stroke: var(--blood); }
.building.zombie .win { fill: var(--blood); filter: url(#glow); animation: blink 1.2s infinite; }
.building.zombie .name { fill: #ff8a8a; }
.building.zombie .aura { opacity: .9; animation: breathe 2.4s ease-in-out infinite; }
.building.zombie .zed { opacity: 1; animation: bob 1.6s ease-in-out infinite; }
.building.barricaded .plank { display: block; }
.building.barricaded .win { opacity: .35; }

/* One-shot animations */
.building.turning .house { animation: turn .7s ease-out; }
.building.turning .aura { opacity: 1; animation: burst 1s ease-out; }
.building.bitten .house { animation: jolt .4s ease-out; }
.building.hit .house { animation: jolt .3s ease-out; }
.building.breaking .plank { display: block; animation: fall .9s ease-in forwards; }
.building.nailed .house { animation: nail .35s ease-out; }
.building.tip .body { stroke: var(--human); stroke-width: 4; }
@keyframes blink { 50% { opacity: .45; } }
@keyframes breathe { 50% { opacity: .5; } }
@keyframes burst { from { transform: scale(2.2); } }
@keyframes turn { 0% { transform: scale(1); } 30% { transform: scale(1.25) rotate(-4deg); } 60% { transform: scale(.92) rotate(3deg); } 100% { transform: scale(1); } }
@keyframes jolt { 25% { transform: translateX(-4px); } 50% { transform: translateX(4px); } 75% { transform: translateX(-2px); } }
@keyframes nail { 40% { transform: scale(.92); } }
@keyframes fall { to { transform: translateY(40px) rotate(60deg); opacity: 0; } }
@keyframes bob { 50% { transform: translateY(-3px); } }

/* Cure animation — green glow flash when a building is healed */
.building.cured .house { animation: cure 0.8s ease-out; }
@keyframes cure {
  0%   { filter: drop-shadow(0 0 0 #8ee59e); }
  30%  { filter: drop-shadow(0 0 12px #8ee59e); }
  100% { filter: drop-shadow(0 0 0 #8ee59e); }
}
.building.cured .body { stroke: var(--green); stroke-width: 3; }

.orb { fill: #ff2a36; filter: url(#glow); }

.zone-name { font-family: Creepster, cursive; font-size: 30px; fill: rgba(233,227,211,.06); letter-spacing: 4px; }
.fog { animation: drift 38s ease-in-out infinite alternate; }
.fog.two { animation-duration: 52s; animation-direction: alternate-reverse; }
@keyframes drift { from { transform: translateX(-60px); } to { transform: translateX(60px); } }
.bats { animation: fly 16s linear infinite; }
.bat { animation: flap .25s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: center; }
@keyframes fly { 0% { transform: translate(1050px, 120px); } 100% { transform: translate(-80px, 40px); } }
@keyframes flap { to { transform: scaleY(.4); } }

/* Shake, flash, toast, hint */
.board.shake { animation: shake .45s ease-out; }
@keyframes shake { 20% { transform: translate(-6px, 3px); } 40% { transform: translate(5px, -4px); } 60% { transform: translate(-3px, 2px); } 80% { transform: translate(2px, -1px); } }
.flash { position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle, rgba(208,16,30,.0), rgba(208,16,30,.45)); opacity: 0; }
.flash.on { animation: flash .7s ease-out; }
@keyframes flash { 10% { opacity: 1; } 100% { opacity: 0; } }
.toast { position: absolute; top: 56px; z-index: 2; left: 50%; transform: translateX(-50%); max-width: 80%;
         background: rgba(10,8,10,.92); border: 1px solid var(--human); color: var(--human); text-align: center;
         font-family: 'Special Elite', monospace; padding: 8px 14px; border-radius: 10px; transition: opacity .4s; }
.hint { z-index: 3; position: absolute; left: 14px; top: 12px; color: var(--bone); font-family: 'Special Elite', monospace;
        background: rgba(0,0,0,.65); padding: 6px 12px; border-radius: 8px; font-size: .8rem; }
.hidden { opacity: 0; pointer-events: none; }

/* Turn-based controls, danger marks, levels */
button.big { padding: 12px 10px !important; font-size: 1em; }
button.big small { opacity: .65; font-weight: 400; }
#btn-next.ready { animation: callout 1.2s ease-in-out infinite; }
@keyframes callout { 50% { box-shadow: 0 0 22px rgba(255,60,70,.85); } }
#btn-auto.on { border-color: var(--human); color: var(--human); }
.building.danger .body { stroke: var(--blood); stroke-width: 3; stroke-dasharray: 5 4; animation: march 1s linear infinite; }
.building.danger .name { fill: #ffb0b0; }
@keyframes march { to { stroke-dashoffset: -18; } }
.building.offmap, .offmap { display: none; }
.no-strength .pips { display: none; }
.label b { color: var(--bone); }
.wide { max-width: 640px; }
.level-list { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 18px; }
.level-card { text-align: left; padding: 14px !important; display: grid; gap: 4px; }
.level-card .lv-name { font-family: Creepster, cursive; font-size: 1.35rem; letter-spacing: 1px; color: var(--blood); }
.level-card .lv-map { font-size: .78rem; color: var(--muted); }
.level-card .lv-stars { font-size: 1.1rem; letter-spacing: 3px; }
.lesson-text { font-family: 'Special Elite', monospace; font-size: 1.05rem !important; }
.goal { color: var(--green); font-weight: 600; }
.stars, .lv-stars { color: var(--human); text-shadow: 0 0 12px rgba(255,211,107,.5); }
.stars { font-size: 2.4rem; letter-spacing: 8px; margin: 6px 0 14px; }
.small-btn { margin-top: 8px; font-size: .8rem; padding: 6px !important; }

.legend { display: grid; gap: 4px; font-size: .76em; color: var(--bone); }
.legend span { display: flex; align-items: center; gap: 7px; }
.sw { width: 12px; height: 12px; border-radius: 3px; display: inline-block; flex: none; }
.sw.human { background: var(--human); box-shadow: 0 0 6px var(--human); }
.sw.bitten { background: var(--infected); animation: blink .5s steps(2) infinite; }
.sw.zombie { background: var(--blood); box-shadow: 0 0 6px var(--blood); }
.sw.wood { background: repeating-linear-gradient(45deg, var(--wood) 0 4px, #3b2512 4px 6px); }
.sw.danger { border: 2px dashed var(--blood); }

.legend .ev { display: block; margin-top: 4px; color: var(--human); font-size: .74em; }
.report { margin-top: 10px; border-top: 1px solid var(--line); padding-top: 8px; }
.report h3 { margin: 0 0 4px; font-family: Creepster, cursive; font-weight: 400; letter-spacing: 2px; color: var(--blood); font-size: 1.1em; }
.report p { margin: 3px 0; font-family: 'Special Elite', monospace; font-size: .84em; animation: in .4s ease; }
.report p.event { color: #111; background: var(--human); padding: 5px 8px; border-radius: 6px; font-weight: 600; }
.report p.bad { color: #ff9a9a; }
.report p.good { color: var(--green); }
.unused-report-close { position: absolute; right: 8px; top: 6px; background: none; border: 0; color: var(--muted); font-size: .9rem; }
.building.crowd .body { stroke: var(--human); stroke-width: 4; }
.building.crowd .house { animation: jolt .4s ease-out 3; }
.road-x { font-size: 22px; fill: var(--human); text-anchor: middle; dominant-baseline: central; font-weight: 700;
          paint-order: stroke; stroke: #000; stroke-width: 4px; pointer-events: none; }
.blood { fill: #b0101c; pointer-events: none; }
.lightning { position: absolute; inset: 0; pointer-events: none; background: rgba(210,220,255,.55); opacity: 0; }
.lightning.on { animation: strike 1.1s ease-out; }
@keyframes strike { 0% { opacity: 0; } 4% { opacity: 1; } 10% { opacity: .1; } 16% { opacity: .8; } 100% { opacity: 0; } }

/* Tabs under the controls: everything fits without scrolling */
.tabs-card { display: flex; flex-direction: column; min-height: 0; flex: 1 1 auto; }
.tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; margin-bottom: 10px; }
.panel .tabs .tab { padding: 7px 2px; font-size: .72em; white-space: nowrap; background: transparent; border-color: var(--line); position: relative; }
.panel .tabs .tab.active { border-color: var(--blood); background: #2a0d12; color: #fff; }
.tab-page { overflow-y: auto; min-height: 0; flex: 1; }
.hidden-page { display: none; }
.tab-page > button { margin-top: 6px; }
#report-lines { max-height: 190px; overflow-y: auto; }
.tab-page .log { max-height: none; }
.dot { position: absolute; top: 5px; right: 6px; width: 7px; height: 7px; border-radius: 50%; background: var(--blood); }

/* Overlays */
.overlay { overflow-y: auto; position: fixed; inset: 0; display: grid; place-items: center; z-index: 20;
           background: radial-gradient(circle, rgba(40,4,8,.85), rgba(0,0,0,.96)); transition: opacity .6s; }
.loading-box, .end-box { text-align: center; padding: 34px; max-width: 520px; }
.flicker-text { font-family: 'Special Elite', monospace; color: var(--muted); animation: flicker 3s infinite; }
.loader { width: 240px; height: 4px; background: #222; margin: 18px auto 0; overflow: hidden; border-radius: 2px; }
.loader div { width: 40%; height: 100%; background: var(--blood); animation: load 1.2s ease-in-out infinite; }
@keyframes load { from { transform: translateX(-100%); } to { transform: translateX(260%); } }
.end-box { background: rgba(12,10,12,.94); border: 1px solid var(--blood); border-radius: 18px;
           box-shadow: 0 0 60px rgba(208,16,30,.35); }
.end-kicker { font-family: 'Special Elite', monospace; color: var(--muted); letter-spacing: 3px; text-transform: uppercase; }
.end-box p { font-size: 1rem; line-height: 1.5; }
.rank { font-family: Creepster, cursive; font-size: 1.7rem; color: var(--green); letter-spacing: 2px; }
.rules { text-align: left; list-style: none; padding: 0; margin: 16px 0 20px; display: grid; gap: 8px;
         font-family: 'Special Elite', monospace; font-size: .92rem; }

.panel { font-size: clamp(14px, 1.7vh, 20px); }
.panel .tabs .tab { font-size: .9em !important; }
.legend { font-size: .9em !important; gap: .45em; }
.legend .ev { font-size: .85em !important; }
.mission { display: grid; gap: .35em; }
.mission-row { display: flex; justify-content: space-between; align-items: center; padding: .35em .6em; border-radius: 8px;
               background: rgba(255,255,255,.03); border: 1px solid var(--line); color: var(--muted); transition: .3s; }
.mission-row b { color: var(--bone); }
.mission-row .st { color: #555; letter-spacing: 2px; }
.mission-row.ok { border-color: rgba(255,211,107,.5); color: var(--bone); }
.mission-row.ok .st { color: var(--human); text-shadow: 0 0 10px rgba(255,211,107,.5); }
.mission-tip { margin: .5em 0 0; color: var(--muted); font-size: .85em; }
.resizer { cursor: col-resize; position: relative; }
.resizer::after { content: ""; position: absolute; left: 5px; top: 40%; width: 4px; height: 60px; border-radius: 2px;
                  background: #3a2a2c; transition: background .2s; }
.resizer:hover::after, body.resizing .resizer::after { background: var(--blood); }
body.resizing { cursor: col-resize; user-select: none; }

@media (max-width: 900px) {
  body { overflow: auto; }
  .layout { height: auto; grid-template-columns: 1fr; gap: 14px; }
  .board { aspect-ratio: 1000 / 720; }
  .level-list { grid-template-columns: 1fr; }
  .resizer { display: none; }
  .hud { flex-wrap: wrap; height: auto; padding: 8px 12px; gap: 10px; }
}

/* Halloween decor: purely visual, never blocks a click */
.decor { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 2; }
.decor .corner { position: absolute; top: 0; width: clamp(90px, 13vw, 170px); color: rgba(220, 220, 230, .32);
                 filter: drop-shadow(0 0 3px rgba(0,0,0,.9)); }
.decor .corner.tl { left: 0; }
.decor .corner.tr { right: 0; transform: scaleX(-1); }
.decor .web { width: 100%; display: block; }
.decor .spider { position: absolute; top: 0; left: clamp(52px, 8vw, 104px); display: flex; flex-direction: column;
                 align-items: center; animation: spider-drop 9s ease-in-out infinite; }
.decor .spider .thread { width: 1px; height: 40px; background: rgba(220, 220, 230, .45); }
.decor .spider .body { font-size: 20px; filter: grayscale(1) brightness(.5) drop-shadow(0 0 2px #000); margin-top: -4px; }
@keyframes spider-drop { 0%, 100% { transform: translateY(-30px); } 45%, 60% { transform: translateY(40px); } }
.decor .pumpkin { position: absolute; bottom: 8px; font-size: clamp(26px, 3vw, 40px);
                  filter: drop-shadow(0 0 10px rgba(255, 130, 20, .85)); animation: pumpkin-glow 3.2s ease-in-out infinite; }
.decor .pumpkin.p1 { left: 14px; }
.decor .pumpkin.p2 { right: 14px; font-size: clamp(20px, 2.3vw, 30px); animation-delay: -1.4s; }
@keyframes pumpkin-glow { 0%, 100% { filter: drop-shadow(0 0 6px rgba(255,130,20,.5)) brightness(.85); }
                          50% { filter: drop-shadow(0 0 16px rgba(255,140,30,1)) brightness(1.1); } }
.decor .bat { position: absolute; left: -60px; font-size: 22px; opacity: 0; filter: brightness(.35) drop-shadow(0 0 2px #000);
              animation: bat-fly 23s linear infinite; }
.decor .bat.b1 { top: 12%; }
.decor .bat.b2 { top: 22%; font-size: 16px; animation-delay: -8s; animation-duration: 29s; }
.decor .bat.b3 { top: 6%; font-size: 13px; animation-delay: -17s; animation-duration: 35s; }
@keyframes bat-fly { 0% { transform: translate(0, 0); opacity: 0; } 2% { opacity: .9; }
                     25% { transform: translate(28vw, 30px); } 50% { transform: translate(55vw, -10px); }
                     75% { transform: translate(80vw, 25px); } 30%, 95% { opacity: .9; }
                     100% { transform: translate(110vw, 0); opacity: 0; } }
.decor .fog { position: absolute; left: -50%; right: -50%; bottom: -10%; height: 45%;
              background: radial-gradient(ellipse at 30% 80%, rgba(170,170,190,.10), transparent 60%),
                          radial-gradient(ellipse at 70% 90%, rgba(170,170,190,.08), transparent 55%);
              animation: fog-drift 40s ease-in-out infinite alternate; }
@keyframes fog-drift { from { transform: translateX(-8%); } to { transform: translateX(8%); } }
@media (prefers-reduced-motion: reduce) { .decor * { animation: none !important; } .decor .bat { display: none; } }

/* Level twist banner */
.twist { position: absolute; top: 34%; left: 50%; transform: translateX(-50%); z-index: 4; max-width: 70%;
         text-align: center; padding: 18px 26px; border-radius: 14px; background: rgba(10,4,6,.92);
         border: 2px solid var(--blood); box-shadow: 0 0 60px rgba(208,16,30,.6); pointer-events: none;
         animation: twist-in .5s cubic-bezier(.2,1.4,.4,1); }
.twist b { display: block; font-family: Creepster, cursive; font-weight: 400; font-size: 2.2rem; color: var(--blood);
           letter-spacing: 3px; margin-bottom: 6px; }
.twist span { font-family: 'Special Elite', monospace; color: var(--bone); font-size: 1.05rem; }
@keyframes twist-in { from { transform: translateX(-50%) scale(1.6); opacity: 0; } }
.twist-warn { color: #ffb347; font-family: 'Special Elite', monospace; font-size: .92rem !important; }
.board.blackout::after { content: ""; position: absolute; inset: 0; background: #000; z-index: 3; pointer-events: none;
                         animation: blackout 2.6s ease-out forwards; }
@keyframes blackout { 0%, 8% { opacity: .95; } 12% { opacity: .2; } 16%, 40% { opacity: .9; } 100% { opacity: 0; } }
.board.covered #map { filter: grayscale(.6) contrast(1.1); }
.board.covered::before { content: "📡 ALARMS CUT · BITES HIDDEN"; position: absolute; bottom: 14px; left: 50%; z-index: 3;
                         transform: translateX(-50%); font-family: 'Special Elite', monospace; color: #ffb347;
                         letter-spacing: 2px; animation: flicker 2s infinite; pointer-events: none; }
.building.hunted .body { stroke: #ffb347; stroke-width: 3; }
.building.hunted .name { fill: #ffb347; }
.building.advice .body { stroke: #ffd36b; stroke-width: 4; animation: blink .6s steps(2) 3; }

/* Dawn debrief */
.end-box.wide { max-width: 640px; }
.debrief { text-align: left; margin: 10px 0 14px; }
.debrief h2 { font-family: Creepster, cursive; font-weight: 400; color: var(--blood); letter-spacing: 2px; margin: 0 0 4px; }
#chart { width: 100%; height: auto; display: block; }
#chart .axis { stroke: #333; } #chart text { fill: var(--muted); font-size: 10px; font-family: Inter, sans-serif; }
#chart .line { fill: none; stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
.chart-key { display: flex; gap: 14px; flex-wrap: wrap; font-size: .85rem; color: var(--muted); margin: 2px 0 8px; }
.chart-key i { display: inline-block; width: 14px; height: 4px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }
.moments { margin: 0 0 10px; padding-left: 18px; font-family: 'Special Elite', monospace; font-size: .9rem; line-height: 1.5; }

/* Story documents */
.tabs { grid-template-columns: repeat(4, 1fr) !important; }
.note { text-align: left; margin: 10px auto 14px; padding: 12px 16px; border-radius: 6px; max-width: 440px;
        font-family: 'Special Elite', monospace; font-size: .9rem; line-height: 1.45; transform: rotate(-.6deg);
        box-shadow: 0 8px 30px rgba(0,0,0,.6); animation: note-in .7s ease-out; }
.note p { margin: 0 0 4px; font-size: .9rem !important; }
.note .note-title { font-weight: 700; letter-spacing: 1px; text-transform: uppercase; font-size: .75rem !important; opacity: .75; margin-bottom: 8px; }
.note .note-hint { margin-top: 8px; padding-top: 6px; border-top: 1px dashed currentColor; opacity: .9; }
.note.sms { background: #10131a; color: #cfe3ff; border-left: 4px solid #3a7bd5; }
.note.log { background: #e9dfc4; color: #2b2116; }
.note.email { background: #f2f2f2; color: #1c1c1c; border-top: 6px solid #b3121f; }
.note.notebook { background: repeating-linear-gradient(#efe6cf 0 22px, #c9d6e8 22px 23px); color: #1e2a4a; }
.note.formula { background: #d9e8d2; color: #16301b; transform: rotate(1deg); }
.note.list { background: #e9dfc4; color: #2b2116; }
.note.list .faded { opacity: .5; }
.note.list .you { color: #b3121f; font-weight: 700; animation: flicker 2.4s infinite; }
@keyframes note-in { from { opacity: 0; transform: translateY(14px) rotate(-3deg); } }
.dossier .note { max-width: none; transform: none; animation: none; margin: 0 0 10px; }
.dossier .locked { color: var(--muted); font-family: 'Special Elite', monospace; font-size: .85em; margin: 0 0 8px; }
"""


def install():
    """Add the style sheet to the page."""
    tag = document.createElement("style")
    tag.textContent = CSS
    document.head.appendChild(tag)

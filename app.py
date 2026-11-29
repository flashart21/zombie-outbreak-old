"""ZombieOutbreak: the Streamlit interface. All the game logic lives in zombie/."""

import time

import plotly.graph_objects as go
import streamlit as st

from zombie.campus import load_campus
from zombie.events import draw_event, load_events
from zombie.simulation import QUARANTINE, ZOMBIE, new_simulation, step, students_saved
from zombie.strategy import STRATEGIES, advice, compare

BLOOD = "#c1121f"
HUMAN_GREEN = "#7bd88f"
BARRICADE = "#8d8d8d"
FOG = "#e6e1d6"
# Where each zone name is written on the map (same x, y units as campus.json).
ZONE_LABELS = {"entrance": (360, 45), "academic": (170, 110), "campus life": (650, 420),
               "dorms": (940, 180), "sports": (650, 680)}

st.set_page_config(page_title="ZombieOutbreak", page_icon="🧟", layout="wide")

# Spooky look: horror font for titles, dark gradient, glowing red accents.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Creepster&family=Special+Elite&display=swap');
    .stApp { background: radial-gradient(circle at 50% 0%, #1d0b0e 0%, #0b0b0d 60%); }
    h1, h2, h3 { font-family: 'Creepster', cursive !important; letter-spacing: 2px; color: #c1121f !important;
                 text-shadow: 0 0 12px rgba(193,18,31,.6); }
    .radio-log { font-family: 'Special Elite', monospace; background: #111114; border-left: 3px solid #c1121f;
                 padding: .5rem .8rem; margin-bottom: .4rem; color: #e6e1d6; font-size: .92rem; }
    .score { font-family: 'Creepster', cursive; font-size: 2.6rem; color: #7bd88f; text-align: center;
             text-shadow: 0 0 14px rgba(123,216,143,.5); }
    .stButton button { border: 1px solid #c1121f; background: #140608; }
    .stButton button:hover { box-shadow: 0 0 14px rgba(193,18,31,.7); color: #fff; }
    header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; }
    h1 { animation: flicker 6s infinite; font-size: 3.4rem !important; }
    @keyframes flicker { 0%, 18%, 22%, 62%, 64%, 100% { opacity: 1; } 20%, 63% { opacity: .35; } }
    .stApp::before { content: ""; position: fixed; inset: -50%; pointer-events: none; z-index: 0;
        background: radial-gradient(ellipse at 30% 40%, rgba(120,120,140,.07), transparent 40%),
                    radial-gradient(ellipse at 70% 60%, rgba(120,120,140,.06), transparent 45%);
        animation: fog 40s linear infinite alternate; }
    @keyframes fog { from { transform: translateX(-6%); } to { transform: translateX(6%); } }
    .bar { height: 14px; border-radius: 7px; background: #c1121f; overflow: hidden; margin: .2rem 0 .3rem; }
    .bar > div { height: 100%; background: linear-gradient(90deg, #4caf6a, #7bd88f); transition: width .4s; }
    .banner { font-family: 'Creepster', cursive; font-size: 2rem; text-align: center; padding: .6rem;
              border: 1px solid #c1121f; border-radius: 8px; background: rgba(193,18,31,.12); color: #e6e1d6;
              text-shadow: 0 0 10px rgba(193,18,31,.8); animation: pulse 2s infinite; }
    @keyframes pulse { 50% { box-shadow: 0 0 22px rgba(193,18,31,.6); } }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_campus():
    return load_campus("data/campus.json")


@st.cache_resource
def get_events():
    return load_events("data/events.json")


def draw_map(graph, state, highlight=(), fresh=()):
    """Draw the campus: green humans, blood-red zombies, grey barricades.

    `fresh` are the buildings that fell this turn: they get a bigger glow.
    """
    fig = go.Figure()

    # Faint zone names in the background, in empty corners of each zone.
    for zone, (x, y) in ZONE_LABELS.items():
        fig.add_annotation(
            x=x, y=-y, text=zone.upper(), showarrow=False,
            font=dict(family="Creepster, cursive", size=26, color="rgba(230,225,214,0.07)"))

    # Paths: red when both ends are zombies, dark otherwise.
    for a, b in graph.edges:
        infected = state[a] == ZOMBIE and state[b] == ZOMBIE
        fig.add_trace(go.Scatter(
            x=[graph.nodes[a]["x"], graph.nodes[b]["x"]],
            y=[-graph.nodes[a]["y"], -graph.nodes[b]["y"]],
            mode="lines", hoverinfo="skip",
            line=dict(color="rgba(193,18,31,0.55)" if infected else "#33333b", width=3 if infected else 2)))

    # Glow under every zombie building, stronger for the ones that just fell.
    zombies = [n for n in graph if state[n] == ZOMBIE]
    fig.add_trace(go.Scatter(
        x=[graph.nodes[n]["x"] for n in zombies], y=[-graph.nodes[n]["y"] for n in zombies],
        mode="markers", hoverinfo="skip",
        marker=dict(size=[(70 if n in fresh else 40) + graph.nodes[n]["students"] / 8 for n in zombies],
                    color=["rgba(255,60,60,0.35)" if n in fresh else "rgba(193,18,31,0.18)" for n in zombies])))

    colors = {ZOMBIE: BLOOD, QUARANTINE: BARRICADE}
    icons = {ZOMBIE: "🧟", QUARANTINE: "🚧"}  # humans get no icon
    nodes = list(graph.nodes)
    fig.add_trace(go.Scatter(
        x=[graph.nodes[n]["x"] for n in nodes],
        y=[-graph.nodes[n]["y"] for n in nodes],
        mode="markers+text",
        marker=dict(
            size=[14 + graph.nodes[n]["students"] / 8 for n in nodes],
            color=[colors.get(state[n], HUMAN_GREEN) for n in nodes],
            line=dict(color=["#ffd166" if n in highlight else "#0b0b0d" for n in nodes],
                      width=[4 if n in highlight else 1 for n in nodes]),
            symbol=["square" if state[n] == QUARANTINE else "circle" for n in nodes]),
        text=[f"{icons.get(state[n], '')} {graph.nodes[n]['name']}" for n in nodes],
        textposition="bottom center", textfont=dict(color=FOG, size=11),
        hovertext=[f"{graph.nodes[n]['name']}<br>{graph.nodes[n]['students']} students<br>{state[n]}"
                   for n in nodes],
        hoverinfo="text"))
    fig.update_layout(
        showlegend=False, height=560, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False, range=[-40, 980]), yaxis=dict(visible=False, range=[-710, 0]))
    return fig


def reset(graph, start, p, closed, seed):
    st.session_state.sim = new_simulation(graph, start, p, closed, seed)
    st.session_state.log = [f"Patient zero spotted in the {graph.nodes[start]['name']}. It begins."]
    st.session_state.settings = (start, p, tuple(closed), seed)
    st.session_state.fresh = [start]


def play_turn(graph):
    sim = st.session_state.sim
    message, boosted = draw_event(sim, get_events())
    new = step(sim, boosted)
    st.session_state.fresh = new
    lines = [f"Turn {sim.turn}: " + (", ".join(graph.nodes[n]["name"] for n in new) + " fell."
                                     if new else "the barricades hold.")]
    if message:
        lines.insert(0, f"📻 {message}")
    st.session_state.log = lines + st.session_state.log


graph = get_campus()
names = {node: graph.nodes[node]["name"] for node in graph}

st.title("🧟 ZombieOutbreak")
st.markdown("*Night falls on campus. Something is spreading from building to building. "
            "You can barricade three buildings. Choose wisely.*")

with st.sidebar:
    st.header("Outbreak settings")
    start = st.selectbox("Patient zero", list(graph), format_func=names.get,
                         index=list(graph).index("amphis"))
    p = st.slider("Infection probability p", 0.05, 0.9, 0.4, 0.05)
    seed = st.number_input("Random seed", 0, 10**6, 13)
    closed = st.multiselect("Barricade up to 3 buildings", [n for n in graph if n != start],
                            format_func=names.get, max_selections=3)
    st.caption("Same seed = same outbreak, so you can replay and compare.")

if st.session_state.get("settings") != (start, p, tuple(closed), seed):
    reset(graph, start, p, closed, seed)
sim = st.session_state.sim

col_map, col_side = st.columns([3, 1])
with col_side:
    if st.button("▶ Next turn", width="stretch", disabled=sim.over):
        play_turn(graph)
    autoplay = st.button("⏩ Run to the end", width="stretch", disabled=sim.over)
    if st.button("↺ Reset", width="stretch"):
        reset(graph, start, p, closed, seed)
    sim = st.session_state.sim
    total = sum(graph.nodes[n]["students"] for n in graph)
    saved = students_saved(sim)
    st.markdown(f"<div class='score'>{saved} / {total}</div>"
                f"<div class='bar'><div style='width:{100 * saved / total:.0f}%'></div></div>",
                unsafe_allow_html=True)
    st.caption(f"students still human · turn {sim.turn}")
    if sim.over:
        verdict = "THE CAMPUS IS LOST" if saved < 0.2 * total else f"{100 * saved / total:.0f}% SURVIVED"
        st.markdown(f"<div class='banner'>☠️ {verdict}</div>", unsafe_allow_html=True)
    elif not closed:
        st.caption("No barricades: the whole campus will fall. The only question is how fast.")
    st.subheader("Radio log")
    for line in st.session_state.log[:8]:
        st.markdown(f"<div class='radio-log'>{line}</div>", unsafe_allow_html=True)

tip = st.session_state.get("tip", [])
with col_map:
    board = st.empty()
    if autoplay:
        # Watch the outbreak spread: redraw the map after every turn.
        while not sim.over:
            play_turn(graph)
            board.plotly_chart(draw_map(sim.graph, sim.state, tip, st.session_state.fresh),
                               width="stretch", key=f"map-{sim.turn}")
            time.sleep(0.45)
        st.rerun()
    board.plotly_chart(draw_map(sim.graph, sim.state, tip, st.session_state.get("fresh", [])),
                       width="stretch")

st.header("Survivor's guide")
col_a, col_b = st.columns(2)
with col_a:
    if st.button("💡 Advice: which buildings should I close?"):
        st.session_state.tip = advice(graph, 3, exclude=[start])
        st.rerun()
    if tip:
        st.write("Close **" + "**, **".join(names[n] for n in tip) + "** (outlined in yellow).")
        st.caption("They have the highest betweenness centrality: the largest share of "
                   "shortest paths between buildings goes through them.")
with col_b:
    if st.button("🧪 Compare strategies (100 outbreaks each)"):
        with st.spinner("Simulating 300 outbreaks..."):
            st.session_state.results = compare(graph, start, p, runs=100, seed=seed)
    results = st.session_state.get("results")
    if results:
        bars = go.Figure(go.Bar(x=list(results), y=[r["saved"] for r in results.values()],
                                marker_color=[BLOOD, BARRICADE, HUMAN_GREEN]))
        bars.update_layout(height=280, title="Average students saved", template="plotly_dark",
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(bars, width="stretch")

if results := st.session_state.get("results"):
    curves = go.Figure()
    longest = max(len(r["curve"]) for r in results.values())
    for name, color in zip(STRATEGIES, [BLOOD, BARRICADE, HUMAN_GREEN]):
        curve = results[name]["curve"]
        curve = curve + [curve[-1]] * (longest - len(curve))  # a finished outbreak stays flat
        curves.add_trace(go.Scatter(y=curve, name=name, line=dict(color=color, width=3)))
    curves.update_layout(height=320, title="Zombie buildings per turn (average)",
                         xaxis_title="Turn", yaxis_title="Zombie buildings", template="plotly_dark",
                         paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(curves, width="stretch")

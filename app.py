"""ZombieOutbreak: the Streamlit interface. All the game logic lives in zombie/."""

import plotly.graph_objects as go
import streamlit as st

from zombie.campus import load_campus
from zombie.events import draw_event, load_events
from zombie.simulation import (QUARANTINE, ZOMBIE, new_simulation, run_to_end,
                               step, students_saved)
from zombie.strategy import STRATEGIES, advice, compare

BLOOD = "#c1121f"
HUMAN_GREEN = "#7bd88f"
BARRICADE = "#8d8d8d"
FOG = "#e6e1d6"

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
    .stButton button { border: 1px solid #c1121f; }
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


def draw_map(graph, state, highlight=()):
    """Draw the campus: green humans, blood-red zombies, grey barricades."""
    fig = go.Figure()
    for a, b in graph.edges:
        fig.add_trace(go.Scatter(
            x=[graph.nodes[a]["x"], graph.nodes[b]["x"]],
            y=[-graph.nodes[a]["y"], -graph.nodes[b]["y"]],
            mode="lines", line=dict(color="#3a3a42", width=2), hoverinfo="skip"))

    colors = {ZOMBIE: BLOOD, QUARANTINE: BARRICADE}
    icons = {ZOMBIE: "🧟", QUARANTINE: "🚧"}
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
        xaxis=dict(visible=False, range=[-40, 980]), yaxis=dict(visible=False, range=[-660, 0]))
    return fig


def reset(graph, start, p, closed, seed):
    st.session_state.sim = new_simulation(graph, start, p, closed, seed)
    st.session_state.log = [f"Patient zero spotted in the {graph.nodes[start]['name']}. It begins."]
    st.session_state.settings = (start, p, tuple(closed), seed)


def play_turn(graph):
    sim = st.session_state.sim
    message, boosted = draw_event(sim, get_events())
    new = step(sim, boosted)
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
    if st.button("⏩ Run to the end", width="stretch", disabled=sim.over):
        while not sim.over:
            play_turn(graph)
    if st.button("↺ Reset", width="stretch"):
        reset(graph, start, p, closed, seed)
    sim = st.session_state.sim
    st.markdown(f"<div class='score'>{students_saved(sim)} / "
                f"{sum(graph.nodes[n]['students'] for n in graph)}</div>", unsafe_allow_html=True)
    st.caption(f"students still human · turn {sim.turn}")
    if sim.over:
        st.error("☠️ Outbreak over. The campus is quiet... for now.")
    elif not closed:
        st.caption("No barricades: the whole campus will fall. The only question is how fast.")
    st.subheader("Radio log")
    for line in st.session_state.log[:8]:
        st.markdown(f"<div class='radio-log'>{line}</div>", unsafe_allow_html=True)

tip = st.session_state.get("tip", [])
with col_map:
    st.plotly_chart(draw_map(sim.graph, sim.state, highlight=tip), width="stretch")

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

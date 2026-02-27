import streamlit as st
import pyarrow.parquet as pq
import os
import pandas as pd
import plotly.graph_objects as go
from PIL import Image
import time
import numpy as np
from scipy.ndimage import gaussian_filter

st.set_page_config(layout="wide")
st.title("LILA Player Journey Visualizer")

plot_container = st.empty()

# --------------------------------------------------
# LOAD FILE PATHS
# --------------------------------------------------

base_path = "player_data"
files = []

for root, _, filenames in os.walk(base_path):
    for f in filenames:
        if f.endswith(".nakama-0"):
            files.append(os.path.join(root, f))

# --------------------------------------------------
# LOAD ALL DATA
# --------------------------------------------------

@st.cache_data
def load_all_data(file_list):
    dfs = []

    for f in file_list:
        try:
            table = pq.read_table(f)
            df_temp = table.to_pandas()
            df_temp["source_file"] = f
            dfs.append(df_temp)
        except:
            continue

    df_all = pd.concat(dfs, ignore_index=True)

    df_all["event"] = df_all["event"].apply(
        lambda x: x.decode("utf-8") if isinstance(x, bytes) else x
    )

    df_all["is_bot"] = df_all["user_id"].astype(str).str.isnumeric()
    df_all["date"] = df_all["source_file"].apply(
        lambda x: os.path.basename(os.path.dirname(x))
    )

    return df_all


df_all = load_all_data(files)

# --------------------------------------------------
# SIDEBAR DATASET INFO
# --------------------------------------------------

st.sidebar.header("Dataset Info")
st.sidebar.write("Files:", len(files))
st.sidebar.write("Rows:", len(df_all))
st.sidebar.write("Unique Matches:", df_all["match_id"].nunique())
st.sidebar.write("Unique Players:", df_all["user_id"].nunique())

# --------------------------------------------------
# MAP FILTER
# --------------------------------------------------

map_list = sorted(df_all["map_id"].unique())
selected_map = st.sidebar.selectbox("Select Map", map_list)
df_all = df_all[df_all["map_id"] == selected_map]

# --------------------------------------------------
# DATE FILTER
# --------------------------------------------------

dates = ["All"] + sorted(df_all["date"].unique())
selected_date = st.sidebar.selectbox("Select Date", dates)

if selected_date != "All":
    df_all = df_all[df_all["date"] == selected_date]

# --------------------------------------------------
# MATCH SELECTION
# --------------------------------------------------

st.sidebar.header("Match Selection Mode")
mode = st.sidebar.radio("Mode", ["All Matches", "Multi-Player Matches Only"])

movement_matches = df_all[
    df_all["event"].isin(["Position", "BotPosition"])
]["match_id"].unique()

match_counts = df_all.groupby("match_id")["user_id"].nunique()

if mode == "Multi-Player Matches Only":
    valid_matches = [
        m for m in movement_matches
        if match_counts.get(m, 0) > 1
    ]
else:
    valid_matches = movement_matches

if len(valid_matches) == 0:
    st.warning("No matches found.")
    st.stop()

selected_match = st.sidebar.selectbox(
    "Select Match",
    sorted(valid_matches)
)

df = df_all[df_all["match_id"] == selected_match].copy()
df = df.sort_values("ts")

# --------------------------------------------------
# MATCH STATS
# --------------------------------------------------

unique_players = df["user_id"].nunique()
bot_count = df[df["is_bot"]]["user_id"].nunique()
human_count = unique_players - bot_count

kill_count = df[df["event"].isin(["Kill", "BotKill"])].shape[0]
player_death_count = df[df["event"].isin(["Killed", "BotKilled"])].shape[0]
storm_death_count = df[df["event"] == "KilledByStorm"].shape[0]

st.subheader("Match Stats")
st.write("Unique players:", unique_players)
st.write("Humans:", human_count)
st.write("Bots:", bot_count)
st.write("Kills:", kill_count)
st.write("Deaths (Player-caused):", player_death_count)
st.write("Storm Deaths:", storm_death_count)

# --------------------------------------------------
# MAP CONFIG
# --------------------------------------------------

MAP_CONFIG = {
    "AmbroseValley": {"scale": 900, "origin_x": -370, "origin_z": -473},
    "GrandRift": {"scale": 581, "origin_x": -290, "origin_z": -290},
    "Lockdown": {"scale": 1000, "origin_x": -500, "origin_z": -500},
}

def world_to_pixel(x, z):
    config = MAP_CONFIG[selected_map]
    u = (x - config["origin_x"]) / config["scale"]
    v = (z - config["origin_z"]) / config["scale"]
    return u * 1024, (1 - v) * 1024

# --------------------------------------------------
# LOAD MINIMAP
# --------------------------------------------------

image_path = f"player_data/minimaps/{selected_map}_Minimap.png"
if not os.path.exists(image_path):
    image_path = f"player_data/minimaps/{selected_map}_Minimap.jpg"

map_image = Image.open(image_path)

# --------------------------------------------------
# PLAYBACK
# --------------------------------------------------

unique_ts = df["ts"].sort_values().unique()
total_frames = len(unique_ts)

if "frame_index" not in st.session_state:
    st.session_state.frame_index = 0

if "is_playing" not in st.session_state:
    st.session_state.is_playing = False

col1, col2 = st.sidebar.columns(2)

if col1.button("▶ Play"):
    st.session_state.is_playing = True

if col2.button("⏸ Pause"):
    st.session_state.is_playing = False

st.session_state.frame_index = st.sidebar.slider(
    "Playback Frame",
    0,
    total_frames - 1,
    st.session_state.frame_index
)

# --------------------------------------------------
# VISUALIZATION OPTIONS
# --------------------------------------------------

st.sidebar.header("Visualization Options")

viz_mode = st.sidebar.radio("View Mode", ["Path Mode", "Heatmap Mode"])

show_movement = st.sidebar.checkbox("Show Movement", True)
show_kills = st.sidebar.checkbox("Show Kills", True)
show_deaths = st.sidebar.checkbox("Show Deaths", True)
show_loot = st.sidebar.checkbox("Show Loot", True)

st.sidebar.subheader("Heatmap Layers")

show_traffic = st.sidebar.checkbox("High Traffic Zones", True)
show_kill_zones = st.sidebar.checkbox("Kill Zones", False)
show_death_zones = st.sidebar.checkbox("Death Zones", False)

# --------------------------------------------------
# HEATMAP FUNCTION
# --------------------------------------------------

def add_density_layer(fig, data, colorscale, opacity, sigma=5):
    if data.empty:
        return

    heatmap, xedges, yedges = np.histogram2d(
        data["px"],
        data["py"],
        bins=80,
        range=[[0, 1024], [0, 1024]]
    )

    heatmap = gaussian_filter(heatmap, sigma=sigma)

    max_val = np.percentile(heatmap, 95)
    heatmap = heatmap / (max_val + 1e-9)
    heatmap = np.clip(heatmap, 0, 1)
    heatmap[heatmap < 0.02] = np.nan

    fig.add_trace(go.Heatmap(
        z=heatmap.T,
        x=xedges,
        y=yedges,
        colorscale=colorscale,
        opacity=opacity,
        showscale=False
    ))

# --------------------------------------------------
# FRAME RENDERING
# --------------------------------------------------

def render_frame(frame_idx):

    current_ts = unique_ts[frame_idx]
    df_plot = df[df["ts"] <= current_ts].copy()

    # Faster coordinate conversion
    coords = df_plot[["x", "z"]].values
    px_py = [world_to_pixel(x, z) for x, z in coords]
    df_plot["px"] = [p[0] for p in px_py]
    df_plot["py"] = [p[1] for p in px_py]

    fig = go.Figure()

    fig.update_layout(
        width=1400,
        height=950,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(range=[0, 1024], showgrid=False, visible=False),
        yaxis=dict(range=[1024, 0], showgrid=False, visible=False),
        showlegend=False
    )

    # Minimap background
    fig.add_layout_image(
        dict(
            source=map_image,
            x=0,
            y=0,
            sizex=1024,
            sizey=1024,
            xref="x",
            yref="y",
            sizing="stretch",
            layer="below",
            opacity=0.9
        )
    )

    # ---------------- PATH MODE ----------------
    if viz_mode == "Path Mode":

        # Movement
        if show_movement:
            movement = df_plot[df_plot["event"].isin(["Position", "BotPosition"])]

            for player_id, player_df in movement.groupby("user_id"):
                is_bot = player_df["is_bot"].iloc[0]

                if is_bot:
                    line_style = dict(width=2, dash="dot", color="gray")
                else:
                    line_style = dict(width=3, dash="solid", color="#00FF88")

                fig.add_trace(go.Scatter(
                    x=player_df["px"],
                    y=player_df["py"],
                    mode="lines",
                    line=line_style,
                    showlegend=False
                ))

        # Kill markers
        if show_kills:
            kills = df_plot[df_plot["event"].isin(["Kill", "BotKill"])]
            fig.add_trace(go.Scatter(
                x=kills["px"],
                y=kills["py"],
                mode="markers",
                marker=dict(size=10, color="red", symbol="x"),
                showlegend=False
            ))

        # Player deaths
        if show_deaths:
            player_deaths = df_plot[df_plot["event"].isin(["Killed", "BotKilled"])]
            fig.add_trace(go.Scatter(
                x=player_deaths["px"],
                y=player_deaths["py"],
                mode="markers",
                marker=dict(size=10, color="blue", symbol="circle"),
                showlegend=False
            ))

            # Storm deaths
            storm_deaths = df_plot[df_plot["event"] == "KilledByStorm"]
            fig.add_trace(go.Scatter(
                x=storm_deaths["px"],
                y=storm_deaths["py"],
                mode="markers",
                marker=dict(size=12, color="purple", symbol="star"),
                showlegend=False
            ))

        # Loot
        if show_loot:
            loot_events = ["Loot", "ItemPickup", "Pickup"]
            loot = df_plot[df_plot["event"].isin(loot_events)]
            fig.add_trace(go.Scatter(
                x=loot["px"],
                y=loot["py"],
                mode="markers",
                marker=dict(size=8, color="yellow", symbol="diamond"),
                showlegend=False
            ))

    # ---------------- HEATMAP MODE ----------------
    if viz_mode == "Heatmap Mode":

        if show_traffic:
            movement = df_plot[df_plot["event"].isin(["Position", "BotPosition"])]
            add_density_layer(fig, movement, "YlOrRd", 0.35, sigma=6)

        if show_kill_zones:
            kills = df_plot[df_plot["event"].isin(["Kill", "BotKill"])]
            add_density_layer(fig, kills, "Reds", 0.55, sigma=3)

        if show_death_zones:
            deaths = df_plot[df_plot["event"].isin(["Killed", "BotKilled", "KilledByStorm"])]
            add_density_layer(fig, deaths, "Blues", 0.55, sigma=3)

    plot_container.plotly_chart(fig, use_container_width=False)

# --------------------------------------------------
# INITIAL RENDER
# --------------------------------------------------

render_frame(st.session_state.frame_index)

# Playback
if st.session_state.is_playing:
    time.sleep(0.08)
    st.session_state.frame_index += 1

    if st.session_state.frame_index >= total_frames:
        st.session_state.frame_index = 0

    st.rerun()
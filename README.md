### LILA Player Journey Visualizer

An interactive analytics tool to visualize player movement, combat events, and gameplay patterns across different maps using parquet telemetry data.
Live App:
https://lila-player-journey.streamlit.app/

## 📌 Overview

This tool loads raw parquet telemetry files and visualizes:

Player journeys over time
Human vs Bot differentiation
Kill and death locations
Storm deaths
Loot pickup events
Heatmaps (traffic, kill zones, death zones)
Match playback timeline
It enables match-level analysis and spatial behavior insights.

## 🚀 Features

Core Capabilities

✔ Load and parse parquet telemetry data
✔ World coordinate → minimap coordinate transformation
✔ Visual differentiation between humans and bots
✔ Distinct markers for:

Kills

Player deaths

Storm deaths

Loot events
✔ Map / Date / Match filtering
✔ Timeline playback system
✔ Heatmap overlays
✔ Hosted and shareable via Streamlit Cloud

## 🗂 Project Structure

lila-player-journey/
│
├── app.py
├── requirements.txt
├── player_data/
│   ├── minimaps/
│   ├── <date folders with parquet files>
│
└── README.md
## ⚙️ Tech Stack

> Python
> Streamlit
> Pandas
> PyArrow
> Plotly
> NumPy
> SciPy
> Pillow

## 🧠 How It Works
## 1️⃣ Data Loading

Parquet files are loaded using pyarrow.

Event bytes are decoded and enriched with:

Bot detection

Match ID

Map ID

Date extraction

Data loading is cached using st.cache_data for performance.

2️⃣ Coordinate Mapping

Game world coordinates are transformed to minimap pixels using:

u = (x - origin_x) / scale

v = (z - origin_z) / scale

Then mapped into a 1024×1024 minimap canvas.

Each map has its own scale and origin config.

3️⃣ Visualization Modes
Path Mode

Humans → solid neon green lines

Bots → dotted gray lines

Kill → red X

Player Death → blue circle

Storm Death → purple star

Loot → yellow diamond

Playback slider animates match progression.

Heatmap Mode

Gaussian smoothing applied via scipy.ndimage.

Heatmaps available for:

High Traffic Zones

Kill Zones

Death Zones

Density is normalized using percentile clipping to prevent spike distortion.

## 🖥 Local Setup

# 1️⃣ Clone the Repository

git clone https://github.com/prathik-codoc/lila-player-journey.git
cd lila-player-journey

# 2️⃣ Create Virtual Environment (Recommended)

# Windows:
python -m venv venv
venv\Scripts\activate

# Mac/Linux:
python3 -m venv venv
source venv/bin/activate

# 3️⃣ Install Dependencies
pip install -r requirements.txt

# 4️⃣ Run the App
streamlit run app.py

# Open:

http://localhost:8501
 

# 📊 Use Cases

Match analysis
Player behavior insights
Spatial heat mapping
Bot vs human movement comparison
Combat hotspot detection
Game balancing support

# 🔍 Future Improvements

Legend overlay
Player hover tooltips
Speed control for playback
Zoom/pan enhancements
Match comparison mode
Player filtering

# 📈 Why This Matters

This tool converts raw telemetry into spatial intelligence.
Instead of reading logs, analysts can:
See match flow visually
Identify combat hotspots
Detect clustering behavior

Evaluate loot concentration areas
Compare bot vs human behavior

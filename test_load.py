import pyarrow.parquet as pq
import os

# Map config from README
MAP_CONFIG = {
    "AmbroseValley": {"scale": 900, "origin_x": -370, "origin_z": -473},
    "GrandRift": {"scale": 581, "origin_x": -290, "origin_z": -290},
    "Lockdown": {"scale": 1000, "origin_x": -500, "origin_z": -500},
}

def world_to_pixel(x, z, map_id):
    config = MAP_CONFIG[map_id]
    scale = config["scale"]
    origin_x = config["origin_x"]
    origin_z = config["origin_z"]

    u = (x - origin_x) / scale
    v = (z - origin_z) / scale

    pixel_x = u * 1024
    pixel_y = (1 - v) * 1024

    return pixel_x, pixel_y

# Load one file
folder_path = "player_data/February_10"
files = [f for f in os.listdir(folder_path) if f.endswith(".nakama-0")]
first_file = os.path.join(folder_path, files[0])

table = pq.read_table(first_file)
df = table.to_pandas()

# Decode event
df["event"] = df["event"].apply(
    lambda x: x.decode("utf-8") if isinstance(x, bytes) else x
)

# Take first row
row = df.iloc[0]

print("Map:", row["map_id"])
print("World X:", row["x"])
print("World Z:", row["z"])

px, py = world_to_pixel(row["x"], row["z"], row["map_id"])

print("\nConverted Pixel Coordinates:")
print("Pixel X:", px)
print("Pixel Y:", py)
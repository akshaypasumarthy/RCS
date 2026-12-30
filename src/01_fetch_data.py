from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import osmnx as ox
from shapely.geometry import Point


# --------------------------------------------------
# Configuration
# --------------------------------------------------

CITY = "Trier, Germany"

RAW_DIR = Path("data/raw")
FIG_DIR = Path("outputs/figures")

RAW_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Replace or add (name, lon, lat, buffer_meters) from points/areas
# you inspect in LGB RLP's Rutschungsdatenbank / Tiefgründige Rutschungen
LANDSLIDE_POINTS = [
    ("Trier_Slope_Sample_1", 6.6450, 49.7650, 40),
    ("Trier_Slope_Sample_2", 6.6250, 49.7580, 40),
]


# --------------------------------------------------
# 1. Download road network from OpenStreetMap
# --------------------------------------------------

print("Downloading Trier road network...")

graph = ox.graph_from_place(
    CITY,
    network_type="drive"
)

print(f"Nodes: {len(graph.nodes)}")
print(f"Road edges: {len(graph.edges)}")


# --------------------------------------------------
# 2. Save road network
# --------------------------------------------------

ox.save_graphml(
    graph,
    filepath=RAW_DIR / "trier_drive.graphml"
)

_, edges = ox.graph_to_gdfs(graph)

edges.reset_index().to_file(
    RAW_DIR / "trier_edges.gpkg",
    driver="GPKG"
)

print("Road-network datasets saved.")


# --------------------------------------------------
# 3. Create landslide hazard layer (hazard_landslide.geojson)
# --------------------------------------------------

print("Creating Trier landslide hazard layer...")

landslide_gdf = gpd.GeoDataFrame(
    [
        {
            "id": name,
            "source": "LGB_RLP_Rutschungsdatenbank_Tiefgruendige_Rutschungen",
            "hazard_type": "landslide",
            "geometry": Point(lon, lat),
        }
        for name, lon, lat, _ in LANDSLIDE_POINTS
    ],
    crs="EPSG:4326",
)

# Buffer in meters so point locations form polygon zones that can intersect road lines
landslide_proj = ox.projection.project_gdf(landslide_gdf)
buffers = [
    geom.buffer(buf_m)
    for geom, (_, _, _, buf_m) in zip(landslide_proj.geometry, LANDSLIDE_POINTS)
]
landslide_polygons = landslide_proj.set_geometry(buffers).to_crs("EPSG:4326")

landslide_path = RAW_DIR / "hazard_landslide.geojson"
landslide_polygons.to_file(landslide_path, driver="GeoJSON")

print(f"Landslide hazard layer saved to {landslide_path}.")


# --------------------------------------------------
# 4. Generate road-network visualization
# --------------------------------------------------

graph_proj = ox.project_graph(graph)

fig, ax = ox.plot_graph(
    graph_proj,
    show=False,
    close=False,
    node_size=5,
    edge_linewidth=0.6
)

fig.savefig(
    FIG_DIR / "trier_drive_network.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Road-network visualization saved.")
print("Stage 1 completed successfully.")
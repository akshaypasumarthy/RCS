
from pathlib import Path

import matplotlib.pyplot as plt
import osmnx as ox


# --------------------------------------------------
# Configuration
# --------------------------------------------------

CITY = "Trier, Germany"

RAW_DIR = Path("data/raw")
FIG_DIR = Path("outputs/figures")

RAW_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)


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
# 3. Generate road-network visualization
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

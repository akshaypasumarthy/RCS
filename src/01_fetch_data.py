from pathlib import Path
import matplotlib.pyplot as plt
import osmnx as ox

RAW_DIR = Path("data/raw")
FIG_DIR = Path("outputs/figures")
RAW_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

# 1. Fetch driving network for Trier
graph = ox.graph_from_place("Trier, Germany", network_type="drive")
ox.save_graphml(graph, filepath=RAW_DIR / "trier_drive.graphml")

_, edges = ox.graph_to_gdfs(graph)
edges.reset_index().to_file(RAW_DIR / "trier_edges.gpkg", driver="GPKG")

# 2. Project to meters and plot
graph_proj = ox.project_graph(graph)
fig, ax = ox.plot_graph(graph_proj, show=False, close=False, node_size=5, edge_linewidth=0.6)


fig.savefig(FIG_DIR / "trier_drive_network.png", dpi=300, bbox_inches="tight")
plt.show()
plt.close(fig)
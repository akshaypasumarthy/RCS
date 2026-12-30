"""Visualize RCS pipeline outputs (currently Stage 2: HQ100 Levels 1 and 2).

Run from the RCS repository root after Stage 2:
    python src/visualize_results.py

Reads existing datasets without downloading or modifying them.
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import box

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
FIG_DIR = Path("outputs/figures")
CRS = "EPSG:25832"  # Metric coordinate system for Trier
MARGIN_M = 500


def plot_stage2_hq100():
    """Plot the HQ100 inundation extent and Levels 1/2 road classifications."""
    roads_file = RAW_DIR / "trier_edges.gpkg"
    flood_file = RAW_DIR / "hq100_trier_bbox.geojson"
    exposure_file = PROCESSED_DIR / "hq100_road_exposure.csv"

    for path in (roads_file, flood_file, exposure_file):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required input missing: {path}\n"
                "Run Stage 1 and then python src/02_apply_flood.py first."
            )

    roads = gpd.read_file(roads_file)
    flood = gpd.read_file(flood_file)
    exposure = pd.read_csv(exposure_file)

    if roads.empty or flood.empty or roads.crs is None or flood.crs is None:
        raise ValueError("Roads/flood data is empty or missing a CRS")
    required_keys = {"u", "v", "key"}
    if not required_keys.issubset(roads.columns):
        raise ValueError("Road network is missing u/v/key identifiers")
    if not required_keys.union({"bridge_tagged"}).issubset(exposure.columns):
        raise ValueError("Stage 2 CSV must contain u, v, key and bridge_tagged")
    if roads.duplicated(["u", "v", "key"]).any():
        raise ValueError("Duplicate identifiers in road data")
    if exposure.duplicated(["u", "v", "key"]).any():
        raise ValueError("Duplicate identifiers in Stage 2 CSV")
    if exposure["bridge_tagged"].isna().any():
        raise ValueError("Missing bridge_tagged values in Stage 2 CSV")

    roads = roads.to_crs(CRS)
    flood = flood.to_crs(CRS)
    affected = roads.merge(
        exposure[["u", "v", "key", "bridge_tagged"]],
        on=["u", "v", "key"],
        how="inner",
        validate="one_to_one",
    )
    if len(affected) != len(exposure):
        raise ValueError(
            "Some Stage 2 edge IDs do not match Stage 1 roads; "
            "check whether Stage 1 was downloaded again."
        )
    # The Stage 2 exporter stores boolean values as True/False.
    if affected["bridge_tagged"].dtype != bool:
        tags = affected["bridge_tagged"].astype(str).str.strip().str.lower()
        if not tags.isin(["true", "false"]).all():
            raise ValueError("Unexpected bridge_tagged values in Stage 2 CSV")
        affected["bridge_tagged"] = tags.eq("true")

    other = affected.loc[~affected["bridge_tagged"]]
    bridges = affected.loc[affected["bridge_tagged"]]

    # WFS can return full river polygons extending outside the queried bbox.
    # Clip only for the figure; never modify the original downloaded data.
    xmin, ymin, xmax, ymax = roads.total_bounds
    xmin -= MARGIN_M
    ymin -= MARGIN_M
    xmax += MARGIN_M
    ymax += MARGIN_M
    flood_visible = gpd.clip(flood, box(xmin, ymin, xmax, ymax))

    fig, ax = plt.subplots(figsize=(12, 12))
    roads.plot(ax=ax, color="#a4b0ba", linewidth=0.55, zorder=1)
    if not flood_visible.empty:
        flood_visible.plot(
            ax=ax, color="#62c2e8", edgecolor="#1985b5",
            linewidth=0.35, alpha=0.55, zorder=2,
        )
    if not other.empty:
        other.plot(ax=ax, color="#e26830", linewidth=1.6, zorder=3)
    if not bridges.empty:
        bridges.plot(ax=ax, color="#7b39a9", linewidth=2.7, zorder=4)

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Trier — HQ100 Flood Exposure (Levels 1 & 2)", fontsize=15, pad=15)
    legend = [
        Line2D([0], [0], color="#a4b0ba", lw=2, label="All OSM road edges"),
        Patch(facecolor="#62c2e8", alpha=0.55, label="HQ100 modelled flood extent"),
        Line2D([0], [0], color="#e26830", lw=2.5,
               label=f"Intersecting, not bridge-tagged ({len(other)})"),
        Line2D([0], [0], color="#7b39a9", lw=3,
               label=f"Intersecting, bridge-tagged ({len(bridges)})"),
    ]
    ax.legend(handles=legend, loc="upper left", fontsize=9, framealpha=0.95)
    fig.text(
        0.5, 0.025,
        "Geometric exposure only; bridge tags do not establish road passability.",
        ha="center", fontsize=9, color="#495761",
    )

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    output = FIG_DIR / "stage2_hq100_exposure.png"
    fig.savefig(output, dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print(f"Stage 2 map saved: {output}")
    print(f"Total road edges: {len(roads)}")
    print(f"HQ100-intersecting edges: {len(affected)}")
    print(f"  Not bridge-tagged: {len(other)}")
    print(f"  Bridge-tagged: {len(bridges)}")
    
def plot_landslide_exposure():
    """Plot Trier landslide hazard zones and intersecting road edges."""
    roads_file = RAW_DIR / "trier_edges.gpkg"
    landslide_file = RAW_DIR / "hazard_landslide.geojson"
    exposure_file = PROCESSED_DIR / "landslide_road_exposure.csv"

    for path in (roads_file, landslide_file, exposure_file):
        if not path.is_file():
            print(f"Skipping landslide plot; missing {path}")
            return

    roads = gpd.read_file(roads_file)
    landslide = gpd.read_file(landslide_file)
    exposure = pd.read_csv(exposure_file)

    if roads.empty or roads.crs is None:
        raise ValueError("Road data is empty or missing a CRS")
    if landslide.empty or landslide.crs is None:
        raise ValueError("Landslide data is empty or missing a CRS")

    required_keys = {"u", "v", "key"}
    if not required_keys.issubset(roads.columns):
        raise ValueError("Road network is missing u/v/key identifiers")
    if not required_keys.issubset(exposure.columns):
        raise ValueError("Landslide exposure CSV must contain u, v, key")

    roads = roads.to_crs(CRS)
    landslide = landslide.to_crs(CRS)
    if not landslide.geometry.is_valid.all():
        landslide["geometry"] = landslide.geometry.buffer(0)

    affected = roads.merge(
        exposure[["u", "v", "key"]].drop_duplicates(),
        on=["u", "v", "key"],
        how="inner",
        validate="one_to_one",
    )

    xmin, ymin, xmax, ymax = roads.total_bounds
    xmin -= MARGIN_M
    ymin -= MARGIN_M
    xmax += MARGIN_M
    ymax += MARGIN_M
    landslide_visible = gpd.clip(landslide, box(xmin, ymin, xmax, ymax))

    fig, ax = plt.subplots(figsize=(12, 12))
    roads.plot(ax=ax, color="#a4b0ba", linewidth=0.55, zorder=1)
    if not landslide_visible.empty:
        landslide_visible.plot(
            ax=ax, color="#f4a261", edgecolor="#c85a17",
            linewidth=0.8, alpha=0.65, zorder=2,
        )
    if not affected.empty:
        affected.plot(ax=ax, color="#d62828", linewidth=2.4, zorder=3)

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Trier — Landslide Hazard & Road Exposure", fontsize=15, pad=15)
    legend = [
        Line2D([0], [0], color="#a4b0ba", lw=2, label="All OSM road edges"),
        Patch(facecolor="#f4a261", edgecolor="#c85a17", alpha=0.65,
              label="Landslide hazard zones"),
        Line2D([0], [0], color="#d62828", lw=2.5,
               label=f"Intersecting road edges ({len(affected)})"),
    ]
    ax.legend(handles=legend, loc="upper left", fontsize=9, framealpha=0.95)
    fig.text(
        0.5, 0.025,
        "Geometric exposure only; represents potential slope-hazard overlap.",
        ha="center", fontsize=9, color="#495761",
    )

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    output = FIG_DIR / "landslide_exposure.png"
    fig.savefig(output, dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print(f"Landslide map saved: {output}")
    print(f"Total road edges: {len(roads)}")
    print(f"Landslide-intersecting edges: {len(affected)}")

if __name__ == "__main__":
    plot_stage2_hq100()
    plot_landslide_exposure()

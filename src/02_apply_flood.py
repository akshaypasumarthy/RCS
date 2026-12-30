"""Stage 2: HQ100 flood exposure (Level 1) and bridge tagging (Level 2).

Run from the RCS repository root:
    python src/02_apply_flood.py
    python src/02_apply_flood.py --refresh  # re-download official HQ100 polygons

Inputs:
    data/raw/trier_edges.gpkg
    data/raw/hq100_trier_bbox.geojson (downloaded if missing)
    data/raw/hazard_landslide.geojson
Output:
    data/processed/hq100_road_exposure.csv
    data/processed/landslide_road_exposure.csv

This measures geometric exposure, NOT confirmed road closures.
"""

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import geopandas as gpd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
ROADS_FILE = RAW_DIR / "trier_edges.gpkg"
FLOOD_FILE = RAW_DIR / "hq100_trier_bbox.geojson"
LANDSLIDE_FILE = RAW_DIR / "hazard_landslide.geojson"
FLOOD_OUTPUT_FILE = PROCESSED_DIR / "hq100_road_exposure.csv"
LANDSLIDE_OUTPUT_FILE = PROCESSED_DIR / "landslide_road_exposure.csv"

CRS = "EPSG:25832"  # Projected metres, suitable for Trier
WFS_URL = "https://geodienste-wasser.rlp-umwelt.de/geoserver/HWGKV/wfs"
WFS_LAYER = "HWGKV:Ueberflutungsflaechen_HQ_100"
BBOX_MARGIN_M = 500
MAX_FEATURES = 10000


def load_roads():
    if not ROADS_FILE.exists():
        raise FileNotFoundError(f"Stage 1 input missing: {ROADS_FILE}")
    roads = gpd.read_file(ROADS_FILE)
    if roads.empty or roads.crs is None:
        raise ValueError("Road dataset is empty or has no CRS")
    required = {"u", "v", "key", "bridge"}
    missing = required - set(roads.columns)
    if missing:
        raise ValueError(f"Missing road attributes: {sorted(missing)}")
    if roads.geometry.isna().any() or roads.geometry.is_empty.any():
        raise ValueError("Road dataset contains missing or empty geometries")
    if roads.duplicated(subset=["u", "v", "key"]).any():
        raise ValueError("Duplicate OSM (u, v, key) edge identifiers")
    return roads.to_crs(CRS)


def download_hq100(roads):
    """Fetch HQ100 polygons using a metric bbox; WFS may return full polygons."""
    xmin, ymin, xmax, ymax = roads.total_bounds
    bbox = (
        xmin - BBOX_MARGIN_M, ymin - BBOX_MARGIN_M,
        xmax + BBOX_MARGIN_M, ymax + BBOX_MARGIN_M,
    )
    params = {
        "service": "WFS", "version": "1.0.0", "request": "GetFeature",
        "typeName": WFS_LAYER, "outputFormat": "application/json",
        "srsName": CRS,
        "bbox": ",".join([*(str(value) for value in bbox), CRS]),
        "maxFeatures": MAX_FEATURES,
    }
    url = f"{WFS_URL}?{urlencode(params)}"
    print(f"Downloading {WFS_LAYER} from the official RLP WFS...")
    with urlopen(url, timeout=120) as response:
        payload = response.read()

    try:
        result = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise RuntimeError("The WFS did not return GeoJSON") from exc
    if result.get("type") != "FeatureCollection":
        raise RuntimeError("Unexpected WFS response (not a FeatureCollection)")
    features = result.get("features", [])
    if not features or len(features) >= MAX_FEATURES:
        raise RuntimeError("Empty or potentially truncated WFS feature response")

    # WFS response was explicitly requested in EPSG:25832.
    flood = gpd.GeoDataFrame.from_features(features, crs=CRS)
    if flood.empty or flood.geometry.isna().any() or flood.geometry.is_empty.any():
        raise ValueError("Downloaded HQ100 data contains missing/empty geometries")
    if not flood.geometry.is_valid.all():
        raise ValueError("Downloaded HQ100 polygons contain invalid geometries")
    if not flood.geom_type.isin(["Polygon", "MultiPolygon"]).all():
        raise ValueError("The WFS returned unexpected geometry types")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    flood.to_crs("EPSG:4326").to_file(FLOOD_FILE, driver="GeoJSON")
    print(f"Saved {len(flood)} flood features to {FLOOD_FILE}")


def load_flood():
    flood = gpd.read_file(FLOOD_FILE)
    if flood.empty or flood.crs is None:
        raise ValueError("Flood dataset is empty or missing CRS")
    if flood.geometry.isna().any() or flood.geometry.is_empty.any():
        raise ValueError("Flood dataset has missing or empty geometries")
    if not flood.geometry.is_valid.all():
        raise ValueError("Flood dataset has invalid geometries")
    return flood.to_crs(CRS)

def load_landslide():
    if not LANDSLIDE_FILE.exists():
        raise FileNotFoundError(f"Stage 1 landslide input missing: {LANDSLIDE_FILE}")
    landslide = gpd.read_file(LANDSLIDE_FILE)
    if landslide.empty or landslide.crs is None:
        raise ValueError("Landslide dataset is empty or missing CRS")
    if landslide.geometry.isna().any() or landslide.geometry.is_empty.any():
        raise ValueError("Landslide dataset has missing or empty geometries")
    landslide = landslide.to_crs(CRS)
    if not landslide.geometry.is_valid.all():
        landslide["geometry"] = landslide.geometry.buffer(0)
    return landslide


def analyze_flood(roads, flood):
    flood_union = flood.geometry.union_all()
    affected = roads.loc[roads.geometry.intersects(flood_union)].copy()

    bridge = affected["bridge"].fillna("").astype(str).str.strip().str.lower()
    affected["bridge_tagged"] = ~bridge.isin(["", "no", "false", "0", "nan", "none"])
    affected["exposure"] = "hq100_intersection"

    cols = ["u", "v", "key", "exposure", "bridge", "bridge_tagged"]
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    affected[cols].to_csv(FLOOD_OUTPUT_FILE, index=False)

    print("\n=== Stage 2: HQ100 flood exposure ===")
    print("Road edges:", len(roads))
    print("Flood features:", len(flood))
    print("Intersecting edges (Level 1):", len(affected))
    print("Bridge-tagged among intersecting (Level 2):", int(affected["bridge_tagged"].sum()))
    print("Other intersecting edges:", int((~affected["bridge_tagged"]).sum()))
    print("Output:", FLOOD_OUTPUT_FILE)


def analyze_landslide(roads, landslide):
    landslide_union = landslide.geometry.union_all()
    affected = roads.loc[roads.geometry.intersects(landslide_union)].copy()

    bridge = affected["bridge"].fillna("").astype(str).str.strip().str.lower()
    affected["bridge_tagged"] = ~bridge.isin(["", "no", "false", "0", "nan", "none"])
    affected["exposure"] = "landslide_intersection"

    cols = ["u", "v", "key", "exposure", "bridge", "bridge_tagged"]
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    affected[cols].to_csv(LANDSLIDE_OUTPUT_FILE, index=False)

    print("\n=== Stage 2: Landslide exposure ===")
    print("Road edges:", len(roads))
    print("Landslide features:", len(landslide))
    print("Intersecting edges:", len(affected))
    print("Bridge-tagged among intersecting:", int(affected["bridge_tagged"].sum()))
    print("Other intersecting edges:", int((~affected["bridge_tagged"]).sum()))
    print("Output:", LANDSLIDE_OUTPUT_FILE)
    print("Note: intersections are potential exposure, not confirmed closures.")

def main():
    parser = argparse.ArgumentParser(description="HQ100 flood exposure for Trier roads")
    parser.add_argument(
        "--refresh", action="store_true",
        help="Re-download HQ100 input from WFS (may change reproducible results)",
    )
    args = parser.parse_args()
    roads = load_roads()
    if args.refresh or not FLOOD_FILE.exists():
        download_hq100(roads)
    else:
        print(f"Reusing cached official HQ100 data: {FLOOD_FILE}")
    analyze_flood(roads, load_flood())
    analyze_landslide(roads, load_landslide())


if __name__ == "__main__":
    main()

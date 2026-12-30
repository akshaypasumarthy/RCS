## Stage 1 — Road Network Acquisition
**Status: Completed**

- Downloaded Trier's driving road network using OpenStreetMap (OSMnx).
- Extracted **6,338 road edges**, including road attributes such as speed limits, lanes and bridge tags.
- Saved the network as GraphML and GeoPackage for subsequent processing.
- Generated a visualization of Trier's road network.
- for viewing of the data install geo package and the graphml extensions in the vs code.

**Main script:** `src/01_fetch_data.py`

## Stage 2A — Flood Scenario
**Status: Level 1 & 2 implemented; validation ongoing**

- Obtained official **HQ100 flood-inundation data** from Rheinland-Pfalz's WFS, containing six river-associated features.
- **Level 1:** Identified **1,479 road edges** intersecting HQ100 flood areas.
- **Level 2:** Identified **52 bridge-tagged edges** among the 1,479 potentially affected edges.
- Consolidated flood acquisition and processing into one script.
- Added a separate script for flood-impact visualization.
- **Level 3:** Flood-depth integration pending availability of numerical depth data.

**Main script:** `src/02_apply_flood.py`  
**Visualization:** `src/visualize_results.py`

## Stage 2B — Landslide Scenario
**Status: Not started**

- Identify publicly available landslide susceptibility or hazard data for Trier.
- Determine affected road segments using geospatial analysis.
- Develop a reproducible landslide-processing workflow.

## Stage 3 — SUMO Network Preparation
**Status: Not started**

- Convert the OSM road network into a SUMO-compatible network.
- Map disaster-affected road edges to SUMO edges.
- Prepare road-disruption configurations.

## Stage 4 — Traffic Demand Generation
**Status: Not started**

- Generate reproducible traffic demand.
- Prepare comparable baseline and disaster scenarios.

## Stage 5 — Simulation and Evaluation
**Status: Not started**

- Run baseline, flood and landslide scenarios in SUMO.
- Compare traffic performance, accessibility and network disruptions.
- Evaluate pipeline reproducibility.


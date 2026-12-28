# RCS - Trier Disaster Traffic Simulation 

## Extract Trier roads

Use Python 3.12 in a virtual environment. From the project root run

```sh
python -m pip install -r requirements.txt
python src/01_fetch_data.py
python -m unittest discover -s tests -v
```

The first run uses cached OpenStreetMap responses when available and otherwise
downloads the driving network. Subsequent runs reuse data/raw/trier_drive.graphml
offline and regenerate trier_edges.gpkg and trier_drive.json in the same folder.
Keep a copy of the GraphML for each experiment. Use --refresh to bypass both the
baseline and HTTP cache and replace the baseline after validation.

Raw geometry uses EPSG:4326. Project both roads and flood layers to a common
metric CRS such as EPSG:32632 before measuring distances. The default run saves
outputs/figures/trier_drive_network.png. Use --show for an interactive window
or --no-plot to skip the figure. The tests use temporary directories and skip
the full Trier integration test if no local GraphML exists.

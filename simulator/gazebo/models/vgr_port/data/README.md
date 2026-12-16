# Data of the Valle Gran Rey port map

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `simulator/gazebo/models/vgr_port/data/README.md` - source data of the Valle Gran Rey port map
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license. The data files keep their own licences (below).

`scripts/build_world_models.py` generates the meshes and the terrain texture of the `vgr_port` model from these two files. The world origin is 28.076978 N, 17.328358 W, the `<spherical_coordinates>` of `gazebo/worlds/valle_gran_rey.sdf`.

| File | Contents | Source | Licence |
|---|---|---|---|
| `dem_glo30.npz` | Terrain height in decimetres (int16, 241 × 255 cells of 1 arc second), about 7 × 7.4 km around the origin, with the latitude and longitude of the first cell centre and the cell size | Copernicus DEM GLO-30, tile `Copernicus_DSM_COG_10_N28_00_W018_00_DEM`, from the public bucket `copernicus-dem-30m` (downloaded 2026-12-12) | Copernicus DEM licence: free of charge, for any lawful use, with attribution (below) |
| `osm_features.geojson` | Coastline (and islets), breakwater, pier, beaches and building footprints, in WGS 84 longitude and latitude, with the OSM way id and the `building:levels`, `height` and `name` tags | OpenStreetMap, through the Overpass API (downloaded 2026-12-12) | Open Database License (ODbL) 1.0 |

These two files keep their own licences. The BSD-3-Clause licence of the repository does not apply to them.

## Attribution

- Terrain: © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- Coastline, harbour and buildings: © OpenStreetMap contributors, <https://www.openstreetmap.org/copyright>. `osm_features.geojson` is a derived database under the ODbL; the meshes are a produced work from it.

## How they were made

- **DEM.** The GLO-30 tile was cropped to the cells that cover x = −3200…3700 m and y = −3200…4200 m of the world frame, and stored in decimetres. Its GeoTIFF uses the floating-point predictor, which was decoded by hand (zlib, then byte differencing and byte-plane order), so no GDAL is needed. Heights over the sea are 0.
- **OSM.** The Overpass query selected `natural=coastline` in 28.050…28.100 N, 17.355…17.300 W, and `man_made=breakwater|pier`, `natural=beach` and `building=*` closer to the port. Closed ways became polygons, except coastline ways, which stay lines (closed coastline ways are islets).

To refresh the data, run the same queries again and replace the files; `run_gazebo.sh` regenerates the meshes the next time the Valle Gran Rey world starts, because the data files are newer.

## How the generator uses them

- The land is the box x = −3000…3500, y = −3000…4000 m split by the coastline. The pieces where the DEM is above sea level are land.
- The land is cut into 30 m cells. Each cell is triangulated with the coastline as constrained edges, and each vertex takes the DEM height, bilinear, but at least 2 m (0.5 m on beaches). The harbour moles, which the DEM has at sea level, become flat quays 2 m high.
- A rock wall runs along the coastline from the land edge down to 12 m below the water, below the seabed at 6 m.
- The breakwater is 5 m high and the pier 1.5 m. Buildings are 3.2 m per level, 2 levels when the tag is missing, on the lowest ground of their footprint.
- The texture colours the land by height and slope: valley floor green, dry slopes ochre, cliffs dark, high ground forest green. Beaches are sand-coloured, and the built-up area and quays grey.

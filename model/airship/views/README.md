# A-1 application views

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `model/airship/views/README.md` - renders of the A-1 application views
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

These diagrams show the views in [`../A3SysAirShipViews.sysml`](../A3SysAirShipViews.sysml). The model elements are in:

- [`../A3SysAirShipSystem.sysml`](../A3SysAirShipSystem.sysml): structure and behaviour of the application;
- [`../A3SysAirShip.sysml`](../A3SysAirShip.sysml): the self-model and the catalogue;
- [`../A3SysAirShipApplication.sysml`](../A3SysAirShipApplication.sysml): the application interface;
- `A3SysArchitecture::AirshipSystems`, `Mockups` and `Deployments` in [`../../a3sys/`](../../a3sys/): the generic A-1 parts.

Each render is a PlantUML drawing written by hand to follow its view; Syside also draws each view from the model (see *Syside renders* below). AS05–AS07 copy their names and numbers from the generated YAML self-model (`lyrical_pkg/applications/airship/a3sys_airship/config/models/`). If you change the model, update the `.puml` file too.

The generic views D03 (A3Sys-C on A-1), D05 (A3Sys-M laptop) and D11 (FMS and A-1) in [`../../a3sys/A3SysViews.sysml`](../../a3sys/A3SysViews.sysml) show the same craft without the application.

| View | Kind | Render |
|---|---|---|
| AS01 A-1 Supervision Context | structure, interconnection | `AS01_context` |
| AS02 A-1 Application Decomposition | structure, tree | `AS02_application` |
| AS03 Observation and Effect Paths | structure, interconnection | `AS03_paths` |
| AS04 A3Sys-M Operator Console | structure, interconnection | `AS04_operator_console` |
| AS05 Self-Model: Components, Functions and Designs | self-model | `AS05_selfmodel_structure` |
| AS06 Self-Model: Requirements, Failsafes, Objectives and Values | self-model | `AS06_selfmodel_goals` |
| AS07 Catalogue of Adaptations | self-model | `AS07_catalogue` |
| AS08 Flight Phases of the WIG Craft | behaviour, state machine | `AS08_flight_phases` |
| AS09 Mission Objectives and Fallbacks | behaviour, state machine | `AS09_objectives` |
| AS10 GCS Link Supervision (S8) | behaviour, state machine | `AS10_link` |
| AS11 Height Estimation (S3) | behaviour, state machine | `AS11_height` |
| AS12 FMS Hosting and Failover (S18) | behaviour, state machine | `AS12_hosting` |
| AS13 A-1 Observation and Anticipation | behaviour, action flow | `AS13_observe_anticipate` |
| AS14 A-1 Adaptation Cycle | behaviour, action flow | `AS14_adaptation_cycle` |
| AS15 Operator Console Loop | behaviour, action flow | `AS15_console_loop` |

To render again (PlantUML 1.2023 or later):

```sh
cd model/airship/views
plantuml -tsvg AS*.puml
plantuml -tpng AS*.puml
```

## Syside renders

Syside (1.x, with `syside viz`) draws the views from the model itself. Each view with a PlantUML drawing also has the diagram Syside draws for it, next to it as `X.syside.svg`, `X.syside.png` and `X.syside.drawio`. Table and text views are not drawn. The `.syside.drawio` files are converted by [`tools/syside2drawio.py`](../../../tools/syside2drawio.py) (Roboto Condensed text, connectors attached to their ports). They are made by [`tools/syside_views.py`](../../../tools/syside_views.py) and must not be edited by hand; draw them again after changing the model:

```sh
python3 tools/syside_views.py airship
```

The hand drawings and the Syside renders answer different needs: the drawings are selected and laid out for documents, the Syside renders show exactly what the view exposes. When they disagree, the model is right.

## draw.io files of the PlantUML drawings

Each PlantUML render also has an editable draw.io file (`.drawio`, for draw.io desktop or diagrams.net). They are converted from the SVG renders by [`tools/puml2drawio.py`](../../../tools/puml2drawio.py): shapes, text and connectors are native draw.io objects, so they can be moved and restyled. In activity and sequence diagrams, a connector is attached only where its end touches a box. Convert again after rendering:

```sh
python3 tools/puml2drawio.py model/*/views/*.svg      # skips the *.syside.svg files
```

The `.puml` files remain the source: edits made in draw.io are lost when the files are converted again.

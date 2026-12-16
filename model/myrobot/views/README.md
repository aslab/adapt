# MyRobot views

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `model/myrobot/views/README.md` - renders of the MyRobot views
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

These diagrams show the views in [`../A3SysMyRobotViews.sysml`](../A3SysMyRobotViews.sysml). The model elements are in:

- [`../A3SysMyRobotSystem.sysml`](../A3SysMyRobotSystem.sysml): structure and behaviour of the robot and of the application;
- [`../A3SysMyRobot.sysml`](../A3SysMyRobot.sysml): the self-model and the catalogue;
- [`../A3SysMyRobotApplication.sysml`](../A3SysMyRobotApplication.sysml): the application interface.

MyRobot is the ground robot of the SysSelf article. It navigates in a mine with a LiDAR, or with an RGB-D camera whose point cloud `pointcloud_to_laserscan` turns into an equivalent scan. Its scenarios are R1 (nominal), R2, R2c and R2t (LiDAR publishing zeros), R3 (operator link loss) and R4 (battery drain).

Each render is a PlantUML drawing written by hand to follow its view; Syside also draws each view from the model (see *Syside renders* below). MR05 and MR06 copy their names and numbers from the YAML self-model (`lyrical_pkg/applications/myrobot/a3sys_myrobot/config/models/`). If you change the model, update the `.puml` file too.

| View | Kind | Render |
|---|---|---|
| MR01 MyRobot Supervision Context | structure, interconnection | `MR01_context` |
| MR02 Robot Navigation Pipelines | structure, interconnection | `MR02_navigation` |
| MR03 MyRobot Application Decomposition | structure, tree | `MR03_application` |
| MR04 A3Sys-M of MyRobot | structure, interconnection | `MR04_laptop` |
| MR05 MyRobot Self-Model | self-model | `MR05_selfmodel` |
| MR06 MyRobot Catalogue of Adaptations | self-model | `MR06_catalogue` |
| MR07 Robot Phases | behaviour, state machine | `MR07_phases` |
| MR08 Navigation Design (R2, R2t) | behaviour, state machine | `MR08_navigation_design` |
| MR09 Goal and Safe Waypoint (R3, R4) | behaviour, state machine | `MR09_goal` |
| MR10 Observation and Range Evaluation | behaviour, action flow | `MR10_observe_evaluate` |
| MR11 MyRobot Adaptation Cycle | behaviour, action flow | `MR11_adaptation_cycle` |

To render again (PlantUML 1.2023 or later):

```sh
cd model/myrobot/views
plantuml -tsvg MR*.puml
plantuml -tpng MR*.puml
```

## Syside renders

Syside (1.x, with `syside viz`) draws the views from the model itself. Each view with a PlantUML drawing also has the diagram Syside draws for it, next to it as `X.syside.svg`, `X.syside.png` and `X.syside.drawio`. Table and text views are not drawn. The `.syside.drawio` files are converted by [`tools/syside2drawio.py`](../../../tools/syside2drawio.py) (Roboto Condensed text, connectors attached to their ports). They are made by [`tools/syside_views.py`](../../../tools/syside_views.py) and must not be edited by hand; draw them again after changing the model:

```sh
python3 tools/syside_views.py myrobot
```

The hand drawings and the Syside renders answer different needs: the drawings are selected and laid out for documents, the Syside renders show exactly what the view exposes. When they disagree, the model is right.

## draw.io files of the PlantUML drawings

Each PlantUML render also has an editable draw.io file (`.drawio`, for draw.io desktop or diagrams.net). They are converted from the SVG renders by [`tools/puml2drawio.py`](../../../tools/puml2drawio.py): shapes, text and connectors are native draw.io objects, so they can be moved and restyled. In activity and sequence diagrams, a connector is attached only where its end touches a box. Convert again after rendering:

```sh
python3 tools/puml2drawio.py model/*/views/*.svg      # skips the *.syside.svg files
```

The `.puml` files remain the source: edits made in draw.io are lost when the files are converted again.

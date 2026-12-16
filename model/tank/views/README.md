# Tank example views

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `model/tank/views/README.md` - renders of the tank example views
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

These diagrams show the views in [`../A3SysTankViews.sysml`](../A3SysTankViews.sysml). The model elements are in [`../A3SysTankSystem.sysml`](../A3SysTankSystem.sysml), [`../A3SysTank.sysml`](../A3SysTank.sysml) and [`../A3SysTankApplication.sysml`](../A3SysTankApplication.sysml).

Each render is a PlantUML drawing written by hand to follow its view; Syside also draws each view from the model (see *Syside renders* below). If you change the model, update the `.puml` file too.

| View | Kind | Render |
|---|---|---|
| TK01 Tank Supervision Context | structure, interconnection | `TK01_context` |
| TK02 Tank System Decomposition | structure, tree | `TK02_decomposition` |
| TK03 Control Loop Interconnection | structure, interconnection | `TK03_control_loop` |
| TK04 Items and Ports | interface definitions | `TK04.syside` (Syside only) |
| TK05 Self-Model | metamodel instance | `TK05_selfmodel` |
| TK06 Application Interface | interface definitions | `TK06.syside` (Syside only) |
| TK07 Control Period | behaviour, action flow | `TK07_control_period` |
| TK08 Controller Computation | behaviour, action flow | `TK08_controller_computation` |
| TK09 observe_state() | behaviour, calculation and states | `TK09_observe_state`, `TK09_component_states` |
| TK10 Availability and Demotion | behaviour, state machine | `TK10_availability` |
| TK11 Temperature Control Configuration | behaviour, state machine | `TK11_control_configuration` |
| TK12 Process Phases and Cutout | behaviour, state machines | `TK12_phases_cutout` |
| TK13 Tank Adaptation Cycle | behaviour, action flow | `TK13_adaptation_cycle` |

To render again (PlantUML 1.2023 or later):

```sh
cd model/tank/views
plantuml -tsvg TK*.puml
plantuml -tpng TK*.puml
```

## Syside renders

Syside (1.x, with `syside viz`) draws the views from the model itself. Each view with a PlantUML drawing also has the diagram Syside draws for it, next to it as `X.syside.svg`, `X.syside.png` and `X.syside.drawio` (a view with no drawing, such as TK04 and TK06, as `TK04.syside.*`). Table and text views are not drawn. The `.syside.drawio` files are converted by [`tools/syside2drawio.py`](../../../tools/syside2drawio.py) (Roboto Condensed text, connectors attached to their ports). They are made by [`tools/syside_views.py`](../../../tools/syside_views.py) and must not be edited by hand; draw them again after changing the model:

```sh
python3 tools/syside_views.py tank
```

The hand drawings and the Syside renders answer different needs: the drawings are selected and laid out for documents, the Syside renders show exactly what the view exposes. When they disagree, the model is right.

## draw.io files of the PlantUML drawings

Each PlantUML render also has an editable draw.io file (`.drawio`, for draw.io desktop or diagrams.net). They are converted from the SVG renders by [`tools/puml2drawio.py`](../../../tools/puml2drawio.py): shapes, text and connectors are native draw.io objects, so they can be moved and restyled. In activity and sequence diagrams, a connector is attached only where its end touches a box. Convert again after rendering:

```sh
python3 tools/puml2drawio.py model/*/views/*.svg      # skips the *.syside.svg files
```

The `.puml` files remain the source: edits made in draw.io are lost when the files are converted again.

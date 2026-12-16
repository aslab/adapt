# Generic A3Sys views

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `model/a3sys/views/README.md` - renders of the generic A3Sys views
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

These are the renders of the views in [`../A3SysViews.sysml`](../A3SysViews.sysml): diagrams D01–D25 and tables T01–T04. They show the generic A3Sys model, which holds no application content. The application views are in [`../../airship/views/`](../../airship/views/) (AS01–AS15), [`../../myrobot/views/`](../../myrobot/views/) (MR01–MR11) and [`../../tank/views/`](../../tank/views/) (TK01–TK13).

Syside draws the views from the model (see *Syside renders* below). The renders described here, made in two ways, are the PlantUML ones:

- **Generated** from the model text by [`generate.py`](generate.py): D02, D12 and the tables T01–T04. Run it again after changing the requirements, traceability, verification, messages, ports, interfaces or deployment configurations. The generated files say so in their first line; do not edit them by hand.
- **Drawn by hand** in PlantUML to follow their views: all the other diagrams. If you change the model, update the `.puml` file too.

T05 (complete model, textual notation) has no render: it is the `.sysml` files themselves.

| View | Kind | Render |
|---|---|---|
| D01 Stakeholders and Concerns | concerns | `D01_stakeholders` |
| D02 Requirements Tree | requirements, generated | `D02_requirements` |
| D03 Operational Context (A3Sys-C on A-1, OpsCon Figure 1) | structure, interconnection | `D03_context` |
| D04 Deployments (OpsCon Figure 4) | deployment | `D04_deployments` |
| D05 A3Sys-M Laptop | deployment | `D05_laptop` |
| D06 A3Sys-S SIL Bench | deployment | `D06_sil` |
| D25 A3Sys-S Hybrid SIL Bench (ArduPlane SITL and mockups) | deployment | `D25_sil_hybrid` |
| D07 A3Sys-C HIL / Ironbird Bench | deployment | `D07_hil` |
| D08 A3Sys Core Decomposition | structure, tree | `D08_core_decomposition` |
| D09 A3Sys Core Interconnection and Authority Bus (OpsCon Figure 6) | structure, interconnection | `D09_core_interconnection` |
| D10 Control Console | structure, tree | `D10_console` |
| D11 FMS and A-1 Interconnection | structure, interconnection | `D11_fms` |
| D12 Ports, Interfaces and Messages | interfaces, generated | `D12_interfaces` |
| D13 Metamodel and Authority Levels | metamodel | `D13_metamodel` |
| D14 Authority Enforcement (effect points and levels) | authority | `D14_enforcement` |
| D15 Authority Level State Machine (OpsCon Figure 5) | behaviour, state machine | `D15_authority_states` |
| D16 Guarded Autonomic Cycle (OpsCon Figure 3) | behaviour, action flow | `D16_autonomic_cycle` |
| D17 Enforcement Guard | behaviour, action flow | `D17_guard` |
| D18 A3Sys Lifecycle and Status Machines | behaviour, state machines | `D18_lifecycle_status` |
| D19 Use Cases | use cases | `D19_use_cases` |
| D20 Scenarios S1-S18 | scenarios | `D20_scenarios` |
| D21 Sequences S3 (OpsCon Figure 7) and S13 | sequences | `D21_sequences` |
| D22 Adaptation Modes and Configuration Labels (OpsCon Table 10) | authority | `D22_modes_labels` |
| D23 Fault Injection (A3Sys-M and A3Sys-S) | structure, tree | `D23_fault_injection` |
| D24 Configuration Generator and Verifier | structure, tree | `D24_generation_verification` |
| T01 Requirements Table | table, generated | [`T01_requirements.md`](T01_requirements.md) |
| T02 Requirement Satisfaction and Verification | table, generated | [`T02_traceability.md`](T02_traceability.md) |
| T03 Grant Agreement Coverage (OpsCon Appendix D) | table, generated | [`T03_grant_coverage.md`](T03_grant_coverage.md) |
| T04 Deployment Ceilings, Modes and Fault Injection (OpsCon Table 9) | table, generated | [`T04_deployments.md`](T04_deployments.md) |

To generate and render again (Python 3, PlantUML 1.2023 or later):

```sh
cd model/a3sys/views
python3 generate.py
plantuml -tsvg D*.puml
plantuml -tpng D*.puml
```

## Syside renders

Syside (1.x, with `syside viz`) draws the views from the model itself. Each view with a PlantUML drawing also has the diagram Syside draws for it, next to it as `X.syside.svg`, `X.syside.png` and `X.syside.drawio`. Table and text views are not drawn. The `.syside.drawio` files are converted by [`tools/syside2drawio.py`](../../../tools/syside2drawio.py) (Roboto Condensed text, connectors attached to their ports). They are made by [`tools/syside_views.py`](../../../tools/syside_views.py) and must not be edited by hand; draw them again after changing the model:

```sh
python3 tools/syside_views.py a3sys
```

The hand drawings and the Syside renders answer different needs: the drawings are selected and laid out for documents, the Syside renders show exactly what the view exposes. When they disagree, the model is right.

## draw.io files of the PlantUML drawings

Each PlantUML render also has an editable draw.io file (`.drawio`, for draw.io desktop or diagrams.net). They are converted from the SVG renders by [`tools/puml2drawio.py`](../../../tools/puml2drawio.py): shapes, text and connectors are native draw.io objects, so they can be moved and restyled. In activity and sequence diagrams, a connector is attached only where its end touches a box. Convert again after rendering:

```sh
python3 tools/puml2drawio.py model/*/views/*.svg      # skips the *.syside.svg files
```

The `.puml` files remain the source: edits made in draw.io are lost when the files are converted again.

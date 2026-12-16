# Tank — example application of A3Sys

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
BSD-3-Clause licence.

Tank is a small example of A3Sys used for resilience through redundancy. An electric heater keeps a tank at a set temperature. Three alternative controllers can drive the heater:

| Controller | Quality | Character |
|---|---|---|
| MPC, model predictive control | 1.0 | Best performance: plans 30 s ahead within the heater limits |
| LQR, linear-quadratic regulator | 0.8 | Good performance, no constraint handling |
| PID | 0.6 | Robust and simple, but slower |

A3Sys keeps the best usable controller in use: **MPC; if it fails, LQR; if that fails too, PID**. If no controller is left, it puts the tank in a safe hold with the heater off. When a better controller has been repaired and has stayed healthy for 10 s, A3Sys returns to it.

Every component is judged by one polymorphic function, `observe_state()`. It applies to controllers, the sensor, the heater, or anything else, and returns a state: `WORKING`, `DEGRADED`, `ERROR`, `STALE`, `OFF` or `UNKNOWN`.

The example comes with a simulation of the tank and the three controllers, scenarios with a headless regression, and an operation console in the terminal, built with [Textual](https://textual.textualize.io/). In the console you can watch the system and inject faults into the controllers.

Tank uses the generic A3Sys core unchanged, like the other two applications: [A-1](../airship/README.md) (the AIRSHIP craft) and [MyRobot](../myrobot/README.md). It is plain Python and needs no ROS at run time.

## Quick start

From a checkout, with Python 3.10 or later:

```bash
pip install pyyaml textual
cd lyrical_pkg/applications/tank/a3sys_tank
python -m a3sys_tank.console                 # the console; --cold starts the tank at 20 C
python -m a3sys_tank.ci                      # the scenarios, headless (18 runs)
python -m pytest -q test                     # the tests
```

The entry points find the generic packages (`lyrical_pkg/a3sys`, `lyrical_pkg/a3sys_mockups`) in the checkout by themselves. After a `colcon build`, the same programs are installed as `a3sys_tank_console` and `a3sys_tank_ci`.

## Try it

1. Start the console. The banner shows **L1 Monitoring**. The tank is at 60 °C under MPC, and every component is `WORKING`.
2. Press `+` four times to raise the authority level to **L5 Autonomous adaptation**.
3. Press `1` to choose the MPC, then `e` to make it raise exceptions. Within a second:
   - `observe_state` reports the MPC as `ERROR`, and A3Sys sees it as `UNAVAILABLE`;
   - the function `temperature_control` becomes `UNAVAILABLE`;
   - A3Sys executes `switch_controller -> control_lqr` and recommends repairing the MPC.

   The tank hardly notices.
4. Press `2` then `s`: the LQR output is now stuck at full power. Its `observe_state` still says `WORKING`. The temperature climbs until the tracking requirement (3 °C) is violated. A3Sys then switches to PID, and demotes the LQR as a suspect.
5. Press `1` then `r` to repair the MPC. After 10 s of health, A3Sys executes `restore_preferred_controller -> control_mpc`.
6. Press `0` to go back to L1, and repeat the faults. Now A3Sys only logs what it would have done.
   - With a stuck MPC, nothing stops the heating until the hardware safety cutout trips at 95 °C.
   - Before that, the panel's anticipation line warns that the 90 °C limit will be reached.

| Keys | Action |
|---|---|
| `1` `2` `3` | Choose the controller to act on: MPC, LQR, PID (marked `*`; `>` marks the one in use) |
| `e` `h` `n` `s` `o` | Inject a fault: exception, hang, NaN output, stuck output, overrun |
| `r` | Repair it: restart, fault cleared (logged as ground truth, like the injection) |
| `u` | Use it: select it by hand, as an operator would |
| `+` `-` `0` | Raise the level (from the console, confirmed), lower it, lower to L1 |
| `a` | Pre-approve the controller switches, for L4 |
| `y` `x` | Confirm or reject the oldest decision waiting for confirmation (L4) |
| `up` `down` | Set point ±5 °C |
| `d` | Cold inflow (an 800 W disturbance) on or off |
| `g` | Resume temperature control after a safe hold or a cutout |
| `space` `f` `q` | Pause, change the speed (×1 to ×20), quit |

Console options:

| Option | Meaning |
|---|---|
| `--speed N` | Simulated seconds per second: 1, 2, 5 (default), 10, 20 |
| `--cold` | Start at 20 °C and watch the heat-up |
| `--config tank_soi` | The in-operation configuration: ceiling L2, no fault injection |
| `--reasoner pellet` | Check the self-model with an OWL reasoner at start-up (needs Owlready2 and Java) |
| `--no-log` | Do not write the A3Sys log |
| `--seed N` | Seed of the sensor noise |

By default A3Sys writes its JSONL log to `~/.ros/a3sys/a3sys_tank_<stamp>.jsonl`; the console prints the path when it quits.

What A3Sys does with the same fault depends on the authority level. For example, when the MPC raises exceptions:

| Level | `switch_controller` | Result |
|---|---|---|
| L1 | `WOULD_HAVE` | Logged only. The switch turns the heater off and the tank cools |
| L2, L3 | `ADVISED` | People are told to switch to LQR. There is no shadow controller bank, so L3 is the same as L2. The operator can press `2` `u` |
| L4 | `PENDING_CONFIRMATION` | Executed when the operator confirms (`y`), or at once if pre-approved (`a`) |
| L5 | `EXECUTED` | LQR takes over 1 s after the fault |

## How it works

### Two levels of detection

`observe_state()` sees what a component shows of itself, at the component level:

| Fault | What `observe_state` reports | Why |
|---|---|---|
| `exception` | `ERROR` | The task is alive but every period fails |
| `hang` | `STALE` | No heartbeat for 3 control periods |
| `nan` | `ERROR` | The output is not a valid heater power |
| `overrun` | `DEGRADED` | Deadline misses: still usable, so no switch |
| `stuck` | `WORKING` | The output is valid, just wrong |

A stuck output can only be found by its effect, at the function level. The self-model gives `temperature_control` the requirement `temperature_tracking`: once the tank is regulating, it must stay within 3 °C of the set point. When this requirement is violated, A3Sys switches controllers just as it does when a component fails.

### Demotion

After a stuck controller has been replaced, it still looks `WORKING`. Without further knowledge, A3Sys would switch back to it. The application therefore demotes it: if the controller in use is replaced while the tracking requirement is violated, and it looked usable, it is reported unavailable until it is repaired (a new generation). The console marks it "demoted, suspect output".

### Returning to the best controller

The application publishes `controller_quality_gap`: the quality of the best controller that has been usable for at least `restore_delay_s` (10 s), minus the quality of the one in use. A positive gap violates the requirement `preferred_controller`. A3Sys then returns to the better controller. That decision declares "product quality INCREASED".

### Hot standby

All three controllers compute an output every second; only the active one drives the heater. A standby controller keeps its own state instead of copying the power applied. So when it takes over from a stuck controller, it is not wound up by the wrong output. The controller switch has its own fail-safe: if the active controller has no valid, fresh output, the switch turns the heater off.

### Other safeguards

- **Safe hold.** With no controller left, or above 90 °C, `enter_safe_hold` changes the objective to `safe_hold` (heater off). It needs L5.
- **Hardware cutout.** At 95 °C, a bimetal cutout switches the heater off and latches. It is outside every controller and outside A3Sys.

## Packages and files

```
tank/
└── a3sys_tank/
    ├── a3sys_tank/
    │   ├── plant.py          ThermalModel, TankPlant, TemperatureSensor, Heater (with its cutout)
    │   ├── controllers.py    Controller, MpcController, LqrController, PidController, ControllerSwitch
    │   ├── system.py         TankSystem: the components, operator actions, A3Sys effect sinks
    │   ├── observe.py        ComponentState, StateReport and observe_state() (singledispatch)
    │   ├── application.py    TankApplication: observation, demotion, quality gap, evaluation
    │   ├── harness.py        TankWorld: the tank in the generic A3Sys harness
    │   ├── scenarios.py      scenarios T1-T9 and their expected outcomes
    │   ├── ci.py             headless regression of every scenario at every level
    │   ├── runtime.py        TankRuntime: tank + A3Sys core in one process, operator commands
    │   ├── console.py        the Textual operation console
    │   └── _paths.py         finds the generic packages in a checkout
    ├── config/
    │   ├── deployments/
    │   │   ├── tank_m.yaml       simulated tank: ceiling L5, fault injection on
    │   │   └── tank_soi.yaml     tank in operation: ceiling L2, observe and advise only
    │   ├── models/
    │   │   ├── tank_application_model.yaml   self-model (generated from SysML)
    │   │   └── tank_catalogue.yaml           catalogue of adaptations (generated from SysML)
    │   └── release_manifest.json   SHA-256 of each configuration file
    └── test/                 observe_state, controllers, application, scenarios, console,
                              and that the YAML still matches the SysML model
```

The SysML model is outside the package, with the other applications' models:

```
model/tank/
├── A3SysTank.sysml              self-model and catalogue: source of the two YAML files
└── A3SysTankApplication.sysml   the application interface (observer, evaluator, effect points)
```

### The simulation (`plant.py`, `controllers.py`, `system.py`)

**The tank.** A lumped thermal model: C dT/dt = P_heater − UA (T − T_ambient) − P_disturbance.

| | Nominal model | Simulated tank |
|---|---|---|
| Used by | the controllers and A3Sys | the simulation |
| Heat capacity C | 8000 J/K | 8400 J/K |
| Loss coefficient UA | 30 W/K | 33 W/K |

The difference between the two is the model error every model-based controller must cope with. The heater gives up to 3 kW, and the ambient is at 20 °C. The sensor has a 2 s lag and 0.03 °C noise.

**The controllers**, measured on the simulated tank:

| | Heat-up from 20 °C to regulating at 60 °C | Worst error during an 800 W cold inflow |
|---|---|---|
| MPC | 160 s | 0.45 °C |
| LQR | 170 s | 0.9 °C |
| PID | 214 s | 1.4 °C |

- **MPC:** a 30-step horizon, heater limits as constraints, and a disturbance observer for offset-free tracking. It is solved in pure Python by accelerated projected gradient, with the gradient from the adjoint recursion.
- **LQR:** integral action, from the discrete Riccati equation iterated on the 2×2 augmented system.
- **PID:** derivative on the measurement, and conditional integration against windup.

No numerical library is needed.

**`TankSystem`** puts the components together. It offers what an operator does (set point, disturbance, manual selection, faults, repair, resume) and two effect sinks for A3Sys:

- `reconfigure` selects a controller; it refuses requests stamped below L4;
- `command` changes the objective; it refuses requests stamped below L5.

### `observe_state()` (`observe.py`)

`observe_state` is a `functools.singledispatch` function: one name, one implementation per kind of component.

```python
@singledispatch
def observe_state(component, now) -> StateReport:      # generic: anything with a heartbeat
    ...

@observe_state.register
def _(controller: Controller, now) -> StateReport:    # heartbeat, exceptions, output, deadlines
    ...
```

- **Controllers** are judged by their heartbeat, exceptions, the validity of their output and their deadlines.
- **The sensor** is judged by its sample age and the range of its reading.
- **The heater** is judged by its cutout and by commanded against measured power.
- **The controller switch** has no observer of its own, so the generic one applies: a heartbeat.
- **A new kind of component** needs only `@observe_state.register`. Until it has one, the generic observer applies.

Every implementation returns a `StateReport`: the state, a human-readable detail, and the numbers the state was judged from.

### The application (`application.py`)

`TankApplication` subclasses the generic `a3sys.core.application.Application`.

- `observe_system()` applies `observe_state()` to every component. A component is available to A3Sys if its state is usable (`WORKING` or `DEGRADED`) and it is not demoted.
- It publishes the metrics `tank_temperature_c`, `tracking_error_c`, `heater_power_w` and `controller_quality_gap`, and the objective and phase.
- `evaluate()` predicts the temperature 60 s ahead at the current heater power, and the time to the 90 °C limit. These form the anticipation record `overtemperature`.

All the application's own state goes through the observations, so an A3Sys log replays to the same decisions.

### The self-model and the catalogue (`model/tank/A3SysTank.sysml`)

The source is the SysML model [`A3SysTank.sysml`](../../../model/tank/A3SysTank.sysml), item def `TankApplicationModel`, as for the A-1 and MyRobot. The two files in `config/models/` that A3Sys loads are generated from it: do not edit them. The self-model has:

- **Values:** safety (weight 1.0) and product quality (0.5).
- **Components:** the sensor, the heater, the controller switch and the three controllers.
- **Functions:** `temperature_sensing`, `heating` and `temperature_control`. The last has three designs, each requiring its controller and the switch: `control_mpc` (quality 1.0), `control_lqr` (0.8) and `control_pid` (0.6).
- **Requirements:**

  | Requirement | Metric | Condition |
  |---|---|---|
  | `temperature_tracking` | `tracking_error_c` | ≤ 3 °C, only while `REGULATING` |
  | `preferred_controller` | `controller_quality_gap` | ≤ 0 |
  | `temperature_limit` | `tank_temperature_c` | ≤ 90 °C |
- **Objectives:** `maintain_temperature`, with the fallback `safe_hold`.

The catalogue, `tank_catalogue.yaml`:

| Adaptation | Kind | Trigger | Effect |
|---|---|---|---|
| `switch_controller` | substitute a design (needs L4, or L5 without confirmation) | `temperature_control` unavailable, or `temperature_tracking` violated | Best usable alternative controller |
| `restore_preferred_controller` | substitute a design | `preferred_controller` violated | Back to the better controller |
| `enter_safe_hold` | change the objective (needs L5) | a function unavailable, or `temperature_limit` violated | Heater off, wait for people |
| `recommend_controller_repair` | recommendation (L2 and above) | a controller unavailable | Asks people to repair it |

`switch_controller` has the highest priority. So with no controller left, it is not applicable, and the safe hold is chosen. Choosing *which* controller is generic A3Sys behaviour: the usable design with the highest quality.

After changing the SysML model, regenerate the YAML and then the release manifest (from the repository root):

```bash
python3 lyrical_pkg/tools/sysml2yaml.py --model model/tank/A3SysTank.sysml \
    --definition TankApplicationModel \
    --output-dir lyrical_pkg/applications/tank/a3sys_tank/config/models
syside check --warnings-as-errors model/      # optional: validate the SysML
```

Keep `A3SysTank.sysml` in the layout that `lyrical_pkg/tools/yaml2sysml.py` writes; the test `test_model_sync.py` checks both that layout and that the committed YAML matches the model. The application interface, [`A3SysTankApplication.sysml`](../../../model/tank/A3SysTankApplication.sysml), is written by hand and generates nothing. Pellet and HermiT both find the self-model consistent (`--reasoner pellet` or `hermit`).

### Deployments

| Setting | `tank_m` (simulated tank) | `tank_soi` (tank in operation) |
|---|---|---|
| Ceiling | L5 | L2 |
| Fault injection | allowed | never |
| Raise the level only at rest | no | yes (in `SAFE_HOLD`) |
| Objective changes reach the tank | yes | no |

A3Sys checks every file under `config/` against `release_manifest.json` at start-up. After a deliberate change, regenerate the manifest (from `lyrical_pkg`):

```bash
PYTHONPATH=a3sys python3 -m a3sys.release_tool applications/tank/a3sys_tank/config --write --release 1.0.0
```

## Scenarios

`python -m a3sys_tank.ci` runs every scenario at every level listed for it, 18 runs in about 4 s, and prints PASS or FAIL. It takes the generic options: `--only`, `--seed`, `--reasoner`, `--config` and `--report`.

Unless a scenario says otherwise, the tank starts at its 60 °C set point under MPC, is regulating after 15 s, and the fault comes at 30 s.

| Id | Scenario | Levels | Outcome at the highest level |
|---|---|---|---|
| T1 | Nominal heat-up from 20 °C | L1 | No adaptation. Regulating, overshoot below 1.5 °C |
| T2 | MPC raises exceptions | L1–L5 | L5: LQR at 31 s. L1 would-have, L2–L3 advised, L4 after confirmation |
| T2p | Same, L4 with pre-approval | L4 | LQR at 31 s, no confirmation needed |
| T3 | MPC hangs, then LQR outputs NaN | L5 | LQR at 33 s, PID at 71 s |
| T3d | MPC and LQR fail together | L5 | Straight to PID at 31 s |
| T4 | MPC output stuck at full power | L5 | Tracking violated: LQR at 48 s, peak 63.5 °C. MPC demoted, never selected again |
| T4l | Same, A3Sys at L1 | L1 | Would-have switch at 48 s. Anticipated overtemperature; would-have safe hold at 259 s; hardware cutout at 326 s |
| T5 | MPC fails and is repaired at 60 s | L5 | LQR at 31 s, back to MPC at 70 s (after 10 s of health) |
| T6 | All three controllers fail | L1, L5 | L5: safe hold at 31 s, heater off |
| T7 | MPC overruns its deadline | L5 | MPC `DEGRADED`, still in use: no switch |
| T8 | The standby PID hangs | L2, L5 | No switch; repair recommended |
| T9 | Cold inflow (a disturbance, not a fault) | L5 | No adaptation; MPC holds within 0.5 °C |

The tests (`python -m pytest -q test`, 77 tests in about 18 s) also cover:

- every fault against every controller in `observe_state`;
- the controllers' performance and limits, and the LQR's stability;
- the level checks at the tank's boundary;
- configuration tampering;
- the in-operation configuration, which only advises;
- the console, driven headless with Textual's test pilot (skipped if Textual is not installed);
- replay of A3Sys logs, which reproduces the same decisions;
- the generated YAML against the SysML model (skipped outside a checkout).

## Limits of the example

- **The console and the simulation run in one process with A3Sys.** The application observes the components directly. In a ROS deployment, `observe_state` would run beside the components and its reports would reach A3Sys as `/diagnostics`, and the controller switch would serve the reconfiguration request. This package has no ROS adapter yet.
- **The thermal model is a single lump.** There are no mixing delays, no phase change and no actuator dynamics. That is enough to make the controllers differ, not to design a real one.
- **Execution times are simulated, not measured.** An overrun flags deadline misses but still delivers the output.
- **The container image does not include this package or Textual.** Run it from a checkout, as above.

## See also

- [`lyrical_pkg/README.md`](../../README.md): the generic packages and the application interface.
- [A3Sys 09 — Applying A3Sys](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_09_Applying_A3Sys.md): how to write an application.
- [MyRobot](../myrobot/README.md) and [A-1](../airship/README.md): the other two applications.

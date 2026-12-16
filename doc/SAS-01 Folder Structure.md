# SAS-01 Folder Structure

| | |
|---|---|
| Status | Applied (2026-12-16) |
| Date | 2026-12-16 |
| Scope | Layout of the aslab/sas repository |

## 1. Purpose

This document proposes a folder structure for the repository that follows ROS 2 conventions. It also takes into account that SAS is developed model-first (MBSE): the SysML v2 models are the main source, and the runtime configuration is generated from them.

The repository holds three kinds of content:

- **The reusable SAS packages**: `sas`, plus `sas_interfaces`, `sas_console` and `sas_mockups`.
- **Two demo applications**: Tank (a heated tank with redundant controllers) and MyRobot (a Nav2 mobile robot in Gazebo).
- **The SysML v2 models** of SAS and of both demos. These are the authoritative source.

## 2. Problems with the current layout

1. **The distro name is a folder (`lyrical_pkg/`).** ROS repositories don't put the distro in a folder. When several distros must be supported, each gets its own branch (`lyrical`, `humble`). The packages should sit near the repository root.
2. **The workspace is inside the repository.** `lyrical_pkg/build`, `install` and `log` show that colcon runs inside the source tree. The usual setup is to clone the repository into `<ws>/src/sas` and build from `<ws>`, so build output never lands in the source tree.
3. **`applications/` is not the usual name.** ROS repositories call this folder `demos/` or `examples/`, as in ros2/demos and ros2_control_demos.
4. **The model tools are outside any package.** The scripts in `lyrical_pkg/tools/` (`sysml2yaml`, `yaml2sysml`, `selfmodel2owl`) are part of the applications' documented workflow, but they can't be installed or run with `ros2 run`. `licence_audit.py` in the same folder is a developer tool for the repository, which is a different kind of script.
5. **The container files sit with the packages.** `lyrical_pkg/Containerfile` and `lyrical_pkg/container/` describe the environment, not a package.

## 3. Proposed layout

```
sas/                              ← repository, cloned into <ws>/src/sas
├── README.md  LICENSE  CLAUDE.md
├── model/                        ← MBSE source of truth (top level, not inside any package)
│   ├── README.md
│   ├── sas/                      SAS metamodel, architecture, requirements, views
│   ├── myrobot/                  specializes model/sas
│   └── tank/                     specializes model/sas
├── sas/                          core package (ament_python): library, nodes, sas_release
├── sas_interfaces/               messages and services
├── sas_console/
├── sas_mockups/
├── sas_model_tools/              sysml2yaml, yaml2sysml, selfmodel2owl as console_scripts
│                                 (or fold them into sas as entry points)
├── demos/
│   ├── tank/
│   │   ├── README.md
│   │   └── sas_tank/             config/models/*.yaml generated from model/tank
│   └── myrobot/
│       ├── README.md
│       ├── sas_myrobot/          config/models/*.yaml generated from model/myrobot
│       ├── sas_myrobot_mockups/
│       └── sas_myrobot_gazebo/   (could later split into _bringup and _gazebo)
├── simulator/                    Gazebo Jetty scaffolding, shared worlds and models
├── docker/                       Containerfile, entrypoint, test script (from lyrical_pkg/)
├── tools/                        repository tools: md2pdf, drawio, syside views, licence_audit
└── doc/                          design notes such as this one
```

colcon searches the source tree recursively, so packages nested as `demos/<app>/<pkg>` are found. colcon ignores folders without a `package.xml` (`model/`, `tools/`, `docker/`, `doc/`), so they need no `COLCON_IGNORE` marker.

Package names don't change. Only their folders move.

## 4. Where the models go

The models stay in a single top-level `model/` tree, outside every package. There are three reasons:

- **The application models import the SAS model.** `model/myrobot` and `model/tank` specialize the definitions in `model/sas`. With one tree, `syside check model/` resolves the whole model in one pass, and the import paths stay stable.
- **The model stays the authority over the configuration.** Each package's `config/models/*.yaml` is generated from the model and carries a provenance header (for example, `source: model/tank/SASTank.sysml`). The package still has to contain its generated configuration, because ROS installs each package on its own and a package can't read files outside itself at runtime. `test_model_sync.py` checks that the generated YAML matches the model.
- **The placement shows the models' weight.** `model/` sits at the top level next to the code, not under `doc/` or inside a package.

### 4.1 Options considered

**Install the models as a ROS package (recommended as a follow-up).** Adding a small `package.xml` and `CMakeLists.txt` to `model/` would make it an ament_cmake package, `sas_model`, that installs the `.sysml` files to `share/sas_model`. The tools and the sync tests could then find the models through the ament index (`get_package_share_directory('sas_model')`) instead of relative repository paths. This would also close a current gap: the sync tests can't run in the container because `model/` isn't copied into it.

**Co-locate each demo's model with its packages (`demos/tank/model/`).** This suits demos that people copy as templates, but it splits the model tree, and the cross-model imports then have to cross folders. Not recommended.

## 5. Migration

Moving the folders affects the following:

| Item | Effect |
|---|---|
| Release manifests | No change. They hash paths relative to `config/` (`models/tank_catalogue.yaml`), so moving a package leaves its manifest valid. |
| `sas_tank/_paths.py` | No change. Its source-tree fallback climbs four levels from the module. In the new layout (`demos/tank/sas_tank/sas_tank/`) that is the repository root, where `sas/` and `sas_mockups/` will be. |
| Demo READMEs | Relative links change from `../../../model/...` to `../../model/...`. Commands that cite `lyrical_pkg/tools/...` must use the new tool location. |
| Containerfile | Copy paths change. Optionally, it also copies `model/` so the sync tests can run. |
| CLAUDE.md, readme.md | Update the folder descriptions. |
| Build output | Delete `lyrical_pkg/build`, `install` and `log`, then rebuild from a workspace outside the repository. |

Use `git mv` for the moves so that `git log --follow` keeps each file's history. Do the restructuring as one change on its own branch, and run the full test suite (`colcon test` plus the model sync tests) before merging.

## 6. As applied

The layout of section 3 was applied on 2026-12-16, with these decisions:

- **`sas_model_tools`** is an ament_python package with the console scripts `sas_sysml2yaml`, `sas_yaml2sysml` and `sas_selfmodel2owl`. Run from the source tree, the tools find the repository from their own location. Installed, they search for `model/sas` upwards from the working directory, so run them inside the checkout.
- **Tool names in generated text** use the module (`sas_model_tools.sysml2yaml`) rather than a file path. This applies to the SysML models and the tools' own output. The committed YAML configuration items were not regenerated: their headers still name `humble_pkg/tools/sysml2yaml.py`, so their release manifests stay valid. Their content matches the model (`sas_sysml2yaml --check`).
- **The packages README** (`lyrical_pkg/README.md`) became [SAS-02 Packages](SAS-02%20Packages.md).
- **The container build context** is the repository top folder (`podman build -f docker/Containerfile .`). The `.dockerignore` file keeps build output and `.git` out of the context. The image copies the eight packages and `tools/licence_audit.py`. It still does not copy `model/`, so the model sync tests are skipped in the image.
- **The `sas_model` package** of section 4.1 was not created. It remains a follow-up.
- **The simulator links** (`simulator/gazebo/models/pioneer2at`, `simulator/gazebo/worlds/mine_gallery.sdf`) now point into `demos/myrobot/sas_myrobot_gazebo`. Before the change they pointed to the old `a3sys_myrobot_gazebo` and were broken.

Verification, in a workspace outside the repository with ROS 2 Lyrical: `colcon build` of the nine packages, then `colcon test` with 339 tests, 0 failures and 14 skipped. The release manifests of `sas_myrobot` and `sas_tank` and the licence audit pass. Natively, without ROS, each package's tests give the same counts as before the move.

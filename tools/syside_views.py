#!/usr/bin/env python3
"""Render every SysML v2 view of the A3Sys models with Syside, next to the PlantUML renders.

The views folders (model/*/views) hold the PlantUML drawings made by hand for each view
(X.puml and its X.svg, X.png and X.drawio). This script adds what Syside draws from the
model itself, for the same view, beside them:

    model/tank/views/TK01_context.puml           drawn by hand (unchanged)
    model/tank/views/TK01_context.svg/.png/...   its renders (unchanged)
    model/tank/views/TK01_context.syside.svg     drawn by Syside from the model
    model/tank/views/TK01_context.syside.png
    model/tank/views/TK01_context.syside.drawio  converted by tools/syside2drawio.py

A view with no PlantUML drawing is written as <ID>.syside.* (e.g. TK04.syside.svg). Table
and text views (render asElementTable, asTextualNotation: T01-T05) are not diagrams and are
skipped.

Usage (from anywhere in the repository):
    python3 tools/syside_views.py                      # all four models, svg, png and drawio
    python3 tools/syside_views.py tank myrobot         # some models
    python3 tools/syside_views.py tank --only TK01 TK09
    python3 tools/syside_views.py --formats svg,drawio

Each application model (airship, myrobot, tank) is drawn together with the generic model
(model/a3sys/*.sysml), which it builds on. Needs Syside 1.x with the viz command (syside on
the PATH, or the command named by the environment variable SYSIDE) and a licence.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import syside2drawio  # noqa: E402

MODELS = {                      # model -> (views package, views file)
    "a3sys": ("A3SysViews::Diagrams", "A3SysViews.sysml"),
    "airship": ("A3SysAirShipViews::Diagrams", "A3SysAirShipViews.sysml"),
    "myrobot": ("A3SysMyRobotViews::Diagrams", "A3SysMyRobotViews.sysml"),
    "tank": ("A3SysTankViews::Diagrams", "A3SysTankViews.sysml"),
}
NOT_DIAGRAMS = ("asElementTable", "asTextualNotation")
FORMATS = ("svg", "png", "drawio")


def views_of(model: str):
    """(ID, name, render) of each view, in file order: render is its render keyword or ''."""
    text = (REPO / "model" / model / MODELS[model][1]).read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"\bview\s+<(\w+)>\s+'([^']*)'[^{;]*\{", text):
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        r = re.search(r"\brender\s+(\w+)\s*;", text[m.end():i])
        out.append((m.group(1), m.group(2), r.group(1) if r else ""))
    return out


def base_name(views_dir: Path, vid: str, name: str) -> str:
    """The PlantUML drawing of the view (TK01 -> TK01_context), or the ID itself. Where a
    view has several drawings, the one whose suffix appears in the view name."""
    pumls = sorted(p.stem for p in views_dir.glob(f"{vid}_*.puml"))
    simple = re.sub(r"\W+", "_", name.lower())
    for stem in pumls:
        if stem[len(vid) + 1:].lower() in simple:
            return stem
    return pumls[0] if pumls else vid


def syside() -> str:
    exe = os.environ.get("SYSIDE") or shutil.which("syside")
    if not exe:
        sys.exit("syside_views: syside not found (put it on the PATH or set SYSIDE)")
    return exe


def draw(model: str, fmt: str, tmp: Path, quiet: bool) -> dict:
    """Run syside viz view once for a model; return {view ID: file}."""
    files = [str(p) for p in sorted((REPO / "model" / "a3sys").glob("*.sysml"))]
    if model != "a3sys":
        files += [str(p) for p in sorted((REPO / "model" / model).glob("*.sysml"))]
    out = tmp / f"{model}-{fmt}"
    out.mkdir()
    cmd = [syside(), "viz", "view", *files, "-n", MODELS[model][0], "-f", fmt, "-o", str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    for line in (res.stdout + res.stderr).splitlines():
        if quiet and ("render style" in line or line.startswith("Wrote ")):
            continue                     # table views warn on every run; written files are listed below
        print(f"  {line}")
    found = {}
    for p in out.rglob(f"*.{fmt}"):    # a "/" in a view name may become a subfolder
        m = re.match(r"(?:diagram-)?(\w+)\b", p.relative_to(out).as_posix())
        if m:
            found[m.group(1)] = p
    if res.returncode and not found:
        sys.exit(f"syside_views: syside viz failed for {model} (exit code {res.returncode})")
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("models", nargs="*", metavar="MODEL",
                    help=f"models to draw ({', '.join(MODELS)}; default all)")
    ap.add_argument("--only", nargs="+", metavar="ID", help="views to draw, by ID (e.g. TK01 MR08)")
    ap.add_argument("--formats", default=",".join(FORMATS), help="svg, png and/or drawio (default all)")
    ap.add_argument("--verbose", action="store_true", help="show every line syside prints")
    a = ap.parse_args(argv)
    formats = [f.strip() for f in a.formats.split(",") if f.strip()]
    bad = set(formats) - set(FORMATS)
    if bad:
        ap.error(f"unknown format(s): {', '.join(sorted(bad))}")
    models = a.models or list(MODELS)
    unknown = [m for m in models if m not in MODELS]
    if unknown:
        ap.error(f"unknown model(s): {', '.join(unknown)} (choose from {', '.join(MODELS)})")
    total = 0
    with tempfile.TemporaryDirectory(prefix="syside-views-") as t:
        tmp = Path(t)
        for model in models:
            views_dir = REPO / "model" / model / "views"
            wanted = [(v, n) for v, n, r in views_of(model) if r not in NOT_DIAGRAMS
                      and (not a.only or v in a.only)]
            if not wanted:
                continue
            print(f"{model}: {len(wanted)} views")
            svgs = draw(model, "svg", tmp, not a.verbose) if {"svg", "drawio"} & set(formats) else {}
            pngs = draw(model, "png", tmp, not a.verbose) if "png" in formats else {}
            for vid, name in wanted:
                stem = base_name(views_dir, vid, name) + ".syside"
                base = views_dir / stem
                done = []
                if "svg" in formats and vid in svgs:
                    shutil.copyfile(svgs[vid], views_dir / f"{stem}.svg")
                    done.append("svg")
                if "png" in formats and vid in pngs:
                    shutil.copyfile(pngs[vid], views_dir / f"{stem}.png")
                    done.append("png")
                if "drawio" in formats and vid in svgs:
                    syside2drawio.convert(svgs[vid], views_dir / f"{stem}.drawio")
                    done.append("drawio")
                rel = base.relative_to(REPO)
                print(f"  {vid:5} {rel}.{{{','.join(done)}}}" if done else f"  {vid:5} not drawn by syside")
                total += bool(done)
    print(f"{total} views written")
    return 0


if __name__ == "__main__":
    sys.exit(main())

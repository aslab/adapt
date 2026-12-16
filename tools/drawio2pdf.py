#!/usr/bin/env python3
"""Convert draw.io figures to PDF with the draw.io desktop command-line exporter.

Usage:
    python3 tools/drawio2pdf.py doc/OpsCon/fig               # every *.drawio in the folder
    python3 tools/drawio2pdf.py fig/a.drawio fig/b.drawio    # selected files
    python3 tools/drawio2pdf.py doc/OpsCon/fig --force       # re-export even if up to date

Each FILE.drawio is exported to FILE.pdf next to it, cropped to the diagram, with
all pages of the diagram in one PDF. A PDF newer than its source is skipped unless
--force is given. Exported .drawio.svg files are not used as sources: the .drawio
file is the editable original.

Requirements: the draw.io desktop application (https://github.com/jgraph/drawio-desktop).
The executable is looked up in this order: --drawio, the DRAWIO environment
variable, `drawio` or `draw.io` on the PATH, and the standard macOS, Linux and
Windows install locations.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

CANDIDATES = [
    "/Applications/draw.io.app/Contents/MacOS/draw.io",
    "/usr/bin/drawio",
    "/opt/drawio/drawio",
    "/snap/bin/drawio",
    r"C:\Program Files\draw.io\draw.io.exe",
]


def find_drawio(explicit):
    for c in [explicit, os.environ.get("DRAWIO"), shutil.which("drawio"), shutil.which("draw.io"), *CANDIDATES]:
        if c and pathlib.Path(c).is_file():
            return c
    sys.exit("draw.io executable not found: install draw.io desktop, or pass --drawio or set DRAWIO")


def sources(paths):
    for p in map(pathlib.Path, paths):
        if p.is_dir():
            yield from sorted(p.glob("*.drawio"))
        elif p.suffix == ".drawio" and p.is_file():
            yield p
        else:
            sys.exit(f"not a .drawio file or folder: {p}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help=".drawio files or folders containing them")
    ap.add_argument("--force", action="store_true", help="export even if the PDF is up to date")
    ap.add_argument("--drawio", help="path to the draw.io executable")
    args = ap.parse_args()

    exe = find_drawio(args.drawio)
    failed = 0
    for src in sources(args.paths):
        out = src.with_suffix(".pdf")
        if not args.force and out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
            print(f"up to date  {out}")
            continue
        cmd = [exe, "--export", "--format", "pdf", "--crop", "--all-pages", "--output", str(out), str(src)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            failed += 1
            print(f"FAILED      {src}\n{r.stderr.strip()}", file=sys.stderr)
        else:
            print(f"exported    {out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Draw SysML v2 views with Syside and save them as editable draw.io diagrams.

`syside viz` writes SVG, PNG or JPEG only. This wrapper runs `syside viz view` (or
`syside viz element`) to SVG in a temporary folder and converts each SVG into a .drawio
file with native draw.io shapes, so the diagrams can be edited, restyled and exported
from draw.io (desktop or diagrams.net) and by tools/drawio2pdf.py.

How the Syside SVG is mapped:

  * Boxes (parts, ports, states, actions, definitions, the view frame) become vertices.
    A box that encloses others becomes a container: moving it in draw.io moves its
    header, compartment rules, texts, ports and nested boxes with it.
  * Notes and comments become note shapes; filled circles (initial states) ellipses.
  * Lines become connectors. An end that touches a port or a box is attached to it, so
    the line follows when the box is moved; the route, dashes and arrowheads are kept.
  * Texts keep their position, size, italics, bold and colour, in Roboto Condensed
    (the narrow form of the Roboto that Syside draws with; a Google web font that
    draw.io loads; change it with --font and --font-url), falling back to a narrow
    sans-serif where the font cannot be loaded; the direction arrows drawn inside ports
    become the port's label. draw.io desktop exports (tools/drawio2pdf.py) use the fonts
    installed on the computer: install Roboto Condensed there, e.g.
        brew install --cask font-roboto-condensed

Usage:
  # one view, or all views under a name (each becomes NAME.drawio in DIR)
  python3 tools/syside2drawio.py view "model/a3sys/*.sysml" "model/tank/*.sysml" \\
      -n A3SysTankViews::Diagrams::TK01 -o build/tank-views
  # an element without a view
  python3 tools/syside2drawio.py element "model/a3sys/*.sysml" \\
      -n A3SysBehavior::AuthorityMachine::AuthorityLevelMachine -v state_transition \\
      -o build/D15.drawio
  # SVG files already drawn by syside viz (writes X.drawio next to X.svg, or in --out)
  python3 tools/syside2drawio.py convert build/tank-views/*.svg [--out DIR]

  # another font: a local one (no web font), or another Google font
  python3 tools/syside2drawio.py convert --font "Iosevka Term" X.svg
  python3 tools/syside2drawio.py convert --font "Ubuntu Mono" --char-width 0.56 \\
      --font-url "https://fonts.googleapis.com/css?family=Ubuntu+Mono" X.svg
  python3 tools/syside2drawio.py convert --font "Ubuntu Condensed" --char-width 0.45 \\
      --font-url "https://fonts.googleapis.com/css?family=Ubuntu+Condensed" X.svg
  python3 tools/syside2drawio.py convert --font Inconsolata --char-width 0.4 \\
      --font-url "https://fonts.googleapis.com/css2?family=Inconsolata:wdth,wght@75,400;75,700" X.svg

Options after the model files are passed to syside viz unchanged (-n, -d, -r, -v,
--expose, -t ...), except -f and -o, which the wrapper sets. --font, --font-url and --char-width (the
mean advance width of a character in font sizes, 0.47 for Roboto Condensed, used to size
the text boxes) are the wrapper's own; a font given by name alone is taken as installed locally. The Syside command is
`syside` on the PATH, or the one named by the environment variable SYSIDE.

Standard library only (plus Syside 1.x for the view and element commands).
"""
from __future__ import annotations

import argparse
import html
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

SVG = "{http://www.w3.org/2000/svg}"
FONT = "Roboto Condensed"        # condensed font for all texts (--font): Syside's Roboto, narrower
# web font (--font-url, '' for none): regular, italic, bold and bold italic
FONT_URL = "https://fonts.googleapis.com/css2?family=Roboto+Condensed:ital,wght@0,400;0,700;1,400;1,700"
# used when the font is not available (draw.io desktop exports do not always load web fonts)
FONT_FALLBACK = "Arial Narrow,Helvetica Neue,Helvetica,Arial,sans-serif"
CHAR_W = 0.47                    # mean advance width of a character, in font sizes (to size text boxes)
EDGE_STROKE = "#1A1A1A"          # Syside: connectors; boxes and rules use other colours
TOL = 2.5                        # px: how close an end must be to a box to be attached

# --------------------------------------------------------------------------------------- #
# Geometry and SVG parsing                                                                #
# --------------------------------------------------------------------------------------- #

Matrix = Tuple[float, float, float, float, float, float]      # a b c d e f
IDENTITY: Matrix = (1, 0, 0, 1, 0, 0)


def mul(m: Matrix, n: Matrix) -> Matrix:
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def apply(m: Matrix, x: float, y: float) -> Tuple[float, float]:
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def parse_transform(text: Optional[str]) -> Matrix:
    m = IDENTITY
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", text or ""):
        v = [float(t) for t in re.split(r"[ ,]+", args.strip()) if t]
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            t = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
            if len(v) == 3:
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix":
            t = tuple(v)  # type: ignore[assignment]
        else:
            continue
        m = mul(m, t)
    return m


def path_points(d: str) -> Tuple[List[Tuple[float, float]], bool, bool]:
    """Absolute M/L/H/V/A/Z paths as Syside writes them: (points, closed, has arcs)."""
    pts: List[Tuple[float, float]] = []
    x = y = 0.0
    closed = arcs = False
    for cmd, args in re.findall(r"([MLHVAZmlhvaz])([^MLHVAZmlhvaz]*)", d):
        v = [float(t) for t in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", args)]
        c = cmd.upper()
        if c in "ML":
            for i in range(0, len(v) - 1, 2):
                x, y = v[i], v[i + 1]
                pts.append((x, y))
        elif c == "H":
            for x in v:
                pts.append((x, y))
        elif c == "V":
            for y in v:
                pts.append((x, y))
        elif c == "A":
            arcs = True
            for i in range(0, len(v) - 6, 7):
                x, y = v[i + 5], v[i + 6]
                pts.append((x, y))
        elif c == "Z":
            closed = True
    return pts, closed, arcs


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    @property
    def area(self) -> float:
        return self.w * self.h

    def contains(self, o: "Box", tol: float = 0.5) -> bool:
        return (o.x >= self.x - tol and o.y >= self.y - tol and o.x2 <= self.x2 + tol and o.y2 <= self.y2 + tol)

    def contains_point(self, x: float, y: float, tol: float = 0.0) -> bool:
        return self.x - tol <= x <= self.x2 + tol and self.y - tol <= y <= self.y2 + tol

    def on_border(self, x: float, y: float, tol: float = TOL) -> bool:
        if not self.contains_point(x, y, tol):
            return False
        return (abs(x - self.x) <= tol or abs(x - self.x2) <= tol or abs(y - self.y) <= tol or abs(y - self.y2) <= tol)

    def key(self) -> Tuple[int, int, int, int]:
        return (round(self.x), round(self.y), round(self.w), round(self.h))


def bbox(pts) -> Box:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return Box(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


# --------------------------------------------------------------------------------------- #
# Scene: what the SVG draws                                                               #
# --------------------------------------------------------------------------------------- #


@dataclass
class Shape:
    box: Box
    order: int
    kind: str = "rect"            # rect | rounded | note | ellipse | rhombus | port
    fill: Optional[str] = None
    stroke: Optional[str] = None
    label: str = ""
    id: str = ""
    parent: Optional["Shape"] = None
    children: List["Shape"] = field(default_factory=list)


@dataclass
class Line:
    pts: List[Tuple[float, float]]
    order: int
    stroke: str
    dashed: Optional[str] = None
    start_arrow: bool = False
    end_arrow: bool = False


@dataclass
class Text:
    x: float
    y: float
    size: float
    anchor: str
    html: str
    plain: str
    order: int


@dataclass
class Glyph:
    """A small stroked mark: an arrowhead (on a line or inside a port)."""
    tip: Tuple[float, float]
    direction: Tuple[float, float]
    order: int


class Scene:
    def __init__(self):
        self.shapes: List[Shape] = []
        self.lines: List[Line] = []
        self.texts: List[Text] = []
        self.glyphs: List[Glyph] = []
        self.width = self.height = 0.0
        self._order = 0

    def next(self) -> int:
        self._order += 1
        return self._order


def _color(v: Optional[str]) -> Optional[str]:
    return None if v in (None, "none") else v


def read_svg(path: Path) -> Scene:
    root = ET.parse(path).getroot()
    sc = Scene()
    sc.width = float(root.get("width", "0").rstrip("px") or 0)
    sc.height = float(root.get("height", "0").rstrip("px") or 0)
    shapes_by_key = {}

    def add_closed(pts, arcs, fill, stroke, in_group):
        b = bbox(pts)
        if b.w < 1 or b.h < 1:
            return
        if len(pts) <= 4 and not arcs and b.area < 400 and in_group is False and fill and len(set(pts)) == 3:
            return                                   # the folded corner of a note
        kind = "rounded" if arcs else "rect"
        diagonal = any(abs(p[0] - q[0]) > 0.5 and abs(p[1] - q[1]) > 0.5 for p, q in zip(pts, pts[1:]))
        if not arcs and diagonal:
            kind = "rhombus" if len(set(pts)) == 4 and _is_rhombus(pts) else "note"   # note: a cut corner
        k = b.key()
        s = shapes_by_key.get(k)
        if s is None:
            s = Shape(b, sc.next(), kind)
            shapes_by_key[k] = s
            sc.shapes.append(s)
        if fill and not s.fill:
            s.fill = fill
        if stroke:
            s.stroke = stroke
        if kind == "note":
            s.kind = "note"
        if kind == "rounded" and s.kind == "rect":
            s.kind = "rounded"

    def walk(el, m: Matrix, in_group: bool):
        tag = el.tag.replace(SVG, "")
        m = mul(m, parse_transform(el.get("transform")))
        if tag == "g":
            for ch in el:
                walk(ch, m, True)
            return
        fill = _color(el.get("fill"))
        stroke = _color(el.get("stroke"))
        if tag == "path":
            pts, closed, arcs = path_points(el.get("d", ""))
            if not pts:
                return
            pts = [apply(m, *p) for p in pts]
            if in_group and not closed:
                # arrowhead mark: three points, tip in the middle
                if len(pts) == 3:
                    a, tip, c = pts
                    mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                    sc.glyphs.append(Glyph(tip, (tip[0] - mid[0], tip[1] - mid[1]), sc.next()))
                return
            if closed:
                add_closed(pts, arcs, fill, stroke, in_group)
        elif tag == "polyline":
            raw = [float(t) for t in re.split(r"[ ,]+", el.get("points", "").strip()) if t]
            pts = [apply(m, raw[i], raw[i + 1]) for i in range(0, len(raw) - 1, 2)]
            if len(pts) >= 2:
                sc.lines.append(Line(pts, sc.next(), stroke or EDGE_STROKE, el.get("stroke-dasharray")))
        elif tag == "circle":
            cx, cy = apply(m, float(el.get("cx", 0)), float(el.get("cy", 0)))
            r = float(el.get("r", 0)) * math.hypot(m[0], m[1])
            s = Shape(Box(cx - r, cy - r, 2 * r, 2 * r), sc.next(), "ellipse", fill, stroke)
            sc.shapes.append(s)
        elif tag == "rect" and el.get("width") and not in_group and float(el.get("x", 0)) == 0 \
                and float(el.get("y", 0)) == 0:
            return                                   # page background
        elif tag == "text":
            x, y = apply(m, float(el.get("x", 0)), float(el.get("y", 0)))
            size = float(el.get("font-size", "10"))
            parts, plain = [], []
            spans = list(el.findall(SVG + "tspan")) or [el]
            for sp in spans:
                t = sp.text or ""
                plain.append(t)
                h = html.escape(t)
                if sp.get("font-weight") in ("700", "bold"):
                    h = f"<b>{h}</b>"
                if sp.get("font-style") == "italic":
                    h = f"<i>{h}</i>"
                col = sp.get("fill")
                if col and col.upper() != "#1A1A1A":
                    h = f'<font color="{col}">{h}</font>'
                parts.append(h)
            sc.texts.append(Text(x, y, size, el.get("text-anchor", "start"), "".join(parts), "".join(plain),
                                 sc.next()))
        else:
            for ch in el:
                walk(ch, m, in_group)

    for ch in root:
        if ch.tag.replace(SVG, "") in ("defs", "style"):
            continue
        walk(ch, IDENTITY, False)
    return sc


def _is_rhombus(pts) -> bool:
    b = bbox(pts)
    cx, cy = b.x + b.w / 2, b.y + b.h / 2
    return all(abs(p[0] - cx) < 1 or abs(p[1] - cy) < 1 for p in pts)


# --------------------------------------------------------------------------------------- #
# Structure: containers, ports, attachments                                               #
# --------------------------------------------------------------------------------------- #


def build(sc: Scene) -> None:
    shapes = sc.shapes
    # ports: small squares or narrow bars that straddle the border of a bigger box
    for s in shapes:
        b = s.box
        if s.kind == "rect" and min(b.w, b.h) <= 16 and max(b.w, b.h) <= 80:
            s.kind = "port"
    # parent: the smallest other box that contains the shape (a port: whose border it sits on)
    order = sorted(shapes, key=lambda s: s.box.area)
    for s in shapes:
        cx, cy = s.box.x + s.box.w / 2, s.box.y + s.box.h / 2
        cands = []
        for o in order:
            if o is s or o.kind in ("port", "ellipse", "note") or o.box.area <= s.box.area:
                continue
            if s.kind == "port":
                if o.box.on_border(cx, cy, s.box.w / 2 + 1) or o.box.contains_point(cx, cy):
                    cands.append(o)
            elif o.box.contains(s.box):
                cands.append(o)
        if cands:
            s.parent = min(cands, key=lambda o: o.box.area)
            s.parent.children.append(s)
    # port direction arrows become the port's label; line arrowheads go to their lines
    for g in sc.glyphs:
        port = next((s for s in shapes if s.kind == "port" and s.box.contains_point(*g.tip, 1)), None)
        if port is not None:
            dx, dy = g.direction
            arrow = ("▸" if dx > 0 else "◂") if abs(dx) >= abs(dy) else ("▾" if dy > 0 else "▴")
            if arrow not in port.label:
                port.label += arrow
            continue
        best, bd, at_end = None, 9.0, True
        for ln in sc.lines:
            for end, p in ((False, ln.pts[0]), (True, ln.pts[-1])):
                d = math.hypot(p[0] - g.tip[0], p[1] - g.tip[1])
                if d < bd:
                    best, bd, at_end = ln, d, end
        if best is not None:
            if at_end:
                best.end_arrow = True
            else:
                best.start_arrow = True


def owner_of(sc: Scene, x: float, y: float, w: float = 0, h: float = 0) -> Optional[Shape]:
    """Smallest container (not a port) that holds a rectangle."""
    b = Box(x, y, w, h)
    cands = [s for s in sc.shapes if s.kind not in ("port", "ellipse") and s.box.contains(b, 1.0)]
    return min(cands, key=lambda s: s.box.area) if cands else None


def attach(sc: Scene, p: Tuple[float, float]) -> Optional[Shape]:
    """The shape an end of a line touches: a port first, else the smallest box border."""
    best = None
    for s in sc.shapes:
        if s.kind == "port" and s.box.contains_point(p[0], p[1], TOL):
            if best is None or s.box.area < best.box.area:
                best = s
    if best:
        return best
    for s in sorted(sc.shapes, key=lambda s: s.box.area):
        if s.kind == "ellipse":
            r = s.box.w / 2
            if math.hypot(p[0] - s.box.x - r, p[1] - s.box.y - r) <= r + 6:
                return s
        elif s.kind in ("rect", "rounded", "note", "rhombus") and s.box.on_border(p[0], p[1]):
            return s
    return None


# --------------------------------------------------------------------------------------- #
# draw.io output                                                                          #
# --------------------------------------------------------------------------------------- #


def _abs(s: Optional[Shape]) -> Tuple[float, float]:
    return (s.box.x, s.box.y) if s else (0.0, 0.0)


def _depth(s: Shape) -> int:
    d = 0
    while s.parent:
        d, s = d + 1, s.parent
    return d


def font_style() -> str:
    from urllib.parse import quote
    st = f"fontFamily={FONT},{FONT_FALLBACK};" if FONT_FALLBACK else f"fontFamily={FONT};"
    if FONT_URL:
        st += f"fontSource={quote(FONT_URL, safe='')};"
    return st


def to_drawio(sc: Scene, name: str) -> ET.Element:
    build(sc)
    mxfile = ET.Element("mxfile", host="syside2drawio")
    diagram = ET.SubElement(mxfile, "diagram", name=name, id="d1")
    model = ET.SubElement(diagram, "mxGraphModel", dx="0", dy="0", grid="0", gridSize="10", guides="1",
                          tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1",
                          pageWidth=str(int(sc.width or 1169)), pageHeight=str(int(sc.height or 827)),
                          math="0", shadow="0")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    n = 1

    def new_id():
        nonlocal n
        n += 1
        return f"c{n}"

    def geom(cell, x, y, w, h):
        ET.SubElement(cell, "mxGeometry", x=f"{x:.2f}", y=f"{y:.2f}", width=f"{w:.2f}", height=f"{h:.2f}",
                      **{"as": "geometry"})

    # vertices, parents first
    for s in sorted(sc.shapes, key=lambda s: (_depth(s), s.order)):
        s.id = new_id()
        fill = s.fill or "none"
        stroke = s.stroke or "none"
        base = f"fillColor={fill};strokeColor={stroke};strokeWidth=0.5;html=1;"
        if s.kind == "rounded":
            style = "rounded=1;arcSize=6;absoluteArcSize=1;" + base
        elif s.kind == "note":
            style = "shape=note;size=12;" + base
        elif s.kind == "ellipse":
            style = "ellipse;" + base
        elif s.kind == "rhombus":
            style = "rhombus;" + base
        elif s.kind == "port":
            style = base + "fontSize=8;fontColor=#9A9A9A;spacing=0;" + font_style()
        else:
            style = base
        if s.children:
            style += "container=1;collapsible=0;recursiveResize=0;"
        style += "verticalAlign=middle;align=center;"
        cell = ET.SubElement(root, "mxCell", id=s.id, value=s.label, style=style, vertex="1",
                             parent=s.parent.id if s.parent else "1")
        px, py = _abs(s.parent)
        geom(cell, s.box.x - px, s.box.y - py, s.box.w, s.box.h)

    # texts: free vertices inside their container
    for t in sorted(sc.texts, key=lambda t: t.order):
        w = max(len(t.plain) * t.size * CHAR_W, 4) + 2
        h = t.size * 1.35
        x = t.x - (w / 2 if t.anchor == "middle" else w if t.anchor == "end" else 0)
        y = t.y - t.size * 1.05
        own = owner_of(sc, x if t.anchor == "start" else t.x, y + h / 2)
        align = {"middle": "center", "end": "right"}.get(t.anchor, "left")
        style = (f"text;html=1;{font_style()}fontSize={t.size:g};align={align};verticalAlign=top;"
                 "spacing=0;spacingTop=0;whiteSpace=nowrap;overflow=visible;fillColor=none;strokeColor=none;"
                 "resizable=0;fontColor=#1A1A1A;")
        cell = ET.SubElement(root, "mxCell", id=new_id(), value=t.html, style=style, vertex="1",
                             parent=own.id if own else "1")
        px, py = _abs(own)
        geom(cell, x - px, y - py, w, h)

    # lines: compartment rules stay inside their box; connectors are attached to their ends
    for ln in sorted(sc.lines, key=lambda l: l.order):
        if ln.stroke.upper() != EDGE_STROKE:
            b = bbox(ln.pts)
            own = owner_of(sc, b.x, b.y, b.w, b.h)
            px, py = _abs(own)
            style = f"endArrow=none;html=1;strokeColor={ln.stroke};strokeWidth=0.5;"
            cell = ET.SubElement(root, "mxCell", id=new_id(), value="", style=style, edge="1",
                                 parent=own.id if own else "1")
            g = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
            ET.SubElement(g, "mxPoint", x=f"{ln.pts[0][0] - px:.2f}", y=f"{ln.pts[0][1] - py:.2f}",
                          **{"as": "sourcePoint"})
            ET.SubElement(g, "mxPoint", x=f"{ln.pts[-1][0] - px:.2f}", y=f"{ln.pts[-1][1] - py:.2f}",
                          **{"as": "targetPoint"})
            continue
        src, tgt = attach(sc, ln.pts[0]), attach(sc, ln.pts[-1])
        style = (f"edgeStyle=none;html=1;rounded=0;strokeColor={ln.stroke};strokeWidth=0.5;"
                 f"endArrow={'open' if ln.end_arrow else 'none'};startArrow={'open' if ln.start_arrow else 'none'};"
                 "endSize=6;startSize=6;")
        if ln.dashed:
            style += f"dashed=1;dashPattern={ln.dashed.replace(',', ' ')};"
        for name_, s, p in (("exit", src, ln.pts[0]), ("entry", tgt, ln.pts[-1])):
            if s is not None:
                fx = (p[0] - s.box.x) / s.box.w if s.box.w else 0.5
                fy = (p[1] - s.box.y) / s.box.h if s.box.h else 0.5
                style += f"{name_}X={min(max(fx, 0), 1):.4f};{name_}Y={min(max(fy, 0), 1):.4f};{name_}Perimeter=0;"
        attrs = {"id": new_id(), "value": "", "style": style, "edge": "1", "parent": "1"}
        if src is not None:
            attrs["source"] = src.id
        if tgt is not None:
            attrs["target"] = tgt.id
        cell = ET.SubElement(root, "mxCell", **attrs)
        g = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
        if src is None:
            ET.SubElement(g, "mxPoint", x=f"{ln.pts[0][0]:.2f}", y=f"{ln.pts[0][1]:.2f}", **{"as": "sourcePoint"})
        if tgt is None:
            ET.SubElement(g, "mxPoint", x=f"{ln.pts[-1][0]:.2f}", y=f"{ln.pts[-1][1]:.2f}", **{"as": "targetPoint"})
        if len(ln.pts) > 2:
            arr = ET.SubElement(g, "Array", **{"as": "points"})
            for x, y in ln.pts[1:-1]:
                ET.SubElement(arr, "mxPoint", x=f"{x:.2f}", y=f"{y:.2f}")
    return mxfile


def convert(svg: Path, out: Path) -> Path:
    sc = read_svg(svg)
    name = re.sub(r"^diagram-", "", svg.stem)
    tree = ET.ElementTree(to_drawio(sc, name))
    ET.indent(tree, space="  ")
    out.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    return out


# --------------------------------------------------------------------------------------- #
# Command line                                                                            #
# --------------------------------------------------------------------------------------- #


def syside_cmd() -> List[str]:
    exe = os.environ.get("SYSIDE") or shutil.which("syside")
    if not exe:
        sys.exit("syside2drawio: syside not found (put it on the PATH or set SYSIDE)")
    return [exe]


def strip_opts(args: List[str], names) -> List[str]:
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a in names:
            skip = True
            continue
        if any(a.startswith(n + "=") for n in names if n.startswith("--")):
            continue
        out.append(a)
    return out


def run_viz(kind: str, rest: List[str], out: str) -> int:
    rest = strip_opts(rest, ("-f", "--format", "-o", "--output"))
    with tempfile.TemporaryDirectory(prefix="syside2drawio-") as tmp:
        target = tmp if kind == "view" else os.path.join(tmp, Path(out).stem + ".svg")
        cmd = syside_cmd() + ["viz", kind] + rest + ["-f", "svg", "-o", target]
        res = subprocess.run(cmd)
        svgs = sorted(Path(tmp).glob("*.svg"))
        if not svgs:
            print("syside2drawio: syside viz wrote no SVG", file=sys.stderr)
            return res.returncode or 1
        for svg in svgs:
            dest = Path(out) / (svg.stem + ".drawio") if kind == "view" else Path(out)
            print(f"Wrote {convert(svg, dest)}")
        return res.returncode


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    global FONT, FONT_URL, CHAR_W
    fp = argparse.ArgumentParser(add_help=False)
    fp.add_argument("--font")
    fp.add_argument("--font-url")
    fp.add_argument("--char-width", type=float)
    fo, argv = fp.parse_known_args(argv)
    if fo.font is not None:
        FONT = fo.font
        if fo.font_url is None:
            FONT_URL = ""                        # a font given by name: local unless a URL is given
    if fo.font_url is not None:
        FONT_URL = fo.font_url
    if fo.char_width:
        CHAR_W = fo.char_width
    if not argv:
        print(__doc__)
        return 0
    kind, rest = argv[0], argv[1:]
    if kind == "convert":
        p = argparse.ArgumentParser(prog="syside2drawio.py convert")
        p.add_argument("svg", nargs="+", type=Path)
        p.add_argument("--out", type=Path, help="output folder (default: next to each SVG)")
        a = p.parse_args(rest)
        for svg in a.svg:
            dest = (a.out / (svg.stem + ".drawio")) if a.out else svg.with_suffix(".drawio")
            print(f"Wrote {convert(svg, dest)}")
        return 0
    if kind in ("view", "element"):
        out = "output" if kind == "view" else None
        for i, a in enumerate(rest):
            if a in ("-o", "--output") and i + 1 < len(rest):
                out = rest[i + 1]
            elif a.startswith("--output="):
                out = a.split("=", 1)[1]
        if out is None:
            sys.exit("syside2drawio element: give the output file with -o FILE.drawio")
        return run_viz(kind, rest, out)
    sys.exit(f"syside2drawio: unknown command {kind!r} (view, element or convert)")


if __name__ == "__main__":
    sys.exit(main())

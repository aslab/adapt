#!/usr/bin/env python3
"""Convert PlantUML SVG renders into editable draw.io diagrams.

Written for the model views (model/*/views): every view is drawn in PlantUML and rendered
to SVG; this script turns each SVG into a .drawio file with native draw.io shapes, so the
diagrams can be edited and restyled in draw.io (desktop or diagrams.net).

How the SVG is mapped:

  * Elements that PlantUML names in the SVG (classes, components, rectangles, states,
    use cases, actors, notes: <g id="elem_X">) become one draw.io vertex each, with their
    text as an HTML label; class compartments are kept as horizontal rules.
  * Packages and composite rectangles (<g id="cluster_X">) become containers drawn
    behind (folder shapes for packages, swimlanes for composite states).
  * Links (<g id="link_A_B">) become connectors attached to their source and target, so
    they follow the shapes when moved; the route, arrowheads, dashes and label are kept.
  * PlantUML 1.2026 names these groups by class and generated id (<g class="entity"
    id="ent0005">, <g class="link" data-entity-1=...>); group_id() maps them to the forms
    above, so SVGs from either version convert the same way.
  * Activity and sequence diagrams carry no element names: their boxes, decisions,
    start and stop nodes become vertices, their lines become connectors, attached to a
    box where an end lies on its border, and free text stays as text.

Usage:
  python3 tools/puml2drawio.py model/*/views/*.svg      # writes X.drawio next to X.svg
  python3 tools/puml2drawio.py --out DIR file.svg ...

Standard library only.
"""
from __future__ import annotations

import argparse
import html
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

SVG = "{http://www.w3.org/2000/svg}"

# --------------------------------------------------------------------------------------- #
# SVG primitives                                                                          #
# --------------------------------------------------------------------------------------- #


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def x2(self):
        return self.x + self.w

    @property
    def y2(self):
        return self.y + self.h

    @property
    def area(self):
        return self.w * self.h

    def contains(self, o: "Box", tol=1.0) -> bool:
        return (o.x >= self.x - tol and o.y >= self.y - tol and o.x2 <= self.x2 + tol
                and o.y2 <= self.y2 + tol)

    def on_border(self, px, py, tol=3.0) -> bool:
        inside = self.x - tol <= px <= self.x2 + tol and self.y - tol <= py <= self.y2 + tol
        if not inside:
            return False
        return min(abs(px - self.x), abs(px - self.x2), abs(py - self.y), abs(py - self.y2)) <= tol

    @staticmethod
    def of_points(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return Box(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def union(self, o: "Box") -> "Box":
        x, y = min(self.x, o.x), min(self.y, o.y)
        return Box(x, y, max(self.x2, o.x2) - x, max(self.y2, o.y2) - y)


@dataclass
class Prim:
    kind: str                 # rect, ellipse, polygon, path, line, text
    gid: str | None           # id of the enclosing named group
    attrs: dict
    box: Box | None = None
    points: list = field(default_factory=list)   # vertices / route points
    closed: bool = False
    text: str = ""


def style_of(attrs) -> dict:
    out = {}
    for part in attrs.get("style", "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


TOKEN = re.compile(r"[MLCQAZHVmlcqazhv]|-?\d*\.?\d+(?:e-?\d+)?")


def parse_path(d: str):
    """Return (all points for the bounding box, segment end points, closed)."""
    toks = TOKEN.findall(d)
    i, cmd = 0, None
    allpts, ends = [], []
    cur = (0.0, 0.0)
    closed = False

    def take(n):
        nonlocal i
        vals = [float(t) for t in toks[i:i + n]]
        i += n
        return vals

    while i < len(toks):
        t = toks[i]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in "Zz":
                closed = True
                continue
        if cmd in ("M", "L"):
            x, y = take(2)
            cur = (x, y)
            allpts.append(cur)
            ends.append(cur)
        elif cmd == "C":
            x1, y1, x2, y2, x, y = take(6)
            allpts += [(x1, y1), (x2, y2), (x, y)]
            cur = (x, y)
            ends.append(cur)
        elif cmd == "Q":
            x1, y1, x, y = take(4)
            allpts += [(x1, y1), (x, y)]
            cur = (x, y)
            ends.append(cur)
        elif cmd == "A":
            _, _, _, _, _, x, y = take(7)
            cur = (x, y)
            allpts.append(cur)
            ends.append(cur)
        elif cmd == "H":
            (x,) = take(1)
            cur = (x, cur[1])
            allpts.append(cur)
            ends.append(cur)
        elif cmd == "V":
            (y,) = take(1)
            cur = (cur[0], y)
            allpts.append(cur)
            ends.append(cur)
        else:  # relative or unknown commands are not produced by PlantUML; skip a token
            i += 1
    if ends and len(ends) > 2 and math.dist(ends[0], ends[-1]) < 0.5:
        closed = True
    return allpts, ends, closed


def group_id(node) -> str:
    """Name a <g> group the way PlantUML up to 1.2025 did: elem_X, cluster_X, link_A_B.

    PlantUML 1.2026 marks groups with a class and a generated id instead
    (<g class="entity" id="ent0005">, <g class="link" id="lnk11" data-entity-1=...
    data-entity-2=...>). Both forms are mapped to the old names, keyed by the entity
    id; a link keeps its own id after '#', so two links between one pair stay apart.
    """
    gid, cls = node.get("id"), node.get("class", "")
    if cls == "message" or cls.startswith("participant"):
        return None      # sequence diagrams: drawn as free shapes, as before 1.2026
    if cls == "link" and node.get("data-entity-1") and node.get("data-entity-2"):
        return f"link_{node.get('data-entity-1')}_{node.get('data-entity-2')}#{gid}"
    if cls == "cluster":
        return f"cluster_{gid}"
    if cls in ("entity", "start_entity", "end_entity"):
        return f"elem_{gid}"
    return gid


def read_svg(path: Path):
    root = ET.parse(path).getroot()
    width = num(root.get("width", "0").replace("px", ""))
    height = num(root.get("height", "0").replace("px", ""))
    prims: list[Prim] = []

    def walk(node, gid):
        tag = node.tag.replace(SVG, "")
        if tag == "g" and node.get("id"):
            gid = group_id(node)
        a = dict(node.attrib)
        if tag == "rect" and a.get("fill-opacity") == "0" and "stroke" not in a.get("style", ""):
            pass         # invisible hit area around a lifeline (PlantUML 1.2026)
        elif tag == "rect":
            prims.append(Prim("rect", gid, a, Box(num(a.get("x")), num(a.get("y")),
                                                  num(a.get("width")), num(a.get("height")))))
        elif tag == "ellipse":
            cx, cy, rx, ry = (num(a.get(k)) for k in ("cx", "cy", "rx", "ry"))
            prims.append(Prim("ellipse", gid, a, Box(cx - rx, cy - ry, 2 * rx, 2 * ry)))
        elif tag == "polygon":
            vals = [float(v) for v in re.findall(r"-?\d*\.?\d+", a.get("points", ""))]
            pts = list(zip(vals[0::2], vals[1::2]))
            if pts:
                prims.append(Prim("polygon", gid, a, Box.of_points(pts), pts, True))
        elif tag == "path":
            allpts, ends, closed = parse_path(a.get("d", ""))
            if allpts:
                prims.append(Prim("path", gid, a, Box.of_points(allpts), ends, closed))
        elif tag == "line":
            p1 = (num(a.get("x1")), num(a.get("y1")))
            p2 = (num(a.get("x2")), num(a.get("y2")))
            prims.append(Prim("line", gid, a, Box.of_points([p1, p2]), [p1, p2]))
        elif tag == "text":
            size = num(a.get("font-size"), 12)
            x, y = num(a.get("x")), num(a.get("y"))
            w = num(a.get("textLength"), size * 0.55 * len(node.text or ""))
            prims.append(Prim("text", gid, a, Box(x, y - size * 0.82, w, size), text=node.text or ""))
        for child in node:
            walk(child, gid)

    walk(root, None)
    return width, height, prims


# --------------------------------------------------------------------------------------- #
# draw.io model                                                                           #
# --------------------------------------------------------------------------------------- #

def fill_of(p: Prim) -> str:
    f = p.attrs.get("fill") or style_of(p.attrs).get("fill") or "none"
    return "none" if f.lower() in ("none", "transparent") else f


def stroke_of(p: Prim):
    st = style_of(p.attrs)
    return st.get("stroke", p.attrs.get("stroke", "#333333")), num(st.get("stroke-width"), 1.0), \
        "stroke-dasharray" in st or "stroke-dasharray" in p.attrs


def is_arrowhead(p: Prim) -> bool:
    return p.kind == "polygon" and max(p.box.w, p.box.h) <= 15


def is_box(p: Prim) -> bool:
    if p.kind in ("rect", "ellipse"):
        return True
    if p.kind == "polygon":
        return not is_arrowhead(p)
    if p.kind == "path":
        return p.closed and fill_of(p) != "none"
    return False


def text_html(t: Prim) -> str:
    s = html.escape(t.text).replace("  ", "&nbsp; ")
    if t.attrs.get("font-weight") == "bold":
        s = f"<b>{s}</b>"
    if t.attrs.get("font-style") == "italic":
        s = f"<i>{s}</i>"
    size = num(t.attrs.get("font-size"), 12)
    if abs(size - 12) > 0.5:
        s = f'<font style="font-size:{size:g}px">{s}</font>'
    color = t.attrs.get("fill", "#000000")
    if color.upper() not in ("#000000", "#000"):
        s = f'<font color="{color}">{s}</font>'
    return s


def label_html(texts, box: Box, separators=()) -> tuple[str, float]:
    """HTML label of the texts inside a box; returns (html, top spacing)."""
    if not texts:
        return "", 0.0
    texts = sorted(texts, key=lambda t: (round(t.box.y, 1), t.box.x))
    cuts = sorted(separators)
    sections: list[list[Prim]] = [[] for _ in range(len(cuts) + 1)]
    for t in texts:
        k = sum(1 for c in cuts if t.box.y + t.box.h / 2 > c)
        sections[k].append(t)
    parts = []
    cx = box.x + box.w / 2
    for k, sec in enumerate(sections):
        if not sec:
            continue
        if k > 0 and any(sections[:k]):
            parts.append('<hr style="margin:2px 0;border:none;border-top:1px solid #333333;">')
        # group texts on the same baseline (PlantUML splits styled runs)
        lines, cur, cur_y = [], [], None
        for t in sec:
            if cur and abs(t.box.y - cur_y) > 2:
                lines.append(cur)
                cur = []
            cur.append(t)
            cur_y = t.box.y
        if cur:
            lines.append(cur)
        centred = all(abs((ln[0].box.x + (ln[-1].box.x2 - ln[0].box.x) / 2) - cx) < 4 for ln in lines)
        align = "center" if centred else "left"
        body = "<br>".join("&nbsp;".join(text_html(t) for t in ln) for ln in lines)
        parts.append(f'<div style="text-align:{align}">{body}</div>')
    top = max(0.0, texts[0].box.y - box.y - 4)
    return "".join(parts), top


class Doc:
    def __init__(self, name, width, height):
        self.name = name
        self.width, self.height = width, height
        self.cells = []   # (sort key, element)
        self.n = 1

    def new_id(self):
        self.n += 1
        return f"c{self.n}"

    def vertex(self, box: Box, value: str, style: str, layer: int = 1) -> str:
        cid = self.new_id()
        c = ET.Element("mxCell", id=cid, value=value, style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", x=f"{box.x:.2f}", y=f"{box.y:.2f}",
                      width=f"{max(box.w, 1):.2f}", height=f"{max(box.h, 1):.2f}",
                      **{"as": "geometry"})
        self.cells.append((layer, len(self.cells), c))
        doc_boxes.setdefault(cid, box)
        return cid

    def edge(self, pts, value, style, source=None, target=None, layer=2, label_at=None) -> str:
        cid = self.new_id()
        for end, key, pt in ((source, "exit", pts[0]), (target, "entry", pts[-1])):
            b = doc_boxes.get(end) if end else None
            if b and b.w > 0 and b.h > 0:
                rx = min(1.0, max(0.0, (pt[0] - b.x) / b.w))
                ry = min(1.0, max(0.0, (pt[1] - b.y) / b.h))
                style += f"{key}X={rx:.4f};{key}Y={ry:.4f};{key}Dx=0;{key}Dy=0;{key}Perimeter=0;"
        attrs = dict(id=cid, value=value, style=style, edge="1", parent="1")
        if source:
            attrs["source"] = source
        if target:
            attrs["target"] = target
        c = ET.Element("mxCell", **attrs)
        g = ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})
        if label_at and value:
            rel, (ox, oy) = label_position(pts, label_at)
            g.set("x", f"{rel:.4f}")
            ET.SubElement(g, "mxPoint", x=f"{ox:.2f}", y=f"{oy:.2f}", **{"as": "offset"})
        ET.SubElement(g, "mxPoint", x=f"{pts[0][0]:.2f}", y=f"{pts[0][1]:.2f}", **{"as": "sourcePoint"})
        ET.SubElement(g, "mxPoint", x=f"{pts[-1][0]:.2f}", y=f"{pts[-1][1]:.2f}", **{"as": "targetPoint"})
        if len(pts) > 2:
            arr = ET.SubElement(g, "Array", **{"as": "points"})
            for x, y in pts[1:-1]:
                ET.SubElement(arr, "mxPoint", x=f"{x:.2f}", y=f"{y:.2f}")
        self.cells.append((layer, len(self.cells), c))
        return cid

    def xml(self) -> ET.Element:
        diagram = ET.Element("diagram", name=self.name, id=re.sub(r"\W", "_", self.name))
        model = ET.SubElement(diagram, "mxGraphModel", dx="0", dy="0", grid="0", gridSize="10",
                              guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1",
                              pageScale="1", pageWidth=f"{int(self.width) + 40}",
                              pageHeight=f"{int(self.height) + 40}", math="0", shadow="0")
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        for _, _, c in sorted(self.cells, key=lambda t: (t[0], t[1])):
            root.append(c)
        return diagram



def label_position(pts, at):
    """draw.io relative label position (-1..1 along the edge) and offset for a point."""
    segs = list(zip(pts, pts[1:]))
    lengths = [math.dist(a, b) for a, b in segs]
    total = sum(lengths) or 1.0
    best = (float("inf"), 0.0, at)
    run = 0.0
    for (a, b), ln in zip(segs, lengths):
        if ln == 0:
            continue
        t = max(0.0, min(1.0, ((at[0] - a[0]) * (b[0] - a[0]) + (at[1] - a[1]) * (b[1] - a[1])) / ln ** 2))
        q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        d = math.dist(q, at)
        if d < best[0]:
            best = (d, run + t * ln, q)
        run += ln
    _, along, q = best
    return 2 * along / total - 1, (at[0] - q[0], at[1] - q[1])


BASE_TEXT = "html=1;whiteSpace=nowrap;fontFamily=Helvetica;fontSize=12;"


def shape_style(p: Prim, rounded=None) -> str:
    fill = fill_of(p)
    stroke, width, dashed = stroke_of(p)
    s = f"fillColor={fill};strokeColor={stroke};strokeWidth={width:g};"
    if dashed:
        s += "dashed=1;"
    if rounded is None:
        rounded = p.kind == "rect" and num(p.attrs.get("rx")) > 0
    s += "rounded=1;arcSize=6;absoluteArcSize=1;" if rounded else "rounded=0;"
    return s


def arrow_style(head: Prim | None, at_end: bool, tip) -> str:
    """draw.io arrow style for an arrowhead polygon."""
    key = "endArrow" if at_end else "startArrow"
    fill_key = "endFill" if at_end else "startFill"
    size_key = "endSize" if at_end else "startSize"
    if head is None:
        return f"{key}=none;"
    pts = []
    for p in head.points:
        if not pts or math.dist(p, pts[-1]) > 0.3:
            pts.append(p)
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 0.3:
        pts.pop()
    filled = fill_of(head) not in ("none", "#FFFFFF", "#ffffff")
    if len(pts) == 3:
        return f"{key}=block;{fill_key}={int(filled)};{size_key}=12;"
    if len(pts) == 4:
        # a rhombus has diagonals with a common midpoint; an arrow with a notch does not
        m02 = ((pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2)
        m13 = ((pts[1][0] + pts[3][0]) / 2, (pts[1][1] + pts[3][1]) / 2)
        if math.dist(m02, m13) < 1.0:
            return f"{key}=diamondThin;{fill_key}={int(filled)};{size_key}=12;"
        return f"{key}=block;{fill_key}=1;{size_key}=7;"
    return f"{key}=open;{fill_key}=0;"


def attach_heads(route, heads):
    """Pick the arrowheads at the start and at the end of a route."""
    start = end = None
    for h in heads:
        c = (h.box.x + h.box.w / 2, h.box.y + h.box.h / 2)
        if math.dist(c, route[-1]) <= math.dist(c, route[0]):
            end = h
        else:
            start = h
    return start, end


def edge_style(line: Prim, start_head, end_head, route) -> str:
    stroke, width, dashed = stroke_of(line)
    s = (f"{BASE_TEXT}rounded=0;endArrow=none;labelBackgroundColor=#FFFFFF;"
         f"strokeColor={stroke};strokeWidth={width:g};")
    if dashed:
        s += "dashed=1;"
    s += arrow_style(end_head, True, route[-1])
    s += arrow_style(start_head, False, route[0])
    if any(p.kind == "path" and "C" in p.attrs.get("d", "") for p in [line]):
        s += "curved=1;"
    return s


# --------------------------------------------------------------------------------------- #
# Conversion                                                                              #
# --------------------------------------------------------------------------------------- #

def note_like(p: Prim) -> bool:
    return fill_of(p).upper() in ("#FEFFDD", "#FBFB77", "#FFFFCC", "#FFFFE0") or \
        fill_of(p).upper().startswith("#FEFF")


def element_cell(doc: Doc, prims: list[Prim]) -> str | None:
    shapes = [p for p in prims if p.kind in ("rect", "ellipse", "polygon", "path") and not is_arrowhead(p)]
    texts = [p for p in prims if p.kind == "text"]
    if not shapes:
        if texts:
            box = texts[0].box
            for t in texts[1:]:
                box = box.union(t.box)
            html_, _ = label_html(texts, box)
            return doc.vertex(box, html_, BASE_TEXT + "text;strokeColor=none;fillColor=none;align=left;")
        return None
    ellipses = [p for p in shapes if p.kind == "ellipse"]
    rects = [p for p in shapes if p.kind == "rect"]
    paths = [p for p in shapes if p.kind == "path"]
    polys = [p for p in shapes if p.kind == "polygon"]

    # actor: head ellipse and a stroked body path, no rectangle
    if ellipses and paths and not rects and all(fill_of(p) == "none" for p in paths):
        box = ellipses[0].box
        for p in paths:
            box = box.union(p.box)
        value = "<br>".join(html.escape(t.text) for t in sorted(texts, key=lambda t: t.box.y))
        return doc.vertex(box, value, BASE_TEXT + "shape=umlActor;verticalLabelPosition=bottom;"
                          "verticalAlign=top;outlineConnect=0;" + shape_style(ellipses[0], False))
    main = max(shapes, key=lambda p: p.box.area)
    seps = [p.box.y for p in prims if p.kind == "line" and abs(p.points[0][1] - p.points[1][1]) < 0.5
            and p.box.w > main.box.w * 0.5]
    html_, top = label_html(texts, main.box, seps)
    if main.kind == "ellipse":
        if len(ellipses) >= 2 and not texts:
            return doc.vertex(main.box, "", "ellipse;shape=endState;html=1;fillColor=#222222;strokeColor=#222222;")
        style = "ellipse;" + BASE_TEXT + shape_style(main, False)
        if not texts:
            return doc.vertex(main.box, "", style)
        return doc.vertex(main.box, html_, style + "verticalAlign=middle;")
    if main.kind == "polygon":
        shape = "rhombus;" if len(main.points) <= 5 else "shape=hexagon;perimeter=hexagonPerimeter2;size=0.08;"
        return doc.vertex(main.box, html_, shape + BASE_TEXT + shape_style(main, False))
    if main.kind == "path":
        if note_like(main):
            body = main.box
            if texts:
                tb = texts[0].box
                for t in texts[1:]:
                    tb = tb.union(t.box)
                x1, y1 = max(body.x, tb.x - 12), max(body.y, tb.y - 10)
                x2, y2 = min(body.x2, tb.x2 + 22), min(body.y2, tb.y2 + 14)
                body = Box(x1, y1, x2 - x1, y2 - y1)
            html_, top = label_html(texts, body, seps)
            cid = doc.vertex(body, html_, "shape=note;size=10;" + BASE_TEXT + shape_style(main, False)
                             + f"align=left;verticalAlign=top;spacingLeft=4;spacingTop={top:.0f};")
            doc_boxes[cid] = body
            apex = max(main.points, key=lambda q: _dist_box(q, body))
            if _dist_box(apex, body) > 4:
                cx = min(max(apex[0], body.x), body.x2)
                cy = min(max(apex[1], body.y), body.y2)
                doc.edge([(cx, cy), apex], "", "html=1;endArrow=none;dashed=1;strokeColor=#333333;"
                         "strokeWidth=0.5;", cid, None)
            return cid
        return doc.vertex(main.box, html_, BASE_TEXT + shape_style(main, True)
                          + f"verticalAlign=top;spacingTop={top:.0f};")
    # rectangles: classes, components, states, legends; grow to fit draw.io line heights
    box = main.box
    if texts:
        lines = len({round(t.box.y) for t in texts})
        need = top + lines * 14.6 + 4 * (1 + len(seps)) + 4
        if need > box.h:
            box = Box(box.x, box.y, box.w, need)
    return doc.vertex(box, html_, BASE_TEXT + shape_style(main)
                      + f"verticalAlign=top;spacingTop={top:.0f};spacingLeft=4;spacingRight=4;")


def cluster_cell(doc: Doc, prims: list[Prim]) -> str | None:
    shapes = [p for p in prims if p.kind in ("rect", "path") and is_box(p) or p.kind == "rect"]
    if not shapes:
        return None
    main = max(shapes, key=lambda p: p.box.area)
    texts = [p for p in prims if p.kind == "text"]
    lines = [p for p in prims if p.kind == "line" and abs(p.points[0][1] - p.points[1][1]) < 0.5]
    value = "<br>".join(text_html(t) for t in sorted(texts, key=lambda t: (t.box.y, t.box.x)))
    base = BASE_TEXT + shape_style(main, True) + "container=0;"
    if main.kind == "path" and lines:      # package: folder with a tab
        tab = lines[0]
        return doc.vertex(main.box, value, base + "shape=folder;tabPosition=left;align=left;"
                          f"verticalAlign=top;spacingLeft=4;tabWidth={tab.box.w:.0f};"
                          f"tabHeight={tab.box.y - main.box.y:.0f};", layer=0)
    if lines:                               # composite state: swimlane header
        head = lines[0].box.y - main.box.y
        return doc.vertex(main.box, value, base + f"swimlane;startSize={head:.0f};"
                          f"swimlaneFillColor={fill_of(main)};", layer=0)
    centred = texts and abs(texts[0].box.x + texts[0].box.w / 2 - (main.box.x + main.box.w / 2)) < 6
    return doc.vertex(main.box, value, base + f"align={'center' if centred else 'left'};"
                      "verticalAlign=top;spacingLeft=4;", layer=0)


def resolve_link(gid: str, names: set[str]):
    rest = gid[len("link_"):].split("#", 1)[0]
    parts = rest.split("_")
    for k in range(1, len(parts)):
        a, b = "_".join(parts[:k]), "_".join(parts[k:])
        if a in names and b in names:
            return a, b
    return None, None


def link_cells(doc: Doc, gid, prims, cell_of, names):
    src, dst = resolve_link(gid, names)
    routes = [p for p in prims if p.kind in ("path", "line")]
    heads = [p for p in prims if p.kind == "polygon"]      # every polygon of a link is a head
    texts = [p for p in prims if p.kind == "text"]
    if not routes:
        return
    route_prim = max(routes, key=lambda p: len(p.points))
    route = route_prim.points
    start_head, end_head = attach_heads(route, heads)
    value = "<br>".join(html.escape(t.text) for t in sorted(texts, key=lambda t: (t.box.y, t.box.x)))
    style = edge_style(route_prim, start_head, end_head, route)
    # the path goes from source to target unless PlantUML drew it backwards
    s_id, t_id = cell_of.get(src), cell_of.get(dst)
    if s_id and t_id and src in cell_of and dst in cell_of:
        sb, tb = doc_boxes[s_id], doc_boxes[t_id]
        if _dist_box(route[0], tb) + _dist_box(route[-1], sb) < _dist_box(route[0], sb) + _dist_box(route[-1], tb):
            s_id, t_id = t_id, s_id
    label_at = None
    if texts:
        lb = texts[0].box
        for t in texts[1:]:
            lb = lb.union(t.box)
        label_at = (lb.x + lb.w / 2, lb.y + lb.h / 2)
    doc.edge(route, value, style, s_id, t_id, label_at=label_at)


def _dist_box(p, b: Box) -> float:
    dx = max(b.x - p[0], 0, p[0] - b.x2)
    dy = max(b.y - p[1], 0, p[1] - b.y2)
    return math.hypot(dx, dy)


doc_boxes: dict[str, Box] = {}


def chain_lines(lines: list[Prim]) -> list[tuple[Prim, list]]:
    """Join line segments that meet end to end into polylines."""
    segs = [[tuple(map(lambda v: round(v, 1), p)) for p in ln.points] for ln in lines]
    used = [False] * len(segs)
    ends: dict = {}
    for i, s in enumerate(segs):
        for pt in (s[0], s[-1]):
            ends.setdefault(pt, []).append(i)
    chains = []
    for i in range(len(segs)):
        if used[i]:
            continue
        used[i] = True
        chain = list(segs[i])
        for direction in (1, 0):
            while True:
                tip = chain[-1] if direction else chain[0]
                nxt = [j for j in ends.get(tip, []) if not used[j]]
                if len(ends.get(tip, [])) != 2 or not nxt:
                    break
                j = nxt[0]
                used[j] = True
                s = segs[j] if segs[j][0] == tip else list(reversed(segs[j]))
                if direction:
                    chain += s[1:]
                else:
                    chain = list(reversed(s))[:-1] + chain
        chains.append((lines[i], chain))
    return chains


def convert(svg: Path, name: str) -> ET.Element:
    width, height, prims = read_svg(svg)
    doc = Doc(name, width, height)
    doc_boxes.clear()
    groups: dict[str, list[Prim]] = {}
    free: list[Prim] = []
    for p in prims:
        if p.gid:
            groups.setdefault(p.gid, []).append(p)
        else:
            free.append(p)

    cell_of: dict[str, str] = {}
    names = set()
    for gid in groups:
        if gid.startswith("link_"):
            continue
        names.add(gid[len("cluster_"):] if gid.startswith("cluster_") else
                  gid[len("elem_"):] if gid.startswith("elem_") else gid)
    for gid, ps in groups.items():
        if gid.startswith("link_"):
            continue
        if gid.startswith("cluster_"):
            cid = cluster_cell(doc, ps)
            key = gid[len("cluster_"):]
        else:
            cid = element_cell(doc, ps)
            key = gid[len("elem_"):] if gid.startswith("elem_") else gid
        if cid:
            cell_of[key] = cid
    for gid, ps in groups.items():
        if gid.startswith("link_"):
            link_cells(doc, gid, ps, cell_of, names)

    # unnamed drawing: activity and sequence diagrams, titles, legends
    boxes = [p for p in free if is_box(p)]
    texts = [p for p in free if p.kind == "text"]
    owner: dict[int, list[Prim]] = {}
    loose = []
    for t in texts:
        holders = [b for b in boxes if b.box.contains(t.box, tol=2)]
        if holders:
            b = min(holders, key=lambda b: b.box.area)
            owner.setdefault(id(b), []).append(t)
        else:
            loose.append(t)
    box_cells = []
    for b in sorted(boxes, key=lambda b: -b.box.area):
        ts = owner.get(id(b), [])
        if b.kind == "rect" and fill_of(b) not in ("none",) and b.box.h <= 8 and not ts:
            cid = doc.vertex(b.box, "", shape_style(b) + "html=1;")          # fork and join bars
        else:
            cid = element_cell(doc, [b] + ts)
        box_cells.append((b, cid))
        doc_boxes[cid] = b.box
    routes = [p for p in free if p.kind == "line" or (p.kind == "path" and not is_box(p))]
    heads = [p for p in free if is_arrowhead(p)]
    plain_lines = [p for p in routes if p.kind == "line"]
    polylines = chain_lines(plain_lines) + [(p, p.points) for p in routes if p.kind == "path"]
    for prim, route in polylines:
        if len(route) < 2:
            continue
        near = [h for h in heads if min(_dist_box(route[0], h.box), _dist_box(route[-1], h.box)) < 1.5]
        start_head, end_head = attach_heads(route, near)
        style = edge_style(prim, start_head, end_head, route)

        def attached(pt, other):
            cands = [(b, c) for b, c in box_cells if b.box.on_border(*pt) and not b.box.contains(
                Box(other[0], other[1], 0, 0), tol=0) and b.box.area > 50]
            return min(cands, key=lambda bc: bc[0].box.area)[1] if cands else None
        src = attached(route[0], route[-1])
        dst = attached(route[-1], route[0])
        doc.edge(route, "", style, src, dst, layer=0.5)
    for t in loose:
        doc.vertex(Box(t.box.x - 2, t.box.y - 1, t.box.w + 6, t.box.h + 3), text_html(t),
                   BASE_TEXT + "text;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;"
                   "spacing=0;whiteSpace=nowrap;", layer=3)
    return doc.xml()


def write(diagrams, out: Path):
    mxfile = ET.Element("mxfile", host="puml2drawio", type="device")
    for d in diagrams:
        mxfile.append(d)
    ET.indent(mxfile)
    out.write_text(ET.tostring(mxfile, encoding="unicode") + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("svg", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, help="output directory (default: next to each SVG)")
    args = ap.parse_args(argv)
    for svg in args.svg:
        if svg.name.endswith(".syside.svg"):
            continue                # drawn by Syside: converted by tools/syside2drawio.py
        name = svg.stem
        out = (args.out or svg.parent) / f"{name}.drawio"
        write([convert(svg, name)], out)
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

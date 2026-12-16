#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487)
# File    : simulator/scripts/build_world_models.py - meshes and textures of the
#           Valle Gran Rey world, generated from the data in the repository
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Generate the meshes and textures of the models `vgr_port` and `ocean`.

    scripts/build_world_models.py [--force]

Sources, in gazebo/models/vgr_port/data/ (see the README there for licences):
  dem_glo30.npz          Copernicus GLO-30 elevation, decimetres, around the world origin
  osm_features.geojson   OpenStreetMap coastline, breakwater, pier, beaches and buildings

Outputs (not in git; scripts/run_gazebo.sh runs this script when they are missing or older
than their sources):
  vgr_port/meshes/terrain.obj      land surface clipped to the coastline (also its collision)
  vgr_port/meshes/shore.obj        the shore wall from the land edge down to below the seabed
  vgr_port/meshes/breakwater.obj   the rock breakwater, 5 m above the water
  vgr_port/meshes/buildings.obj    building footprints extruded to their height
  vgr_port/materials/textures/terrain.png   colour map of the land
  ocean/meshes/ocean.obj           40 x 40 km sea surface with tiled texture coordinates
  ocean/materials/textures/ocean_normal.png tileable wave normal map

World frame: ENU, x east, y north, metres, origin at the <spherical_coordinates> of
valle_gran_rey.sdf. The projection is the same local equirectangular one as the missions.

Needs numpy, shapely >= 2.1 and Pillow (all in the airship-sim image).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import linemerge, split, unary_union
from PIL import Image

SIM = Path(__file__).resolve().parent.parent
MODELS = SIM / 'gazebo' / 'models'
PORT = MODELS / 'vgr_port'
OCEAN = MODELS / 'ocean'
DATA = PORT / 'data'

LAT0, LON0 = 28.076978404946438, -17.328357696533203    # world origin (valle_gran_rey.sdf)
R_EARTH = 6378137.0
BBOX = (-3000.0, -3000.0, 3500.0, 4000.0)                 # xmin, ymin, xmax, ymax of the terrain
CELL = 30.0                 # terrain grid, m (the DEM resolution)
LAND_MIN = 2.0              # height of the shore, quays and harbour moles, m
BEACH_MIN = 0.5             # height of beaches at the water line, m
SKIRT_BOTTOM = -12.0        # shore wall goes down to here (the seabed is at -6 m)
BREAKWATER_TOP = 5.0
LEVEL_HEIGHT = 3.2          # m per building level
DEFAULT_LEVELS = 2

SOURCES = [Path(__file__).resolve(), DATA / 'dem_glo30.npz', DATA / 'osm_features.geojson']
OUTPUTS = [PORT / 'meshes' / 'terrain.obj', PORT / 'meshes' / 'shore.obj', PORT / 'meshes' / 'breakwater.obj',
           PORT / 'meshes' / 'buildings.obj', PORT / 'materials' / 'textures' / 'terrain.png',
           OCEAN / 'meshes' / 'ocean.obj', OCEAN / 'materials' / 'textures' / 'ocean_normal.png']


def enu(lon, lat):
    x = math.radians(lon - LON0) * R_EARTH * math.cos(math.radians(LAT0))
    y = math.radians(lat - LAT0) * R_EARTH
    return x, y


# ------------------------------------------------------------------------------- elevation
class Dem:
    """Bilinear interpolation of the GLO-30 crop, in world x, y."""

    def __init__(self, path):
        d = np.load(path)
        self.h = d['height_dm'].astype(np.float64) / 10.0
        self.lat0 = float(d['lat_first_centre'])
        self.lon0 = float(d['lon_first_centre'])
        self.px = float(d['pixel_deg'])

    def __call__(self, x, y):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        lon = LON0 + np.degrees(x / (R_EARTH * math.cos(math.radians(LAT0))))
        lat = LAT0 + np.degrees(y / R_EARTH)
        c = (lon - self.lon0) / self.px
        r = (self.lat0 - lat) / self.px
        c = np.clip(c, 0, self.h.shape[1] - 1.001)
        r = np.clip(r, 0, self.h.shape[0] - 1.001)
        c0 = np.floor(c).astype(int)
        r0 = np.floor(r).astype(int)
        fc = c - c0
        fr = r - r0
        h = self.h
        return ((h[r0, c0] * (1 - fc) + h[r0, c0 + 1] * fc) * (1 - fr)
                + (h[r0 + 1, c0] * (1 - fc) + h[r0 + 1, c0 + 1] * fc) * fr)


# ------------------------------------------------------------------------------- OSM data
def load_osm(path):
    fc = json.load(open(path))
    out = {'coastline': [], 'islet': [], 'breakwater': [], 'pier': [], 'beach': [], 'building': []}
    for f in fc['features']:
        kind = f['properties']['kind']
        g = f['geometry']
        if g['type'] == 'LineString':
            pts = [enu(*c) for c in g['coordinates']]
            if kind == 'coastline' and pts[0] == pts[-1]:
                out['islet'].append(Polygon(pts))
            else:
                out[kind].append((LineString(pts), f['properties']))
        else:
            out[kind].append((Polygon([enu(*c) for c in g['coordinates'][0]]).buffer(0),
                              f['properties']))
    return out


def land_polygon(osm, dem):
    """Land inside BBOX: the bounding box split by the coastline, plus islets and breakwater."""
    frame = box(*BBOX)
    coast = linemerge([ls for ls, _ in osm['coastline']])
    lines = list(coast.geoms) if coast.geom_type == 'MultiLineString' else [coast]
    pieces = [frame]
    for ln in lines:
        ln = ln.intersection(frame.buffer(1.0))
        if ln.is_empty:
            continue
        nxt = []
        for p in pieces:
            nxt.extend(split(p, ln).geoms)
        pieces = nxt
    land = []
    for p in pieces:
        # A piece is land if the DEM is above sea level well inside it
        pts = [p.representative_point()] + [p.buffer(-60).representative_point()
                                           if not p.buffer(-60).is_empty else p.representative_point()]
        if max(float(dem(q.x, q.y)) for q in pts) > 1.0:
            land.append(p)
    land += [i for i in osm['islet'] if i.intersects(frame)]
    land = unary_union(land).intersection(frame)
    return land


# ------------------------------------------------------------------------------- meshes
class Obj:
    def __init__(self):
        self.v, self.vt, self.vn, self.f = [], [], [], []

    def add(self, verts, uvs, normals, tris):
        base = len(self.v)
        self.v.extend(verts)
        self.vt.extend(uvs)
        self.vn.extend(normals)
        self.f.extend([(a + base, b + base, c + base) for a, b, c in tris])

    def write(self, path, comment):
        path.parent.mkdir(parents=True, exist_ok=True)
        mtl = path.with_suffix('.mtl')
        mtl.write_text('# Placeholder: the SDF visual sets the material\nnewmtl default\nKd 0.8 0.8 0.8\n')
        with open(path, 'w') as fh:
            fh.write(f'# {comment}\n# Generated by simulator/scripts/build_world_models.py\n')
            fh.write(f'mtllib {mtl.name}\nusemtl default\n')
            fh.writelines(f'v {x:.3f} {y:.3f} {z:.3f}\n' for x, y, z in self.v)
            fh.writelines(f'vt {u:.5f} {w:.5f}\n' for u, w in self.vt)
            fh.writelines(f'vn {a:.4f} {b:.4f} {c:.4f}\n' for a, b, c in self.vn)
            fh.writelines(f'f {a+1}/{a+1}/{a+1} {b+1}/{b+1}/{b+1} {c+1}/{c+1}/{c+1}\n'
                          for a, b, c in self.f)
        print(f'  {path.relative_to(SIM)}: {len(self.v)} vertices, {len(self.f)} triangles')


def uv_of(x, y):
    xmin, ymin, xmax, ymax = BBOX
    return (x - xmin) / (xmax - xmin), (y - ymin) / (ymax - ymin)


def triangulate(geom):
    """Constrained Delaunay triangles of a (multi)polygon, as a list of 3-point arrays."""
    out = []
    for g in getattr(geom, 'geoms', [geom]):
        if g.geom_type != 'Polygon' or g.area < 1e-3:
            continue
        tris = shapely.constrained_delaunay_triangles(g)
        for t in tris.geoms:
            c = np.asarray(t.exterior.coords)[:3]
            # counter-clockwise seen from above, so normals point up
            if (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[1, 1] - c[0, 1]) * (c[2, 0] - c[0, 0]) < 0:
                c = c[[0, 2, 1]]
            out.append(c)
    return out


def surface_mesh(obj, tris, zfun):
    """Add a height-field surface with smooth normals; vertices shared by position."""
    index, verts = {}, []
    faces = []
    for t in tris:
        ids = []
        for x, y in t:
            k = (round(x, 2), round(y, 2))
            if k not in index:
                index[k] = len(verts)
                verts.append(k)
            ids.append(index[k])
        if len(set(ids)) == 3:
            faces.append(ids)
    xy = np.array(verts)
    z = zfun(xy[:, 0], xy[:, 1])
    p = np.column_stack([xy, z])
    f = np.array(faces)
    n = np.zeros_like(p)
    fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], fn)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    obj.add([tuple(q) for q in p], [uv_of(x, y) for x, y in xy], [tuple(q) for q in n],
            [tuple(q) for q in f])
    return dict(zip(index.keys(), z))


def wall_mesh(obj, geom, ztop, zbottom):
    """Vertical walls along every ring of a (multi)polygon, facing out of the polygon."""
    for g in getattr(geom, 'geoms', [geom]):
        if g.geom_type != 'Polygon':
            continue
        g = orient(g, 1.0)    # exterior CCW, holes CW: outward is to the right of each edge
        for ring in [g.exterior, *g.interiors]:
            c = np.asarray(ring.coords)
            for (x1, y1), (x2, y2) in zip(c[:-1], c[1:]):
                dx, dy = x2 - x1, y2 - y1
                ln = math.hypot(dx, dy)
                if ln < 1e-3:
                    continue
                nrm = (dy / ln, -dx / ln, 0.0)
                t1, t2 = ztop(x1, y1), ztop(x2, y2)
                b1, b2 = zbottom(x1, y1), zbottom(x2, y2)
                verts = [(x1, y1, t1), (x2, y2, t2), (x2, y2, b2), (x1, y1, b1)]
                # winding (a, b, c) with (b - a) x (c - a) along the outward normal
                a, b, cc = np.array(verts[0]), np.array(verts[3]), np.array(verts[2])
                tris = [(0, 3, 2), (0, 2, 1)]
                if np.dot(np.cross(b - a, cc - a), nrm) < 0:
                    tris = [(0, 2, 3), (0, 1, 2)]
                obj.add(verts, [uv_of(x1, y1), uv_of(x2, y2), uv_of(x2, y2), uv_of(x1, y1)],
                        [nrm] * 4, tris)


# ------------------------------------------------------------------------------- textures
def terrain_texture(dem, land, osm, path, size=2048):
    xmin, ymin, xmax, ymax = BBOX
    xs = xmin + (np.arange(size) + 0.5) / size * (xmax - xmin)
    ys = ymax - (np.arange(size) + 0.5) / size * (ymax - ymin)     # image rows go north to south
    X, Y = np.meshgrid(xs, ys)
    h = dem(X.ravel(), Y.ravel()).reshape(X.shape)
    gy, gx = np.gradient(h, (ys[1] - ys[0]), (xs[1] - xs[0]))
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    rng = np.random.default_rng(7)
    from PIL import ImageFilter
    noise = Image.fromarray(np.clip(rng.normal(128, 40, (size // 4, size // 4)), 0, 255).astype(np.uint8))
    noise = noise.resize((size, size), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    noise = (np.asarray(noise, dtype=float) - 128) / 20

    dry = np.array([168, 138, 98])        # dry volcanic slopes
    rock = np.array([105, 92, 82])        # steep cliffs
    green = np.array([96, 122, 62])       # valley floor: palm groves and terraces
    forest = np.array([58, 88, 52])       # high ground
    img = np.empty((size, size, 3))
    img[:] = dry
    t = np.clip((slope - 25) / 20, 0, 1)[..., None]
    img = img * (1 - t) + rock * t
    v = (np.clip((120 - h) / 80, 0, 1) * np.clip((18 - slope) / 10, 0, 1))[..., None]
    img = img * (1 - v) + green * v
    f = np.clip((h - 650) / 200, 0, 1)[..., None]
    img = img * (1 - f) + forest * f
    img *= (1 + 0.08 * noise)[..., None]

    # Beaches and the low built-up and harbour areas, from the vector data
    from PIL import ImageDraw
    mask = Image.new('L', (size, size), 0)
    dr = ImageDraw.Draw(mask)

    def topix(geom):
        c = np.asarray(geom.exterior.coords)
        return [((x - xmin) / (xmax - xmin) * size, (ymax - y) / (ymax - ymin) * size) for x, y in c]

    for g, _ in osm['beach']:
        for p in getattr(g, 'geoms', [g]):
            dr.polygon(topix(p), fill=255)
    sand = np.asarray(mask, dtype=float)[..., None] / 255
    img = img * (1 - sand) + np.array([214, 196, 150]) * sand

    mask = Image.new('L', (size, size), 0)
    dr = ImageDraw.Draw(mask)
    town = unary_union([g.buffer(12) for g, _ in osm['building']])
    for p in getattr(town, 'geoms', [town]):
        dr.polygon(topix(p), fill=255)
    paved = np.asarray(mask, dtype=float)[..., None] / 255 * 0.85
    img = img * (1 - paved) + np.array([150, 146, 140]) * paved
    low = (h < 1.0)[..., None] * 1.0       # harbour moles and quays: the DEM is at sea level
    img = img * (1 - low) + np.array([160, 158, 152]) * low

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)
    print(f'  {path.relative_to(SIM)}: {size} x {size}')


def ocean_normal_map(path, size=512):
    """Tileable normal map: a sum of sines with integer wave numbers, plus fine ripples."""
    rng = np.random.default_rng(3)
    u = np.arange(size) / size
    U, V = np.meshgrid(u, u)
    dx = np.zeros((size, size))
    dy = np.zeros((size, size))
    for _ in range(28):
        kx, ky = rng.integers(-9, 10, 2)
        if kx == 0 and ky == 0:
            continue
        amp = 1.0 / math.hypot(kx, ky) ** 1.2
        ph = rng.uniform(0, 2 * math.pi)
        arg = 2 * math.pi * (kx * U + ky * V) + ph
        dx += amp * kx * np.cos(arg)
        dy += amp * ky * np.cos(arg)
    s = 0.035
    n = np.dstack([-dx * s, -dy * s, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    img = ((n * 0.5 + 0.5) * 255).astype(np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(path)
    print(f'  {path.relative_to(SIM)}: {size} x {size}')


# ------------------------------------------------------------------------------- build
def build():
    dem = Dem(DATA / 'dem_glo30.npz')
    osm = load_osm(DATA / 'osm_features.geojson')
    land = land_polygon(osm, dem)
    print(f'  land: {land.area / 1e6:.2f} km2 in the {BBOX} box')

    beaches = unary_union([g for g, _ in osm['beach']])
    breakwater = unary_union([g for g, _ in osm['breakwater']])
    pier = unary_union([ls.buffer(1.5, cap_style='flat') for ls, _ in osm['pier']])

    def zland(x, y):
        z = np.maximum(dem(x, y), LAND_MIN)
        if not beaches.is_empty:
            on_beach = shapely.contains_xy(beaches.buffer(1.0), x, y)
            z = np.where(on_beach, np.maximum(dem(x, y), BEACH_MIN), z)
        return z

    # Terrain: the land cut into CELL squares, each triangulated with the coastline as edges
    xmin, ymin, xmax, ymax = BBOX
    cells = [box(x, y, x + CELL, y + CELL)
             for x in np.arange(xmin, xmax, CELL) for y in np.arange(ymin, ymax, CELL)]
    parts = shapely.intersection(np.array(cells, dtype=object), land)
    tris = []
    for g in parts:
        if not g.is_empty:
            tris.extend(triangulate(g))
    terrain = Obj()
    surface_mesh(terrain, tris, zland)
    terrain.write(PORT / 'meshes' / 'terrain.obj', 'Valle Gran Rey terrain (Copernicus GLO-30, OSM coastline)')
    shore = Obj()
    wall_mesh(shore, land.intersection(box(*BBOX).buffer(-0.5)),
              lambda x, y: float(zland(np.array([x]), np.array([y]))[0]),
              lambda x, y: SKIRT_BOTTOM)
    shore.write(PORT / 'meshes' / 'shore.obj', 'Valle Gran Rey shore wall (OSM coastline)')

    # Breakwater and pier: flat tops and vertical sides
    bw = Obj()
    top = lambda x, y: np.full(np.shape(x), BREAKWATER_TOP)
    surface_mesh(bw, triangulate(breakwater), top)
    wall_mesh(bw, breakwater, lambda x, y: BREAKWATER_TOP, lambda x, y: SKIRT_BOTTOM)
    if not pier.is_empty:
        surface_mesh(bw, triangulate(pier), lambda x, y: np.full(np.shape(x), 1.5))
        wall_mesh(bw, pier, lambda x, y: 1.5, lambda x, y: SKIRT_BOTTOM)
    bw.write(PORT / 'meshes' / 'breakwater.obj', 'Valle Gran Rey breakwater and pier (OSM)')

    # Buildings: footprints extruded from below the ground to their height
    bld = Obj()
    for g, props in osm['building']:
        if g.is_empty or g.area < 4:
            continue
        g = g.simplify(0.3)
        c = np.asarray(g.exterior.coords)
        ground = zland(c[:, 0], c[:, 1])
        try:
            levels = float(props.get('building:levels', DEFAULT_LEVELS))
        except ValueError:
            levels = DEFAULT_LEVELS
        height = float(props['height']) if str(props.get('height', '')).replace('.', '', 1).isdigit() \
            else levels * LEVEL_HEIGHT
        ztop = float(ground.max()) + height
        zbot = float(ground.min()) - 1.0
        surface_mesh(bld, triangulate(g), lambda x, y, z=ztop: np.full(np.shape(x), z))
        wall_mesh(bld, g, lambda x, y, z=ztop: z, lambda x, y, z=zbot: z)
    bld.write(PORT / 'meshes' / 'buildings.obj', 'Valle Gran Rey buildings (OSM footprints)')

    terrain_texture(dem, land, osm, PORT / 'materials' / 'textures' / 'terrain.png')

    # Ocean: one large quad; texture coordinates repeat every 25 m
    oc = Obj()
    half, tile = 20000.0, 25.0
    q = [(-half, -half, 0.0), (half, -half, 0.0), (half, half, 0.0), (-half, half, 0.0)]
    oc.add(q, [(x / tile, y / tile) for x, y, _ in q], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)])
    oc.write(OCEAN / 'meshes' / 'ocean.obj', 'Sea surface, 40 x 40 km')
    ocean_normal_map(OCEAN / 'materials' / 'textures' / 'ocean_normal.png')


def up_to_date():
    if not all(p.exists() for p in OUTPUTS):
        return False
    newest_src = max(p.stat().st_mtime for p in SOURCES)
    return min(p.stat().st_mtime for p in OUTPUTS) >= newest_src


if __name__ == '__main__':
    if '--force' not in sys.argv and up_to_date():
        print('World models are up to date.')
        sys.exit(0)
    print('Building the meshes and textures of vgr_port and ocean...')
    build()

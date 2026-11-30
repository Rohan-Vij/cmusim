"""Roof geometry for a footprint polygon.

Each roof is described by a height function z(x, y) that is the lower
envelope of a few planes. We split the footprint into the regions where
each plane is active (half-plane clipping), so every roof face is planar.
The web app only needs:
  outer/holes rings (with ridge crossings inserted),
  wall-top z per ring vertex,
  roof faces as 3D rings.

Supported shapes: flat, skillion, gabled, hipped, half-hipped, pyramidal,
dome (+ onion). Aliases: gambrel/round/saltbox -> gabled, mansard -> hipped.
"""
import math

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

ALIASES = {"gambrel": "gabled", "round": "gabled", "saltbox": "gabled",
           "mansard": "hipped", "half-hipped": "hipped", "half_hipped": "hipped",
           "onion": "dome", "cone": "pyramidal"}
SUPPORTED = {"flat", "skillion", "gabled", "hipped", "pyramidal", "dome"}


def normalize_shape(shape):
    if not shape:
        return "flat"
    s = str(shape).strip().lower()
    s = ALIASES.get(s, s)
    return s if s in SUPPORTED else "flat"


def obb_frame(poly):
    """Oriented bounding box: centre, unit long axis u, unit short axis v, half-lengths (a along u, b along v)."""
    rect = poly.minimum_rotated_rectangle
    pts = np.array(rect.exterior.coords)[:4]
    e0, e1 = pts[1] - pts[0], pts[2] - pts[1]
    l0, l1 = np.linalg.norm(e0), np.linalg.norm(e1)
    if l0 >= l1:
        u, a, b = e0 / max(l0, 1e-9), l0 / 2, l1 / 2
    else:
        u, a, b = e1 / max(l1, 1e-9), l1 / 2, l0 / 2
    v = np.array([-u[1], u[0]])
    c = pts.mean(axis=0)
    return c, u, v, a, b


class Plane:
    """z = k0 + kx*x + ky*y"""

    def __init__(self, k0, kx, ky):
        self.k = (k0, kx, ky)

    def __call__(self, x, y):
        return self.k[0] + self.k[1] * np.asarray(x) + self.k[2] * np.asarray(y)


def _rising_plane(origin, inward, eaves, slope):
    """Plane equal to `eaves` along the line through origin, rising `slope` per metre along unit `inward`."""
    ox, oy = origin
    nx, ny = inward
    return Plane(eaves - slope * (nx * ox + ny * oy), slope * nx, slope * ny)


def roof_planes(shape, poly, eaves, roof_h, direction_deg=None, orientation=None):
    """List of planes whose lower envelope is the roof surface (excluding dome)."""
    c, u, v, a, b = obb_frame(poly)
    if shape == "gabled":
        # ridge along the long axis by default; roof:orientation=across swaps it
        ax, half = (v, b) if orientation != "across" else (u, a)
        slope = roof_h / max(half, 0.5)
        return [_rising_plane(c - ax * half, ax, eaves, slope),
                _rising_plane(c + ax * half, -ax, eaves, slope)]
    if shape in ("hipped", "pyramidal"):
        planes = []
        for ax, half in ((v, b), (u, a)):
            h = b if shape == "hipped" else half  # hipped: equal pitch; pyramidal: meet at centre
            slope = roof_h / max(h, 0.5)
            planes += [_rising_plane(c - ax * half, ax, eaves, slope),
                       _rising_plane(c + ax * half, -ax, eaves, slope)]
        return planes
    if shape == "skillion":
        # roof:direction = compass direction the slope faces (downhill). Default: faces along -v.
        if direction_deg is not None:
            t = math.radians(direction_deg)
            down = np.array([math.sin(t), math.cos(t)])
        else:
            down = -v
        coords = np.array(poly.exterior.coords)
        proj = coords @ down
        span = max(proj.max() - proj.min(), 0.5)
        low_pt = coords[np.argmax(proj)]
        return [_rising_plane(low_pt, -down, eaves, roof_h / span)]
    return []


def roof_z(shape, poly, eaves, roof_h, x, y, **kw):
    """Vectorised roof surface height (for lidar fitting)."""
    shape = normalize_shape(shape)
    if shape == "flat" or roof_h <= 0:
        return np.full(np.shape(x), eaves + roof_h)
    if shape == "dome":
        c, u, v, a, b = obb_frame(poly)
        d = np.stack([np.asarray(x) - c[0], np.asarray(y) - c[1]], -1)
        r2 = (d @ u / a) ** 2 + (d @ v / b) ** 2
        return eaves + roof_h * np.sqrt(np.clip(1 - r2, 0, 1))
    planes = roof_planes(shape, poly, eaves, roof_h, **kw)
    z = np.minimum.reduce([p(x, y) for p in planes])
    return np.minimum(z, eaves + roof_h)


def _halfplane(plane_i, plane_j, bounds_poly):
    """Region of bounds_poly where plane_i <= plane_j."""
    (a0, ax, ay), (b0, bx, by) = plane_i.k, plane_j.k
    # (a0-b0) + (ax-bx) x + (ay-by) y <= 0
    k0, kx, ky = a0 - b0, ax - bx, ay - by
    n = math.hypot(kx, ky)
    if n < 1e-12:
        return bounds_poly if k0 <= 0 else Polygon()
    minx, miny, maxx, maxy = bounds_poly.bounds
    big = 4 * max(maxx - minx, maxy - miny, 1.0)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    # point on boundary line nearest the centre, and direction into the <=0 side
    t = -(k0 + kx * cx + ky * cy) / (n * n)
    px, py = cx + kx * t, cy + ky * t
    dx, dy = -kx / n, -ky / n           # direction of decreasing f
    tx, ty = -dy, dx                     # along the line
    hp = Polygon([(px + tx * big, py + ty * big), (px - tx * big, py - ty * big),
                  (px - tx * big + dx * big, py - ty * big + dy * big),
                  (px + tx * big + dx * big, py + ty * big + dy * big)])
    return bounds_poly.intersection(hp)


def _rings_3d(poly, zfn):
    out = []
    for g in getattr(poly, "geoms", [poly]):
        if not isinstance(g, Polygon) or g.area < 1e-4:
            continue
        g = orient(g, 1.0)
        ring = [[x, y, float(zfn(x, y))] for x, y in list(g.exterior.coords)[:-1]]
        holes = [[[x, y, float(zfn(x, y))] for x, y in list(h.coords)[:-1]] for h in g.interiors]
        out.append({"ring": ring, "holes": holes})
    return out


def _insert_points(ring, pts, eps=1e-3):
    """Insert points lying on ring edges (ridge/hip crossings) into the ring."""
    res = []
    n = len(ring)
    for i in range(n):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % n])
        res.append(tuple(p))
        e = q - p
        L2 = float(e @ e)
        if L2 < 1e-12:
            continue
        mids = []
        for s in pts:
            s = np.array(s[:2])
            t = float((s - p) @ e) / L2
            if eps < t * math.sqrt(L2) < math.sqrt(L2) - eps:
                if np.linalg.norm(p + t * e - s) < eps:
                    mids.append((t, tuple(s)))
        for _, s in sorted(set(mids)):
            res.append(s)
    return res


def build(poly, shape, bottom, eaves, roof_h, direction_deg=None, orientation=None):
    """Full part geometry dict for the web app."""
    shape = normalize_shape(shape)
    poly = orient(poly, 1.0)
    if poly.interiors and shape != "flat":
        shape = "flat"  # pitched roofs over courtyards: keep it simple and correct
    if roof_h <= 0.05:
        shape = "flat"
    top = eaves + (roof_h if shape != "flat" else 0)
    if shape == "flat":
        eaves = top
        faces = _rings_3d(poly, lambda x, y: top)
        zfn = lambda x, y: top
    elif shape == "dome":
        faces, zfn = _dome_faces(poly, eaves, roof_h), (lambda x, y: eaves)
    else:
        planes = roof_planes(shape, poly, eaves, roof_h, direction_deg, orientation)
        faces = []
        cap = top
        for i, p in enumerate(planes):
            region = poly
            for j, q in enumerate(planes):
                if i != j and not region.is_empty:
                    region = _halfplane(p, q, region)
            if not region.is_empty:
                faces += _rings_3d(region, lambda x, y, p=p: min(p(x, y), cap))
        zfn = lambda x, y: min(min(p(x, y) for p in planes), cap)
    crossing = [pt for f in faces for pt in f["ring"]]
    outer = _insert_points(list(poly.exterior.coords)[:-1], crossing)
    holes = [_insert_points(list(h.coords)[:-1], crossing) for h in poly.interiors]
    r = lambda v: round(float(v), 3)
    return {
        "outer": [[r(x), r(y)] for x, y in outer],
        "holes": [[[r(x), r(y)] for x, y in h] for h in holes],
        "wallTop": [r(zfn(x, y)) for x, y in outer],
        "holeTop": [[r(zfn(x, y)) for x, y in h] for h in holes],
        "bottom": r(bottom),
        "roofShape": shape,
        "roofFaces": [{"ring": [[r(c) for c in p] for p in f["ring"]],
                       "holes": [[[r(c) for c in p] for p in h] for h in f["holes"]]} for f in faces],
    }


def _dome_faces(poly, eaves, roof_h, rings=8):
    """Dome as stacked scaled copies of the footprint (works for round & polygonal plans)."""
    cen = poly.centroid
    base = list(poly.exterior.coords)[:-1]
    if len(base) > 48:
        base = list(poly.simplify(0.2).exterior.coords)[:-1]
    levels = []
    for k in range(rings + 1):
        th = (math.pi / 2) * k / rings
        s, z = math.cos(th), eaves + roof_h * math.sin(th)
        g = affinity.scale(Polygon(base), xfact=s, yfact=s, origin=cen)
        levels.append([[x, y, z] for x, y in list(g.exterior.coords)[:-1]] if s > 1e-3 else None)
    faces = []
    apex = [cen.x, cen.y, eaves + roof_h]
    for k in range(rings):
        lo, hi = levels[k], levels[k + 1]
        n = len(lo)
        for i in range(n):
            a, b = lo[i], lo[(i + 1) % n]
            if hi is None:
                faces.append({"ring": [a, b, apex], "holes": []})
            else:
                c, d = hi[(i + 1) % n], hi[i]
                faces.append({"ring": [a, b, c], "holes": []})
                faces.append({"ring": [a, c, d], "holes": []})
    return faces


def fit_shape(poly, xs, ys, zs):
    """Pick the roof shape that best explains lidar surface samples inside the footprint.

    Returns (shape, eaves, roof_h, rmse_flat, rmse_best).
    """
    zs = np.asarray(zs)
    if len(zs) < 30:
        top = float(np.percentile(zs, 95)) if len(zs) else 0.0
        return "flat", top, 0.0, 0.0, 0.0
    top = float(np.percentile(zs, 97))
    rmse_flat = float(np.sqrt(np.mean((zs - np.percentile(zs, 90)) ** 2)))
    best = ("flat", top, 0.0, rmse_flat)
    spread = top - float(np.percentile(zs, 5))
    if spread >= 1.2:
        eaves = float(np.percentile(zs, 5))
        roof_h = top - eaves
        for shape, kw in (("gabled", {}), ("gabled", {"orientation": "across"}), ("hipped", {}),
                          ("pyramidal", {})):
            pred = roof_z(shape, poly, eaves, roof_h, xs, ys, **kw)
            rmse = float(np.sqrt(np.mean((zs - pred) ** 2)))
            if rmse < best[3]:
                best = (shape if not kw else "gabled_across", eaves, roof_h, rmse)
    shape, eaves, roof_h, rmse = best
    if shape != "flat" and rmse > 0.6 * rmse_flat:
        shape, eaves, roof_h, rmse = "flat", top, 0.0, rmse_flat  # not convincingly pitched
    return shape, eaves, roof_h, rmse_flat, rmse

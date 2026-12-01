"""CIC massing geometry (pure Python, no bpy): measured lines -> polygons.

Every line below was fitted to REF lidar point extremes by fit_edges.py (robust least squares on the
outermost point in 0.5 m strips; median residual 0.05-0.08 m). World frame: X east, Y north,
Z = NAVD88 - 272 m. Lines are given as x(y) = m*y + b (near-N/S walls) or y(x) = m*x + b (near-E/W walls).

The building grid is rotated ~2.6 deg CCW from the frame (north and east walls); the west and south
walls are skewed ~12-17 deg to follow the site (railroad cut on the west, Forbes on the north).
"""

# ---- levels (median of raw lidar points) ---------------------------------------------------------
Z_BASE = 16.67      # roof of the 4-storey lower body: E/W/N perimeter terraces/ledges around the top floor
Z_EAVE = 19.82      # projecting roof eave / ledge around the top floor (E, W, NW)
Z_EAVE_BOT = 19.32  # assumed 0.5 m eave thickness
Z_ROOF = 20.86      # main roof membrane (drainage dish +-0.1 m)
Z_PARAPET = 21.17   # parapet top
Z_PARAPET_NW = 22.95  # raised parapet / fascia frame on the NW corner (north + west legs)
PARAPET_W = 0.55    # parapet width (lidar band 0.5-1.0 m incl. smear)

# ---- fitted lines -------------------------------------------------------------------------------
xy = lambda m, b: (lambda y: m * y + b)   # x as a function of y
yx = lambda m, b: (lambda x: m * x + b)   # y as a function of x

O_W = (0.2092, -86.444)     # x(y)  outer west wall (lower body), straight, 11.8 deg
O_S = (-0.3031, -176.883)   # y(x)  south wall (all levels)
O_NW = (0.0448, -72.350)    # y(x)  north wall, west part x < -90.2 (all levels)
O_NE = (0.0466, -71.095)    # y(x)  north wall of the lower body, east part (projects 1.1 m)
O_E1 = (-0.0431, -69.973)   # x(y)  east wall of the lower body, y > -88.2
O_E2 = (-0.0446, -71.507)   # x(y)  east wall of the lower body, y < -88.2
SE = (0.2988, -28.037)      # x(y)  SE diagonal wall (all levels)
U_E = (-0.0445, -74.709)    # x(y)  eave edge, east
U_N = (0.0481, -73.730)     # y(x)  top-floor north wall, east part (no eave on the north)
U_WN = (0.1710, -88.439)    # x(y)  eave edge, west, north of the kink
U_WS = (0.3041, -72.376)    # x(y)  eave edge, west, south of the kink
P_E = (-0.0438, -75.310)    # x(y)  top-floor east wall / parapet outer edge
P_WN = (0.1745, -87.434)    # x(y)  top-floor west wall, north part
P_WS = (0.3073, -71.284)    # x(y)  top-floor west wall, south part

X_NSTEP = -90.2   # north-face step between the NW block (flush full height) and the east part
Y_ESTEP = -88.2   # east-face step of the lower body (projects 1.4 m north of this)
X_NE_IN = -70.6   # NE re-entrant corner of the lower body
Y_NE_IN = -77.62
# SE notch in the lower body / upper (service yard on the east side, lidar + OSM)
NOTCH = [(-70.85, -134.55), (-69.25, -129.85)]
Y_NOTCH_S = -135.0


def f(line, t):
    m, b = line
    return m * t + b


def ix_xy_yx(lx, ly):
    """intersection of x = mx*y + bx and y = my*x + by"""
    mx, bx = lx
    my, by = ly
    y = (my * bx + by) / (1 - my * mx)
    return (mx * y + bx, y)


def ix_xy_xy(a, b):
    """intersection of two x(y) lines"""
    y = (b[1] - a[1]) / (a[0] - b[0])
    return (a[0] * y + a[1], y)


SE_CHAMFER = [(-75.0, f(O_S, -75.0)), (f(SE, -153.9), -153.9)]  # lidar corner is clipped ~0.6 m


def notch_and_east(e_line):
    """vertices from the SE diagonal up through the notch to the east wall line e_line (x(y))."""
    n1 = (f(SE, Y_NOTCH_S), Y_NOTCH_S)
    return [n1, NOTCH[0], NOTCH[1], (f(e_line, NOTCH[1][1]), NOTCH[1][1])]


def base_poly():
    sw = ix_xy_yx(O_W, O_S)
    nw = ix_xy_yx(O_W, O_NW)
    pts = [sw, *SE_CHAMFER, *notch_and_east(O_E2)]
    pts += [(f(O_E2, Y_ESTEP), Y_ESTEP), (f(O_E1, Y_ESTEP), Y_ESTEP), (f(O_E1, Y_NE_IN), Y_NE_IN),
            (X_NE_IN, Y_NE_IN), (X_NE_IN, f(O_NE, X_NE_IN)), (X_NSTEP, f(O_NE, X_NSTEP)),
            (X_NSTEP, f(O_NW, X_NSTEP)), nw]
    return pts


def eave_poly():
    """outer edge of the roof eave (= top-floor footprint where there is no eave)."""
    sw = ix_xy_yx(U_WS, O_S)
    k = ix_xy_xy(U_WN, U_WS)
    nw = ix_xy_yx(U_WN, O_NW)
    ne = ix_xy_yx(U_E, U_N)
    return [sw, *SE_CHAMFER, *notch_and_east(U_E), ne, (X_NSTEP, f(U_N, X_NSTEP)),
            (X_NSTEP, f(O_NW, X_NSTEP)), nw, k]


def upper_poly():
    """top-floor walls / parapet outer line."""
    sw = ix_xy_yx(P_WS, O_S)
    k = ix_xy_xy(P_WN, P_WS)
    nw = ix_xy_yx(P_WN, O_NW)
    ne = ix_xy_yx(P_E, U_N)
    # the notch's slanted wall meets the east parapet line
    (x0, y0), (x1, y1) = NOTCH
    mn = (x1 - x0) / (y1 - y0)
    pn = ix_xy_xy((mn, x0 - mn * y0), P_E)
    n1 = (f(SE, Y_NOTCH_S), Y_NOTCH_S)
    return [sw, *SE_CHAMFER, n1, NOTCH[0], pn, ne, (X_NSTEP, f(U_N, X_NSTEP)),
            (X_NSTEP, f(O_NW, X_NSTEP)), nw, k]


def offset(poly, d):
    """inward miter offset of a CCW simple polygon by d (negative = outward)."""
    import math
    n = len(poly)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx_, ny_ = -(y1 - y0) / L, (x1 - x0) / L   # left normal = inward for CCW
        lines.append(((x0 + nx_ * d, y0 + ny_ * d), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, u), (q, v) = lines[i - 1], lines[i]
        den = u[0] * v[1] - u[1] * v[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def ccw(poly):
    a = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def nw_parapet_polys():
    """L-shaped raised parapet frame on the NW corner (lidar 22.5-23.2): north leg 1.0 m deep from
    x -103.2 to -90.8, west leg 0.8 m wide from y -77 to -92 on the eave line."""
    # outer faces pushed 0.05 m proud of the eave/parapet line (fix pass: no coplanar faces with M_Eave)
    north = [(-103.2, f(O_NW, -103.2) - 1.0), (-90.8, f(O_NW, -90.8) - 1.0),
             (-90.8, f(O_NW, -90.8) + 0.05), (-103.2, f(O_NW, -103.2) + 0.05)]
    west = [(f(U_WN, -92.0) - 0.05, -92.0), (f(U_WN, -92.0) + 0.8, -92.0),
            (f(U_WN, -77.6) + 0.8, -77.6), (f(U_WN, -77.6) - 0.05, -77.6)]
    return [ccw(north), ccw(west)]


if __name__ == "__main__":
    for nm, p in (("base", base_poly()), ("eave", eave_poly()), ("upper", upper_poly())):
        p = ccw(p)
        a = 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
        print(nm, round(a, 1), [(round(x, 2), round(y, 2)) for x, y in p])

"""Plane / level / edge fits on raw lidar points in the TH = -15.5 frame (run from pipeline/ with uv run python)."""
import math
import sys

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from probe import P  # noqa: E402

TH = -15.5
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]


def box(u0, u1, v0, v1, z0=-99, z1=99):
    return (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= z0) & (Z <= z1)


def plane(name, m):
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    k, *_ = np.linalg.lstsq(A, Z[m], rcond=None)
    r = Z[m] - A @ k
    print("%-14s n=%5d  z = %.3f + %.4f u + %.4f v   med|r| %.3f  p95 %.3f" % (name, m.sum(), *k, np.median(abs(r)), np.percentile(abs(r), 95)))
    return k


def level(name, m):
    print("%-14s n=%5d  z p5 %.2f p25 %.2f med %.2f p75 %.2f p95 %.2f" % (name, m.sum(), *np.percentile(Z[m], [5, 25, 50, 75, 95])))


def edge(name, m, axis, q=(1, 99)):
    a = U[m] if axis == "u" else V[m]
    print("%-14s n=%5d  %s p%.0f %.2f  p%.0f %.2f   min %.2f max %.2f" % (name, m.sum(), axis, q[0], np.percentile(a, q[0]), q[1], np.percentile(a, q[1]), a.min(), a.max()))


if __name__ == "__main__":
    kw = plane("east W slope", box(-13.6, -9.6, -207, -184))
    ke = plane("east E slope", box(-7.8, 1.2, -207, -184))
    # ridge where the two planes meet (independent of v)
    u_r = -(kw[0] - ke[0] + (kw[2] - ke[2]) * -195) / (kw[1] - ke[1])
    print("   ridge u %.2f  z %.2f (at v -195)" % (u_r, kw[0] + kw[1] * u_r + kw[2] * -195))
    kn = plane("cross N slope", box(-3, 1, -213.8, -209.6))
    ks = plane("cross S slope", box(-3, 1, -219.6, -215.6))
    v_r = -(kn[0] - ks[0] + (kn[1] - ks[1]) * -1) / (kn[2] - ks[2])
    print("   cross ridge v %.2f z %.2f" % (v_r, kn[0] + kn[1] * -1 + kn[2] * v_r))
    ksh = plane("shed S slope", box(-43, -26, -209.8, -197.5))
    ksn = plane("shed N slope", box(-43, -26, -196.0, -194.6))
    v_r = -(ksh[0] - ksn[0] + (ksh[1] - ksn[1]) * -35) / (ksh[2] - ksn[2])
    print("   shed ridge v %.2f z %.2f" % (v_r, ksh[0] + ksh[1] * -35 + ksh[2] * v_r))
    level("loggia deck", box(-17.2, -14.8, -208, -184))
    level("loggia N stub", box(-18.4, -15.6, -181, -176.5))
    level("gate N", box(-14.6, -13.2, -180, -176.5))
    level("plaza parapet", box(-55.0, -54.0, -193, -175))
    level("tower rim W", box(-60.6, -59.6, -205, -197))
    level("tower rim E", box(-46.3, -45.0, -205, -197))
    level("tower rim N", box(-57, -48, -195.3, -194.5))
    level("tower rim S", box(-57, -48, -207.6, -206.9))
    level("tower deck", box(-59.0, -58.6, -204, -198))
    level("tower unit", box(-58.5, -47.6, -205.6, -198.2, 6.9))
    level("tower ledgeE", box(-44.9, -44.3, -202, -198))
    # edges
    edge("tower W/E", box(-62, -43, -205, -197, 4.0), "u")
    edge("tower N/S", box(-57, -48, -210, -192, 4.0), "v")
    edge("tower unit u", box(-62, -43, -205, -199, 6.9), "u")
    edge("tower unit v", box(-56, -50, -210, -192, 6.9), "v")
    edge("east blk W/E", box(-15, 6, -207, -186, 0.5), "u")
    edge("east blk E eave", box(-4, 6, -207, -186, -2.0), "u")
    edge("east blk N", box(-12, -4, -186, -178, 1.0), "v")
    edge("east blk S", box(-12, -4, -232, -222, 1.0), "v")
    edge("cross E", box(-2, 8, -218.5, -210.5, 1.0), "u")
    edge("shed E", box(-34, -15, -208, -197, -6.5, 1.0), "u")
    edge("shed W", box(-46, -38, -208, -197, -6.5, 1.0), "u")
    edge("shed S", box(-42, -26, -213, -205, -7.0), "v")
    edge("shed N", box(-42, -26, -197, -192, -1.0), "v")
    edge("loggia W", box(-22, -14.6, -208, -186, -1.0, 2), "u")

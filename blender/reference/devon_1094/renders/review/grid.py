"""Grid helpers for the devon_1094 review (NOTES.md): G rotated -23.55 deg about O = (380, 22.7); GG (garage) -27.45 deg.
toG(x, y) -> (u, v); fromG(u, v) -> (x, y). +u ESE (front, toward Devon Rd), +v NNE (toward the garage)."""
import math
OX, OY = 380.0, 22.7
def _mk(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    def fw(u, v):
        du, dv = u - OX, v - OY
        return (OX + du * c - dv * s, OY + du * s + dv * c)
    def inv(x, y):
        dx, dy = x - OX, y - OY
        return (OX + dx * c + dy * s, OY - dx * s + dy * c)
    return fw, inv
fromG, toG = _mk(-23.55)
fromGG, toGG = _mk(-27.45)

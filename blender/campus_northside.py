"""Northside apartments: one form for every block, driven by its mapped outline.

Photos 24, 60, 61 and 62: tall sections of brick, pale stone, charcoal and copper, each with its own window
column, stacked balconies, a brick or stone ground floor and pale corner towers. Which section has which
colour is a pattern, not a survey. Heights: the scan (14 m roofs on Buildings 1, 2, 5 and 9, 16.3 m towers).
Buildings 6 and 10 to 14 are newer than the scan and repeat the same storey heights.
"""
import math

from atlas_buildings import along, side
from campus_core import Kit, ccw, edges
from campus_forms import BASE

STOREY = 3.4
SCHEMES = {
    "north": ("masonry", "panel", "shade", "stone", "copper", "panel", "masonry", "stone", "frame"),
    "plus": ("white", "frame", "stone", "metal", "white", "copper", "masonry", "panel", "shade"),
}


def tidy(ring):
    """Drops repeated points and corners that lie on a straight wall."""
    out = []
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        if math.dist(a, p) < .05:
            continue
        cross = abs((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0]))
        if cross / max(.01, math.dist(a, b)) > .12:
            out.append(p)
    return out


def apartments(m):
    cfg = m.recipe
    f = Kit(m, "panel", "white", door="entry")
    floors, colours = cfg["floors"], SCHEMES[cfg.get("scheme", "north")]
    top = floors * STOREY + .6
    ring = tidy(f.outline())
    holes = [tidy(ccw(h))[::-1] for h in m.spec.get("holes", [])]
    section = 0
    plus = cfg.get("scheme") == "plus"                     # photo 61 shows flat walls there, no balconies

    def balcony(a, u, n, t, z):
        w, d = 1.7, 1.25
        p, q = along(a, u, n, t - w, d), along(a, u, n, t + w, d)
        c, e = along(a, u, n, t - w), along(a, u, n, t + w)
        f.sheet(p, q, z - .18, z, "white")
        f.flat([(c, z - .18), (e, z - .18), (q, z - .18), (p, z - .18)], "white")
        f.flat([(p, z), (q, z), (e, z), (c, z)], "concrete")
        for x, y in ((p, q), (c, p), (q, e)):                # rails: three thin bars read as a railing
            for h in (.38, .7, 1.02):
                f.sheet(x, y, z + h, z + h + .07, "frame")

    def wall(a, b, tile, rise, balconies, retail):
        length, u, n = side(a, b)
        base = "stone" if tile in ("masonry", "copper", "frame", "shade") else "masonry"
        f.wall(a, b, BASE, STOREY - .35, base, scale=6)
        f.sheet(a, b, STOREY - .35, STOREY - .15, "white")
        f.wall(a, b, STOREY - .15, top + rise - .18, tile, scale=4.5 if tile in ("masonry", "copper") else 7)
        f.sheet(a, b, top + rise - .18, top + rise, "white" if tile in ("frame", "shade") else "frame")
        if rise:
            c, d = along(a, u, n, 0, -.35), along(b, u, n, 0, -.35)
            f.flat([(a, top + rise), (b, top + rise), (d, top + rise), (c, top + rise)], "frame")
            f.sheet(d, c, top - .1, top + rise, tile)
        middle = along(a, u, n, length / 2)
        near = any(x0 - 2 < middle[0] < x1 + 2 and y0 - 2 < middle[1] < y1 + 2 for x0, y0, x1, y1, _ in cfg.get("towers", []))
        if length < 1.7 or near:
            return
        count = max(1, int(length // 3.3))
        for i in range(count):
            t = length * (i + .5) / count
            door = balconies and i == count // 2
            for k in range(floors):
                z = k * STOREY
                if door and k:
                    half, lo, hi = 1.35, z + .08, z + 2.35
                    balcony(a, u, n, t, z + .05)
                elif retail and not k:
                    half, lo, hi = min(1.45, length / count / 2 - .15), .3, 2.75
                else:
                    half, lo, hi = .85, z + .75, z + 2.55
                p, q = along(a, u, n, t - half, .04), along(a, u, n, t + half, .04)
                f.sheet(p, q, lo, hi, "glass")

    def around(points, plain=False):
        nonlocal section
        for a, b in edges(points):
            length, u, n = side(a, b)
            pieces = max(1, round(length / 9.5))
            if length < 2.2:                                 # returns of a projecting bay keep its colour
                wall(a, b, colours[section % len(colours)], 0, False, False)
                continue
            for i in range(pieces):
                section += 1
                p, q = along(a, u, n, length * i / pieces), along(a, u, n, length * (i + 1) / pieces)
                wall(p, q, colours[section % len(colours)], .9 if section % 3 == 0 else 0,
                     section % 2 == 0 and length / pieces > 5 and not plain and not plus, cfg.get("retail") and n[1] < -.9)

    around(ring)
    for hole in holes:
        around(hole, True)
    f.slab(ring, top - .1, "roof", holes=[h[::-1] for h in holes])
    f.solid(ring, -1.2, top)
    for x0, y0, x1, y1, high in cfg.get("towers", []):       # pale stone corner with stacked windows
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for a, b in edges(r):
            length, u, n = side(a, b)
            f.wall(a, b, BASE, high - .2, "stone", scale=5)
            f.sheet(a, b, high - .2, high, "white")
            for k in range(floors):
                p, q = along(a, u, n, length * .22, .05), along(a, u, n, length * .78, .05)
                f.glass(p, q, k * STOREY + .35, k * STOREY + 2.95, "glass", 3)
        f.slab(r, high, "roof")
        f.solid(r, -1.2, high)
    f.entries()


FORMS = {"northside": apartments}

"""Teaching buildings modelled individually, fourth batch.

See campus_forms.py for the method. Buildings here are sets of flat-roofed blocks read off the
laser scan. `massing` works out which part of each wall stands clear of its neighbours, so no
triangles are spent on walls buried inside the next block.
"""
import math

from atlas_buildings import CAMPUS_ENTRANCES, along, side
from campus_forms import BASE, Forms, bays
from campus_halls import ccw, edges


def inside(p, ring):
    hit = False
    for a, b in edges(ring):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            hit = not hit
    return hit


def exposed(blocks, name, a, b, step=.5):
    """Lengths of a wall with the height each one shows from: (start, end, foot)."""
    length, u, n = side(a, b)
    count = max(1, round(length / step))
    runs = []
    for i in range(count):
        p = along(a, u, n, (i + .5) * length / count, .45)
        foot = max((top for key, (ring, top) in blocks.items() if key != name and inside(p, ring)), default=BASE)
        t0, t1 = i * length / count, (i + 1) * length / count
        if runs and runs[-1][2] == foot:
            runs[-1][1] = t1
        else:
            runs.append([t0, t1, foot])
    return runs


def massing(f, blocks, walls, skip=(), parapet=.8, cope="white"):
    """Blocks as {name: (ring, top)}. walls(name, a, b, foot, top) draws one exposed length."""
    shown = []
    for name, (ring, top) in blocks.items():
        for a, b in edges(ring):
            _, u, n = side(a, b)
            for t0, t1, foot in exposed(blocks, name, a, b):
                if foot > top - .05 or t1 - t0 < .3:
                    continue
                p, q = along(a, u, n, t0), along(a, u, n, t1)
                walls(name, p, q, foot, top)
                if foot == BASE:
                    shown.append((p, q))
                c, d = along(p, u, n, 0, -.35), along(q, u, n, 0, -.35)
                f.flat([(p, top), (q, top), (d, top), (c, top)], cope)
                f.flat([(d, top - parapet), (c, top - parapet), (c, top), (d, top)], cope)
        f.slab(ring, top - parapet, "roof")
        if name not in skip:
            f.solid(ring, BASE + .4, top)
    return shown


def entrances(f, shown, frame, reach=1.6):
    """A framed pair of doors where the map has an entrance on one of the walls."""
    used = []
    for x, y, kind, _ in CAMPUS_ENTRANCES:
        if kind == "emergency" or not shown:
            continue
        a, b = min(shown, key=lambda e: f.m.segment_distance((x, y), *e))
        length, u, n = side(a, b)
        if f.m.segment_distance((x, y), a, b) > reach or length < 3 or any(math.dist((x, y), q) < 3 for q in used):
            continue
        used.append((x, y))
        s = min(length - 1.5, max(1.5, sum(((x, y)[k] - a[k]) * u[k] for k in range(2))))
        p, q = along(a, u, n, s - 1.4), along(a, u, n, s + 1.4)
        c, d = along(p, u, n, 0, .3), along(q, u, n, 0, .3)
        for v, w in ((p, c), (c, d), (d, q)):
            f.wall(v, w, BASE, 3.0, frame)
        f.flat([(c, 3.0), (d, 3.0), (q, 3.0), (p, 3.0)], frame)
        f.doors(along(a, u, n, s, .3), u, n, z=.03, width=2.0, out=.04, height=2.45)


# ---------------------------------------------------------------------- Naveen Jindal School of Management
def jindal(m):
    """Round white hall in front of a four-storey limestone wing.

    The 2013 photo shows the south-west corner. Every block and roof height is from the 2018 scan.
    Sides without a photograph repeat the wing's windows.
    """
    f = Forms(m)
    CX, CY, R, DRUM = 229.6, -114.6, 9.5, 10.3
    at = lambda deg, r=R, y=CY: (CX + r * math.cos(math.radians(deg)), y + r * math.sin(math.radians(deg)))
    # Seven window bays round the hall, each between two flat piers.
    BAYS, FIRST, LAST = 7, 127, 270
    turn = (LAST - FIRST) / BAYS
    pier = turn * .27
    ring = []
    for i in range(BAYS + 1):
        c = FIRST + i * turn
        ring += [at(c)] if i in (0, BAYS) else [at(c - pier / 2), at(c + pier / 2)]
    drum = ring + [(241.25, -124.1), (241.6, -102.4), (224.2, -102.8)]
    curved_glass = list(zip(ring[::2], ring[1::2]))

    blocks = {
        "drum": (drum, DRUM),
        "wing": ([(241.22, -127.88), (310.29, -128.86), (310.32, -124.66), (334.33, -124.99), (334.41, -116.52),
                  (337.25, -116.68), (337.6, -91.4), (307, -91.0), (307, -103.2), (241.6, -102.4)], 19.2),
        "west": ([(224.2, -102.8), (241.6, -102.4), (241.7, -91.02), (257.75, -91.4), (258.19, -54.18), (249.8, -53.94),
                  (249.9, -61.5), (221.8, -61.25), (221.66, -77.87), (224.2, -77.9)], 11.8),
        "strip": ([(217.43, -102.73), (224.2, -102.8), (224.2, -77.9), (217.77, -77.77)], 6.6),
        "north": ([(221.8, -61.25), (249.9, -61.5), (250, -43.53), (222.08, -43.19)], 16.4),
        "middle": ([(297.98, -97.93), (307, -98), (307, -91), (337.64, -91.4), (338.78, -46.85), (298.75, -46.42)], 11.6),
        "front": ([(304.09, -46.46), (338.78, -46.85), (341.52, -47.35), (357.21, -50.2), (356.3, -55), (379.82, -55.17),
                   (379.88, -44.93), (338.91, -39.24), (304.11, -38.89)], 10.2),
        "link": ([(337.39, -107.87), (353.67, -107.61), (353.75, -112.36), (369.14, -113.32), (369.5, -55.1),
                  (356.3, -55), (353.76, -68.66), (351.05, -83.14), (351.99, -94.25), (337.6, -91.4)], 10.2),
        "east": ([(368.83, -129.66), (393.01, -129.95), (393.36, -105.55), (394.08, -55.63), (369.5, -55.1),
                  (369.14, -113.32)], 19.2),
        "lecture": ([(276.52, -66.82), (294.25, -66.6), (298.5, -65.3), (298.8, -52.75), (293.42, -52.6),
                     (293.53, -48.53), (276.99, -48.34)], 6.4),
    }
    blocks = {k: (ccw(r), top) for k, (r, top) in blocks.items()}
    floors = {19.2: ((.7, 3.7), (5.2, 8.5), (9.7, 13.0)), 16.4: ((.7, 3.7), (5.6, 8.9)), 11.8: ((.7, 3.7),),
              11.6: ((.7, 3.7),), 10.2: ((.7, 3.7),), 6.4: (), 6.6: ()}

    def walls(name, a, b, foot, top):
        length, u, n = side(a, b)
        if name == "drum":
            return hall(a, b, foot, top)
        rows = []
        if length > 5:
            rows = [(z0, z1, bays(length, 3.5, 1.35, 1.0), "curtain", 3.5, .35) for z0, z1 in floors[top]]
            if top > 7:
                rows.append((top - 4.8, top - 2.2, [(.9, length - .9)], "curtain", 2.4, .35))
        rows = [r for r in rows if r[0] > foot + .3 and r[2]]
        f.facade(a, b, top, rows, "stone", foot)
        if length > 8 and rows and top > 7:  # thin white sunshade over the top windows
            z = top - 1.95
            p, q, c, d = (along(a, u, n, t, o) for t, o in ((.5, 0), (length - .5, 0), (.5, 1.25), (length - .5, 1.25)))
            f.flat([(c, z), (d, z), (d, z + .16), (c, z + .16)], "white")
            f.flat([(c, z + .16), (d, z + .16), (q, z + .16), (p, z + .16)], "white")
            f.flat([(p, z), (q, z), (d, z), (c, z)], "white")

    def hall(a, b, foot, top):
        """One bay: tall glass at the ground and a slatted window above, or the pier between two."""
        length, u, n = side(a, b)
        if foot > BASE:
            return f.wall(a, b, foot, top, "white")
        spans = [(0, length)] if any(math.dist(a, p) < .1 and math.dist(b, q) < .1 for p, q in curved_glass) else \
            bays(length, 2.4, 1.1, .6) if length > 5 else []
        f.facade(a, b, top, [(.03, 5.0, spans, "curtain", 2.6, .5), (6.5, 8.5, spans, "storefront", 2.6, .3)] if spans else [],
                 "white", foot)
        for s, e in spans:
            for k in range(5):
                z = 6.56 + k * .39
                f.flat([(along(a, u, n, t, -.06), h) for t, h in ((s, z), (e, z), (e, z + .25), (s, z + .25))], "white")

    shown = massing(f, blocks, walls)
    entrances(f, shown, "white")
    # The mapped entrance on the curve is a pair of doors in the glazing of the nearest bay.
    a, b = min(curved_glass, key=lambda e: math.dist((221.93, -119.23), [(e[0][k] + e[1][k]) / 2 for k in range(2)]))
    length, u, n = side(a, b)
    f.doors(along(a, u, n, length / 2, -.5), u, n, z=.03, width=1.9, out=.06, height=2.45)

    # The white upper ring steps back twice.
    circle = lambda r: [at(360 * k / 28, r, -114.9) for k in range(28)]
    for r, z0, z1 in ((8.2, DRUM - .8, 12.0), (7.7, 12.0, 13.0)):
        for a, b in edges(circle(r)):
            f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], "white")
        f.slab(circle(r), z1, "white")

    # Plant rooms on the roofs.
    f.box(271, -125.3, 333.9, -109.6, 18.3, 24.2, "stone", collide=False)
    f.box(370.6, -106, 387.5, -82, 18.3, 24.2, "stone", collide=False)
    f.box(376, -130.0 + 1.2, 381, -121, 18.3, 22.0, "stone", collide=False)

    # Canopy between the hall and the wing, and the stone name wall in the planting (photo).
    f.box(236.6, -127.7, 241.2, -124.1, 4.0, 4.45, "white", roof="white", bottom=True, soffit="white", collide=False)
    m.post((237.0, -127.3), 4.0, .2, "white", 8)
    x0, x1, y = 240.0, 247.5, -139.0
    g = min(m.ground((x, y)) for x in (x0, x1))
    f.box(x0, y - .3, x1, y + .3, g - .4, g + 1.75, "stone", roof="soffit")
    for text, z, width in (("NAVEEN JINDAL", g + 1.02, 4.2), ("SCHOOL OF MANAGEMENT", g + .48, 6.4)):
        f.letters(text, ((x0 + x1) / 2, y - .32), (0, -1), z, .36, width, "ink")
    f.ramps()


FORMS = {
    "naveen_jindal_school_of_management": jindal,
}

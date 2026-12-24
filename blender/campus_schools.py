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


def dark_glass(f, a, b, z0, z1, columns, rows=1, out=0.0, gap=.07):
    """Bronze-framed glazing: one dark backing with plain panes just in front of it."""
    length, u, n = side(a, b)
    at = lambda t, d: along(a, u, n, t, out + d)
    f.flat([(at(0, 0), z0), (at(length, 0), z0), (at(length, 0), z1), (at(0, 0), z1)], "ink")
    for i in range(columns):
        l, r = at(length * i / columns + gap, .025), at(length * (i + 1) / columns - gap, .025)
        for j in range(rows):
            lo, hi = z0 + (z1 - z0) * j / rows + gap, z0 + (z1 - z0) * (j + 1) / rows - gap
            # The middle of one painted pane, clear of its frame.
            f.m.quad("storefront", [(l, lo), (r, lo), (r, hi), (l, hi)], ((.29, .4), (.46, .4), (.46, .6), (.29, .6)))


def clipped(spans, start, end):
    """Openings that fall wholly inside one length of wall, measured from its start."""
    return sorted((s - start, e - start) for s, e in spans if s > start + .1 and e < end - .1)


# ---------------------------------------------------------------------- Naveen Jindal School of Management
def jindal(m):
    """Round white hall in front of a four-storey limestone wing.

    The 2013 photo shows the south-west corner. Every block and roof height is from the 2018 scan.
    Sides without a photograph repeat the wing's windows.
    The 2014 addition on the east is from a photo of its north-east corner.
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
        "front": ([(304.09, -46.46), (338.78, -46.85), (338.91, -39.24), (304.11, -38.89)], 10.2),
        "link": ([(337.39, -107.87), (353.67, -107.61), (353.75, -112.36), (369.14, -113.32), (369.5, -55.1),
                  (356.3, -55), (353.76, -68.66), (351.05, -83.14), (351.99, -94.25), (337.6, -91.4)], 10.2),
        "east": ([(368.83, -129.66), (393.01, -129.95), (394.08, -55.63), (369.5, -55.1), (369.14, -113.32)], 19.2),
        "lobby": ([(357.6, -48.0), (357.6, -55.02), (379.0, -55.2), (379.0, -48.0)], 4.9),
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
        if name == "east":
            return addition(a, b, foot, top)
        if name == "lobby":
            f.wall(a, b, foot, .1, "concrete")
            return dark_glass(f, a, b, .1, 4.9, max(1, round(length / 1.9)), 2)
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

    # Smooth stone bands, rough stone between them and tall narrow windows.
    STOREYS = ((.7, 4.6), (5.5, 8.7), (9.8, 13.1), (13.9, 17.1))
    LEVELS = [z for pair in STOREYS for z in pair]
    PROJECTING = [(15.6, 23.2), (27.3, 35.4), (39.4, 47.4), (52.0, 59.5), (63.0, 70.4)]  # metres from the north end

    def addition(a, b, foot, top):
        length, u, n = side(a, b)
        flat = lambda t0, t1, z0, z1, tile: f.flat(
            [(along(a, u, n, t), z) for t, z in ((t0, z0), (t1, z0), (t1, z1), (t0, z1))], tile)
        north, east = n[1] > .9, n[0] > .9
        start, slot, corner = 0, None, None
        slits = [(s, s + 1.15) for k in range(int(length // 5.2) + 1) for s in (k * 5.2 + 1.3, k * 5.2 + 3.4)]
        if north:
            start = 394.08 - a[0]
            slot, corner = (12.9, 16.3), (.4, 5.2)
            rows = [[], [], [(6.0, 7.3), (17.5, 18.7), (21.0, 22.2)], [(6.0, 7.3), (17.5, 18.7), (21.0, 22.2)]]
        elif east:
            slot = (length - 52.0, length - 48.4)
            hidden = [(length - e - .4, length - s + .4) for s, e in PROJECTING]
            clear = [w for w in slits if not any(w[1] > s and w[0] < e for s, e in hidden)]
            corner = (length - 6.0, length - .4)
            rows = [[w for w in clear if w[1] < corner[0] - .5], clear, slits, slits]
        else:
            rows = [slits] * 4
        flat(0, length, foot, max(foot, .7), "taupe") if foot < .7 else None
        whole = slot and [(max(0, slot[0] - start), min(length, slot[1] - start))]  # may run on past a neighbour
        if whole and whole[0][1] - whole[0][0] < .3:
            whole = None
        pieces = [(0, whole[0][0]), (whole[0][1], length)] if whole else [(0, length)]
        for z0, z1 in zip([4.6, 8.7, 13.1, 17.1], [5.5, 9.8, 13.9, top]):
            for t0, t1 in pieces if 5 < z0 < 17 and not (east and z0 < 9) else [(0, length)]:
                if z1 > foot:
                    flat(t0, t1, max(z0, foot), z1, "paving")
        for k, (z0, z1) in enumerate(STOREYS):
            if z0 < foot:
                continue
            tall = whole and k >= (2 if east else 1)
            spans = clipped(rows[k], start, start + length)
            if tall:
                spans = [w for w in spans if w[1] < whole[0][0] - .3 or w[0] > whole[0][1] + .3] + whole
            glazed = clipped([corner], start, start + length) if corner and k == 0 else []
            t = 0
            for s, e in sorted(spans + glazed):
                f.wall(along(a, u, n, t), along(a, u, n, s), z0, z1, "stone")
                t = e
                if (s, e) in (whole or []):
                    continue
                p, q = along(a, u, n, s), along(a, u, n, e)
                c, d = f.niche(p, q, z0, z1, .22, tile="ink", floor="paving", ceiling="ink")
                dark_glass(f, c, d, z0, z1, 1 if e - s < 2 else 3, 1 if e - s < 2 else 2)
            f.wall(along(a, u, n, t), b, z0, z1, "stone")
        if whole:
            s, e = whole[0]
            z0 = LEVELS[4] if east else LEVELS[2]
            dark_glass(f, along(a, u, n, s), along(a, u, n, e), z0, 17.1, max(1, round((e - s) / 1.1)), 4 if east else 6)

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
    f.box(370.6, -106, 387.5, -82, 18.3, 24.2, "silver", collide=False)
    f.box(376, -130.0 + 1.2, 381, -121, 18.3, 22.0, "silver", collide=False)

    # Two-storey bays standing out from the addition's long east side.
    face = lambda t: along((394.08, -55.63), (-.0144, -.9999), (.9999, -.0144), t)
    for s, e in PROJECTING:
        a, b = face(e), face(s)
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, 1.1), along(b, u, n, 0, 1.1)
        for p, q in ((a, c), (c, d), (d, b)):
            f.wall(p, q, .7, 9.5, "stucco")
            f.wall(p, q, BASE, .7, "taupe", scale=9)
        f.flat([(c, 9.5), (d, 9.5), (b, 9.5), (a, 9.5)], "paving")
        f.solid(ccw([a, c, d, b]), BASE + .4, 9.5)
        for z0, z1 in ((.9, 4.4), (5.5, 8.6)):
            for t in (.9, e - s - 2.0):
                dark_glass(f, along(c, u, n, t), along(c, u, n, t + 1.1), z0, z1, 1, 1, out=.02)

    # Glass upper floor on round columns, open below as the way into the courtyard.
    raised = ccw([(338.91, -39.24), (338.78, -46.85), (341.52, -47.35), (357.21, -50.2), (357.6, -55.02), (379.82, -55.2),
                  (379.88, -44.93)])
    UNDER, SILL, HEAD, TOP = 4.9, 5.8, 8.9, 10.2
    for a, b in edges(raised):
        length, u, n = side(a, b)
        if a[0] < 340 and b[0] < 340 or a[1] < -54 and b[1] < -54:
            continue  # against the older building and the stone block
        spans = []
        if length > 40:  # north face, from the corner by the stone block
            spans = [(.3, 11.6), (18.5, 35.4)]
        elif n[0] > .9 or length > 14:
            spans = [(.9, length - .3)]
        f.wall(a, b, UNDER, SILL, "paving", scale=20)
        t = 0
        for s, e in spans:
            f.wall(along(a, u, n, t), along(a, u, n, s), SILL, HEAD, "stucco")
            dark_glass(f, along(a, u, n, s), along(a, u, n, e), SILL, HEAD, round((e - s) / 1.25), 1, out=-.12)
            t = e
        f.wall(along(a, u, n, t), b, SILL, HEAD, "stucco")
        f.wall(a, b, HEAD, TOP, "paving", scale=20)
    f.slab(raised, UNDER, "soffit", down=True)
    f.slab(raised, TOP, "roof")
    f.solid(raised, UNDER, TOP)
    front = lambda t, d: along((379.88, -44.93), (-.9905, .1376), (.1376, .9905), t, -d)
    for t, d in [(1.0 + 5.55 * k, 1.0) for k in range(8)] + [(24.5, 5.6), (30.5, 5.6), (36.0, 5.6)]:
        m.post(front(t, d), UNDER, .3, "concrete", 10)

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

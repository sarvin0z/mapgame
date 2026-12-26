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


def entrances(f, shown, frame, reach=1.6, own=(), grade=False):
    """A framed pair of doors where the map has an entrance on one of the walls, except `own` points.

    With `grade` each door stands at the ground outside it, not at the building's seat.
    """
    used = []
    for x, y, kind, _ in CAMPUS_ENTRANCES:
        if kind == "emergency" or not shown or any(math.dist((x, y), q) < 1 for q in own):
            continue
        a, b = min(shown, key=lambda e: f.m.segment_distance((x, y), *e))
        length, u, n = side(a, b)
        if f.m.segment_distance((x, y), a, b) > reach or length < 3 or any(math.dist((x, y), q) < 3 for q in used):
            continue
        used.append((x, y))
        s = min(length - 1.5, max(1.5, sum(((x, y)[k] - a[k]) * u[k] for k in range(2))))
        p, q = along(a, u, n, s - 1.4), along(a, u, n, s + 1.4)
        c, d = along(p, u, n, 0, .3), along(q, u, n, 0, .3)
        z = f.m.ground(along(a, u, n, s, .5)) if grade else 0
        for v, w in ((p, c), (c, d), (d, q)):
            f.wall(v, w, BASE, z + 3.0, frame)
        f.flat([(c, z + 3.0), (d, z + 3.0), (q, z + 3.0), (p, z + 3.0)], frame)
        f.doors(along(a, u, n, s, .3), u, n, z=z + .03, width=2.0, out=.04, height=2.45)


def dark_glass(f, a, b, z0, z1, columns, rows=1, out=0.0, gap=.07, tile="curtain"):
    """Bronze-framed glazing: one dark backing with plain panes just in front of it."""
    length, u, n = side(a, b)
    at = lambda t, d: along(a, u, n, t, out + d)
    f.flat([(at(0, 0), z0), (at(length, 0), z0), (at(length, 0), z1), (at(0, 0), z1)], "ink")
    for i in range(columns):
        l, r = at(length * i / columns + gap, .025), at(length * (i + 1) / columns - gap, .025)
        for j in range(rows):
            lo, hi = z0 + (z1 - z0) * j / rows + gap, z0 + (z1 - z0) * (j + 1) / rows - gap
            # The middle of one painted pane, clear of its frame.
            f.m.quad(tile, [(l, lo), (r, lo), (r, hi), (l, hi)], ((.29, .4), (.46, .4), (.46, .6), (.29, .6)))


def clipped(spans, start, end):
    """Openings that fall wholly inside one length of wall, measured from its start."""
    return sorted((s - start, e - start) for s, e in spans if s > start + .1 and e < end - .1)


# ---------------------------------------------------------------------- Naveen Jindal School of Management
def jindal(m):
    """Round white hall in front of a four-storey limestone wing.

    The 2013 photo shows the south-west corner. Every block and roof height is from the 2018 scan.
    Sides without a photograph repeat the wing's windows.
    The 2014 addition on the east is from a photos of its two east corners.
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
            return dark_glass(f, a, b, .1, 4.9, max(1, round(length / 1.9)), 2, tile="storefront")
        levels = [z for z in floors[top] if z[0] > foot + .3]
        spans = bays(length, 3.5, 1.35, 1.0) if length > 5 else []
        high = (top - 4.8, top - 2.2) if spans and top > 7 and top - 4.8 > foot + .3 else None
        if not spans or not levels and not high:
            return f.wall(a, b, foot, top, "stone")
        z = foot
        if levels:  # stone piers with one deep bay between each pair, white panels between its windows
            z0, z = levels[0][0], levels[-1][1]
            f.wall(a, b, foot, z0, "stone")
            t = 0
            for s, e in spans:
                f.wall(along(a, u, n, t), along(a, u, n, s), z0, z, "stone")
                f.niche(along(a, u, n, s), along(a, u, n, e), z0, z, .5, tile="soffit", floor="white")
                for k, (lo, hi) in enumerate(levels):
                    window(a, u, n, s, e, lo, hi, .5)
                    if k:
                        ledge(a, u, n, s, e, levels[k - 1][1], lo, -.5, -.2)
                ledge(a, u, n, s - .1, e + .1, z0 - .2, z0, 0, .12)
                t = e
            f.wall(along(a, u, n, t), b, z0, z, "stone")
        if not high:
            return f.wall(a, b, z, top, "stone")
        # Top floor: windows between white piers, under a thin white sunshade on brackets.
        z0, z1 = high
        first, last = spans[0][0], spans[-1][1]
        f.wall(a, b, z, z0, "stone")
        f.wall(a, along(a, u, n, first), z0, z1, "stone")
        f.wall(along(a, u, n, last), b, z0, z1, "stone")
        f.wall(a, b, z1, top, "stone")
        for k, (s, e) in enumerate(spans):
            f.niche(along(a, u, n, s), along(a, u, n, e), z0, z1, .4, tile="white", floor="white", ceiling="white")
            window(a, u, n, s, e, z0, z1, .4, rows=1)
            if k:
                c, d = along(a, u, n, spans[k - 1][1]), along(a, u, n, s)
                f.flat([(c, z0), (d, z0), (d, z1), (c, z1)], "white")
        z = z1 + .25
        p, q, c, d = (along(a, u, n, t, o) for t, o in ((.5, 0), (length - .5, 0), (.5, 1.25), (length - .5, 1.25)))
        f.flat([(c, z), (d, z), (d, z + .16), (c, z + .16)], "white")
        f.flat([(c, z + .16), (d, z + .16), (q, z + .16), (p, z + .16)], "white")
        f.flat([(p, z), (q, z), (d, z), (c, z)], "white")
        for t in [first - .4] + [(x[1] + y[0]) / 2 for x, y in zip(spans, spans[1:])] + [last + .4]:
            f.plate(along(a, u, n, t), u, n, z - .12, z, 1.15, .1, "white", cut=-.3)

    def ledge(a, u, n, s, e, z0, z1, back, front, tile="white"):
        """A panel or sill standing out from `back` to `front`, with its top and underside."""
        p, q = along(a, u, n, s, back), along(a, u, n, e, back)
        c, d = along(a, u, n, s, front), along(a, u, n, e, front)
        f.flat([(c, z0), (d, z0), (d, z1), (c, z1)], tile)
        f.flat([(c, z1), (d, z1), (q, z1), (p, z1)], tile)
        f.flat([(p, z0), (q, z0), (d, z0), (c, z0)], tile)

    def window(a, u, n, s, e, z0, z1, depth, rows=2):
        """Two panes wide, with a real post between them. Uses part of the painted glazing."""
        p, q = along(a, u, n, s, -depth), along(a, u, n, e, -depth)
        f.m.quad("curtain", [(p, z0), (q, z0), (q, z1), (p, z1)], ((0, 0), (.5, 0), (.5, rows / 3), (0, rows / 3)))
        t = (s + e) / 2
        ring = [along(a, u, n, *k) for k in ((t - .06, -depth), (t - .06, .14 - depth), (t + .06, .14 - depth), (t + .06, -depth))]
        for c, d in zip(ring, ring[1:]):
            f.flat([(c, z0), (d, z0), (d, z1), (c, z1)], "white")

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
# East side, in metres from its south end (photo 9; the last 15 m repeat the first).
    PROJECTING = [(3.0, 11.5), (14.9, 23.0), (27.2, 35.5), (39.0, 47.3), (51.0, 58.9)]
    THIRD_ROW = [(2.2, 3.3), (4.9, 6.0), (7.1, 9.4), (10.8, 12.0), (14.5, 15.6), (17.1, 18.2), (26.4, 27.5),
                   (29.0, 30.1), (31.2, 33.4), (34.8, 35.8), (38.3, 39.3), (40.8, 41.8), (42.9, 45.0),
                   (46.5, 47.5), (49.9, 50.9), (61.8, 62.9), (64.5, 65.6), (66.7, 69.0), (70.4, 71.6)]
    FOURTH_ROW = [(1.0, 3.3), (4.9, 6.0), (7.1, 8.2), (10.8, 11.9), (13.2, 14.4), (15.9, 16.9), (25.2, 27.4),
                   (28.9, 30.0), (31.1, 32.2), (34.7, 35.8), (37.1, 39.2), (40.8, 41.8), (42.9, 44.0),
                   (46.5, 47.5), (48.8, 50.9), (60.6, 62.9), (64.5, 65.6), (66.7, 67.8), (70.4, 71.5)]

    def addition(a, b, foot, top):
        length, u, n = side(a, b)
        flat = lambda t0, t1, z0, z1, tile: f.flat(
            [(along(a, u, n, t), z) for t, z in ((t0, z0), (t1, z0), (t1, z1), (t0, z1))], tile)
        north, east, south = n[1] > .9, n[0] > .9, n[1] < -.9
        start, slot, corner, low = 0, None, None, 9  # low: first storey of the tall window
        slits = [(s, s + 1.15) for k in range(int(length // 5.2) + 1) for s in (k * 5.2 + 1.3, k * 5.2 + 3.4)]
        if north:
            start = 394.08 - a[0]
            slot, corner, low = (12.9, 16.3), (.4, 5.2), 1
            rows = [[], [], [(6.0, 7.3), (17.5, 18.7), (21.0, 22.2)], [(6.0, 7.3), (17.5, 18.7), (21.0, 22.2)]]
        elif east:
            slot, corner, low = (19.4, 24.0), (length - 6.0, length - .4), 2
            rows = [[], [(23.4, 24.4), (length - 12.6, length - 11.5), (length - 6.6, length - 5.5)], THIRD_ROW,
                    FOURTH_ROW]
        elif south:
            slot, low = (length - 16.0, length - 12.6), 0
            rows = [[(length - e, length - s) for s, e in spans] for spans in (
                (), ((6.0, 7.1), (10.5, 11.7), (17.6, 18.8)), ((6.0, 7.1), (9.3, 10.4), (18.9, 20.1)),
                ((6.0, 7.1), (10.5, 11.7), (18.9, 20.1)))]
        else:
            rows = [slits] * 4
        flat(0, length, foot, max(foot, .7), "taupe") if foot < .7 else None
        whole = slot and [(max(0, slot[0] - start), min(length, slot[1] - start))]  # may run on past a neighbour
        if whole and whole[0][1] - whole[0][0] < .3:
            whole = None
        pieces = [(0, whole[0][0]), (whole[0][1], length)] if whole else [(0, length)]
        low = low if whole else 3
        for z0, z1 in zip([4.6, 8.7, 13.1, 17.1], [5.5, 9.8, 13.9, top]):
            for t0, t1 in pieces if STOREYS[low][1] <= z0 < 17 else [(0, length)]:
                if z1 > foot and t1 - t0 > .1:
                    lo = max(z0, foot)
                    s, e = t0 - (.08 if t0 == 0 else 0), t1 + (.08 if t1 == length else 0)  # corners meet
                    ledge(a, u, n, s, e, lo, z1, 0, .08, "paving")
                    for t, (d0, d1) in ((s, (0, .08)), (e, (.08, 0))):
                        p, q = along(a, u, n, t, d0), along(a, u, n, t, d1)
                        f.flat([(p, lo), (q, lo), (q, z1), (p, z1)], "paving")
        for k, (z0, z1) in enumerate(STOREYS):
            if z0 < foot:
                continue
            tall = whole and k >= low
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
            z0 = STOREYS[low][0]
            dark_glass(f, along(a, u, n, s), along(a, u, n, e), z0, 17.1, max(1, round((e - s) / 1.1)), 7 - 2 * low if low else 8)

    shown = massing(f, blocks, walls)
    entrances(f, shown, "white", own=((393.36, -105.55), (378.38, -129.76)))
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
    face = lambda t, d=0: along((393.01, -129.95), (.0144, .9999), (.9999, -.0144), t, d)
    for s, e in PROJECTING:
        a, b = face(s), face(e)
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, 1.1), along(b, u, n, 0, 1.1)
        for p, q in ((a, c), (c, d), (d, b)):
            f.wall(p, q, .7, 9.5, "stucco")
            f.wall(p, q, BASE, .7, "taupe", scale=9)
        f.prism(ccw([face(s - .12), face(s - .12, 1.24), face(e + .12, 1.24), face(e + .12)]), 9.2, 9.5, "paving",
                roof="paving", collide=False, bottom=True, soffit="paving")
        f.solid(ccw([a, c, d, b]), BASE + .4, 9.5)
        for z0, z1 in ((.9, 4.4), (5.5, 8.6)):
            dark_glass(f, along(c, u, n, 5.3), along(c, u, n, 6.4), z0, z1, 1, 1, out=.02)
            for p, q in ((a, c), (d, b)):
                _, v, w = side(p, q)
                dark_glass(f, along(p, v, w, .3), along(p, v, w, .8), z0, z1, 1, 1, out=.02)
    for t in (13.2, 37.2, 61.0):  # rainwater pipes
        ring = [face(t, .02), face(t, .22), face(t + .2, .22), face(t + .2, .02)]
        for a, b in list(zip(ring, ring[1:])):
            f.flat([(a, .1), (b, .1), (b, 17.4), (a, 17.4)][::-1], "white")
        f.prism(ccw([face(t - .3), face(t - .3, .5), face(t + .5, .5), face(t + .5)]), 17.4, 18.0, "white",
                roof="white", collide=False, bottom=True, soffit="white")
    # Side door under a thin canopy, and the doors at the foot of the south stair window.
    ring = ccw([face(23.2), face(23.2, 1.7), face(27.1, 1.7), face(27.1)])
    f.prism(ring, 3.55, 3.75, "white", roof="white", collide=False, bottom=True, soffit="white")
    f.doors(face(24.5 + .5), (.0144, .9999), (.9999, -.0144), z=.03, width=1.9, out=.05, height=2.45)
    f.doors((378.72, -129.77), (.9999, -.0131), (-.0131, -.9999), z=.03, width=1.9, out=.08, height=2.45)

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
            dark_glass(f, along(a, u, n, s), along(a, u, n, e), SILL, HEAD, round((e - s) / 1.25), 1, out=-.12, tile="storefront")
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
        f.letters(text, ((x0 + x1) / 2, y - .32), (0, -1), z, .36, width, "ink", sign=True)
    f.ramps()


# ---------------------------------------------------------------------- Charles and Nancy Davidson Building
def davidson(m):
    """Metal-and-glass upper floor overhanging a smooth stone base, round a closed courtyard.

    Newer than the laser scan. Sizes are measured from the August 2026 photo of the south-west corner,
    scaled so the stone base stands on the mapped outline. The other sides repeat the ones it shows.
    """
    f = Forms(m)
    # Metres east and north of the base's south-west corner, along the building's own axes.
    at = lambda e, n: (404.14 + .99991 * e + .01355 * n, -128.42 - .01355 * e + .99991 * n)
    F = m.ground(at(0, 0)) + .05  # ground floor, level with the ground beside the base
    SILL, HEAD, UNDER, TOP, BLOCK = F + 4.12, F + 6.84, F + 7.57, F + 14.07, F + 9.3
    E, N, INNER, SOUTH, NORTH = 70.8, 71.1, 48.68, -15.17, 84.9
    ring = lambda e0, n0, e1, n1: [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]
    court = ring(14.45, 22.4, 49.55, 50.1)
    PAIR = ((.257, .035), (.737, .035), (.737, .965), (.257, .965))    # two panes of the blue glazing
    TRIPLE = ((.737, .035), (.095, .035), (.095, .5), (.737, .5))      # two wide panes and a narrow one

    def face(a, b):
        length, u, n = side(a, b)

        def flat(t0, t1, z0, z1, tile, out=0.0, uv=None):
            p, q = along(a, u, n, t0, out), along(a, u, n, t1, out)
            pts = [(p, z0), (q, z0), (q, z1), (p, z1)]
            m.quad(tile, pts, uv) if uv else f.flat(pts, tile)
        return length, u, n, flat

    def upper(a, b, first=.35, fins=True):
        length, u, n, flat = face(a, b)
        f.wall(a, b, UNDER, TOP, "silver", scale=6.5)
        pitch = 2.73
        for k in range(int((length - first - 1.8) // pitch) + 1):
            t = first + k * pitch
            flat(t, t + 1.76, UNDER + .12, TOP - 1.05, "blue", .03, PAIR)
            for s in (t + .88, t + 1.8) if fins else ():
                l, r = s - .05, s + .05
                flat(l, r, UNDER + .1, TOP - .1, "steel", .24)
                for v, w in (((l, 0), (l, .24)), ((r, .24), (r, 0))):
                    f.flat([(along(a, u, n, *v), UNDER + .1), (along(a, u, n, *w), UNDER + .1),
                            (along(a, u, n, *w), TOP - .1), (along(a, u, n, *v), TOP - .1)], "steel")

    def joints(flat, t0, t1, z0, z1, step=1.4):
        z = z0
        while z < z1 - .3:
            flat(t0, t1, z, z + .035, "soffit", .012)
            z += step

    def base(a, b, top, first=1.0, last=None, deep=False):
        """Smooth stone with a wide window in every bay and a narrow slit below its left edge."""
        length, u, n, flat = face(a, b)
        stop = length if last is None else last
        starts = [first + 2.81 * k for k in range(int((stop - first - 2.3) // 2.81) + 1)]
        plain = lambda t0, t1, z0, z1: flat(t0, t1, z0, z1, "roof")
        plain(0, stop, BASE, SILL)
        joints(flat, 0, stop, F + 1.35, SILL)
        for t in starts:
            flat(t, t + .37, F + .14, SILL, "blue", .03, ((.3, .1), (.45, .1), (.45, .45), (.3, .45)))
        if not deep:
            plain(0, stop, SILL, top)
            for t in starts:
                flat(t, t + 2.24, SILL, HEAD, "blue", .03, TRIPLE)
            return
        plain(0, stop, HEAD, top)
        t = 0
        for s in starts:
            plain(t, s, SILL, HEAD)
            c, d = f.niche(along(a, u, n, s), along(a, u, n, s + 2.24), SILL, HEAD, .25, tile="soffit", floor="roof")
            m.quad("blue", [(c, SILL), (d, SILL), (d, HEAD), (c, HEAD)], TRIPLE)
            t = s + 2.24
        plain(t, stop, SILL, HEAD)

    # ---- stone base
    GLASS = 35.46
    base(at(0, 0), at(INNER, 0), UNDER, 1.14, GLASS, deep=True)
    dark_glass(f, at(GLASS, 0), at(INNER, 0), BASE, UNDER, 8, 2, tile="storefront")
    _, u, n = side(at(0, 0), at(1, 0))
    f.doors(at(41.9, 0), u, n, z=F + .03, width=2.0, out=.08, height=2.45)
    # West side: dark corner glazing over brown slats, then stone behind the glass link.
    a, b = at(0, N), at(0, 0)
    length, u, n, flat = face(a, b)
    SLATS = 11.5
    base(a, b, UNDER, 1.0, length - SLATS)
    flat(length - SLATS, length, BASE, SILL, "taupe")
    for k in range(7):
        flat(length - SLATS, length - .25, F + .35 + k * .54, F + .5 + k * .54, "ink", .012)
    flat(length - .25, length, BASE, SILL, "roof", .015)
    dark_glass(f, along(a, u, n, length - SLATS), b, SILL, HEAD, 6, tile="storefront")
    flat(length - SLATS, length, HEAD, UNDER, "roof")
    base(at(E, 0), at(E, N), UNDER)
    base(at(INNER, N), at(0, N), UNDER)
    f.solid(ring(0, 0, E, N), BASE + .4, UNDER)

    # ---- metal upper floor
    box = ring(-2.45, -5.5, E, N)
    for i, (a, b) in enumerate(edges(box)):
        upper(a, b)
    for a, b in edges(court[::-1]):
        base(a, b, UNDER)
        upper(a, b, fins=False)
    f.coping(box, TOP - .14, .14, "steel", back=TOP - .5)
    f.slab(box, TOP - .5, "roof", holes=[court])
    lip = [at(-2.45, -5.5), at(E, -5.5), at(E, 0), at(0, 0), at(0, N), at(-2.45, N)]
    f.slab(lip, UNDER, "rail", down=True)
    f.solid(box, UNDER, TOP)
    for k in range(9):  # recessed lights in the overhang
        for e, w in ((1.5 + 4.2 * k, -1.5), (1.5 + 4.2 * k, -4.1)):
            c = [at(e, w), at(e, w + .22), at(e + .22, w + .22), at(e + .22, w)]
            f.flat([(p, UNDER - .015) for p in c], "white")

    # ---- plain stone blocks at the two east corners; the south one carries the roof terrace
    a, b, c, d = at(INNER, 0), at(INNER, SOUTH), at(E, SOUTH), at(E, 0)
    for p, q in ((a, b), (b, c), (c, d)):
        length, u, n, flat = face(p, q)
        flat(0, length, BASE, BLOCK, "roof")
        joints(flat, 0, length, F + 1.35, BLOCK)
        if (p, q) == (b, c):
            for k in range(5):
                t = 6.6 + 3.03 * k
                flat(t, t + .36, F + 5.6, BLOCK - .3, "ink", .03)
                l, r = along(p, u, n, t + .05), along(p, u, n, t + .31)
                L, R = along(l, u, n, 0, 1.2), along(r, u, n, 0, 1.2)
                for z, pts in ((BLOCK - .02, (l, r, R, L)), (BLOCK + .1, (L, R, r, l))):
                    f.flat([(v, z) for v in pts], "rail")
                for v, w in ((l, L), (L, R), (R, r)):
                    f.flat([(v, BLOCK - .02), (w, BLOCK - .02), (w, BLOCK + .1), (v, BLOCK + .1)], "rail")
            flat(length - 1.6, length, F + 5.6, BLOCK - .1, "blue", .03, PAIR)
        elif (p, q) == (c, d):
            flat(0, 3.2, F + 5.6, BLOCK - .1, "blue", .03, PAIR)
    south = [a, b, c, d]
    f.coping([b, c, d, a], BLOCK - .1, .1, "roof", back=BLOCK - .6)
    f.slab(south, BLOCK - .6, "concrete")
    f.solid(south, BASE + .4, BLOCK)
    # Rail round the terrace.
    line = [at(INNER + .5, -5.5), at(INNER + .5, SOUTH + .8), at(E - .5, SOUTH + .8), at(E - .5, -5.5)]
    for p, q in zip(line, line[1:]):
        length, u, n, flat = face(p, q)
        back = lambda t0, t1, z0, z1: f.flat([(along(p, u, n, t, -.03), z) for t, z in
                                              ((t1, z0), (t0, z0), (t0, z1), (t1, z1))], "steel")
        for draw in (lambda *v: flat(*v, "steel"), back):
            draw(0, length, BLOCK + .95, BLOCK + 1.03)
            for k in range(int(length // 2) + 1):
                draw(k * 2, k * 2 + .07, BLOCK - .6, BLOCK + .95)
    # Slatted steel pergola against the upper floor.
    e0, e1, n0, n1, z = INNER + .6, INNER + 8.4, -11.6, -5.5, F + 12.6
    for k in range(13):
        s = n0 + (n1 - n0) * k / 12.5
        p, q, r, t = at(e0, s), at(e1, s), at(e1, s + .16), at(e0, s + .16)
        f.flat([(p, z), (q, z), (q, z + .22), (p, z + .22)], "rail")
        f.flat([(r, z), (t, z), (t, z + .22), (r, z + .22)], "rail")
        f.flat([(t, z), (r, z), (q, z), (p, z)], "rail")
        f.flat([(p, z + .22), (q, z + .22), (r, z + .22), (t, z + .22)], "steel")
    for e in (e0 + .8, e1 - .8):
        x, y = at(e, n0 + .8)
        f.box(x - .08, y - .08, x + .08, y + .08, BLOCK - .6, z, "steel", roof=None, collide=False)

    north = ring(INNER, N, E, NORTH)
    for p, q in edges(north)[1:]:
        base(p, q, BLOCK)
    f.coping(north, BLOCK - .1, .1, "roof", back=BLOCK - .5)
    f.slab(north, BLOCK - .5, "roof")
    f.solid(north, BASE + .4, BLOCK)

    # ---- entrance canopy, carrying the overhang's soffit forward
    f.prism(ring(34.7, -12.8, 43.9, -5.5), UNDER, UNDER + .65, "roof", roof="roof", bottom=True, soffit="rail")

    # ---- glass link to the Jindal School, clear of the ground
    z0, z1 = F + 2.6, F + 7.1
    link = ring(-9.75, 13.4, 0, 18.4)
    for p, q in (link[:2], link[2:]):
        dark_glass(f, p, q, z0, z1, 7, 2, tile="curtain")
    f.slab(link, z1, "roof")
    f.slab(link, z0, "rail", down=True)
    f.solid(link, z0, z1)
    f.ramps()


# ---------------------------------------------------------------------- Bioengineering and Sciences Building
def outside_stair(f, F, low, top, stone):
    """The laboratory wing's open steel stair, beside a tall stone frame with sky through it."""
    f.box(58.6, 664.3, 60.4, 665.9, BASE, F + 18.3, stone, roof=None)
    f.box(58.6, 657.6, 60.4, 665.9, F + 18.3, top, stone, roof="trim", bottom=True, soffit=stone)
    f.box(58.6, 655.5, 60.4, 657.6, low, top, stone, roof="trim", collide=False)

    def both(points, tile):
        f.flat(points, tile)
        f.flat(points[::-1], tile)

    def rail(p, q, closed=False):
        """A guard from p to q, each (x, y, floor height): a solid panel, or two bars and end posts."""
        def band(z0, z1):
            both([((p[0], p[1]), p[2] + z0), ((q[0], q[1]), q[2] + z0), ((q[0], q[1]), q[2] + z1),
                  ((p[0], p[1]), p[2] + z1)], "trim")
        if closed:
            return band(0, 1.05)
        for z in (.35, .68, 1.0):
            band(z, z + .07)
        length = math.dist(p[:2], q[:2])
        count = max(1, round(length / 1.3))
        for k in range(count + 1):
            t = (length - .06) * k / count / length
            a, b = (tuple(i + (j - i) * v for i, j in zip(p, q)) for v in (t, t + .06 / length))
            both([(a[:2], a[2]), (b[:2], b[2]), (b[:2], b[2] + 1.0), (a[:2], a[2] + 1.0)], "trim")

    def slab(x0, x1, y0, z0, y1, z1, thick=.38):
        """A flight or landing between y0 and y1, sloping from z0 to z1."""
        if y1 < y0:
            y0, z0, y1, z1 = y1, z1, y0, z0
        f.flat([((x0, y0), z0), ((x1, y0), z0), ((x1, y1), z1), ((x0, y1), z1)], "rail")
        f.flat([((x0, y1), z1 - thick), ((x1, y1), z1 - thick), ((x1, y0), z0 - thick), ((x0, y0), z0 - thick)], "rail")
        f.flat([((x1, y0), z0 - thick), ((x1, y1), z1 - thick), ((x1, y1), z1), ((x1, y0), z0)], "trim")
        f.flat([((x0, y1), z1 - thick), ((x0, y0), z0 - thick), ((x0, y0), z0), ((x0, y1), z1)], "trim")

    west, middle, east = 60.45, 61.7, 62.95
    wall, inner, outer, end = 658.2, 660.4, 664.3, 666.0
    levels = [f.m.ground((62.3, inner)) + .03, F + 2.55, F + 5, F + 7.5, F + 10, F + 12.45, F + 15]
    for k, (z0, z1) in enumerate(zip(levels, levels[1:])):
        if k % 2 == 0:  # out along the east side to a half landing
            slab(middle, east, inner, z0, outer, z1)
            rail((east, inner, z0), (east, outer, z1))
            slab(west, east, outer, z1, end, z1)
            f.flat([((east, end), z1 - .38), ((west, end), z1 - .38), ((west, end), z1), ((east, end), z1)], "trim")
            rail((east, outer, z1), (east, end, z1))
            rail((east, end, z1), (west, end, z1), closed=True)
        else:  # and back to a door
            slab(west, middle, outer, z0, inner, z1)
            rail((middle, outer, z0), (middle, inner, z1))
            slab(west, east, wall, z1, inner, z1)
            f.flat([((east, inner), z1 - .38), ((west, inner), z1 - .38), ((west, inner), z1), ((east, inner), z1)], "trim")
            rail((east, wall, z1), (east, inner, z1))
            if z1 < low - 2.5:
                f.doors((61.6, 658.19), (-.992, -.125), (-.125, .992), z=z1 + .02, width=1.1, out=.05, height=2.2)
    rail((east, inner, levels[-1]), (middle, inner, levels[-1]), closed=True)
    f.solid([(west, inner), (east, inner), (east, end), (west, end)], BASE, F + 5)


def bioengineering(m):
    """White ruled stone frames round blue laboratory glazing, under a thin projecting roof.

    Blocks and roof heights are from the 2018 scan. Openings are measured from photos of both front
    corners and the north-east corner, with the cameras solved from the scan. The west side and
    most of the courtyard repeat them.
    """
    f = Forms(m)
    F = .7 - m.site.base  # the scan's 212.0 m, the ground along the front
    STONE, GLASS = "ruled", "lab"
    TOP, LOW, ROOF = F + 21.5, F + 16.6, F + 25.3
    LAB = [18.05, 17.3, 13.2, 12.3, 8.25, 7.5]
    blocks = {
        "body": ([(-36.7, 618.9), (57, 618.9), (57, 636.5), (48, 636.5), (48, 640), (-36.7, 640)], TOP),
        "attic": ([(-34, 614.9), (64.1, 614.9), (64.1, 635), (-34, 635)], ROOF - .6),
        "hall": ([(50.3, 613), (64.1, 613), (64.1, 616), (50.3, 616)], ROOF - .6),
        "front": ([(-19, 609.7), (50.3, 609.7), (50.3, 614.9), (-19, 614.9)], TOP),
        "pier": ([(44.7, 604.6), (50.3, 604.6), (50.3, 609.7), (44.7, 609.7)], F + 18.6),
        "east": ([(64.1, 608.6), (86.4, 608.6), (83.4, 634.5), (57, 634.5), (57, 616), (64.1, 616)], TOP),
        "podium": ([(67.1, 602.8), (91.9, 602.8), (89.3, 626.3), (84.4, 626.3), (86.4, 608.6), (67.1, 608.6)], F + 6.1),
        "ne": ([(84.4, 626.3), (88.4, 626.3), (84.93, 657.47), (79.94, 657.05), (79.48, 660.26), (63.01, 658.37),
                (58.5, 657.8), (53.88, 657.38), (55.9, 634.5), (83.4, 634.5)], LOW),
        "ne plant": ([(58.6, 640), (80.5, 640), (80.5, 655.5), (58.6, 655.5)], TOP),
        "blade": ([(79.5, 655.5), (80.5, 655.5), (80.4, 660.45), (79.4, 660.35)], TOP),
        "nw": ([(-41.1, 634), (-36.7, 634), (-9.6, 634), (-9.6, 664.85), (-40.4, 665.08)], LOW),
        "nw plant": ([(-35.3, 640), (-12.6, 640), (-12.6, 663.6), (-35.3, 663.6)], TOP),
    }
    blocks = {k: (ccw(r), top) for k, (r, top) in blocks.items()}

    def panes(a, b, levels, bay=3.3):
        for z0, z1 in zip(levels, levels[1:]):
            f.glass(a, b, z0, z1, GLASS, bay)

    def plate(a, b, z, depth, thick=.12, tile="rail", back=0.0):
        """A sunshade: a long thin shelf standing out from a wall."""
        _, u, n = side(a, b)
        p, q, c, d = (along(v, u, n, 0, o) for v, o in ((a, back), (b, back), (a, depth), (b, depth)))
        f.flat([(c, z), (d, z), (d, z + thick), (c, z + thick)], tile)
        f.flat([(c, z + thick), (d, z + thick), (q, z + thick), (p, z + thick)], tile)
        f.flat([(p, z), (q, z), (d, z), (c, z)], tile)

    def fin(a, b, t, z0, z1, depth, thick=.16, tile="trim"):
        _, u, n = side(a, b)
        at = lambda s, o: along(a, u, n, t + s * thick / 2, o)
        for p, q in ((at(-1, 0), at(-1, depth)), (at(-1, depth), at(1, depth)), (at(1, depth), at(1, 0))):
            f.flat([(p, z0), (q, z0), (q, z1), (p, z1)], tile)

    def cut(a, b, foot, top, s, e, z0, z1, levels, bay=3.3, depth=.4):
        """Stone wall with one large glazed opening. Returns the ends of the opening on the wall."""
        length, u, n = side(a, b)
        p, q = along(a, u, n, s), along(a, u, n, e)
        f.wall(a, b, foot, z0, STONE)
        f.wall(a, p, z0, z1, STONE)
        f.wall(q, b, z0, z1, STONE)
        f.wall(a, b, z1, top, STONE)
        c, d = f.niche(p, q, z0, z1, depth, tile="trim", floor="trim", ceiling="trim")
        panes(c, d, [z0] + [z for z in levels if z0 < z < z1] + [z1], bay)
        return p, q

    def grid(p, q, heights, count, z0, z1, depth=.85):
        """The projecting frame of shelves and blades in front of the laboratory windows."""
        for z in heights:
            plate(p, q, F + z, depth)
        for k in range(count + 1):
            fin(p, q, math.dist(p, q) * k / count, F + z0, F + z1, depth)

    def louvres(a, b, foot, top):
        length, u, n = side(a, b)
        p, q = cut(a, b, foot, top, 6.0, 14.3, F + 7.65, F + 18.65, [F + 10.8, F + 15.7], 2.1)
        for z in (18.4, 17.5, 16.65, 15.8, 13.35, 12.5, 11.65, 10.8, 8.4):
            plate(p, q, F + z, .9)

    def laboratory(a, b, foot, top, blades=True):
        """Two storeys of windows in a stone frame, as on the east end."""
        length, u, n = side(a, b)
        count = max(2, round((length - 6.6) / 2.9))
        s = (length - count * 2.9) / 2
        p, q = cut(a, b, foot, top, s, length - s, F + 1.35, F + 14.1, [F + 3.3, F + 8.1, F + 12.9], 2.9)
        if blades:
            grid(p, q, (13.2, 12.5, 8.4, 7.7, 3.6, 2.9), count, 2.9, 13.3)

    def walls(name, a, b, foot, top):
        length, u, n = side(a, b)
        south, east, west = n[1] < -.9, n[0] > .9, n[0] < -.9
        at = lambda t, d=0: along(a, u, n, t, d)
        if name in ("attic", "hall"):
            panes(a, b, [foot] + [F + z for z in (3.0, 8.0, 13.0, 18.0, 21.5) if F + z > foot + .5] + [top], 3.3)
            shelves = ()
            if south and a[1] < 614:  # behind and beside the entrance portal
                shelves = [9.8 + .9 * k for k in range(16)]
            elif south and foot == BASE:
                shelves = (18.1, 17.3, 16.5, 15.65, 13.0, 12.15, 11.35, 10.5, 7.8, 7.0, 6.15, 5.3, 2.85)
            for z in shelves:
                plate(a, b, F + z, .7)
            return
        if name == "front" and south and length > 50:
            # Three storeys of laboratory windows, with open balconies at the west end.
            p, q = cut(a, b, foot, top, 2.0, 57.4, F + .55, F + 18.4, [F + z for z in (2.6, 7.0, 11.8, 17.2)], 3.3)
            c, d = along(p, u, n, 0), along(p, u, n, 4.6)
            for z in (7.0, 11.8):
                f.box(c[0], c[1] - .02, d[0], c[1] + .4, F + z - .45, F + z, "trim", roof="trim", bottom=True,
                      soffit="trim", collide=False)
                plate(c, d, F + z + 1.05, .06, .08, back=.0)
            grid(along(p, u, n, 5.0), q, (18.1, 17.2, 12.4, 11.3, 7.4, 6.7, 3.1), 15, 2.3, 18.2)
            return
        if name == "east" and south:
            s, e = 2.2, length - 1.0
            f.wall(a, at(s), foot, top, STONE)
            f.wall(at(e), b, foot, top, STONE)
            if e - s > 5:
                panes(at(s), at(e), [foot] + [F + z for z in (7.5, 12.4, 17.4)] + [top], 3.2)
                grid(at(s + .4), at(e), LAB, 6, 7.5, 18.15)
            return
        if name == "east" and east and length > 15 or name == "body" and west and length > 14:
            return louvres(a, b, foot, top)
        if name == "ne" and south and length < 6:
            return panes(a, b, [foot, F + 9.5, F + 13, top], 2.1)
        if name == "ne" and n[1] > .9:
            if a[0] > 80:  # stone edge, then glass back to the blade wall
                f.wall(a, at(.65), foot, top, STONE)
                a = at(.65)
            elif b[0] < 54:
                f.wall(at(length - 1.4), b, foot, top, STONE)
                b = at(length - 1.4)
            panes(a, b, [foot] + [F + z for z in (3.3, 7.9, 12.7)] + [top], 3.3)
            if length > 10:
                for t in (1.7, 4.8, 8.0):
                    fin(a, b, t, BASE, F + 12.4, .55, .24)
            return
        if name == "nw" and east and length > 20:  # one tall window low in a plain wall
            cut(a, b, foot, top, 3.0, length - 2.3, F + 1.6, F + 8.2, [F + 4.9], 3.3)
            return
        if name in ("nw", "body") and south and length < 6:  # stone edge, then glass into the corner
            f.wall(a, at(.65), foot, top, STONE)
            levels = [F + z for z in (3, 8, 13, 17.5) if F + z < top - 1]
            return panes(at(.65), b, [foot] + levels + [top], 2.1)
        if name == "podium" and south:
            s, e = 2.5, length - .5
            f.wall(a, at(s), foot, top, STONE)
            f.wall(at(e), b, foot, top, STONE)
            panes(at(s), at(e), [foot, F + 1.1, F + 3.9, top], 3.3)
            for z in (2.45, 3.35):
                plate(at(s + .2), at(e), F + z, .7, .09, "trim")
            for k in range(8):
                fin(at(s + .2), at(e), (e - s - .2) * k / 7, F + 2.45, F + 3.4, .7, .1)
            return
        if name == "podium" and east:
            p, q = cut(a, b, foot, top, 5.3, 19.5, F + 1.1, F + 3.85, [], 3.5)
            for z in (2.6, 3.4):
                plate(p, q, F + z, .7, .09, "trim")
            for k in range(6):
                fin(p, q, math.dist(p, q) * k / 5, F + 2.6, F + 3.45, .7, .1)
            return
        if name in ("ne", "nw") and length > 20:
            return laboratory(a, b, foot, top, blades=name == "ne" and east or name == "nw" and west)
        if name == "body" and n[1] > .9 and length > 20:  # courtyard
            p, q = cut(a, b, foot, top, 3, length - 3, F + 1.3, F + 18.4, [F + 3.3, F + 8.1, F + 13], 3.3)
            count = round(math.dist(p, q) / 4.3)
            for k in range(1, count):
                fin(p, q, math.dist(p, q) * k / count, F + 1.3, F + 16.2, .55, .24)
            return
        f.wall(a, b, foot, top, STONE)

    shown = massing(f, blocks, walls, parapet=1.4, cope="trim")
    entrances(f, shown, "trim", own=((-18.98, 613.06),), grade=True)
    z = m.ground((-20.6, 614))
    f.doors((-20.6, 614.9), (1, 0), (0, -1), z=z + .03, width=2.0, out=.06, height=2.45)

    # Thin roof standing out over the top storey, and the metal blade that carries its west end.
    f.box(-34.35, 612.9, 66.5, 636.6, ROOF - .6, ROOF, "rail", roof="roof", bottom=True, soffit="rail", collide=False)
    f.box(-34.4, 612.9, -33.6, 618.9, BASE, ROOF - .6, "trim", roof=None)

    # Entrance portal: lintel and jamb of the front frame, open to the sky behind.
    f.box(50.3, 609.7, 61, 611.5, F + 18.95, TOP, STONE, roof="trim", bottom=True, soffit="trim")
    f.box(58.1, 609.7, 61, 611.5, BASE, F + 18.95, STONE, roof=None)
    f.box(49.9, 603.9, 60.2, 611.6, F + 8.0, F + 8.6, "rail", roof="rail", bottom=True, soffit="rail")

    outside_stair(f, F, LOW, TOP, STONE)

    # Plant screens on the main roof.
    f.box(-22.5, 621.5, -15.8, 632, ROOF, F + 27.2, "rail", collide=False)
    f.ramps()


def parking_structure_3(m):
    """White ribbed-metal frames round cable-screened decks, over a curved glass-fronted ground floor.

    Blocks and heights are from the 2018 scan; the west and north fronts from photos of the street
    corner, with the camera solved from the scan. South and east sides repeat the north screen.
    """
    f = Forms(m)
    F = .7 - m.site.base  # the scan's 212.0 m
    W, E, N, S = -42.7, -34.5, 529.7, 458.4  # the tall block along the street
    X, Y0, Y1 = 44.0, 453.3, 525.3  # the decks behind it
    TOP, DECK, LOW, HALL = F + 18.4, F + 13.6, F + 7.0, F + 3.9

    def cap(ring, top, drop):
        f.coping(ring, top - .16, .16, "white", back=top - drop)
        f.slab(ring, top - drop, "roof")

    def screen(a, b, z0, z1, tile="decks", v=(0, 1)):
        length, u, n = side(a, b)
        count = max(1, round(length / 8.7))
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            m.quad(tile, [(p, z0), (q, z0), (q, z1), (p, z1)], ((0, v[0]), (1, v[0]), (1, v[1]), (0, v[1])))

    # Shops: glass, a white sill, a louvred band and ribbed metal, following the curve of the street.
    front = [(-52.35, N), (-51.6, 515.3), (-50.4, 502), (-49.6, 491.4), (-49.5, 488.7), (-49.8, 486.9), (-50.8, 479.3),
             (-51.8, 472.2)]
    shown = []

    def shop(a, b):
        length, u, n = side(a, b)
        f.wall(a, b, BASE, F + .35, "curb")
        f.glass(a, b, F + .35, F + 3.65, "shop", 3.2)
        c, d = along(a, u, n, 0, .35), along(b, u, n, 0, .35)
        f.flat([(c, F + 3.65), (d, F + 3.65), (d, F + 3.85), (c, F + 3.85)], "white")
        f.flat([(c, F + 3.85), (d, F + 3.85), (b, F + 3.85), (a, F + 3.85)], "white")
        f.flat([(a, F + 3.65), (b, F + 3.65), (d, F + 3.65), (c, F + 3.65)], "soffit")
        f.wall(a, b, F + 3.85, F + 4.7, "louvre")
        f.wall(a, b, F + 4.7, LOW - .16, "ribs", scale=3.0)

    for a, b in zip(front, front[1:]):
        shop(a, b)
        shown.append((a, b))
    shop((W, N), front[0])
    f.wall(front[-1], (W, front[-1][1]), BASE, LOW - .16, "ribs")
    low = front + [(W, front[-1][1]), (W, N)]
    cap([(x, min(y, N - .03)) for x, y in low], LOW, .8)
    f.solid(low, BASE + .4, LOW)

    def band(a, b, s, width, text=True):
        """The frosted strip across the Visitor Center windows."""
        _, u, n = side(a, b)
        p, q = along(a, u, n, s, .03), along(a, u, n, s + width, .03)
        f.flat([(p, F + 1.05), (q, F + 1.05), (q, F + 1.9), (p, F + 1.9)], "frost")
        if text:
            k = (width - 2.9) / 2
            p, q = along(a, u, n, s + k, .05), along(a, u, n, s + k + 2.9, .05)
            m.quad("visitor", [(p, F + 1.3), (q, F + 1.3), (q, F + 1.66), (p, F + 1.66)])

    band((W, N), front[0], .2, 9.3)
    band(front[0], front[1], .15, 7.1)
    band(front[0], front[1], 7.25, 5.4)

    a, b = front[5], front[6]
    _, u, n = side(a, b)
    for label, z, high, width in ((0, 5.65, .72, 4.8), (1, 5.05, .5, 2.2)):
        p, q = (along(a, u, n, 3.9 + k * width / 2, .08) for k in (-1, 1))
        lo, hi = 1 - (label + 1) / 2, 1 - label / 2
        m.quad("taco", [(p, F + z), (q, F + z), (q, F + z + high), (p, F + z + high)], ((0, lo), (1, lo), (1, hi), (0, hi)))
    entrances(f, shown, "white", grade=True)

    # The tall block: ribbed ends, and a white frame round stair glass, an orange wall and the decks.
    back = W + .7
    f.wall((E, N), (W, N), F + 4.6, TOP - .16, "ribs")
    f.wall((W, S), (E, S), BASE, TOP - .16, "ribs")
    f.wall((E, S), (E, N), DECK - .9, TOP - .16, "ribs")
    f.wall((W, N), (W, S), F + 17.55, TOP - .16, "white", scale=12)
    for y0, y1 in ((N, 529.25), (459.6, S)):
        foot = F + 6.2 if y0 == N else BASE
        f.flat([((W, y0), foot), ((W, y1), foot), ((W, y1), F + 17.55), ((W, y0), F + 17.55)], "white")
    f.flat([((W, 529.25), F + 6.2), ((back, 529.25), F + 6.2), ((back, 529.25), F + 17.55), ((W, 529.25), F + 17.55)], "white")
    f.flat([((back, 459.6), BASE), ((W, 459.6), BASE), ((W, 459.6), F + 17.55), ((back, 459.6), F + 17.55)], "white")
    f.flat([((W, 459.6), F + 17.55), ((W, 529.25), F + 17.55), ((back, 529.25), F + 17.55), ((back, 459.6), F + 17.55)][::-1], "soffit")
    for k in range(4):
        z0, z1 = F + 6.2 + 2.84 * k, F + 6.2 + 2.84 * (k + 1)
        f.flat([((back, 529.25), z0), ((back, 526.15), z0), ((back, 526.15), z1), ((back, 529.25), z1)], "shop")
    f.wall((back, 526.15), (back, 520.25), F + 6.2, F + 17.55, "orange", scale=6)
    screen((back, 520.25), (back, 459.6), F + 9.15, F + 17.55, "screen")
    screen((back, 520.25), (back, 459.6), F + 6.2, F + 9.15, v=(.18, .4))
    f.wall((back, 472.2), (back, 459.6), BASE, F + 6.2, "cast_plain")
    cap([(W, S), (E, S), (E, N), (W, N)], TOP, .5)
    f.solid([(W, S), (E, S), (E, N), (W, N)], BASE + .4, TOP)

    # Stair passage under the north end: concrete piers and beam in front of a dark recess.
    f.wall((E, N - 3), (W, N - 3), BASE, F + 4.6, "cast_plain")
    f.flat([((W, N), F + 4.6), ((E, N), F + 4.6), ((E, N - 3), F + 4.6), ((W, N - 3), F + 4.6)][::-1], "soffit")
    f.box(E - .9, N - 3, E, N, BASE, F + 4.6, "cast_plain", roof=None, collide=False)
    f.box(W, N - 3, W + .5, N, BASE, F + 4.6, "cast_plain", roof=None, collide=False)
    f.box(W + .5, N - .6, E - .9, N, F + 2.9, F + 3.7, "cast_plain", roof="cast_plain", bottom=True, collide=False)

    # Decks. The ground floor stays open to the south and east, as a parking hall on the natural grade.
    screen((34.2, Y1), (E, Y1), F + 6.3, F + 13.5)
    f.wall((33, Y1), (E, Y1), F + 4.1, F + 5.9, "ribs", out=.25)
    f.flat([((33, Y1 + .25), F + 5.9), ((E, Y1 + .25), F + 5.9), ((E, Y1), F + 5.9), ((33, Y1), F + 5.9)], "white")
    f.wall((33, Y1), (E, Y1), F + 5.9, F + 6.3, "cast_plain")
    for a, b in (((E, Y0), (X, Y0)), ((X, Y0), (X, 518.8))):
        screen(a, b, F + 6.3, F + 13.5)
        f.wall(a, b, HALL, F + 5.2, "cast_plain", scale=9)
        screen(a, b, F + 5.2, F + 6.3, v=(.2, .38))
    ring = [(E, Y0), (X, Y0), (X, 518.8), (34.2, 518.8), (34.2, Y1), (E, Y1)]
    cap(ring, DECK, .9)
    f.solid(ring, HALL, DECK)
    f.slab([(E, Y0), (X, Y0), (X, 519), (E, 519)], HALL, "soffit", down=True)
    f.pave(E, Y0, X, 519, "floor", step=5.0, lift=.09)
    f.wall((E, 519), (X, 519), BASE, HALL, "cast_plain", scale=9)
    f.wall((E, Y0), (E, 519), BASE, HALL, "cast_plain", scale=9)
    f.wall((E, S), (E, Y0), HALL, F + 13.44, "cast_plain")
    for i in range(9):
        for j in range(5):
            x, y = E + .6 + i * (X - E - 1.2) / 8, Y0 + .5 + j * 15.6
            if i and (j < 4) and (i % 2 == 0 or j == 0 or i == 8):
                f.box(x - .3, y - .3, x + .3, y + .3, BASE, HALL, "cast_plain", roof=None)

    # Shops on the north side under a thin canopy, with a white pier at the street end.
    shops = [(E, 519), (33.6, 519), (33.6, 524.9), (E, 524.9)]
    f.solid(shops, BASE + .4, HALL)
    f.wall((33.6, 519), (33.6, 524.9), BASE, HALL, "cast_plain")
    f.wall((33.6, 524.9), (E, 524.9), BASE, F + .2, "curb")
    f.glass((33.6, 524.9), (E, 524.9), F + .2, F + 3.6, "shop", 3.2)
    f.box(E, 524.9, -11.5, 528.5, F + 3.65, F + 4.1, "white", roof="white", bottom=True, soffit="soffit")
    f.box(-11.5, 524.9, 33.6, 526.4, F + 3.65, F + 4.1, "white", roof="white", bottom=True, soffit="soffit")
    f.box(E, 524.9, E + 1.2, 528.5, BASE, F + 3.65, "ribs", roof=None)

    # Corner stair tower: a white ribbed frame with orange inside.
    x0, x1, y0, y1 = 34.2, 45.0, 518.8, 528.2
    top = F + 18.5
    f.wall((x1, y1), (x0, y1), BASE, F + 3.2, "orange")
    f.wall((x1, y1), (x0, y1), F + 3.2, F + 13.3, "ribs")
    f.wall((x1, y1), (40, y1), F + 13.3, F + 16.9, "ribs")
    f.wall((35.6, y1), (x0, y1), F + 13.3, F + 16.9, "ribs")
    c, d = f.niche((40, y1), (35.6, y1), F + 13.3, F + 16.9, 2.2, "orange", ceiling="orange")
    f.wall(c, d, F + 13.3, F + 16.9, "orange")
    f.wall((x1, y1), (x0, y1), F + 16.9, top - .16, "ribs")
    f.wall((x0, y1), (x0, y0), F + 3.65, top - .16, "ribs")
    f.wall((x0, y0), (x1, y0), BASE, top - .16, "ribs")
    f.wall((x1, y0), (x1, y0 + .6), BASE, top - .16, "white", scale=20)
    f.wall((x1, y1 - .6), (x1, y1), BASE, top - .16, "white", scale=20)
    f.wall((x1, y0 + .6), (x1, y1 - .6), F + 17.4, top - .16, "white", scale=20)
    c, d = f.niche((x1, y0 + .6), (x1, y1 - .6), BASE, F + 17.4, 1.6, "orange", ceiling="orange")
    f.wall(c, d, BASE, F + 17.4, "orange")
    tower = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    cap(tower, top, .4)
    f.solid(tower, BASE + .4, top)

    # Second stair tower, on the south side.
    ring = [(17.4, 447.6), (23.6, 447.6), (23.6, 454.4), (17.4, 454.4)]
    for a, b in edges(ring):
        f.wall(a, b, BASE if a[1] < 454 and b[1] < 455 else DECK - .9, F + 16.24, "ribs")
    cap(ring, F + 16.4, .3)
    f.solid(ring, BASE + .4, F + 16.4)
    f.ramps()


FORMS = {
    "parking_structure_3": parking_structure_3,
    "bioengineering_science_building": bioengineering,
    "charles_and_nancy_davidson_building": davidson,
    "naveen_jindal_school_of_management": jindal,
}

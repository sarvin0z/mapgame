"""The O'Donnell Athenaeum: the Performance Hall and Music Building, and the Crow Museum (`crow_museum`).

Built after the 2018 laser scan. Plan: the mapped outline. Heights and the north side: a camera
position solved from the owner's confirmed web photo 18 (August 2026) against that outline.
Not in any photo, so repeated from the known sides: the south and west sides, the southern part
of the east side, and the plan of the tall hall behind the curved wall.
"""
import math

from atlas_buildings import along, side
from campus_forms import BASE, Forms, lerp, rect

SOFFIT, BAR = 3.65, 12.7        # underside and top of the raised east wing
WEST = 11.35                    # top of the west part at its corners
HALL = 16.3


def performance_hall(m):
    f = Forms(m)
    slab = lambda ring, z, tile, down=False: f.slab(ring, m.level(z), tile, down=down)   # level pieces skip `lift`
    A, B = (320.18, -268.47), (308.09, -268.2)          # north end of the raised wing
    C, D = (289.83, -267.84), (252.78, -266.87)         # north side of the west part
    W1, W2 = (252.0, -287.57), (256.54, -322.69)
    S1, S2, S3, S4 = (276.61, -323.21), (306.6, -316.56), (306.75, -324.89), (319.35, -325.13)
    K = (307.8, -286.68)                                # the curved wall meets the raised wing

    def quad(a, b, z, tile, out=0.0):
        """Wall between two plan points; z = (foot a, foot b, head b, head a)."""
        _, u, n = side(a, b)
        p, q = along(a, u, n, 0, out), along(b, u, n, 0, out)
        f.flat([(p, z[0]), (q, z[1]), (q, z[2]), (p, z[3])], tile)

    def panels(a, b, z0, z1, width=3.6, levels=()):
        """Smooth white panels with thin open joints."""
        length, u, n = side(a, b)
        at = lambda t: along(a, u, n, t, .015)
        quad(a, b, (z0, z0, z1, z1), "white")
        for i in range(1, max(1, round(length / width))):
            t = length * i / max(1, round(length / width))
            f.flat([(at(t - .02), z0), (at(t + .02), z0), (at(t + .02), z1), (at(t - .02), z1)], "panel")
        for z in levels:
            f.flat([(at(0), z - .02), (at(length), z - .02), (at(length), z + .02), (at(0), z + .02)], "panel")

    def relief(a, b, s, e, z0, z1, count, skip=None):
        """Scattered raised blocks in the precast, drawn as their shaded faces."""
        _, u, n = side(a, b)
        for i in range(count):
            t = s + (e - s) * ((i * .618 + .13) % 1)
            z = z0 + (z1 - z0) * ((i * .755 + .31) % 1)
            w, h = (.3, .5, .4)[i % 3], (.7, .45, 1.0, .6)[i % 4]
            if skip and skip[0] < t + w and t < skip[1] and skip[2] < z + h and z < skip[3]:
                continue
            p, q = along(a, u, n, t, .02), along(a, u, n, min(e, t + w), .02)
            f.flat([(p, z), (q, z), (q, min(z1, z + h)), (p, min(z1, z + h))], "panel" if i % 7 == 3 else "zinc")

    def framed(a, b):
        """End of the raised wing: a deep white frame round a two-row window."""
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        s, e, z0, z1, deep = .8, length - 1.2, 5.3, 11.25, 1.3
        panels(a, b, SOFFIT, z0, 3.4)
        panels(a, b, z1, BAR, 3.4)
        quad(a, at(s), (z0, z0, z1, z1), "white")
        quad(at(e), b, (z0, z0, z1, z1), "white")
        f.niche(at(s), at(e), z0, z1, deep, tile="white", floor="white", ceiling="white")
        for lo, hi in ((z0, 8.0), (8.0, z1)):
            f.glass(at(s, -deep), at(e, -deep), lo, hi, "pane", 2.6)

    def bay(a, b, s, e, z0, z1, reach):
        """Window box standing out from a wall: white sides, glass front."""
        _, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        ring = [at(s), at(s, reach), at(e, reach), at(e)]
        quad(ring[0], ring[1], (z0, z0, z1, z1), "white")
        quad(ring[2], ring[3], (z0, z0, z1, z1), "white")
        slab(ring, z1, "white")
        slab(ring, z0, "white", down=True)
        quad(ring[1], ring[2], (z0, z0, z0 + .3, z0 + .3), "white")
        quad(ring[1], ring[2], (z1 - .3, z1 - .3, z1, z1), "white")
        f.glass(ring[1], ring[2], z0 + .3, z1 - .3, "pane", 2.6)
        f.solid(ring, z0, z1)

    # ------------------------------------------------------------ raised east wing
    framed(A, B)
    framed(S3, S4)
    length, u, n = side(S4, A)
    at = lambda t, d=0: along(S4, u, n, t, d)
    panels(S4, A, SOFFIT, BAR, 5.2, (8.2,))
    box = (length - 12.5 - 15, length - 12.5, 3.4, 7.3)     # its north end is in the photo
    bay(S4, A, *box, 1.35)
    relief(S4, A, .5, length - 1.2, SOFFIT + .1, BAR - .2, 110, box)
    panels(B, K, SOFFIT, BAR, 4.6, (8.2,))
    panels(S2, S3, SOFFIT, BAR, 4.2, (8.2,))
    bar = [A, B, K, S2, S3, S4]
    slab(bar, SOFFIT, "white", down=True)
    slab(bar, BAR - .4, "roof")
    f.coping(bar, BAR - .1, .1, "white", thick=.5, back=BAR - .4)
    quad(S2, K, (10.3, 10.3, BAR, BAR), "white")            # faces the lower roof
    quad(K, S2, (10.3, 10.3, BAR, BAR), "white")
    f.solid(bar, SOFFIT, BAR)

    # V-shaped concrete legs under both ends
    for y, sign in ((-271.0, 1), (-322.6, -1)):
        foot = (314.4, y)
        for x in (317.7, 311.2):
            m.beam(foot, (x, y - .3 * sign), m.ground(foot) - .5, SOFFIT + .25, 1.35, .95, "stucco", collide=True,
                   across=(1, 0))

    # glazed ground floor, set back under both ends
    G0, G1 = (319.75, -277.0), (297.8, -282.3)
    H0, H1 = (319.15, -317.0), (306.6, -316.56)
    f.glass(G0, G1, .05, SOFFIT, "pane", 3.2)
    f.wall(G0, G1, BASE, .05, "stucco")
    f.glass(H0, G0, .05, SOFFIT, "pane", 3.4)
    f.wall(H0, G0, BASE, .05, "stucco")
    f.glass(H1, H0, .05, SOFFIT, "pane", 3.2)
    f.wall(H1, H0, BASE, .05, "stucco")
    for t in (.3, .62):
        _, gu, gn = side(G0, G1)
        f.doors(lerp(G0, G1, t), gu, gn)
    f.doors(lerp(H1, H0, .5), *side(H1, H0)[1:])

    # ------------------------------------------------------------ curved wall facing the plaza
    steps, end, pull = 9, (299.6, -286.45), (290.3, -279.6)
    curve = []
    for i in range(steps + 1):
        t = i / steps
        curve.append(tuple((1 - t) ** 2 * C[k] + 2 * t * (1 - t) * pull[k] + t * t * end[k] for k in range(2)))
    curve.append(K)

    def table(rows, t):
        for (a, p), (b, q) in zip(rows, rows[1:]):
            if t <= b:
                return p + (q - p) * (t - a) / (b - a)
        return rows[-1][1]
    stations = [i / steps for i in range(steps + 1)] + [1.45]
    head = [table(((0, WEST), (.2, 10.95), (.5, 10.6), (1.45, 10.6)), t) for t in stations]
    foot = [table(((0, 3.85), (.12, 3.45), (.25, 3.3), (.47, 3.75), (.7, 4.6), (1, 5.3), (1.45, 5.6)), t) for t in stations]

    def offset(points, inset):
        out = []
        for i, p in enumerate(points):
            a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
            _, u, n = side(b, a)                              # the wall runs from the wing to the corner
            out.append(along(p, u, n, 0, -inset))
        return out
    under, base = offset(curve, .55), offset(curve, .1)
    for i in range(len(curve) - 1):
        p, q = curve[i + 1], curve[i]
        z = (foot[i + 1], foot[i], head[i], head[i + 1])
        if i:
            quad(p, q, z, "white")
        else:                                                 # the ribbon window turns the corner
            lo, hi = 5.1, 6.9
            quad(p, q, (z[0], z[1], lo, lo), "white")
            quad(p, q, (hi, hi, z[2], z[3]), "white")
            mid = lerp(p, q, .25)
            quad(p, mid, (lo, lo, hi, hi), "white")
            c, d = f.niche(mid, q, lo, hi, .35, tile="white", floor="white", ceiling="white")
            f.glass(c, d, lo, hi, "pane", 2.6)
        f.flat([(q, foot[i]), (p, foot[i + 1]), (under[i + 1], foot[i + 1]), (under[i], foot[i])], "zinc")
        f.flat([(base[i + 1], BASE), (base[i], BASE), (under[i], foot[i]), (under[i + 1], foot[i + 1])], "white")
        if i:                                                 # joints: one a panel above, courses below
            _, u, n = side(p, q)
            a, b = along(q, u, n, -.02, .015), along(q, u, n, .02, .015)
            f.flat([(a, foot[i]), (b, foot[i]), (b, head[i]), (a, head[i])], "panel")
        if foot[i + 1] < 5.0:
            for z in (1.1, 2.2):
                a, b = (lerp(base[j], under[j], (z - BASE) / (foot[j] - BASE)) for j in (i + 1, i))
                quad(a, b, (z, z, z + .035, z + .035), "panel", .015)

    # ------------------------------------------------------------ north side of the west part
    length, u, n = side(C, D)
    at = lambda t, d=0: along(C, u, n, t, d)
    FOOT = 3.85
    lo, hi = (5.1, 5.75), (6.9, 8.1)                          # the ribbon window widens to the west
    stop = length - 1.6
    quad(C, at(stop), (FOOT, FOOT, lo[1], lo[0]), "white")
    quad(C, at(stop), (hi[0], hi[1], WEST, WEST), "white")
    quad(at(stop), D, (FOOT, FOOT, WEST, WEST), "white")
    deep = .3
    f.flat([(C, lo[0]), (at(stop), lo[1]), (at(stop, -deep), lo[1]), (at(0, -deep), lo[0])], "white")
    f.flat([(at(stop), hi[1]), (C, hi[0]), (at(0, -deep), hi[0]), (at(stop, -deep), hi[1])], "charcoal")
    count = 13
    for i in range(count):
        s, e = i / count, (i + 1) / count
        z = [v[0] + (v[1] - v[0]) * k for v, k in ((lo, s), (lo, e), (hi, e), (hi, s))]
        quad(at(stop * s), at(stop * e), z, "pane", -deep)
    for i in range(1, 10):
        t = length * i / 10
        k = min(1, t / stop)
        for z0, z1 in ((FOOT, lo[0] + (lo[1] - lo[0]) * k), (hi[0] + (hi[1] - hi[0]) * k, WEST)):
            f.flat([(at(t - .02, .015), z0), (at(t + .02, .015), z0), (at(t + .02, .015), z1), (at(t - .02, .015), z1)], "panel")
    relief(C, D, length * .66, stop, 8.2, WEST - .2, 26)
    relief(C, D, length * .55, stop, FOOT + .1, 5.1, 20)
    # white box standing out at the west end
    bay_ring = [at(length - 1.1), at(length - 1.1, 2.6), at(length + .9, 2.6), at(length + .9)]
    for a, b in zip(bay_ring, bay_ring[1:]):
        panels(a, b, 3.95, 10.45, 9, (7.2,))
    slab(bay_ring, 10.45, "white")
    slab(bay_ring, 3.95, "white", down=True)
    f.solid(bay_ring, 3.95, 10.45)

    # recessed ground floor below it
    back = 1.7
    NW, NE = at(length, -back), at(.6, -back)
    f.wall(at(.6, -back), at(length, -back), BASE, FOOT, "stucco")
    f.wall(base[0], at(.6, -back), BASE, FOOT, "white")
    f.flat([(at(0), FOOT), (at(0, -back), FOOT), (at(length, -back), FOOT), (at(length), FOOT)], "white")
    f.doors(at(3.4, -back), u, n)
    for t in (13.5, 25.0):
        ring = [at(t, -.5), at(t, -1.1), at(t + .9, -1.1), at(t + .9, -.5)][::-1]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            f.wall(a, b, BASE, FOOT, "stucco")
        f.solid(ring, -1.2, FOOT)

    # ------------------------------------------------------------ west and south sides (repeated)
    for a, b in ((D, W1), (W1, W2), (W2, S1), (S1, S2)):
        panels(a, b, FOOT, WEST, 4.4, (7.6,))
        f.wall(a, b, BASE, FOOT, "stucco")
    relief(W1, W2, 1, 34, FOOT + .2, WEST - .3, 60)
    f.doors(lerp(S1, S2, .3), *side(S1, S2)[1:])

    # ------------------------------------------------------------ roofs
    roof = [C, D, W1, W2, S1, S2, K] + curve[-2:0:-1]
    slab(roof, 10.3, "roof")

    tops = [WEST] * 6 + [10.6] + head[-2:0:-1]
    for i, (a, b) in enumerate(zip(roof, roof[1:] + roof[:1])):
        if i == 5:                                            # raised wing, no parapet here
            continue
        za, zb = tops[i], tops[(i + 1) % len(tops)]
        _, u, n = side(a, b)
        p, q = along(a, u, n, 0, -.35), along(b, u, n, 0, -.35)
        f.flat([(a, za), (b, zb), (q, zb), (p, za)], "white")
        f.flat([(q, 10.3), (p, 10.3), (p, za), (q, zb)], "soffit")

    # the hall itself: a tall block with one rounded corner, its roof falling to the east
    hall = [(289.0, -281.0), (283.3, -280.2), (278.4, -280.2), (272.0, -281.5), (266.5, -285.0), (263.4, -290.0),
            (262.6, -296.0), (264.0, -315.0), (289.0, -313.5)]
    rise = lambda p: min(HALL, 13.6 + (289.0 - p[0]) * .27)
    for i, (a, b) in enumerate(zip(hall, hall[1:] + hall[:1])):
        quad(a, b, (10.2, 10.2, rise(b), rise(a)), "steel" if 2 <= i <= 3 else "white")
    centre = (276.0, -297.0)
    for a, b in zip(hall, hall[1:] + hall[:1]):
        f.tri((centre, HALL), (a, rise(a)), (b, rise(b)), "roof")

    # ------------------------------------------------------------ collision
    f.solid(roof, FOOT, 10.6)
    f.solid(hall, 10.2, 14.5)
    f.solid([NW, W1, W2, S1, S2, H0, G0, G1] + base[5:0:-1] + [NE], -1.2, FOOT)

    # ------------------------------------------------------------ planters along the plaza
    for x0, x1 in ((280.5, 293.5), (268.5, 279.0), (257.0, 267.0)):
        ring = [(x0, -265.4), (x1, -265.4), (x1, -262.4), (x0, -262.4)]
        ground = [m.ground(p) for p in ring]
        top = max(ground) + .5
        for a, b in zip(ring, ring[1:] + ring[:1]):
            f.wall(a, b, min(ground) - .3, top, "stucco")
        slab(ring, top, "stucco")
        inner = [(x0 + .3, -265.1), (x1 - .3, -265.1), (x1 - .3, -262.7), (x0 + .3, -262.7)]
        peak = [(p[0] + (.35 if i in (0, 3) else -.35), p[1] + (.4 if i < 2 else -.4)) for i, p in enumerate(inner)]
        for i in range(4):
            j = (i + 1) % 4
            f.flat([(inner[i], top), (inner[j], top), (peak[j], top + .8), (peak[i], top + .8)], "hedge")
        slab(peak, top + .8, "hedge")
        f.solid(ring, min(ground) - .3, top + .6)


def crow_museum(m):
    """Crow Museum of Asian Art: a raised straight wing on the east, and a raised block with a folded north wall.

    Shape: web photos 59 (2025, from the east), 60 (2024, north-east corner) and 87 (January 2024, north-west corner),
    confirmed by the owner on 2026-12-26, on the mapped outline. Heights: measured against people and
    walls in photos 60 and 87. Not in any photo: the middle of the east wall and most of the ground floor.
    """
    f = Forms(m)
    LOW, WING, TOP = 4.3, 12.9, 14.1                          # undersides, roof of the wing, roof of the block
    slab = f.slab

    def quad(a, b, z, tile, out=0.0):
        _, u, n = side(a, b)
        p, q = along(a, u, n, 0, out), along(b, u, n, 0, out)
        f.flat([(p, z[0]), (q, z[1]), (q, z[2]), (p, z[3])], tile)

    def glazing(a, b, z0, z1, bay=1.6, rails=(), out=0.0):
        """Slate blue glass behind dark bars, as the owner asked for here (2026-12-26). `rails` = heights of level bars."""
        length, u, n = side(a, b)
        at = lambda t, d=0.0: along(a, u, n, t, out + d)
        count, w = max(1, round(length / bay)), .045
        for i in range(count):                                # only the clear part of the tile, no painted bars
            k = (i * 5 % 3) / 3                               # one of its three panes, each a slightly different shade
            m.quad("slate", [(at(length * i / count), z0), (at(length * (i + 1) / count), z0),
                               (at(length * (i + 1) / count), z1), (at(length * i / count), z1)],
                   ((k + .02, .05), (k + .31, .05), (k + .31, .68), (k + .02, .68)))
        for i in range(count + 1):
            t = min(length - w, max(w, length * i / count))
            f.flat([(at(t - w, .04), z0), (at(t + w, .04), z0), (at(t + w, .04), z1), (at(t - w, .04), z1)], "charcoal")
        for z in rails:
            f.flat([(at(0, .05), z - w), (at(length, .05), z - w), (at(length, .05), z + w), (at(0, .05), z + w)],
                   "charcoal")

    def sheet(low_a, low_b, high_a, high_b, z0, z1, width=0, marks=0, clear=(), span=(0, 1)):
        """White wall, upright or leaning, with open joints and clusters of leaf-shaped marks cast in it."""
        length, u, n = side(low_a, low_b)

        def at(s, z, out=0.0):
            t = (z - z0) / (z1 - z0)
            a, b = lerp(low_a, high_a, t), lerp(low_b, high_b, t)
            return along(lerp(a, b, s), u, n, 0, out), z
        f.flat([at(0, z0), at(1, z0), at(1, z1), at(0, z1)], "white")
        count = round(length / width) if width else 1
        for i in range(1, count):
            s, w = i / count, .02 / length
            f.flat([at(s - w, z0, .015), at(s + w, z0, .015), at(s + w, z1, .015), at(s - w, z1, .015)], "panel")
        placed = i = 0
        while placed < marks and i < marks * 6:
            i += 1
            s = span[0] + (span[1] - span[0]) * ((i * .618034 + .13) % 1)
            z = z0 + .3 + (z1 - z0 - 1.7) * ((i * .754878 + .31) % 1)
            if math.sin(s * length * .55 + z * .8) + math.sin(s * length * .23 - z * .5) < -.1:
                continue                                      # the marks gather in drifts
            if any(c0 < s * length < c1 and d0 - 1.2 < z < d1 for c0, c1, d0, d1 in clear):
                continue
            w, h = (.13, .19, .15)[i % 3] / length, (.8, 1.15, .6, .95)[i % 4]
            f.flat([at(s, z, .1), at(s + w, z + h * .35, .02), at(s, z + h, .02), at(s - w, z + h * .35, .02)],
                   "panel" if i % 11 == 0 else "zinc")
            placed += 1

    def wall(a, b, z0, z1, **more):
        sheet(a, b, a, b, z0, z1, **more)

    # ------------------------------------------------------------ straight wing, a big window at each end
    NE, NW, SW, SE = (323.5, -188.4), (311.0, -188.3), (310.5, -252.4), (322.7, -252.5)
    K1, K2 = (310.93, -197.0), (310.62, -238.0)               # the block meets the wing between these
    for a, b in ((NE, NW), (SW, SE)):
        length, u, n = side(a, b)
        at = lambda t, d=0.0: along(a, u, n, t, d)
        s, e, z0, z1, deep = .55, length - .95, 6.1, 11.6, 1.5
        quad(a, b, (LOW, LOW, z0, z0), "white")
        quad(a, b, (z1, z1, WING, WING), "white")
        quad(a, at(s), (z0, z0, z1, z1), "white")
        quad(at(e), b, (z0, z0, z1, z1), "white")
        f.niche(at(s), at(e), z0, z1, deep, tile="white", floor="white", ceiling="white")
        glazing(at(s, -deep), at(e, -deep), z0, z1, 1.5, (z0 + .05, 9.4, z1 - .05))
        for t in (length / 3, length * 2 / 3):                # joints in the frame
            for lo, hi in ((LOW, z0), (z1, WING)):
                quad(at(t - .02), at(t + .02), (lo, lo, hi, hi), "panel", .015)
    length, u, n = side(SE, NE)
    box = (length - 24.5, length - 19.5, 6.2, 10.4)           # window box, near the north end in photo 60
    wall(SE, NE, LOW, WING, width=5.4, marks=150, clear=(box,))
    at = lambda t, d=0.0: along(SE, u, n, t, d)
    s, e, z0, z1 = box
    ring = [at(s), at(s, 1.5), at(e, 1.5), at(e)]
    for a, b in ((ring[0], ring[1]), (ring[2], ring[3])):
        quad(a, b, (z0, z0, z1, z1), "white")
    slab(ring, z1, "white")
    slab(ring, z0, "white", down=True)
    quad(ring[1], ring[2], (z0, z0, z1, z1), "white")
    glazing(at(s + .5, 1.53), at(e - .5, 1.53), z0 + .5, z1 - .3, 1.4, (z0 + .55, z1 - .35))
    wall(NW, K1, LOW, WING)
    wall(K2, SW, LOW, WING, width=4.8)
    wing = [NE, NW, SW, SE]
    slab(wing, LOW, "soffit", down=True)
    slab(wing, WING - .3, "zinc")
    f.coping(wing, WING - .1, .1, "white", thick=.4, back=WING - .3)
    f.solid(wing, LOW, WING)

    # ------------------------------------------------------------ the block: its west wall leans out
    C, D = (300.54, -194.0), (244.9, -193.15)                 # north wall, from the fold to the corner
    W1, W2, S1, S2, E1 = (244.45, -217.8), (246.5, -231.8), (250.0, -247.7), (298.14, -248.56), (301.0, -237.95)
    lean = 1.7
    d, w1, w2, s1 = (D[0] + lean, D[1]), (W1[0] + lean, W1[1]), (W2[0] + lean, W2[1]), (S1[0] + lean, S1[1])
    sheet(C, d, C, D, LOW, TOP, width=4.6, marks=130, span=(0, .97))
    sheet(d, w1, D, W1, LOW, TOP, width=6, marks=75)
    # a long opening in the south half of the west wall, with a screen of small lights set back in it
    HEAD = 9.6
    part = lambda low, high: lerp(low, high, (HEAD - LOW) / (TOP - LOW))
    h1, h2, h3 = part(w1, W1), part(w2, W2), part(s1, S1)
    sheet(h1, h2, W1, W2, HEAD, TOP, marks=16)
    sheet(h2, h3, W2, S1, HEAD, TOP, marks=16)
    b1, b2, b3 = ((p[0] + 1.5, p[1]) for p in (w1, w2, s1))
    f.flat([(h1, HEAD), (b1, HEAD), (b2, HEAD), (h2, HEAD)][::-1], "soffit")
    f.flat([(h2, HEAD), (b2, HEAD), (b3, HEAD), (h3, HEAD)][::-1], "soffit")
    f.flat([(w1, LOW), (b1, LOW), (b1, HEAD), (h1, HEAD)][::-1], "white")
    f.flat([(b3, LOW), (s1, LOW), (h3, HEAD), (b3, HEAD)][::-1], "white")
    for a, b in ((b1, b2), (b2, b3)):
        length, u, n = side(a, b)
        quad(a, b, (LOW, LOW, HEAD, HEAD), "white")
        count = int(length / 1.15)
        for i in range(count):
            for z in (6.0, 7.1, 8.2):
                p, q = (along(a, u, n, (i + .5) * length / count + k, .03) for k in (-.24, .24))
                f.flat([(p, z), (q, z), (q, z + .34), (p, z + .34)], "charcoal")
    # south wall with a ribbon of dark windows
    length, u, n = side(S1, S2)
    at = lambda t, d=0.0: along(S1, u, n, t, d)
    s, e, z0, z1 = 12.0, 43.0, 6.2, 8.9
    f.flat([(s1, LOW), (at(s), LOW), (at(s), z0), (lerp(s1, S1, (z0 - LOW) / (TOP - LOW)), z0)], "white")
    quad(at(s), S2, (LOW, LOW, z0, z0), "white")
    f.flat([(lerp(s1, S1, (z0 - LOW) / (TOP - LOW)), z0), (at(s), z0), (at(s), TOP), (S1, TOP)], "white")
    quad(at(e), S2, (z0, z0, TOP, TOP), "white")
    sheet(at(s), at(e), at(s), at(e), z1, TOP, width=5.2, marks=45)
    c, d2 = f.niche(at(s), at(e), z0, z1, .8, tile="white", floor="white", ceiling="white")
    glazing(c, d2, z0, z1, 1.8, (z0 + .05, z1 - .05))
    wall(S2, E1, LOW, TOP)
    # The wall swings round to meet the wing, leaving an open notch between them (web photo 59), with low glass in it.
    bend = [E1, (302.9, -232.6), (304.9, -229.0), (307.6, -226.9), (310.67, -226.3)]
    for a, b in zip(bend, bend[1:]):
        wall(a, b, LOW, TOP)
    KN = bend[-1]
    wall(KN, K2, LOW, WING)                                   # the wing's own side shows in the notch
    glazing(E1, K2, LOW, 8.2, 1.9, (4.4, 8.15))
    notch = [E1, K2, KN] + bend[-2:0:-1]
    slab(notch, 8.2, "charcoal")
    quad(KN, K1, (WING - .3, WING - .3, TOP, TOP), "white")  # stands a little above the wing's roof

    # ------------------------------------------------------------ the fold beside the wing
    curve = [C, (302.72, -194.43), (304.46, -195.21), (306.72, -196.61), (308.87, -197.02), K1]
    run = [0.0]
    for a, b in zip(curve, curve[1:]):
        run.append(run[-1] + math.dist(a, b))
    foot = [LOW, 4.7, 5.6, 7.0, 8.2, 8.7]
    inner = [(p[0], -203.5) for p in curve]

    def table(rows, t):
        for (a, p), (b, q) in zip(rows, rows[1:]):
            if t <= b:
                return p + (q - p) * (t - a) / (b - a)
        return rows[-1][1]
    spot = lambda t: tuple(table(list(zip(run, (p[k] for p in curve))), t) for k in range(2))
    for i in range(len(curve) - 1):
        a, b = curve[i + 1], curve[i]
        quad(a, b, (foot[i + 1], foot[i], TOP, TOP), "white")
        f.flat([(b, foot[i]), (a, foot[i + 1]), (inner[i + 1], LOW), (inner[i], LOW)], "soffit")
        for k in range(5):                                    # leaf marks follow the curve
            s = (k * .618 + i * .37 + .2) % 1 * .8 + .1
            z = foot[i] + 1.5 + (TOP - foot[i] - 3.2) * ((k * .755 + i * .29) % 1)
            _, u, n = side(a, b)
            p = lerp(a, b, s)
            f.flat([(along(p, u, n, 0, .1), z), (along(p, u, n, .17, .02), z + .35), (along(p, u, n, 0, .02), z + 1),
                    (along(p, u, n, -.17, .02), z + .35)], "zinc")
    f.tri((K1, foot[-1]), (inner[-1], LOW), (K1, LOW), "white")
    # two strips of glass that meet at the foot of the fold, and one further along
    _, u, n = side(C, D)
    for t in (.5, 41.0):
        p, q = along(C, u, n, t, .03), along(C, u, n, t + .4, .03)
        m.quad("slate", [(p, LOW), (q, LOW), (q, TOP), (p, TOP)], ((.4, .1), (.6, .1), (.6, .65), (.4, .65)))
    rise = [(0, LOW), (.6, 6.2), (1.7, 8.7), (3.2, 11.2), (5.6, TOP), (20, TOP)]
    marks = sorted({t for t, _ in rise if t <= 5.6} | {t for t in run if t < 5.6})
    for t0, t1 in zip(marks, marks[1:]):
        a, b = spot(t1), spot(t0)
        low = lambda t: table(rise, t)
        high = lambda t: min(TOP, table(rise, t + .4) + .1)
        _, u, n = side(a, b)
        a, b = along(a, u, n, 0, .035), along(b, u, n, 0, .035)
        m.quad("slate", [(a, low(t1)), (b, low(t0)), (b, high(t0)), (a, high(t1))], ((.4, .1), (.6, .1), (.6, .65), (.4, .65)))

    # ------------------------------------------------------------ undersides and roof
    under = [C, d, w1, w2, s1, S2, E1, K2, inner[-1]] + inner[-2::-1]
    slab(under, LOW, "soffit", down=True)
    roof = [C, D, W1, W2, S1, S2] + bend + [K1] + curve[-2:0:-1]
    slab(roof, TOP - .3, "zinc")
    f.coping(roof, TOP - .1, .1, "white", thick=.4, back=TOP - .3)
    f.prism(rect(292, -219, 300, -214.5), TOP - .3, TOP + .25, "white", roof="charcoal", collide=False)
    for x, y in ((258, -238), (274, -232)):
        f.prism(rect(x, y, x + 4, y + 3), TOP - .3, TOP + 1.1, "zinc", roof="zinc", collide=False)
    f.solid([C, d, w1, w2, s1, S2] + bend + [K1], LOW, TOP)
    f.solid(notch, LOW, 8.2)

    # ------------------------------------------------------------ V-shaped concrete legs
    ground = m.ground
    legs = [((320.4, y), (0, 5.0)) for y in (-196.0, -212.5, -229.5, -246.0)]
    legs += [((x, -196.3), (4.4, 0)) for x in (293.0, 277.5, 262.0)] + [((249.2, -205.5), (0, 4.6))]
    for p, (dx, dy) in legs:
        for k in (-1, 1):
            m.beam(p, (p[0] + dx * k, p[1] + dy * k), ground(p) - .5, LOW + .3, 1.25, .95, "stucco", collide=True,
                   across=(1, 0) if dx else (0, 1))

    # ------------------------------------------------------------ set-back ground floor, standing on the real ground
    g = [(303.0, -201.6), (251.5, -200.6), (250.6, -218.0), (251.0, -231.8), (253.6, -244.6), (296.8, -245.3),
         (299.0, -234.6), (309.4, -233.2), (309.4, -203.2)]
    for i, (a, b) in enumerate(zip(g, g[1:] + g[:1])):
        z = min(ground(a), ground(b)) + .1
        if i in (0, 5, 6, 7, 8):
            f.wall(a, b, BASE - .6, z, "stucco")
            glazing(a, b, z, LOW, 2.6, (3.2,))
        else:
            f.wall(a, b, BASE - .6, LOW, "white" if i < 4 else "stucco")
    f.solid(g, -2.0, LOW)
    for i, t in ((0, .12), (7, .3), (7, .72), (8, .5), (1, .85), (2, .75), (4, .5)):
        a, b = g[i], g[(i + 1) % len(g)]
        p, (_, u, n) = lerp(a, b, t), side(a, b)
        f.doors(p, u, n, z=ground(along(p, u, n, 0, .5)) + .05)


FORMS = {"performance_hall": performance_hall, "crow_museum": crow_museum}

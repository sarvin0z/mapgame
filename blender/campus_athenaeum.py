"""Performance Hall and Music Building at the O'Donnell Athenaeum.

Built after the 2018 laser scan. Plan: the mapped outline. Heights and the north side: a camera
position solved from the owner's confirmed web photo 18 (August 2026) against that outline.
Not in any photo, so repeated from the known sides: the south and west sides, the southern part
of the east side, and the plan of the tall hall behind the curved wall.
"""
import math

from atlas_buildings import along, side
from campus_forms import BASE, Forms, lerp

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


FORMS = {"performance_hall": performance_hall}

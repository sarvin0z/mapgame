"""Landmark buildings modelled individually, second batch. See campus_forms.py for the method."""
import math

from atlas_buildings import along, side
from campus_forms import BASE, CAST, Forms, bays, lerp, rect, stone


def edges(ring):
    return list(zip(ring, ring[1:] + ring[:1]))


# ---------------------------------------------------------------------- Administration Building
def administration(m):
    """Three storeys of banded tan precast stepping round a court, with a glazed roof lantern.

    Photo 26 shows the court side: the corner bay, the entrance beside it and the stepped wall
    with white downspouts. The other sides have no photograph and repeat its top-floor windows.
    """
    f = Forms(m)
    TOP, LOW = 10.85, -3.0
    LEVEL2, LEVEL3 = (2.95, 5.15), (7.25, 9.5)
    bay_l, bay_c, bay_r = (178.3, 425.4), (182.1, 421.8), (185.9, 425.3)
    ring = [(140.7, 392.6), (163.8, 392.6), (163.8, 425.4), bay_l, bay_c, bay_r, (200, 425.3), (200, 414.4),
            (203.6, 414.4), (203.6, 403.2), (207.3, 403.2), (207.3, 391.1), (231.2, 391.1), (231.2, 402.8),
            (227.3, 402.8), (227.3, 413.9), (223.7, 413.9), (223.7, 424.9), (219.9, 424.9), (219.9, 435.6),
            (216.3, 435.6), (216.3, 446.7), (194.5, 446.7), (194.5, 435.9), (185.2, 435.9), (181.9, 439.0),
            (179.1, 435.9), (164.2, 435.9), (164.2, 469.4), (175.3, 469.4), (175.3, 480.5), (140.8, 480.5),
            (140.7, 436.6), (144.2, 436.6), (144.2, 425.9), (140.7, 425.9)]

    def levels(a, b, length):
        if b == bay_c or a == bay_c:  # glass wraps the corner of the bay on two floors
            span = [(1.0, length - .05)] if b == bay_c else [(.05, length - 1.0)]
            return [(*LEVEL2, span, "window", 2.1, .06), (*LEVEL3, span, "window", 2.1, .06)]
        if a == bay_r:
            return [(1.55, 5.6, [(.5, 10.4)], None, 0, 0), (*LEVEL3, [(3.4, 10.2)], "window", 3.4, .3)]
        if length < 9:
            return []
        court = 163 < a[0] < 208 and 390 < min(a[1], b[1]) and max(a[1], b[1]) < 426
        if court:
            return [(*LEVEL2, bays(length, 1.3, 1.4, 2.5), "window", 1.3, .25),
                    (*LEVEL3, bays(length, 1.3, 1.4, 2.5), "window", 1.3, .25)]
        spans = bays(length, 3.2, 3.4, 1.6)
        return [(*LEVEL2, spans, "window", 3.2, .3), (*LEVEL3, spans, "window", 3.2, .3)]

    for a, b in edges(ring):
        rows = levels(a, b, math.dist(a, b))
        if a == bay_r:
            # Recessed entrance: doors on the paving, ribbon window above them.
            length, u, n = side(a, b)
            at = lambda t, d=0: along(a, u, n, t, d)
            s, e = .5, 10.4
            f.wall(a, b, LOW, 1.55, "tan")
            f.wall(a, at(s), 1.55, 5.6, "tan")
            f.wall(at(e), b, 1.55, 5.6, "tan")
            c, d = f.niche(at(s), at(e), 1.55, 5.6, 1.3, tile="soffit")
            f.glass(c, d, 1.62, 3.95, "pane", 2.5)
            f.wall(c, d, 3.95, 4.15, "soffit")
            f.glass(c, d, 4.15, 5.6, "window", 3.3)
            f.doors(along(c, u, n, 4.3), u, n, z=1.66, width=2.6, height=2.35)
            f.facade(a, b, TOP - .14, rows[1:], "tan", base=5.6)
        else:
            f.facade(a, b, TOP - .14, rows, "tan", base=LOW)
        # White downspouts with scupper heads on the court walls.
        length, u, n = side(a, b)
        if length > 9 and 163 < a[0] < 208 and max(a[1], b[1]) < 426:
            for t in ([length - .9] if a == bay_r else [length * .5]):
                p = along(a, u, n, t)
                f.plate(p, u, n, -2.2, 10.0, .13, .17, "white")
                f.plate(p, u, n, 9.75, 10.35, .3, .5, "white", cut=0)
    f.coping(ring, TOP - .14, .14, "soffit", back=TOP - .4)
    f.slab(ring, TOP - .4, "roof")
    f.solid(ring, LOW + .4, TOP)

    # Lantern: tan drum, eight glass faces, a patinated roof with a gable on every second face.
    cx, cy = 182.6, 430.3
    octagon = lambda r: [(cx + r * math.cos(math.tau * (i + .5) / 8), cy + r * math.sin(math.tau * (i + .5) / 8))
                         for i in range(8)]
    f.prism(octagon(7.4), TOP - .4, 12.6, "tan", roof="soffit", collide=False)
    glass, eave = octagon(6.1), octagon(6.7)
    apex = ((cx, cy), 20.1)
    for i in range(8):
        a, b = glass[i], glass[(i + 1) % 8]
        p, q = eave[i], eave[(i + 1) % 8]
        f.glass(a, b, 12.6, 14.75, "window", 2.35)
        f.plate(a, *side(a, b)[1:], 12.6, 14.8, .1, .2, "white")
        if i % 2:  # flat eave on the four main faces
            f.tri(apex, (p, 14.75), (q, 14.75), "copper")
            f.wall(p, q, 14.45, 14.75, "bronze")
        else:
            ridge = (lerp(p, q, .5), 16.75)
            f.tri((lerp(a, b, .5), 16.5), (a, 14.75), (b, 14.75), "pane")
            f.tri(apex, (p, 14.75), ridge, "copper")
            f.tri(apex, ridge, (q, 14.75), "copper")
            for v, w in (((p, 14.75), ridge), (ridge, (q, 14.75))):
                f.flat([(v[0], v[1] - .3), (w[0], w[1] - .3), w, v], "bronze")
        f.m.quad("soffit", [(b, 14.5), (a, 14.5), (p, 14.45), (q, 14.45)][::-1])
        # Standing seams.
        for t in (.25, .5, .75):
            foot = lerp(p, q, t)
            z = 14.75 if i % 2 else 14.75 + 2 * (1 - abs(2 * t - 1))
            f.m.beam(foot, lerp(foot, apex[0], .9), z + .03, z + (20.1 - z) * .9 + .03, .05, .07, "copper")
    f.solid(octagon(7.4), TOP, 18)
    f.doors((172.91, 435.9), (-1, 0), (0, 1), z=m.ground((172.9, 436.8)) + .05)


# ---------------------------------------------------------------------- Karl Hoblitzelle Hall
def hoblitzelle_hall(m):
    """One low storey under a deep precast fascia, with a covered entrance court on each long side.

    Photos 71 and 97 give the entrance court, the blank wall beside it and the ribbon windows.
    They show one long side; the scan shows the same plan mirrored on the other.
    """
    f = Forms(m)
    TOP, HEAD, SILL, FLOOR = 6.65, 4.4, 2.6, 1.7
    X0, X1, Y0, Y1 = -143.4, -106.0, 82.4, 171.1
    N0, N1 = 112.4, 122.1            # entrance courts
    W, E = -131.0, -118.65           # back walls of the courts
    roof = rect(X0, Y0, X1, Y1)
    ground = [(-138.1, Y0), (-111.9, Y0), (-111.9, 91.9), (-109.4, 91.9), (-109.4, 94.1), (X1, 94.1), (X1, N0), (E, N0),
              (E, N1), (X1, N1), (X1, Y1), (X0, Y1), (X0, N1), (W, N1), (W, N0), (X0, N0), (X0, 94.2), (-140.4, 94.2),
              (-140.4, 91.7), (-138.1, 91.7)]
    for a, b in edges(ground):
        length, u, n = side(a, b)
        court = {a[0], b[0]} in ({W}, {E})
        ribbon = (length > 40 or a[1] == b[1] == Y1) and not court
        if court:
            f.wall(a, b, BASE, FLOOR, "cast_plain")
            f.glass(a, b, FLOOR, HEAD, "storefront", 3.2)
            f.doors(along(a, u, n, length / 2), u, n, z=FLOOR + .05)
        elif ribbon:
            f.wall(a, b, BASE, SILL, CAST)
            c, d = f.niche(a, b, SILL, HEAD, .55, floor="sill")
            f.glass(c, d, SILL, HEAD, "pane", 2.33)
            count = round(length / 7)
            for i in range(1, count):  # thin posts between the seven-metre bays
                f.plate(along(a, u, n, length * i / count, -.55), u, n, SILL, HEAD, .5, .28, "cast_plain")
        elif a[1] == b[1] == Y0:       # south end, where the ground drops
            rows = [(SILL, HEAD, [(1.2, length - 1.2)], "pane", 2.4, .5)]
            f.facade(a, b, HEAD, rows, CAST, trim="cast_plain")
            for x in (-114.0, -119.1, -136.3):
                f.doors((x, Y0), u, n, z=max(.03, m.ground((x, Y0 - .8)) + .04), width=1.1)
        else:
            f.wall(a, b, BASE, HEAD, CAST)
    for a, b in edges(roof):
        f.wall(a, b, HEAD, TOP - .12, CAST)
    f.coping(roof, TOP - .12, .12, "dark", back=TOP - .4)
    f.slab(roof, TOP - .4, "roof")
    f.solid(roof, HEAD, TOP)
    f.solid(ground, -1.2, HEAD)
    # Ceilings of the open parts: timber boards on trusses over the courts, plain over the corners.
    for x0, x1 in ((X0, W), (E, X1)):
        f.slab(rect(x0, N0, x1, N1), HEAD + .9, "timber", down=True)
        f.pave(x0, N0, x1, N1, "paving")
        outer = x0 if x0 == X0 else x1
        for y in (N0, N1):
            a, b = ((x1, y), (x0, y)) if y == N0 else ((x0, y), (x1, y))
            f.wall(b, a, HEAD, HEAD + .9, "timber")
        f.wall(*(((outer + .02, N0), (outer + .02, N1)) if outer == X0 else ((outer - .02, N1), (outer - .02, N0))),
               HEAD, HEAD + .9, "cast_plain")
        for i in range(1, 6):
            x = x0 + (x1 - x0) * i / 6
            for lo, hi in ((HEAD + .05, .16), (HEAD + .7, .14)):
                f.m.beam((x, N0), (x, N1), lo, lo, .14, hi, "timber")
            for k in range(6):
                y0, y1 = N0 + (N1 - N0) * k / 6, N0 + (N1 - N0) * (k + 1) / 6
                z = (HEAD + .1, HEAD + .7)
                f.m.beam((x, y0), (x, y1), z[k % 2], z[1 - k % 2], .08, .08, "timber")
    f.slab(rect(X0, Y0, -138.1, 94.2), HEAD, "soffit", down=True)
    f.slab(rect(-111.9, Y0, X1, 94.1), HEAD, "soffit", down=True)
    for x in (X0 + .3, X1 - .3):
        f.box(x - .3, Y0, x + .3, Y0 + .6, BASE, HEAD, "cast_plain", roof=None)
    f.doors((X0, 150.36), (0, -1), (-1, 0), z=m.ground((X0 - .8, 150.4)) + .05)
    f.ramps()


# ---------------------------------------------------------------------- University Theatre
def university_theatre(m):
    """A single heavy roof over free-standing angled concrete walls (photo 81, from the east).

    The mapped outline of the covered area under the roof gives the plan of the angled walls.
    """
    f = Forms(m)
    TOP, SOFFIT = 7.15, 4.7
    roof = rect(128.0, 272.2, 169.8, 309.0)
    ring = [(134.16, 273.59), (138.88, 273.56), (139.02, 277.72), (145.67, 283.05), (147.61, 280.31), (148.82, 281.21),
            (150.92, 277.79), (152.29, 278.74), (154.19, 275.76), (157.1, 275.69), (157.05, 279.53), (161.94, 279.55),
            (161.91, 278.19), (163.75, 278.18), (164.9, 282.54), (164.87, 288.04), (162.05, 288.02), (162.04, 294.83),
            (164.79, 294.81), (164.78, 299.44), (163.13, 303.47), (161.81, 303.46), (161.78, 302.26), (157.34, 302.26),
            (157.41, 305.52), (153.61, 305.52), (152.3, 302.79), (150.75, 303.6), (149.36, 300.94), (148.03, 301.67),
            (146.55, 299.05), (139.83, 302.6), (138.99, 308.07), (133.61, 308.1), (133.49, 303.35), (132.16, 302.14),
            (128.68, 298.94), (128.56, 280.28), (129.25, 279.42), (131.33, 276.92)]
    glazed = {(162.05, 288.02): True, (157.05, 279.53): False, (161.78, 302.26): False}
    for a, b in edges(ring):
        length, u, n = side(a, b)
        if a in glazed:
            floor = max(-1.3, m.ground(along(a, u, n, length / 2, .5)))
            f.wall(a, b, BASE, floor + .05, "cast_plain")
            f.glass(a, b, floor + .05, SOFFIT, "storefront", 2.4)
            for t in ((.32, .68) if glazed[a] else (.5,)):
                f.doors(along(a, u, n, length * t), u, n, z=floor + .06)
        else:
            f.wall(a, b, BASE, SOFFIT, CAST, scale=4.0)
    for a, b in edges(roof):
        f.wall(a, b, SOFFIT, TOP - .22, CAST)
    f.coping(roof, TOP - .22, .22, "dark", back=TOP - .5)
    f.slab(roof, SOFFIT, "cast_plain", down=True)
    f.slab(roof, TOP - .5, "roof")
    f.solid(ring, -1.6, SOFFIT)
    f.solid(roof, SOFFIT, TOP)
    for area in ((161.8, 272.2, 169.8, 309.0), (133.6, 272.2, 161.8, 283.2), (133.6, 299.0, 161.8, 309.0),
                 (128.0, 272.2, 133.6, 280.4), (128.0, 298.9, 133.6, 309.0)):
        f.pave(*area, "paving")
    # East front: raised name, display screen and the black notice slab beside the doors.
    f.letters("Theatre", (169.83, 297.0), (1, 0), 5.95, .5, 2.2, "letters_white")
    f.plate((164.89, 285.3), (0, 1), (1, 0), .95, 2.95, .14, 3.7, "screen")
    f.box(163.6, 293.0, 164.0, 294.3, -1.3, 1.35, "dark", roof="dark")


# ---------------------------------------------------------------------- Edith O'Donnell Arts & Technology
def arts_technology(m):
    """Navy metal wall sailing out to a point over a leaning glass lobby (photo 05, from the south-west).

    The scan gives the sloping metal roof, the four saw-tooth studio bays on the east, the bridge
    to them and the open steel louvres along the south edge. North and east elevations have no
    photograph.
    """
    f = Forms(m)
    HIGH, DECK, SLOT = 18.4, 14.6, (9.5, 12.3)
    prow, north = (216.3, -9.7), (229.7, 69.0)
    line = lambda y: (prow[0] + (y - prow[1]) * (north[0] - prow[0]) / (north[1] - prow[1]), y)

    # Navy wall with its long louvred window, seen from both sides above the roof.
    length, u, n = side(north, prow)
    at = lambda t, d=0: along(north, u, n, t, d)
    s, e = length - 42, length - 17
    f.facade(north, prow, HIGH, [(*SLOT, [(s, e)], "pane", 3.1, .35)], "navy", base=6.3, trim="banner")
    for k in range(1, 5):
        z = SLOT[0] + (SLOT[1] - SLOT[0]) * k / 5
        f.plate(at((s + e) / 2, -.3), u, n, z - .06, z + .06, .32, e - s, "banner")
    f.wall(at(length, -.4), at(0, -.4), DECK, HIGH, "navy")
    f.flat([(north, HIGH), (prow, HIGH), (at(length, -.4), HIGH), (at(0, -.4), HIGH)], "steel")
    f.wall(prow, at(length, -.4), 6.3, HIGH, "navy")
    f.flat([(prow, 6.3), (north, 6.3), (at(0, -4.5), 6.3), (at(length, -.4), 6.3)], "soffit")

    # Lobby glass: leans outward from the ground to the underside of the navy wall.
    base = [(219.9, .25), (221.0, 10.6), (222.4, 20.7), (224.4, 36.8), (225.2, 43.0)]
    for p, q in zip(base, base[1:]):
        for i in range(k := max(1, round(math.dist(p, q) / 3))):
            a, b = lerp(q, p, i / k), lerp(q, p, (i + 1) / k)
            top = lambda v: (line(v[1])[0] + .45, v[1])
            f.flat([(a, -.3), (b, -.3), (top(b), 6.3), (top(a), 6.3)], "curtain")
    front = [(219.9, .25), (222.9, .22), (226.0, .2), (229.2, .17), (232.2, .13), (235.1, .1)]
    for a, b in zip(front, front[1:]):
        lift = lambda p: (p[0] - (2.0 if p == front[0] else 1.0 if p == front[1] else 0), p[1])
        for z0, z1 in ((-.3, 4.8), (4.8, 9.7), (9.7, DECK)):
            t = lambda p, z: lerp(p, lift(p), (z + .3) / 14.9)
            f.flat([(t(a, z0), z0), (t(b, z0), z0), (t(b, z1), z1), (t(a, z1), z1)], "curtain")
    f.m.beam(front[0], (217.9, .25), -.4, DECK, .3, .3, "steel")
    for x in (227.6, 230.6):
        f.doors((x, .15), (1, 0), (0, -1), z=.0, width=2.6, out=.08)
    # Low white box in front of the lobby.
    f.box(218.4, 10.6, 222.6, 20.7, BASE, 4.2, "stucco", roof="soffit")
    f.glass((219.0, 10.56), (221.4, 10.56), .4, 3.0, "pane", 2.4)

    # Body behind the lobby, under the flat roof.
    body = [(235.1, .1), (234.3, -4.3), (244.4, -5.3), (244.4, 25.0), (269.6, 25.0), (269.6, 70.5), (258.2, 70.5),
            (258.2, 69.2), (229.7, 69.0), (225.2, 43.0), (224.4, 36.8), (222.4, 20.7), (221.0, 10.6), (219.9, .25)]
    walls = {(235.1, .1), (234.3, -4.3)}
    for a, b in edges(body):
        length, u, n = side(a, b)
        if a in walls:
            f.wall(a, b, BASE, DECK, "stucco")
        elif a == (258.2, 69.2):       # north side
            f.facade(a, b, HIGH, [(.05, 4.4, [(11.5, 21.5)], "curtain", 3.3, .3),
                                  (6.2, 8.4, bays(length, 5.2, 3.2), "pane", 2.6, .3),
                                  (10.6, 12.8, bays(length, 5.2, 3.2), "pane", 2.6, .3)], "stucco")
        elif a in ((269.6, 25.0), (269.6, 70.5), (258.2, 70.5)):
            rows = [(z, z + 2.2, bays(length, 4.8, 3.4), "pane", 2.4, .3) for z in (1.0, 5.6, 10.2)]
            f.facade(a, b, 15.0, rows if length > 9 else [], "stucco")
    f.wall((229.7, 68.6), (258.2, 68.8), DECK, HIGH, "stucco")
    f.wall((258.2, 68.8), (258.2, 69.2), DECK, HIGH, "stucco")
    f.flat([((258.2, 69.2), HIGH), ((229.7, 69.0), HIGH), ((229.7, 68.6), HIGH), ((258.2, 68.8), HIGH)], "soffit")
    f.wall((227.9, 58.2), (227.0, 52.8), BASE, 6.3, "stucco")
    f.doors((241.6, 68.8), (-1, 0), (0, 1), z=max(.03, m.ground((241.6, 69.8)) + .04), width=2.4)
    deck = [line(-3), (247.5, -3), (247.5, 25), (269.6, 25), (269.6, 70.5), (258.2, 70.5), (258.2, 69.0), north]
    f.slab(deck, DECK, "roof")
    # Ribbed metal soffit over the entrance court.
    f.slab([line(-3), (247.5, -3), (247.5, .4), line(.4)], DECK - .03, "seam", down=True)
    f.wall(line(-3), (247.5, -3), DECK - .05, DECK + .45, "steel")
    f.box(228.6, 27.5, 243.6, 41.5, DECK - .1, 18.3, "seam", roof="roof", collide=False)
    f.solid([line(-9.7), (247.5, -9.7), (247.5, 25), (269.6, 25), (269.6, 70.5), north], DECK - .3, DECK + .1)
    f.solid(body, -1.2, DECK - .3)
    f.solid([line(-9.6), line(43), (line(43)[0] + .6, 43), (line(-9.6)[0] + .6, -9.6)][::-1], 6.3, HIGH)

    f.pave(218.4, -10.0, 247.0, .3, "soffit")
    # Open steel louvres from the point along the south edge.
    x_end = 248.0
    for i in range(9):
        y = -9.2 + i * .95
        a = line(y)
        f.m.beam((a[0] + .2, y), (x_end, y), HIGH - .15, 17.4, .5, .07, "banner")
    for x in range(222, 248, 5):
        z = HIGH - .5 - (x - 216.3) * .032
        f.m.beam((x, -10.2), (x, .2), z, z, .2, .5, "steel")
    f.m.beam((216.6, -10.3), (x_end, -10.3), HIGH - .35, 17.1, .3, .7, "steel")
    f.m.beam((224.2, -10.4), (222.6, -6.4), 17.8, 5.0, .34, .34, "steel")
    f.m.beam((222.6, -6.4), (222.0, .3), 5.0, 5.3, .22, .22, "steel")

    # Curved metal roof over the south-east wing: 16.6 m down to 13.3 m.
    xs = [247.5, 256, 264, 272, 280, 288, 296.6]
    rise = lambda x: 16.65 - 3.35 * ((x - 247.5) / 49.1) ** 1.35
    for x0, x1 in zip(xs, xs[1:]):
        z0, z1 = rise(x0), rise(x1)
        for y0, y1 in ((-10.6, 1.4), (1.4, 13.4), (13.4, 25.6)):
            f.flat([((x0, y0), z0), ((x1, y0), z1), ((x1, y1), z1), ((x0, y1), z0)], "seam")
        f.flat([((x1, -10.6), z1 - .3), ((x0, -10.6), z0 - .3), ((x0, -8.8), z0 - .3), ((x1, -8.8), z1 - .3)][::-1], "soffit")
        f.flat([((x0, -10.6), z0 - .45), ((x1, -10.6), z1 - .45), ((x1, -10.6), z1), ((x0, -10.6), z0)], "steel")
        # South glazing behind fixed louvres, north wall in white.
        for lo, hi in ((-1.0, 4.4), (4.4, 9.0)):
            f.glass((x0, -9.0), (x1, -9.0), lo, hi, "curtain", 2.8)
        f.flat([((x0, -9.0), 9.0), ((x1, -9.0), 9.0), ((x1, -9.0), z1 - .3), ((x0, -9.0), z0 - .3)], "curtain")
        f.flat([((x1, 25.0), BASE), ((x0, 25.0), BASE), ((x0, 25.0), z0), ((x1, 25.0), z1)], "stucco")
    f.wall((247.5, 25.6), (247.5, -10.6), DECK, 16.65, "steel")
    f.wall((244.4, -5.3), (247.5, -9.0), BASE, DECK, "stucco")
    f.wall((296, -9.0), (296, 25.0), BASE, 13.2, "stucco")
    f.solid([(247.5, -9.0), (296, -9.0), (296, 25.0), (247.5, 25.0)], -1.2, 14)
    # Projecting glass bay wrapped in horizontal louvres.
    for (x0, y0, x1, y1), top in (((244.3, -14.4, 273.6, -9.0), 11.9), ((273.6, -13.4, 288.3, -9.0), 8.2)):
        for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))):
            f.wall(a, b, BASE, -.6, "soffit")
            for k in range(rows := round((top + .6) / 4.4)):
                f.glass(a, b, -.6 + (top + .6) * k / rows, -.6 + (top + .6) * (k + 1) / rows, "curtain", 2.9)
        f.slab(rect(x0, y0, x1, y1), top, "roof")
        f.solid(rect(x0, y0, x1, y1), -1.2, top)
        for k in range(1, int(top / .62)):
            z = .55 + k * .62
            f.plate(((x0 + x1) / 2, y0), (1, 0), (0, -1), z, z + .05, .42, x1 - x0 + .5, "steel")
            if x0 < 250:
                f.plate((x0, (y0 + y1) / 2), (0, -1), (-1, 0), z, z + .05, .42, y1 - y0, "steel")
    f.box(295.9, .5, 301.2, 22.2, BASE, 7.1, "stucco")

    # Pale block on the north-west with the building's banner.
    f.mass(rect(210.5, 41.2, 222.0, 69.5), 20.1, "stucco",
           lambda a, b, length: [(4.6, 6.7, [(8.0, 10.2)], "window", 2.2, .3)] if a[1] == b[1] == 41.2 else
           [(4.6, 6.7, bays(length, 2.2, 6.0), "window", 2.2, .3)] if length > 20 else [], parapet=3.0)
    y, x0, x1, z0, z1 = 41.1, 210.9, 218.6, 7.3, 19.7
    f.flat([((x0, y), z0), ((x1, y), z0), ((x1, y), z1), ((x0, y), z1)], "banner")
    for k, word in enumerate(("EDITH O'DONNELL", "ARTS AND", "TECHNOLOGY", "BUILDING")):
        width = .40 * len(word)
        f.letters(word, (x0 + 1.6 + width / 2, y - .02), (0, -1), 17.9 - k * .85, .5, width, "white", sign=True)
    for i in range(15):         # field of coloured dots cut by a diagonal
        for j in range(16):
            x, z = x0 + .35 + i * .5, z0 + .35 + j * .5
            if z - z0 < 8.2 - abs(x - x0 - 2.4) * (1.45 if x - x0 < 2.4 else .75) or (x - x0 < 1.2 and z < 18):
                tile = ("dot", "white", "green", "dot", "canopy")[(i * 3 + j * 5 + i * j) % 5]
                f.flat([((x - .15, y - .02), z - .15), ((x + .15, y - .02), z - .15),
                        ((x + .15, y - .02), z + .15), ((x - .15, y - .02), z + .15)], tile)
    f.box(221.9, 43.0, 227.5, 67.6, BASE, 14.4, "stucco", collide=True)
    for k, word in enumerate(("EDITH O'DONNELL", "ARTS AND", "TECHNOLOGY", "BUILDING")):
        width = .33 * len(word)
        a, b = (234.3, -4.3), (244.4, -5.3)
        _, u, n = side(a, b)
        f.letters(word, along(a, u, n, .5 + width / 2, .04), n, 4.6 - k * .62, .46, width, "bronze")

    # Studios on the east: four saw-tooth bays, and the bridge to them.
    ys = [23.0, 36.8, 47.8, 58.6, 69.6]
    for x, flip in ((279.3, True), (302.6, False)):
        for y0, y1 in zip(ys, ys[1:]):
            a, b = ((x, y1), (x, y0)) if flip else ((x, y0), (x, y1))
            f.wall(a, b, BASE, 19.3, "stucco")
            lo, hi = ((y1, 23.3), (y0, 19.3)) if flip else ((y0, 19.3), (y1, 23.3))
            f.flat([(a, 19.3), (b, 19.3), (b, hi[1]), (a, lo[1])], "navy")
    f.wall((279.3, 23), (302.6, 23), BASE, 19.3, "stucco")
    f.wall((302.6, 69.6), (279.3, 69.6), BASE, 19.3, "stucco")
    for y0, y1 in zip(ys, ys[1:]):
        for x0, x1 in ((279.3, 287), (287, 295), (295, 302.6)):
            f.flat([((x0, y0), 19.3), ((x1, y0), 19.3), ((x1, y1), 23.3), ((x0, y1), 23.3)], "seam")
        f.glass((302.6, y1), (279.3, y1), 19.3, 23.3, "curtain" if y1 != ys[-1] else "pane", 3.0)
    f.solid(rect(279.3, 23, 302.6, 69.6), -1.2, 19.3)
    f.plate((290.9, 69.6), (-1, 0), (0, 1), .0, 4.2, .06, 4.6, "steel")
    f.prism(rect(269.6, 54.2, 279.4, 58.3), 10.8, 15.0, "curtain", roof="seam", bottom=True, soffit="soffit")


# ---------------------------------------------------------------------- Natural Science and Engineering Research Lab
def nserl_corner(m, f):
    """North-west corner: a curved screen of fine metal ribs on concrete feet, red stairs in the gap beside it.

    From the owner's photos 63 to 66. The outline of the notch behind it is from the map; the curve, the storey
    heights and the size of the stairs are estimated by eye. The screen is drawn solid, though it is see-through.
    """
    cx, cy, radius, low, high = -24.6, 759.6, 13.4, .9, 19.0
    at = lambda deg, r=radius: (cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg)))
    first, last, count = 88, 166, 14
    for i in range(count):                                   # fine dark metal ribs, ten to a panel
        s, e = (last - (last - first) * k / count for k in (i, i + 1))
        for k in range(4):
            z0, z1 = (low + (high - low) * v / 4 for v in (k, k + 1))
            f.flat([(at(s), z0), (at(e), z0), (at(e), z1), (at(s), z1)], "ribs")
    rings = 11
    for z in (low, 5.0, 9.5, 14.0, high - .16):
        for i in range(rings):
            s, e = (last - (last - first) * k / rings for k in (i, i + 1))
            f.flat([(at(s, radius + .16), z), (at(e, radius + .16), z), (at(e, radius + .16), z + .16),
                    (at(s, radius + .16), z + .16)], "charcoal")
    for i in range(4):                                       # back of the screen, seen from the stairs
        s, e = (last - (last - first) * k / 4 for k in (i, i + 1))
        f.flat([(at(e, radius - .1), low), (at(s, radius - .1), low), (at(s, radius - .1), high),
                (at(e, radius - .1), high)], "charcoal")
    for deg in (96, 113, 130, 147, 163):
        x, y = at(deg)
        f.box(x - .4, y - .4, x + .4, y + .4, BASE, low - .1, "soffit", roof="soffit", collide=False)
    f.solid([at(d) for d in (first, 104, 120, 136, 152, last)] + [(-31.5, 759.0), (-24.6, 770.0)], -1.2, high)

    # Red stairs: a landing on every floor and a flight up to the next, behind a steel rail.
    X0, X1, Y0, Y1 = -36.6, -32.2, 757.6, 762.6
    for k, z in enumerate((4.75, 9.5, 14.25)):
        f.box(X0, Y0, X1, Y1, z - .45, z, "maroon", roof="maroon", bottom=True, soffit="maroon", collide=False)
        for h in (.35, .7, 1.05):
            f.wall((X0, Y1), (X0, Y0), z + h - .05, z + h, "maroon")
        for y in (Y0 + .06, (Y0 + Y1) / 2, Y1 - .06):
            f.wall((X0, y + .05), (X0, y - .05), z, z + 1.05, "maroon", out=.02)
    for k, z in enumerate((0, 4.75, 9.5)):
        a, b = ((Y1 - .3, Y0 + .5) if k % 2 else (Y0 + .5, Y1 - .3))
        x0, x1 = X0 + .5, X0 + 2.0
        f.flat([((x0, a), z), ((x1, a), z), ((x1, b), z + 4.4), ((x0, b), z + 4.4)][::1 if b > a else -1], "maroon")
        side = [((x0, a), z - .35), ((x0, b), z + 4.05), ((x0, b), z + 4.45), ((x0, a), z + .05)]
        f.flat(side if b < a else side[::-1], "maroon")
        f.flat([((x0, a), z - .35), ((x1, a), z - .35), ((x1, b), z + 4.05), ((x0, b), z + 4.05)][::-1 if b > a else 1], "maroon")
    for x, y in ((X0 + .1, Y0 + .1), (X0 + .1, Y1 - .1)):
        f.box(x - .1, y - .1, x + .1, y + .1, BASE, 18.5, "steel", roof=None, collide=False)
    f.doors((-33.6, 757.55), (-1, 0), (0, 1), z=.05, width=1.1, height=2.2)

    # Pairs of tan flues on the roof.
    for x, y in ((-6.0, 763.5), (-8.7, 763.5), (-16.0, 744.0), (-18.7, 744.0)):
        f.prism([(x + .95 * math.cos(k * math.tau / 8), y + .95 * math.sin(k * math.tau / 8)) for k in range(8)],
                24.1, 28.2, "canopy", roof="bronze", collide=False)


def nserl(m):
    """Iridescent shingled tower and pavilion beside a curved four-storey glass wing.

    Photo 03 shows the south-east side. The scan gives the folded roof, the tower, the plant
    screens and the canopies. The north side and the north-west corner follow the owner's photos 63 to 66
    (night, from the intersection); the west side repeats the north side's panels and window strips.
    """
    f = Forms(m)
    ROOF, TOP = 20.2, 21.0
    arc = [(-2.9, 709.4), (-2.2, 722.8), (-1.2, 729.2), (1.8, 733.9), (5.9, 738.0), (11.9, 740.5), (18.7, 740.8),
           (25.4, 740.9), (32.2, 740.9), (32.6, 754.0), (31.0, 762.0)]
    main = [(-34.7, 709.4), *arc, (23.7, 762.1), (23.9, 773.0), (-24.1, 773.8), (-24.1, 770.4), (-25.1, 758.7),
            (-35.3, 757.4)]
    glazed = set(zip(arc, arc[1:]))
    for a, b in edges(main):
        length, u, n = side(a, b)
        if (a, b) in glazed:
            for k in range(4):
                f.glass(a, b, -.4 + k * 4.75, 4.35 + k * 4.75, "curtain", 3.2)
            f.wall(a, b, BASE, -.4, "soffit")
        else:
            # Tall plain panels between four thin strips of window.
            joints = round(length / 6) if length > 9 and a not in ((-24.1, 770.4), (-25.1, 758.7)) else 0
            rows = [(z, z + .6, [(.6, length - .6)], "pane", 6.0, .3) for z in (2.6, 7.6, 12.6, 17.6)]
            f.facade(a, b, TOP - .15, rows if joints else [], "stucco")
            for k in range(1, joints):
                t = length * k / joints
                f.wall(along(a, u, n, t - .09), along(a, u, n, t + .09), BASE, 18.2, "joint", out=.04, scale=40)
    f.solid(main, -1.2, TOP)
    f.slab(main, ROOF, "roof")
    plain = main[len(arc):] + main[:2]
    for a, b in zip(plain, plain[1:]):
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, -.35), along(b, u, n, 0, -.35)
        f.flat([(a, TOP - .15), (b, TOP - .15), (b, TOP), (a, TOP)], "steel")
        f.flat([(a, TOP), (b, TOP), (d, TOP), (c, TOP)], "steel")
        f.wall(d, c, ROOF, TOP, "stucco")

    # Folded standing-seam roof over the glass wing. Each leaf tilts, so its eave overlaps the next.
    leaves = []
    for a, b in zip(arc, arc[1:]):
        for i in range(k := max(1, round(math.dist(a, b) / 6.8))):
            leaves.append((lerp(a, b, i / k), lerp(a, b, (i + 1) / k)))
    for a, b in leaves:
        _, u, n = side(a, b)
        east = a[0] > 31.5 and b[0] > 30  # narrow end wall: short leaves
        reach = 4.0 if east else 11.0
        a0, b0 = along(a, u, n, -.25, 1.5), along(b, u, n, .25, 1.5)
        a1, b1 = along(a, u, n, -.9, -reach), along(b, u, n, .9, -reach)
        (za, zb), (ya, yb) = (18.55, 19.55), (20.4, 21.2) if east else (21.6, 22.4)
        f.flat([(a0, za), (b0, zb), (b1, yb), (a1, ya)], "seam")
        f.flat([(a0, za - .16), (b0, zb - .16), (b0, zb), (a0, za)], "steel")
        a2, b2 = along(a, u, n, 0, .0), along(b, u, n, 0, .0)
        f.flat([(b0, zb - .16), (a0, za - .16), (a2, za + .25), (b2, zb + .25)], "soffit")
        f.flat([(a2, 18.6), (b2, 18.6), (b2, zb + .3), (a2, za + .3)], "curtain")
        f.flat([(b0, zb), (b0, zb - .16), (b2, 18.5), (b1, yb)][::-1], "steel")
        f.flat([(b0, zb), (b0, zb - .16), (b2, 18.5), (b1, yb)], "steel")
        f.flat([(b1, ROOF), (a1, ROOF), (a1, ya), (b1, yb)], "steel")

    # Plant screens and the lift tower.
    for x0, y0, x1, y1, z, tile in ((-29.8, 713, -13.5, 737, 24.3, "charcoal"), (-24, 741, -13.5, 767, 24.2, "stucco"),
                                    (-13.5, 752, 21.5, 767, 24.3, "charcoal")):
        f.box(x0, y0, x1, y1, ROOF - .1, z, tile, collide=False)
    f.box(-31.5, 751.5, -21.5, 761.0, BASE, 30.2, "charcoal", roof="soffit")
    nserl_corner(m, f)
    f.box(-34.0, 705.5, -13.4, 712.4, 4.8, 24.8, "stucco", roof="soffit", bottom=True, soffit="soffit")

    # Shingled tower with the glass stair projecting from its east face.
    x0, x1, y0, y1, top = -13.5, 1.0, 701.2, 709.5, 27.8
    f.wall((x0, y0), (x1, y0), BASE, top, "violet")
    f.wall((x1, y1), (x0, y1), 4.0, top, "violet")
    f.wall((x0, y1), (x0, y0), 4.0, top, "violet")
    f.wall((x1, y0), (x1, y1), BASE, top, "blue")
    f.coping(rect(x0, y0, x1, y1), top, .12, "steel", back=26.8)
    f.slab(rect(x0, y0, x1, y1), 26.8, "roof")
    f.solid(rect(x0, y0, x1, y1), -1.2, top)
    s0, s1 = y0 + 1.0, y0 + 6.0
    stair = [((x1, s0), (x1 + 1.7, s0 + .5)), ((x1 + 1.7, s0 + .5), (x1 + 1.7, s1 - .5)), ((x1 + 1.7, s1 - .5), (x1, s1))]
    ring = [(x1, s0), (x1 + 1.7, s0 + .5), (x1 + 1.7, s1 - .5), (x1, s1)]
    floors = [5.6, 9.9, 14.2, 18.5, 22.8, 26.6]
    for z, w in zip(floors, floors[1:]):
        for a, b in stair:
            f.glass(a, b, z, w, "curtain", 2.0)
            f.wall(a, b, z - .02, z + .3, "white", out=.04)
    for a, b in stair:
        f.wall(a, b, 26.3, 26.75, "white", out=.04)
    f.slab(ring, 5.6, "white", down=True)
    f.slab(ring, 26.75, "white")
    # Entrance under the tower.
    f.glass((x1 + .04, y0 + 2.2), (x1 + .04, y1 - 1.4), .32, 3.7, "pane", 2.4)
    f.doors((x1, y0 + 4.6), (0, 1), (1, 0), z=.33, width=2.2, out=.1, height=2.5)

    # South pavilion: shingled first floor with the great window, stone loggia under a tilted roof.
    curve = [(-16.9, 690.7), (-15.3, 689.5), (-13.8, 688.3), (-9.4, 686.3), (-6.3, 685.7), (0.0, 685.9)]
    wall = [(-16.9, 701.3), *curve, (0.0, 701.3)]
    FLOOR, SILL = 10.0, 10.75
    slope = lambda p: 16.1 - .245 * (p[0] + 2) + .08 * (p[1] - 698)
    east = (0.0, 685.9), (0.0, 701.3)
    for a, b in zip(wall, wall[1:]):
        if (a, b) == east:
            continue
        f.wall(a, b, BASE, FLOOR + .75, "violet")
        if a == wall[0] or a in curve[:3]:   # closed corner beside the loggia
            for p, q in ((a, b),):
                f.flat([(p, SILL), (q, SILL), (q, slope(q) - .3), (p, slope(p) - .3)], "violet")
    a, b = east
    length, u, n = side(a, b)
    at = lambda t, d=0: along(a, u, n, t, d)
    f.wall(at(0), at(.8), 4.1, SILL, "blue")
    f.wall(at(12.2), b, 4.1, SILL, "blue")
    f.wall(at(.8), at(12.2), 9.2, SILL, "blue")
    c, d = f.niche(at(.8), at(12.2), 4.2, 9.2, .12, tile="white", floor="white", ceiling="white")
    f.glass(c, d, 4.2, 9.2, "curtain", 3.8)
    for v, w, lo, hi in ((.8, 12.2, 9.1, 9.28), (.72, .88, 4.2, 9.28), (12.12, 12.28, 4.2, 9.28)):
        f.wall(at(v), at(w), lo, hi, "white", out=.06)
    # Ground floor: stone piers and dark glass.
    f.wall(at(0, -.5), at(length, -.5), BASE, .33, "soffit")
    f.glass(at(0, -.5), at(length, -.5), .33, 4.1, "pane", 2.6)
    f.slab([at(0, -.5), at(0), at(length), at(length, -.5)], 4.1, "soffit", down=True)
    for s, e in ((0, 1.1), (4.6, 5.6), (8.7, 12.4)):
        f.box(-.7, 685.9 + s, .12, 685.9 + e, BASE, 4.1, "ashlar", roof=None, collide=False)
    f.solid(wall, -1.2, SILL)
    # Loggia: set-back glass, stone columns, steel rail.
    f.slab(wall, FLOOR, "soffit")
    back = [(-13.8, 688.3), (-9.4, 689.2), (-3.4, 689.2), (-3.4, 701.3)]
    for p, q in zip(back, back[1:]):
        for i in range(k := max(1, round(math.dist(p, q) / 3))):
            v, w = lerp(p, q, i / k), lerp(p, q, (i + 1) / k)
            f.flat([(v, FLOOR), (w, FLOOR), (w, slope(w) - .3), (v, slope(v) - .3)], "pane")
    for x, y in ((-1.1, 686.9), (-1.1, 690.6), (-1.1, 694.3), (-1.1, 698.0), (-5.4, 686.7), (-9.6, 687.4)):
        r = rect(x - .45, y - .55, x + .45, y + .55)
        for p, q in edges(r):
            f.flat([(p, FLOOR), (q, FLOOR), (q, slope(q) - .3), (p, slope(p) - .3)], "ashlar")
    f.plate((.0, 693.6), (0, 1), (-1, 0), SILL + .25, SILL + .3, .05, 15.4, "white")
    eave = [(-18.0, 701.2), (-18.0, 690.4), (-14.4, 687.2), (-9.8, 685.1), (-6.4, 684.4), (1.3, 684.6), (1.3, 701.2)]
    for p, q in zip(eave, eave[1:]):
        f.flat([(p, slope(p) - .22), (q, slope(q) - .22), (q, slope(q)), (p, slope(p))], "steel")
    cuts = [-18.0, -14.4, -9.8, -6.4, 1.3]
    south = {-18.0: 690.4, -14.4: 687.2, -9.8: 685.1, -6.4: 684.4, 1.3: 684.6}
    for v, w in zip(cuts, cuts[1:]):
        a, b, c, d = (v, south[v]), (w, south[w]), (w, 701.2), (v, 701.2)
        f.flat([(p, slope(p)) for p in (a, b, c, d)], "seam")
        f.flat([(p, slope(p) - .22) for p in (d, c, b, a)], "soffit")
    f.solid(eave, 14.5, 17.5)

    # Thin metal canopies on stone piers.
    def canopy(ring, z, piers):
        for a, b in edges(ring):
            f.wall(a, b, z - .12, z + .12, "canopy")
        f.slab(ring, z + .12, "canopy")
        f.slab(ring, z - .12, "canopy", down=True)
        f.solid(ring, z - .12, z + .12)
        for x, y in piers:
            f.box(x - .45, y - .45, x + .45, y + .45, BASE, z - .1, "ashlar", roof=None)

    canopy([(0.1, 680.2), (6.3, 680.9), (3.6, 709.4), (0.1, 709.4)], 4.05,
           ((3.9, 682.6), (3.4, 688.4), (2.9, 694.2)))
    canopy([(-25.1, 677.6), (-6.0, 677.6), (0.1, 680.2), (0.1, 685.8), (-6.3, 685.6), (-9.4, 686.2), (-13.8, 688.2),
            (-17.0, 690.7), (-17.0, 701.2), (-34.7, 705.4), (-34.7, 696.2), (-24.7, 696.2)], 4.35,
           ((-24.0, 679.0), (-24.0, 687.0), (-15.5, 679.0), (-6.5, 679.4), (-33.6, 697.4), (-25.0, 697.6)))


# ---------------------------------------------------------------------- Student Union
def union_seat(f, x, y, z, tile, wood=False):
    """Table with four seats on single posts, or a wooden one with a chair at each end (photo 18)."""
    f.slab(rect(x - .42, y - .42, x + .42, y + .42), z + .74, tile)
    for turn in (((x - .05, y - .05), (x + .05, y + .05)), ((x - .05, y + .05), (x + .05, y - .05)))[:2 if wood else 1]:
        a, b = turn
        quad = [(a, z), (b, z), (b, z + .7), (a, z + .7)]
        f.flat(quad, tile)
        f.flat(quad[::-1], tile)
    for dx, dy in ((0, -.85), (0, .85)) if wood else ((-.85, 0), (.85, 0), (0, -.85), (0, .85)):
        cx, cy, k = x + dx, y + dy, .22
        f.slab(rect(cx - k, cy - k, cx + k, cy + k), z + .44, tile)
        ox, oy = math.copysign(k, dx) if dx else 0, math.copysign(k, dy) if dy else 0
        a, b = ((cx + ox, cy - k), (cx + ox, cy + k)) if dx else ((cx - k, cy + oy), (cx + k, cy + oy))
        legs = ((0, .14, 0, .44), (.86, 1, 0, .44)) if wood else ((.42, .58, 0, .44),)
        for k0, k1, z0, z1 in ((0, 1, .44, .88), *legs):
            p, q = lerp(a, b, k0), lerp(a, b, k1)
            quad = [(p, z + z0), (q, z + z0), (q, z + z1), (p, z + z1)]
            f.flat(quad, tile)
            f.flat(quad[::-1], tile)


def union_rail(f, p, q, zp, zq, step=3.2, collide=True):
    """Steel guard with two bars, seen from both sides."""
    for h in (.55, 1.02):
        quad = [(p, zp + h), (q, zq + h), (q, zq + h + .055), (p, zp + h + .055)]
        f.flat(quad, "zinc")
        f.flat(quad[::-1], "zinc")
    length, u, n = side(p, q)
    count = max(1, round(length / step))
    for i in range(count + 1):
        t, z = length * i / count, zp + (zq - zp) * i / count
        a, b = along(p, u, u, t - .03), along(p, u, u, t + .03)
        quad = [(a, z), (b, z), (b, z + 1.05), (a, z + 1.05)]
        f.flat(quad, "zinc")
        f.flat(quad[::-1], "zinc")
    if collide:
        ends = [(along(e, u, n, 0, d), z) for e, z in ((p, zp), (q, zq)) for d in (-.05, .05)]
        f.m.solids["hulls"].append([[*e, f.m.level(z + h)] for e, z in ends for h in (0, 1.05)])


UNION_FLOOR = -1.15   # the arcade floor above the Union's seat: -4.1 m, levelled in sceneEdits.ts (owner, 2026-12-26)


def union_arcade(f):
    """Covered walk along the mall side: pillars, a sloping timber ceiling on rafters, and a glazed shopfront.

    Owner's photo 18, looking south. The scan gives both roofs: one slope falls from 8.65 m to 4.8 m over the hall,
    a second from 3.55 m to 1.9 m over the arcade (above the building's seat; the mall lies 1.2 m below it).
    Ten bays, counted from the photo.
    """
    m = f.m
    X0, X1, OUT, Y0, Y1 = 149.6, 165.1, 171.35, 97.25, 146.35
    HEAD = 3.0
    high = lambda x: 8.65 - (x - X0) * .2465
    low = lambda x: 3.55 - (x - X1) * .264
    # the hall under the long roof
    f.flat([((X0, Y0), high(X0)), ((X1, Y0), high(X1)), ((X1, Y1), high(X1)), ((X0, Y1), high(X0))], "roof")
    for y, a, b in ((Y0, X0, X1), (Y1, X1, X0)):
        for p, q in ((a, (a + b) / 2), ((a + b) / 2, b)):
            f.flat([((p, y), BASE), ((q, y), BASE), ((q, y), high(q)), ((p, y), high(p))], "ochre")
        o = .04 if y == Y1 else -.04
        f.flat([((a, y + o), high(a) - .2), ((b, y + o), high(b) - .2), ((b, y + o), high(b)), ((a, y + o), high(a))],
               "bronze")
    f.wall((X0, Y1), (X0, Y0), 6.6, high(X0), "ochre")
    for a, b in ((164.3, 160.8), (160.8, 157.4)):            # raked window beside the steps (photo 91)
        f.flat([((a, Y1 + .05), 2.75), ((b, Y1 + .05), 2.75), ((b, Y1 + .05), high(b) - 1.0), ((a, Y1 + .05), high(a) - 1.0)],
               "pane")
    f.solid(rect(X0, Y0, X1, Y1), BASE, high(X1))
    f.solid(rect(X0, Y0, 157.4, Y1), high(X1), high(157.4))
    # shopfront between ochre pilasters
    count = 10
    bay = (Y1 - Y0) / count
    line = [Y0 + bay * i for i in range(count + 1)]
    f.wall((X1, Y0), (X1, Y1), HEAD, high(X1) - .2, "ochre")
    f.flat([((X1 + .04, Y0), high(X1) - .2), ((X1 + .04, Y1), high(X1) - .2), ((X1 + .04, Y1), high(X1)),
            ((X1 + .04, Y0), high(X1))], "bronze")
    for i, (y, w) in enumerate(zip(line, line[1:])):
        sill = UNION_FLOOR + .4
        f.flat([((X1, y), BASE - .4), ((X1, w), BASE - .4), ((X1, w), sill), ((X1, y), sill)], "bronze")
        f.glass((X1, y), (X1, w), sill, HEAD, "pane", 2.5)
        if i in (1, 6):
            t = (y + w) / 2
            f.doors((X1, t), (0, 1), (1, 0), z=UNION_FLOOR + .08, out=.07)
    for y in line:
        a, b = max(Y0, y - .32), min(Y1, y + .32)
        for p, q in (((X1, a), (X1 + .28, a)), ((X1 + .28, a), (X1 + .28, b)), ((X1 + .28, b), (X1, b))):
            f.flat([(p, BASE), (q, BASE), (q, HEAD), (p, HEAD)], "ochre")
    # pillars and the beam they carry
    EDGE = low(OUT)
    SOFFIT = EDGE - .55
    for y in line:
        f.box(OUT - .85, max(Y0, y - .38), OUT - .05, min(Y1, y + .38), BASE, SOFFIT, "ochre", roof=None)
    f.box(OUT - .7, Y0, OUT, Y1, SOFFIT, EDGE, "ochre", roof=None, collide=False, bottom=True, soffit="soffit")
    # roof, ceiling boards and rafters
    c, d = X1, OUT - .7
    f.flat([((c, Y0), low(c)), ((OUT, Y0), EDGE), ((OUT, Y1), EDGE), ((c, Y1), low(c))], "roof")
    for y, w in zip(line, line[1:]):
        f.flat([((c, w), low(c) - .2), ((d, w), low(d) - .2), ((d, y), low(d) - .2), ((c, y), low(c) - .2)], "timber")
        for k in range(3):
            t = y + bay * (k + .5) / 3
            foot, top = -.5, -.2
            f.flat([((c, t + .09), low(c) + foot), ((d, t + .09), low(d) + foot), ((d, t - .09), low(d) + foot),
                    ((c, t - .09), low(c) + foot)], "timber")
            for s, p, q in ((-.09, c, d), (.09, d, c)):
                f.flat([((p, t + s), low(p) + foot), ((q, t + s), low(q) + foot), ((q, t + s), low(q) + top),
                        ((p, t + s), low(p) + top)], "timber")
    # the roof runs on to a point at the south end, over the turn in the walk
    tip = (170.9, 89.3)
    f.tri(((c, Y0), low(c)), (tip, EDGE), ((OUT, Y0), EDGE), "roof")
    f.tri(((c, Y0), low(c) - .22), ((OUT, Y0), EDGE - .22), (tip, EDGE - .22), "timber")
    for a, b in (((c, Y0), tip), (tip, (OUT, Y0))):
        f.flat([(a, low(a[0]) - .3), (b, low(b[0]) - .3), (b, low(b[0])), (a, low(a[0]))], "bronze")
    end = Y1 + .05                                           # clear of the beam's end, which would flicker through it
    f.flat([((OUT, end), EDGE - .25), ((c, end), low(c) - .25), ((c, end), low(c)), ((OUT, end), EDGE)], "bronze")
    f.flat([((c, Y1), low(c)), ((OUT, Y1), EDGE), ((OUT, end), EDGE), ((c, end), low(c))], "roof")
    f.box(tip[0] - .5, tip[1] + .6, tip[0] - .1, tip[1] + 1.0, BASE, EDGE - .25, "ochre", roof=None)
    for a, b in ((X1, 168.2), (168.2, OUT)):
        f.solid(rect(a, Y0, b, Y1), low(b) - .2, low(a))
    # The floor, brick with a strip of pebble concrete at each pillar, is the game's own paving (landmarks.ts).
    # dark metal tables between the pillars, wooden ones along the glass
    for i, (y, w) in enumerate(zip(line, line[1:])):
        t = (y + w) / 2
        union_seat(f, OUT - 1.05, t, UNION_FLOOR + .05, "charcoal")
        if i % 5 not in (1, 4):
            union_seat(f, X1 + 1.25, t, UNION_FLOOR + .05, "timber", wood=True)


def union_platform(f):
    """Concrete platform in front of the Starbucks and Comets LANding, its railed walk, bank and stairs.

    Owner's photos 24-29 and description. The platform's height (0.5 m below the campus datum) is from the scan,
    which shows it dead level; the game's 2 m ground sags beneath it.
    """
    m = f.m
    TOP, FACE, EDGE, FOOT = 2.45, 158.72, 165.2, 168.6
    S0, S1 = 120.4, 126.4                                   # stairs, centred on Comets LANding's main door
    WEST, LEVEL, EAST = 101.0, 111.0, 157.0

    def floor(points, tile="stucco"):
        if tile:
            f.flat(points, tile)
        else:
            m.turf(points)
        m.solids["paving"].append([[*p, z] for p, z in points])

    def top(x, y):                                           # meets the lawn at the west end
        t = min(1, (x - WEST) / (LEVEL - WEST))
        return m.ground((x, y)) * (1 - t) + TOP * t + .05 * (1 - t)

    xs = [WEST, 104.3, 107.6, LEVEL, 115.7, S0, S1, 131.5, 136.6, 141.7, 146.8, 151.9, EAST]
    for x, w in zip(xs, xs[1:]):
        floor([((x, FACE), top(x, FACE)), ((w, FACE), top(w, FACE)), ((w, EDGE), top(w, EDGE)), ((x, EDGE), top(x, EDGE))])
        if x == S0:
            continue
        lawn = lambda e: m.ground((e, FOOT)) + .02          # planted bank down to the lawn
        floor([((x, EDGE), top(x, EDGE)), ((w, EDGE), top(w, EDGE)), ((w, FOOT), lawn(w)), ((x, FOOT), lawn(x))], None)
        union_rail(f, (x, EDGE - .15), (w, EDGE - .15), top(x, EDGE), top(w, EDGE))
    for x, w in ((143.4, 150.2), (150.2, EAST)):            # under the loggia
        for y, v in ((146.4, 152.5), (152.5, FACE)):
            floor([((x, y), TOP), ((w, y), TOP), ((w, v), TOP), ((x, v), TOP)])
    # east side: a wall down to the slope, open where the timber steps begin
    for y, w in ((146.4, 149.8), (149.8, 155.8), (155.8, 161.8), (161.8, EDGE)):
        foot = min(m.ground((EAST, y)), m.ground((EAST, w))) - 1.4   # the plaza beside it is levelled lower
        f.flat([((EAST, y), foot), ((EAST, w), foot), ((EAST, w), TOP), ((EAST, y), TOP)], "stucco")
    low = m.ground((EAST, FOOT))
    f.flat([((EAST, EDGE), low - .5), ((EAST, FOOT), low - .5), ((EAST, FOOT), low + .02), ((EAST, EDGE), TOP)], "stucco")

    # two flights with a landing between, three steel rails
    foot = 169.6
    ground = m.ground(((S0 + S1) / 2, foot)) + .05
    count = max(4, round((TOP - ground) / .14))
    rise, first = (TOP - ground) / count, count // 2
    run, y, z = .34, EDGE, TOP
    path = [(y, z)]
    for i in range(count):
        z -= rise
        stone(m, "roof", [((S1, y), z), ((S0, y), z), ((S0, y), z + rise), ((S1, y), z + rise)])
        deep = foot - EDGE - run * (count - 2) if i == first - 1 else run
        if i < count - 1:
            stone(m, "roof", [((S0, y), z), ((S1, y), z), ((S1, y + deep), z), ((S0, y + deep), z)])
            if i == first - 1:
                path += [(y, z), (y + deep, z)]
            y += deep
    path.append((y, z))
    for (y, z), (w, v) in zip(path, path[1:]):
        m.solids["paving"].append([[*p, h] for p, h in (((S0, y), z), ((S1, y), z), ((S1, w), v), ((S0, w), v))])
        for x in (S0 + .1, 124.6, S1 - .1):
            union_rail(f, (x, y), (x, w), z, v, 2.0, collide=x != 124.6)
    for x, order in ((S0, 1), (S1, -1)):                     # side walls, seen above and below the bank
        for (y, z), (w, v) in zip(path, path[1:]):
            wall = [((x, y), z - 1.0), ((x, w), v - 1.0), ((x, w), v + .06), ((x, y), z + .06)]
            f.flat(wall, "stucco")
            f.flat(wall[::-1], "stucco")

    # concrete stairs either side of the timber seating (both mapped, with 24 steps): down to the arcade by the
    # Union's wall, and down to the Plinth beside a tall concrete wall with a date display (owner's photo 77)
    END, risers = 165.0, 24
    ground = UNION_FLOOR + .05
    rise, run = (TOP - ground) / risers, (END - EAST) / (risers - 1)
    for A0, A1 in ((146.4, 149.8), (161.85, 165.0)):
        for i in range(risers):
            x, z = EAST + run * i, TOP - rise * (i + 1)
            stone(m, "roof", [((x, A0), z), ((x, A1), z), ((x, A1), z + rise), ((x, A0), z + rise)])
            if i == risers - 1:                              # carried below the ground, which falls away to the plaza
                f.flat([((x, A0), z - .6), ((x, A1), z - .6), ((x, A1), z), ((x, A0), z)], "soffit")
            else:
                stone(m, "roof", [((x + run, A0), z), ((x + run, A1), z), ((x, A1), z), ((x, A0), z)])
        if A0 < 150:
            f.flat([((END, A1), ground - .6), ((EAST, A1), ground - .6), ((EAST, A1), TOP), ((END, A1), ground)], "stucco")
        else:
            f.flat([((EAST, A0), ground - .6), ((END, A0), ground - .6), ((END, A0), ground), ((EAST, A0), TOP)], "stucco")
        m.solids["paving"].append([[*p, z] for p, z in
                                   (((EAST, A0), TOP), ((END, A0), ground), ((END, A1), ground), ((EAST, A1), TOP))])
        for y in (A0 + .12, A1 - .1):
            union_rail(f, (EAST, y), (END, y), TOP, ground, 2.1)
    W0, W1, CREST = 156.6, 166.2, 5.3
    wall = rect(W0, 165.05, W1, 165.5)
    for a, b in edges(wall):
        f.wall(a, b, -2.4, CREST, "stucco")
    f.slab(wall, CREST, "stucco")
    f.solid(wall, -2.4, CREST)
    f.wall((162.7, 164.98), (165.2, 164.98), 3.72, 4.42, "charcoal")
    f.wall((162.76, 164.96), (165.14, 164.96), 3.78, 4.36, "bronze")
    f.letters("THURSDAY NOV 11", (163.95, 164.94), (0, -1), 3.93, .3, 2.2, "red", sign=True)

    # planting against Comets LANding's glass, between its doors
    for x, w in ((108.4, 113.2), (116.8, 120.9), (125.9, 131.4)):
        ring = rect(x, FACE, w, FACE + .9)
        m.turf([(p, TOP + .4) for p in ring],
               *([(p, TOP), (q, TOP), (q, TOP + .4), (p, TOP + .4)] for p, q in edges(ring)[1:]))
    # tables outside the Starbucks, three with closed green parasols
    for x, y, shade in ((146.2, 160.6, True), (150.0, 160.6, True), (153.8, 160.6, True), (153.2, 149.8, False),
                        (150.6, 155.6, False)):
        union_seat(f, x, y, TOP, "charcoal")
        if shade:
            m.beam((x, y), (x, y), TOP + .7, TOP + 1.3, .05, .05, "zinc")
            for (dx, dy), (ex, ey) in edges(rect(-.17, -.17, .17, .17)):       # folded: widest low down
                a, b = (x + dx, y + dy), (x + ex, y + ey)
                f.tri((a, TOP + 1.55), (b, TOP + 1.55), ((x, y), TOP + 2.75), "green")
                f.tri((b, TOP + 1.55), (a, TOP + 1.55), ((x, y), TOP + 1.25), "green")


def student_union(m):
    """Low ochre precast wings; the north-east corner opens as a timber-ceiled loggia over the steps.

    Photo 91 shows the loggia, its lettering and the raked wing beside it. The arcade along the mall is from the
    owner's night photo 18, the platform and stairs north of the building from 24-29. No photo of the south block.
    """
    f = Forms(m)
    row = lambda z0, z1, width=5.6, gap=1.4: (lambda a, b, length:
        [(z0, z1, bays(length, width, gap), "pane", 2.8, .7)] if length > 8 else [])
    two = lambda a, b, length: ([(.4, 2.9, bays(length, 5.4, 1.6), "pane", 2.7, .8),
                                 (5.4, 7.5, bays(length, 5.4, 1.6), "pane", 2.7, .8)] if length > 8 else [])
    south = [(126.7, 38.1), (137.3, 38.1), (137.3, 34.8), (142.9, 34.8), (142.9, 32.6), (149.6, 32.6), (149.6, 37.7),
             (151.5, 37.7), (151.5, 75.6), (126.7, 75.6)]
    f.mass(south, 9.85, "ochre", two, cope="bronze", band=.2)
    f.mass([(151.5, 37.7), (160.7, 37.7), (160.7, 75.5), (151.5, 75.5)], 7.6, "ochre",
           lambda a, b, length: two(a, b, length) if length > 20 and a[0] > 155 else [], cope="bronze", band=.2)
    f.mass([(142.9, 75.5), (149.9, 75.5), (149.9, 79.7), (155.4, 79.7), (155.4, 88.1), (142.9, 88.1)], 7.6, "ochre",
           row(3.0, 5.2, 4.8), cope="bronze", band=.2)
    # Main wing. East of x = 149.6 its roof becomes the long slope over the arcade.
    main = [(109.7, 88.0), (152.8, 88.0), (158.4, 93.0), (152.9, 93.0), (152.9, 97.25), (149.6, 97.25), (149.6, 146.4),
            (134.8, 146.4), (134.8, 138.2), (109.9, 138.2)]
    f.mass(main, 7.4, "ochre", lambda a, b, length: [(3.3, 5.3, bays(length, 6.4, 1.0), "pane", 2.6, .7)]
           if length > 30 and a[0] != 149.6 else [], cope="bronze", band=.2)
    # West of here the old wing has given way to the esports center and its patio (campus_esports.py).
    f.mass(rect(100.5, 131.8, 109.9, 138.0), 7.1, "ochre", row(3.4, 5.4, 4.2), cope="bronze", band=.2)

    # Loggia.
    x0, x1, y0, y1, z0, top = 134.9, 156.7, 146.4, 158.6, 5.2, 7.35
    inner, floor = 143.4, 2.45
    roof = rect(x0, y0, x1, y1)
    f.wall((x0, y0 + .01), (inner, y0 + .01), BASE, .0, "ochre")
    f.solid(rect(x0, y0, inner, y1), -1.2, z0)
    f.wall((inner, y1), (x0, y1), BASE, z0, "ochre")
    f.wall((x0, y1), (x0, y0), BASE, z0, "ochre")
    for a, b in edges(roof):
        f.wall(a, b, z0, top - .2, "ochre")
    f.coping(roof, top - .2, .2, "bronze", back=top - .4)
    f.slab(roof, top - .4, "roof")
    f.slab(rect(inner, y0, x1, y1), z0, "timber", down=True)
    f.solid(roof, z0, top)
    for a, b in (((inner, y0), (inner, y1)), ((x1, y0 + .06), (inner, y0 + .06))):
        length, u, n = side(a, b)
        f.wall(a, b, BASE, floor + .05, "soffit")
        f.glass(a, b, floor + .05, z0, "pane", 2.6)
        f.doors(along(a, u, n, length * .15), u, n, z=floor + .06, out=.06)
    for x, y in ((x1 - .55, y1 - .55), (x1 - .55, y0 + .55), (x1 - .55, 152.5), (150.2, y1 - .55), (inner + .55, y1 - .55)):
        f.box(x - .55, y - .55, x + .55, y + .55, BASE, z0, "ochre", roof=None)
    f.letters("Student Union", (x1 + .03, 152.4), (1, 0), 6.0, .62, 4.4, "white")
    f.letters("STARBUCKS COFFEE", (147.2, y0 + .14), (0, 1), 4.4, .42, 5.2, "green")

    union_arcade(f)
    union_platform(f)


# ---------------------------------------------------------------------- Student Union food court wing
def food_court(m):
    """Single storey with two raised kitchen roofs. No exterior photograph: finishes follow the Union."""
    f = Forms(m)
    ring = [(57.4, 114.7), (60.5, 114.7), (60.5, 106.5), (59.2, 106.5), (59.2, 82.1), (95.0, 82.0), (95.0, 88.1),
            (109.7, 88.1), (109.7, 114.6), (102.9, 114.6), (102.9, 120.9), (95.0, 120.9), (95.0, 127.4), (88.4, 127.4),
            (88.4, 133.9), (60.6, 133.9), (60.6, 127.8), (57.4, 127.8)]

    def levels(a, b, length):
        if length < 6:
            return []
        if b[0] < a[0] and a[1] > 114:          # north side: shopfront glass
            return [(.05, 3.4, bays(length, 5.0, 1.0, .5), "pane", 2.5, .8)]
        return [(1.6, 3.4, bays(length, 5.0, 2.2), "pane", 2.5, .6)]

    f.mass(ring, 5.4, "ochre", levels, cope="bronze", band=.2)
    for r in (rect(57.9, 115.2, 79.0, 127.4), rect(59.7, 83.0, 79.0, 106.2)):
        f.mass(r, 9.3, "ochre", base=5.0, cope="bronze", band=.2)
    f.box(84.0, 91.0, 107.0, 112.0, 5.0, 7.6, "seam")
    for x, y in ((69.0, 133.9), (80.5, 133.9)):
        f.doors((x, y), (-1, 0), (0, 1), z=max(.03, m.ground((x, y + .8)) + .04))


# ---------------------------------------------------------------------- Activity Center
def activity_center(m):
    """Cream precast gymnasiums joined by a glass drum over a curved entrance canopy (photos 11, 39, 90)."""
    f = Forms(m)
    trim = dict(cope="bronze", band=.28)
    glazed = lambda z0, z1, width=5.2, gap=2.4, least=20: (lambda a, b, length:
        [(z0, z1, bays(length, width, gap), "pane", 2.6, .35)] if length > least else [])
    f.mass([(-10.0, -96.8), (39.3, -96.8), (39.3, -40.2), (-10.0, -40.2)], 11.0, "cream", **trim)
    f.mass(rect(-2.6, -94.2, 34.0, -42.8), 13.5, "cream", base=10.4, **trim)
    f.mass([(-35.5, -87.4), (-15.3, -87.4), (-15.3, -82.3), (-10.0, -82.3), (-10.0, -40.2), (-21.3, -40.2), (-21.3, -38.1),
            (-34.4, -38.1), (-34.4, -56.1), (-38.6, -56.1), (-38.6, -79.9), (-35.5, -79.9)], 5.7, "cream",
           glazed(1.0, 3.4, 3.4, 3.4, 12), **trim)
    f.mass([(39.3, -80.7), (48.6, -80.7), (48.6, -56.0), (39.3, -56.0)], 8.0, "cream",
           lambda a, b, length: [(.1, 5.8, [(1.0, length - 1.0)], "pane", 2.4, .5)] if a[1] == b[1] == -56.0 else [], **trim)
    f.doors((43.99, -56.0), (-1, 0), (0, 1), z=.05, out=-.4)
    f.mass(rect(48.6, -95.9, 112.3, -65.2), 9.9, "cream", **trim)
    # Dark reveal between the two halves of the long north wall, and its window band.
    f.mass(rect(48.6, -65.2, 91.4, -47.6), 8.0, "cream", glazed(1.0, 3.6, 6.4, 1.2, 30), **trim)
    f.mass(rect(91.2, -112.7, 126.8, -88.8), 6.9, "cream", glazed(1.2, 3.4, 4.2, 3.2, 15), **trim)

    cx, cy = 111.2, -62.7
    ring = lambda r, a0, a1, k: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / k)),
                                 cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]
    LOW = 4.9
    # Low wings on both sides of the entrance; the south one ends in a long curve.
    f.mass([(91.4, -65.2), (cx, -65.2), (cx, -51.2), (91.4, -51.2)], LOW, "cream", glazed(.5, 3.2, 5.2, 1.2, 19), **trim)
    curve = [(125.6, -84.0), (129.4, -80.6), (133.3, -75.5), (135.2, -70.8), (136.4, -62.7)]
    f.mass([(cx, -88.8), (125.6, -88.8), *curve, (cx, -62.7)], LOW, "cream",
           lambda a, b, length: [(.8, 3.2, [(.25, length - .25)], "pane", 2.4, .3)] if a in curve[:-1] else [], **trim)
    # Drum: dark-framed glass above the canopy, doors below it.
    r = 4.7
    drum = ring(r, 0, 360, 14)[:-1]
    for a, b in edges(drum):
        _, u, n = side(a, b)
        outward = (a[0] + b[0]) / 2 > cx - .3 and (a[1] + b[1]) / 2 > cy - .3
        if outward:
            f.glass(a, b, .06, 2.95, "pane", 2.4)
            f.wall(a, b, BASE, .06, "soffit")
        for z0, z1 in ((4.9, 7.6), (7.6, 9.9)):
            f.glass(a, b, z0, z1, "pane", 2.4)
        f.wall(a, b, 4.4, 5.35, "bronze", out=.03)
        f.wall(a, b, 9.9, 10.75, "bronze")
        f.plate(a, u, n, 4.4, 10.1, .16, .2, "bronze")
    f.slab(drum, 10.75, "roof")
    f.solid(drum, -1.2, 10.7)
    R = 7.3
    rim = ring(R, 0, 90, 8)
    for a, b in zip(rim, rim[1:]):
        f.wall(a, b, 2.95, 4.55, "bronze")
    f.slab([(cx, cy), *rim], 2.95, "soffit", down=True)
    f.slab([(cx, cy), *rim], 4.5, "roof")
    f.solid([(cx, cy), *rim], 2.95, 4.55)
    for p in (rim[0], rim[-1]):
        f.box(p[0] - .12, p[1] - .12, p[0] + .12, p[1] + .12, BASE, 2.95, "bronze", roof=None, collide=False)
    n = (math.cos(math.radians(45)), math.sin(math.radians(45)))
    u = (-n[1], n[0])
    p = (cx + (R + .05) * n[0], cy + (R + .05) * n[1])
    f.letters("UNIVERSITY", p, n, 3.8, .42, 2.7, "white")
    f.letters("RECREATION", p, n, 3.2, .42, 2.8, "white")
    for t in (-1.15, 1.15):
        q = (cx + r * n[0] * .985 + u[0] * t, cy + r * n[1] * .985 + u[1] * t)
        a, b = along(q, u, n, -.95, .06), along(q, u, n, .95, .06)
        m.quad("pane", [(a, .07), (b, .07), (b, 2.4), (a, 2.4)])
        for k in (-1, 0, 1):
            f.plate(along(q, u, n, k * .95), u, n, .07, 2.95, .1, .12, "bronze")
        f.plate(q, u, n, 2.34, 2.46, .1, 2.0, "bronze")
    f.pave(cx - .2, cy, cx + 6.6, cy + 6.6, "soffit")
    f.ramps()


FORMS = {
    "administration_building": administration,
    "karl_hoblitzelle_hall": hoblitzelle_hall,
    "university_theatre": university_theatre,
    "edith_o_donnell_arts_technology_building": arts_technology,
    "natural_science_and_engineering_research_lab": nserl,
    "student_union": student_union,
    "student_union_food_court": food_court,
    "activity_center": activity_center,
}

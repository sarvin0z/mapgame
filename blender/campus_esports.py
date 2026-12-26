"""Comets LANding, the esports center on the north-west corner of the Student Union.

Built after the 2018 laser scan. Plan: the mapped outline. Heights and the west and north sides:
a camera position solved from web photo 19 (December 2026, identified by the owner) against that
outline, with people for scale. The south and east walls stand over the Union's roofs and are in
no photo.
"""
from atlas_buildings import along, side
from campus_forms import BASE, Forms, rect

ROOF, HEAD = 10.0, 9.45      # top of the white roof slab, and its underside
FLOOR = 4.25                 # underside of the wall over the patio


def esports_center(m):
    f = Forms(m)
    NW, NE, SE, SW = (106.62, 158.64), (134.85, 158.66), (134.51, 138.26), (106.41, 137.98)
    G, P = (106.58, 154.7), (106.46, 143.4)     # end of the glass corner; end of the patio front
    BACK = 2.8

    def box(ring, z0, z1, tile, top=None, bottom=None, solid=False):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], tile)
        if top:
            f.slab(ring, z1, top)
        if bottom:
            f.slab(ring, z0, bottom, down=True)
        if solid:
            f.solid(ring, z0, z1)

    # ------------------------------------------------------------ north side: glass over two floors
    end = (131.6, 158.66)
    for a, b in ((end, NW), (NW, G)):
        f.wall(a, b, BASE, .05, "stucco")
        f.glass(a, b, .05, 4.75, "curtain", 3.1)
        f.glass(a, b, 4.75, HEAD, "curtain", 3.1)
        _, u, n = side(a, b)
        p, q = along(a, u, n, 0, .05), along(b, u, n, 0, .05)
        f.flat([(p, 4.62), (q, 4.62), (q, 4.88), (p, 4.88)], "steel")
    f.wall(NE, end, BASE, HEAD, "seam")
    fin = rect(133.6, 158.6, 134.85, 161.2)              # end wall reaching out to the roof edge
    for a, b in zip(fin, fin[1:]):
        f.wall(a, b, BASE, HEAD, "seam")
    f.wall(fin[3], fin[0], BASE, HEAD, "seam")
    f.solid(fin, -1.2, HEAD)
    # white frame round the main door, and the second door
    x0, x1, out, high = 121.5, 125.3, 1.3, 4.4
    for a, b in ((x0, x0 + .22), (x1 - .22, x1)):
        post = rect(a, 158.6, b, 158.65 + out)
        box(post, -1.2, high, "white", solid=True)
    box(rect(x0, 158.6, x1, 158.65 + out), high, high + .25, "white", "white", "white")
    for x in (122.45, 124.35):
        f.doors((x, 158.65), (-1, 0), (0, 1), z=.06)
    f.doors((114.99, 158.64), (-1, 0), (0, 1), z=.06)
    f.doors((106.61, 157.4), (0, -1), (-1, 0), z=.06, width=1.2)
    f.letters("COMETS LANDING", (118.6, 158.72), (0, 1), 1.9, .34, 3.4, "white")

    # ------------------------------------------------------------ west side: patio under the screen wall
    length, u, n = side(G, P)
    at = lambda t, d=0: along(G, u, n, t, d)
    f.wall(G, P, FLOOR, HEAD, "stucco")
    for t in (2.6, 8.8):
        f.flat([(at(t, .02), FLOOR), (at(t + .05, .02), FLOOR), (at(t + .05, .02), HEAD), (at(t, .02), HEAD)], "joint")
    c, d = at(0, -BACK), at(length, -BACK)
    f.flat([(G, FLOOR), (c, FLOOR), (d, FLOOR), (P, FLOOR)], "zinc")
    f.flat([(G, BASE), (c, BASE), (c, FLOOR), (G, FLOOR)], "zinc")
    f.flat([(d, BASE), (P, BASE), (P, FLOOR), (d, FLOOR)], "zinc")
    f.glass(c, d, .1, FLOOR, "pane", 2.8)
    f.wall(c, d, BASE, .1, "stucco")
    for t in (1.2, length - 1.2):
        f.doors(at(t, -BACK), u, n, z=.12, width=1.3)
    for t in (.95, 4.15, 7.35, 10.55):
        m.post(at(t, -.2), FLOOR, .15, "zinc", sides=8)
    # the big screen and its two projector boxes
    s, e, z0, z1 = 2.75, 8.7, 4.5, 8.35
    p, q = at(s, .22), at(e, .22)
    f.flat([(p, z0), (q, z0), (q, z1), (p, z1)], "charcoal")
    f.flat([(at(s), z0), (p, z0), (p, z1), (at(s), z1)], "bronze")
    f.flat([(q, z0), (at(e), z0), (at(e), z1), (q, z1)], "bronze")
    f.flat([(p, z1), (q, z1), (at(e), z1), (at(s), z1)], "bronze")
    f.letters("UTD", at((s + e) / 2, .25), n, 6.45, 1.15, 2.5, "white", sign=True)
    f.letters("ESPORTS", at((s + e) / 2, .25), n, 5.75, .42, 2.5, "red", sign=True)
    for t in (s + .5, e - .5):
        ring = [at(t - .4, .1), at(t + .4, .1), at(t + .4, .8), at(t - .4, .8)][::-1]
        box(ring, 8.6, 9.05, "zinc", "zinc", "zinc")
    f.wall(P, SW, BASE, HEAD, "seam")

    # timber deck with its rail and tables
    deck = [at(-.1, 4.5), at(length + .6, 4.5), at(length + .6, -BACK), at(-.1, -BACK)]
    TOP = .1
    f.slab(deck, TOP, "timber")
    rail = [deck[3], deck[0], deck[1], (deck[1][0] + 4.5, deck[1][1])]
    rail[0] = at(-.1)
    for a, b in zip(rail, rail[1:]):
        f.wall(a, b, BASE, TOP, "timber")
        span, ru, rn = side(a, b)
        for z in (.45, .78, 1.1):                         # three bars, seen from both sides
            strip = [(a, z), (b, z), (b, z + .05), (a, z + .05)]
            f.flat(strip, "zinc")
            f.flat(strip[::-1], "zinc")
        count = max(1, round(span / 2.2))
        for i in range(count + 1):
            a0, b0 = along(a, ru, rn, span * i / count - .03), along(a, ru, rn, span * i / count + .03)
            strip = [(a0, TOP), (b0, TOP), (b0, 1.15), (a0, 1.15)]
            f.flat(strip, "zinc")
            f.flat(strip[::-1], "zinc")
        f.solid([a, b, along(b, ru, rn, 0, -.1), along(a, ru, rn, 0, -.1)][::-1], -1.2, 1.15)
    f.solid(deck, -1.2, TOP)
    for t, k in ((1.6, 1.4), (4.2, 3.0), (6.0, 1.2), (8.3, 2.8), (10.4, 1.4)):
        x, y = at(t, k)
        box(rect(x - .45, y - .45, x + .45, y + .45), .78, .84, "timber", "timber")
        box(rect(x - .05, y - .05, x + .05, y + .05), TOP, .78, "charcoal")

    # ------------------------------------------------------------ sides over the Union's roofs
    f.wall(SW, SE, BASE, HEAD, "seam")
    f.wall(SE, NE, BASE, HEAD, "seam")

    # ------------------------------------------------------------ roof: a thin white slab with a deep north edge
    slab = [(105.3, 161.25), (105.2, 137.6), (135.1, 137.6), (135.1, 161.25)]
    f.slab(slab, ROOF, "white")
    f.slab(slab, HEAD, "zinc", down=True)
    for a, b in zip(slab, slab[1:] + slab[:1]):
        f.flat([(a, HEAD), (b, HEAD), (b, ROOF), (a, ROOF)], "zinc")
    f.solid(slab, HEAD, ROOF)
    for x0, y0, x1, y1, high in ((123.5, 146.4, 130.5, 149.2, 2.0), (115.5, 140.6, 123.5, 143.4, 2.0),
                                 (109.6, 153.2, 111.0, 154.2, 1.0), (113.6, 146.0, 117.0, 147.0, 1.0)):
        box(rect(x0, y0, x1, y1), ROOF, ROOF + high, "zinc", "zinc")

    f.solid([NW, G, c, d, P, SW, SE, NE], -1.2, FLOOR)
    f.solid([NW, SW, SE, NE], FLOOR, HEAD)
    f.ramps()


FORMS = {"esports_center": esports_center}

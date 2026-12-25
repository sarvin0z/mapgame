"""Callier Center Richardson Addition.

Plan and roof heights: the USGS laser scan on the mapped outline. North side and the drive-through
canopy: the owner's confirmed web photo 17. South entrance (stair, balcony, sign, ribbed screen):
references 01 and 45. Not in any photo, so repeated from the known sides: the east side south of
the canopy, both courtyard sides and the north end of the low wing.
"""
import math

from atlas_buildings import along, side
from campus_forms import BASE, Forms, lerp

TOP = 10.5      # parapet of the tall block, above the ground floor
DECK = 10.1
STOREY = 3.45   # foot of the metal screens, and the upper floor


def callier_addition(m):
    f = Forms(m)
    A, B, C = (140.33, 635.26), (203.41, 638.33), (203.43, 668.6)
    NE, KN = (214.92, 677.11), (203.0, 678.81)     # canopy corner, joint with the building
    D, E, F = (180.45, 679.34), (180.5, 668.45), (141.2, 668.7)

    def two_sided(points, tile):
        f.flat(points, tile)
        f.flat(points[::-1], tile)

    def block(ring, z0, z1, tile, roof=None, bottom=None, collide=False):
        """Plain box: one quad a side."""
        for a, b in zip(ring, ring[1:] + ring[:1]):
            f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], tile)
        if roof:
            f.slab(ring, z1, roof)
        if bottom:
            f.slab(ring, z0, bottom, down=True)
        if collide:
            f.solid(ring, z0, z1)

    def panels(a, b, z0, z1, zb=None, rows=1.0):
        """Flat gray metal panels in long courses. `zb` gives another foot height at b."""
        length, u, n = side(a, b)
        at = lambda t, out=0: along(a, u, n, t, out)
        zb = z0 if zb is None else zb
        foot = lambda t: z0 + (zb - z0) * t / length
        f.flat([(a, z0), (b, zb), (b, z1), (a, z1)], "panel")
        courses = max(1, round((z1 - min(z0, zb)) / rows))
        for i in range(courses):
            z = z1 - (z1 - min(z0, zb)) * i / courses
            low = z1 - (z1 - min(z0, zb)) * (i + 1) / courses
            s, e = 0, length
            if i and zb != z0:   # a level joint stops where the sloping foot cuts it
                cut = (z - z0) / (zb - z0) * length
                if 0 < cut < length:
                    s, e = (0, cut) if zb > z0 else (cut, length)
            if i:
                f.flat([(at(s, .015), z - .025), (at(e, .015), z - .025), (at(e, .015), z), (at(s, .015), z)], "joint")
            for t in range(int(3 + 2.7 * (i % 3)), int(length), 8):
                if low >= foot(t) - .01:
                    f.flat([(at(t, .015), low), (at(t + .025, .015), low), (at(t + .025, .015), z), (at(t, .015), z)], "joint")

    def screen(a, b, z0, z1, za=None, zb=None, plain=0.0):
        """Ribbed metal screen: gray ribs with pale strips of uneven width. za, zb: other head heights. No strips on the first `plain` metres."""
        length, u, n = side(a, b)
        at = lambda t, out=0: along(a, u, n, t, out)
        za, zb = z1 if za is None else za, z1 if zb is None else zb
        head = lambda t: za + (zb - za) * t / length
        count = max(1, round(length / 4))
        for i in range(count):
            s, e = length * i / count, length * (i + 1) / count
            f.flat([(at(s), z0), (at(e), z0), (at(e), head(e)), (at(s), head(s))], "seam")
        t, k = .5 + plain, round(a[0] + z0 * 3)
        while t < length - .8:
            w = (.35, .8, .22, .55)[k % 4]
            f.flat([(at(t, .05), z0), (at(t + w, .05), z0), (at(t + w, .05), head(t + w)), (at(t, .05), head(t))], "zinc")
            t += w + (.75, .4, 1.1, .6, .3)[k % 5]
            k += 1
        f.flat([(at(0, .05), z0), (at(0), z0), (at(length), z0), (at(length, .05), z0)], "charcoal")

    def glazing(a, b, levels, bay=2.6):
        for z0, z1 in levels:
            f.glass(a, b, z0, z1, "pane", bay)

    def stone(a, b, top, bay=5.2, width=2.9, lo=.45, hi=2.75, first=True):
        """Limestone base with dark window bands."""
        length, u, n = side(a, b)
        f.wall(a, b, BASE, top, "ashlar")
        count = int(length // bay) if first else 0
        for i in range(count):
            t = length * (i + .5) / count
            p, q = along(a, u, n, t - width / 2, .03), along(a, u, n, t + width / 2, .03)
            f.flat([(p, lo), (q, lo), (q, hi), (p, hi)], "pane")

    # ------------------------------------------------------------ south side
    length, u, n = side(A, B)
    at = lambda t, out=0: along(A, u, n, t, out)
    OPEN, PIER, STAIR, END, EAST = 5.2, 8.2, 11.6, 21.3, 51.5
    HEAD = 7.55                                    # underside of the wall above the entrance
    screen(at(0), at(PIER), 7.0, TOP)
    screen(at(0), at(PIER), STOREY, 6.97)
    screen(at(PIER), at(END), HEAD, TOP, plain=6.8)
    screen(at(END), at(EAST), 7.0, TOP, 9.7, 8.2)
    panels(at(END), at(EAST), 9.7, TOP, 8.2, rows=1.15)
    screen(at(END), at(EAST), STOREY, 6.97)
    stone(at(END), at(EAST), STOREY, bay=4.3, width=3.5)
    f.wall(at(EAST), B, BASE, TOP, "ashlar")

    # entrance recess: glass on both floors, red stair on the left
    back = 2.2
    glazing(at(STAIR, -back), at(END, -back), ((.02, 2.95), (STOREY, HEAD)), 1.95)
    f.wall(at(STAIR, -back), at(END, -back), 2.95, STOREY, "charcoal")
    f.flat([(at(END, -back), BASE), (at(END), BASE), (at(END), HEAD), (at(END, -back), HEAD)], "ashlar")
    f.doors(at(END - 2.1, -back), u, n, width=1.9)
    f.slab([at(STAIR), at(END), at(END, -back), at(STAIR, -back)], .02, "soffit")
    f.wall(at(STAIR, 0), at(END, 0), BASE, .02, "soffit")
    deep = 9.0
    f.flat([(at(PIER), BASE), (at(PIER, -deep), BASE), (at(PIER, -deep), HEAD), (at(PIER), HEAD)], "charcoal")
    f.flat([(at(PIER, -deep), BASE), (at(STAIR, -deep), BASE), (at(STAIR, -deep), HEAD), (at(PIER, -deep), HEAD)], "charcoal")
    f.flat([(at(STAIR, -deep), BASE), (at(STAIR, -back), BASE), (at(STAIR, -back), HEAD), (at(STAIR, -deep), HEAD)], "charcoal")
    f.slab([at(PIER), at(END), at(END, -back), at(STAIR, -back), at(STAIR, -deep), at(PIER, -deep)], HEAD, "red", down=True)
    top_step = -6.2
    f.slab([at(PIER, top_step), at(STAIR, top_step), at(STAIR, -deep), at(PIER, -deep)], STOREY, "red")
    steps, first = 20, .5
    foot = m.ground(at((PIER + STAIR) / 2, first))
    rise, run = (STOREY - foot) / steps, (first - top_step) / steps
    s, e = PIER + .12, STAIR - .12
    for i in range(steps):
        z, d = foot + rise * i, first - run * i
        f.flat([(at(s, d), z), (at(e, d), z), (at(e, d), z + rise), (at(s, d), z + rise)], "maroon")
        f.flat([(at(s, d), z + rise), (at(e, d), z + rise), (at(e, d - run), z + rise), (at(s, d - run), z + rise)], "red")
    for t in (PIER + .06, STAIR - .06):            # solid red sides
        two_sided([(at(t, first), foot - .3), (at(t, top_step), STOREY - .3), (at(t, top_step), STOREY + .95),
                   (at(t, first), foot + .95)], "red")
    mid = (PIER + STAIR) / 2
    two_sided([(at(mid, first), foot + .86), (at(mid, top_step), STOREY + .86), (at(mid, top_step), STOREY + .93),
               (at(mid, first), foot + .93)], "charcoal")

    # balcony with perforated red panels, and the red canopy over it
    out, low, high = .9, STOREY - .35, STOREY + 1.95
    f.slab([at(STAIR, out), at(END - .3, out), at(END - .3, -back), at(STAIR, -back)], STOREY, "soffit")
    f.slab([at(STAIR, out), at(END - .3, out), at(END - .3, -back), at(STAIR, -back)], low, "soffit", down=True)
    front = at(STAIR, out), at(END - .3, out)
    for a, b in (front, (at(END - .3, out), at(END - .3, 0)), (at(STAIR, 0), at(STAIR, out))):
        f.flat([(a, low), (b, low), (b, high), (a, high)], "red")
    f.flat([(front[1], STOREY), (front[0], STOREY), (front[0], high), (front[1], high)], "maroon")
    span, count = math.dist(*front), 12
    for i in range(count):
        for z0, z1 in ((low + .1, low + 1.0), (low + 1.3, high - .06)):
            p, q = at(STAIR + span * i / count + .09, out + .02), at(STAIR + span * (i + 1) / count - .09, out + .02)
            f.flat([(p, z0), (q, z0), (q, z1), (p, z1)], "maroon")
    reach = 2.8
    ring = [at(PIER, reach), at(END + .8, reach), at(END + .8), at(PIER)]
    f.slab(ring, HEAD + .02, "red", down=True)
    f.slab(ring, HEAD + .2, "charcoal")
    for a, b in zip(ring[:2] + ring[3:], (ring[1], ring[2], ring[0])):
        f.flat([(a, HEAD + .02), (b, HEAD + .02), (b, HEAD + .2), (a, HEAD + .2)], "zinc")
    f.solid(ring, HEAD, HEAD + .2)
    for i in range(1, 7):                          # light rails under the canopy
        t = PIER + (END + .8 - PIER) * i / 7
        f.flat([(at(t + .12, reach - .2), HEAD - .03), (at(t, reach - .2), HEAD - .03), (at(t, .2), HEAD - .03),
                (at(t + .12, .2), HEAD - .03)], "zinc")
    f.letters("CALLIER CENTER", at(PIER + 3.4, .12), n, HEAD + .4, .75, 6.4, "white")

    # undercroft at the south-west corner: the upper floor stands on columns
    Q = 9.7
    west = side(F, A)
    wat = lambda t, d=0: along(F, west[1], west[2], t, d)
    corner = west[0] - Q                           # where the open corner starts on the west side
    stone(at(OPEN), at(PIER), STOREY, first=False)
    f.wall(at(OPEN, -Q), at(OPEN), BASE, STOREY, "ashlar")
    f.wall(wat(corner), at(OPEN, -Q), BASE, STOREY, "ashlar")
    f.slab([A, at(OPEN), at(OPEN, -Q), wat(corner)], STOREY, "soffit", down=True)
    for p in (at(.35, -.35), at(.35, -5.0), at(3.1, -.35)):
        x, y = p
        block([(x - .16, y - .16), (x + .16, y - .16), (x + .16, y + .16), (x - .16, y + .16)], BASE, STOREY, "charcoal",
              collide=True)

    # ------------------------------------------------------------ west, north and east sides
    screen(F, A, 7.0, TOP)
    screen(F, A, STOREY, 6.97)
    stone(F, wat(corner), STOREY)
    panels(E, F, STOREY, TOP)
    stone(E, F, STOREY)
    panels(D, E, STOREY, TOP)
    stone(D, E, STOREY)
    panels(B, C, STOREY, TOP)
    stone(B, C, STOREY)

    # ------------------------------------------------------------ drive-through canopy
    SE = (214.86, 668.45)
    low_east, low_west = 8.7, 7.8                  # the soffit falls towards the doors
    panels(NE, KN, low_east, TOP, low_west)
    panels(KN, D, 5.0, TOP)
    panels(C, SE, low_west, TOP, low_east)
    f.flat([(SE, low_east), (C, low_west), (KN, low_west), (NE, low_east)], "charcoal")
    leg = [(214.1, 668.47), SE, NE, (214.1, 677.23)]
    f.wall(SE, NE, BASE, TOP, "seam")
    for a, b in ((leg[3], leg[0]), (leg[0], leg[1]), (leg[2], leg[3])):
        f.wall(a, b, BASE, low_east + .05, "seam")
    f.solid(leg, -1.2, low_east)
    # hanging screen along the south side of the drive
    p, q = (206.4, 668.72), (213.9, 668.52)
    span, su, sn = side(p, q)
    bays = 8
    for i in range(bays):
        a, b = along(p, su, sn, span * i / bays + .08), along(p, su, sn, span * (i + 1) / bays - .2)
        head = [low_west + (low_east - low_west) * (x[0] - C[0]) / (SE[0] - C[0]) for x in (a, b)]
        two_sided([(a, 3.5), (b, 3.5), (b, head[1]), (a, head[0])], "zinc")
    for z in (3.4, 5.1, 6.8):
        two_sided([(along(p, su, sn, 0, .03), z), (along(p, su, sn, span, .03), z),
                   (along(p, su, sn, span, .03), z + .14), (along(p, su, sn, 0, .03), z + .14)], "bronze")
    f.solid([(206.4, 668.5), (213.9, 668.4), (213.9, 668.6), (206.4, 668.8)], 3.4, 8.0)
    # entrance lobby under it
    V0, V1 = (205.86, 668.62), (205.76, 678.41)
    lobby = [C, V0, V1, KN]
    f.flat([(C, BASE), (V0, BASE), (V0, 8.05), (C, low_west)], "ashlar")
    glazing(V0, lerp(V0, V1, .72), ((.02, 2.7), (2.7, 5.2), (5.2, 7.98)), 2.3)
    f.wall(lerp(V0, V1, .72), V1, BASE, 7.98, "ashlar")
    f.wall(V0, lerp(V0, V1, .72), BASE, .02, "soffit")
    glazing(V1, KN, ((.02, 2.7), (2.7, 5.2), (5.2, 7.85)), 2.6)
    f.wall(V1, KN, BASE, .02, "soffit")
    f.doors((205.82, 673.11), (0, 1), (1, 0), width=2.0)
    f.solid(lobby, -1.2, 7.8)
    _, nu, nn = side(NE, KN)
    f.letters("CALLIER CENTER", along(NE, nu, nn, 4.5, .06), nn, 9.35, .78, 7.2, "white")

    # ------------------------------------------------------------ roof of the tall block
    roof = [A, B, C, SE, NE, KN, D, E, F]
    f.slab(roof, DECK, "roof")
    f.coping(roof, TOP - .12, .13, "zinc", thick=.3, back=DECK)
    for x, y in ((197.9, 647.2), (197.9, 640.3)):  # the two roof units in the scan
        block([(x - 2.2, y - 1.2), (x + 2.2, y - 1.2), (x + 2.2, y + 1.2), (x - 2.2, y + 1.2)], DECK, DECK + 1.0, "steel", "steel")
    f.solid(roof, STOREY, TOP)
    f.solid([at(OPEN), at(PIER), at(PIER, -20), at(OPEN, -20)], -1.2, STOREY)
    f.solid([at(PIER, .3), at(STAIR, .3), at(STAIR, -20), at(PIER, -20)], -1.2, STOREY)
    f.solid([at(STAIR, -back), at(END, -back), at(END), B, C, F, wat(corner), at(OPEN, -Q)], -1.2, STOREY)
    f.solid([E, C, KN, D], -1.2, STOREY)

    # ------------------------------------------------------------ low north wing, roof falling to the east
    P, R = (184.39, 679.25), KN
    S, T = (204.33, 752.15), (185.07, 752.72)
    HIGH, LOW, BAND = 5.75, 5.05, 2.95
    recess = 1.5
    run, eu, en = side(R, S)
    east = lambda t, d=0: along(R, eu, en, t, d)
    # stone band over a recessed ground floor with slim posts
    f.wall(R, S, BAND, LOW - .3, "ashlar")
    f.flat([(east(0, .06), LOW - .3), (east(run, .06), LOW - .3), (east(run, .06), LOW), (east(0, .06), LOW)], "charcoal")
    c, d = east(0, -recess), east(run, -recess)
    f.wall(R, c, BASE, 5.05, "ashlar")
    f.wall(c, d, BASE, BAND, "ashlar")
    f.flat([(R, BAND), (c, BAND), (d, BAND), (S, BAND)][::-1], "soffit")
    f.flat([(R, .02), (S, .02), (d, .02), (c, .02)], "soffit")
    f.wall(R, S, BASE, .02, "soffit")
    f.flat([(d, BASE), (S, BASE), (S, BAND), (d, BAND)][::-1], "ashlar")
    count = 25
    for i in range(1, count + 1):
        t = run * i / count - .15
        a, b = east(t - .08, -.05), east(t + .08, -.05)
        f.flat([(a, 0), (b, 0), (b, BAND), (a, BAND)], "joint")
        g, h = east(t - .08, -.21), east(t + .08, -.21)
        f.flat([(g, 0), (a, 0), (a, BAND), (g, BAND)], "joint")
        f.flat([(b, 0), (h, 0), (h, BAND), (b, BAND)], "joint")
        w = t - run / count / 2
        a, b = east(w - .4, -recess + .03), east(w + .4, -recess + .03)
        f.flat([(a, .25), (b, .25), (b, 2.6), (a, 2.6)], "pane")
    for y in (685.7, 700.8, 716.0, 731.3, 746.7):  # rain boxes on the eave, at their places in the scan
        t = (y - R[1]) / (S[1] - R[1]) * run
        ring = [east(t - .9), east(t - .9, .75), east(t + .9, .75), east(t + .9)]
        block(ring, LOW - .5, LOW + .08, "charcoal", "charcoal", "charcoal")
    # service corner at the north-west: lower flat roof
    cut, notch = 736.0, 195.6
    N0 = (184.98, cut)
    N1, N2 = (notch, cut), (notch, 752.41)
    slope = lambda x: HIGH + (LOW - HIGH) * (x - 184.7) / 19.2
    f.wall(N0, P, BASE, 4.2, "ashlar")
    f.wall(N0, P, 4.2, HIGH - .2, "ashlar")
    for i in range(13):
        a, b = (lerp(N0, P, (i + k) / 13) for k in (.36, .64))
        shift = .03
        f.flat([((a[0] - shift, a[1]), .3), ((b[0] - shift, b[1]), .3), ((b[0] - shift, b[1]), 2.7), ((a[0] - shift, a[1]), 2.7)], "pane")
    f.flat([(N0, HIGH - .2), (P, HIGH - .2), (P, HIGH), (N0, HIGH)], "charcoal")
    f.flat([(N1, 4.0), (N0, 4.0), (N0, HIGH), (N1, slope(notch))], "ashlar")
    f.wall(N2, N1, 4.0, slope(notch), "ashlar")
    f.flat([(S, BASE), (N2, BASE), (N2, slope(notch)), (S, LOW)], "ashlar")
    f.flat([(N2, BASE), (T, BASE), (T, 4.2), (N2, 4.2)], "ashlar")
    f.wall(T, N0, BASE, 4.2, "ashlar")
    f.slab([N0, N1, N2, T], 4.05, "roof")
    for (a, b, c, d) in ((R, east(run * .39), lerp(P, N0, .5), P), (east(run * .39), east(run * .786), N0, lerp(P, N0, .5))):
        f.flat([(a, LOW), (b, LOW), (c, HIGH), (d, HIGH)], "roof")
    f.flat([(east(run * .786), LOW), (S, LOW), (N2, slope(notch)), (N1, slope(notch))], "roof")
    f.solid([P, east(0, -recess), east(run, -recess), T], -1.2, 4.2)
    f.solid([R, S, east(run, -recess), east(0, -recess)], BAND, LOW)

    # ------------------------------------------------------------ walled service yard on the south-east (scan)
    yard = [(191.84, 626.3), (203.41, 626.25), B, at(EAST)]
    for a, b in (yard[:2], yard[1:3], (yard[3], yard[0])):
        _, wu, wn = side(a, b)
        i, j = (along(p, wu, wn, 0, -.25) for p in (a, b))
        g = min(m.ground(a), m.ground(b)) - .5
        f.wall(a, b, g, 2.55, "ashlar")
        f.wall(j, i, g, 2.55, "ashlar")
        f.flat([(a, 2.55), (b, 2.55), (j, 2.55), (i, 2.55)], "zinc")
        f.solid([a, b, j, i], -1.6, 2.55)


FORMS = {"callier_addition": callier_addition}

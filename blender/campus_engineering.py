"""Engineering and Computer Science West: four storeys round an open courtyard, bridged by a glass link.

Heights and upper walls: the 2018 USGS scan (floors 7.6, 12.9 and 17.8 m, roof 23.0 m). Ground-floor
lines: the map, which the scan shows the upper walls overhang on the south and east. Openings and
finishes: web photos 22 (south-east corner), 24 (north-east, from above) and 27 (courtyard), all
confirmed as current by the owner. The west side is in no photo and repeats the south side's slots.
"""
import math

from atlas_buildings import along, side
from campus_forms import BASE, Forms, rect

L2, L3, L4, ROOF, TOWER = 7.6, 12.9, 17.8, 23.0, 24.9
LOW = 5.6                                   # underside of the upper floors and of the glass link
FLOORS = (LOW, L2 + .3, L3 + .3, L4 + .3, ROOF - .25)
W, E, S, N = -176.8, -78.2, -1.5, 67.3      # upper walls
CW, CE, CS, CN = -150.2, -113.0, 16.1, 49.9  # courtyard
LE = -98.9                                  # east face of the link
PW, PE, PS, PN = -106.5, -77.4, 48.2, 73.2  # north-east pavilion


def edges(ring):
    return zip(ring, ring[1:] + ring[:1])


def ecs_west(m):
    f = Forms(m)

    def box(ring, z0, z1, tile, top=None, bottom=None, solid=False):
        for a, b in edges(ring):
            f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], tile)
        if top:
            f.slab(ring, z1, top)
        if bottom:
            f.slab(ring, z0, bottom, down=True)
        if solid:
            f.solid(ring, z0, z1)

    def curtain(a, b, levels, bay=3.9, tile="curtain"):
        for z0, z1 in zip(levels, levels[1:]):
            f.glass(a, b, z0, z1, tile, bay)

    def rail(points, z, high=1.1, tile="rail"):
        for a, b in zip(points, points[1:]):
            strip = [(a, z), (b, z), (b, z + high), (a, z + high)]
            f.flat(strip, tile)
            f.flat(strip[::-1], tile)

    def fins(a, b, count, z0, z1, depth, thick, tile):
        length, u, n = side(a, b)
        for i in range(count):
            f.plate(along(a, u, n, length * (i + .5) / count), u, n, z0, z1, depth, thick, tile)

    def slot(a, b, t, width, z0=6.95, z1=21.5):
        """Tall narrow window between two dark blades, under a dark hood."""
        length, u, n = side(a, b)
        at = lambda s, d=0: along(a, u, n, s, d)
        l, r, out = t - width / 2, t + width / 2, .75
        cuts = [z0, L3 - .5, L4 - .5, z1]
        for lo, hi in zip(cuts, cuts[1:]):
            f.flat([(at(l, .03), lo), (at(r, .03), lo), (at(r, .03), hi), (at(l, .03), hi)], "slotglass")
        for s in (l, r):
            f.plate(at(s), u, n, z0, z1, out, .12, "frame")
        f.flat([(at(l), z1), (at(r), z1), (at(r, out), z1), (at(l, out), z1)][::-1], "frame")
        f.flat([(at(l - .06, out), z1 - .02), (at(r + .06, out), z1 - .02), (at(r + .06, out), z1 + .14),
                (at(l - .06, out), z1 + .14)], "frame")
        f.flat([(at(l - .06, out), z1 + .14), (at(r + .06, out), z1 + .14), (at(r + .06), z1 + .14),
                (at(l - .06), z1 + .14)], "frame")

    def finned(a, b, z0, z1, out, count):
        """Projecting bay of deep dark blades and shelves in front of the laboratory windows."""
        length, u, n = side(a, b)
        at = lambda s, d=0: along(a, u, n, s, d)
        back, high = out - 1.15, (z1 - z0) / 3
        for i in range(3):
            f.glass(at(0, back), at(length, back), z0 + i * high, z0 + (i + 1) * high, "pane", length / count)
        for i in range(count + 1):
            s = min(length - .09, max(.09, length * i / count))
            f.plate(at(s, back), u, n, z0, z1, out - back, .18, "frame")
        for i in range(4):
            z = z0 + i * high
            p, q, r, s = at(0, back), at(length, back), at(length, out + .02), at(0, out + .02)
            f.flat([(s, z - .1), (r, z - .1), (r, z + .1), (s, z + .1)], "zinc" if i in (0, 3) else "frame")
            f.flat([(s, z + .1), (r, z + .1), (q, z + .1), (p, z + .1)], "zinc" if i == 3 else "frame")
            f.flat([(p, z - .1), (q, z - .1), (r, z - .1), (s, z - .1)], "soffit" if i == 0 else "frame")
        for s, o in ((0, -1), (length, 1)):                       # closed ends back to the wall
            strip = [(at(s), z0 - .1), (at(s, out), z0 - .1), (at(s, out), z1 + .1), (at(s), z1 + .1)]
            f.flat(strip if o > 0 else strip[::-1], "frame")
        f.flat([(at(0, back), z1 + .1), (at(length, back), z1 + .1), (at(length), z1 + .1), (at(0), z1 + .1)], "zinc")
        f.flat([(at(0), z0 - .1), (at(length), z0 - .1), (at(length, back), z0 - .1), (at(0, back), z0 - .1)], "soffit")

    def doors(p, n, z=None, width=1.9):
        z = max(.03, m.ground((p[0] + n[0] * .8, p[1] + n[1] * .8)) + .04) if z is None else z
        f.doors(p, (-n[1], n[0]), n, z=z, width=width, out=.07)

    # ------------------------------------------------------------------ south side, on the street
    entry = (-162.7, -153.4)
    line = lambda x0, x1, y=S: ((x0, y), (x1, y))
    for x0, x1, z in ((W, entry[0], LOW), (entry[1], -149.6, LOW), (-122.0, -115.0, LOW), (-115.0, E, 6.9)):
        f.wall(*line(x0, x1), z, ROOF, "panel")
    f.wall(*line(-149.6, -122.0), 21.6, ROOF, "panel")
    f.wall(*line(-149.6, -122.0), LOW, 6.3, "panel")
    finned(*line(-149.6, -122.0), 6.3, 21.5, 2.4, 11)
    south = line(W, E)
    for x, width in ((-84.1, 1.2), (-91.2, 2.3), (-95.3, 1.2), (-104.0, 2.3), (-110.5, 1.2)):
        slot(*south, x - W, width)
    # Ground floor set back below: ledgestone, and the glazed entrance under the tall window.
    y0 = .4
    f.wall(*line(W, entry[0], y0), BASE, LOW, "stone")
    f.wall(*line(entry[1], -115.0, y0), BASE, LOW, "stone")
    c, d = f.niche(*line(*entry, y0), 0, LOW, 3.3, tile="cladding", floor="concrete")
    f.wall(*line(*entry, y0), BASE, 0, "stone")
    f.glass(c, d, .02, LOW, "store", 3.1)
    doors((-160.9, y0 - 0 + 3.3), (0, -1), z=.05)
    f.flat([((W, S), LOW), ((W, y0), LOW), ((-115.0, y0), LOW), ((-115.0, S), LOW)][::-1], "soffit")
    p, q = line(*entry, S + .8)
    curtain(p, q, FLOORS, 3.1)
    f.wall(p, q, FLOORS[-1], ROOF, "cladding")
    f.flat([((entry[0], S), LOW), ((entry[0], S + .8), LOW), ((entry[0], S + .8), ROOF), ((entry[0], S), ROOF)][::-1], "zinc")
    f.flat([((entry[1], S), LOW), ((entry[1], S + .8), LOW), ((entry[1], S + .8), ROOF), ((entry[1], S), ROOF)], "zinc")

    # Dark slate-coloured base along the street, bending slightly where the map does.
    base = [(-115.1, -4.95), (-95.85, -5.4), (-79.7, -4.75)]
    for a, b in zip(base, base[1:]):
        f.wall(a, b, BASE, 6.95, "slate")
    f.wall((-115.1, y0), base[0], BASE, 6.95, "slate")
    f.slab([*base, (-79.7, S), (-115.1, S)], 6.85, "roof")

    # ------------------------------------------------------------------ east end: glass behind the framed box
    out = -73.0
    f.wall(base[-1], (-79.7, -4.1), BASE, 6.95, "slate")
    a, b = (-79.7, -4.1), (-79.7, CS)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, 3.35, 6.7), 3.4, "store")
    fins(a, b, 11, 0, 6.7, .55, .2, "fin")
    f.flat([((-79.7, -4.75), 6.7), ((-79.7, CS), 6.7), ((E, CS), 6.7), ((E, -4.75), 6.7)][::-1], "soffit")
    f.flat([((-79.7, -4.75), 6.95), ((E, -4.75), 6.95), ((E, S), 6.95), ((-79.7, S), 6.95)], "slate")
    f.flat([((-79.7, -4.75), 6.7), ((E, -4.75), 6.7), ((E, -4.75), 6.95), ((-79.7, -4.75), 6.95)], "slate")
    f.flat([((E, -4.75), 6.7), ((E, S), 6.7), ((E, S), 6.95), ((E, -4.75), 6.95)], "slate")
    f.wall((E, S), (E, -.6), 6.7, ROOF, "panel")
    curtain((E, -.6), (E, 12.6), (6.7, L3 - .1, L4 - .1, ROOF - .25), 3.3)
    f.wall((E, 12.6), (E, CS), 6.7, ROOF, "panel")
    f.wall((E, -.6), (E, 12.6), ROOF - .25, ROOF, "panel")
    y1, lo, hi = 15.2, 6.8, 22.6
    box(rect(E + .02, S + .1, out, y1), lo, lo + .3, "zinc", "frame", "screen_low")
    box(rect(-77.0, S + .1, out, S + .4), lo + .3, hi, "screen")
    f.solid(rect(E, S, out, y1), lo, lo + .3)
    box(rect(-77.0, S + .1, out, y1), hi - .3, hi, "zinc", "frame", "screen_low")
    f.flat([((out + .02, S + .1), lo), ((out + .02, S + .4), lo), ((out + .02, S + .4), hi), ((out + .02, S + .1), hi)],
           "zinc")
    for y in (1.4, 4.7, 8.0, 11.3, 14.9):
        m.beam((E, y), (-77.0, y), hi - .15, hi - .15, .2, .25, "frame")
    for x in (-77.9, -76.3, -74.7, out - .1):
        m.beam((x, y1 - .1), (x, y1 - .1), lo + .3, hi - .3, .14, .14, "frame")
    for i in range(1, 6):
        z = lo + (hi - lo) * i / 6
        m.beam((E, y1 - .1), (out, y1 - .1), z, z, .1, .14, "frame")

    # ------------------------------------------------------------------ glass stair towers either side of the link
    tw, te = LE, -87.9
    f.wall((E, CS), (te, CS), LOW, ROOF, "panel")
    a, b = (-79.7, CS), (te, CS)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, LOW), 3.0, "store")
    f.flat([((E, CS - .9), LOW), ((-79.7, CS - .9), LOW), ((-79.7, CS), LOW), ((E, CS), LOW)], "soffit")
    rows = (0, 4.0, 7.9, 12.0, 16.1, 20.4, TOWER)
    for y0_, y1_ in ((CS, 20.5), (45.9, CN)):
        ring = rect(tw, y0_, te, y1_)
        for i, (a, b) in enumerate(edges(ring)):
            hidden = (i == 0 and y0_ == CS) or (i == 2 and y1_ == CN)
            foot = ROOF if hidden else BASE if i != 3 else LOW
            if hidden:
                f.wall(a, b, ROOF, TOWER, "cladding")
                continue
            if i == 3:                                        # west side shows only below the link and above its roof
                f.wall(a, b, ROOF, TOWER, "cladding")
                continue
            f.wall(a, b, BASE, 0, "concrete")
            curtain(a, b, rows, 3.7)
        f.slab(ring, TOWER, "roof")
        f.solid(ring, -1.2, TOWER)
    doors((-92.1, 20.5), (0, 1), width=1.2)
    doors((-92.2, 45.9), (0, -1), width=1.2)

    # ------------------------------------------------------------------ link over the open passage
    curtain((LE, 20.5), (LE, 45.9), FLOORS)
    f.wall((LE, 20.5), (LE, 45.9), FLOORS[-1], ROOF, "cladding")
    curtain((CE, CN), (CE, CS), FLOORS, 2.6)
    f.wall((CE, CN), (CE, CS), FLOORS[-1], ROOF, "cladding")
    f.slab(rect(CE, 20.5, LE, 45.9), LOW, "cladding", down=True)
    for x in (-110.0, -106.0, -102.0):                        # rows of small ceiling lights
        f.flat([((x, 22), LOW - .02), ((x, 44.5), LOW - .02), ((x + .16, 44.5), LOW - .02), ((x + .16, 22), LOW - .02)],
               "white")
    for y, near, normal in ((20.5, CS, (0, 1)), (45.9, CN, (0, -1))):
        a, b = ((LE, y), (CE, y)) if normal[1] > 0 else ((CE, y), (LE, y))
        length, u, n = side(a, b)
        f.wall(a, b, BASE, 0, "concrete")
        s = 1.6
        f.wall(a, along(a, u, n, s), 0, LOW, "panel")
        curtain(along(a, u, n, s), along(a, u, n, length - s), (0, LOW), 2.8, "store")
        f.wall(along(a, u, n, length - s), b, 0, LOW, "cladding")
        doors((-102.3, y), normal)
        a, b = ((CE, y), (CE, near)) if normal[1] > 0 else ((CE, near), (CE, y))
        f.wall(a, b, BASE, LOW, "cladding")

    # ------------------------------------------------------------------ courtyard walls
    sills = ((L2 + 1.1, L2 + 3.8), (L3 + 1.0, L3 + 3.7), (L4 + 1.0, L4 + 3.7))
    def court(a, b, spans, foot=LOW):
        f.facade(a, b, ROOF, [(z0, z1, s, "pane", 3.2, .3) for (z0, z1), s in zip(sills, spans)], "panel", base=foot,
                 trim="frame")
        f.wall(a, b, BASE, 0, "concrete")
        curtain(a, b, (0, LOW), 3.1, "store")

    nw, ne, se, sw = (CW, CN), (CE, CN), (CE, CS), (CW, CS)
    court(nw, ne, ([(6, 18.4), (24.2, 32.2)], [(6, 14), (20.2, 32.2)], [(6, 17), (24.2, 32.2)]))
    court(se, sw, ([(4, 32)], [(4, 32)], [(5, 13), (19, 31)]))
    court(sw, nw, ([(3, 14.2), (20, 31)], [(3, 31)], [(3, 11), (17, 31)]))
    for x in (-146.1, -116.6):
        doors((x, CS), (0, 1))
    x0, x1, deck = -143.0, CE, 18.4
    for z in (L2, L3):                                        # walkways along the south wing
        f.flat([((x0, CS), z), ((x1, CS), z), ((x1, deck), z), ((x0, deck), z)], "concrete")
        f.flat([((x0, CS), z - .35), ((x1, CS), z - .35), ((x1, deck), z - .35), ((x0, deck), z - .35)][::-1], "cladding")
        rail([(x0, CS), (x0, deck), (x1, deck)], z - .35, 1.5)
    for x in (-141.5, -132.5, -123.5, -114.5):
        m.post((x, 17.9), L3 - .35, .28, "white", sides=8)

    # White slatted sunshade: closed along the north, open over the middle.
    z = 22.35
    beams = (CW + .15, -144.2, -139.2, -134.2, -129.2, -124.2, -119.2, CE - .15)
    for x in beams:
        m.beam((x, CS), (x, CN), z, z, .3, .5, "white")
    for y in (CS + .15, 18.6, 38.2, CN - .15):
        m.beam((CW, y), (CE, y), z, z, .3, .5, "white")
    def slats(x0, x1, y0, y1, pitch):
        count = round((y1 - y0) / pitch)
        for i in range(count):
            y = y0 + (i + .5) * (y1 - y0) / count
            strip = [((x0, y), z - .15), ((x1, y), z - .15), ((x1, y), z + .15), ((x0, y), z + .15)]
            f.flat(strip, "white")
            f.flat(strip[::-1], "white")
    slats(CW, CE, 38.4, CN - .3, .72)
    slats(CW, CE, CS + .3, 18.5, .72)
    slats(CW, -144.2, 18.7, 38.1, .72)
    slats(-119.2, CE, 18.7, 38.1, .72)

    # ------------------------------------------------------------------ north and west sides
    north = lambda x0, x1, y=N: ((x1, y), (x0, y))
    for x0, x1 in ((W, entry[0]), (entry[1], -148.7), (-115.5, PW)):
        f.wall(*north(x0, x1), LOW, ROOF, "panel")
    f.wall(*north(-148.7, -115.5), 21.6, ROOF, "panel")
    f.wall(*north(-148.7, -115.5), LOW, 6.3, "panel")
    finned(*north(-148.7, -115.5), 6.3, 21.5, 2.0, 13)
    f.wall(*north(W, entry[0]), BASE, LOW, "stone")
    f.wall(*north(entry[1], PW), BASE, LOW, "stone")
    a, b = north(*entry)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, LOW), 3.1, "store")
    curtain(a, b, FLOORS, 3.1)
    f.wall(a, b, FLOORS[-1], ROOF, "cladding")
    doors((-160.48, N), (0, 1), z=.03)

    a, b = (W, N), (W, S)
    f.wall(a, b, LOW, ROOF, "panel")
    f.wall(a, (W, .4), BASE, LOW, "stone")
    for t, width in ((8.0, 1.2), (15.3, 2.3), (19.4, 1.2), (28.1, 2.3), (34.6, 1.2), (43.3, 2.3), (49.8, 1.2),
                     (58.5, 2.3)):
        slot(a, b, t, width)
    for y in (44.74, 51.54):
        doors((W, y), (-1, 0))
    shed = rect(-188.9, 59.7, W, 66.6)
    for i, (a, b) in enumerate(edges(shed)):
        if i != 1:
            f.wall(a, b, BASE, 5.2, "cladding")
    f.slab(shed, 5.2, "roof")
    f.solid(shed, -1.2, 5.2)

    # ------------------------------------------------------------------ north-east pavilion
    mid, TOP = -95.6, L3
    a, b = (PE, PN), (PW, PN)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, 4.2, 8.5, TOP), 3.3, "store")
    fins(a, b, 20, 4.2, 13.7, .5, .22, "fin")
    f.wall((PW, PN), (PW, N), BASE, 0, "concrete")
    curtain((PW, PN), (PW, N), (0, 4.2, 8.5, TOP), 3.0, "store")
    for p, q in (((mid, PN), (PW, PN)), ((PW, PN), (PW, N))):  # full-height west part with a dark metal top
        curtain(p, q, (TOP, L4, 21.2), 3.6)
        f.wall(p, q, 21.2, ROOF, "cladding")
    a, b = (PE, PS), (PE, PN)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, 4.2, 8.5, TOP), 3.1, "store")
    a, b = (-85.5, PS), (PE, PS)
    f.wall(a, b, BASE, 0, "concrete")
    curtain(a, b, (0, 4.2, 8.5, TOP), 2.7, "store")
    f.wall((-85.5, CN), (-85.5, PS), BASE, TOP, "cladding")
    f.wall((-87.9, CN), (-85.5, CN), BASE, 0, "concrete")
    curtain((-87.9, CN), (-85.5, CN), (0, 4.2, 8.5, TOP), 2.4, "store")
    # perforated metal screen wrapping the south-east corner
    high = TOP + 1.15
    corner = [(-85.6, PS - .35), (PE + .35, PS - .35), (PE + .35, 63.6)]
    for a, b in zip(corner, corner[1:]):
        f.wall(a, b, 4.5, high, "screen")
        f.wall(b, a, TOP, high, "screen")
    f.flat([((PE, 63.6), 4.5), ((PE, 63.6), high), ((PE + .35, 63.6), high), ((PE + .35, 63.6), 4.5)], "frame")
    f.flat([((-85.6, PS - .35), 4.5), ((-85.6, PS - .35), high), ((-85.6, PS), high), ((-85.6, PS), 4.5)], "frame")
    f.slab([corner[0], corner[1], (PE + .35, PS), (-85.6, PS)], 4.5, "frame", down=True)
    f.slab(rect(PE, PS - .35, PE + .35, 63.6), 4.5, "frame", down=True)
    # terrace, upper floors set back, balcony and the big roof over them
    back, front = -85.8, 66.0
    f.slab([(-85.8, CN), (-85.5, CN), (-85.5, PS), (PE, PS), (PE, PN), (mid, PN), (mid, front), (back, front)], TOP, "deck")
    rail([(PE, 63.6), (PE, PN), (mid, PN)], TOP)
    curtain((back, CN), (back, front), (TOP, L4, ROOF), 3.2)
    curtain((back, front), (mid, front), (TOP, L4, ROOF), 3.2)
    curtain((mid, front), (mid, PN), (TOP, L4, ROOF), 3.6)
    curtain((te, CN), (back, CN), (TOP, L4, ROOF), 2.1)
    ledge = rect(mid, front, -86.2, 72.7)
    f.slab(ledge, 16.5, "white", down=True)
    f.slab(ledge, L4, "deck")
    for a, b in (((-86.2, front), (-86.2, 72.7)), ((-86.2, 72.7), (mid, 72.7))):
        f.glass(a, b, 16.5, L4 + 1.1, "store", 3.1)
        f.flat([(b, L4), (a, L4), (a, L4 + 1.1), (b, L4 + 1.1)], "rail")
    column = [(-87.0 + .34 * math.cos(math.tau * i / 8), 71.9 + .34 * math.sin(math.tau * i / 8)) for i in range(8)]
    box(column, TOP, 16.5, "white")
    box(column, L4, 23.0, "white")
    canopy = [(mid, 47.7), (-76.6, 47.7), (-76.6, 73.9), (mid, 73.9)]
    box(canopy, 23.0, 23.6, "zinc", "roof", "zinc")
    f.solid(canopy, 23.0, 23.6)
    for y in (52.5, 57.5, 62.5, 67.5, 72.0):
        x0 = back if y < front else mid
        f.flat([((x0, y), 22.5), ((-76.8, y), 22.8), ((-76.8, y), 23.0), ((x0, y), 23.0)], "frame")
        f.flat([((x0, y), 22.5), ((-76.8, y), 22.8), ((-76.8, y), 23.0), ((x0, y), 23.0)][::-1], "frame")
    # open steel screen between the terrace and the roof on the south side
    y = PS - .25
    for x in (-85.5, -82.8, -80.1, PE + .25):
        m.beam((x, y), (x, y), high, 23.0, .16, .16, "frame")
    for z_ in (16.4, 18.6, 20.8):
        m.beam((-85.5, y), (PE + .25, y), z_, z_, .1, .12, "frame")
    # entrance portal
    y0, y1, reach = 66.6, 70.9, 1.9
    box(rect(PE, y0, PE + reach, y0 + .5), BASE, 3.5, "cladding")
    f.solid(rect(PE, y0, PE + reach, y0 + .5), -1.2, 3.5)
    box(rect(PE, y0, PE + reach, y1), 3.5, 4.1, "cladding", "zinc", "soffit")
    doors((PE, 68.9), (1, 0), width=3.0)

    # ------------------------------------------------------------------ roofs and rooftop plant
    outer = [(W, S), (E, S), (E, CS), (LE, CS), (LE, CN), (mid, CN), (mid, PN), (PW, PN), (PW, N), (W, N)]
    hole = [nw, ne, se, sw]
    f.slab(outer, ROOF - .45, "roof", holes=[hole])
    f.slab([(mid, CN), (back, CN), (back, front), (mid, front)], ROOF - .45, "roof")
    f.coping(outer, ROOF, .1, "zinc", back=ROOF - .45)
    f.coping(hole, ROOF, .1, "zinc", back=ROOF - .45)
    for ring, top in ((rect(-173.8, 15.7, -161.0, 49.2), 27.1), (rect(-161.0, 40.2, -152.2, 50.0), 28.6),
                      (rect(-161.0, 15.6, -152.2, 23.4), 28.6)):
        for a, b in edges(ring):
            f.wall(a, b, ROOF - .45, top, "cladding")
        f.slab(ring, top, "roof")
    box(rect(-159.8, 29.0, -156.6, 38.5), ROOF - .45, 26.6, "zinc", "zinc")

    # ------------------------------------------------------------------ collision: ground floor, then everything above it
    g = -1.2
    f.solid([(W, .4), (entry[0], .4), (entry[0], 3.7), (entry[1], 3.7), (entry[1], .4), (-115.1, .4), *base,
             (-79.7, CS), (tw, CS), (tw, 20.5), (CE, 20.5), (CE, CS), (CW, CS), (CW, CN), (CE, CN), (CE, 45.9), (tw, 45.9),
             (tw, CN), (-85.5, CN), (-85.5, PS), (PE, PS), (PE, PN), (PW, PN), (PW, N), (W, N)], g, LOW)
    f.solid(rect(W, S, E, CS), LOW, ROOF)
    f.solid(rect(W, CS, CW, CN), LOW, ROOF)
    f.solid(rect(W, CN, back, N), LOW, ROOF)
    f.solid(rect(CE, CS, LE, CN), LOW, ROOF)
    f.solid(rect(PW, CN, PE, PN), LOW, TOP)
    f.ramps()


FORMS = {"ecs_west": ecs_west}

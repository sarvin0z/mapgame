"""Engineering and Computer Science West and South.

West: four storeys round an open courtyard, bridged by a glass link.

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


class Levelled(Forms):
    """Slabs follow the recipe's `raise` like every other part."""

    def slab(self, ring, z, tile, down=False, holes=()):
        super().slab(ring, self.m.level(z), tile, down, holes)


def ecs_west(m):
    f = Levelled(m)                             # `raise`: scan heights start 0.5 m below the building's seat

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
            m.quad("pane", [(at(l, .03), lo), (at(r, .03), lo), (at(r, .03), hi), (at(l, .03), hi)],
                   ((1 / 3, 0), (2 / 3, 0), (2 / 3, 1), (1 / 3, 1)))           # one of the tile's three lights
            rail = hi - .76 * (hi - lo)
            f.flat([(at(l, .04), rail - .04), (at(r, .04), rail - .04), (at(r, .04), rail + .04),
                    (at(l, .04), rail + .04)], "screen_low")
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


# ---------------------------------------------------------------------- Engineering and Computer Science South
def ecs_south(m):
    """Three storeys of limestone with blue ribbon windows, behind a fan-shaped pavilion and a curved hall.

    Heights: the 2018 scan, less the seat (0.68 m). South-west side: photo 69. South-east side: web
    photo 29, confirmed as current by the owner. The north side is in no photo and repeats the ribbons.
    """
    f = Forms(m)
    TOP, LOWROOF, HALL = 15.0, 6.2, 7.25
    R1, R2, R3 = (1.7, 3.1), (6.1, 7.5), (10.5, 11.9)      # window bands
    LIME = "lime"

    def box(ring, z0, z1, tile, top=None):
        for a, b in edges(ring):
            f.wall(a, b, z0, z1, tile)
        if top:
            f.slab(ring, z1, top)

    def ribbon(a, b, rows, base=BASE):
        f.facade(a, b, TOP - .12, [(z0, z1, [span], "ribbon", 5.6, .12) for (z0, z1), span in rows], LIME, base=base,
                 trim="silver")

    def barrel(a, b, z, r, back=0.0):
        """Half-round metal eave between two piers; `back` sets it behind the line a-b."""
        length, u, n = side(a, b)
        steps = 6
        arc = [(r * math.cos(t), z + r * math.sin(t)) for t in (math.pi * (i / steps - .5) for i in range(steps + 1))]
        ends = [[(along(p, u, n, 0, d - back), h) for d, h in arc] for p in (a, b)]
        for i in range(steps):
            f.flat([ends[0][i], ends[1][i], ends[1][i + 1], ends[0][i + 1]], "silver")
        for points, flip in ((ends[0], True), (ends[1], False)):
            for i in (0, 2, 4):
                quad = [points[0], points[i + 1], points[i + 2], points[min(i + 3, steps)]] if i else points[:4]
                if i == 4:
                    quad = [points[0], points[5], points[6], points[6]]
                f.flat(quad[::-1] if flip else quad, "zinc")

    def doors(p, n, width=1.9, z=.03):
        f.doors(p, (-n[1], n[0]), n, z=z, width=width, out=.06)

    # ------------------------------------------------------------------ main block
    WX, EX, SY = -54.3, 42.8, 39.1
    TW = ((-41.4, -36.6), (1.7, 5.6))                        # glass stair towers on the south side
    ribbon((WX, SY), (TW[0][0], SY), [(R2, (.8, 12.2)), (R3, (.8, 12.2))])
    ribbon((TW[0][1], SY), (TW[1][0], SY), [(R3, (.3, 34.8))], LOWROOF - .1)
    ribbon((TW[1][1], SY), (21.4, SY), [(R3, (5.0, 15.8))], LOWROOF - .1)
    ribbon((21.4, SY), (EX, SY), [(R2, (.9, 20.8)), (R3, (0, 20.8))])
    ribbon((EX, SY), (EX, 70.8), [(R2, (.8, 30.9)), (R3, (.8, 30.9))])
    ribbon((EX, 70.8), (11.8, 70.8), [(R1, (.8, 28)), (R2, (.8, 28)), (R3, (.8, 28))])
    f.wall((11.8, 70.8), (11.8, 80.2), BASE, TOP - .12, LIME)
    ribbon((11.8, 80.2), (-36.6, 80.4), [(R1, (11, 47.6)), (R2, (11, 47.6)), (R3, (11, 47.6))])
    f.wall((-36.6, 80.4), (-41.6, 80.4), BASE, .05, LIME)
    f.glass((-36.6, 80.4), (-41.6, 80.4), .05, 7.5, "tower", 5)
    f.glass((-36.6, 80.4), (-41.6, 80.4), 7.5, TOP - .12, "tower", 5)
    doors((-39.36, 80.4), (0, 1))
    f.wall((-41.6, 80.4), (-41.6, 71.2), BASE, TOP - .12, LIME)
    ribbon((-41.6, 71.2), (WX, 71.2), [(R2, (.8, 11.9)), (R3, (.8, 11.9))])
    ribbon((WX, 71.2), (WX, SY), [(R1, (.8, 31.3)), (R2, (.8, 31.3)), (R3, (.8, 31.3))])
    doors((-52.62, SY), (0, -1), .95)
    doors((-53.4, 71.2), (0, 1), .95)
    for x0, x1 in TW:
        y = SY - .7
        f.wall((x0, SY), (x1, SY), LOWROOF - .1, TOP - .12, LIME)
        f.glass((x0, y), (x1, y), LOWROOF, 10.4, "tower", 5)
        f.glass((x0, y), (x1, y), 10.4, 14.6, "tower", 5)
        for x, a, b in ((x0, SY, y), (x1, y, SY)):
            f.glass((x, a), (x, b), LOWROOF, 10.4, "tower", 1)
            f.glass((x, a), (x, b), 10.4, 14.6, "tower", 1)
        f.slab(rect(x0, y, x1, SY), 14.6, "zinc")
    outer = [(WX, SY), (EX, SY), (EX, 70.8), (11.8, 70.8), (11.8, 80.2), (-41.6, 80.4), (-41.6, 71.2), (WX, 71.2)]
    f.coping(outer, TOP - .12, .12, "zinc", back=TOP - .4)
    f.slab(outer, TOP - .4, "roof")
    f.solid(outer, -1.2, TOP)
    box(rect(6.0, 45.0, 10.5, 51.2), TOP - .4, 17.3, "cladding", "roof")

    # ------------------------------------------------------------------ curved hall: two walls with a door between
    first = [(-18.95, -1.2), (-14.5, -1.15), (-10.15, -.58), (-4.8, .95), (.21, 3.26)]
    second = [(1.58, 4.11), (5.72, 6.68), (10.52, 10.82), (14.53, 15.7), (16.54, 18.71), (19.26, 25.04), (20.4, 28.67),
              (21.2, 33.0), (21.41, 36.49), (21.4, SY)]
    west = [(-18.3, 16.2), (-18.95, -1.2)]
    for run in (west, first, second):
        for a, b in zip(run, run[1:]):
            _, u, n = side(a, b)
            f.wall(a, b, BASE, HALL - .1, LIME)
            c, d = along(a, u, n, 0, -.5), along(b, u, n, 0, -.5)
            f.flat([(a, HALL - .1), (b, HALL - .1), (b, HALL), (a, HALL)], "zinc")
            f.flat([(a, HALL), (b, HALL), (d, HALL), (c, HALL)], "zinc")
            f.flat([(d, LOWROOF), (c, LOWROOF), (c, HALL), (d, HALL)], "lime_plain")
    a, b = first[-1], second[0]                               # recessed side door under a metal hood
    _, u, n = side(a, b)
    c, d = f.niche(a, b, 0, LOWROOF, 1.6, tile="lime_plain", floor="concrete")
    f.wall(a, b, BASE, 0, "lime_plain")
    f.glass(c, d, .02, LOWROOF, "grid", 2)
    f.flat([(c, LOWROOF), (d, LOWROOF), (d, HALL), (c, HALL)], "lime_plain")
    for p, q in (((a, c)), ((d, b))):
        f.flat([(p, LOWROOF), (q, LOWROOF), (q, HALL), (p, HALL)][::-1], "lime_plain")
    doors(along(c, u, n, math.dist(a, b) / 2, 0), n, 1.3)
    barrel(along(a, u, n, .05), along(b, u, n, -.05), 4.6, .7, back=-.1)

    # ------------------------------------------------------------------ pavilion: stone piers in a fan, glass between, metal eaves
    centre = (-20.6, 35.8)
    line = [(-43.7, 36.58), (-43.06, 32.02), (-41.56, 27.86), (-39.05, 23.41), None,
            (-34.66, 18.31), (-31.16, 15.68), (-26.65, 13.64), (-21.4, 12.3)]

    def rock(a, u, n, w, z0, z1):
        p, q = along(a, u, n, -w - .03, .04), along(a, u, n, w + .03, .04)
        f.flat([(p, z0), (q, z0), (q, z1), (p, z1)], "rock")

    def pier(p, u, n, top, half=.65, inward=3.2, ahead=.45, bands=(2.3, 4.7)):
        ring = [along(p, u, n, -half, ahead), along(p, u, n, half, ahead), along(p, u, n, half, -inward),
                along(p, u, n, -half, -inward)]
        for i, (a, b) in enumerate(edges(ring)):
            if i != 2:
                f.wall(a, b, BASE, top, LIME)
            else:
                f.wall(a, b, LOWROOF, top, "lime_plain")
            _, eu, en = side(a, b)
            a1, b1 = along(a, eu, en, -.06, .06), along(b, eu, en, .06, .06)
            f.flat([(a1, top), (b1, top), (b1, top + .14), (a1, top + .14)], "white")
        cap = [along(p, u, n, -half - .06, ahead + .06), along(p, u, n, half + .06, ahead + .06),
               along(p, u, n, half + .06, -inward - .06), along(p, u, n, -half - .06, -inward - .06)]
        f.slab(cap, top + .14, "white")
        front = along(p, u, n, 0, ahead)
        for z in bands:
            rock(front, u, n, half, z, z + .3)
        rock(front, u, n, half, top - .8, top)
        f.solid(ring, -1.2, top)

    for p in filter(None, line):
        d = math.dist(p, centre)
        n = tuple((p[k] - centre[k]) / d for k in range(2))
        pier(p, (-n[1], n[0]), n, 7.1)
    for a, b in zip(line, line[1:]):
        if a and b:
            _, u, n = side(a, b)
            c, d = along(a, u, n, 0, -.7), along(b, u, n, 0, -.7)
            f.wall(c, d, BASE, .05, "lime_plain")
            f.glass(c, d, .05, 5.5, "grid", 3)
            barrel(along(a, u, n, .55), along(b, u, n, -.55), 5.75, .7, back=.45)
    # last bay runs into the hall's west wall
    a, b = (-21.4, 13.0), (-18.5, 13.0)
    f.wall(a, b, BASE, .05, "lime_plain")
    f.glass(a, b, .05, LOWROOF, "grid", 3)

    # entrance: two pairs of doors behind a porch of four piers and two eaves
    p, q = (-42.27, 20.31), (-37.38, 15.02)
    length, u, n = side(p, q)
    at = lambda t, d=0: along(p, u, n, t, d)
    for t in (.65, length - .65):
        pier(at(t), u, n, 5.85, inward=1.5, ahead=0)
        front = at(t, .05)
        for size, tile, lift in ((.44, "frame", 0), (.29, "white", .02)):
            f.flat([(along(front, u, n, 0, lift), 3.55 - size), (along(front, u, n, size, lift), 3.55),
                    (along(front, u, n, 0, lift), 3.55 + size), (along(front, u, n, -size, lift), 3.55)], tile)
    barrel(at(1.2), at(length - 1.2), 4.45, .62, back=.35)
    barrel(at(1.4), at(length - 1.4), 5.75, .66, back=1.7)
    back = 4.1
    f.flat([(at(1.2, -.4), 3.83), (at(length - 1.2, -.4), 3.83), (at(length - 1.2, -back), 3.83), (at(1.2, -back), 3.83)][::-1],
           "soffit")
    f.flat([(at(1.2, -.4), 5.07), (at(length - 1.2, -.4), 5.07), (at(length - 1.2, -1.8), 5.1), (at(1.2, -1.8), 5.1)], "zinc")
    f.flat([(at(.4, -1.8), 5.0), (at(length - .4, -1.8), 5.0), (at(length - .4, -1.8), LOWROOF), (at(.4, -1.8), LOWROOF)],
           "lime_plain")
    f.glass(at(.6, -back), at(length - .6, -back), .02, 3.83, "grid", 3)
    f.pave(-41.6, 17.6, -37.4, 21.6, "concrete", lift=.06)
    for t in (length / 2 - 1.35, length / 2 + 1.35):
        doors(at(t, -back), n, z=.05)
    for t, sign in ((.55, 1), (length - .55, -1)):            # side walls of the porch
        a, b = (at(t, -back), at(t, -1.5)) if sign > 0 else (at(t, -1.5), at(t, -back))
        f.wall(a, b, BASE, 5.0, "lime_plain")
        f.wall(b, a, BASE, LOWROOF, "lime_plain")

    # low roof over the pavilion and the hall
    inner = [along(s, *side(s, e)[1:], 0, -.45) for s, e in zip(line[:3], line[1:4])]
    roof = [(-43.2, SY), *inner, (-38.7, 23.3), at(0, -1.8), at(length, -1.8), (-34.3, 18.6), (-31.0, 16.1), (-26.6, 14.1),
            (-21.4, 12.8), (-18.6, 13.0), (-18.9, -.8), (-10.2, -.2), (0, 3.6), (1.5, 4.5), (5.4, 7.1), (10.2, 11.2),
            (14.1, 16.0), (18.8, 25.2), (20.9, 36.5), (20.9, SY)]
    f.slab(roof, LOWROOF, "roof")
    f.wall((-43.2, SY), (-43.6, 36.6), BASE, LOWROOF, "lime_plain")
    g = -1.2
    f.solid([(-43.2, SY), (-43.0, 36.6), (-42.4, 32.2), (-40.9, 28.2), at(.5, -back), at(length - .5, -back), (-31.0, 16.3),
             (-26.5, 14.3), (-21.4, 13.0), (-18.6, 13.0), (-18.95, -1.2), *first[1:], *second], g, LOWROOF)

    # ------------------------------------------------------------------ east door and the sign wall by the road
    doors((EX, 54.75), (1, 0))
    barrel((EX, 53.0), (EX, 56.5), 3.6, .75, back=-.35)
    a, b = (-52.0, 13.7), (-47.0, 7.7)
    length, u, n = side(a, b)
    ring = [a, b, along(b, u, n, 0, -.5), along(a, u, n, 0, -.5)]
    foot = min(m.ground(a), m.ground(b))
    top = foot + 1.95
    box(ring, foot - .5, top, LIME)
    cap = [along(a, u, n, -.08, .08), along(b, u, n, .08, .08), along(b, u, n, .08, -.58), along(a, u, n, -.08, -.58)]
    for p, q in edges(cap):
        f.flat([(p, top), (q, top), (q, top + .12), (p, top + .12)], "rock")
    f.slab(cap, top + .12, "rock")
    f.solid(ring, foot - .5, top)
    s, e = along(a, u, n, .8, .02), along(b, u, n, -.4, .02)
    f.flat([(s, foot + .45), (e, foot + .45), (e, foot + 1.7), (s, foot + 1.7)], "rock")
    middle = along(a, u, n, length / 2 + .2, .04)
    f.letters("ENGINEERING", middle, n, foot + 1.2, .32, 2.6, "letters", sign=True)
    f.letters("& COMPUTER SCIENCE COMPLEX", middle, n, foot + .65, .32, 5.4, "letters", sign=True)
    f.ramps()


FORMS = {"ecs_west": ecs_west, "ecs_south": ecs_south}

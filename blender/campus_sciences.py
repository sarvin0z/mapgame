"""Sciences Building: a laboratory bar and a west wing that meet over an open entrance corner.

Heights: the 2018 USGS scan (building topped out), less its floor level of 2.05 m. Ground-floor lines: the
map. Openings and finishes: the owner's photos 43-45 and 49-51 (November 2026), and web photos 30 (from
the south-east, above) and 31 (north-west corner), both confirmed as current by the owner. The north
side is only seen at an angle in photo 31.
"""
import math

from atlas_buildings import along, side
from campus_engineering import Levelled, edges
from campus_forms import BASE, rect

DEEP = -3.4                                  # foot of the walls where the ground falls away to the east


def sciences_building(m):
    f = Levelled(m)
    TOP, ROOF = 20.9, 20.2                    # parapet and roof
    F2, F3, F4 = 5.0, 10.0, 15.1              # storeys above the ground floor
    W, X, E, OUT = -56.0, -42.0, 49.3, 52.6   # west face, inner line of the west wing, east faces
    S, P, L, N = 280.5, 332.4, 340.4, 363.1   # south end, the two sides of the passage, north face
    SOFFIT = 8.9
    MID, MIDTOP = -28.6, 15.7                 # quad side of the west wing's lower part

    def sheet(a, b, z0, z1, tile):
        f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], tile)

    def bays(a, b, z0, z1, tile, bay, flip=False):
        """Storey-high tiles; every other storey is mirrored so the windows do not line up."""
        length, u, n = side(a, b)
        count = max(1, round(length / bay))
        uv = ((1, 0), (0, 0), (0, 1), (1, 1)) if flip else ((0, 0), (1, 0), (1, 1), (0, 1))
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            m.quad(tile, [(p, z0), (q, z0), (q, z1), (p, z1)], uv)

    def stone(a, b, z0, z1, rib=0.0):
        """Ribbed limestone up to `rib`, smooth above."""
        if rib > z0:
            f.wall(a, b, z0, rib, "rib")
        f.wall(a, b, max(z0, rib), z1, "lime")

    def screen(a, b, z0, z1, windows=(), off=.55):
        """Folded metal fins standing off the wall, with the storeys that have windows marked."""
        length, u, n = side(a, b)
        c, d = along(a, u, n, 0, off), along(b, u, n, 0, off)
        cuts = [z for z in (F2, F3, F4) if z0 + .7 < z < z1 - .7]
        for lo, hi in zip([z0, *cuts], [*cuts, z1]):
            level = 1 + sum(z <= lo + .7 for z in (F3, F4))
            bays(c, d, lo, hi, "finwin" if level in windows else "fins", 9, level == 2)
        for p, q in ((a, c), (d, b)):
            sheet(p, q, z0, z1, "steel")
        count = round(length / 1.05)          # every fourth fin stands proud, at two depths
        for i in range(count):
            t, deep, low = (i + .5) * length / count, (.2, .32, .24)[i % 3], (0, .3, .12, .45)[i % 4]
            l, r = along(c, u, n, t - .07), along(c, u, n, t + .07)
            tip = along(c, u, n, t, deep)
            sheet(l, tip, z0 - low, z1 + .1, "fin")
            sheet(tip, r, z0 - low, z1 + .1, "fin")
        f.flat([(a, z0), (b, z0), (d, z0), (c, z0)], "shade")
        f.flat([(c, z1), (d, z1), (b, z1), (a, z1)], "steel")

    def slits(a, b, places, width, tile="slot", out=.04):
        """Single tall windows: (distance along the wall, sill, head)."""
        _, u, n = side(a, b)
        for t, z0, z1 in places:
            sheet(along(a, u, n, t, out), along(a, u, n, t + width, out), z0, z1, tile)

    # ------------------------------------------------------------------ west wing, street side and south end
    stone((W, P), (W, S), BASE, 4.5, 3.4)
    screen((W, 349.9), (W, P), SOFFIT + .9, TOP - .2, (2, 3))
    screen((W, P), (W, S), 4.5, TOP - .2, (1, 2, 3))
    stone((W, S), (X, S), BASE, TOP - .15, 4.6)
    stone((X, S), (-27.1, S), BASE, 22.3, 4.6)
    slits((X, S), (-27.1, S), [(12.3, 5.4, 9.6), (12.3, 10.4, 14.7), (12.3, 15.5, 19.8)], 2.0)
    stone((-27.1, S), (-27.1, 286.8), BASE, 22.3, 4.2)
    slits((-27.1, S), (-27.1, 286.8), [(1.7, 5.4, 9.6), (1.7, 10.4, 14.6)], 1.3)
    slits((-27.1, S), (-27.1, 286.8), [(2.0, .05, 2.5)], 1.9, "doors")
    stone((-27.1, 286.8), (X, 286.8), BASE, 22.3)
    f.wall((X, 286.8), (X, S), ROOF, 22.3, "lime")
    f.slab(rect(X, S, -27.1, 286.8), 22.25, "roof")

    # ------------------------------------------------------------------ west wing, quad side
    f.wall((MID, 286.8), (MID, P), BASE, .02, "plain")
    f.glass((MID, 286.8), (MID, P), .02, 4.0, "store", 4.0)
    for y in (291.0, 308.0, 326.5):
        f.doors((MID, y), (0, 1), (1, 0), z=.04, width=1.9, out=.05, height=2.5)
    f.wall((MID, P), (-33.5, P), BASE, .02, "plain")
    f.glass((MID, P), (-33.5, P), .02, 4.0, "store", 4.9)
    CX, CY = -26.7, 333.9                     # metal canopy round the corner
    canopy = [(MID, 286.8), (CX, 286.8), (CX, CY), (-33.5, CY), (-33.5, P), (MID, P)]
    for a, b in list(edges(canopy))[1:4]:
        sheet(a, b, 4.0, 5.1, "steel")
    for z, down in ((4.0, True), (5.1, False)):
        f.slab(canopy, z, "shade" if down else "metal", down=down)
    for a, b in (((MID, 286.8), (MID, P)), ((MID, P), (X, P))):
        z0 = 5.1 if a[1] < P else F2
        bays(a, b, z0, F3 + .1, "stonewin", 7.5, True)
        bays(a, b, F3 + .1, MIDTOP - .6, "stonewin", 7.5)
        f.wall(a, b, MIDTOP - .6, MIDTOP - .15, "lime")
    f.wall((-33.5, P), (X, P), BASE, 4.0, "rib")
    f.wall((-33.5, P), (X, P), 4.0, F2, "lime")
    f.wall((X, P), (W, P), BASE, 5.4, "rib")
    f.wall((X, P), (W, P), 5.4, SOFFIT, "lime")
    f.letters("SCIENCES BUILDING", (-44.9, P + .05), (0, 1), 2.75, .42, 5.0, "dark")
    mid = [(X, 286.8), (MID, 286.8), (MID, P), (X, P)]
    f.slab(mid, MIDTOP - .5, "roof")
    for a, b in (((MID, 286.8), (MID, P)), ((MID, P), (X, P))):
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, -.35), along(b, u, n, 0, -.35)
        sheet(a, b, MIDTOP - .15, MIDTOP, "steel")
        f.flat([(a, MIDTOP), (b, MIDTOP), (d, MIDTOP), (c, MIDTOP)], "steel")
        sheet(d, c, MIDTOP - .5, MIDTOP, "plain")
    # set-back top storey, and the two storeys that bridge the passage
    bays((X, 286.8), (X, P), MIDTOP - .5, TOP - .15, "stonewin", 7.5)
    bays((X, P), (X, L), F4, TOP - .15, "stonewin", 7.5)
    bays((X, P), (X, L), F3, F4, "stonewin", 7.5, True)
    f.wall((X, P), (X, L), SOFFIT, F3, "lime")

    # ------------------------------------------------------------------ open entrance corner
    for i in range(2):
        for j in range(4):
            x0, x1 = W + 7 * i, W + 7 * (i + 1)
            y0, y1 = P + (N - P) * j / 4, P + (N - P) * (j + 1) / 4
            f.flat([((x0, y1), SOFFIT), ((x1, y1), SOFFIT), ((x1, y0), SOFFIT), ((x0, y0), SOFFIT)], "ceiling")
    G0, G1, GS = SOFFIT + 1.6, TOP - 1.6, 351.2
    glazed = (((X, N), (W, N), .5, 13.4), ((W, N), (W, 349.9), .6, N - GS))
    for a, b, s, e in glazed:                 # two-storey glass box in a pale frame
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        sheet(a, b, SOFFIT, G0, "pale")
        sheet(a, b, G1, TOP, "pale")
        sheet(a, at(s), G0, G1, "pale")
        sheet(at(e), b, G0, G1, "pale")
        c, d = f.niche(at(s), at(e), G0, G1, .3, tile="pale", floor="pale", ceiling="pale")
        f.glass(c, d, G0, G1, "curtain", 6.2)
    sheet((W, 349.9), (W, P), SOFFIT, SOFFIT + .9, "pale")
    f.wall((X, N), (X, 347.0), BASE, SOFFIT, "rib")
    f.wall((X, 347.0), (X, L), 7.6, SOFFIT, "lime")
    f.wall((X, 347.0), (X, L), BASE, .02, "plain")
    f.wall((X, 341.4), (X, L), .02, 7.6, "plain")
    for y0, y1 in ((347.0, 344.5), (343.9, 341.4)):
        f.glass((X - .02, y0), (X - .02, y1), .02, 7.6, "entry", 2.5)
        f.doors((X - .02, (y0 + y1) / 2), (0, -1), (-1, 0), z=.04, width=2.0, out=.05, height=3.0)
    sheet((X, 344.5), (X, 343.9), .02, 7.6, "plain")
    for p in ((-54.9, 362.0), (-49.2, 362.0), (-42.7, 362.0), (-54.9, 351.4), (-54.9, 340.8), (-42.7, 353.2)):
        m.post(p, SOFFIT, .42, "pale", sides=10)
    # low seat walls along the two planting beds
    for a, b in (((-55.6, 336.9), (-46.4, 334.9)), ((-50.9, 362.0), (-49.7, 356.0)), ((-49.7, 356.0), (-43.4, 355.4))):
        z = m.ground(a) + .1, m.ground(b) + .1
        m.beam(a, b, *z, .45, .75, "plain", collide=True)

    # ------------------------------------------------------------------ laboratory bar, quad side
    a, b = (X, L), (OUT, L)
    at = lambda x: (x, L)
    f.wall(a, at(-26), BASE, .1, "plain")
    f.wall(at(-26), at(31.5), DEEP, 1.6, "rib")
    f.glass(a, at(-26), .1, 5.0, "store", 4.0)
    f.glass(a, at(-16), F2, F3, "curtain", 6.5)
    f.glass(at(-16), at(8.5), F3, F4, "curtain", 6.1)
    f.glass(at(-11.6), at(4), F2 + 2.5, F3, "curtain", 5.2)
    f.wall(at(4), at(8.5), F4, TOP - .15, "lime")
    bays(at(4), at(OUT), F4, TOP - .15, "stonewin", 6.9)
    bays(at(24.7), at(OUT), F3, F4, "stonewin", 7, True)
    bays(at(24.7), at(OUT), F2, F3, "stonewin", 7)
    f.wall(at(31.5), b, 4.0, F2, "lime")
    f.wall(at(49.1), at(E), DEEP, 4.0, "rib")
    screen(a, at(-16), F3, TOP - .3, (3,))
    screen(at(-16), at(4), F4, TOP - .3, (3,))
    screen(at(-26), at(-11.6), 1.6, F2 + 1.0)
    screen(at(-11.6), at(8.5), 1.6, F3, (2,))
    screen(at(8.5), at(24.7), 1.6, F4, (2,))
    f.glass(at(-26), at(-11.6), F2, F3, "curtain", 4.8)
    slits(at(-26), at(24.7), [(3 + 4.4 * i, .35, 1.35) for i in range(11)], .9, "glassdark")
    f.wall(at(24.7), at(31.5), 1.6, F2, "lime")

    # ------------------------------------------------------------------ laboratory bar, east end and north side
    stone((OUT, L), (OUT, 353.4), 4.0, TOP - .15)
    slits((OUT, L), (OUT, 353.4), [(1.2, 5.0, 9.3), (1.7, 9.9, 14.3), (1.2, 14.9, 19.3)], 1.3)
    stone((OUT, 353.4), (E, 353.4), 4.0, TOP - .15)
    f.slab(rect(E, L, OUT, 353.4), 4.0, "shade", down=True)
    f.wall((E, L), (E, N), DEEP, 4.0, "rib")
    f.wall((E, 353.4), (E, N), 4.0, TOP - .15, "lime")
    f.glass((E + .02, L + .3), (E + .02, 343.3), -1.75, 1.3, "entry", 3)
    f.doors((E + .02, 347.27), (0, 1), (1, 0), z=-1.8, width=1.9, out=.05, height=2.4)
    f.wall((E, N), (40, N), DEEP, 2.4, "rib")
    f.wall((E, N), (40, N), 2.4, TOP - .15, "lime")
    f.wall((40, N), (-28, N), DEEP, 1.6, "rib")
    bays((40, N), (-28, N), 1.6, F3 - .2, "panel", 11.3)
    bays((40, N), (-28, N), F3 - .2, TOP - .15, "panel", 11.3, True)
    TX, TY = -28.0, N + .35                   # stone stair tower
    f.wall((TX, TY), (X, TY), BASE, 3.4, "rib")
    f.wall((TX, TY), (X, TY), 3.4, 24.2, "lime")
    for p, q, z in (((TX, 356.0), (TX, TY), ROOF), ((X, TY), (X, 356.0), ROOF), ((X, 356.0), (TX, 356.0), ROOF)):
        f.wall(p, q, z, 24.2, "lime")
    for p, q in (((TX, N), (TX, TY)), ((X, TY), (X, N))):
        sheet(p, q, BASE, ROOF, "plain")
    f.slab(rect(X, 356.0, TX, TY), 24.15, "roof")
    slits((TX, TY), (X, TY), [(3.0, 5.6, 8.6), (9.4, 7.4, 10.4), (3.0, 11.6, 14.6), (9.4, 16.2, 19.2)], .8)
    slits((TX, TY), (X, TY), [(10.6, .05, 2.5)], 1.9, "doors")

    # ------------------------------------------------------------------ roofs and rooftop rooms
    outer = [(W, S), (X, S), (X, L), (OUT, L), (OUT, 353.4), (E, 353.4), (E, N), (W, N)]
    f.coping(outer, TOP - .15, .15, "steel", back=ROOF)
    f.slab(outer, ROOF, "roof")

    def block(ring, z1, tile, skip=()):
        for i, (p, q) in enumerate(edges(ring)):
            sheet(p, q, ROOF, z1 - .15, "metal" if i in skip else tile)
            sheet(p, q, z1 - .15, z1, "steel")
        f.slab(ring, z1, "roof")

    block(rect(-53.5, 309, -44, 322), 24.0, "metal")
    block(rect(-27, 346, 2.5, 357.5), 23.6, "metal")
    block([(2.5, 343.4), (23, 343.4), (23, 346), (40.5, 346), (40.5, 359), (2.5, 359)], 25.5, "metal")
    f.wall((40.5, 348.4), (E - .02, 348.4), ROOF, 25.5, "lime")
    f.wall((E - .02, 348.4), (E - .02, 359.5), ROOF, 25.5, "lime")
    f.wall((E - .02, 359.5), (40.5, 359.5), ROOF, 25.5, "lime")
    f.wall((40.5, 359.5), (40.5, 359), ROOF, 25.5, "lime")
    f.slab(rect(40.5, 348.4, E - .02, 359.5), 25.5, "roof")

    # ------------------------------------------------------------------ one-storey hall
    hall = [(31.5, 316), (49.1, 316), (49.1, L), (31.5, L)]
    for p, q in (hall[:2], hall[1:3], (hall[3], hall[0])):
        f.wall(p, q, DEEP, 4.8, "rib")
    f.coping(hall, 4.8, .35, "steel", back=4.75)
    f.slab(hall, 4.75, "roof")
    slits(hall[1], hall[2], [(21.0, -1.75, .65)], 1.1, "steel")
    slits(hall[3], hall[0], [(14.0, -.2, 2.3), (17.9, -.2, 2.3)], 1.9, "doors")

    # ------------------------------------------------------------------ timber fan canopy in the quad
    def level(p, z):
        return m.ground(p) + z

    u, n = (.755, .656), (-.656, .755)
    front, back = (16.4, 293.1), (13.2, 296.4)
    ha, hb = level(front, 4.0), level(front, 6.3)
    for centre, half, z, reach in ((front, 6.8, ha, 6.6), (back, 7.4, hb, 4.9)):
        p, q = (along(centre, u, n, t) for t in (-half, half))
        m.beam(p, q, z, z, .16, .26, "dark")
        for t in (-reach, reach):
            foot = along(centre, u, n, t)
            m.beam(foot, foot, level(foot, -.1), z, .17, .17, "dark")
            m.solids["posts"].append([*foot, .12])
            m.solids.setdefault("postLevels", []).append([level(foot, -.1), z])
    slats = 19
    for i in range(slats):
        t = i / (slats - 1) * 2 - 1
        p, q = along(front, u, n, 3.4 * t, -.7), along(back, u, n, 9.2 * t, 4.6)
        slope = (hb - ha) / 4.6
        m.beam(p, q, ha + .25 - .7 * slope, hb + .3 + 4.6 * slope * .8, .09, .24, "timber")

    # ------------------------------------------------------------------ collision
    f.solid(rect(W, S, MID, P), -1.2, MIDTOP)
    f.solid(rect(X, S, -27.1, 286.8), -1.2, 22.2)
    f.solid(rect(W, S, X, N), SOFFIT, TOP)
    f.solid(rect(X, L, E, N), -2.4, TOP)
    f.solid(rect(E, L, OUT, 353.4), 4.0, TOP)
    f.solid(hall, -2.4, 5.1)
    f.solid(rect(MID, 286.8, CX, CY), 4.0, 5.1)
    f.ramps()


FORMS = {"sciences_building": sciences_building}

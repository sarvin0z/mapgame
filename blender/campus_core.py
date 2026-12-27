"""Buildings in the middle of the campus: ECS North, Jonsson, Founders North and its west annex, the energy
plant, both Student Services buildings and the Comet Student Center.

They use the shared `engineering` and `concrete_core` texture sheets, so none adds a texture. Roof heights are
the 2018 USGS scan less each building's seat, unless a docstring says otherwise.
"""
import math
from copy import copy
from functools import partial

from atlas_buildings import along, side
from campus_engineering import Levelled, edges
from campus_forms import BASE, Forms, rect, ribs, stone


def ccw(ring):
    ring = [tuple(p) for p in ring]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(ring))
    return ring if area > 0 else ring[::-1]


class Kit(Levelled):
    """Shorthand for plain blocks: strip walls, ribbon windows, flat windows, roofs and mapped doors."""

    def __init__(self, m, stone, trim, door="doors", roof="roof"):
        super().__init__(m)
        self.stone, self.trim, self.door, self.roof = stone, trim, door, roof

    def outline(self):
        return ccw(self.m.spec["outer"])

    def sheet(self, a, b, z0, z1, tile):
        self.flat([(a, z0), (b, z0), (b, z1), (a, z1)], tile)

    def ribbon(self, a, b, top, rows, glass, bay, ends=.8, depth=.15, tile=None, base=BASE):
        """Wall with one long sunk window for each (sill, head) in rows; short walls stay plain."""
        length = math.dist(a, b)
        if length < 2 * ends + 2:
            rows = []
        self.facade(a, b, top, [(z0, z1, [(ends, length - ends)], glass, bay, depth) for z0, z1 in rows],
                    tile or self.stone, base=base, trim=self.trim)

    def openings(self, a, b, z0, z1, tile, width, pitch, out=.03, frame=None, margin=1.0, rows=1.0):
        """Evenly spaced flat windows laid on a wall: two triangles each."""
        length, u, n = side(a, b)
        count = int((length - 2 * margin + pitch - width) // pitch)
        for i in range(max(0, count)):
            t = length / 2 + (i - (count - 1) / 2) * pitch
            if frame:
                p, q = (along(a, u, n, t + s * (width / 2 + .1), out - .015) for s in (-1, 1))
                self.sheet(p, q, z0 - .1, z1 + .1, frame)
            p, q = (along(a, u, n, t + s * width / 2, out) for s in (-1, 1))
            self.panes(p, q, z0, z1, tile, 1e9, rows)

    def glass(self, a, b, z0, z1, tile="pane", bay=3.0, out=0.0):
        """As Forms.glass; a (tile, rows) pair shows only the upper part of the tile."""
        if isinstance(tile, tuple):
            self.panes(a, b, z0, z1, tile[0], bay, tile[1])
        else:
            super().glass(a, b, z0, z1, tile, bay, out)

    def panes(self, a, b, z0, z1, tile, bay, rows=1.0):
        """Glazing that shows only the upper `rows` part of a tile with several rows of panes."""
        length, u, n = side(a, b)
        count = max(1, round(length / bay))
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            self.m.quad(tile, [(p, z0), (q, z0), (q, z1), (p, z1)], ((0, 1 - rows), (1, 1 - rows), (1, 1), (0, 1)))

    def band(self, a, b, z0, z1, tile, out=.03):
        _, u, n = side(a, b)
        self.sheet(along(a, u, n, 0, out), along(b, u, n, 0, out), z0, z1, tile)

    def lid(self, ring, top, edge=.2, tile=None, drop=.3):
        """Flashing, the inner face of a low parapet, and the roof."""
        tile = tile or self.trim
        for a, b in edges(ring):
            _, u, n = side(a, b)
            c, d = along(a, u, n, 0, -.3), along(b, u, n, 0, -.3)
            self.sheet(a, b, top - edge, top, tile)
            self.flat([(a, top), (b, top), (d, top), (c, top)], tile)
            if drop:
                self.sheet(d, c, top - drop, top, tile)
        self.slab(ring, top - drop, self.roof)

    def block(self, ring, z0, z1, tile, roof=None, edge=None, collide=False):
        """Closed box, for rooftop rooms and plain wings."""
        for a, b in edges(ring):
            self.wall(a, b, z0, z1 - (.2 if edge else 0), tile)
            if edge:
                self.sheet(a, b, z1 - .2, z1, edge)
        self.slab(ring, z1, roof or self.roof)
        if collide:
            self.solid(ring, z0, z1)

    def plate(self, ring, z0, z1, face, top=None, under=None, collide=True):
        """Roof plate or canopy with a visible underside."""
        for a, b in edges(ring):
            self.sheet(a, b, z0, z1, face)
        self.slab(ring, z1, top or face)
        self.slab(ring, z0, under or face, down=True)
        if collide:
            self.solid(ring, z0, z1)

    def entries(self, out=.06, height=2.4, skip=()):
        """Doors and level paving at every mapped entrance in the recipe."""
        for i, cfg in enumerate(self.m.recipe.get("access", [])):
            if i in skip:
                continue
            n = cfg["normal"]
            u, w = (-n[1], n[0]), cfg["width"] - .15
            a, b = (along(cfg["point"], u, n, s * w / 2, out) for s in (-1, 1))
            self.m.quad(self.door, [(a, .04), (b, .04), (b, .04 + height), (a, .04 + height)])
        self.ramps()


def night_glass(f, a, b, z0, z1, tile, bay=1.9, bar="white", rails=(), w=.035, patch=None):
    """Dark glass behind thin bars: plain glass cut from a dark tile, one sheet to three bays, with real bars on it.

    `patch` is the clear part of the tile (u0, u1, v0, v1); `rails` are the heights of level bars.
    """
    length, u, n = side(a, b)
    at = lambda t, d=0.0: along(a, u, n, t, d)
    u0, u1, v0, v1 = patch or (.06, .44, .08, .9)
    bays = max(1, round(length / bay))
    sheets = max(1, round(bays / 3))
    for i in range(sheets):
        p, q = at(length * i / sheets), at(length * (i + 1) / sheets)
        f.m.quad(tile, [(p, z0), (q, z0), (q, z1), (p, z1)], ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    for i in range(bays + 1):
        t = min(length - w, max(w, length * i / bays))
        f.sheet(at(t - w, .03), at(t + w, .03), z0, z1, bar)
    for z in rails:
        f.sheet(at(0, .035), at(length, .035), z - w, z + w, bar)


# ---------------------------------------------------------------------- Engineering and Computer Science North
def hall_wall(f, a, b, bays, windows, top):
    """Concrete wall with a strip of windows below the top edge, one pane to a bay.

    `windows` has a letter for each bay from a: d for a window two rows deep, s for one row; empty for a plain wall.
    """
    length, u, n = side(a, b)
    FOOT, ROW, IN = .82, 1.47, .12
    joint = lambda k: FOOT + ROW * k
    at = lambda i, out=0.0: along(a, u, n, length * i / bays, out)

    if not windows:
        f.wall(a, b, BASE, top, f.stone)
        return
    f.wall(a, b, BASE, joint(3), f.stone)
    f.wall(a, b, joint(5), top, f.stone)
    f.flat([(at(0, -IN), joint(5)), (at(bays, -IN), joint(5)), (at(bays), joint(5)), (at(0), joint(5))], "silver")
    i = 0
    while i < bays:
        j = i + 1
        while j < bays and windows[j] == windows[i]:
            j += 1
        deep = windows[i] == "d"
        sill = joint(3 if deep else 4)
        if not deep:
            f.wall(at(i), at(j), joint(3), sill, f.stone)
        low = 4 / 6 if deep else 5 / 6                       # the dark glass tile is two panes wide and six high
        f.m.quad("dusk", [(at(i, -IN), sill), (at(j, -IN), sill), (at(j, -IN), joint(5)), (at(i, -IN), joint(5))],
                 ((0, low), ((j - i) / 2, low), ((j - i) / 2, 1), (0, 1)))
        f.flat([(at(i), sill), (at(j), sill), (at(j, -IN), sill), (at(i, -IN), sill)], "silver")
        if deep:
            for k, (o, r) in ((i, (0, -IN)), (j, (-IN, 0))):
                f.flat([(at(k, o), sill), (at(k, r), sill), (at(k, r), joint(4)), (at(k, o), joint(4))], "silver")
        i = j


def ecs_north(m):
    """Three storeys of weathered tan concrete with dark ribbon windows, joined to ECS South by a wing on the south side.

    South side: seen behind the pavilion in photo 69. The north-east stair tower, the plain hall
    wall beside it are from the owner's photos 34 to 37, heights from the scan. The hall's
    north wall is from web photo 48 (compared by eye): the sizes of panels and windows are estimates. The other
    sides are in no photo: the west tower copies the east one, the hall's west wall the north one.
    """
    f = Kit(m, "tan_cast", "silver")
    TOP, ATRIUM, HALL = 14.15, 12.85, 9.0
    ROWS = ((.9, 2.3), (5.25, 6.65), (9.65, 11.05))
    A, B, C = (-54.4, 114.05), (-40.97, 114.05), (-40.97, 105.25)
    D, E, F = (2.4, 104.96), (2.3, 80.35), (11.8, 80.35)
    G, H, I = (11.8, 95.25), (43.2, 95.3), (43.2, 145.8)
    J, K = (6.64, 146.0), (.95, 146.0)
    L, M, N = (-36.3, 146.0), (-41.6, 145.6), (-54.4, 145.6)
    for a, b in ((A, B), (B, C), (C, D), (D, E), (F, G), (G, H), (H, I), (I, J), (M, N), (N, A)):
        f.ribbon(a, b, TOP - .15, ROWS, ("dusk", 1 / 6), 5.6)
    # glass stair towers on both sides of the north hall
    for ring, fin in (([J, (6.64, 149.1), (.95, 147.5), K], ccw(rect(5.7, 146.0, 6.95, 149.5))),
                      ([L, (-36.3, 147.8), (-41.6, 149.2), M], ccw(rect(-41.8, 145.6, -40.5, 149.55)))):
        a, b = ring[1], ring[2]
        f.wall(a, b, BASE, .05, "lime_plain")
        f.panes(a, b, .05, 3.95, "grid", 3.6, .667)          # storefront, spandrel, then a tall strip of glass
        f.sheet(a, b, 3.95, 4.5, "frame")
        f.panes(a, b, 4.5, 8.5, "grid", 3.6, .667)
        f.panes(a, b, 8.5, 12.5, "grid", 3.6, .667)
        f.wall(a, b, 12.5, 13.75, "cladding")
        for p, q in ((ring[0], a), (b, ring[3])):
            f.wall(p, q, BASE, 13.75, "cladding")
        f.slab(ring, 13.75, "zinc")
        f.solid(ring, -1.2, 13.75)
        f.block(fin, BASE, 13.95, "zinc", roof="zinc")       # dark slab standing in front of the glass
        for p, q in edges(fin):
            if min(p[1], q[1]) == 146.0 and p[1] == q[1]:
                continue                                      # against the building
            for k in range(1, 9):
                f.band(p, q, 1.55 * k - .02, 1.55 * k + .02, "screen_low", .01)
        f.solid(fin, -1.2, 13.95)
    # two-storey hall under a lower roof, with a clerestory behind it
    P, Q = (1.0, 159.45), (-36.2, 159.6)
    hall_wall(f, K, P, 5, "", HALL - .15)
    for y in (149.6, 151.7, 153.8, 155.9):                   # vents low on the wall
        f.sheet((.98, y), (.98, y + .28), .75, 1.0, "bronze")
    hall_wall(f, P, Q, 13, "dssddssddssdd", HALL - .15)
    hall_wall(f, Q, L, 4, "dssd", HALL - .15)
    hall = [K, P, Q, L]
    f.lid(hall, HALL, tile="zinc")
    f.solid(hall, -1.2, HALL)
    f.glass(K, L, HALL - .3, ATRIUM, ("dusk", .5), 3.9)
    f.sheet((-1.5, 135.4), (-33.2, 135.4), ATRIUM, TOP, "lime_plain")
    f.sheet((-1.5, 146.0), (-1.5, 135.4), ATRIUM, TOP, "lime_plain")
    f.sheet((-33.2, 135.4), (-33.2, 146.0), ATRIUM, TOP, "lime_plain")
    f.slab([(-33.2, 135.4), (-1.5, 135.4), (-1.5, 146.0), (-33.2, 146.0)], ATRIUM, "zinc")
    f.sheet((K[0], 146.0), (-1.5, 146.0), ATRIUM, TOP, "lime_plain")
    f.sheet((-33.2, 146.0), (L[0], 146.0), ATRIUM, TOP, "lime_plain")
    main = [A, B, C, D, E, F, G, H, I, J, K, (-1.5, 146.0), (-1.5, 135.4), (-33.2, 135.4), (-33.2, 146.0), L, M, N]
    walls = [A, B, C, D, E, F, G, H, I, J]
    for a, b in list(zip(walls, walls[1:])) + [(M, N), (N, A)]:
        f.sheet(a, b, TOP - .15, TOP, "zinc")
    f.slab(main, TOP, "roof")
    f.block(rect(-35.5, 113.5, -31.2, 126.5), TOP, 15.6, "cladding")
    f.block(rect(14, 128, 38, 132), TOP, 15.4, "cladding")
    f.solid([A, B, C, D, E, F, G, H, I, J, K, L, M, N], -1.2, TOP)
    f.entries()

    # The door under the bridge is one of three (photo 36).
    p, n = (3.33, 148.27), (-.228675, .973503)
    a, b = (along(p, (-n[1], n[0]), n, s, .06) for s in (-1.8, -.9))
    m.quad(f.door, [(a, .04), (b, .04), (b, 2.44), (a, 2.44)], ((0, 0), (.5, 0), (.5, 1), (0, 1)))
    # Long wooden benches in the plaza.
    for (x, y), (ux, uy), long in (((9.0, 155.6), (.96, .28), 4.6), ((13.3, 163.6), (1, 0), 4.0)):
        ring = [(x + s * ux * long / 2 - t * uy * .65, y + s * uy * long / 2 + t * ux * .65) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        z = m.ground((x, y)) + .48
        f.block(ring, z - .6, z, "bronze", roof="letters")
        f.solid(ring, z - .6, z)


# ---------------------------------------------------------------------- Erik Jonsson Academic Center
def finned(f, a, b, top, rows, pitch=2.0, depth=.55, ends=1.0, broad=False, base=None):
    """Wall with rows of deep, dark windows between thin concrete fins (Erik Jonsson courtyard photo).

    Fins are wedges of two faces; `broad` gives them a flat front, for walls seen from close by. Other walls start just
    under the ground outside them and use larger panels, which saves triangles nobody sees.
    """
    length, u, n = side(a, b)
    if base is None:
        base = max(BASE, min(f.m.ground(along(a, u, n, length * k / 8, .3)) for k in range(9)) - .4)
    if not broad:
        plain, f = f, copy(f)
        f.wall = partial(plain.wall, scale=6.0)
    if length < 2 * ends + 2:
        f.wall(a, b, base, top, f.stone)
        return
    count = max(1, round((length - 2 * ends) / pitch))
    f.facade(a, b, top, [(z0, z1, [(ends, length - ends)], "pane", 2 * pitch, depth) for z0, z1 in rows],
             f.stone, base=base, trim="soffit")
    at = lambda t, out=0.0: along(a, u, n, t, out)
    half = .09 if broad else 0
    for i in range(1, count):
        t = ends + (length - 2 * ends) * i / count
        for z0, z1 in rows:
            if broad:
                f.sheet(at(t - half), at(t + half), z0, z1, "sill")
            f.sheet(at(t - .13, -depth), at(t - half), z0, z1, "cast_plain")
            f.sheet(at(t + half), at(t + .13, -depth), z0, z1, "cast_plain")


def grounded_entries(f, floors):
    """Mapped doors, each at its own floor: `floors` maps an entrance number to a height, or to None to leave it out.

    Other doors stand on the ground outside them, so none is buried where the site climbs.
    """
    m = f.m
    for i, cfg in enumerate(m.recipe.get("access", [])):
        p, n = cfg["point"], cfg["normal"]
        u, w = (-n[1], n[0]), cfg["width"] - .15
        z = floors.get(i, max(.05, m.ground(along(p, u, n, 0, .6)) + .06))
        if z is None:
            continue
        a, b = (along(p, u, n, s * w / 2, .06) for s in (-1, 1))
        m.quad(f.door, [(a, z), (b, z), (b, z + 2.35), (a, z + 2.35)])
        if i not in floors:
            m.access({**cfg, "finish": z})


def jonsson_court(m, f):
    """The courtyard between the two blocks: stone flights, landing, planter and the red jack sculpture.

    From one web photo the owner confirmed on 2026-12-26 (compared by eye, not traced). Positions of the flights are
    from the map and the levels from the laser scan; the planter's and sculpture's exact places are estimated.
    """
    LOW, MID, DECK, HALL = -.72, .24, 1.16, 1.76
    S, N = 316.2, 323.65                                      # planter wall and the recessed ground floor

    def level(x0, y0, x1, y1, z, tile="paving"):
        nx, ny = max(1, round((x1 - x0) / 4)), max(1, round((y1 - y0) / 4))
        px, py = (lambda i: x0 + (x1 - x0) * i / nx), (lambda j: y0 + (y1 - y0) * j / ny)
        for i in range(nx):
            for j in range(ny):
                f.slab(rect(px(i), py(j), px(i + 1), py(j + 1)), z, tile)
        m.solids["paving"].append([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]])

    def flight(x0, x1, y0, y1, z0, z1, steps):
        """Climbs west from x0 to x1."""
        for i in range(steps):
            x, n = (x0 + (x1 - x0) * k / steps for k in (i, i + 1))
            lo, hi = (z0 + (z1 - z0) * k / steps for k in (i, i + 1))
            stone(m, "roof", [((x, y0), lo), ((x, y1), lo), ((x, y1), hi), ((x, y0), hi)], slab=3.8)
            stone(m, "roof", [((x, y0), hi), ((x, y1), hi), ((n, y1), hi), ((n, y0), hi)], slab=3.8)
        m.solids["paving"].append([[x0, y0, z0], [x0, y1, z0], [x1, y1, z1], [x1, y0, z1]])

    flight(153.0, 149.75, S, N, LOW, MID, 6)
    level(141.7, S, 149.75, N, MID)
    flight(141.7, 136.55, S, N, MID, DECK, 6)
    level(129.0, S, 136.55, N, DECK)
    level(123.95, 310.9, 129.0, N, DECK)
    level(120.3, 308.6, 123.95, 324.5, DECK)
    # South edge of the upper deck slopes down to the walk beside the theatre.
    edge = [(124.2, 310.9), (129.0, 310.9)]
    foot = [(129.0, 308.9), (124.2, 308.9)]
    ramp = [(p, DECK) for p in edge[::-1]] + [(p, m.ground(p) + .05) for p in foot[::-1]]
    f.flat([ramp[2], ramp[3], ramp[0], ramp[1]], "paving")
    m.solids["paving"].append([[*p, z] for p, z in ramp])
    f.sheet((129.0, 308.9), (129.0, 310.9), -.2, DECK, "cast_plain")
    # Four steps up to the west block's doors.
    flight(124.95, 123.7, 311.6, 316.3, DECK, HALL, 4)
    level(120.3, 311.6, 123.7, 316.3, HALL)
    for a, b in (((120.3, 311.6), (124.9, 311.6)), ((124.9, 316.3), (120.3, 316.3))):
        f.sheet(a, b, DECK, HALL + .3, "cast_plain")
        f.sheet(b, a, DECK, HALL + .3, "cast_plain")

    # Steel handrails on the three flights.
    for y in (S + .3, 319.6):
        for (x0, z0), (x1, z1) in (((153.2, LOW), (149.6, MID)), ((141.9, MID), (136.4, DECK))):
            m.beam((x0, y), (x1, y), z0 + .92, z1 + .92, .05, .05, "metal")
            for x, z in ((x0, z0), (x1, z1)):
                m.beam((x, y), (x, y), z, z + .92, .05, .05, "metal")

    # Planter: split-face block in front, concrete side walls with sloped tops, planting that rises to the tree.
    X0, X1, Y0, Y1, T = 129.0, 150.3, 310.9, S, .38
    tops = ((X1, .5), (143.6, 1.75), (X0, 1.75))
    f.wall((X1, Y0 + T), (X1, Y1 - T), BASE, .22, "block")
    for y0, y1 in ((Y0, Y0 + T), (Y1 - T, Y1)):
        f.sheet((X1, y0), (X1, y1), BASE, tops[0][1], "cast_plain")
        for (xa, za), (xb, zb) in zip(tops, tops[1:]):
            f.flat([((xb, y0), BASE), ((xa, y0), BASE), ((xa, y0), za), ((xb, y0), zb)], "cast_plain")
            f.flat([((xa, y1), BASE), ((xb, y1), BASE), ((xb, y1), zb), ((xa, y1), za)], "cast_plain")
            f.flat([((xb, y0), zb), ((xa, y0), za), ((xa, y1), za), ((xb, y1), zb)], "sill")
    bed = lambda x: .2 + min(1.0, max(0, (X1 - x) / 7)) * 1.2
    NX, NY = 7, 3
    def leaf(i, j):
        x, y = X1 - (X1 - X0) * i / NX, Y0 + T + (Y1 - Y0 - 2 * T) * j / NY
        mound = .5 * ((i * 7 + j * 11) % 5) / 4 if 0 < j < NY and i else 0
        return (x, y), bed(x) + mound
    for i in range(NX):
        for j in range(NY):
            m.turf([leaf(i, j), leaf(i, j + 1), leaf(i + 1, j + 1), leaf(i + 1, j)])
    f.solid(rect(X0, Y0, X1, Y1), -1.2, 1.2)

    # The jack: three crossed pipes with a collar at each end, resting on three of its ends.
    cx, cy, half, ground = 155.6, 313.1, 1.75, m.ground((155.6, 313.1)) + .05
    tilt, r = math.asin(1 / math.sqrt(3)), .2
    cz = ground + half * math.sin(tilt) + r * .8
    for k in range(3):
        turn = math.radians(20 + 120 * k)
        d = (math.cos(turn) * math.cos(tilt), math.sin(turn) * math.cos(tilt), math.sin(tilt))
        end = lambda t: ((cx + d[0] * t, cy + d[1] * t), cz + d[2] * t)
        (p, zp), (q, zq) = end(-half), end(half)
        m.beam(p, q, zp, zq, 2 * r, 2 * r, "jack", chamfer=.586)
        for s in (-1, 1):
            (p, zp), (q, zq) = end(s * (half - .22)), end(s * half)
            m.beam(p, q, zp, zq, 2.5 * r, 2.5 * r, "jack", chamfer=.586)
    f.solid(rect(cx - .9, cy - .9, cx + .9, cy + .9), -1.3, cz + 1.0)


def jonsson(m):
    """Two concrete blocks, four and two tall storeys, with raised service cores at their corners.

    Plan and roof heights: the map and the laser scan. Courtyard side: a web photo the owner confirmed on 2026-12-26
    (overhanging upper floor, deep windows between fins, recessed ground floor). No photo shows the other sides; they
    repeat the same windows.
    """
    f = Kit(m, ["cast_a", "cast_b"], "soffit")
    WEST, EAST, SOFFIT, DECK, HALL = 16.4, 12.1, 4.5, 1.16, 1.76
    west = [(81.1, 294.45), (115.35, 294.4), (115.35, 302.4), (120.3, 308.6), (120.3, 324.5), (122.0, 324.5),
            (122.15, 347.2), (87.35, 347.25), (87.35, 333.3), (85.0, 326.9), (85.0, 321.2), (81.2, 321.2)]
    east = [(123.9, 321.2), (158.35, 321.15), (158.35, 327.45), (174.2, 327.1), (174.25, 333.5), (176.9, 334.4),
            (176.9, 362.15), (148.35, 362.35), (148.35, 356.3), (123.95, 356.35)]
    WR, TALL = ((5.7, 7.9), (9.3, 11.5), (12.9, 15.1)), (6.2, 10.7)

    for i, (a, b) in enumerate(edges(west)):
        if i in (2, 4, 8, 9):
            f.wall(a, b, BASE, WEST - .2, "cast_plain")
        elif i == 3:                                          # the courtyard front, over its recessed doors
            finned(f, a, b, WEST - .2, WR, 2.0, broad=True, base=4.7)
            f.facade(a, b, 4.7, [(HALL, 4.5, [(2.4, 8.6)], "storefront", 3.1, 1.3)], f.stone, trim="soffit")
            f.doors((119.0, 313.96), (0, 1), (1, 0), z=HALL + .02)
        else:
            finned(f, a, b, WEST - .2, WR, 2.9)
    f.lid(west, WEST, tile="sill", drop=.6)
    f.solid(west, -1.2, WEST)

    for i, (a, b) in enumerate(edges(east)):
        if i == 0:                                            # overhang: only the upper storey reaches the outline
            finned(f, a, b, EAST - .2, (TALL,), 1.7, .8, broad=True, base=SOFFIT)
        elif i == 1:
            f.wall((a[0], 323.65), b, BASE, SOFFIT, f.stone)
            f.wall(a, b, SOFFIT, EAST - .2, f.stone)
        elif i == 9:
            f.wall(a, b, BASE, EAST - .2, "cast_plain")
        else:
            finned(f, a, b, EAST - .2, ((1.4, 3.7), TALL), 2.9)
    f.slab(rect(123.9, 321.2, 158.35, 323.65), SOFFIT, "cast_plain", down=True)
    for k in range(8):                                        # lamps under the overhang
        x = 126.2 + 4.1 * k
        f.slab(rect(x, 322.0, x + .34, 322.34), SOFFIT - .02, "dark", down=True)
    front = ((123.9, 323.65), (158.35, 323.65))
    f.facade(*front, SOFFIT, [(DECK, 4.1, [(1.6, 6.0), (9.0, 13.6), (15.2, 19.6), (21.0, 26.4)], "storefront", 2.4, .8)],
             f.stone, trim="soffit")
    f.doors((135.27, 324.45), (1, 0), (0, -1), z=DECK + .02)
    f.lid(east, EAST, tile="sill", drop=.6)
    f.solid([(123.9, 323.65), (158.35, 323.65)] + east[2:], -1.2, EAST)
    f.solid(rect(123.9, 321.2, 158.35, 323.65), SOFFIT, EAST)

    f.wall((122.1, 337.5), (123.95, 337.5), BASE, EAST, "cast_plain")       # the joint between the blocks
    f.wall((123.95, 324.5), (122.0, 324.5), BASE, EAST, "cast_plain")
    f.wall((122.0, 324.5), (123.95, 324.5), BASE, EAST, "cast_plain")
    link = rect(121.9, 324.5, 124.1, 337.5)
    f.slab(link, EAST - .1, "roof")
    f.solid(link, -1.2, EAST)
    for k, (ring, top) in enumerate(((rect(78.75, 326.9, 90.8, 333.35), 19.0), (rect(114.4, 302.35, 124.2, 308.6), 19.0),
                                     (rect(153.35, 359.0, 160.15, 370.85), 14.8), (rect(165.2, 318.65, 172.6, 328.8), 14.8))):
        if k == 1:                                            # the tower over the courtyard has a deep slot near its top
            for j, (a, b) in enumerate(edges(ring)):
                if j == 1:
                    f.facade(a, b, top - .2, [(16.3, 18.1, [(.9, 5.35)], "pane", 4.5, .7)], "cast_plain", trim="soffit")
                else:
                    f.wall(a, b, BASE, top - .2, "cast_plain")
                f.sheet(a, b, top - .2, top, "sill")
            f.slab(ring, top, "roof")
        else:
            for j, (a, b) in enumerate(edges(ring)):          # the side inside the block shows only above its roof
                hidden = j == {0: 1, 2: 0, 3: 2}[k]
                f.wall(a, b, (WEST if k == 0 else EAST) - .7 if hidden else BASE, top - .2, ["rough_a", "rough_b"])
                f.sheet(a, b, top - .2, top, "sill")
            f.slab(ring, top, "roof")
        f.solid(ring, -1.2, top)
    jonsson_court(m, f)
    grounded_entries(f, {4: None, 5: None, 7: DECK + .02})


# ---------------------------------------------------------------------- Founders North and Founders West Annex
def founders_north(m):
    """Two storeys of smooth pale concrete with dark ribbon windows, a terrace along the rock garden and the
    concrete bridge to Founders.

    The garden side is from photos 73 and 83, both looking east (confirmed by the owner, 2026-12-26). The map
    gives the terrace and the steps on both sides of the raised floor under the bridge. The other three sides repeat the windows and are unverified.
    """
    f = Kit(m, ["cast_a", "cast_b"], "soffit")
    TOP, S = 9.0, 243.7
    ring = [(54.4, S), (125.5, S), (125.7, 265.7), (96.4, 265.95), (96.4, 273.45), (66.6, 273.65),
            (66.55, 266.6), (54.5, 266.7)]
    rows = ((.9, 2.9), (5.3, 7.3))
    for a, b in list(edges(ring))[1:]:
        f.ribbon(a, b, TOP - .2, rows, "pane", 3.0, ends=1.6, depth=.35)
    # Garden side: long windows on both floors as far as the first door, then plain wall with a few openings.
    f.facade((54.4, S), (106.0, S), TOP - .2,
             [(.45, 2.75, [(1.2, 25.6), (34.6, 37.6), (39.0, 41.4)], "pane", 2.7, .3), (5.2, 7.5, [(1.2, 29.0)], "pane", 2.7, .3)],
             f.stone, trim="soffit")
    f.ribbon((106.0, S), (125.5, S), TOP - .2, rows, "pane", 3.0, ends=10.4, depth=.35)
    f.lid(ring, TOP, tile="sill", drop=.15)
    f.solid(ring, -1.2, TOP)
    porch = [(51.45, 258.4), (54.5, 258.4), (54.5, 266.7), (51.5, 266.7)]
    f.block(porch, BASE, 4.2, "cast_plain", edge="sill")
    f.solid(porch, -1.2, 4.2)
    f.block(rect(117.85, 242.35, 123.4, S), BASE, 3.7, "cast_plain", edge="sill")
    f.solid(rect(117.85, 242.35, 123.4, S), -1.2, 3.7)
    f.block(rect(91.5, 257, 94, 266), TOP - .15, 9.9, "metal")

    # Terrace along the building, level with the floor under the bridge and 0.75 m above the garden.
    Z, Y, W0, E0, E1 = .16, 240.8, 64.0, 99.2, 117.5
    under = rect(E0, 230.25, E1, S)
    for r in (rect(W0, Y, E0, S), rect(79.6, 239.4, 83.0, Y), under):
        f.slab(r, Z, "cast_plain")
        m.solids["paving"].append([[*p, Z] for p in r])
    for p, q in (((W0, S), (W0, Y)), ((W0, Y), (79.6, Y)), ((83.0, Y), (E0, Y)), ((E0, 237.7), (E0, 230.25)),
                 ((E1, 230.25), (E1, 235.6)), ((E1, 238.6), (E1, S))):
        f.wall(p, q, BASE, Z, "cast_plain")
    f.solid(rect(76.0, Y, 79.6, Y + .3), -1.2, Z)            # kerb faces where the drop is more than a wheel

    def low_wall(x0, y0, x1, y1, z0, z1):
        f.box(x0, y0, x1, y1, z0, z1, "cast_plain", roof="sill")
        f.solid(rect(x0, y0, x1, y1), -1.2, z1)

    def flight(top, foot, y0, y1, steps):
        """Steps down from x = top at the terrace level to x = foot on the ground, with black handrails."""
        low = m.ground((foot, (y0 + y1) / 2)) + .02
        east = foot > top
        for i in range(steps):
            x, x2 = (top + (foot - top) * k / steps for k in (i, i + 1))
            z = Z - (Z - low) * (i + 1) / (steps + 1)
            face = [(x, y0), (x, y1)] if east else [(x, y1), (x, y0)]
            f.sheet(*face, z, z + (Z - low) / (steps + 1), "soffit")
            l, r = min(x, x2), max(x, x2)
            f.flat([((l, y0), z), ((r, y0), z), ((r, y1), z), ((l, y1), z)], "sill")
            f.sheet((l, y0), (r, y0), BASE, z, "cast_plain")
            f.sheet((r, y1), (l, y1), BASE, z, "cast_plain")
        l, r, zl, zr = (top, foot, Z, low) if east else (foot, top, low, Z)
        m.solids["paving"].append([[l, y0, zl], [r, y0, zr], [r, y1, zr], [l, y1, zl]])
        for y in (y0 + .06, y1 - .06):
            m.beam((l, y), (r, y), zl + .9, zr + .9, .05, .05, "dark")
            for x, z in ((l, zl), (r, zr)):
                m.beam((x, y), (x, y), z, z + .9, .05, .05, "dark")

    flight(83.0, 85.6, 239.4, Y, 5)                           # behind the wall by the first door
    flight(E0, 96.9, 237.7, 240.7, 5)                         # from the garden walk to the bridge
    flight(E1, 120.2, 235.6, 238.6, 5)                        # and down the other side
    low_wall(79.5, 239.15, 86.4, 239.4, BASE, Z + .45)
    low_wall(79.35, 239.15, 79.6, Y, BASE, Z + .45)
    low_wall(86.9, Y, E0, Y + .22, Z - .02, Z + .2)
    low_wall(E0, 230.6, E0 + .25, 237.7, Z - .02, Z + .85)
    low_wall(E1 - .25, 230.3, E1, 235.6, Z - .02, Z + .85)
    low_wall(E1 - .25, 238.6, E1, 242.3, Z - .02, Z + .85)
    for x in (88.6, 92.4):
        m.post((x, Y + .42), Z + 1.05, .17, "cast_plain", sides=8)
    # White rail beside the windows.
    rail = [(W0 + .4, Y + .06), (79.35, Y + .06)]
    for k in range(6):
        z = Z + .12 + .19 * k
        strip = [(rail[0], z), (rail[1], z), (rail[1], z + .06), (rail[0], z + .06)]
        f.flat(strip, "letters_white")
        f.flat(strip[::-1], "letters_white")
    for i in range(9):
        x = rail[0][0] + (rail[1][0] - rail[0][0]) * i / 8
        strip = [((x - .04, Y + .05), Z), ((x + .04, Y + .05), Z), ((x + .04, Y + .05), Z + 1.13), ((x - .04, Y + .05), Z + 1.13)]
        f.flat(strip, "letters_white")
        f.flat([((q[0], Y + .07), h) for q, h in strip][::-1], "letters_white")
    f.solid(rect(rail[0][0], Y, rail[1][0], Y + .12), -1.2, Z + 1.1)
    for x in (81.8, 97.2, 110.8):
        f.sheet((x - 1.1, S - .06), (x + 1.1, S - .06), Z, Z + 2.65, "timber" if x < 100 else "soffit")
        f.sheet((x - .95, S - .1), (x + .95, S - .1), Z, Z + 2.5, "doors")

    # Bridge to Founders: solid concrete below a strip of glass, open underneath.
    a, b, c, d = (106.1, 230.2), (115.6, 230.2), (115.6, S), (106.1, S)
    LOW, SILL, HEAD, HIGH = 3.35, 5.45, 6.95, 8.0
    for p, q in ((b, c), (d, a)):
        f.facade(p, q, HIGH, [(SILL, HEAD, [(.25, math.dist(p, q) - .25)], "tint", 2.6, .2)], "cast_plain", base=LOW, trim="soffit")
        length, u, n = side(p, q)
        for i in range(1, 5):                                 # mullions in the green glass
            t = length * i / 5
            f.sheet(along(p, u, n, t - .05, -.15), along(p, u, n, t + .05, -.15), SILL, HEAD, "dark")
    f.slab([a, b, c, d], HIGH, "roof")
    f.slab([a, b, c, d], LOW, "soffit", down=True)
    f.solid([a, b, c, d], LOW, HIGH)
    f.entries()


def founders_west_annex(m):
    """Two narrow storeys beside Founders: ribbed ends as on Founders' garden side, deep dark windows along the sides.

    Plan and parapet height from the map and the laser scan. No photo shows it: the walls follow its neighbours.
    """
    f = Kit(m, ["cast_a", "cast_b"], "soffit")
    TOP = 8.5
    ring = [(32.6, 187.45), (43.08, 187.45), (43.08, 232.78), (32.6, 232.78)]
    for i, (a, b) in enumerate(edges(ring)):
        if i % 2:
            finned(f, a, b, TOP - .2, ((.9, 3.0), (4.7, 6.9)), 3.0, .45, ends=1.6)
        else:
            ribs(f, a, b, BASE, TOP - .2)
    f.lid(ring, TOP, tile="sill", drop=.8)
    f.solid(ring, -1.2, TOP)
    f.entries(out=.4)


def classroom_building(m):
    """One long low storey: concrete walls, dark sunk windows between piers.

    Plan and roof height from the map and the laser scan. No photo shows it: the walls follow the 1970s halls nearby.
    """
    f = Kit(m, "stucco", "bronze")
    TOP = 4.25
    ring = f.outline()
    ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > .6]
    for a, b in edges(ring):
        length, u, n = side(a, b)
        f.ribbon(a, b, TOP - .2, ((.95, 2.75),), "pane", 3.6, ends=1.2, depth=.35)
        count = round(length / 3.6)
        for k in range(1, count if length > 8 else 0):
            t = 1.2 + (length - 2.4) * k / count
            p, q = (along(a, u, n, t + s * .3, .01) for s in (-1, 1))
            f.sheet(p, q, .95, 2.75, "stucco")
    f.lid(ring, TOP, tile="bronze", drop=.3)
    f.solid(ring, -1.2, TOP)
    grounded_entries(f, {})


# ---------------------------------------------------------------------- Energy plant
def energy_plant(m):
    """Open-topped plant yard behind tall plain concrete walls, with ten half-round metal shells on the Rutford side.

    Shells and wall from the owner's photo 46 and a 2008 web photo; number, spacing, reach and heights from the scan,
    which also shows the deck and the cooling equipment inside. The other three walls have no photo and repeat the
    plain concrete.
    """
    f = Kit(m, ["cast_a", "cast_b"], "soffit")
    DECK, WALL, LOW, HIGH = 6.8, 16.0, 5.6, 14.05
    ring = [(-102.2, 274.0), (-73.75, 273.95), (-73.5, 322.55), (-102.0, 322.65)]
    for a, b in edges(ring):
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, -.4), along(b, u, n, 0, -.4)
        f.wall(a, b, BASE, WALL, f.stone, scale=5.5)
        f.flat([(a, WALL), (b, WALL), (d, WALL), (c, WALL)], "sill")
        f.wall(d, c, DECK, WALL, "cast_plain", scale=12)
    f.slab(ring, DECK, "roof")
    f.block(rect(-91.0, 275.5, -80.2, 293.2), DECK, 15.95, "metal")
    f.block(rect(-91.5, 299.5, -81.5, 311.5), DECK, 8.6, "metal")
    f.solid(ring, -1.2, WALL)
    for k in range(10):
        y, x = 276.1 + 4.84 * k, -73.72 + .025 * k
        arc = [(x + 2.95 * math.sin(math.pi * i / 6), y - 2.3 * math.cos(math.pi * i / 6)) for i in range(7)]
        for i, (a, b) in enumerate(zip(arc, arc[1:])):
            m.quad("rough_a", [(a, LOW), (b, LOW), (b, HIGH), (a, HIGH)], ((i / 6, 0), ((i + 1) / 6, 0), ((i + 1) / 6, 1), (i / 6, 1)))
        f.slab(arc, HIGH, "sill")
        f.slab(arc, LOW + .02, "dark", down=True)
    annex = rect(-96.5, 322.6, -89.2, 334.9)
    f.block(annex, BASE, 3.8, "cast_plain", edge="sill")
    f.solid(annex, -1.2, 3.8)
    for x in (-96, -80):
        f.sheet((x - 1.6, 273.9), (x + 1.6, 273.9), -.8, 2.6, "metal")
    f.entries()


# ---------------------------------------------------------------------- Student Services Building
def student_services(m):
    """Four storeys of dark green glass between pale green panels, with a deep white pergola on the mall side.

    Photo 27 is taken from the north-east. The scan gives the pergola's three tiers (3.5, 7.4 and 11.4 m), its
    6 m reach on the east, shallow shades about 1 m deep along the south and west, and on the north only near
    the east corner. South and west are in no photo and repeat the shades seen on the north.
    """
    f = Kit(m, "silver", "white")
    TOP, W, E, S, N = 16.5, 107.95, 164.4, -6.1, 28.7
    ring = rect(W, S, E, N)
    TIERS = (3.5, 7.4, 11.4)
    for a, b in edges(ring):
        f.sheet(a, b, BASE, .45, "concrete")
        for z0, z1 in ((.45, 3.3), (4.1, 7.2), (8.0, 11.1), (12.0, 13.8)):
            f.panes(a, b, z0, z1, "dusk", 3.2, rows=3 / 6)
        for z0, z1, tile in ((3.3, 4.1, "silver"), (7.2, 8.0, "silver"), (11.1, 12.0, "fin"), (13.8, 15.0, "fin"),
                             (15.0, TOP - .15, "silver")):
            f.sheet(a, b, z0, z1, tile)
        length, u, n = side(a, b)
        count = round(length / 4.8)
        for i in range(count * 3 + 1):                      # mullions between the pale panels
            t = min(length - .05, max(.05, length * i / count / 3))
            for z0, z1 in ((11.1, 12.0), (13.8, 15.0)):
                f.sheet(along(a, u, n, t - .04, .02), along(a, u, n, t + .04, .02), z0, z1, "white")
        for i in range(1, count):                           # joints of the metal panels
            t = length * i / count
            f.sheet(along(a, u, n, t - .02, .02), along(a, u, n, t + .02, .02), 15.0, TOP - .15, "zinc")
        for z in (12.0, 13.8, 15.0):
            f.sheet(along(a, u, n, 0, .05), along(b, u, n, 0, .05), z - .06, z + .06, "white")
    f.lid(ring, TOP, edge=.15, tile="silver", drop=.4)
    f.solid(ring, -1.2, TOP)
    f.block(rect(119.4, 4.8, 151.4, 16.6), TOP - .4, 20.3, "silver", edge="white")

    def bar(p, q, z, high, deep, n, back=False):
        """Long rail seen from outside and below; `back` closes the side towards the building."""
        r, s = (tuple(v[k] - n[k] * deep for k in range(2)) for v in (p, q))
        f.sheet(p, q, z, z + high, "white")
        f.flat([(r, z), (s, z), (q, z), (p, z)], "white")
        f.flat([(p, z + high), (q, z + high), (s, z + high), (r, z + high)], "white")
        if back:
            f.sheet(s, r, z, z + high, "white")

    def shade(a, b, reach, pitch, rods, tiers=TIERS):
        """Beams that stand out from the wall at each tier, carrying thin rods between the tiers."""
        length, u, n = side(a, b)
        count = max(1, round(length / pitch))
        rail = reach - (1.1 if reach > 3 else .35)
        for z in tiers:
            for i in range(count + 1):
                p = along(a, u, n, .1 + (length - .2) * i / count)
                Forms.plate(f, p, u, n, z - .3, z, reach, .14, "white")
            bar(along(a, u, n, 0, rail), along(b, u, n, 0, rail), z - .42, .34, .14, n, back=reach > 3)
        for low, high in zip(tiers, tiers[1:]):
            for i in range(rods):
                z = low + .3 + (high - low - .75) * i / (rods - 1)
                f.sheet(along(a, u, n, 0, rail), along(b, u, n, 0, rail), z, z + .09, "white")
                if reach > 3:
                    f.sheet(along(b, u, n, 0, rail - .03), along(a, u, n, 0, rail - .03), z, z + .09, "white")

    y0, y1, REACH = S + .1, N - .1, 6.1
    shade((E, y0), (E, y1), REACH, 1.72, 8)
    for k in range(6):                                      # slats across the top of the pergola
        x = E + .7 + k * .72
        bar((x + .1, y0), (x + .1, y1), TIERS[2], .07, .2, (1, 0))
    for y, n in ((y0, (0, -1)), (y1, (0, 1))):              # the rods turn the corner at both ends
        a, b = ((E, y), (E + REACH - 1.1, y)) if n[1] < 0 else ((E + REACH - 1.1, y), (E, y))
        for low, high in zip(TIERS, TIERS[1:]):
            for i in range(8):
                z = low + .3 + (high - low - .75) * i / 7
                f.sheet(a, b, z, z + .09, "white")
                f.sheet(b, a, z, z + .09, "white")
    for i in range(6):
        p = (E + REACH - 1.25, y0 + .2 + (y1 - y0 - .4) * i / 5)
        m.post(p, TIERS[2] - .3, .21, "white", sides=8)
    # The walk under the pergola (photo 83): concrete from the glass to beyond the columns, a low wall of long tan
    # courses under the glass with a sloped cap, and round cafe tables with four fixed chairs.
    f.pave(E + .02, y0 - .6, E + REACH + 2.4, y1 + .4, "concrete", step=3.6, lift=.07)
    doors = sorted(c["point"][1] for c in m.recipe.get("access", []) if abs(c["point"][0] - E) < 1.5)
    ends = [y0] + [v for d in doors for v in (d - 1.5, d + 1.5)] + [y1]
    for p, q in zip(ends[::2], ends[1::2]):
        if q - p < .5:
            continue
        z = m.ground((E + .5, p)) - .2
        for k, reach in enumerate((.5, .47, .44, .41)):       # four courses, each a little further back
            low, high = (z if k == 0 else .13 * k), .13 * (k + 1)
            f.sheet((E + reach, p), (E + reach, q), low, high - .012, ("tan_cast", "rock", "lime_plain", "rock")[k])
            f.flat([((E + reach - .03, p), high - .012), ((E + reach, p), high - .012), ((E + reach, q), high - .012),
                    ((E + reach - .03, q), high - .012)], "soffit")
        f.flat([((E, p), .66), ((E + .42, p), .52), ((E + .42, q), .52), ((E, q), .66)], "rock")
        for y, a, b in ((p, E, E + .5), (q, E + .5, E)):
            f.sheet((a, y), (b, y), z, .52, "lime_plain")
        f.solid(rect(E, p, E + .5, q), -1.2, .6)

    def both(points, tile):
        f.flat(points, tile)
        f.flat(points[::-1], tile)

    for k, y in enumerate((-2.0, 3.6, 9.6, 15.4, 21.4)):
        x = E + REACH + (.55 if k % 2 else 1.0)
        z = m.ground((x, y)) + .07
        m.post((x, y), z + .72, .06, "screen_low", sides=6)
        disc = [(x + .6 * math.cos(math.tau * i / 10), y + .6 * math.sin(math.tau * i / 10)) for i in range(10)]
        for a, b in edges(disc):
            f.sheet(a, b, z + .7, z + .75, "zinc")
        f.slab(disc, z + .75, "screen_low")
        f.slab(disc, z + .7, "screen_low", down=True)
        for i in range(4):                                    # mesh seats on arms from the middle post
            t = math.tau * (i + .5) / 4 + .2 * k
            n, u = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
            at = lambda o, s: (x + n[0] * o + u[0] * s, y + n[1] * o + u[1] * s)
            both([(at(.72, -.23), z + .45), (at(1.14, -.23), z + .43), (at(1.14, .23), z + .43), (at(.72, .23), z + .45)][::-1], "screen_low")
            both([(at(1.14, -.23), z + .43), (at(1.14, .23), z + .43), (at(1.27, .23), z + .86), (at(1.27, -.23), z + .86)], "screen_low")
            m.beam(at(0, 0), at(.95, 0), z + .1, z + .1, .05, .05, "screen_low")
            m.beam(at(.95, 0), at(.95, 0), z + .02, z + .43, .05, .05, "screen_low")
    shade((E, N), (E - 10.5, N), 1.3, 1.75, 8)
    shade((W, S), (E, S), 1.1, 2.4, 8)
    shade((W, 12.4), (W, S), 1.1, 2.4, 8)
    f.entries()


# ---------------------------------------------------------------------- Student Services Building Addition
def student_services_addition(m):
    """Dark metal box framing a tall glass front that faces the drive on the south, with a cantilevered corner.

    South front: photo 28. The other sides are not in a photo and get plain metal with ribbon windows.
    """
    f = Kit(m, "cladding", "frame")
    DUSK = ("dusk", 1 / 6)                      # one row of panes: near-black glass, like the main building
    TOP, W, E, N = 15.45, 65.85, 98.35, 59.65
    S, INNER = -9.0, -4.15                      # south front, and the wall behind the open corner
    ROWS = ((1.2, 3.1), (4.9, 6.8), (8.6, 10.5), (12.2, 14.1))
    a, b, c, d = (W, 3.95), (68.98, 3.95), (68.95, INNER), (76.75, INNER)
    f.ribbon((E, S), (E, 5.5), TOP - .15, ROWS[1:], DUSK, 5.0)
    f.ribbon((E, 17.55), (E, N), TOP - .15, ROWS, DUSK, 5.0)
    f.ribbon((E, N), (W, N), TOP - .15, ROWS, DUSK, 5.0)
    f.ribbon((W, N), a, TOP - .15, ROWS, DUSK, 5.0)
    # ground and first floors under the overhanging corner
    HANG = 8.1
    f.glass(a, b, .05, HANG, ("dusk", 4 / 6), 3.2)
    f.glass(b, c, .05, HANG, ("dusk", 4 / 6), 4)
    f.glass(c, d, .05, HANG, ("dusk", 4 / 6), 3.9)
    f.glass(d, (76.75, S), 4.2, HANG, ("dusk", 4 / 6), 4.8)
    for p, q in ((a, b), (b, c), (c, d)):
        f.wall(p, q, BASE, .05, "concrete")
    f.wall(d, (76.75, S), BASE, 4.2, "concrete")
    m.post((70.2, -7.4), HANG, .42, "concrete", sides=10)
    # the frame: a deep metal surround, glass set back inside it
    FT, DEEP, IN = 16.0, .0, 1.5
    x0, x1 = W, E
    front = lambda x: (x, S - .55)
    y = S - .55
    back = y + IN
    f.wall((W, a[1]), (W, y), HANG, FT, "cladding")
    f.wall((E, y), (E, S), BASE, FT, "cladding")
    f.sheet((x0, y), (x0 + .7, y), HANG, FT, "cladding")
    f.sheet((x1 - 1.1, y), (x1, y), BASE, FT, "cladding")
    f.wall((x0 + .7, y), (x1 - 1.1, y), FT - .9, FT, "cladding")
    f.sheet((x0 + .7, y), (76.75, y), HANG, HANG + .6, "cladding")
    f.sheet((x0 + .7, y), (x0 + .7, back), HANG + .6, FT - .9, "frame")
    f.sheet((x1 - 1.1, back), (x1 - 1.1, y), 4.2, FT - .9, "frame")
    f.flat([((x1 - 1.1, y), FT - .9), ((x0 + .7, y), FT - .9), ((x0 + .7, back), FT - .9), ((x1 - 1.1, back), FT - .9)],
           "screen_low")
    f.flat([((x0 + .7, y), HANG + .6), ((76.75, y), HANG + .6), ((76.75, back), HANG + .6), ((x0 + .7, back), HANG + .6)],
           "frame")
    f.flat([((76.75, y), 4.2), ((x1 - 1.1, y), 4.2), ((x1 - 1.1, back), 4.2), ((76.75, back), 4.2)], "concrete")
    f.glass((x0 + .7, back), (76.75, back), HANG + .6, FT - .9, DUSK, 3.4)
    for z0, z1 in ((4.2, 6.9), (6.9, 9.6), (9.6, 12.35), (12.35, FT - .9)):
        f.glass((76.75, back), (x1 - 1.1, back), z0, z1, DUSK, 5.1)
    f.wall((76.75, y), (x1 - 1.1, y), 3.55, 4.2, "concrete", scale=8)
    f.wall((76.75, y), (x1 - 1.1, y), BASE, 3.55, "cladding")
    under = [(W, y), (76.75, y), (76.75, INNER), (68.95, INNER), (68.95, 3.95), (W, 3.95)]
    f.slab(under, HANG, "soffit", down=True)
    canopy = rect(74.5, y - .6, 83.0, y)
    f.plate(canopy, 8.0, 8.5, "frame", under="screen_low")
    top = [(W, y), (E, y), (E, 1.0), (W, 1.0)]
    f.slab(top, FT, "zinc")
    f.sheet((E, 1.0), (W, 1.0), TOP - .3, FT, "cladding")
    f.sheet((E, S), (E, 1.0), TOP - .15, FT, "cladding")
    f.sheet((W, 1.0), (W, y), TOP - .15, FT, "cladding")
    main = [(W, 1.0), (E, 1.0), (E, N), (W, N)]
    for p, q in ((main[1], main[2]), (main[2], main[3]), (main[3], main[0])):
        f.sheet(p, q, TOP - .15, TOP, "zinc")
    f.slab(main, TOP, "roof")
    # stair tower between the two buildings, and rooftop plant
    tower = rect(E, 5.5, 104.02, 17.55)
    for p, q in list(edges(tower))[:3]:
        f.wall(p, q, BASE, 19.0, "cladding")
    f.sheet(tower[3], tower[0], TOP, 19.0, "cladding")
    f.slab(tower, 19.0, "roof")
    f.glass((104.05, 9.5), (104.05, 13.5), 4.2, 18.0, "dusk", 4)
    f.block(rect(82, 4.5, 90, 19), TOP, 18.6, "screen")
    f.block(rect(75, 6, 78.5, 14), TOP, 18.6, "screen")
    f.solid(tower, -1.2, 19.0)
    f.solid([a, b, c, d, (76.75, y), (E, y), (E, N), (W, N)], -1.2, TOP)
    f.solid(rect(W, y, 76.75, 3.95), HANG, FT)
    m.solids["posts"].append([70.2, -7.4, .42])
    f.entries()


# ---------------------------------------------------------------------- Comet Student Center
def student_center(m):
    """Two wings of three storeys in striped white metal and glass; a two-storey hall with an arcade between.

    The new Student Union, between Green Hall and McDermott (no separate Success Center: owner, 2026-12-26).
    From above: web photo 64 (October 2026, from the east). Arcade, metal bands and glass: photo ssc1-2026 (August 2026,
    south-east corner), confirmed by the owner. Newer than the scan, so heights are storeys counted in photos.
    The west and north sides are in no photo.
    """
    f = Kit(m, "white", "silver")
    TOP, TERRACE, LIP, BALL = 17.6, 9.3, 10.1, 15.0
    CLEAR = (.06, .44, .36, .48)                # one pane of the dark glass tile

    def night(a, b, z0, z1, bay=1.9, rails=()):
        night_glass(f, a, b, z0, z1, "dusk", bay, "bronze", rails, patch=CLEAR)
    A, B, C = (201.7, 187.55), (299.46, 187.05), (292.72, 200.37)
    D = (274.1, 237.2)                          # inner corner of the two wings
    E, F, G, H, I = (316.46, 256.39), (307.23, 276.54), (273.0, 261.0), (265.5, 259.0), (201.8, 259.3)
    J, K = (325.52, 260.5), (362.16, 181.27)
    L, M = (311.44, 181.74), (302.29, 200.25)

    def striped(a, b, z0, z1, rows=()):
        """White metal in long horizontal boards, with ribbon windows cut in."""
        length, u, n = side(a, b)
        f.sheet(a, b, z0, z1, "white")
        z = z0 + .9
        while z < z1 - .3:
            if not any(lo - .1 < z < hi + .1 for lo, hi in rows):
                f.band(a, b, z, z + .16, "silver", .02)
            z += .9
        for lo, hi in rows:
            s, e = (along(a, u, n, t, .03) for t in (length * .12, length * .9))
            night(s, e, lo, hi, 2.8)

    def front(a, b, levels):
        night(a, b, levels[0], levels[-1], 2.1, levels[1:-1])

    R = ((5.9, 7.4), (10.6, 12.1), (14.6, 16.1))
    for a, b in ((A, B), (F, G), (G, H), (H, I), (I, A)):
        f.wall(a, b, BASE, .05, "concrete", scale=8)
        night(a, b, .05, 4.4, 2.8)
        striped(a, b, 4.4, TOP - .2, R)
    f.wall(E, F, BASE, 4.4, "concrete")
    striped(E, F, 4.4, TOP - .2, R)
    front(B, C, (.05, 4.4, 8.6))
    f.wall(B, C, BASE, .05, "concrete")
    front(B, D, (8.6, 13.0, TOP - .5))
    f.sheet(B, D, TOP - .5, TOP - .2, "white")
    # white sunscreen across the wing's long glass side
    _, u, n = side(D, E)
    front(D, E, (8.6, 13.0, TOP - .2))
    p, q = along(D, u, n, 1.0, 1.1), along(E, u, n, -5.0, 1.1)
    span = math.dist(p, q)
    for z in (9.6, 13.2, TOP - .35):
        f.sheet(p, q, z, z + .3, "white")
    for k in range(1, 15):                      # level louvres between the uprights
        z = 9.9 + .5 * k
        if abs(z - 13.35) > .3 and z < TOP - .5:
            f.sheet(along(p, u, n, 0, -.12), along(q, u, n, 0, -.12), z, z + .16, "silver")
    count = 10
    for i in range(count + 1):
        t = span * i / count
        a, b = along(p, u, n, t - .12, .02), along(p, u, n, t + .12, .02)
        f.sheet(a, b, 9.6, TOP - .05, "white")
        f.sheet(along(a, u, n, 0, -.5), a, 9.6, TOP - .05, "silver")
    f.flat([(along(p, u, n, 0, -1.1), TOP - .05), (p, TOP - .05), (q, TOP - .05), (along(q, u, n, 0, -1.1), TOP - .05)],
           "silver")
    west = [A, B, C, D, E, F, G, H, I]
    f.lid([A, B, D, E, F, G, H, I], TOP, tile="white", drop=.4)
    f.solid(west, -1.2, TOP)
    along_wing = lambda t, d: along(D, u, n, t, -d)
    for ring, top in (([along_wing(10, 17), along_wing(10, 7), along_wing(31, 7), along_wing(31, 17)][::-1], 21.2),
                      (rect(208, 194, 238, 214), 21.4), (rect(214, 238, 244, 252), 21.2)):
        f.block(ccw(ring), TOP - .4, top, "soffit", roof="zinc")

    # two-storey hall: glazed upper floor over an open arcade on the plaza
    _, u, n = side(K, J)
    length = math.dist(K, J)
    at = lambda t, d=0: along(K, u, n, t, -d)
    # The upper floor stands on round columns; the ground floor is glass, set back on the east and south sides.
    BACK, FLOOR, SILL, HEAD = 6.5, 4.4, 5.7, 8.7
    s0 = (M[0] + 9.0, L[1] + BACK)              # south-west end of the set-back glass
    g0 = at((s0[1] - at(0, BACK)[1]) / u[1], BACK)
    g1 = at(length, BACK)
    for a, b in ((s0, g0), (g0, g1)):
        f.wall(a, b, BASE, .05, "concrete", scale=8)
        night(a, b, .05, FLOOR, 2.6, (2.9,))
    f.wall(L, s0, BASE, FLOOR, "concrete")
    f.wall(g1, E, BASE, FLOOR, "concrete")
    f.slab(ccw([L, K, g0, s0]), FLOOR, "lime_plain", down=True)
    f.slab(ccw([K, J, g1, g0]), FLOOR, "lime_plain", down=True)
    for a, b in ((L, K), (K, J), (J, E)):
        reach, eu, en = side(a, b)
        out = lambda t, d: along(a, eu, en, t, d)
        for z0, z1 in ((FLOOR, SILL), (HEAD, LIP)):           # pale metal boards above and below the glass
            f.sheet(a, b, z0, z1, "white")
            for k in range(1, 4):
                z = z0 + (z1 - z0) * k / 4
                f.band(a, b, z - .02, z + .02, "frame", .015)
        night(a, b, SILL, HEAD, 1.9)
        for z in (SILL, HEAD):                                # thin ledges that shade the glass, short of the corners
            if reach < 20:
                continue
            p, q, r, t = out(1.8, 0), out(reach - 1.8, 0), out(reach - 1.8, .95), out(1.8, .95)
            f.flat([(p, z - .09), (q, z - .09), (r, z - .09), (t, z - .09)], "silver")
            f.flat([(p, z + .03), (q, z + .03), (r, z + .03), (t, z + .03)][::-1], "white")
            f.sheet(t, r, z - .09, z + .03, "white")
            f.sheet(p, t, z - .09, z + .03, "white")
            f.sheet(r, q, z - .09, z + .03, "white")
    spots = [at(length * i / 10, 1.7) for i in range(1, 11)] + [(K[0] - 1.9, K[1] + 1.9)]
    spots += [(K[0] - 1.9 - 8.6 * i, K[1] + 1.9) for i in range(1, 6)]
    for p in spots:
        m.post(p, FLOOR, .55, "concrete", sides=10)
    for a, b in ((C, M), (M, L)):
        f.wall(a, b, BASE, LIP, "cladding")
    hall = [D, C, M, L, K, J, E]
    for a, b in ((L, K), (K, J), (J, E), (M, L), (C, M)):
        _, eu, en = side(a, b)
        c, d = along(a, eu, en, 0, -.4), along(b, eu, en, 0, -.4)
        f.flat([(a, LIP), (b, LIP), (d, LIP), (c, LIP)], "silver")
        f.sheet(d, c, TERRACE, LIP, "white")
    f.slab(ccw(hall), TERRACE, "zinc")
    f.solid(ccw([D, C, M, L, s0, g0, g1, E]), -1.2, LIP)
    f.solid(ccw([L, K, J, g1, g0, s0]), FLOOR, LIP)
    # ballroom: tall windowless box with rounded corners
    box, r = [], 3.0
    corners = [at(24, 13), at(70, 13), at(70, 41), at(24, 41)]
    for i, c in enumerate(corners):
        prev, nxt = corners[i - 1], corners[(i + 1) % 4]
        for t in (0, .5, 1):
            pa = tuple(c[k] + (prev[k] - c[k]) * r / math.dist(prev, c) for k in range(2))
            pb = tuple(c[k] + (nxt[k] - c[k]) * r / math.dist(nxt, c) for k in range(2))
            box.append(tuple((1 - t) ** 2 * pa[k] + 2 * t * (1 - t) * c[k] + t * t * pb[k] for k in range(2)))
    box = ccw(box)
    for a, b in edges(box):
        f.sheet(a, b, TERRACE, BALL - .25, "soffit")
        f.sheet(a, b, BALL - .25, BALL, "white")
    f.slab(box, BALL, "white")
    f.solid(box, TERRACE, BALL)
    f.entries()


FORMS = {"ecs_north": ecs_north, "jonsson": jonsson, "founders_north": founders_north,
         "founders_west_annex": founders_west_annex, "classroom": classroom_building, "energy_plant": energy_plant,
         "student_services": student_services, "student_services_addition": student_services_addition,
         "student_center": student_center}

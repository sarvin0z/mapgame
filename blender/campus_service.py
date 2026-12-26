"""Research, service, recreation and alumni buildings.

They use the shared `research_service`, `landmarks` and `engineering` texture sheets, so none adds a texture.
Roof heights are the 2018 USGS scan less each building's seat, unless a docstring says otherwise.
"""
import math

from atlas_buildings import along, side
from campus_core import Kit, ccw, edges
from campus_forms import BASE, rect


def shed(f, ring, eave, ridge, wall, roof, foot=None, over=.35, fascia="white", solid=True):
    """Four walls under a gable. ring[0]-ring[1] is a gable end, so the ridge runs from it to ring[2]-ring[3]."""
    a, b, c, d = ring
    mid = lambda p, q: tuple((p[k] + q[k]) / 2 for k in range(2))
    e, g = mid(a, b), mid(c, d)
    for i, (p, q) in enumerate(edges(ring)):
        if foot:
            f.wall(p, q, BASE, foot[1], foot[0])
        f.wall(p, q, foot[1] if foot else BASE, eave, wall)
    f.tri((e, ridge), (a, eave), (b, eave), wall)
    f.tri((g, ridge), (c, eave), (d, eave), wall)
    _, u, n = side(a, b)                                     # n points out of the first gable
    rise = (ridge - eave) / (math.dist(a, b) / 2)
    out = lambda p, s, t: (p[0] + u[0] * s + n[0] * t, p[1] + u[1] * s + n[1] * t)
    low = eave - over * rise
    A, B, C, D, E, G = (out(a, -over, over), out(b, over, over), out(c, over, -over), out(d, -over, -over),
                        out(e, 0, over), out(g, 0, -over))
    H = .12
    f.flat([(D, low + H), (A, low + H), (E, ridge + H), (G, ridge + H)], roof)
    f.flat([(B, low + H), (C, low + H), (G, ridge + H), (E, ridge + H)], roof)
    for p, q in ((D, A), (B, C)):
        f.sheet(p, q, low - .12, low + H, fascia)
    for p, q, r in ((A, B, E), (C, D, G)):
        f.flat([(p, low - .12), (r, ridge - .12), (r, ridge + H), (p, low + H)], fascia)
        f.flat([(r, ridge - .12), (q, low - .12), (q, low + H), (r, ridge + H)], fascia)
    if solid:
        f.solid(list(ring), -1.2, eave)


def quad_ring(f):
    """The four main corners of the mapped outline."""
    ring = f.outline()
    pts = [min(ring, key=lambda p: s * p[0] + t * p[1]) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    return ccw(pts)


# ---------------------------------------------------------------------- research buildings, west and north
def research_operations(m):
    """Two-storey orange brick block with dark courses near the ground: photo 79 (one corner)."""
    f = Kit(m, "masonry", "frame", door="entry")
    TOP, ring = 8.3, quad_ring(Kit(m, "masonry", "frame"))
    for a, b in edges(ring):
        f.wall(a, b, BASE, TOP - .2, "masonry", scale=6)
        for z in (1.0, 2.3, 3.6):
            f.band(a, b, z, z + .22, "frame", .02)
        f.openings(a, b, 5.0, 6.6, "glass", 1.9, 7.2, frame="frame")
        f.openings(a, b, 1.35, 2.25, "glass", 1.9, 14.4, frame="frame")
    f.lid(ring, TOP, tile="masonry", drop=.3)
    court = [(-644.5, 42.5), (-644.5, 58.5), (-629.5, 58.5), (-629.5, 42.5)]
    f.block(ccw(court), TOP - .3, TOP + .5, "shade")            # screen round the sunken roof well
    f.solid(ring, -1.2, TOP)
    f.entries()


def research_operations_west(m):
    """Long cream block with staggered terracotta stripes and a grey corrugated north end: photo 80.

    Newer than the scan; 6.4 m is read from the cars beside it in the photo.
    """
    f = Kit(m, "ivory", "frame", door="entry")
    TOP, ring = 6.4, quad_ring(Kit(m, "ivory", "frame"))
    for a, b in edges(ring):
        length, u, n = side(a, b)
        if length < 40:
            f.wall(a, b, BASE, TOP - .15, "shade" if n[1] > 0 else "ivory")
            continue
        f.wall(a, b, BASE, TOP - .15, "ivory", scale=6)
        bay = length / 12
        for i in range(12):
            t = i * bay
            for z, s, e in ((1.3, .1, .5), (2.4, .45, .92), (3.5, .1, .62), (4.6, .3, .92), (5.4, .1, .42)):
                if (i + round(z * 3)) % 4:
                    p, q = along(a, u, n, t + s * bay, .03), along(a, u, n, t + e * bay, .03)
                    f.sheet(p, q, z, z + .5, "orange")
            p, q = along(a, u, n, t - .12, .05), along(a, u, n, t + .12, .05)
            if i:
                f.sheet(p, q, .1, TOP - .15, "metal")
    f.lid(ring, TOP, edge=.15, drop=.3)
    f.solid(ring, -1.2, TOP)
    f.entries()


def waterview_science(m):
    """Red brick over pale panels, square dark windows; round brick columns stand in the corner entrance.

    Entrance and both finishes: photo 98. The west third was added after the scan and gets the same height.
    """
    f = Kit(m, "masonry", "frame", door="entry")
    TOP = 8.7
    ring = f.outline()
    ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1.5]
    corner = min(range(len(ring)), key=lambda i: math.dist(ring[i], (-614, 664.3)))
    for i, (a, b) in enumerate(edges(ring)):
        length, u, n = side(a, b)
        if length < 7 and u[0] > .3 and u[1] > .3:           # the cut corner is the entrance
            c, d = f.niche(a, b, .05, 7.2, 2.2, tile="panel", floor="concrete", ceiling="white")
            f.wall(a, b, BASE, .05, "concrete")
            f.glass(c, d, .05, 3.6, "glass", 3)
            f.glass(c, d, 3.6, 7.2, "glass", 3)
            f.wall(a, b, 7.2, TOP - .2, "panel")
            for t in (.9, length - .9):
                m.post(along(a, u, n, t, -.5), 7.2, .5, "masonry", sides=10)
                m.solids["posts"].append([*along(a, u, n, t, -.5), .5])
            continue
        f.wall(a, b, BASE, 3.6, "panel")
        f.wall(a, b, 3.6, TOP - .2, "masonry", scale=5)
        f.openings(a, b, .9, 2.7, "glass", 2.4, 6.0)
        f.openings(a, b, 5.1, 6.9, "glass", 2.4, 6.0)
    f.lid(ring, TOP, tile="white", drop=.3)
    f.solid(ring, -1.2, TOP)
    f.entries()


def white_bands(name=None):
    """Offices at Synergy Park North: white bands, dark ribbon glass, brown and black entrance piers (photo 86)."""
    def build(m):
        f = Kit(m, "white", "frame", door="entry")
        TOP = 9.0
        ring = f.outline()
        ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1.2]
        for a, b in edges(ring):
            f.wall(a, b, BASE, .35, "concrete")
            f.glass(a, b, .35, 3.1, "glass", 3.0)
            f.sheet(a, b, 3.1, 4.7, "white")
            f.band(a, b, 3.85, 3.93, "metal", .02)
            f.glass(a, b, 4.7, 7.3, "glass", 3.0)
            f.sheet(a, b, 7.3, TOP - .2, "white")
            f.band(a, b, 8.05, 8.13, "metal", .02)
        f.lid(ring, TOP, tile="white", drop=.3)
        f.solid(ring, -1.2, TOP)
        for cfg in m.recipe.get("access", [])[:4]:
            n = cfg["normal"]
            u = (-n[1], n[0])
            for s in (-1, 1):
                p = along(cfg["point"], u, n, s * 2.9, .1)
                pier = ccw([along(p, u, n, x, y) for x, y in ((-.35, 0), (.35, 0), (.35, .7), (-.35, .7))])
                f.block(pier, BASE, 3.1, "frame")
                f.block(pier, 3.1, TOP + .5, "orange", roof="white")
                f.solid(pier, -1.2, TOP)
        if name:
            cfg = m.recipe["access"][0]
            f.letters(name, along(cfg["point"], (-cfg["normal"][1], cfg["normal"][0]), cfg["normal"], 0, .06),
                      cfg["normal"], 3.45, .5, 1.6, "frame")
        f.entries()
    return build


# ---------------------------------------------------------------------- service yard and small laboratories
def north_lab(m):
    """Grey corrugated shed with roll-up doors: photo 75. The scan shows a taller east part and a low north lean-to."""
    f = Kit(m, "lightmetal", "white", door="entry")
    west = [(63.7, 509.9), (63.5, 493.1), (118.5, 493.1), (118.5, 509.9)]
    east = [(118.5, 509.9), (118.5, 493.6), (139.5, 493.4), (139.8, 509.4)]
    shed(f, west, 4.95, 5.65, "lightmetal", "lightmetal")
    shed(f, east, 6.2, 6.75, "lightmetal", "lightmetal")
    for ring, top in ((rect(63.8, 509.8, 75.8, 512.9), 4.6), (rect(89.5, 509.8, 99.2, 522.1), 3.4)):
        f.block(ring, BASE, top, "lightmetal", edge="white", collide=False)
        f.solid(ring, -1.2, top)
    for a, b, spots in (((95.6, 493.05), (118.5, 493.05), (4, 17)), ((63.5, 493.05), (95, 493.05), (7, 24)),
                        ((139.55, 493.4), (139.8, 509.4), (4.5, 11.5))):
        _, u, n = side(a, b)
        for t in spots:
            p, q = along(a, u, n, t - 1.6, .04), along(a, u, n, t + 1.6, .04)
            f.sheet(p, q, .05, 3.5, "white")
    f.entries()


def modular_lab(m):
    """Cream panel block, louvred windows, grey double doors under a metal canopy: photo 82."""
    f = Kit(m, "ivory", "frame", door="entry")
    ring = quad_ring(f)
    for a, b in edges(ring):
        f.wall(a, b, BASE, 3.65, "ivory")
        f.openings(a, b, .7, 2.6, "shade", 1.1, 4.4, frame="white")
        f.openings(a, b, 2.6, 2.95, "glass", 1.1, 4.4)
    f.lid(ring, 3.8, edge=.15, drop=0)
    f.solid(ring, -1.2, 3.8)
    f.entries()


def facilities(m):
    """Cream wings under low gables, a stone entrance and a charcoal corrugated sign wall: photo 15."""
    f = Kit(m, "ivory", "frame", door="entry")
    main = [(270.3, 686.7), (293.4, 686.8), (293.9, 734.0), (270.7, 734.3)]
    shed(f, main, 3.75, 5.45, "ivory", "metal", foot=("stone", 1.1), fascia="shade")
    east = [(301.5, 713.0), (301.5, 729.0), (293.5, 729.0), (293.5, 713.0)]
    shed(f, east, 3.9, 5.4, "ivory", "metal", foot=("stone", 1.1), fascia="shade")
    f.block(rect(293.5, 729.0, 299.4, 733.9), BASE, 4.2, "ivory", edge="frame")
    f.solid(rect(293.5, 729.0, 299.4, 733.9), -1.2, 4.2)
    for a, b in ((main[0], main[1]), (main[3], main[0]), (main[2], main[3])):
        f.openings(a, b, 1.3, 2.7, "glass", 1.4, 4.4, frame="white")
    tower = [(267.2, 712.0), (270.35, 711.0), (270.55, 718.3), (268.9, 718.5)]
    f.block(tower, BASE, 5.3, "stone", edge="frame")
    f.solid(tower, -1.2, 5.3)
    a, b = (269.9, 709.6), (264.6, 711.4)                     # the sign wall, across the entrance walk
    _, u, n = side(b, a)
    wall = ccw([b, a, along(a, u, n, 0, -.45), along(b, u, n, 0, -.45)])
    f.block(wall, BASE, 6.6, "shade", edge="frame")
    f.solid(wall, -1.2, 6.6)
    f.letters("FACILITIES MANAGEMENT", along(b, u, n, math.dist(a, b) / 2, .04), n, 4.3, .34, 4.8, "white")
    f.entries()


def gabled(eave, ridge, wall="lightmetal", roof="lightmetal", foot=None, across=False, bays=0):
    """Service-yard shed on the four corners of its outline; the ridge follows the long side unless `across`."""
    def build(m):
        f = Kit(m, wall, "white", door="entry")
        ring = quad_ring(f)
        if (math.dist(ring[0], ring[1]) > math.dist(ring[1], ring[2])) != across:
            ring = ring[1:] + ring[:1]
        shed(f, ring, eave, ridge, wall, roof, foot)
        for a, b in list(edges(ring))[1::2] if bays else ():
            f.openings(a, b, .05, min(eave - .4, 3.6), "white", 3.4, max(5.5, math.dist(a, b) / bays))
        f.entries()
    return build


def plain_block(top, wall="panel", rows=(), glass="glass", pitch=4.4, width=1.5, trim="frame", door="entry", cope=None):
    """Flat-roofed block on the mapped outline with rows of plain windows."""
    def build(m):
        f = Kit(m, wall, trim, door=door)
        ring = f.outline()
        ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > .6]
        for a, b in edges(ring):
            f.wall(a, b, BASE, top - .2, wall)
            for z0, z1 in rows:
                f.openings(a, b, z0, z1, glass, width, pitch, frame=trim)
        f.lid(ring, top, tile=cope or trim, drop=.2)
        f.solid(ring, -1.2, top)
        f.entries()
    return build


# ---------------------------------------------------------------------- physics
def physics(m):
    """One storey of buff brick with a round glass lobby on the north-west: the owner's photo 54.

    Only the lobby is in a photo. The scan gives four roof levels.
    """
    f = Kit(m, "stone", "white", door="entry")
    TOP, MID, HIGH = 4.7, 3.85, 6.6
    south = [(-35.7, 380.0), (-13.45, 379.95), (-13.45, 378.7), (3.65, 378.7), (3.7, 383.0), (23.3, 382.7), (22.8, 401.6),
             (17.7, 401.7), (4.85, 401.5), (-26.45, 401.4), (-26.45, 405.45), (-37.3, 405.4), (-34.4, 392.8)]
    north = [(4.85, 401.5), (17.7, 401.7), (17.7, 407.3), (23.35, 422.25), (-3.35, 431.5), (-9.2, 415.7), (5.04, 410.65)]
    for ring, skip in ((south, (7,)), (north, (0,))):
        for i, (a, b) in enumerate(edges(ring)):
            if i in skip:
                continue
            f.wall(a, b, BASE, TOP - .3, "stone", scale=3)
            f.openings(a, b, 1.0, 2.7, "glass", 1.3, 4.0, frame="white")
            f.sheet(a, b, TOP - .3, TOP, "white")
        f.solid(ring, -1.2, TOP)
    f.slab(south, TOP, "roof")
    f.slab(north, TOP, "roof")
    f.block(rect(-12.6, 379.6, 3.4, 392.4), TOP, HIGH, "stone", edge="white")
    # north lobby: glass bay under a round concrete hood on two columns
    c, out = (-8.45, 424.0), (-.937, .349)
    u = (-out[1], out[0])
    arc = lambda r, k=8: [(c[0] + r * (math.cos(t) * u[0] + math.sin(t) * out[0]),
                           c[1] + r * (math.cos(t) * u[1] + math.sin(t) * out[1])) for t in
                          (math.pi * i / k for i in range(k + 1))]
    hood, bay = arc(3.7), arc(2.5, 6)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(hood)) < 0:
        hood, bay = hood[::-1], bay[::-1]
    for a, b in zip(hood, hood[1:]):
        f.sheet(a, b, 3.0, 4.0, "concrete")
    f.slab(hood, 4.0, "roof")
    f.slab(hood, 3.0, "white", down=True)
    for a, b in zip(bay, bay[1:]):
        f.wall(a, b, BASE, .05, "concrete")
        f.glass(a, b, .05, 3.0, "glass", 2)
    a, b = (tuple(c[k] + 2.53 * out[k] + s * .95 * u[k] for k in range(2)) for s in (-1, 1))
    f.sheet(a, b, .06, 2.4, "entry")
    f.solid(hood, 3.0, 4.0)
    f.solid(bay, -1.2, 3.0)
    for s in (-1, 1):
        p = tuple(c[k] + s * 2.55 * u[k] + 2.1 * out[k] for k in range(2))
        m.post(p, 3.0, .32, "concrete", sides=10)
        m.solids["posts"].append([*p, .32])
    f.entries()


# ---------------------------------------------------------------------- recreation, alumni, activity
def rec_center_west(m):
    """Cream panels on a stone base; a blue glass bay on round columns shelters the north entrance: photo 49."""
    f = Kit(m, "panel", "silver")
    TOP, STONE = 10.0, 4.2
    W, E, S, N = -498.6, -439.7, 448.0, 481.6
    ring = [(W, S), (E, S), (E, N), (W, N)]
    for a, b in edges(ring):
        f.wall(a, b, BASE, STONE, "stone")
        f.wall(a, b, STONE, TOP - .2, "panel")
    for a, b in (((W, S), (E, S)), ((W, N), (W, S))):
        f.openings(a, b, 6.2, 8.4, "ribbon", 5.0, 8.5, frame="silver")
    f.openings((-466, N), (W, N), 6.2, 8.4, "ribbon", 5.0, 8.5, frame="silver")
    f.lid(ring, TOP, tile="zinc", drop=.4)
    f.solid(ring, -1.2, TOP)
    for r in (rect(-464, 454, -459.5, 465), rect(-448.5, 465.5, -443.5, 474)):
        f.block(r, TOP - .4, 11.8, "cladding")
    x0, x1, y, z0, z1 = -465.45, -447.8, 486.3, 3.9, 8.0      # the glass bay
    bay = [(x0, N), (x1, N), (x1, y), (x0, y)]
    for a, b in list(edges(bay))[1:]:
        f.sheet(a, b, z0, z0 + .9, "white")
        f.glass(a, b, z0 + .9, z1 - .3, "ribbon", 4.4)
        f.sheet(a, b, z1 - .3, z1, "white")
    f.slab(bay, z1, "roof")
    f.slab(bay, z0, "white", down=True)
    f.solid(bay, z0, z1)
    f.letters("REC CENTER WEST", ((x0 + x1) / 2, y + .02), (0, 1), z0 + .25, .48, 6.4, "frame")
    for x in (-464.4, -460.4, -452.8, -448.8):
        m.post((x, y - .8), z0, .32, "concrete", sides=10)
        m.solids["posts"].append([x, y - .8, .32])
    f.glass((x1 - .6, N + .02), (x0 + .6, N + .02), .05, 3.6, "store", 3.3)
    f.pave(x0, N, x1, y, "concrete", step=4.5, lift=.05)
    f.entries()


def alumni_center(m):
    """Glass halls under one wide thin roof that runs out over slim posts on the south: photo 14.

    The scan gives 8.7 m for the big roof and 10.1 m for the hall that rises through it.
    """
    f = Kit(m, "stone", "white")
    ROOF, UNDER, HALL = 8.8, 8.15, 10.2
    plate = [(319.2, .15), (335.3, .0), (335.5, 17.2), (390.8, 16.5), (391.1, 35.3), (377.7, 35.5), (377.8, 49.65),
             (375.4, 49.7), (375.4, 54.4), (323.5, 55.1), (323.2, 32.2), (315.95, 32.2), (315.75, 18.05), (319.45, 18.0)]
    f.plate(plate, UNDER, ROOF, "zinc", top="roof", under="white")
    hall = [(327.5, 24.0), (373.2, 24.0), (373.2, 51.0), (327.5, 51.0)]
    for a, b in edges(hall):
        f.glass(a, b, ROOF, HALL - .3, "store", 4.2)
        f.sheet(a, b, HALL - .3, HALL, "zinc")
    f.slab(hall, HALL, "roof")
    f.solid(hall, ROOF, HALL)
    body = [(321.85, 4.9), (333.0, 4.9), (333.0, 24.1), (361.2, 24.1), (361.2, 25.5), (372.7, 25.5), (372.7, 30.0),
            (377.0, 30.0), (377.0, 49.0), (374.7, 49.0), (374.7, 53.6), (324.2, 53.6), (324.2, 31.5), (321.85, 31.5)]
    solid_walls = (0, 6, 7, 11)
    for i, (a, b) in enumerate(edges(body)):
        if i in solid_walls:
            f.wall(a, b, BASE, UNDER, "stone")
        else:
            f.wall(a, b, BASE, .05, "concrete")
            f.glass(a, b, .05, 4.2, "store", 4.2)
            f.glass(a, b, 4.2, UNDER, "store", 4.2)
    f.solid(body, -1.2, UNDER)
    for p in ((320.2, 1.2), (324.3, 1.1), (334.4, .9), (334.6, 9.0), (341.5, 18.2), (352, 18.1), (362.5, 17.9),
              (373, 17.8), (383.5, 17.7), (389.8, 17.5), (389.9, 26), (390, 34.2), (380.5, 34.4)):
        m.post(p, UNDER, .13, "white", sides=6)
        m.solids["posts"].append([*p, .13])
    f.entries()


def activity_bookstore(m):
    """Low cream blocks either side of a tall glazed spine that ends in a round glass tower ringed with white rails.

    Tower and dark south-east wing: web photo 40, which the owner says is now the Activity Center entrance.
    West end: photo 90. The remaining sides repeat the cream walls.
    """
    f = Kit(m, "cream", "white")
    LOW, SPINE = 6.5, 9.8
    north = [(29.35, -118.9), (66.95, -118.9), (67.15, -102.5), (29.5, -102.0)]
    south = [(28.95, -164.2), (66.9, -164.9), (67.15, -129.6), (29.2, -129.5)]
    dark = [(67.1, -146.45), (85.4, -146.7), (85.5, -129.6), (67.15, -129.6)]
    for ring, tile, top, skip in ((north, "cream", LOW, 0), (south, "cream", LOW, 2), (dark, "charcoal", 5.9, 2)):
        for i, (a, b) in enumerate(edges(ring)):
            if i == skip or (ring is dark and i == 3):
                continue
            f.wall(a, b, BASE, top - .2, tile)
            if ring is dark:
                f.glass(*(along(a, *side(a, b)[1:], t, .03) for t in (1.0, math.dist(a, b) - 1.0)), .1, 2.9, "curtain", 3)
                for z in (3.3, 3.8, 4.3, 4.8, 5.3):
                    f.band(a, b, z, z + .05, "zinc", .02)
            else:
                f.openings(a, b, 1.0, 3.0, "window", 2.6, 7.5)
        f.lid(ring, top, tile="zinc" if ring is dark else "white", drop=.3)
        f.solid(ring, -1.2, top)
    X0, X1, Y0, Y1 = 24.75, 87.2, -129.5, -118.9
    spine = [(X0, Y0), (67.15, Y0), (X1, Y0), (X1, -121.0), (67, -121.0), (67, Y1), (X0, Y1)]
    f.wall(spine[0], spine[1], LOW - .3, SPINE - .3, "curtain", scale=4.2)
    f.glass(spine[1], spine[2], 5.6, SPINE - .3, "curtain", 4)
    f.glass((85.5, Y0), (X1, Y0), .05, 5.6, "curtain", 2)
    for z0, z1 in ((.05, 4.9), (4.9, SPINE - .3)):
        f.glass(spine[3], spine[4], z0, z1, "curtain", 4)
        f.glass(spine[6], spine[0], z0, z1, "curtain", 3.5)
    f.wall(spine[3], spine[4], BASE, .05, "stucco")
    f.wall(spine[6], spine[0], BASE, .05, "stucco")
    for a, b in ((spine[4], spine[5]), (spine[5], spine[6])):
        f.wall(a, b, LOW - .3 if b[0] < 60 else BASE, SPINE - .3, "stucco")
    for a, b in ((spine[6], (29.4, Y1)), ((29.2, Y0), spine[0])):
        pass
    f.wall((X0, Y0), (29.2, Y0), BASE, LOW - .3, "stucco")
    f.wall((29.4, Y1), (X0, Y1), BASE, LOW - .3, "stucco")
    for a, b in edges(spine):
        f.sheet(a, b, SPINE - .3, SPINE, "white")
    f.slab(spine, SPINE, "roof")
    f.solid(spine, -1.2, SPINE)
    # round tower
    c, R, TOP = (92.35, -124.65), 6.3, 10.8
    around = lambda r, k: [(c[0] + r * math.cos(math.tau * i / k), c[1] + r * math.sin(math.tau * i / k)) for i in range(k)]
    drum = around(R, 16)
    for a, b in edges(drum):
        f.wall(a, b, BASE, .05, "stucco")
        f.glass(a, b, .05, 5.0, "curtain", 3)
        f.glass(a, b, 5.0, TOP - .4, "curtain", 3)
        f.sheet(a, b, TOP - .4, TOP, "white")
    f.slab(drum, TOP, "roof")
    f.solid(drum, -1.2, TOP)
    ring = around(R + .85, 20)
    for z in (3.4, 3.9, 5.1, 5.6, 6.8, 7.3, 8.5, 9.0, 10.2, 10.7):
        for a, b in edges(ring):
            if a[0] > 87.6 or b[0] > 87.6:
                f.sheet(a, b, z, z + .13, "white")
                f.sheet(b, a, z, z + .13, "white")
    for i, p in enumerate(ring):
        if i % 2 == 0 and p[0] > 87.6:
            _, u, n = side(p, ring[(i + 1) % 20])
            m.beam(p, p, 3.3, TOP + .1, .09, .09, "white")
    f.letters("ACTIVITY CENTER", (85.52, -138.2), (1, 0), 3.25, .5, 6.5, "white")
    f.entries()


def utility_plant(m):
    """Cream concrete base with silver louvre screens round an open upper deck: photo 84.

    Scan: deck at 6.8 m, screens to 15.2 m, plant on the deck to 15 m, an open yard at the north end.
    """
    f = Kit(m, "cream", "zinc")
    X0, X1, S, N, YARD = 494.6, 510.8, -8.0, 49.8, 65.0
    BASE_TOP, SCREEN = 6.4, 15.3
    ring = rect(X0, S, X1, N)
    for a, b in edges(ring):
        f.wall(a, b, BASE, BASE_TOP, "cream")
    f.slab(ring, BASE_TOP, "roof")
    f.solid(ring, -1.2, SCREEN)
    for y in (6, 22, 38):
        f.sheet((X1 + .03, y - 1.6), (X1 + .03, y + 1.6), .05, 3.4, "zinc")
    for y in (-3, 1.5, 12, 16, 28, 32, 44):
        f.sheet((X1 + .03, y - .5), (X1 + .03, y + .5), .9, 2.0, "charcoal")
    off, high = .55, 42.6                                       # screens stop short of the yard
    deck = rect(X0 - off, S - off, X1 + off, high)
    for a, b in edges(deck):
        _, u, n = side(a, b)
        a0, b0 = along(a, u, n, off, -off), along(b, u, n, -off, -off)
        f.flat([(a0, BASE_TOP - .3), (b0, BASE_TOP - .3), (b, BASE_TOP + .5), (a, BASE_TOP + .5)], "panel")
        f.sheet(a, b, BASE_TOP + .5, BASE_TOP + .8, "zinc")
        z = BASE_TOP + 1.05
        while z < SCREEN - .8:
            f.sheet(a, b, z, z + .32, "panel")
            f.sheet(b, a, z, z + .32, "panel")
            z += .52
        f.flat([(a, SCREEN - .7), (b, SCREEN - .7), (b0, SCREEN), (a0, SCREEN)], "panel")
        f.flat([(b, SCREEN - .7), (a, SCREEN - .7), (a0, SCREEN), (b0, SCREEN)], "zinc")
        length = math.dist(a, b)
        count = max(2, round(length / 4.2))
        for i in range(count + 1):
            t = min(length - .1, max(.1, length * i / count))
            p, q = along(a, u, n, t - .1, .03), along(a, u, n, t + .1, .03)
            f.sheet(p, q, BASE_TOP + .5, SCREEN - .7, "zinc")
    f.block(rect(499.2, 4.5, 508.6, 32), BASE_TOP, 14.6, "stucco")
    yard = [(X0, N), (X1, N), (X1, YARD), (X0, YARD)]
    for a, b in list(edges(yard))[1:]:
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, -.3), along(b, u, n, 0, -.3)
        f.wall(a, b, BASE, 3.2, "cream")
        f.wall(d, c, 0, 3.2, "cream")
        f.flat([(a, 3.2), (b, 3.2), (d, 3.2), (c, 3.2)], "white")
    f.slab(yard, .03, "stucco")
    f.solid(yard, -1.2, 3.2)
    f.entries()


FORMS = {
    "research_operations": research_operations, "research_operations_west": research_operations_west,
    "waterview_science": waterview_science, "synergy_park_north": white_bands("3000"),
    "synergy_park_north_2": white_bands(), "north_lab": north_lab, "modular_lab": modular_lab,
    "facilities": facilities, "physics": physics, "rec_center_west": rec_center_west,
    "alumni_center": alumni_center, "activity_bookstore": activity_bookstore, "utility_plant": utility_plant,
    "safety_grounds": gabled(4.45, 4.9), "service_building": gabled(4.05, 4.6, bays=6),
    "surplus": gabled(6.2, 7.8, bays=5), "pole_barn": gabled(4.6, 5.8, bays=7), "events": gabled(5.0, 6.4, bays=2),
    "shop": gabled(5.0, 6.5, wall="shade", roof="metal", bays=6), "fm_storage": gabled(4.0, 5.1, bays=3),
    "housing_storage": plain_block(5.2, "metal", ((1.0, 2.6),), pitch=5.2, width=2.2, trim="white"),
    "north_office": plain_block(4.25, "panel", ((1.0, 2.5),)),
    "physics_annex": plain_block(3.95, "stucco", ((.9, 2.4),), "window", 6.2, 1.1, "bronze", "doors"),
    "classroom": plain_block(3.95, "stucco", ((.9, 2.5),), "window", 5.0, 1.3, "bronze", "doors"),
}

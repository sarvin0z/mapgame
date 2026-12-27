"""Research, service, recreation and alumni buildings.

They use the shared `research_service`, `landmarks` and `engineering` texture sheets, so none adds a texture.
Roof heights are the 2018 USGS scan less each building's seat, unless a docstring says otherwise.
"""
import math

from atlas_buildings import along, side
from campus_core import Kit, ccw, edges, night_glass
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


def inset(ring, d):
    """The ring moved `d` metres inwards, with mitred corners."""
    out = []
    for i, p in enumerate(ring):
        _, u, n = side(ring[i - 1], p)
        _, v, k = side(p, ring[(i + 1) % len(ring)])
        s = d / (1 + n[0] * k[0] + n[1] * k[1])
        out.append((p[0] - (n[0] + k[0]) * s, p[1] - (n[1] + k[1]) * s))
    return out


def corners(ring, tolerance=.25):
    """The ring without points that lie on a straight wall."""
    ring = list(ring)
    i = 0
    while i < len(ring):
        a, p, b = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
        long = math.dist(a, b)
        off = abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / long if long else 0
        if off < tolerance or math.dist(a, p) < 1.5:
            ring.pop(i)
            i = 0
        else:
            i += 1
    return ring


def white_bands(name=None, front=0):
    """Offices at Synergy Park North: black glass set back under two bevelled white bands (photo 86).

    The photo shows the angled entrance on the south-west, with "3000" over the door between two free-standing
    copper piers. The other sides are in no photo and repeat the same bands. No scan covers this part of campus.
    """
    def build(m):
        f = Kit(m, "stucco", "soot", door="black")
        TOP, BACK = 9.0, .5
        ring = corners(f.outline())
        wall = inset(ring, BACK)
        for (a, b), (c, d) in zip(edges(ring), edges(wall)):
            f.sheet(a, b, BASE, .12, "concrete")
            f.flat([(a, .12), (b, .12), (d, .12), (c, .12)], "concrete")
            _, _, n = side(c, d)
            for z0, z1, rail in ((.12, 3.35, .85), (4.8, 7.5, 5.55)):
                f.glass(c, d, z0, z1, "black", 4.0)
                p, q = (tuple(v[k] + n[k] * .06 for k in range(2)) for v in (c, d))
                f.sheet(p, q, rail, rail + .09, "brass")
                f.flat([(c, rail + .09), (p, rail + .09), (q, rail + .09), (d, rail + .09)][::1], "brass")
            for low, crease, high in ((3.35, 4.05, 4.8), (7.5, 8.2, TOP)):
                f.flat([(c, low), (d, low), (b, crease), (a, crease)], "stucco_low")
                f.sheet(a, b, crease, high, "stucco")
            f.flat([(a, 4.8), (b, 4.8), (d, 4.8), (c, 4.8)], "stucco")
        f.lid(ring, TOP, edge=.07, tile="metal", drop=.35)
        f.solid(f.outline(), -1.2, TOP)
        access = m.recipe.get("access", [])
        for i, cfg in enumerate(access):
            n = cfg["normal"]
            u = (-n[1], n[0])
            wide = 2.5 if name and i == front else 1.45
            at = lambda x, y: along(cfg["point"], u, n, x, y)
            for s in (-1, 1):                               # black portal round the doors, out to the band's edge
                f.sheet(at(s * wide - .2, -.1), at(s * wide + .2, -.1), .12, 3.45, "soot")
                a, b = at(s * (wide - .2), -BACK), at(s * (wide - .2), -.1)
                f.sheet(*((a, b) if s < 0 else (b, a)), .12, 3.45, "soot")
                a, b = at(s * (wide + .2), -BACK), at(s * (wide + .2), -.1)
                f.sheet(*((b, a) if s < 0 else (a, b)), .12, 3.45, "soot")
            f.sheet(at(.2 - wide, -.1), at(wide - .2, -.1), 2.75, 3.45, "soot")
            f.sheet(at(-.97, .07 - BACK), at(.97, .07 - BACK), .12, 2.7, "metal")      # door frame and pull bar
            f.sheet(at(-.3, .1 - BACK), at(.3, .1 - BACK), 1.1, 1.16, "metal")
        if name:
            cfg = access[front]
            n = cfg["normal"]
            u = (-n[1], n[0])
            for s in (-1, 1):
                at = lambda x, y: along(cfg["point"], u, n, s * 3.5 + x, 3.0 + y)
                box = lambda h: ccw([at(x, y) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))])
                for h, z0, z1, tile in ((.5, BASE, 2.55, "soot"), (.53, 2.55, 2.68, "metal"), (.42, 2.68, 7.3, "copper"),
                                        (.38, 7.3, 8.5, "stucco"), (.5, 8.5, 8.62, "metal")):
                    for a, b in edges(box(h)):
                        f.sheet(a, b, z0, z1, tile)
                    if h >= .5:
                        f.slab(box(h), z1, tile)
                for a, b in edges(box(.425)):               # joints between the copper panels
                    for z in (4.2, 5.75):
                        f.sheet(a, b, z, z + .04, "soot")
                f.solid(box(.5), -1.2, 8.6)
                m.post(along(cfg["point"], u, n, s * 6.2, -.42), 3.6, .2, "stucco", sides=8)
            f.letters(name, along(cfg["point"], u, n, 0, .03), n, 4.12, .52, 1.75, "soot")
        f.entries(out=.08 - BACK, height=2.6)
    return build


# ---------------------------------------------------------------------- service yard and small laboratories
def north_lab(m):
    """Cream ribbed metal shed with white doors: photo 75, taken from the south-west (confirmed 2026-12-26).

    The scan shows a taller east part and low wings on the north. The two faces in the photo have their doors,
    windows and coolers placed from it; the east part's doors are unverified.
    """
    f = Kit(m, "cream", "white", door="entry")
    west = [(63.7, 509.9), (63.5, 493.1), (118.5, 493.1), (118.5, 509.9)]
    east = [(118.5, 509.9), (118.5, 493.6), (139.5, 493.4), (139.8, 509.4)]
    shed(f, west, 4.95, 5.65, "cream", "lightmetal")
    shed(f, east, 6.2, 6.75, "cream", "lightmetal")
    for ring, top in ((rect(63.8, 509.8, 75.8, 512.9), 4.6), (rect(89.5, 509.8, 99.2, 522.1), 3.4)):
        f.block(ring, BASE, top, "cream", edge="white", collide=False)
        f.solid(ring, -1.2, top)

    def spots(a, b, items):
        """Flat fittings on a wall: (from, to, sill, head, tile, frame width)."""
        _, u, n = side(a, b)
        for s, t, z0, z1, tile, trim in items:
            if trim:
                f.sheet(along(a, u, n, s - trim, .03), along(a, u, n, t + trim, .03), max(.03, z0 - trim), z1 + trim, "stucco_low")
            f.sheet(along(a, u, n, s, .05), along(a, u, n, t, .05), z0, z1, tile)

    def cooler(a, b, t, z, wide, high, deep):
        _, u, n = side(a, b)
        p = [along(a, u, n, t + s * wide / 2, d) for s, d in ((-1, 0), (-1, deep), (1, deep), (1, 0))]
        for q, r in zip(p, p[1:]):
            f.sheet(q, r, z, z + high, "stucco_low")
        f.slab(p, z + high, "white")

    door = lambda s, wide=1.0: (s, s + wide, .04, 2.15, "white", .07)
    spots(west[0], west[1], [door(1.5), (6.7, 9.8, .04, 3.6, "stucco_low", .06), door(6.85), door(8.45), door(10.9),
                             (14.0, 14.6, 1.5, 2.15, "glass", .08)])
    cooler(west[0], west[1], 4.2, 1.5, .7, .5, .35)
    cooler(west[0], west[1], 15.4, 0, 1.1, .85, .9)
    big = lambda s: (s, s + 3.6, .04, 3.7, "white", .14)
    glazed = lambda s: (s + .55, s + 1.05, 1.5, 2.0, "glass", 0)
    row = [(7.6, 8.4, .8, 1.5, "glass", .08), (7.6, 8.4, 1.6, 2.3, "stucco_low", .08), big(8.6), glazed(8.6), door(12.7)]
    row += [big(24.0), glazed(24.0), door(38.0), (40.4, 41.2, 1.3, 2.2, "glass", .08), big(47.0), glazed(47.0)]
    spots(west[1], west[2], row)
    cooler(west[1], west[2], 3.8, 1.5, .8, .5, .4)
    spots(east[2], east[3], [big(3.0), glazed(3.0), big(9.2), glazed(9.2)])
    m.post((66.0, 506.0), 6.4, .22, "lightmetal", sides=8)    # flues on the west end
    m.post((66.2, 503.4), 6.2, .3, "stucco_low", sides=8)
    f.entries()


def plain_doors(f, p, n, z, height=2.25, width=1.9):
    """Dark double doors with two narrow lights and a pull bar."""
    u = (-n[1], n[0])
    at = lambda t, out: along(p, u, n, t, out)
    f.sheet(at(-width / 2, .05), at(width / 2, .05), z, z + height, "frame")
    for t in (-.3, .3):
        f.sheet(at(t - .09, .07), at(t + .09, .07), z + 1.0, z + 1.75, "stucco")


def modular_lab(m):
    """Cream stucco block: slim windows between grey louvred screens, dark doors under a red-edged metal awning.

    From the owner's photo 16 (west end of Modular Lab 2, with its steps and ramp) and web photo 82 (its south-east
    corner). The owner says Modular Lab 1 has the same style, so it repeats them. North walls: no photo.
    """
    f = Kit(m, "render", "frame")
    TOP, FLOOR = 3.85, .06
    ring = quad_ring(f)
    for a, b in edges(ring):
        length, u, n = side(a, b)
        at = lambda t, out=0.0: along(a, u, n, t, out)
        f.sheet(a, b, BASE, TOP - .15, "render")
        def window(t, z0=1.0, z1=2.45, w=.62):
            f.sheet(at(t - w / 2 - .07, .02), at(t + w / 2 + .07, .02), z0 - .07, z1 + .07, "white")
            f.sheet(at(t - w / 2, .035), at(t + w / 2, .035), z0, z1, "black")
        if length > 25:
            count = int((length - 3) // 5.4)
            for i in range(count):                            # a screen and a slim window in every bay
                t = length / 2 + (i - (count - 1) / 2) * 5.4
                p, q = at(t - 1.5, .06), at(t + .3, .06)
                m.quad("lightmetal", [(p, .35), (q, .35), (q, 2.85), (p, 2.85)], ((0, 0), (0, 1), (1, 1), (1, 0)))
                window(t + 1.0, .5, 2.8)
        elif n[0] < 0:                                        # west end: the door is at its south corner
            window(1.9)
            window(6.2)
    f.lid(ring, TOP, edge=.15, drop=0)
    f.solid(ring, -1.2, TOP)

    if m.spec["slug"] == "modular_lab_1":                     # canopy to Modular Lab 2, in two levels (map and scan)
        for x0, x1, z in ((-254.3, -248.4, 2.05), (-248.4, -242.3, 3.05)):
            plate = rect(x0, 110.05, x1, 112.75)
            f.plate(plate, z - .22, z, "orange", top="lightmetal", under="lightmetal", collide=False)
            for x in (x0 + 1.2, x1 - 2.6):
                for y in (110.2, 112.6):
                    m.beam((x, y), (x, y), m.ground((x, y)) - .1, z - .2, .12, .12, "white")

    for cfg in m.recipe.get("access", []):
        p, n = tuple(cfg["point"]), (1, 0) if cfg["normal"][0] > 0 else (-1, 0)
        x, y, s = p[0], p[1], n[0]
        ground = m.ground((x + s * 1.0, y)) + .06
        raised = ground < FLOOR - .5
        z = FLOOR if raised else ground
        plain_doors(f, p, n, z)
        linked = (n[0] < 0) == (m.spec["slug"] == "modular_lab_1")   # these two doors share the canopy between the labs
        # Awning, tilted up at its outer edge.
        y0, y1, out = y - 1.0, y + 1.7, x + s * 1.7
        near, far = z + 2.75, z + 3.0
        top = [((x, y0), near), ((out, y0), far), ((out, y1), far), ((x, y1), near)]
        for h, tile, flip in () if linked else ((.14, "lightmetal", s < 0), (0, "white", s > 0)):
            pts = [(q, k + h) for q, k in top]
            f.flat(pts[::-1] if flip else pts, tile)
        for (q, k), (r, j) in () if linked else ((top[0], top[1]), (top[1], top[2]), (top[2], top[3])):
            pts = [(q, k), (r, j), (r, j + .14), (q, k + .14)]
            f.flat(pts if s > 0 else [pts[1], pts[0], pts[3], pts[2]], "orange")
        if not raised:
            m.access({**cfg, "finish": z})
            continue
        # Landing, steps down away from the wall, and a ramp along the wall to the north.
        S, N, edge = y - 1.2, y + 1.6, x + s * 2.1
        low = m.ground((x + s * 5.4, y)) + .04
        steps = max(2, math.ceil((FLOOR - low) / .165))
        def tread(xa, xb, ya, yb, za, zb, tile="concrete"):
            q = [((xa, ya), za), ((xb, ya), zb), ((xb, yb), zb), ((xa, yb), za)]
            f.flat(q if xb > xa else q[::-1], tile)
        tread(x, edge, S, N, FLOOR, FLOOR)
        m.solids["paving"].append([[x, S, FLOOR], [edge, S, FLOOR], [edge, N, FLOOR], [x, N, FLOOR]])
        foot = edge + s * .36 * steps
        for i in range(steps):
            xa, xb = edge + s * .36 * i, edge + s * .36 * (i + 1)
            hi, lo = (FLOOR - (FLOOR - low) * k / steps for k in (i, i + 1))
            q = [((xa, S), lo), ((xa, N), lo), ((xa, N), hi), ((xa, S), hi)]
            f.flat(q if s > 0 else [q[1], q[0], q[3], q[2]], "concrete")
            tread(xa, xb, S, N, lo, lo)
        m.solids["paving"].append([[edge, S, FLOOR], [foot, S, low], [foot, N, low], [edge, N, FLOOR]])
        end = y + 14.6
        rim, base = x + s * 1.8, m.ground((x + s * 1.0, end)) + .05
        q = [((x, N), FLOOR), ((rim, N), FLOOR), ((rim, end), base), ((x, end), base)]
        f.flat(q if s > 0 else [q[1], q[0], q[3], q[2]], "concrete")
        m.solids["paving"].append([[*r, k] for r, k in q])
        for a, b, za, zb in (((rim, N), (rim, end), FLOOR, base), ((edge, S), (foot, S), FLOOR, low),
                             ((edge, N), (foot, N), FLOOR, low), ((x, S), (edge, S), FLOOR, FLOOR)):
            bottom = -2.0
            q = [(a, bottom), (b, bottom), (b, zb), (a, za)]
            f.flat(q, "concrete")
            f.flat([q[1], q[0], q[3], q[2]], "concrete")
        for a, b, za, zb in (((rim, N), (rim, end), FLOOR, base), ((edge, S + .08), (foot, S + .08), FLOOR, low),
                             ((edge, N - .08), (foot, N - .08), FLOOR, low)):
            for h in (.38, .66, .94):                         # three-bar rails
                m.beam(a, b, za + h, zb + h, .04, .04, "metal")
            for q, k in ((a, za), (b, zb)):
                m.beam(q, q, k, k + .96, .05, .05, "metal")


def safety_grounds(m):
    """Low shed of pale ribbed metal with a glazed entrance and clipped hedges.

    Front from web photo 77, confirmed by the owner on 2026-12-26; roof heights from the scan. Other sides: no photo.
    """
    f = Kit(m, "cream", "white")
    ring = quad_ring(f)
    if math.dist(ring[0], ring[1]) > math.dist(ring[1], ring[2]):
        ring = ring[1:] + ring[:1]
    shed(f, ring, 4.6, 4.95, "cream", "lightmetal")
    front, back = m.recipe["access"][:2]
    p, n = tuple(front["point"]), front["normal"]
    u = (-n[1], n[0])
    at = lambda t, out=0.0: along(p, u, n, t, out)
    z = max(.05, m.ground(at(0, .6)) + .06)
    f.sheet(at(-1.8, .03), at(1.8, .03), z, z + 3.3, "white")
    for t0, t1, z0, z1 in ((-1.72, -.98, 0, 1.0), (-1.72, -.98, 1.08, 2.2), (.98, 1.72, 0, 1.0), (.98, 1.72, 1.08, 2.2),
                           (-1.72, -.98, 2.28, 3.22), (-.9, .9, 2.28, 3.22), (.98, 1.72, 2.28, 3.22),
                           (-.82, -.12, .12, 2.1), (.12, .82, .12, 2.1)):
        f.sheet(at(t0, .05), at(t1, .05), z + z0, z + z1, "frame")
    for t0, t1 in ((-7.2, -3.4), (3.2, 7.0)):
        f.sheet(at(t0 - .08, .03), at(t1 + .08, .03), .95, 2.55, "white")
        f.sheet(at(t0, .05), at(t1, .05), 1.03, 2.47, "black")
    for t0, t1 in ((-9.2, -2.3), (2.3, 7.8)):
        hedge = [at(t0, 1.9), at(t1, 1.9), at(t1, .7), at(t0, .7)]
        for a, b in edges(hedge):
            f.sheet(a, b, -.6, 1.15, "hedge")
        f.slab(hedge, 1.15, "hedge")
        f.solid(hedge, -.6, 1.15)
    m.access({**front, "finish": z})
    p, n = tuple(back["point"]), back["normal"]
    yard = (p, n)
    for i, (a, b) in enumerate(edges(ring)):
        if i % 2 and sum(k * j for k, j in zip(side(a, b)[2], n)) < .9:     # the lot side has its own doors
            f.openings(a, b, 1.0, 2.3, "black", 1.5, 8.2, frame="white")
    back_lot(f, m, *yard)
    z = max(.05, m.ground(along(p, (-n[1], n[0]), n, 0, .6)) + .06)
    plain_doors(f, p, n, z)
    m.access({**back, "finish": z})


def back_lot(f, m, p, n):
    """The long wall on the lot: doors under teal signs, roll-up doors, yellow bollards, marked stalls with wheel
    stops and a light mast. From the owner's photo 72; the spacing is estimated.
    """
    u = (-n[1], n[0])
    if u[0] > 0:                                            # run north-west, along the wall away from the mapped door
        u = (-u[0], -u[1])
    at = lambda t, out: (p[0] + u[0] * t + n[0] * out, p[1] + u[1] * t + n[1] * out)
    floor = lambda q: m.ground(q) + .03

    def quad(t0, t1, z0, z1, tile, out):
        a, b = at(t0, out), at(t1, out)
        if (b[0] - a[0]) * -n[1] + (b[1] - a[1]) * n[0] < 0:
            a, b = b, a
        base = floor(at((t0 + t1) / 2, .2))
        f.sheet(a, b, base + z0, base + z1, tile)

    quad(14.9, 15.8, 1.0, 2.45, "frame", .04)                # one window, then two doors with a sign over each
    quad(14.98, 15.72, 1.08, 2.37, "black", .06)
    for t in (17.4, 21.0):
        quad(t - .55, t + .55, 0, 2.2, "frame", .05)
        quad(t - .16, t + .16, 1.2, 1.75, "black", .07)
        quad(t - .5, t + .5, 2.42, 2.92, "glass", .05)
    for t in (25.8, 31.4, 37.0):                             # open bays, dark inside
        quad(t - 1.95, t + 1.95, 0, 3.4, "lightmetal", .03)
        quad(t - 1.75, t + 1.75, 0, 3.2, "black", .05)
    for t in (13.6, 23.2, 34.2):
        quad(t - .06, t + .06, 0, 4.4, "shade", .1)           # downspouts
    quad(.2, 41.5, 4.42, 4.62, "shade", .09)                 # dark gutter
    for t in (16.4, 18.5, 19.9, 22.2, 23.6, 28.3, 33.9, 39.4):
        x, y = at(t, .6)
        m.post((x, y), floor((x, y)) + 1.05, .1, "brass", sides=6)
    for t in (15.9, 16.2):                                   # green backflow pipe by the first door
        a = at(t, .45)
        m.beam(a, a, floor(a), floor(a) + .75, .07, .07, "hedge")
    a, b = at(15.1, .45), at(16.2, .45)
    m.beam(a, b, floor(a) + .75, floor(b) + .75, .07, .07, "hedge")

    def lay(t0, t1, o0, o1, tile, lift):
        ring = ccw([at(t0, o0), at(t1, o0), at(t1, o1), at(t0, o1)])
        f.flat([(q, m.ground(q) + lift) for q in ring], tile)

    for k in range(5):                                       # stall lines and a wheel stop to each stall
        t = 1.6 + k * 2.85
        for o in (1.6, 3.6, 5.6):
            lay(t - .06, t + .06, o, o + 2.0, "white", .11)
        if k < 4:
            a, b = at(t + .55, 1.75), at(t + 2.3, 1.75)
            top = m.ground(at(t + 1.4, 1.75)) + .17
            ring = ccw([at(t + .55, 1.65), at(t + 2.3, 1.65), at(t + 2.3, 1.95), at(t + .55, 1.95)])
            for c, d in edges(ring):
                f.sheet(c, d, top - .25, top, "white")
            f.slab(ring, top, "white")
    q = at(42.6, 3.0)
    head = floor(q) + 12.0
    m.post(q, head, .13, "metal", sides=6)
    for s in (-.55, .55):
        x, y = q[0] + u[0] * s, q[1] + u[1] * s
        f.box(x - .28, y - .28, x + .28, y + .28, head - .25, head, "shade", roof="shade", collide=False, bottom=True, soffit="shade")


def low_office(f, a, b, spots, foot=1.0, sill=1.05, head=2.6):
    """Dark windows in white frames on a pale wall: spots = (from, width) along a-b."""
    _, u, n = side(a, b)
    for t, w in spots:
        for grow, out, tile in ((.09, .03, "white"), (0, .05, "black")):
            f.sheet(along(a, u, n, t - grow, out), along(a, u, n, t + w + grow, out), sill - grow, head + grow, tile)


def lap(f, ring, z0, z1, tile="shade"):
    """Box clad in boards or ribbed sheet laid level: the upright texture turned on its side."""
    for a, b in edges(ring):
        length, u, n = side(a, b)
        for i in range(max(1, round(length / 4))):
            count = max(1, round(length / 4))
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            rows = max(1, round((z1 - z0) / 3.3))
            for r in range(rows):
                lo, hi = (z0 + (z1 - z0) * k / rows for k in (r, r + 1))
                f.m.quad(tile, [(p, lo), (q, lo), (q, hi), (p, hi)], ((0, 0), (0, 1), (1, 1), (1, 0)))
        f.sheet(along(a, u, n, 0, .03), along(b, u, n, 0, .03), z1 - .22, z1, "frame")
    f.slab(ring, z1, "frame")
    f.solid(ring, max(z0, -1.2), z1)


def facilities(m):
    """Pale wings on a stone base, a stone entrance and a tall wall of dark ribbed metal: photo 15.

    Confirmed by the owner on 2026-12-26. The photo shows the west entrance; the other sides repeat its wings.
    """
    f = Kit(m, "ivory", "frame", door="entry")
    main = [(270.3, 686.7), (293.4, 686.8), (293.9, 734.0), (270.7, 734.3)]
    shed(f, main, 3.75, 5.45, "stucco_low", "metal", foot=("stone", 1.1), fascia="frame")
    east = [(301.5, 713.0), (301.5, 729.0), (293.5, 729.0), (293.5, 713.0)]
    shed(f, east, 3.9, 5.4, "stucco_low", "metal", foot=("stone", 1.1), fascia="frame")
    f.block(rect(293.5, 729.0, 299.4, 733.9), BASE, 4.2, "ivory", edge="frame")
    f.solid(rect(293.5, 729.0, 299.4, 733.9), -1.2, 4.2)
    a, b = main[3], main[0]                                   # west side: tall windows north, small ones south
    low_office(f, a, b, [(2 + 3.3 * i, 1.35) for i in range(4)], sill=1.0, head=2.75)
    low_office(f, a, b, [(26.4, .8), (28.8, .8)] + [(32.5 + 3.6 * i, 1.35) for i in range(4)], sill=1.75, head=2.75)
    for a, b in ((main[0], main[1]), (main[2], main[3])):
        f.openings(a, b, 1.2, 2.75, "black", 1.35, 4.4, frame="white")
    tower = [(267.2, 712.0), (270.35, 711.0), (270.55, 718.3), (268.9, 718.5)]
    f.block(tower, BASE, 5.3, "stone", edge="frame")
    f.solid(tower, -1.2, 5.3)
    a, b = (270.2, 709.5), (264.7, 711.4)                     # the metal wall, across the entrance walk
    _, u, n = side(b, a)
    wall = ccw([b, a, along(a, u, n, 0, -.5), along(b, u, n, 0, -.5)])
    lap(f, wall, BASE, 6.6)
    length = math.dist(a, b)
    for t in (length - 2.6, length - 1.75, length - .9):      # three slim windows near the building
        p, q = along(b, u, n, t, .04), along(b, u, n, t + .42, .04)
        f.sheet(p, q, 1.55, 3.0, "stucco_low")
        p, q = along(b, u, n, t + .07, .06), along(b, u, n, t + .35, .06)
        f.sheet(p, q, 1.62, 2.93, "black")
    # curved canopy over the doors
    door = m.recipe["access"][0]
    p, n = tuple(door["point"]), door["normal"]
    u = (-n[1], n[0])
    arc = [along(p, u, n, 2.1 * math.cos(t), .1 + 1.5 * math.sin(t)) for t in (math.pi * k / 6 for k in range(7))]
    arc = ccw(arc)
    for a, b in zip(arc, arc[1:]):
        f.sheet(a, b, 2.95, 3.5, "frame")
    f.slab(arc, 3.5, "metal")
    f.slab(arc, 2.95, "metal", down=True)
    f.entries()


def housing_storage(m):
    """Low pale office and store under a shallow metal roof, a grey boarded pier by the entrance: web photo 96.

    Confirmed by the owner on 2026-12-26. The photo shows the north side. Newer than the laser scan, so the heights
    are measured against the doors and cars. The other three sides are not in it.
    """
    f = Kit(m, "ivory", "frame", door="entry")
    NE, NW, SW, SE = (-257.55, 622.2), (-301.5, 622.7), (-301.7, 602.9), (-257.8, 602.2)
    shed(f, [SE, NE, NW, SW], 3.75, 5.2, "stucco_low", "lightmetal",
         foot=("stone", .95), fascia="frame")
    length, u, n = side(NE, NW)
    at = lambda t, d=0.0: along(NE, u, n, t, d)
    door = math.dist(NE, m.recipe["access"][0]["point"])
    low_office(f, NE, NW, [(1.6, 1.5), (4.6, 1.5), (7.6, 1.5), (door - 5.2, 3.6), (door + 3.3, 3.4)], sill=1.0, head=2.85)
    low_office(f, NE, NW, [(door + 17.0, 2.2), (door + 20.2, 2.2)], sill=2.2, head=2.85)
    # covered cart bay: shaded back wall on its stone base, in a dark surround
    s, e = door + 8.0, door + 13.4
    f.sheet(at(s, .03), at(e, .03), -.3, 3.1, "frame")
    f.sheet(at(s + .15, .05), at(e - .15, .05), .95, 2.55, "metal")
    f.wall(at(s + .15), at(e - .15), -.3, .95, "stone", out=.05)
    f.sheet(at(s + .5, .07), at(s + 1.5, .07), .05, 2.2, "frame")
    # flat canopy over the doors, and the pier it ends against
    f.plate(ccw([at(door + 1.2), at(door - 5.4), at(door - 5.4, 2.0), at(door + 1.2, 2.0)]), 2.95, 3.55, "frame", under="stucco_low")
    pier = ccw([at(door + 1.2, -1.2), at(door + 2.6, -1.2), at(door + 2.6, 2.3), at(door + 1.2, 2.3)])
    for a, b in edges(pier):
        for r in range(2):
            lo, hi = (BASE + (5.7 - BASE) * k / 2 for k in (r, r + 1))
            m.quad("metal", [(a, lo), (b, lo), (b, hi), (a, hi)], ((0, 0), (0, 1), (.6, 1), (.6, 0)))
        f.sheet(along(a, u, n, 0, 0), b, 5.5, 5.7, "frame")
    f.slab(pier, 5.7, "frame")
    f.solid(pier, -1.2, 5.7)
    for a, b in ((SE, NE), (NW, SW), (SW, SE)):
        f.openings(a, b, 1.1, 2.7, "black", 1.5, 6.4, frame="white")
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
def physics_annex(m):
    """One plain storey of beige stucco with a dark roof edge, grey doors and a stair with rust-red rails.

    The north side is from photo 76 (confirmed 2026-12-26); its two doors and the stair fall where the map has
    them. The other sides repeat its windows and are unverified.
    """
    f = Kit(m, "stucco", "bronze", door="charcoal")
    TOP = 3.95
    ring = [p for i, p in enumerate(f.outline()) if math.dist(p, f.outline()[i - 1]) > .6]
    a, b, c, d = (47.15, 418.85), (29.1, 425.1), (22.4, 406.0), (40.43, 399.73)

    def window(p, q, t, wide=1.0):
        _, u, n = side(p, q)
        l, r = (along(p, u, n, t + s * wide / 2, .03) for s in (-1, 1))
        f.sheet(along(l, u, n, -.1, -.015), along(r, u, n, .1, -.015), .5, 2.25, "soffit")
        f.sheet(l, r, .6, 2.15, "white")
        l, r = along(l, u, n, .06, .01), along(r, u, n, -.06, .01)
        f.sheet(l, r, .66, 1.32, "bronze")
        f.sheet(l, r, 1.4, 2.09, "bronze")

    def door(p, q, t, wide):
        _, u, n = side(p, q)
        l, r = (along(p, u, n, t + s * wide / 2, .03) for s in (-1, 1))
        f.sheet(along(l, u, n, -.1, -.015), along(r, u, n, .1, -.015), .04, 2.25, "soffit")
        f.sheet(l, r, .05, 2.15, "charcoal")
        lites = (.72,) if wide < 1.3 else (.34, .66)
        for k in lites:
            f.sheet(along(l, u, n, wide * k - .09, .01), along(l, u, n, wide * k + .09, .01), 1.0, 1.75, "pane")
        if wide > 1.3:
            f.sheet(along(l, u, n, wide / 2 - .012, .01), along(l, u, n, wide / 2 + .012, .01), .05, 2.15, "zinc")

    for p, q in edges(ring):
        f.wall(p, q, BASE, TOP - .2, "canopy")
    for p, q, wins, doors in ((a, b, (2.6, 15.2), ((5.5, 1.0), (13.1, 1.8))), (b, c, (4, 10, 16), ()),
                              (c, d, (3.2, 10.3, 17.0), ((6.5, 1.8), (14.4, 1.0))), (d, a, (4, 10, 16), ())):
        for t in wins:
            window(p, q, t)
        for t, wide in doors:
            door(p, q, t, wide)
    f.lid(ring, TOP, tile="bronze", drop=.2)
    f.solid(ring, -1.2, TOP)

    # Landing along the wall to the first door, a stair north from its east end, and a ramp down at its west end.
    _, u, n = side(a, b)
    at = lambda t, k: along(a, u, n, t, k)
    Z, DEEP, LONG, W = .04, 1.6, 2.9, 2.0
    deck = [at(-.05, 0), at(6.4, 0), at(6.4, DEEP), at(W, DEEP), at(W, LONG), at(-.05, LONG)]
    f.slab(ccw(deck), Z, "stucco")
    for p, q in edges(ccw(deck)):
        f.sheet(p, q, BASE, Z, "stucco")
    for r in ([at(-.05, 0), at(6.4, 0), at(6.4, DEEP), at(-.05, DEEP)], [at(-.05, DEEP), at(W, DEEP), at(W, LONG), at(-.05, LONG)]):
        m.solids["paving"].append([[*p, Z] for p in r])
    foot = m.ground(at(9.0, .8)) + .03
    ramp = [(at(6.4, 0), Z), (at(6.4, DEEP), Z), (at(9.0, DEEP), foot), (at(9.0, 0), foot)]
    f.flat(ramp[::-1], "stucco")
    f.flat([(at(9.0, DEEP), BASE), (at(6.4, DEEP), BASE), (at(6.4, DEEP), Z), (at(9.0, DEEP), foot)], "stucco")
    m.solids["paving"].append([[*p, z] for p, z in ramp])
    low, count = m.ground(at(1.0, 5.1)) + .02, 6
    for i in range(count):
        k, z = LONG + 2.1 * i / count, Z - (Z - low) * (i + 1) / (count + 1)
        p, q, r, s = at(W, k), at(-.05, k), at(-.05, k + .35), at(W, k + .35)
        f.flat([(p, z), (s, z), (r, z), (q, z)][::-1], "stucco")
        f.sheet(r, s, z - .2, z, "panel")
        f.sheet(q, r, BASE, z, "stucco")
        f.sheet(s, p, BASE, z, "stucco")
    m.solids["paving"].append([[*at(W, LONG), Z], [*at(-.05, LONG), Z], [*at(-.05, 5.0), low], [*at(W, 5.0), low]])

    def rail(p, q, za, zb, gap=.3):
        m.beam(p, q, za + 1.0, zb + 1.0, .05, .05, "red")
        length, v, w = side(p, q)
        n_ = max(1, round(length / gap))
        for i in range(n_ + 1):
            t = length * i / n_
            z = za + (zb - za) * i / n_
            thick = .05 if i in (0, n_) else .022
            l, r = along(p, v, w, t - thick / 2), along(p, v, w, t + thick / 2)
            strip = [(l, z), (r, z), (r, z + 1.0), (l, z + 1.0)]
            f.flat(strip, "red")
            f.flat(strip[::-1], "red")
        lower = [(p, za + .1), (q, zb + .1), (q, zb + .14), (p, za + .14)]
        f.flat(lower, "red")
        f.flat(lower[::-1], "red")

    for p, q, za, zb in ((at(0, 0), at(0, LONG), Z, Z), (at(0, LONG), at(0, 5.0), Z, low),
                         (at(W, LONG), at(W, 5.0), Z, low), (at(W, DEEP), at(W, LONG), Z, Z)):
        rail(p, q, za, zb)
    f.solid(ccw([at(-.1, 0), at(-.1, LONG), at(.05, LONG), at(.05, 0)]), -1.6, 1.0)
    f.ramps()


def lattice_tower(f, m, x, y, top):
    """TAGER Tower, the lattice radio mast behind the Physics Building (owner's photo 78).

    Place: map. Height: the 2018 scan (50 m). Width, bracing and aerials: estimated from the photo.
    """
    foot = m.ground((x, y)) - .3
    half = lambda z: 1.75 - .75 * (z - foot) / (top - foot)
    corner = lambda k, z: (x + (1, -1, -1, 1)[k % 4] * half(z), y + (1, 1, -1, -1)[k % 4] * half(z))

    def bar(a, za, b, zb, wide, tile="frame"):
        """Flat strip between two points, seen from both sides."""
        run, rise = math.dist(a, b), zb - za
        l = math.hypot(run, rise)
        if run < .3 * l:                                     # upright: widen it sideways
            ux, uy = (1, 0)
            pts = [((a[0] - wide / 2, a[1]), za), ((a[0] + wide / 2, a[1]), za), ((b[0] + wide / 2, b[1]), zb), ((b[0] - wide / 2, b[1]), zb)]
            f.flat(pts, tile); f.flat(pts[::-1], tile)
            pts = [((a[0], a[1] - wide / 2), za), ((a[0], a[1] + wide / 2), za), ((b[0], b[1] + wide / 2), zb), ((b[0], b[1] - wide / 2), zb)]
        else:
            pts = [(a, za), (b, zb), (b, zb + wide * l / run), (a, za + wide * l / run)]
        f.flat(pts, tile); f.flat(pts[::-1], tile)

    PANELS = 13
    level = [foot + (top - 3 - foot) * i / PANELS for i in range(PANELS + 1)]
    for k in range(4):
        bar(corner(k, foot), foot, corner(k, level[-1]), level[-1], .2)
        for i, (z0, z1) in enumerate(zip(level, level[1:])):
            a, b = (k, k + 1) if (i + k) % 2 else (k + 1, k)
            bar(corner(a, z0), z0, corner(b, z1), z1, .09)
            bar(corner(k, z1), z1, corner(k + 1, z1), z1, .09)
    for k in range(3):                                       # whips on top, panel aerials below
        q = (x + (-.8, 0, .8)[k], y)
        bar(q, level[-1], q, top - (.9, 0, 1.6)[k], .07)
    for k in range(4):
        cx, cy = corner(k, level[-3])
        for z in (level[-3], level[-5] + .4):
            f.box(cx - .16, cy - .16, cx + .16, cy + .16, z, z + 1.9, "stucco_low", roof="stucco_low", collide=False)
    f.solid(rect(x - 1.8, y - 1.8, x + 1.8, y + 1.8), -1.2, 6)


def physics(m):
    """Buff brick with pale courses and a round glass lobby on the north-west: the owner's photo 54.

    Only the lobby is in a photo: windows elsewhere are a guess. The scan gives the roof levels, with a taller
    block behind the lobby.
    """
    f = Kit(m, "buff", "white", door="entry")
    lattice_tower(f, m, -12.6, 407.2, 49.9 - m.site.base)

    def brick(a, b, top, bands):
        """Pale brick foot, buff brick above, thin pale courses, white roof edge."""
        f.wall(a, b, BASE, 1.0, "stone", scale=3)
        f.wall(a, b, 1.0, top - .25, "buff", scale=3)
        for z in bands:
            f.band(a, b, z, z + .1, "stucco_low", out=.02)
        f.sheet(a, b, top - .25, top, "white")

    TOP, MID, HIGH = 4.7, 3.85, 6.6
    south = [(-35.7, 380.0), (-13.45, 379.95), (-13.45, 378.7), (3.65, 378.7), (3.7, 383.0), (23.3, 382.7), (22.8, 401.6),
             (17.7, 401.7), (4.85, 401.5), (-26.45, 401.4), (-26.45, 405.45), (-37.3, 405.4), (-34.4, 392.8)]
    north = [(4.85, 401.5), (17.7, 401.7), (17.7, 407.3), (23.35, 422.25), (-3.35, 431.5), (-9.2, 415.7), (5.04, 410.65)]
    for ring, skip in ((south, (7,)), (north, (0,))):
        for i, (a, b) in enumerate(edges(ring)):
            if i in skip:
                continue
            brick(a, b, TOP, (3.05,))
            if ring is south or i != 4:                       # no windows beside the lobby
                f.openings(a, b, 1.05, 2.75, "glass", 1.3, 4.6, frame="white")
        f.solid(ring, -1.2, TOP)
    f.slab(south, TOP, "stucco_low")
    f.slab(north, TOP, "stucco_low")
    f.block(rect(-12.6, 379.6, 3.4, 392.4), TOP, HIGH, "buff", roof="stucco_low", edge="white")
    # taller block behind the lobby
    w, e = (.347, .938), (.938, -.347)
    at = lambda s, t: (-9.2 + w[0] * s + e[0] * t, 415.7 + w[1] * s + e[1] * t)
    tall = [at(2.2, -.03), at(2.2, 10.5), at(14.0, 10.5), at(14.0, -.03)]
    for i, (p, q) in enumerate(edges(tall)):
        f.wall(p, q, TOP - .3, 5.75, "buff", scale=3)
        f.sheet(p, q, 5.75, 6.0, "white")
    f.band(tall[3], tall[0], 4.7, 4.8, "stucco_low", out=.02)
    f.slab(tall, 6.0, "stucco_low")
    # north lobby: glass bay under a round concrete hood on two columns
    c, out = (-8.45, 424.0), (-.937, .349)
    u = (-out[1], out[0])
    arc = lambda r, k=8: [(c[0] + r * (math.cos(t) * u[0] + math.sin(t) * out[0]),
                           c[1] + r * (math.cos(t) * u[1] + math.sin(t) * out[1])) for t in
                          (math.pi * i / k for i in range(k + 1))]
    hood, lip, bay, pad = arc(3.7, 10), arc(3.82, 10), arc(2.5, 6), arc(4.3, 10)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(hood)) < 0:
        hood, lip, bay, pad = hood[::-1], lip[::-1], bay[::-1], pad[::-1]
    for a, b in zip(hood, hood[1:]):
        f.sheet(a, b, 3.2, 4.0, "concrete")
    for a, b in zip(lip, lip[1:]):                            # thin metal edge standing out at the top
        f.sheet(a, b, 4.0, 4.22, "stucco_low")
    f.slab(lip, 4.22, "stucco_low")
    f.slab(lip, 4.0, "stucco_low", down=True)
    f.slab(hood, 3.2, "white", down=True)
    f.slab(pad, .04, "concrete")
    for a, b in zip(pad, pad[1:]):
        f.sheet(a, b, -.6, .04, "concrete")
    for a, b in zip(bay, bay[1:]):
        f.wall(a, b, BASE, .05, "concrete")
        f.glass(a, b, .05, 3.2, "glass", 2)
    a, b = (tuple(c[k] + 2.53 * out[k] + s * .95 * u[k] for k in range(2)) for s in (-1, 1))
    if (b[0] - a[0]) * out[1] - (b[1] - a[1]) * out[0] > 0:
        a, b = b, a
    f.sheet(a, b, .06, 2.35, "entry")
    f.solid(hood, 3.2, 4.2)
    f.solid(bay, -1.2, 3.2)
    for s in (-1, 1):
        p = tuple(c[k] + s * 2.6 * u[k] + 2.05 * out[k] for k in range(2))
        m.post(p, 3.2, .4, "concrete", sides=12)
        q = tuple(c[k] + s * 3.75 * u[k] + .12 * out[k] for k in range(2))
        m.beam(q, q, -.1, 3.6, .14, .14, "white")             # downpipe
    f.entries()


# ---------------------------------------------------------------------- recreation, alumni, activity
def rec_center_west(m):
    """Cream panels on split-face block; a glass bay on four round columns shelters the north door: photo 49.

    The photo looks west along the north side, so the name is on the bay's east end. The scan gives the roofs,
    the bay's outline and its top. The other three sides are in no photo and repeat the base and panels.
    """
    f = Kit(m, "lime_plain", "silver")
    TOP, STONE = 10.0, 3.0
    W, E, S, N = -498.6, -439.7, 448.0, 481.6
    x0, x1, y, z0, z1 = -465.45, -447.8, 486.3, 3.5, 7.9     # the glass bay
    ring = [(W, S), (E, S), (E, N), (W, N)]
    for i, (a, b) in enumerate(edges(ring)):
        length, u, n = side(a, b)
        near = i == 2
        f.wall(a, b, BASE, STONE, "lime", scale=2.6 if near else 4.6)
        f.sheet(a, b, STONE, TOP - .2, "lime_plain")
        g = lambda t, o=.03: along(a, u, n, t, o)
        f.sheet(g(0), g(length), STONE - .05, STONE + .03, "soffit")
        f.sheet(g(0, .02), g(length, .02), 6.3, 6.34, "soffit")
        count = round(length / 4.2)
        for k in range(1, count):
            t = length * k / count
            f.sheet(g(t - .02), g(t + .02), STONE, TOP - .2, "soffit")
        if i != 1:                                           # block piers at the ends
            for t in ((0, length) if i != 2 else (0,)):
                p = g(min(length - 1.3, max(0, t - .65)), .25), g(min(length, max(1.3, t + .65)), .25)
                f.wall(*p, BASE, TOP - .2, "lime", scale=2.6)
                q = tuple(tuple(v[k] - n[k] * .25 for k in range(2)) for v in p)
                f.sheet(p[1], q[1], BASE, TOP - .2, "lime")
                f.sheet(q[0], p[0], BASE, TOP - .2, "lime")
                f.flat([(p[0], TOP - .2), (p[1], TOP - .2), (q[1], TOP - .2), (q[0], TOP - .2)], "zinc")
    for a, b in (((W, S), (E, S)), ((W, N), (W, S)), ((-467, N), (W, N))):
        f.openings(a, b, 6.7, 8.7, "dusk", 3.6, 8.4, out=.05, frame="silver", rows=1 / 6)
    f.lid(ring, TOP, tile="zinc", drop=.4)
    f.solid(ring, -1.2, TOP)
    for r in (rect(-464, 454, -459.5, 465), rect(-448.5, 465.5, -443.5, 474)):
        f.block(r, TOP - .4, 11.8, "cladding")
    # the bay: metal floor band with the name, two rows of glass, and a roof that leans out past it
    bay = [(x0, N), (x1, N), (x1, y), (x0, y)]
    for a, b in list(edges(bay))[1:]:
        _, u, n = side(a, b)
        f.sheet(a, b, z0, z0 + .85, "silver")
        for low, high in ((z0 + .85, 6.1), (6.1, z1)):
            f.panes(a, b, low, high, "dusk", 3.1, rows=1 / 6)
        length = math.dist(a, b)
        for k in range(1, round(length / 1.55)):
            t = length * k / round(length / 1.55)
            f.sheet(along(a, u, n, t - .02, .02), along(a, u, n, t + .02, .02), z0, z0 + .85, "zinc")
    f.slab(bay, z0, "silver", down=True)
    eave = [(x0 - .7, N), (x1 + .7, N), (x1 + .7, y + 1.2), (x0 - .7, y + 1.2)]
    for (a, b), (c, d) in zip(list(edges(eave))[1:], list(edges(bay))[1:]):
        f.sheet(a, b, z1 + .25, z1 + .5, "silver")
        f.flat([(c, z1), (d, z1), (b, z1 + .25), (a, z1 + .25)], "white")
    f.slab(eave, z1 + .5, "roof")
    f.solid(bay, z0, z1 + .5)
    f.letters("REC CENTER WEST", (x1 + .03, (N + y) / 2 + .02), (1, 0), z0 + .2, .44, 4.1, "frame")
    for i in range(4):
        x = x0 + 1.0 + (x1 - x0 - 2.0) * i / 3
        f.block(rect(x - .45, y - 1.35, x + .45, y - .45), BASE, .16, "concrete", roof="concrete")
        m.post((x, y - .9), z0, .33, "lime_plain", sides=10)
    # glazed entrance standing forward of the wall, under the bay
    p0, p1, out = -461.3, -452.6, N + 1.1
    front = [(p1, N), (p1, out), (p0, out), (p0, N)]
    for i, (a, b) in enumerate(zip(front, front[1:])):
        f.panes(a, b, .05, 2.5, "dusk", 2.2, rows=2 / 6)
        f.panes(a, b, 2.5, z0, "dusk", 2.2, rows=1 / 6)
        f.sheet(*(along(a, *side(a, b)[1:], t, .04) for t in (0, math.dist(a, b))), 2.42, 2.56, "silver")
    for x in (p0, p1):
        f.block(rect(x - .16, out - .16, x + .16, out + .16), 0, z0, "silver")
    f.solid(ccw(front), -.2, z0)
    # louvre, service door and lamps between the bay and the east corner
    lx0, lx1 = -443.6, -441.9
    f.sheet((lx1, N + .03), (lx0, N + .03), .35, 2.7, "frame")
    for k in range(9):
        z = .42 + k * .25
        f.flat([(((lx1), N + .16), z), ((lx0, N + .16), z), ((lx0, N + .05), z + .2), ((lx1, N + .05), z + .2)], "silver")
    f.sheet((-444.6, N + .03), (-445.7, N + .03), .05, 2.3, "white")
    f.sheet((-444.65, N + .05), (-445.65, N + .05), .05, 2.24, "lime_plain")
    for x in (-444.3, -447.3):
        f.block(rect(x - .22, N, x + .22, N + .3), 2.55, 2.85, "frame", roof="frame")
    f.pave(x0, N, x1, y, "concrete", step=3.0, lift=.1)
    f.entries()


def alumni_center(m):
    """A tall glass hall under one thin bronze-edged roof that runs far out over slim white posts: photo 14.

    The photo is taken from the south-east drive: glass hall in the middle, timber doorway at its corner, the
    stone wall with the name and a woven metal screen on the right, and the low metal-clad wing on the far left.
    The scan gives 8.7 m for the big roof and 10.1 m for the hall that rises through it. North and west are in
    no photo and repeat the same materials.
    """
    f = Kit(m, "lime", "white")
    ROOF, UNDER, HALL = 8.8, 8.2, 10.2
    plate = [(319.2, .15), (335.3, .0), (335.5, 17.2), (390.8, 16.5), (391.1, 35.3), (377.7, 35.5), (377.8, 49.65),
             (375.4, 49.7), (375.4, 54.4), (323.5, 55.1), (323.2, 32.2), (315.95, 32.2), (315.75, 18.05), (319.45, 18.0)]
    f.plate(plate, UNDER, ROOF, "bronze", top="roof", under="white")
    for x in range(338, 391, 6):                             # joints of the ceiling panels
        f.flat([((x, 25.4), UNDER - .02), ((x + .07, 25.4), UNDER - .02), ((x + .07, 16.9), UNDER - .02),
                ((x, 16.9), UNDER - .02)], "zinc")
    for y in (19.6, 22.4):
        f.flat([((335.6, y + .07), UNDER - .02), ((390.7, y + .07), UNDER - .02), ((390.7, y), UNDER - .02),
                ((335.6, y), UNDER - .02)], "zinc")
    for y in (26, 30, 34):
        f.flat([((377.2, y + .07), UNDER - .02), ((390.9, y + .07), UNDER - .02), ((390.9, y), UNDER - .02),
                ((377.2, y), UNDER - .02)], "zinc")
    hall = [(327.5, 24.0), (373.2, 24.0), (373.2, 51.0), (327.5, 51.0)]
    for a, b in edges(hall):
        f.panes(a, b, ROOF, HALL - .35, "dusk", 3.4, rows=1 / 6)
        f.sheet(a, b, HALL - .35, HALL, "bronze")
    f.slab(hall, HALL, "roof")
    f.solid(hall, ROOF, HALL)
    body = [(321.85, 4.9), (333.0, 4.9), (333.0, 24.1), (361.2, 24.1), (361.2, 25.5), (372.7, 25.5), (372.7, 30.0),
            (377.0, 30.0), (377.0, 49.0), (374.7, 49.0), (374.7, 53.6), (324.2, 53.6), (324.2, 31.5), (321.85, 31.5)]
    for i, (a, b) in enumerate(edges(body)):
        length, u, n = side(a, b)
        at = lambda t, o=0: along(a, u, n, t, o)
        f.sheet(a, b, BASE, .05, "concrete")
        if i in (0, 1, 12, 13):                              # low wing: metal panels over a dark band of glass
            f.panes(a, b, .05, 3.3, "dusk", 3.4, rows=3 / 6)
            f.wall(at(0, .12), at(length, .12), 3.3, UNDER, "cladding", scale=4.6)
            f.flat([(at(0), 3.3), (at(length), 3.3), (at(length, .12), 3.3), (at(0, .12), 3.3)], "frame")
        elif i in (6, 7, 8, 9):                              # stone walls, the last part metal above
            f.wall(a, b, .05, UNDER if i == 7 else 3.3, "lime", scale=4.2)
            if i != 7:
                f.wall(a, b, 3.3, UNDER, "cladding", scale=4.6)
        elif i in (4, 5):                                    # timber doorway under the glass
            s, e = (6.4, length) if i == 4 else (0, length)
            if s:
                f.glass(a, at(s), .05, UNDER, "dusk", 3.3)
            f.panes(at(s), at(e), 3.1, UNDER, "dusk", 3.0, rows=4 / 6)
            f.sheet(at(s, .3), at(e + (.3 if i == 4 else 0), .3), 0, 3.1, "timber")
            f.flat([(at(s, .3), 3.1), (at(e + .3, .3), 3.1), (at(e + .3), 3.1), (at(s), 3.1)], "bronze")
            if s:
                f.sheet(at(s), at(s, .3), 0, 3.1, "timber")
            else:
                f.sheet(at(e, .3), at(e), 0, 3.1, "timber")
                f.sheet(at(-.3, .3), at(0, .3), 0, 3.1, "timber")
            for k in range(1, 5 if s else 4):                # joints of the timber boards
                t = s + (e - s) * k / (5 if s else 4)
                f.sheet(at(t - .02, .32), at(t + .02, .32), 0, 3.1, "bronze")
        else:
            f.glass(a, b, .05, UNDER, "dusk", 3.4)
    f.solid(body, -1.2, UNDER)
    # woven metal screen that wraps the corner above the name
    a, b, c = (372.7, 29.85), (377.15, 29.85), (377.15, 36.0)
    for p, q in ((a, b), (b, c)):
        length, u, n = side(p, q)
        f.sheet(p, q, 3.4, UNDER, "frame")
        for k in range(12):
            z = 3.45 + k * .4
            f.sheet(along(p, u, n, 0, .05), along(p, u, n, length, .05), z, z + .2, "screen")
        for k in range(round(length / .55) + 1):
            t = min(length - .04, max(.04, k * .55))
            f.sheet(along(p, u, n, t - .04, .08), along(p, u, n, t + .04, .08), 3.4, UNDER, "bronze")
        f.flat([(along(p, u, n, 0, -.15), 3.4), (along(p, u, n, length, -.15), 3.4), (q, 3.4), (p, 3.4)], "frame")
    f.sheet(c, (377.0, 36.0), 3.4, UNDER, "bronze")
    f.letters("DAVIDSON-GUNDY", (374.95, 29.97), (0, -1), 2.05, .27, 3.4, "bronze")
    f.letters("ALUMNI CENTER", (374.7, 29.97), (0, -1), 1.62, .27, 2.9, "bronze")
    bed = rect(378.2, 32.6, 385.5, 34.6)                     # low planter wall by the drive
    f.block(bed, BASE, .62, "concrete", roof="concrete")
    f.slab(rect(378.4, 32.8, 385.3, 34.4), .64, "hedge")
    f.solid(bed, -1.2, .62)
    for p in ((320.2, 1.2), (324.3, 1.1), (334.4, .9), (334.6, 9.0), (341.5, 18.2), (352, 18.1), (362.5, 17.9),
              (373, 17.8), (383.5, 17.7), (389.8, 17.5), (389.9, 26), (390, 34.2), (380.5, 34.9)):
        m.post(p, UNDER, .15, "white", sides=7)
    f.entries(out=.34)


def activity_bookstore(m):
    """Dark panelled blocks with pale stone corners, a tall glass hall through the middle, and a round glass tower.

    Architect's photos of about 2011 (larryspeck.com, compared by eye), confirmed by the owner on 2026-12-26: south
    wall, south-east wing, tower, west entrance and courtyard. Heights: scan. The north wall is in no photo. The glass
    is dark by the owner's rule; there is no lettering.
    """
    f = Kit(m, "panel", "zinc")
    LOW, WING, SPINE, TOP = 6.5, 5.9, 9.8, 10.8
    glass = lambda a, b, z0, z1, bay=2.1, rails=(): night_glass(f, a, b, z0, z1, "pane", bay, "white", rails)

    def clad(a, b, top, windows=(), piers=(), base=BASE, gray="panel"):
        """Gray panels (a tone for each side, so all look gray in the low sun) with fine joints; windows (t0, t1, z0, z1) and stone corners (t0, t1), measured from a."""
        length, u, n = side(a, b)
        at = lambda t, d=0.0: along(a, u, n, t, d)
        f.wall(a, b, base, top - .2, gray)
        clear = lambda t, z: all(not (s - .05 < t < e + .05 and lo - .05 < z < hi + .05) for s, e, lo, hi in windows)
        rows = [k * .82 for k in range(1, 9) if k * .82 < top - .3]
        for z in rows:                                        # joints stop at the windows
            cuts = sorted((s, e) for s, e, lo, hi in windows if lo - .05 < z < hi + .05)
            t = 0.0
            for s, e in cuts + [(length, length)]:
                if s - t > .3:
                    f.sheet(at(t, .015), at(s, .015), z - .018, z + .018, "bronze")
                t = max(t, e)
        count = max(1, round(length / 2.6))
        for i in range(1, count):
            t = length * i / count
            if clear(t, 2.8):
                f.sheet(at(t - .018, .015), at(t + .018, .015), 0, top - .2, "bronze")
            else:
                z = max(hi for s, e, lo, hi in windows if s - .05 < t < e + .05)
                f.sheet(at(t - .018, .015), at(t + .018, .015), z, top - .2, "bronze")
        for s, e, z0, z1 in windows:
            p, q = at(s, .03), at(e, .03)
            glass(p, q, z0, z1, 2.2, (z0 + .04, z1 - .04) + (((z0 + z1) / 2,) if z1 - z0 < 1.5 else (z1 - 1.0,)))
        for s, e in piers:                                    # lapped pale stone, a little proud of the panels
            p, q = at(s, .1), at(e, .1)
            f.wall(p, q, base, top, "stucco")
            f.sheet(q, at(e), 0, top, "stucco")
            f.sheet(at(s), p, 0, top, "stucco")
            for k in range(1, 11):
                f.band(p, q, top * k / 11 - .03, top * k / 11, "joint", .015)

    # south block: shop windows on the south, a long strip on the west, screened units on its roof
    A, B, C, D = (28.95, -164.2), (66.9, -164.9), (67.15, -129.6), (29.2, -129.5)
    S = (67.1, -146.45)
    clad(A, B, LOW, ((14.2, 31.0, 2.4, 3.5), (31.0, 34.2, .8, 3.5)), ((0, 2.3), (35.6, 37.95)), gray="joint")
    _, u, n = side(A, B)
    p, q = along(A, u, n, 2.5, .03), along(A, u, n, 5.3, .03)
    f.sheet(p, q, 0, 4.9, "zinc")                            # tall roller door
    clad(B, S, LOW, ((4.0, 15.5, .6, 3.5),), ((0, 2.3),))
    clad(D, A, LOW, ((5.0, 27.0, 2.2, 3.4),), ((32.4, 34.7),), gray="steel")   # cooler, for the sunny side
    south = [A, B, C, D]
    f.lid(south, LOW, tile="zinc")
    f.solid(south, -1.2, LOW)
    f.block(rect(36.2, -157.5, 46.5, -139), LOW - .3, 10.0, "seam", roof="zinc", edge="zinc")
    # north block; its east wall is glass, under the courtyard canopy
    A, B, C, D = (29.35, -118.9), (66.95, -118.9), (67.15, -102.5), (29.5, -102.0)
    clad(B, C, LOW, ((.3, 14.6, .05, 4.9),))
    clad(C, D, LOW)
    clad(D, A, LOW, ((2.0, 14.0, 2.2, 3.4),), gray="steel")
    f.lid([A, B, C, D], LOW, tile="zinc")
    f.solid([A, B, C, D], -1.2, LOW)
    # south-east wing
    A, B, C, D = (67.1, -146.45), (85.4, -146.7), (85.5, -129.6), (67.15, -129.6)
    clad(A, B, WING, ((2.5, 15.2, .3, 3.0),), ((15.9, 18.3),), gray="joint")
    clad(B, C, WING, ((2.6, 16.8, .05, 3.0),), ((0, 2.4),))
    f.lid([A, B, C, D], WING, tile="zinc")
    f.solid([A, B, C, D], -1.2, WING)

    # tall glass hall, from the west entrance to the tower
    X0, X1, Y0, Y1 = 24.75, 87.2, -129.5, -118.9
    HEAD = SPINE - .35
    glass((29.2, Y0), (67.15, Y0), LOW - .3, HEAD, 3.2)
    glass((67.15, Y0), (X1, Y0), WING - .3, HEAD, 3.2)
    glass((85.5, Y0), (X1, Y0), .05, WING - .3, 1.7)
    glass((X1, -121.0), (67, -121.0), .05, HEAD, 3.0, (2.6, 5.2, 7.4))
    glass((67, Y1), (29.35, Y1), LOW - .3, HEAD, 3.2)
    glass((X0, Y1), (X0, Y0), .05, HEAD, 1.6)
    glass((X0, Y0), (29.2, Y0), .05, HEAD, 2.2)
    glass((29.35, Y1), (X0, Y1), .05, HEAD, 2.2)
    for a, b in (((X1, -121.0), (67, -121.0)), ((X0, Y1), (X0, Y0)), ((X0, Y0), (29.2, Y0)), ((29.35, Y1), (X0, Y1)),
                 ((85.5, Y0), (X1, Y0))):
        f.wall(a, b, BASE, .05, "stucco")
    f.wall((67, -121.0), (67, Y1), BASE, HEAD, "white")
    spine = [(X0, Y0), (67.15, Y0), (X1, Y0), (X1, -121.0), (67, -121.0), (67, Y1), (X0, Y1)]
    for a, b in edges(spine):
        f.sheet(a, b, HEAD, SPINE, "white")
    f.slab(spine, SPINE, "roof")
    f.solid(spine, -1.2, SPINE)

    def louvres(inner, outer, z, both=False):
        """Sunshade: three level blades with gaps between them, following two matching lines round the glass."""
        for k in range(len(inner) - 1):
            mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            for t0, t1 in ((.22, .4), (.52, .7), (.82, 1.0)):
                a0, a1 = mix(inner[k], outer[k], t0), mix(inner[k], outer[k], t1)
                b0, b1 = mix(inner[k + 1], outer[k + 1], t0), mix(inner[k + 1], outer[k + 1], t1)
                f.flat([(a0, z), (b0, z), (b1, z), (a1, z)], "white")
                if both:
                    f.flat([(a1, z + .02), (b1, z + .02), (b0, z + .02), (a0, z + .02)], "white")
            f.sheet(outer[k], outer[k + 1], z - .07, z + .07, "white")
            if both:
                f.sheet(outer[k + 1], outer[k], z - .07, z + .07, "white")

    R = 1.15                                                  # west end: six tiers that wrap round three sides
    inner = [(29.2, Y1), (X0, Y1), (X0, Y0), (29.0, Y0)]
    outer = [(29.2, Y1 + R), (X0 - R, Y1 + R), (X0 - R, Y0 - R), (29.0, Y0 - R)]
    for k in range(6):
        louvres(inner, outer, 3.0 + 1.36 * k, both=k == 0)
    for a, b in (((66.9, Y1), (29.2, Y1)), ((29.0, Y0), (86.4, Y0))):
        _, u, n = side(a, b)
        louvres([a, b], [along(a, u, n, 0, R), along(b, u, n, 0, R)], 9.8)

    # round tower with seven rings
    c, R = (92.35, -124.65), 6.3
    around = lambda r, k: [(c[0] + r * math.cos(math.tau * i / k), c[1] + r * math.sin(math.tau * i / k)) for i in range(k)]
    drum = around(R, 16)
    for a, b in edges(drum):
        f.wall(a, b, BASE, .05, "stucco")
        glass(a, b, .05, TOP - .5, 2.4)
        f.sheet(a, b, TOP - .5, TOP, "white")
    f.slab(drum, TOP, "roof")
    f.solid(drum, -1.2, TOP)
    turn = range(-8, 9)                                       # the side toward the hall stays open
    arc = lambda r: [(c[0] + r * math.cos(math.radians(16.9 * i)), c[1] + r * math.sin(math.radians(16.9 * i))) for i in turn]
    near, far = arc(R + .1), arc(R + 1.5)
    for k in range(7):
        louvres(near, far, 3.0 + 1.3 * k, both=k == 0)
    for i in range(1, 16, 2):
        p = far[i]
        m.beam(p, p, 2.95, TOP, .06, .06, "white")
    gates = [tuple(c_["point"]) for c_ in m.recipe.get("access", [])]
    inside = lambda q: 67 < q[0] < 86 and -147 < q[1] < -129.2
    for i in range(20):                                       # white columns under the rings (owner's photo 73)
        t = math.radians(-128 + 256 * i / 19)
        q = (c[0] + (R + .95) * math.cos(t), c[1] + (R + .95) * math.sin(t))
        if inside(q) or min(math.dist(q, g) for g in gates) < 1.75:
            continue
        m.post(q, 3.0, .1, "white", sides=6)
        if i in (4, 8, 13, 16):                               # stone blocks to sit on, just inside them
            s = (c[0] + (R + .45) * math.cos(t + .11), c[1] + (R + .45) * math.sin(t + .11))
            f.box(s[0] - .32, s[1] - .32, s[0] + .32, s[1] + .32, -.3, m.ground(s) + .5, "stucco", roof="stucco", collide=False)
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
        f.wall(a, b, BASE, BASE_TOP, "stucco")
        _, u, n = side(a, b)                                  # open joints between the concrete panels
        count = round(math.dist(a, b) / 5.2)
        for i in range(1, count):
            t = math.dist(a, b) * i / count
            f.sheet(along(a, u, n, t - .025, .015), along(a, u, n, t + .025, .015), BASE, BASE_TOP, "soffit")
        f.sheet(along(a, u, n, 0, .015), along(b, u, n, 0, .015), 3.3, 3.35, "soffit")
    # the corner pier stands proud between the two screens
    f.block(rect(X1 - .2, S - .7, X1 + .7, S + .2), BASE_TOP, 15.0, "stucco", roof="stucco")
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
    "waterview_science": waterview_science, "synergy_park_north": white_bands("3000", front=2),
    "synergy_park_north_2": white_bands(), "north_lab": north_lab, "modular_lab": modular_lab,
    "facilities": facilities, "physics": physics, "rec_center_west": rec_center_west,
    "alumni_center": alumni_center, "activity_bookstore": activity_bookstore, "utility_plant": utility_plant,
    "safety_grounds": safety_grounds, "service_building": gabled(4.05, 4.6, bays=6),
    "surplus": gabled(6.2, 7.8, bays=5), "pole_barn": gabled(4.6, 5.8, bays=7), "events": gabled(5.0, 6.4, bays=2),
    "shop": gabled(5.0, 6.5, wall="shade", roof="metal", bays=6), "fm_storage": gabled(4.0, 5.1, bays=3),
    "housing_storage": housing_storage,
    "north_office": plain_block(4.25, "panel", ((1.0, 2.5),)),
    "physics_annex": physics_annex,
}

"""Residence halls and service buildings modelled individually, third batch.

See campus_forms.py for the method. Walls here are laid out in storey-high bays whose windows are
painted into the texture at real size, so a long residential wing costs two triangles per bay.
"""
import math

from atlas_buildings import along, side, signed_area
from campus_forms import BASE, Forms, lerp, rect


def edges(ring):
    return list(zip(ring, ring[1:] + ring[:1]))


def ccw(ring):
    return ring if signed_area(ring) > 0 else ring[::-1]


def clean(ring):
    """Drop repeated and collinear vertices, and close up shallow jogs of a few centimetres."""
    ring = [p for p, q in zip(ring, ring[1:] + ring[:1]) if math.dist(p, q) > .12]
    out = []
    for i, q in enumerate(ring):
        p, r = ring[i - 1], ring[(i + 1) % len(ring)]
        area = abs(signed_area([p, q, r]))
        if area > .12 * math.dist(p, r):
            out.append(q)
    return out


def clip(ring, axis, limit):
    """Keep the part of a ring where coordinate `axis` is at most `limit`."""
    out = []
    for a, b in edges(ring):
        if a[axis] <= limit:
            out.append(a)
        if (a[axis] <= limit) != (b[axis] <= limit):
            out.append(lerp(a, b, (limit - a[axis]) / (b[axis] - a[axis])))
    return out


def offset(ring, out):
    """Ring moved outwards by `out` with mitred corners."""
    points = []
    for i, p in enumerate(ring):
        _, u, n = side(ring[i - 1], p)
        _, v, k = side(p, ring[(i + 1) % len(ring)])
        share = max(.35, 1 + n[0] * k[0] + n[1] * k[1])
        points.append(tuple(p[j] + out * (n[j] + k[j]) / share for j in range(2)))
    return points


def roof_edge(f, ring, out, z0, z1, face, top):
    """Thin projecting roof edge that turns every corner without gaps."""
    outer = offset(ring, out)
    for (a, b), (c, d) in zip(edges(ring), edges(outer)):
        f.flat([(a, z0), (b, z0), (d, z0), (c, z0)], "soffit")
        f.flat([(c, z0), (d, z0), (d, z1), (c, z1)], face)
        f.flat([(c, z1), (d, z1), (b, z1), (a, z1)], top)


def storeys(f, a, b, rows, module, small=2.4):
    """Rows of window bays: rows = (z0, z1, bay tile or tiles, plain tile)."""
    length, u, n = side(a, b)
    count = max(1, round(length / module))
    for z0, z1, bay, plain in rows:
        if length < small or not bay:
            f.wall(a, b, z0, z1, plain)
            continue
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            tile = bay if isinstance(bay, str) else bay[i % len(bay)]
            f.flat([(p, z0), (q, z0), (q, z1), (p, z1)], tile)


# ---------------------------------------------------------------------- University Commons halls
class Turned:
    """Places one hall design in any of the four directions the halls face.

    Design axes: the entrance drum is at the origin and faces (-1, -1); one wing runs along +u and
    the other along +v. `swap` mirrors the design, which gives the second wing from the first.
    """

    def __init__(self, centre, su, sv, swap=False):
        self.centre, self.su, self.sv, self.swap = centre, su, sv, swap
        self.flip = (su * sv < 0) != swap

    def __call__(self, u, v):
        if self.swap:
            u, v = v, u
        return self.centre[0] + self.su * u, self.centre[1] + self.sv * v

    def back(self, p):
        u, v = (p[0] - self.centre[0]) * self.su, (p[1] - self.centre[1]) * self.sv
        return (v, u) if self.swap else (u, v)

    def ring(self, points):
        return ccw([self(*p) for p in points])

    def edge(self, a, b):
        """Design-space edge with its outside on the right, returned the same way round on the map."""
        a, b = self(*a), self(*b)
        return (b, a) if self.flip else (a, b)

    def face(self, f, points, tile, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """Quad given as ((u, v), height), seen anticlockwise from its front in design space."""
        points = [(self(*p), z) for p, z in points]
        if self.flip:
            points, uv = [points[i] for i in (1, 0, 3, 2)], uv
        f.m.quad(tile, points, uv)


EAVE, RIDGE = 14.15, 17.2
HALL_ROWS = [(BASE, 0, None, "stone"), (0, 3.65, "stone_win", "stone"), (3.65, 7.15, "brick_win", "umber"),
             (7.15, 10.65, "stucco_win", "stucco"), (10.65, EAVE, "stucco_win", "stucco")]


# Open roof decks cut into the courtyard slopes, two on each wing, measured on the 2018 laser scan; photo
# rh1-2009 shows their look. Each is (start, finish, metres below the ridge where the deck begins,
# (rooftop unit: start, finish, near, far, top)). The first list lies on the arm beside the drum.
DECK, RAIL = 14.65, 16.5
DECKS = {
    "SIRIUS HALL": (([(33.7, 48.8, 2.2, (38.3, 45.0, 2.6, 5.0, 17.3))], [(14.5, 29.5, 2.9, (17.5, 24.8, 3.6, 6.2, 17.3))]),
                    ([(34.5, 49.0, 2.9, (38.7, 46.3, 3.3, 5.9, 17.3))], [(12.0, 27.5, 2.9, (16.2, 23.3, 3.3, 5.9, 17.3))])),
    "HELIX HALL": (([(43.0, 54.0, 1.9, (47.6, 50.6, 2.9, 4.6, 16.2))], [(15.0, 26.3, 1.9, (18.5, 21.2, 2.9, 5.0, 16.2))]),
                   ([(41.0, 51.7, 2.8, (45.0, 50.0, 3.7, 5.4, 16.1))], [(19.0, 29.7, 2.8, (20.0, 25.3, 3.7, 5.4, 16.1))])),
    "VEGA HALL": (([(43.0, 54.3, 2.1, (48.0, 52.2, 3.0, 5.0, 16.1))], [(15.8, 26.3, 2.1, (17.0, 22.3, 3.0, 5.0, 16.1))]),
                  ([(41.0, 52.2, 2.8, (46.0, 49.7, 3.8, 5.5, 16.1))], [(19.0, 30.4, 2.8, (20.0, 25.5, 3.7, 5.4, 16.1))])),
    "CAPELLA HALL": (([(38.0, 53.8, 2.8, (46.7, 49.7, 3.4, 5.1, 16.1))], [(14.0, 29.3, 3.6, (16.0, 20.3, 5.1, 6.7, 16.1))]),
                     ([(39.0, 55.3, 2.0, (48.0, 51.7, 3.0, 4.7, 16.1))], [(14.0, 30.2, 2.8, (15.4, 21.3, 3.6, 5.3, 16.1))])),
}


def wing(f, t, run, end, low, decks, rail):
    """An L-shaped residential wing: walls on the mapped outline, pitched roof with its real ridge."""
    ring = clean(clip(run, 1, end))
    vo, uo = min(p[1] for p in ring), max(p[0] for p in ring)
    start = 24.0
    inner = [p for p in ring if p[0] < 50 and p[1] > 0]
    vi = max(p[1] for p in inner)
    ui = min(p[0] for p in ring if p[1] > end - 14)
    on_map = [t(*p) for p in ring]
    on_map = on_map if signed_area(on_map) > 0 else on_map[::-1]
    for a, b in edges(on_map):
        if all(abs(t.back(p)[0] - start) < .1 for p in (a, b)):
            continue  # buried in the stair tower
        storeys(f, a, b, HALL_ROWS, 3.7)
    f.solid(on_map, BASE + .4, EAVE)

    # Roof. Each slope is cut back over the narrow recesses that divide the elevations.
    over = .75
    vc, uc = (vo + vi) / 2, (uo + ui) / 2
    half_a, half_b = (vi - vo) / 2 + over, (uo - ui) / 2 + over

    def recesses(axis, line, lo, hi):
        """Spans of the outline set well back from the wall line at coordinate `line`."""
        found = []
        for a, b in edges(ring):
            if abs(a[axis] - b[axis]) < .4 and 1.2 < abs(a[1 - axis] - b[1 - axis]) < 3.2:
                depth = abs((a[axis] + b[axis]) / 2 - line)
                s, e = sorted((a[1 - axis], b[1 - axis]))
                # Steps in the outline at the outer corner are part of the corner, not recesses.
                corner_lo, corner_hi = (12, 2) if axis == 0 else (2, 12)
                if 3 < depth < 6.2 and s > lo + corner_lo and e < hi - corner_hi:
                    found.append((s, e, depth + .3))
        return sorted(found)

    def deck(place, half, out, s, e, d0, unit):
        """Sunken flat roof behind a low wall, with its rooftop unit."""
        turn = lambda q, front=True: q if (out > 0) == front else [q[i] for i in (1, 0, 3, 2)]
        z, wall = RIDGE - (RIDGE - EAVE) * d0 / half, half - over
        t.face(f, turn([(place(s, d0), DECK), (place(e, d0), DECK), (place(e, d0), z), (place(s, d0), z)]), "stucco")
        t.face(f, turn([(place(s, wall), DECK), (place(e, wall), DECK), (place(e, d0), DECK), (place(s, d0), DECK)]), "roof")
        thick = .25
        n = max(1, round((e - s) / 8))
        for i in range(n):
            a, b = (s + (e - s) * k / n for k in (i, i + 1))
            t.face(f, turn([(place(a, wall), EAVE), (place(b, wall), EAVE), (place(b, wall), rail), (place(a, wall), rail)]), "stucco")
        t.face(f, turn([(place(s, wall), rail), (place(e, wall), rail), (place(e, wall - thick), rail), (place(s, wall - thick), rail)]), "white")
        t.face(f, turn([(place(s, wall - thick), DECK), (place(e, wall - thick), DECK), (place(e, wall - thick), rail),
                        (place(s, wall - thick), rail)], False), "stucco")
        # Side walls stop where the roof slope rises above them.
        near = max(d0, half * (RIDGE - rail) / (RIDGE - EAVE))
        for x, inward in ((s, thick), (e, -thick)):
            first = inward > 0
            t.face(f, turn([(place(x, near), EAVE), (place(x, wall), EAVE), (place(x, wall), rail), (place(x, near), rail)], first), "stucco")
            y = x + inward
            t.face(f, turn([(place(y, d0), DECK), (place(y, wall), DECK), (place(y, wall), rail), (place(y, d0), rail)], not first), "stucco")
            t.face(f, turn([(place(x, wall), rail), (place(y, wall), rail), (place(y, near), rail), (place(x, near), rail)], first), "white")
        u0, u1, v0, v1, top = unit
        f.prism(ccw([t(*place(*p)) for p in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]), DECK, top, "silver", roof="white", collide=False)

    def slope(place, half, out, eave, ridge, cuts, decks=()):
        """place(s, d) gives a design point at station s, d metres from the ridge towards the eave."""
        (e0, e1), (r0, r1) = eave, ridge
        marks = {e0, e1}
        for s, e, _ in cuts:
            marks |= {s, e}
        for s, e, *_ in decks:
            marks |= {s, e}
        marks = sorted(marks)
        pieces = []
        for s, e in zip(marks, marks[1:]):
            n = max(1, round((e - s) / 9))
            pieces += [(s + (e - s) * i / n, s + (e - s) * (i + 1) / n) for i in range(n)]
        at_ridge = lambda s: r0 if s == e0 else r1 if s == e1 else min(max(s, min(r0, r1)), max(r0, r1))
        for s, e in pieces:
            cut = next((d for x, y, d in cuts if x <= s and e <= y), 0)
            d = next((d0 for x, y, d0, _ in decks if x <= s and e <= y), half - cut)
            z = RIDGE - (RIDGE - EAVE) * d / half
            corners = [(place(s, d), z), (place(e, d), z), (place(at_ridge(e), 0), RIDGE), (place(at_ridge(s), 0), RIDGE)]
            if out < 0:
                corners = [corners[i] for i in (1, 0, 3, 2)]
            if (e - s) > .05:
                t.face(f, corners, "shingle",
                       ((0, 0), (min(1, (e - s) / 9), 0), (min(1, (e - s) / 9), 1), (0, 1)))
            if d < half - cut:
                continue
            if cut:  # the wall at the back of the recess rises to meet the slope
                fill = [(place(s, d), EAVE - .05), (place(e, d), EAVE - .05), (place(e, d), z), (place(s, d), z)]
                t.face(f, fill if out > 0 else [fill[i] for i in (1, 0, 3, 2)], "stucco")
                for x, far in ((s, 1), (e, -1)):
                    w = [(place(x, half - over), EAVE), (place(x, d), EAVE), (place(x, d), z), (place(x, half - over), EAVE + .3)]
                    t.face(f, w if (far > 0) != (out > 0) else [w[i] for i in (1, 0, 3, 2)], "stucco")
            if not cut:  # white fascia and the soffit behind it
                p, q = place(s, d), place(e, d)
                pi, qi = place(s, d - over), place(e, d - over)
                fascia = [(p, z - .3), (q, z - .3), (q, z), (p, z)]
                soffit = [(pi, z - .3), (qi, z - .3), (q, z - .3), (p, z - .3)]
                if out < 0:
                    fascia, soffit = ([x[i] for i in (1, 0, 3, 2)] for x in (fascia, soffit))
                t.face(f, fascia, "white")
                t.face(f, soffit, "soffit")
        for one in decks:
            deck(place, half, out, *one)

    slope(lambda s, d: (s, vc - d), half_a, 1, (start, uo + over), (start, uc), recesses(1, vo, start, uo))
    slope(lambda s, d: (s, vc + d), half_a, -1, (start, ui - over), (start, uc), recesses(1, vi, start, ui),
          decks[0])
    slope(lambda s, d: (uc + d, s), half_b, 1, (vo - over, end), (vc, end), recesses(0, uo, vo, end))
    slope(lambda s, d: (uc - d, s), half_b, -1, (vi + over, end), (vc, end), recesses(0, ui, vi, end),
          decks[1])
    # Gable over the end wall, the stair tower beside it and the low entrance block.
    t.face(f, [((uo, end), EAVE), ((ui, end), EAVE), ((uc + .01, end), RIDGE - .1), ((uc + .01, end), RIDGE - .1)],
           "stucco")
    tower = t.ring(rect(uo - 8.6, end - 5, uo - 3.2, end + .6))
    f.prism(tower, 0, 18, "stucco", collide=False)
    f.solid(tower, 0, 18)
    ring = t.ring(rect(*low))
    for a, b in edges(ring):
        storeys(f, a, b, [(BASE, 0, None, "stone"), (0, 3.65, "stone_win", "stone"), (3.65, 4.5, None, "stone")], 3.7)
    f.coping(ring, 4.38, .14, "white")
    f.slab(ring, 4.4, "roof")
    f.solid(ring, BASE + .4, 4.5)


def drum(f, t, name, radius, runs):
    """Entrance drum: open limestone colonnade, glass behind it, metal upper drum and corner lantern."""
    FRONT = 225.0
    at = lambda r, deg: (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
    r0, r1, glass = radius, radius - .95, radius - 2.0
    bays_, span = 7, 150.0
    angles = [FRONT - span / 2 + span * i / (2 * bays_) for i in range(2 * bays_ + 1)]
    arcs = list(zip(angles, angles[1:]))

    def band(z0, z1, tile, cap="white"):
        for p, q in arcs:
            a, b, c, d = at(r0, p), at(r0, q), at(r1, p), at(r1, q)
            uv = ((0, 0), (.55, 0), (.55, min(1, (z1 - z0) / 4)), (0, min(1, (z1 - z0) / 4)))
            t.face(f, [(a, z0), (b, z0), (b, z1), (a, z1)], tile, uv)
            t.face(f, [(c, z0), (d, z0), (b, z0), (a, z0)], "soffit")
            t.face(f, [(a, z1), (b, z1), (d, z1), (c, z1)], cap)
            t.face(f, [(d, z0), (c, z0), (c, z1), (d, z1)], tile, uv)

    band(3.35, 4.35, "stone")
    band(6.9, 8.05, "stone")
    for i in range(0, 2 * bays_ + 1, 2):
        half = math.degrees(.5 / radius)
        w = angles[i]
        out = [at(r0 + .06, w - half), at(r0 + .06, w + half), at(r1 - .1, w + half), at(r1 - .1, w - half)]
        for a, b in edges(out):
            for z0, z1 in ((BASE, 3.35), (4.35, 6.9)):
                f.wall(*t.edge(a, b), z0, z1, "stone")
        f.solid(t.ring(out), BASE + .4, 6.9)
    for p, q in arcs:
        a, b = t.edge(at(glass, p), at(glass, q))
        f.glass(a, b, .06, 3.2, "storefront", 9)
        f.wall(a, b, 3.2, 4.3, "silver")
        f.glass(a, b, 4.3, 6.9, "curtain", 9)
        f.wall(a, b, 6.9, 7.9, "silver")
        # Flat roof between the colonnade and the upper drum, and the paved walk below it.
        i, j = at(7.6, p), at(7.6, q)
        t.face(f, [(at(r1, p), 7.75), (at(r1, q), 7.75), (j, 7.75), (i, 7.75)], "roof")
        ground = lambda x: (x, max(.03, f.m.ground(t(*x)) + .09))
        t.face(f, [ground(at(r0 + .2, p)), ground(at(r0 + .2, q)), ground(at(glass, q)), ground(at(glass, p))], "paving")
    core = [at(glass, a) for a in angles]
    f.solid(t.ring(core + [(5, 5)]), BASE + .4, 7.9)

    # Upper drum.
    R = 8.3
    ring = [120 + 210 * i / 14 for i in range(15)]
    for p, q in zip(ring, ring[1:]):
        a, b = t.edge(at(R, p), at(R, q))
        f.glass(a, b, 7.7, 9.45, "clerestory", 9)
        f.wall(a, b, 9.45, 11.3, "silver")
    f.slab(t.ring([at(R, a) for a in ring]), 11.3, "white")
    # Corner lantern on the link corridor: leaning glass under a thin roof, metal walls either side.
    TOP, SILL, HEAD, run = 14.45, 11.75, 13.75, 6.4
    for s in (t, Turned(t.centre, t.su, t.sv, not t.swap)):
        s.face(f, [((-1.2, -1.2), 11.2), ((18, -1.2), 11.2), ((18, -1.2), SILL), ((-1.2, -1.2), SILL)], "silver")
        s.face(f, [((-1.2, -1.2), SILL), ((run, -1.2), SILL), ((run, -1.75), HEAD), ((-1.75, -1.75), HEAD)], "curtain")
        s.face(f, [((-1.75, -1.75), HEAD), ((run, -1.75), HEAD), ((run, -1.75), TOP), ((-1.75, -1.75), TOP)], "silver")
        s.face(f, [((run, -1.75), HEAD), ((run, -1.2), SILL), ((run, -1.2), TOP), ((run, -1.75), TOP)], "silver")
        for u in range(2):
            u0, u1 = (run + (18 - run) * k / 2 for k in (u, u + 1))
            s.face(f, [((u0, -1.2), SILL), ((u1, -1.2), SILL), ((u1, -1.2), TOP), ((u0, -1.2), TOP)], "silver")
        s.face(f, [((18, 4.6), 11.2), ((4.6, 4.6), 11.2), ((4.6, 4.6), TOP), ((18, 4.6), TOP)], "stucco")
        # The metal wall below the lantern runs down to the pavilion roofs.
        f.wall(*s.edge((8, -1.2), (18, -1.2)), 5.2, 11.2, "silver")
    f.slab(t.ring([(-1.75, -1.75), (18, -1.75), (18, 4.6), (4.6, 4.6), (4.6, 18), (-1.75, 18)]), TOP, "roof")
    f.solid(t.ring([(-1.2, -1.2), (18, -1.2), (18, 4.6), (4.6, 18), (-1.2, 18)]), 0, TOP)

    # Lounge on the courtyard side.
    lounge = t.ring([(3, 3), (18, 3), (18, 12.6), (12.6, 18), (3, 18)])
    for a, b in edges(lounge):
        storeys(f, a, b, [(BASE, 0, None, "stone"), (0, 3.65, "stone_win", "stone"), (3.65, 7.15, "stucco_win", "stucco"),
                          (7.15, 11.1, "stucco_win", "stucco")], 3.9)
    f.coping(lounge, 11.1, .16, "white")
    f.slab(lounge, 11.2, "roof")
    f.solid(lounge, BASE + .4, 11.2)

    # Limestone pavilions either side of the drum, with a two-storey link behind each.
    for s, run_ in runs:
        near = [p for p in run_ if 4 < p[0] < 21 and p[1] < -7]
        edge, far = min(p[1] for p in near), max(p[0] for p in near)
        pavilion = s.ring(rect(6.2, edge, far, -1.0))
        for a, b in edges(pavilion):
            storeys(f, a, b, [(BASE, 0, None, "stone"), (0, 3.65, "stone_win", "stone"), (3.65, 5.35, None, "stone")], 3.9)
        f.coping(pavilion, 5.35, .2, "white", back=5.15)
        f.slab(pavilion, 5.15, "roof")
        f.solid(pavilion, BASE + .4, 5.55)
        # Stair tower: plain stucco block, glazed strip on three floors beside the wing.
        first = min((p for p in run_ if p[0] > 24), key=lambda p: (p[1] > 0, p[0]))
        face = min(-5.4, first[1] - .35)
        ring = s.ring(rect(17.4, face, 27.2, 6.6))
        front = s.edge((17.4, face), (27.2, face))
        for a, b in edges(ring):
            if math.dist(a, front[0]) < .01:
                length = math.dist(a, b)
                span = (.7, 5.0) if s.flip else (length - 5.0, length - .7)
                levels = [(z, z + 2.85, [span], "curtain", 2.2, .18) for z in (3.95, 7.45, 10.95)]
                levels.insert(0, (.4, 3.1, [span], "curtain", 2.2, .18))
                f.facade(a, b, 17.3, levels, "stucco", trim="steel")
            else:
                f.wall(a, b, BASE, 17.3, "stucco")
        f.coping(ring, 17.3, .16, "white", back=17.0)
        f.slab(ring, 17.05, "roof")
        f.solid(ring, BASE + .4, 17.4)
        core_ = s.ring(rect(14.2, 3.6, 20.4, 8.0))
        f.prism(core_, 11.2, 18.3, "stucco", collide=False)

    # Entrance: canopy between the two middle piers, doors in the glass and the hall's name above.
    mid = angles[bays_]
    normal = tuple(c * k for c, k in zip(at(1, mid), (t.su, t.sv))) if not t.swap else \
        (at(1, mid)[1] * t.su, at(1, mid)[0] * t.sv)
    u = (-normal[1], normal[0])
    put = lambda out, x: tuple(t.centre[k] + normal[k] * out + u[k] * x for k in range(2))
    canopy = [put(r1 - 1, -2.9), put(r0 + 2.6, -2.9), put(r0 + 2.6, 2.9), put(r1 - 1, 2.9)]
    f.prism(ccw(canopy), 2.95, 3.3, "silver", roof="white", bottom=True, soffit="soffit", collide=False)
    f.doors(put(glass, 0), u, normal, z=.06, width=2.0, out=.1)
    f.letters(name, put(R, 0), normal, 10.0, .72, .52 * len(name), "ink")
    # Lettering is flat, so it stands off the curved panel by the depth of the curve.
    return normal


def bars(f, p, q, zp, zq, step=2.4):
    """Two-bar rail between two points, seen from both sides."""
    for h in (.5, .98):
        quad = [(p, zp + h), (q, zq + h), (q, zq + h + .06), (p, zp + h + .06)]
        f.flat(quad, "rail")
        f.flat(quad[::-1], "rail")
    length, u, _ = side(p, q)
    count = max(1, round(length / step))
    for i in range(count + 1):
        t = length * i / count
        z = zp + (zq - zp) * i / count
        a, b = along(p, u, u, t - .03), along(p, u, u, t + .03)
        quad = [(a, z), (b, z), (b, z + 1.0), (a, z + 1.0)]
        f.flat(quad, "rail")
        f.flat(quad[::-1], "rail")


def table(f, x, y, z):
    """Round wooden table with four chairs, standing on a floor at z."""
    for r, z0, z1 in ((.5, .7, .76), (.06, 0, .7)):
        f.prism(rect(x - r, y - r, x + r, y + r), z + z0, z + z1, "taupe", roof="taupe" if r > .1 else None,
                collide=False)
    for dx, dy in ((-.95, 0), (.95, 0), (0, -.95), (0, .95)):   # wooden chairs: seat and back
        cx, cy = x + dx, y + dy
        f.prism(rect(cx - .24, cy - .24, cx + .24, cy + .24), z + .05, z + .42, "taupe", roof="taupe", collide=False)
        k = .24
        p, q = ((cx + math.copysign(k, dx), cy - k), (cx + math.copysign(k, dx), cy + k)) if dx else \
            ((cx - k, cy + math.copysign(k, dy)), (cx + k, cy + math.copysign(k, dy)))
        quad = [(p, z + .42), (q, z + .42), (q, z + .95), (p, z + .95)]
        f.flat(quad, "taupe")
        f.flat(quad[::-1], "taupe")


def sirius_terrace(f):
    """Raised terrace round the drum, wide stairs to Rutford Avenue, walls and rails.

    Web photos 2 and 21 (Residence Hall South sign) and the 2009 aerial photo. The shelf and the
    drop to the street are in the terrain; the stairs stand where they are mapped.
    """
    m = f.m
    X0, X1, Y0, Y1 = -88.0, -79.5, 437.6, 460.2
    S0, S1, FOOT = 438.0, 446.0, -75.4                     # stairs: sides, and foot on the street side
    TOP = m.ground((-86.0, 450.0)) + .1
    west = lambda y: min(TOP, m.ground((X0, y)) + .05)     # meets the paving beside the drum
    ys = [Y0 + (Y1 - Y0) * i / 8 for i in range(9)]
    for a, b in zip(ys, ys[1:]):
        floor = [((X0, a), west(a)), ((X1, a), TOP), ((X1, b), TOP), ((X0, b), west(b))]
        f.flat(floor, "paving")
        m.solids["paving"].append([[*p, z] for p, z in floor])

    def parapet(p, q, zp, zq):
        """Low wall along the drop, a little above the paving, with the rail on it."""
        _, u, n = side(p, q)
        c, d = along(p, u, n, 0, -.25), along(q, u, n, 0, -.25)
        low = min(m.ground(p), m.ground(q)) - .4
        f.flat([(p, low), (q, low), (q, zq), (p, zp)], "steel")
        f.flat([(d, low), (c, low), (c, zp), (d, zq)], "steel")
        f.flat([(p, zp), (q, zq), (d, zq), (c, zp)], "white")
        bars(f, *(along(e, u, n, 0, -.12) for e in (p, q)), zp, zq)
        f.solid([p, q, d, c], low, max(zp, zq) + .9)

    parapet((X0 + 1.5, Y0), (X1, Y0), west(Y0) + .16, TOP + .16)
    parapet((X1, S1), (X1, Y1), TOP + .16, TOP + .16)
    parapet((X1, Y1), (-84.6, Y1), TOP + .16, TOP + .16)

    # stairs between sloping side walls, with two more rails on the way
    ground = min(m.ground((FOOT, y)) for y in (S0, 442.0, S1)) + .05
    count = 10
    rise, run = (TOP - ground) / count, (FOOT - X1) / (count - 1)
    for i in range(count):
        z, x = TOP - rise * (i + 1), X1 + run * i
        f.flat([((x, S0), z), ((x, S1), z), ((x, S1), z + rise), ((x, S0), z + rise)], "concrete")
        if i < count - 1:
            f.flat([((x, S0), z), ((x + run, S0), z), ((x + run, S1), z), ((x, S1), z)], "paving")
    ramp = [((X1, S0), TOP), ((FOOT, S0), ground), ((FOOT, S1), ground), ((X1, S1), TOP)]
    m.solids["paving"].append([[*p, z] for p, z in ramp])
    for y0, y1 in ((S0 - .3, S0), (S1, S1 + .3)):
        a, b, c, d = (X1, y0), (FOOT + .3, y0), (FOOT + .3, y1), (X1, y1)
        hi, lo, low = TOP + .16, ground + .22, ground - .5
        f.flat([(a, low), (b, low), (b, lo), (a, hi)], "steel")
        f.flat([(c, low), (d, low), (d, hi), (c, lo)], "steel")
        f.flat([(b, low), (c, low), (c, lo), (b, lo)], "steel")
        f.flat([(a, hi), (b, lo), (c, lo), (d, hi)], "white")
        mid = (y0 + y1) / 2
        bars(f, (X1, mid), (FOOT + .1, mid), hi - .1, lo - .1)
        f.m.solids["hulls"].append([[x, m.level(z), y] for x, z0, z1 in ((X1, low, hi + .8), (FOOT + .3, low, lo + .8))
                                    for y in (y0, y1) for z in (z0, z1)])
    for y in (440.7, 443.3):
        bars(f, (X1, y), (FOOT + .1, y), TOP, ground, 4.2)

    # terracotta pots by the doors, and tables on the terrace
    for x, y in ((-90.9, 443.4), (-88.6, 446.4)):
        z = m.ground((x, y)) + .05
        ring = lambda r: [(x + r * math.cos(math.tau * i / 6), y + r * math.sin(math.tau * i / 6)) for i in range(6)]
        low, high = ring(.24), ring(.36)
        for i in range(6):
            j = (i + 1) % 6
            f.flat([(low[i], z), (low[j], z), (high[j], z + .6), (high[i], z + .6)], "umber")
        f.slab(high, z + .6, "taupe")
    for x, y in ((-82.5, 449.5), (-83.2, 453.6), (-82.2, 457.2)):
        table(f, x, y, TOP)


def capella_front(f):
    """Terrace east of the drum behind a plain wall, stairs and a walled ramp to Rutford Avenue.

    Web photo 3 (Residence Hall North sign, camera fitted to the hall's mapped corners). The stairs
    and the ramp stand where they are mapped; the drop to the street is in the terrain.
    """
    m = f.m
    WEST, EAST, SOUTH, NORTH = -88.5, -76.8, 631.0, 653.6
    S0, S1, FOOT = 650.3, 653.3, -73.9                     # stairs: sides, and foot on the street side
    R0, R1, END = 661.3, 664.0, -72.3                      # ramp: sides, and foot
    L0, L1 = -83.4, -80.2                                  # the walk between the terrace and the ramp
    TOP = m.ground((-84.0, 642.0)) + .1
    TURN = TOP - .38                                       # the ramp's upper end
    lawn = lambda x, y: min(TOP, m.ground((x, y)) + .05)
    join = TOP + (TURN - TOP) * 3 / (R0 - NORTH)           # floor height where the ramp walk leaves the terrace

    def floor(points):
        f.flat(points, "paving")
        m.solids["paving"].append([[*p, z] for p, z in points])

    def wall(p, q, zp, zq, rail=False):
        """Plain wall 30 cm thick on the line p-q, tops at zp and zq, footed in the ground."""
        _, u, n = side(p, q)
        a, b, c, d = along(p, u, n, 0, .15), along(q, u, n, 0, .15), along(q, u, n, 0, -.15), along(p, u, n, 0, -.15)
        lp, lq = m.ground(p) - .4, m.ground(q) - .4
        f.flat([(a, lp), (b, lq), (b, zq), (a, zp)], "stucco")
        f.flat([(c, lq), (d, lp), (d, zp), (c, zq)], "stucco")
        f.flat([(b, lq), (c, lq), (c, zq), (b, zq)], "stucco")
        f.flat([(d, lp), (a, lp), (a, zp), (d, zp)], "stucco")
        f.flat([(a, zp), (b, zq), (c, zq), (d, zp)], "white")
        if rail:
            bars(f, p, q, zp - .1, zq - .1, 3.2)
        m.solids["hulls"].append([[x, m.level(z), y] for ends, lo, hi in (((a, d), lp, zp), ((b, c), lq, zq))
                                  for x, y in ends for z in (lo, hi + (.8 if rail else 0))])

    rows = [SOUTH - 2.5] + [SOUTH + .2 + (NORTH - SOUTH - .2) * i / 6 for i in range(7)]
    east = [lawn(EAST, rows[0])] + [TOP] * 7
    for (a, za), (b, zb) in zip(zip(rows, east), list(zip(rows, east))[1:]):
        floor([((WEST, a), lawn(WEST, a)), ((EAST, a), za), ((EAST, b), zb), ((WEST, b), lawn(WEST, b))])
    f.flat([((EAST, rows[0]), east[0] - .3), ((EAST, SOUTH), TOP - .5), ((EAST, SOUTH), TOP), ((EAST, rows[0]), east[0])], "concrete")
    floor([((WEST, NORTH), lawn(WEST, NORTH)), ((L0, NORTH), TOP), ((L0, NORTH + 3), join),
           ((WEST, NORTH + 3), lawn(WEST, NORTH + 3))])
    # Open on the west side, level with the lawn: a cart needs the room to turn off the ramp.
    for a, b, za, zb in ((NORTH + 3, R0, join, TURN), (R0, R1, TURN, TURN)):
        floor([((WEST + 2, a), lawn(WEST + 2, a)), ((L0, a), za), ((L0, b), zb), ((WEST + 2, b), lawn(WEST + 2, b))])
    floor([((L0, NORTH), TOP), ((L1, NORTH), TOP), ((L1, R0), TURN), ((L0, R0), TURN)])
    floor([((L0, R0), TURN), ((L1, R0), TURN), ((L1, R1), TURN), ((L0, R1), TURN)])
    foot = m.ground((END, (R0 + R1) / 2)) + .04
    floor([((L1, R0), TURN), ((END, R0), foot), ((END, R1), foot), ((L1, R1), TURN)])

    HIGH = TOP + .5
    wall((EAST + .15, SOUTH), (EAST + .15, S0 - .15), HIGH, HIGH)
    wall((EAST + .3, SOUTH), (-70.8, SOUTH), HIGH, HIGH)
    wall((EAST, S1 + .15), (L1 + .15, S1 + .15), HIGH, HIGH)
    wall((L1 + .15, NORTH), (L1 + .15, R0), HIGH, TURN + .45, True)
    wall((L1, R0), (END, R0), TURN + .45, foot + .45, True)
    wall((L1, R1), (END, R1), TURN + .45, foot + .45, True)
    wall((L0, R1), (L1, R1), TURN + .45, TURN + .45)

    ground = m.ground((FOOT, 651.8)) + .05
    count = 7
    rise, run = (TOP - ground) / count, (FOOT - EAST) / (count - 1)
    for i in range(count):
        z, x = TOP - rise * (i + 1), EAST + run * i
        f.flat([((x, S0), z), ((x, S1), z), ((x, S1), z + rise), ((x, S0), z + rise)], "concrete")
        if i < count - 1:
            f.flat([((x, S0), z), ((x + run, S0), z), ((x + run, S1), z), ((x, S1), z)], "paving")
    m.solids["paving"].append([[*p, z] for p, z in
                               [((EAST, S0), TOP), ((FOOT, S0), ground), ((FOOT, S1), ground), ((EAST, S1), TOP)]])
    for y in (S0 - .15, S1 + .15):
        wall((EAST, y), (FOOT + .3, y), HIGH, ground + .35, True)

    for x, y in ((-84.6, 634.0), (-80.4, 638.6), (-80.0, 646.6)):
        table(f, x, y, TOP)


def commons(name, su, sv):
    def build(m):
        f = Forms(m)
        outline = m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline
        centre, radius = CENTRES[name]
        t = Turned(centre, su, sv)
        # The outline is one loop: drum and pavilions, then a wing either side of the open corner.
        local = [t.back(p) for p in outline]
        if signed_area(local) < 0:
            local.reverse()
        near = [p[0] < 25.4 and p[1] < 25.4 for p in local]
        begin = next(i for i in range(len(local)) if near[i - 1] and not near[i] and local[i][1] < 0)
        order = local[begin:] + local[:begin]
        flags = near[begin:] + near[:begin]
        size = flags.index(True)
        first = order[:size]
        rest = order[size:]
        cut = next(i for i, p in enumerate(rest) if not (p[0] < 25.4 and p[1] < 25.4))
        last = next(i for i in range(len(rest) - 1, -1, -1) if not (rest[i][0] < 25.4 and rest[i][1] < 25.4))
        second = [(v, u) for u, v in rest[cut:last + 1]][::-1]
        hub = [p for p in local if p[0] < 25.4 and p[1] < 25.4]
        other = Turned(centre, su, sv, True)
        runs = []
        rail = 15.85 if name == "SIRIUS HALL" else RAIL
        for s, run, table, corner, decks in ((t, first, WINGS[name][0], hub, DECKS[name][0]),
                                             (other, second, WINGS[name][1], [(v, u) for u, v in hub], DECKS[name][1])):
            closed = [(24.0, run[0][1])] + run + [(24.0, run[-1][1])]
            wing(f, s, closed, *table, decks, rail)
            runs.append((s, corner + run))
        drum(f, t, name, radius, runs)
        if name == "SIRIUS HALL":
            sirius_terrace(f)
        elif name == "CAPELLA HALL":
            capella_front(f)
        f.ramps()
    return build


# Drum centre and radius fitted to the mapped arc; wing end and low end block (design axes).
CENTRES = {"SIRIUS HALL": ((-99.10, 453.61), 11.2), "HELIX HALL": ((-280.69, 452.32), 12.0),
           "VEGA HALL": ((-407.61, 579.81), 12.3), "CAPELLA HALL": ((-105.31, 637.66), 12.2)}
WINGS = {
    "SIRIUS HALL": ((54.6, (66.7, 50, 73.6, 58.5)), (52.2, (68.8, 46, 75.4, 55.6))),
    "HELIX HALL": ((52.4, (72.5, 47, 79.6, 56.8)), (54.0, (71.4, 48, 78.5, 59.4))),
    "VEGA HALL": ((53.0, (72.8, 47, 80.9, 57.5)), (53.4, (71.6, 48, 78.7, 58.8))),
    "CAPELLA HALL": ((52.6, (71.3, 47, 80.0, 56.5)), (53.6, (71.5, 48, 78.3, 59.3))),
}


# ---------------------------------------------------------------------- Andromeda Hall
def andromeda(m):
    """Five storeys: an angular west wing, a sweeping east wing and a silver drum over the entrance.

    Photos 42, 46 and 92 show the entrance side; the scan gives one 20.8 m roof throughout, the
    5.9 m lobby and the 10.2 m block behind it. Courtyard and west sides repeat the wing design.
    """
    f = Forms(m)
    outline = ccw(m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline)
    LEVELS, TOP = (4.95, 8.75, 12.55, 16.35, 20.15), 20.85
    lobby = [p for p in outline if p[0] > -420.6 and p[0] < -396.4 and p[1] > 506.5]
    south = [p for p in outline if -419.2 < p[0] < -395.8 and p[1] < 495.5]
    body = [p for p in outline if p not in lobby and p not in south]
    # Close the gaps left by the lobby and the low south block.
    i = next(k for k, p in enumerate(body) if p[1] > 531 and p[0] > -429 and body[(k - 1) % len(body)][0] > -400)
    body[i:i] = [(-397.0, 507.2), (-420.9, 507.2), (-420.9, 532.1)][:3]
    j = next(k for k, p in enumerate(body) if abs(p[0] + 437.88) < .1 and p[1] < 490)
    body[j + 1:j + 1] = [(-418.9, 489.35), (-418.9, 494.5), (-396.0, 494.5)]
    body = clean(body)
    glazed = lambda p: -421.5 < p[0] < -384.5 and p[1] < 512

    def wall(a, b):
        length, u, n = side(a, b)
        if length < .3:
            return
        rows = list(zip(LEVELS, LEVELS[1:]))
        if glazed(a) and glazed(b):
            f.wall(a, b, BASE, .1, "silver")
            f.glass(a, b, .1, 4.3, "storefront", 4.2)
            f.wall(a, b, 4.3, LEVELS[0] + .75, "silver")
            for z0, z1 in rows:
                f.glass(a, b, z0 + .75, z1, "blue", 4.4)
                f.wall(a, b, z1, z1 + .75 if z1 < 20 else 20.4, "silver")
            return
        parts = [(0, length, False)]
        if length > 17:  # stair landings show as full-height glass between the brick bays
            count = max(1, round(length / 17))
            pitch, parts = length / count, []
            for k in range(count):
                parts += [(k * pitch, (k + 1) * pitch - 3.4, False), ((k + 1) * pitch - 3.4, (k + 1) * pitch, True)]
        walk = n[1] > .6 and min(a[0], b[0]) > -386.5
        if walk:  # covered walk along the curved wing: columns under the floors above
            c, d = along(a, u, n, -.2, -2.6), along(a, u, n, length + .2, -2.6)
            f.wall(c, d, BASE, .1, "stucco")
            storeys(f, c, d, [(.1, 3.9, "umber_win", "umber"), (3.9, 4.6, None, "stucco")], 4.4)
            f.flat([(c, 4.6), (d, 4.6), (b, 4.6), (a, 4.6)], "soffit")
            f.wall(a, b, 4.6, LEVELS[0], "stucco")
            ground = lambda p: (p, max(.02, m.ground(p) + .09))
            f.flat([ground(a), ground(b), ground(d), ground(c)], "paving")
            m.post(along(a, u, n, .3, -.4), 4.65, .3, "concrete", sides=8)
        for s, e, slot in parts:
            p, q = along(a, u, n, s), along(a, u, n, e)
            if not walk:
                f.wall(p, q, BASE, 0, "stone")
            storeys(f, p, q, [] if walk else [(0, 3.9, "storefront" if slot else "umber_win", "umber"),
                                          (3.9, LEVELS[0], None, "stucco")], 4.4)
            if slot:
                c, d = f.niche(p, q, LEVELS[0], 20.15, 1.0, tile="stucco", ceiling="soffit")
                for z0, z1 in rows:
                    f.glass(c, d, z0, z1, "blue", 3.4)
            else:
                storeys(f, p, q, [(z0, z1, "umber_win" if k < 2 else "tan_win", "umber" if k < 2 else "stucco")
                                  for k, (z0, z1) in enumerate(rows)], 4.4)
        f.wall(a, b, 20.15, 20.4, "stucco")

    for a, b in edges(body):
        wall(a, b)
    roof_edge(f, body, .9, 20.4, TOP, "white", "roof")
    f.slab(body, TOP, "roof")
    f.solid(body, BASE + .4, TOP)
    # Stucco blades close the brick wings beside the glass and at the far end.
    for p, n in (((-386.0, 508.7), (0, 1)), ((-325.2, 526.6), (-.5, .866))):
        f.plate(p, (n[1], -n[0]), n, 4.95, 21.2, 1.5, .8, "stucco")
    for x0, y0, x1, y1 in ((-416, 495.5, -399.5, 501.5), (-433, 514, -424, 522)):
        f.box(x0, y0, x1, y1, TOP, 23.2, "silver", soffit="soffit")

    # Low block on the courtyard side.
    ring = [(-418.8, 489.6), (-398.9, 489.6), (-398.9, 495), (-418.8, 495)]
    for a, b in edges(ring)[:2] + edges(ring)[3:]:
        f.wall(a, b, BASE, .1, "silver")
        f.glass(a, b, .1, 4.3, "storefront", 4.2)
        f.wall(a, b, 4.3, 5.7, "silver")
        f.glass(a, b, 5.7, 8.6, "blue", 4.4)
        f.wall(a, b, 8.6, 10.2, "silver")
    f.slab(ring, 10.15, "roof")
    f.solid(ring, BASE + .4, 10.2)

    # Silver drum: glass set back behind four open rings.
    cx, cy, R = -408.6, 497.6, 14.6
    at = lambda r, deg, c=(cx, cy): (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))
    arc = [42 + 96 * k / 12 for k in range(13)]
    for p, q in zip(arc, arc[1:]):
        a, b, c, d = at(R, p), at(R, q), at(R - 2.4, p), at(R - 2.4, q)
        for z0, z1 in ((5.6, 9.2), (11.3, 13.1), (15.1, 16.9), (18.9, 20.95)):
            f.flat([(a, z0), (b, z0), (b, z1), (a, z1)], "silver")
            f.flat([(c, z0), (d, z0), (b, z0), (a, z0)], "white")
            f.flat([(a, z1), (b, z1), (d, z1), (c, z1)], "white")
        for z0, z1 in ((9.2, 11.3), (13.1, 15.1), (16.9, 18.9)):
            f.glass(c, d, z0, z1, "blue", 9)

    # Curved lobby and the canopy on round columns in front of it.
    lobby = clean(lobby)
    centre = (-413.6, 509.2)
    ring = lobby + ([(-420.4, 507.0)] if lobby[-1][0] < -415 else [])
    ring = ccw([(-396.7, 507.0)] + sorted((p for p in ring if p[1] > 507.2),
                                          key=lambda p: math.atan2(p[1] - centre[1], p[0] - centre[0])) + [(-420.4, 507.0)])
    for a, b in edges(ring):
        if max(a[1], b[1]) < 507.3:
            continue
        f.wall(a, b, BASE, .1, "silver")
        f.glass(a, b, .1, 3.9, "storefront", 4.2)
        f.wall(a, b, 3.9, 5.75, "silver")
    f.coping(ring, 5.75, .15, "white")
    f.slab(ring, 5.8, "roof")
    f.solid(ring, BASE + .4, 5.9)
    door, n = (-404.18, 522.79), (.4918, .8707)
    u = (-n[1], n[0])
    f.doors(door, u, n, z=.08, width=2.1, out=.12)
    r = lambda p: math.dist(p, centre)
    radius = max(r(p) for p in ring if p[1] > 512)
    sweep = [8 + 84 * k / 9 for k in range(10)]
    LOW, HIGH = 4.3, 4.75
    for p, q in zip(sweep, sweep[1:]):
        a, b = at(radius + 4.3, p, centre), at(radius + 4.3, q, centre)
        c, d = at(radius - .8, p, centre), at(radius - .8, q, centre)
        f.flat([(a, LOW), (b, LOW), (b, HIGH), (a, HIGH)], "white")
        f.flat([(c, LOW), (d, LOW), (b, LOW), (a, LOW)], "concrete")
        f.flat([(a, HIGH), (b, HIGH), (d, HIGH), (c, HIGH)], "roof")
    for k in (0, -1):
        c, a = at(radius - .8, sweep[k], centre), at(radius + 4.3, sweep[k], centre)
        pts = [(c, LOW), (a, LOW), (a, HIGH), (c, HIGH)]
        f.flat(pts if k == 0 else [pts[i] for i in (1, 0, 3, 2)], "white")
    for deg in (14, 34, 54, 74, 88):
        p = at(radius + 3.2, deg, centre)
        m.post(p, LOW + .05, .32, "concrete", sides=8)
    f.letters("ANDROMEDA HALL", at(R, 90), (0, 1), 7.35, .85, 8.6, "ink")
    f.ramps()


# ---------------------------------------------------------------------- Dining Hall West
def dining_hall(m):
    """Glass pavilion with a curved metal roof and a deck standing over the pond (photo 08 and the pond photo).
    Roof heights, the lower strip and the rooftop screens are from the 2018 laser scan."""
    f = Forms(m)
    outline = ccw(m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline)
    SOFFIT, TOP, LOW_TOP = 5.05, 6.3, 4.6
    # The roof sails out over the deck from the south-west corner round to the east.
    k0 = min(range(len(outline)), key=lambda i: math.dist(outline[i], (-428.05, 447.63)))
    k1 = min(range(len(outline)), key=lambda i: math.dist(outline[i], (-369.92, 449.88)))
    n = len(outline)
    curve = [outline[(k0 + i) % n] for i in range((k1 - k0) % n + 1)]
    middle = (-398, 452)
    inset = lambda p, d: tuple(p[k] + (middle[k] - p[k]) * d / math.dist(p, middle) for k in range(2))
    set_back = [inset(p, 0 if i == 0 else 4.2) for i, p in enumerate(curve)]
    straight = [outline[(k1 + i) % n] for i in range((k0 - k1) % n + 1)]
    # The strip by the north-east entrances has its own lower roof, from the roof's end to the jog.
    jog = min(range(len(straight)), key=lambda i: math.dist(straight[i], (-383.76, 470.51)))
    # Its shallow curve is drawn in three straight lengths, wide enough apart for `clean` to keep.
    bends = [min(straight, key=lambda p: math.dist(p, q)) for q in ((-371.03, 461.26), (-376.54, 468.68))]
    strip = [straight[0], straight[1], *bends, straight[jog - 1], straight[jog]]
    step = [strip[0]] + [inset(p, 3.6) for p in strip[2:-2]] + [strip[-1]]
    walls = clean(set_back + strip + straight[jog + 1:-1])
    for a, b in edges(walls):
        length, u, nn = side(a, b)
        west = max(a[0], b[0]) < -438
        if west:
            f.wall(a, b, BASE, TOP, "umber")
            continue
        f.wall(a, b, BASE, .08, "concrete")
        low = any(math.dist(a, p) < .01 and math.dist(b, q) < .01 for p, q in zip(strip, strip[1:]))
        f.glass(a, b, .08, 3.55, "storefront", 4.2)
        f.wall(a, b, 3.55, LOW_TOP if low else SOFFIT, "silver")
    f.solid(walls, BASE + .4, TOP)
    roof = clean(ccw(curve + step[1:] + straight[jog + 1:-1]))
    stepped = lambda p: any(math.dist(p, q) < .01 for q in step)
    for a, b in edges(roof):
        f.wall(a, b, LOW_TOP if stepped(a) and stepped(b) else SOFFIT, TOP, "silver")
    lower = ccw(strip + step[-2:0:-1])
    f.slab(lower, LOW_TOP, "roof")
    f.coping(roof, TOP, .12, "white")
    f.slab(roof, TOP + .02, "roof")
    f.slab(roof, SOFFIT, "soffit", down=True)
    for box in ((-405, 433, -401.2, 447), (-434.6, 457, -429.6, 468.6)):
        f.box(*box, TOP, 8.8, "silver", soffit="soffit", collide=False)

    # Deck with a railing, on piers that go down into the water.
    edge = curve[1:]
    for i, (a, b) in enumerate(zip(edge, edge[1:])):
        c, d = inset(a, 4.4), inset(b, 4.4)
        f.flat([(a, .02), (b, .02), (d, .02), (c, .02)], "paving")
        f.flat([(a, -.45), (b, -.45), (b, .02), (a, .02)], "concrete")
        f.flat([(c, -.45), (d, -.45), (b, -.45), (a, -.45)], "concrete")
        for z in (.28, .54, .8, 1.04):
            f.flat([(a, z), (b, z), (b, z + .04), (a, z + .04)], "rail")
            f.flat([(b, z), (a, z), (a, z + .04), (b, z + .04)], "rail")
    f.solid(ccw(edge + [inset(p, 4.6) for p in reversed(edge)]), BASE, 1.05)
    travel, last = 0, None
    for i, p in enumerate(edge):
        if last:
            travel += math.dist(p, last)
        last = p
        q = inset(p, .5)
        if i % 2 == 0:
            ring = [(q[0] + .28 * math.cos(math.tau * k / 6), q[1] + .28 * math.sin(math.tau * k / 6)) for k in range(6)]
            for a, b in edges(ring):
                f.flat([(a, -3.6), (b, -3.6), (b, -.45), (a, -.45)], "concrete")
        if travel > 8.5 or i in (0, len(edge) - 1):
            travel = 0
            ring = [(q[0] + .36 * math.cos(math.tau * k / 8), q[1] + .36 * math.sin(math.tau * k / 8)) for k in range(8)]
            for a, b in edges(ring):
                f.flat([(a, .02), (b, .02), (b, SOFFIT), (a, SOFFIT)], "white")
    for x, y in ((-379.85, 471.98), (-367.4, 454.08)):
        a, b = min(edges(walls), key=lambda e: m.segment_distance((x, y), *e))
        length, u, nn = side(a, b)
        s = sum(((x, y)[k] - a[k]) * u[k] for k in range(2))
        f.doors(along(a, u, nn, s), u, nn, z=.05, width=1.9, out=.09)
    f.ramps()


# ---------------------------------------------------------------------- Canyon Creek Heights
CREEK = [("brick_win", "brick_win", "tan_win"), ("white_win",) * 3, ("copper_win",) * 3,
         ("brick_win", "brick_win", "tan_win")]


def creek_wall(f, a, b, top, start=0):
    """Four storeys in full-height strips: brick with a stucco top floor, white and copper panels."""
    length, u, n = side(a, b)
    H = (top - .5) / 4
    count = max(1, round(length / 3.5))
    f.wall(a, b, BASE, 0, "brick")
    if length < 2.3:
        f.wall(a, b, 0, 3 * H, "brick")
        f.wall(a, b, 3 * H, 4 * H, "tan")
    else:
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            strip = CREEK[(i + start) % len(CREEK)] if count > 2 else CREEK[0]
            for k in range(4):
                f.flat([(p, k * H), (q, k * H), (q, (k + 1) * H), (p, (k + 1) * H)], strip[0 if k < 2 else k - 1])
    f.wall(a, b, 4 * H, top - .28, "tan")


def creek_low(f, ring, top, tile="white", glass="glass", solid=True):
    """Single-storey entrance pavilion: white piers, tall windows and a dark roof edge."""
    for a, b in edges(ring):
        length = math.dist(a, b)
        count = max(1, round(length / 2.9))
        spans = [(length * i / count + .45, length * (i + 1) / count - .45) for i in range(count)] if length > 2 else []
        f.facade(a, b, top - .3, [(.6, min(3.4, top - .9), spans, glass, 2.0, .16)] if spans else [], tile, trim="trim")
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, .5), along(a, u, n, length, .5)
        f.flat([(a, top - .3), (b, top - .3), (d, top - .3), (c, top - .3)], "soffit")
        f.flat([(c, top - .3), (d, top - .3), (d, top), (c, top)], "cornice")
        f.flat([(c, top), (d, top), (b, top), (a, top)], "roof")
    f.slab(ring, top, "roof")
    if solid:
        f.solid(ring, BASE + .4, top)


def creek_north(m):
    """CH7. The aerial photo shows its south-east side; the other sides repeat the same strips."""
    f = Forms(m)
    outline = clean(ccw(m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline))
    TOP = 13.75
    for i, (a, b) in enumerate(edges(outline)):
        creek_wall(f, a, b, TOP, i * 2)
    roof_edge(f, outline, .7, TOP - .28, TOP, "cornice", "roof")
    f.slab(outline, TOP, "roof")
    f.solid(outline, BASE + .4, TOP)
    f.box(-472.2, -475.7, -458.4, -467.9, 0, 17.0, "brick", collide=True, soffit="soffit")
    f.slab(rect(-472.9, -476.4, -457.7, -467.2), 17.3, "roof")
    for a, b in edges(rect(-472.9, -476.4, -457.7, -467.2)):
        f.wall(a, b, 17.0, 17.3, "cornice")
    f.slab(rect(-472.9, -476.4, -457.7, -467.2), 17.0, "soffit", down=True)
    m.quad("tall", [((-458.38, -475.2), 14.1), ((-458.38, -468.4), 14.1), ((-458.38, -468.4), 16.6), ((-458.38, -475.2), 16.6)])
    creek_low(f, rect(-458.0, -470.6, -447.4, -467.6), 4.3)
    creek_doors(f, outline, [(-448.11, -470.78), (-397.53, -472.96), (-463.28, -486.75), (-513.22, -443.48)])
    f.ramps()


def creek_doors(f, ring, points):
    for x, y in points:
        a, b = min(edges(ring), key=lambda e: f.m.segment_distance((x, y), *e))
        length, u, n = side(a, b)
        s = min(length - .8, max(.8, sum(((x, y)[k] - a[k]) * u[k] for k in range(2))))
        p = along(a, u, n, s)
        f.doors(p, u, n, z=.05, width=1.8, out=.07)
        c, d = along(p, u, n, -1.3), along(p, u, n, 1.3)
        g, h = along(p, u, n, -1.3, 1.2), along(p, u, n, 1.3, 1.2)
        f.flat([(c, 2.75), (d, 2.75), (h, 2.75), (g, 2.75)], "soffit")
        f.flat([(g, 2.75), (h, 2.75), (h, 2.95), (g, 2.95)], "steel")
        f.flat([(g, 2.95), (h, 2.95), (d, 2.95), (c, 2.95)], "steel")


def creek_south(m):
    """CH6: two courtyards, with the white entrance at the north-east corner (photos 43 and 48)."""
    f = Forms(m)
    outline = ccw(m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline)
    holes = [ccw(list(map(tuple, h[:-1] if h[0] == h[-1] else h))) for h in m.spec["holes"]]
    TOP = 14.6
    # The mapped corner includes the pavilion: the tall block stops at its back wall.
    corner = {(-470.93, -522.6), (-461.27, -522.58), (-461.39, -530.93), (-459.45, -530.12), (-458.15, -533.06)}
    out = []
    for p in outline:
        if any(math.dist(p, q) < .05 for q in corner):
            if not out or out[-1] != (-458.6, -536.2):
                if math.dist(p, (-458.15, -533.06)) < .05 or math.dist(p, (-470.93, -522.6)) < .05:
                    out.append((-470.6, -531.6) if math.dist(p, (-470.93, -522.6)) < .05 else (-460.6, -534.9))
        else:
            out.append(p)
    body = clean(out)
    for i, (a, b) in enumerate(edges(body)):
        creek_wall(f, a, b, TOP, i * 2)
    for hole in holes:
        for i, (a, b) in enumerate(edges(hole)):
            creek_wall(f, b, a, TOP, i)
        roof_edge(f, hole[::-1], .7, TOP - .28, TOP, "cornice", "roof")
    roof_edge(f, body, .7, TOP - .28, TOP, "cornice", "roof")
    f.slab(body, TOP, "roof", holes=holes)
    f.m.solids["volumes"].append({"ring": body, "height": [BASE + .4, TOP], "holes": holes})
    f.box(-477.2, -541, -470.6, -529.4, TOP - .5, 17.2, "tan", soffit="soffit", collide=False)
    for a, b in edges(rect(-477.9, -541.7, -469.9, -528.7)):
        f.wall(a, b, 17.2, 17.5, "cornice")
    f.slab(rect(-477.9, -541.7, -469.9, -528.7), 17.5, "roof")
    f.slab(rect(-477.9, -541.7, -469.9, -528.7), 17.2, "soffit", down=True)
    pavilion = [(-470.7, -531.6), (-463.2, -531.6), (-461.4, -530.9), (-461.3, -522.6), (-470.8, -522.6)]
    creek_low(f, pavilion, 4.6)
    # White two-storey entrance block with tall glazing over the doors.
    a, b = (-456.95, -535.75), (-459.45, -530.12)
    length, u, n = side(a, b)
    ring = [a, b, along(b, u, n, 0, -5.4), along(a, u, n, 0, -5.4)]
    for p, q in edges(ring):
        if p == a:
            f.facade(p, q, 7.6, [(.05, 6.3, [(1.0, length - 1.0)], "tall", 4.2, .3)], "white", trim="white")
        else:
            f.wall(p, q, BASE, 7.6, "white")
    f.coping(ring, 7.6, .2, "trim", back=7.3)
    f.slab(ring, 7.4, "roof")
    f.solid(ring, BASE + .4, 7.8)
    f.doors(along(a, u, n, length / 2, -.3), u, n, z=.07, width=2.0, out=.08)
    creek_doors(f, body, [(-475.06, -640.33), (-446.74, -571.36), (-472.94, -520.75), (-520.39, -536.88),
                          (-440.23, -631.3), (-457.6, -638.66)])
    f.ramps()


# ---------------------------------------------------------------------- Police Building
def police(m):
    """Low ribbed-metal building with a recessed glass entrance under the eave (photo 78)."""
    f = Forms(m)
    ring = ccw(m.outline[:-1] if m.outline[0] == m.outline[-1] else m.outline)
    LOW, EAVE_, TOP = -2.6, 3.75, 4.35
    front = min(edges([p for p in ring]), key=lambda e: 0)
    main = [(425.98, 624.68), (458.66, 670.76), (442.49, 682.22), (409.57, 636.31)]
    main = ccw(main)
    door = (436.51, 639.52)
    for a, b in edges(main):
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        faces_entry = m.segment_distance(door, a, b) < .6
        gable = length < 30
        if faces_entry:
            s = sum((door[k] - a[k]) * u[k] for k in range(2))
            left, right = s - 2.9, s + 2.4
            f.wall(a, at(left), LOW, EAVE_, "ribs")
            f.wall(at(left), at(right), LOW, .02, "concrete")
            f.wall(at(left), at(right), 3.0, EAVE_, "ribs")
            c, d = f.niche(at(left), at(right), .02, 3.0, 1.3, tile="ribs", floor="concrete")
            f.glass(c, d, .05, 2.95, "tall", 5.3)
            f.doors(along(c, u, n, 2.5), u, n, z=.06, width=2.0, out=.05)
            # Beyond the entrance the wall steps back under a deep eave, with tall windows.
            tall = [(right + 3.6 + 4.1 * k, right + 4.9 + 4.1 * k) for k in range(int((length - right - 5) // 4.1))]
            f.wall(at(right), at(right + 2.9), LOW, EAVE_, "ribs")
            x = right + 2.9
            f.wall(at(x), b, 2.55, EAVE_, "ribs")
            f.flat([(at(x, -.55), 2.55), (at(length, -.55), 2.55), (b, 2.55), (at(x), 2.55)], "soffit")
            f.flat([(at(x), LOW), (at(x, -.55), LOW), (at(x, -.55), 2.55), (at(x), 2.55)], "ribs")
            f.flat([(at(length, -.55), LOW), (b, LOW), (b, 2.55), (at(length, -.55), 2.55)], "ribs")
            shift = lambda t: at(t, -.55)
            f.facade(shift(x), shift(length), 2.55, [(.55, 2.3, [(p - x, q - x) for p, q in tall], "glass", 1.3, .1)],
                     "ribs", base=LOW, trim="trim")
            posts = [0, left - .1, right + .1, right + 2.8, length]
        elif gable:
            f.wall(a, b, LOW, EAVE_, "ribs")
            mid = at(length / 2)
            f.tri((b, EAVE_), (a, EAVE_), (mid, TOP), "ribs") if False else \
                m.quad("ribs", [(a, EAVE_), (b, EAVE_), (mid, TOP), (mid, TOP)])
            posts = [0, length]
        else:
            spans = [(4 + 8 * k, 5.3 + 8 * k) for k in range(int((length - 5) // 8))]
            annex = [t for t in spans if not 402 < at(t[0])[0] < 402]
            f.facade(a, b, EAVE_, [(.9, 2.3, annex, "glass", 1.3, .1)], "ribs", base=LOW, trim="trim")
            posts = [length * k / 7 for k in range(8)]
        for t in posts:
            f.plate(at(min(length - .1, max(.1, t))), u, n, -1.6, EAVE_, .1, .16, "pilaster")
    # Low-pitched roof with a dark gutter along both eaves.
    long_ = [e for e in edges(main) if math.dist(*e) > 30]
    ridge = []
    for a, b in long_:
        length, u, n = side(a, b)
        width = 19.82
        for i in range(4):
            p, q = (along(a, u, n, length * k / 4, .35) for k in (i, i + 1))
            r, s = (along(a, u, n, length * k / 4, -width / 2) for k in (i, i + 1))
            f.flat([(p, EAVE_), (q, EAVE_), (s, TOP), (r, TOP)], "roof")
        p, q = along(a, u, n, 0, .35), along(a, u, n, length, .35)
        f.flat([(p, EAVE_ - .22), (q, EAVE_ - .22), (q, EAVE_), (p, EAVE_)], "pilaster")
        f.flat([(a, EAVE_ - .22), (b, EAVE_ - .22), (q, EAVE_ - .22), (p, EAVE_ - .22)], "soffit")
    f.solid(main, LOW + .4, EAVE_)
    annex = ccw([(418.96, 649.62), (409.17, 656.63), (414.95, 664.55), (425.07, 657.64)])
    f.prism(annex, LOW, 3.05, "ribs", roof="roof", collide=False)
    f.solid(annex, LOW + .4, 3.05)
    f.ramps()


FORMS = {
    "sirius_hall": commons("SIRIUS HALL", -1, 1),
    "helix_hall": commons("HELIX HALL", 1, 1),
    "vega_hall": commons("VEGA HALL", 1, 1),
    "capella_hall": commons("CAPELLA HALL", -1, -1),
    "andromeda_hall": andromeda,
    "dining_hall_west": dining_hall,
    "canyon_creek_heights_north_ch7": creek_north,
    "canyon_creek_heights_south_ch6": creek_south,
    "police_building": police,
}

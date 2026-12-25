"""University Village walk-up apartments, one shared design placed on several buildings.

Shape: the average of six Phase 2 buildings in the USGS laser scan, which agree to about 10 cm.
Openings and finishes: the owner's confirmed photo of building 19 (web photo 15). The photo shows
one long side; the scan shows the same roof on all four quarters, so each quarter repeats it. The
end walls are not in the photo and are unverified.

One quarter is drawn in building coordinates (x along the ridge, y towards the front, metres from
the centre) and mirrored. Heights are above the ground floor.
"""
import math

from campus_forms import BASE

STOREY = 2.85
RIDGE = 10.95
EAVE = 8.2


class Quarter:
    """Draws parts given for the +x, +y quarter in any of the four quarters."""

    def __init__(self, m, place, sx, sy):
        self.m, self.sx, self.sy = m, sx, sy
        self.c, angle = place[:2], math.radians(place[2])
        self.u = (math.cos(angle), math.sin(angle))
        self.flip = sx * sy < 0

    def at(self, x, y):
        x, y, u = x * self.sx, y * self.sy, self.u
        return self.c[0] + x * u[0] - y * u[1], self.c[1] + x * u[1] + y * u[0]

    def face(self, tile, points, uv=None):
        """Polygon of (x, y, z), counter-clockwise seen from its front in the +x, +y quarter."""
        n = len(points)
        uv = uv or [(0, 0), (1, 0), (1, 1), (0, 1)][:n]
        order = range(n - 1, -1, -1) if self.flip else range(n)
        atlas = self.m.atlas
        self.m.mesh.face(atlas.material(tile), [self.m.local(self.at(*points[i][:2]), points[i][2]) for i in order],
                         [atlas.uv(tile, *uv[i]) for i in order])

    def wall(self, a, b, z0, z1, tile, size=4.0, top=None):
        """Wall from a to b, outside on the right. `top` gives another height at b."""
        length = math.dist(a, b)
        columns, rows = max(1, round(length / size)), max(1, round((z1 - z0) / size))
        at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        end = z1 if top is None else top
        for i in range(columns):
            p, q = at(i / columns), at((i + 1) / columns)
            for j in range(rows):
                z = lambda k, t: z0 + (z1 + (end - z1) * t - z0) * k / rows
                s, t = i / columns, (i + 1) / columns
                w, h = min(1, length / columns / size), min(1, (z1 - z0) / rows / size)
                self.face(tile, [(*p, z(j, s)), (*q, z(j, t)), (*q, z(j + 1, t)), (*p, z(j + 1, s))],
                          [(0, 0), (w, 0), (w, h), (0, h)])

    def windows(self, a, b, z0, z1, tile, spans, sill=.78, head=2.2, depth=.13, size=4.0):
        """Wall with one sunk window per span and storey."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t, d=0: (a[0] + u[0] * t - u[1] * d, a[1] + u[1] * t + u[0] * d)
        z = z0
        for floor in range(3):
            lo, hi = floor * STOREY + sill, floor * STOREY + head
            self.wall(a, b, z, lo, tile, size)
            edge = 0
            for s, e in spans:
                self.wall(at(edge), at(s), lo, hi, tile, size)
                p, q, P, Q = at(s), at(e), at(s, depth), at(e, depth)
                self.face("window", [(*P, lo), (*Q, lo), (*Q, hi), (*P, hi)])
                self.face("trim", [(*p, lo), (*q, lo), (*Q, lo), (*P, lo)])
                self.face("trim", [(*q, hi), (*p, hi), (*P, hi), (*Q, hi)])
                self.face("trim", [(*p, lo), (*P, lo), (*P, hi), (*p, hi)])
                self.face("trim", [(*Q, lo), (*q, lo), (*q, hi), (*Q, hi)])
                edge = e
            self.wall(at(edge), b, lo, hi, tile, size)
            z = hi
        self.wall(a, b, z, z1, tile, size)

    def rail(self, a, b, z, height=1.05):
        """Balcony railing: flat pickets facing out, 20 cm apart, between two rails."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t: (a[0] + u[0] * t, a[1] + u[1] * t)
        for lo, hi in ((.08, .13), (height - .06, height)):
            self.face("rail", [(*a, z + lo), (*b, z + lo), (*b, z + hi), (*a, z + hi)])
        count = round(length / .2)
        for i in range(1, count):
            p, q = at(length * i / count - .014), at(length * i / count + .014)
            self.face("rail", [(*p, z + .13), (*q, z + .13), (*q, z + height - .06), (*p, z + height - .06)])

    def deck(self, x0, x1, y0, y1, z, thick=.34, ends=()):
        """Balcony or landing slab with its front edge at y1."""
        top, low = z + .02, z + .02 - thick
        self.face("deck", [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)])
        self.face("shade", [(x0, y1, low), (x1, y1, low), (x1, y0, low), (x0, y0, low)])
        self.face("trim", [(x1, y1, low), (x0, y1, low), (x0, y1, top), (x1, y1, top)])
        if 1 in ends:
            self.face("trim", [(x1, y0, low), (x1, y1, low), (x1, y1, top), (x1, y0, top)])

    def roof(self, a, b, c, d, columns=1, rows=1):
        """Shingled slope: a-b along the eave, d-c along the ridge."""
        mix = lambda p, q, t: tuple(p[k] + (q[k] - p[k]) * t for k in range(3))
        for i in range(columns):
            for j in range(rows):
                self.face("shingle", [mix(mix(a, b, s / columns), mix(d, c, s / columns), t / rows)
                                      for s, t in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])

    def eave(self, a, b, inward, drop=.2):
        """Fascia below an eave, and the soffit back to the wall."""
        A, B = ((*p[:2], p[2] - drop) for p in (a, b))
        self.face("trim", [A, B, b, a])
        c, d = ((p[0] + inward[0], p[1] + inward[1], p[2]) for p in (A, B))
        self.face("soffit", [B, A, c, d])

    def flight(self, x0, x1, y0, y1, z0, z1):
        """Open stair flight from y0 to y1, drawn as treads, risers, a sloping underside and a rail."""
        steps = max(2, round((z1 - z0) / .19))
        rise, run = (z1 - z0) / steps, (y1 - y0) / steps
        for i in range(steps):
            y, z = y0 + run * i, z0 + rise * i
            riser = [(x0, y, z), (x1, y, z), (x1, y, z + rise), (x0, y, z + rise)]
            tread = [(x0, y, z + rise), (x1, y, z + rise), (x1, y + run, z + rise), (x0, y + run, z + rise)]
            if run < 0:  # climbing away from the front: seen from +y
                riser, tread = riser[::-1], tread[::-1]
            self.face("step", riser)
            self.face("deck", tread)
        for x, out in ((x0, -1), (x1, 1)):
            side = [(x, y0, z0 - .2), (x, y1, z1 - .2), (x, y1, z1 + .02), (x, y0, z0 + .02)]
            bar = [(x, p[1], p[2] + (.9 if k < 2 else .74)) for k, p in enumerate(side)]
            bar[0], bar[1] = (x, y0, z0 + .84), (x, y1, z1 + .84)
            bar[2], bar[3] = (x, y1, z1 + .92), (x, y0, z0 + .92)
            for quad in (side, bar):
                self.face("rail", quad if (out > 0) == (run > 0) else quad[::-1])
        under = [(x0, y0, z0 - .2), (x1, y0, z0 - .2), (x1, y1, z1 - .2), (x0, y1, z1 - .2)]
        self.face("shade", under[::-1] if run > 0 else under)

    def vent(self, x, y, z, radius):
        """Round louvred gable vent: a raised ring and a slatted disc."""
        ring = [(math.cos(i * math.tau / 10), math.sin(i * math.tau / 10)) for i in range(10)]
        self.face("ring", [(x - radius * 1.3 * c, y + .05, z + radius * 1.3 * s) for c, s in ring],
                  [(.5 + .5 * c, .5 + .5 * s) for c, s in ring])
        self.face("louvre", [(x - radius * c, y + .07, z + radius * s) for c, s in ring],
                  [(.5 + .5 * c, .5 + .5 * s) for c, s in ring])


def quarter(q):
    main = lambda y: RIDGE + .15 - .382 * y      # long roof; the stair roof continues its slope
    lifted = lambda y: RIDGE + 1.0 - .372 * y    # over the balconies beside the stair
    corner = lambda y: RIDGE + 1.12 - .372 * y   # over the corner balcony
    gable = .667

    # End wing
    wing = main(7.25) - .1
    q.windows((22.6, 0), (22.6, 6.95), BASE, wing, "brick", [(2.6, 3.75)], size=2.9)
    q.windows((22.6, 6.95), (18.9, 6.95), BASE, wing, "brick", [(1.1, 2.3)], size=2.9)
    eave = main(7.25)
    q.roof((22.9, 7.25, eave), (14.6, 7.25, eave), (14.6, 0, RIDGE - .3), (19.45, 0, RIDGE - .3), 2, 2)
    q.roof((22.9, 0, eave), (22.9, 7.25, eave), (19.45, 0, RIDGE - .3), (19.45, 0, RIDGE - .3), 2, 1)
    q.eave((22.9, 7.25, eave), (18.9, 7.25, eave), (0, -.3))
    q.eave((22.9, 0, eave), (22.9, 7.25, eave), (-.3, 0))

    # Corner balconies between the wing and the brick gable
    q.wall((18.9, 6.95), (15.5, 6.95), BASE, EAVE + 0.55, "stucco")
    for floor in range(3):
        z = floor * STOREY
        q.face("slider", [(17.95, 6.98, z + .04), (16.05, 6.98, z + .04), (16.05, 6.98, z + 2.1), (17.95, 6.98, z + 2.1)])
        if floor:
            q.deck(15.5, 18.9, 6.95, 9.55, z, ends=(1,))
        q.rail((18.4, 9.5), (15.5, 9.5), z)
        q.rail((18.85, 6.98), (18.85, 9.1), z)
    q.deck(15.5, 18.9, 6.95, 9.55, 0, thick=1.4, ends=(1,))
    post = [(18.9, 9.55), (18.4, 9.55), (18.4, 9.1), (18.9, 9.1)]
    for a, b in zip(post, post[1:] + post[:1]):
        q.wall(a, b, BASE, 7.6, "stucco")
    q.wall((18.9, 9.55), (15.5, 9.55), EAVE - 0.35, EAVE + 0.01, "stucco")
    q.wall((18.9, 6.95), (18.9, 9.55), EAVE - 0.35, EAVE + 0.95, "stucco", top=EAVE + 0.01)
    q.face("soffit", [(15.5, 9.55, EAVE - .3), (18.9, 9.55, EAVE - .3), (18.9, 6.95, EAVE - .3), (15.5, 6.95, EAVE - .3)])
    q.roof((19.15, 9.95, corner(9.95)), (15.3, 9.95, corner(9.95)), (15.3, 7.3, corner(7.3)), (19.15, 7.3, corner(7.3)))
    q.eave((19.15, 9.95, corner(9.95)), (15.5, 9.95, corner(9.95)), (0, -.4))
    q.face("trim", [(19.15, 7.3, corner(7.3) - .2), (19.15, 9.95, corner(9.95) - .2),
                    (19.15, 9.95, corner(9.95)), (19.15, 7.3, corner(7.3))])

    # Brick block with its gable, and the higher gable behind it
    brow = RIDGE - .9 - gable * 2.45
    q.wall((15.5, 6.95), (15.5, 9.55), BASE, EAVE + 0.1, "brick", size=2.9)
    q.windows((15.5, 9.55), (10.9, 9.55), BASE, brow, "brick", [(1.65, 2.85)], size=2.9)
    q.wall((10.9, 7.4), (10.9, 9.55), EAVE - 1.85, EAVE + 0.1, "brick", size=2.9)
    for ridge, z, half, y0, y1 in ((13.2, RIDGE - .9, 2.75, 7.2, 9.85), (14.65, RIDGE + .12, 4.3, 0, 7.75)):
        low, face = z - gable * half, y1 - .3
        q.roof((ridge + half, y1, low), (ridge + half, y0, low), (ridge, y0, z), (ridge, y1, z), 2 if y0 == 0 else 1)
        q.roof((ridge - half, y0, low), (ridge - half, y1, low), (ridge, y1, z), (ridge, y0, z), 2 if y0 == 0 else 1)
        inner = half - .3
        q.face("stucco", [(ridge + inner, face, z - gable * inner), (ridge - inner, face, z - gable * inner), (ridge, face, z)],
               [(0, 0), (1, 0), (.5, .5)])
        for s in (1, -1):  # rake boards
            rake = [(ridge + s * half, y1, low - .2), (ridge, y1, z - .2), (ridge, y1, z), (ridge + s * half, y1, low)]
            back = [(ridge + s * half, face, low - .2), (ridge, face, z - .2), rake[1], rake[0]]
            q.face("trim", rake if s > 0 else rake[::-1])
            q.face("soffit", back if s > 0 else back[::-1])
        q.vent(ridge, face, z - 1.02, .36 if y0 else .42)
    q.face("trim", [(15.65, 9.6, brow - .1), (10.75, 9.6, brow - .1), (10.75, 9.6, brow + .1), (15.65, 9.6, brow + .1)])

    # Stair opening between two brick piers
    head = main(10.85) - .3
    back = 4.7
    q.wall((10.9, 9.55), (10.9, 10.85), BASE, main(9.55) - .1, "brick", size=2.9, top=head + .2)
    q.wall((10.9, 10.85), (10.35, 10.85), BASE, head, "brick", size=2.9)
    q.wall((7.65, 10.85), (7.1, 10.85), BASE, head, "brick", size=2.9)
    q.wall((7.1, 10.85), (7.1, 9.4), BASE, head + .2, "brick", size=2.9, top=main(9.4) - .1)
    q.wall((10.35, 10.85), (10.35, back), BASE, head, "stucco", top=main(back) - .2)
    q.wall((10.35, back), (7.65, back), BASE, main(back) - .2, "stucco")
    q.wall((7.65, back), (7.65, 10.85), BASE, main(back) - .2, "stucco", top=head)
    q.face("shade", [(7.65, 10.85, head), (10.35, 10.85, head), (10.35, back, main(back) - .2), (7.65, back, main(back) - .2)])
    q.deck(7.65, 10.35, back, 11.0, 0, thick=1.4)
    for floor in (1, 2):
        q.deck(7.65, 10.35, back, 6.3, floor * STOREY)
    q.rail((9.0, 6.3), (7.65, 6.3), 2 * STOREY)
    for floor in range(3):
        z = floor * STOREY
        q.face("door", [(9.45, back + .03, z + .03), (8.55, back + .03, z + .03), (8.55, back + .03, z + 2.1), (9.45, back + .03, z + 2.1)])
    q.flight(9.05, 10.3, 10.45, 6.3, 0, STOREY)
    q.flight(7.7, 8.95, 6.3, 8.6, STOREY, 1.5 * STOREY)
    q.deck(7.65, 10.35, 8.6, 10.8, 1.5 * STOREY, thick=.3)
    q.rail((10.35, 10.82), (7.65, 10.82), 1.5 * STOREY)
    q.flight(9.05, 10.3, 8.6, 6.3, 1.5 * STOREY, 2 * STOREY)
    q.roof((11.15, 11.2, main(11.2)), (6.85, 11.2, main(11.2)), (6.85, 7.4, main(7.4)), (11.15, 7.4, main(7.4)))
    q.eave((11.15, 11.2, main(11.2)), (6.85, 11.2, main(11.2)), (0, -.35))
    for x, s in ((11.15, 1), (6.85, -1)):
        rake = [(x, 9.4, main(9.4) - .2), (x, 11.2, main(11.2) - .2), (x, 11.2, main(11.2)), (x, 9.4, main(9.4))]
        q.face("trim", rake if s > 0 else rake[::-1])

    # Stucco block with inner balconies
    cheek = lifted(7.5) - .1
    q.wall((7.1, 7.7), (5.0, 7.7), BASE, EAVE + 0.05, "stucco")
    q.wall((5.0, 7.7), (5.0, 9.4), BASE, EAVE + 0.05, "stucco")
    q.wall((5.0, 9.4), (2.85, 9.4), BASE, EAVE + 0.05, "stucco")
    q.wall((2.85, 9.4), (2.85, 7.4), BASE, EAVE + 0.05, "stucco", top=cheek)
    q.wall((7.1, 7.0), (7.1, 9.4), EAVE - 1.45, cheek, "stucco", top=EAVE + 0.05)
    q.wall((7.1, 9.4), (5.0, 9.4), EAVE - 0.35, EAVE + 0.05, "stucco")
    q.face("soffit", [(5.0, 9.4, EAVE - .3), (7.1, 9.4, EAVE - .3), (7.1, 7.7, EAVE - .3), (5.0, 7.7, EAVE - .3)])
    q.wall((7.1, 9.4), (7.1, 7.7), BASE, EAVE - 0.25, "stucco")
    for floor in range(3):
        z = floor * STOREY
        q.face("slider", [(6.95, 7.73, z + .04), (5.15, 7.73, z + .04), (5.15, 7.73, z + 2.1), (6.95, 7.73, z + 2.1)])
        if floor:
            q.deck(5.0, 7.1, 7.7, 9.4, z)
        q.rail((7.1, 9.36), (5.0, 9.36), z)
    q.deck(5.0, 7.1, 7.7, 9.4, 0, thick=1.4)
    apex = (5.0, 2.7, main(2.7) + .02)
    left, right = (2.55, 7.5, lifted(7.5)), (7.4, 7.5, lifted(7.5))
    el, er = (2.55, 9.8, lifted(9.8)), (7.4, 9.8, lifted(9.8))
    q.roof(er, el, left, right)
    q.face("shingle", [right, left, apex], [(0, 0), (1, 0), (.5, 1)])
    q.face("shingle", [left, (1.9, 7.5, main(7.5)), apex], [(0, 0), (.3, 0), (1, 1)])
    q.face("shingle", [(8.1, 7.5, main(7.5)), right, apex], [(0, 0), (.3, 0), (1, 1)])
    q.eave(er, el, (0, -.4))
    for x, s in ((2.55, -1), (7.4, 1)):
        rake = [(x, 7.4, lifted(7.4) - .2), (x, 9.8, lifted(9.8) - .2), (x, 9.8, lifted(9.8)), (x, 7.4, lifted(7.4))]
        q.face("trim", rake if s > 0 else rake[::-1])

    # Recessed middle
    q.windows((2.85, 7.4), (0, 7.4), BASE, EAVE - .05, "stucco", [(.95, 1.95)])
    q.roof((14.65, 7.8, main(7.8)), (0, 7.8, main(7.8)), (0, 0, main(0)), (14.65, 0, main(0)), 3, 2)
    q.eave((2.85, 7.8, main(7.8)), (0, 7.8, main(7.8)), (0, -.4))

    # Collision: the walls, the piers and the stair
    s = q.m.solids

    def solid(x0, x1, y0, y1, z0, z1):
        ring = [q.at(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        ring = [[round(v, 3) for v in p] for p in (ring[::-1] if q.flip else ring)]
        s["rings"].append(ring)
        s["ringLevels"].append([z0, z1])

    foot = BASE + .4
    solid(0, 2.85, 0, 7.4, foot, EAVE)
    solid(2.85, 5.0, 0, 9.4, foot, EAVE)
    solid(5.0, 7.65, 0, 9.4, foot, EAVE)
    solid(7.1, 7.65, 9.4, 10.85, foot, head)
    solid(7.65, 10.35, 0, back, foot, EAVE)
    solid(9.05, 10.35, back, 10.3, foot, 1.4)
    solid(10.35, 15.5, 0, 9.55, foot, EAVE)
    solid(10.35, 10.9, 9.55, 10.85, foot, head)
    solid(15.5, 18.9, 0, 9.55, foot, EAVE)
    solid(18.9, 22.6, 0, 6.95, foot, EAVE)


def walk_up(m):
    place = m.recipe["place"]
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, place, sx, sy)
            quarter(q)
            # The number stands on every side, larger than the real plate so a driver can read it.
            spots = [((14.8, 9.55), (14.8, 10.55))] + ([((22.6, 0), (23.6, 0))] if sy > 0 else [])
            for p, out in spots:
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(1.5 * STOREY + .45), 1.1)])


FORMS = {"village_walk_up": walk_up}

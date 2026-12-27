"""University Village walk-up apartments, shared designs placed on several buildings.

Phase 2 shape (`walk_up`): the average of six Phase 2 buildings in the USGS laser scan, which agree to about 10 cm.
Openings and finishes: the owner's confirmed photo of building 19 (web photo 15). The photo shows
one long side; the scan shows the same roof on all four quarters, so each quarter repeats it. The
end walls are not in the photo and are unverified.

Phase 3 (`winged`): the same method, from buildings 24, 25, 27, 29, 30 and 31 in the scan and the
owner's confirmed web photo 16, which looks along one long side from the end block. The stairs,
the outer corners and the end walls are out of its view and unverified.

Phase 8 (`pavilions`): the scan of buildings 53 to 67 and the owner's confirmed web photo 47 of
building 53, which shows one long side. Three gabled pavilions are joined by roofed stair passages,
where the mapped footpaths go through. The end walls and the far side repeat the photographed side.

Phases 4 to 6 (`gabled`): the average of eight buildings in the scan (33, 34, 39, 43, 44, 45, 49, 50),
and of 35, 38, 46 and 48 for the longer size with four crossing gables.
No photo of this type is known. The owner says the whole village shares one look, so its finishes and
openings follow the confirmed photos of buildings 19 and 53. The stairs follow the mapped footpaths.

Phase 1 (`steep`): the average of buildings 3, 7, 8, 9 and 12 in the scan, which agree to about 25 cm.
A steep roof falls to second-floor level on both sides, and a broad gable crosses it over each stair
passage. The village aerial (reference 21, top middle) shows the long side and an end: stucco gables with balconies
on both sides of a tall opening, and brick elsewhere with slim windows. The middle link and the stairs are not visible.

Phase 1, short (`tall`): the average of buildings 4 and 6 in the scan. A tall middle block, a lower link
with a stair passage on each side, and gabled wings at the ends. No photo of this type is known either.

Buildings 17 and 18 (`compact`): their average in the scan. A raised middle, stair roofs reaching forward on
both sides, small crossing gables and hipped ends. No photo is known.

Buildings 14 and 22 (`offset`): their average in the scan. Two storeys; two equal halves, one the other turned
by 180 degrees, meet at an open passage where the mapped footpath crosses. No photo is known.

Buildings 2, 5, 10 and 11 (`square`): their average in the scan, the same in all four quarters. Two storeys; a long
ridge whose ends stand above the wings as plain gabled boxes, a wide gabled wing at each corner and a smaller gabled
bay before it. The village aerial (reference 21, right edge) shows one end; the long sides have no photo.
Building 11 has its north side from the owner's photos 1 and 2: open balconies
under the front gables, and between them two walkway bays either side of a stair. Its south side repeats that,
turned by 180 degrees, and is unverified. So do 2, 5 and 10, whose mapped outlines match it to 93-97 %.

Clubhouses (`club_...`): one storey, each drawn on its own from its photo and the scan.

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
        self.dx = 0                                          # moves the parts outwards, metres
        self.pickets = .2                                    # spacing in railings, metres
        self.edge = "trim"                                   # finish of roof edges

    def at(self, x, y):
        x, y, u = (x + self.dx) * self.sx, y * self.sy, self.u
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

    def windows(self, a, b, z0, z1, tile, spans, sill=.78, head=2.2, depth=.13, size=4.0, storey=STOREY, floors=3):
        """Wall with one sunk window per span and storey."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t, d=0: (a[0] + u[0] * t - u[1] * d, a[1] + u[1] * t + u[0] * d)
        z = z0
        for floor in range(floors):
            lo, hi = floor * storey + sill, floor * storey + head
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

    def plain_window(self, a, b, t, width, z, tile="window", height=1.42):
        """Window in a raised surround, centred t metres from a: four triangles, no cut in the wall."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t, out: (a[0] + u[0] * t + u[1] * out, a[1] + u[1] * t - u[0] * out)
        for grow, out, finish in ((.09, .05, "trim"), (0, .1, tile)):
            p, q = at(t - width / 2 - grow, out), at(t + width / 2 + grow, out)
            self.face(finish, [(*p, z - grow), (*q, z - grow), (*q, z + height + grow), (*p, z + height + grow)])

    def rail(self, a, b, z, height=1.05):
        """Balcony railing: flat pickets facing out between two rails."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t: (a[0] + u[0] * t, a[1] + u[1] * t)
        for lo, hi in ((.08, .13), (height - .06, height)):
            self.face("rail", [(*a, z + lo), (*b, z + lo), (*b, z + hi), (*a, z + hi)])
        count = round(length / self.pickets)
        for i in range(1, count):
            p, q = at(length * i / count - .014), at(length * i / count + .014)
            self.face("rail", [(*p, z + .13), (*q, z + .13), (*q, z + height - .06), (*p, z + height - .06)])

    def deck(self, x0, x1, y0, y1, z, thick=.34, ends=(), under=True):
        """Balcony or landing slab with its front edge at y1."""
        top, low = z + .02, z + .02 - thick
        self.face("deck", [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)])
        if under:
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

    def shingles(self, axis, points, along=4.6, up=4.4):
        """Flat roof piece with shingles at real scale. `axis` is the one its eave runs on (0 = x, 1 = y)."""
        run = max(points, key=lambda p: p[2]), min(points, key=lambda p: p[2])
        across = run[1][1 - axis] - run[0][1 - axis]
        steep = math.hypot(1, (run[0][2] - run[1][2]) / across) * (1 if across < 0 else -1)
        flat = [(p[axis] / along, p[1 - axis] * steep / up, p) for p in points]

        def cut(shape, k, at, sign):                         # the part of a polygon on one side of a line
            out = []
            for i, b in enumerate(shape):
                a = shape[i - 1]
                da, db = (a[k] - at) * sign, (b[k] - at) * sign
                if da * db < 0:
                    t = da / (da - db)
                    out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                                tuple(m + (n - m) * t for m, n in zip(a[2], b[2]))))
                if db >= 0:
                    out.append(b)
            return out

        lo = [min(f[k] for f in flat) for k in (0, 1)]
        count = [max(1, math.ceil(max(f[k] for f in flat) - lo[k] - .02)) for k in (0, 1)]
        for i in range(count[0]):
            for j in range(count[1]):
                piece = flat
                for k, n in ((0, i), (1, j)):
                    piece = cut(piece, k, lo[k] + n, 1)
                    if n < count[k] - 1:
                        piece = cut(piece, k, lo[k] + n + 1, -1)
                if len(piece) > 2:
                    self.face("shingle", [f[2] for f in piece],
                              [(min(1, max(0, f[0] - lo[0] - i)), min(1, max(0, f[1] - lo[1] - j))) for f in piece])

    def eave(self, a, b, inward, drop=.2):
        """Fascia below an eave, and the soffit back to the wall."""
        A, B = ((*p[:2], p[2] - drop) for p in (a, b))
        self.face(self.edge, [A, B, b, a])
        c, d = ((p[0] + inward[0], p[1] + inward[1], p[2]) for p in (A, B))
        self.face("soffit", [B, A, c, d])

    def flight(self, x0, x1, y0, y1, z0, z1, rise=.19):
        """Open stair flight from y0 to y1, drawn as treads, risers, a sloping underside and a rail."""
        steps = max(2, round((z1 - z0) / rise))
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
    solid = lambda *box: block_solid(q, *box)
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


def wings(q, v):
    """Quarter of the Phase 3 type: a three-storey middle with paired gables between two-storey wings.

    `v` holds the lengths that differ between its two sizes.
    """
    storey, top = 2.75, v["ridge"]
    low = top - v["drop"]                       # ridge of the wings
    main = lambda y: top + .05 - .37 * y
    wing = lambda y: low + .05 - .38 * y
    end, waist, jog, stair, block = v["end"], v["waist"], v["jog"], v["stair"], v["block"]
    face, cross = block + 3.3, v["cross"]       # brick projection, wing cross ridge
    outer = v["outer"]
    brick = lambda a, b, z1, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1, z0=BASE, **k: q.wall(a, b, z0, z1, "stucco", **k)

    def windows(a, b, t, width=1.1, floors=2):
        for floor in range(floors):
            q.plain_window(a, b, t, width, floor * storey + .8)

    # Three-storey middle: brick bay under a gable, then stucco
    bay = 5.2
    brick((bay, 7.0), (1.9, 7.0), main(7.0) - .1)
    windows((bay, 7.0), (1.9, 7.0), 1.75, 1.5, 3)
    if waist < 7:
        brick((bay, waist), (bay, 7.0), main(waist) - .1, top=main(7.0) - .1)
    stucco((end, waist), (bay, waist), main(waist) - .1)
    windows((end, waist), (bay, waist), end - bay - .85, .95, 3)
    q.face("stucco", [(end, 0, low - 1), (end, waist, wing(waist) - .6), (end, waist, main(waist) - .1), (end, 0, top - .05)],
           [(0, 0), (1, .1), (1, .5), (0, 1)])
    q.roof((end + .2, waist + .35, main(waist + .35)), (0, waist + .35, main(waist + .35)), (0, 0, main(0)),
           (end + .2, 0, main(0)), 2, 1)
    q.eave((end + .2, waist + .35, main(waist + .35)), (bay, waist + .35, main(waist + .35)), (0, -.35))
    q.face("trim", [(end + .2, 0, main(0) - .22), (end + .2, waist + .35, main(waist + .35) - .22),
                    (end + .2, waist + .35, main(waist + .35)), (end + .2, 0, main(0))])
    if waist < 7:
        q.roof((bay + .2, 7.35, main(7.35)), (0, 7.35, main(7.35)), (0, waist, main(waist)), (bay + .2, waist, main(waist)))
    peak, half = top - v["dip"], 2.05
    gable = lambda t: peak - .62 * abs(t)
    q.roof((3.35 + half, 7.45, gable(half)), (3.35 + half, 2.2, gable(half)), (3.35, 2.2, peak), (3.35, 7.45, peak))
    q.roof((3.35 - half, 2.2, gable(half)), (3.35 - half, 7.45, gable(half)), (3.35, 7.45, peak), (3.35, 2.2, peak))
    q.face("stucco", [(5.2, 7.06, main(7) - .12), (1.5, 7.06, main(7) - .12), (1.5, 7.06, gable(1.85)), (3.35, 7.06, peak),
                      (5.2, 7.06, gable(1.85))], [(0, 0), (.6, 0), (.6, .1), (.3, .4), (0, .1)])
    for t in (1, -1):
        rake = [(3.35 + t * half, 7.45, gable(half) - .18), (3.35, 7.45, peak - .18), (3.35, 7.45, peak), (3.35 + t * half, 7.45, gable(half))]
        back = [(3.35 + t * half, 7.06, gable(half) - .18), (3.35, 7.06, peak - .18), rake[1], rake[0]]
        q.face("trim", rake if t > 0 else rake[::-1])
        q.face("soffit", back if t > 0 else back[::-1])
    q.vent(3.35, 7.06, peak - .8, .3)

    # Two-storey wing: stucco beside the middle, then brick up to the stair
    stucco((jog, waist), (end, waist), wing(waist) - .1)
    windows((jog, waist), (end, waist), .8, .95)
    if waist < 7.2:
        brick((jog, 7.2), (jog, waist), wing(7.2) - .1, top=wing(waist) - .1)
    brick((stair, 7.2), (jog, 7.2), wing(7.2) - .1)
    windows((stair, 7.2), (jog, 7.2), (stair - jog) / 2)
    if waist < 7:
        q.roof((jog, waist + .35, wing(waist + .35)), (end, waist + .35, wing(waist + .35)), (end, 0, low), (jog, 0, low))
        q.eave((jog, waist + .35, wing(waist + .35)), (end, waist + .35, wing(waist + .35)), (0, -.35))
        q.roof((cross, 7.55, wing(7.55)), (jog - .2, 7.55, wing(7.55)), (jog - .2, 0, low), (cross, 0, low), 2, 1)
    else:
        q.roof((cross, 7.55, wing(7.55)), (end, 7.55, wing(7.55)), (end, 0, low), (cross, 0, low), 3, 1)
    q.eave((stair, 7.55, wing(7.55)), (jog - .2 if waist < 7 else end, 7.55, wing(7.55)), (0, -.35))

    # Stair to the upper floor, behind stucco posts
    back, front = 4.4, 9.4
    head = wing(front) - .25
    post = stair + .35
    stucco((stair, front), (stair, 7.2), head + .15, top=wing(7.2) - .1)
    stucco((post, front), (stair, front), head + .1)
    stucco((post, back), (post, front), wing(back) - .3, top=head)
    stucco((block, back), (post, back), wing(back) - .3)
    stucco((block, front), (block, back), head, top=wing(back) - .3)
    q.face("shade", [(post, front, head), (block, front, head), (block, back, wing(back) - .3), (post, back, wing(back) - .3)])
    q.deck(post, block, back, front - .02, 0, thick=1.4)
    q.deck(post, block, back, 5.6, storey)
    q.rail((block - 1.15, 5.6), (post, 5.6), storey)
    q.flight(block - 1.12, block - .06, 9.1, 5.6, 0, storey)
    for z in (0, storey):
        q.face("door", [(post + 1.05, back + .03, z + .03), (post + .15, back + .03, z + .03),
                        (post + .15, back + .03, z + 2.1), (post + 1.05, back + .03, z + 2.1)])
    q.roof((block, 9.75, wing(9.75)), (stair - .2, 9.75, wing(9.75)), (stair - .2, 7.4, wing(7.4)), (block, 7.4, wing(7.4)))
    q.eave((block, 9.75, wing(9.75)), (stair - .2, 9.75, wing(9.75)), (0, -.35))
    q.face("trim", [(stair - .2, 9.75, wing(9.75) - .2), (stair - .2, 7.4, wing(7.4) - .2),
                    (stair - .2, 7.4, wing(7.4)), (stair - .2, 9.75, wing(9.75))])

    # End block: stucco, a blank brick projection, and the outer corner
    eave = low - 2.62
    wall = eave - .02
    stucco((block, 11.7), (block, front - .1), wall)
    stucco((face, 11.7), (block, 11.7), wall)
    windows((face, 11.7), (block, 11.7), .75)
    brick((face, 12.4), (face, 11.7), wall)
    brick((face + 4, 12.4), (face, 12.4), wall)
    brick((face + 4, 11.7), (face + 4, 12.4), wall)
    stucco((outer, 11.7), (face + 4, 11.7), wall)
    windows((outer, 11.7), (face + 4, 11.7), (outer - face - 4) / 2)
    brick((outer, 6.6), (outer, 11.7), wall)
    windows((outer, 6.6), (outer, 11.7), 2.55)
    notch, tip = outer - 2.1, outer - 1.0
    stucco((notch, 6.6), (outer, 6.6), wall)
    stucco((notch, 3.8), (notch, 6.6), wall)
    brick((tip, 3.8), (notch, 3.8), wall)
    brick((tip, 0), (tip, 3.8), wall)
    windows((tip, 0), (tip, 3.8), 2.3)

    ridge = low - .02
    reach = cross - block + .3                  # the roof overhangs the stair side by 30 cm
    inner, far = cross - reach, cross + reach
    hip = 12.0 - reach
    q.roof((inner, 12.0, eave), (inner, 0, eave), (cross, 0, ridge), (cross, hip, ridge), 2, 1)
    q.roof((far, 0, eave), (far, 12.0, eave), (cross, hip, ridge), (cross, 0, ridge), 2, 1)
    q.face("shingle", [(far, 12.0, eave), (inner, 12.0, eave), (cross, hip, ridge)], [(0, 0), (1, 0), (.5, .6)])
    q.roof((face + 4.3, 12.75, eave - .1), (face - .3, 12.75, eave - .1), (face - .3, 11.4, eave + .36), (face + 4.3, 11.4, eave + .36))
    # lower ridge over the outer corner
    crown, mid = eave + 1.62, 9.15
    tail = outer + .3 - 2.7
    q.roof((outer + .3, 12.0, eave), (cross, 12.0, eave), (cross, mid, crown), (tail, mid, crown), 2, 1)
    q.roof((cross, 6.3, eave), (outer + .3, 6.3, eave), (tail, mid, crown), (cross, mid, crown), 2, 1)
    q.face("shingle", [(outer + .3, 6.3, eave), (outer + .3, 12.0, eave), (tail, mid, crown)], [(0, 0), (1, 0), (.5, .6)])
    # gable end on the long ridge
    side = lambda y: low - .12 - .6 * y
    q.roof((tip + .3, 4.15, side(4.15)), (cross, 4.15, side(4.15)), (cross, 0, side(0)), (tip + .3, 0, side(0)), 2, 1)
    q.face("stucco", [(tip + .02, 0, wall - .2), (tip + .02, 3.8, wall - .2), (tip + .02, 3.8, side(3.8)), (tip + .02, 0, side(0))],
           [(0, 0), (.9, 0), (.9, .05), (0, .6)])
    q.face("trim", [(tip + .3, 0, side(0) - .2), (tip + .3, 4.15, side(4.15) - .2), (tip + .3, 4.15, side(4.15)), (tip + .3, 0, side(0))])
    q.eave((block + 3, 12.0, eave), (block - .3, 12.0, eave), (0, -.3))
    q.eave((face + 4.3, 12.75, eave - .1), (face - .3, 12.75, eave - .1), (0, -.35))
    q.eave((outer + .3, 12.0, eave), (face + 4.3, 12.0, eave), (0, -.3))
    q.eave((outer + .3, 6.3, eave), (outer + .3, 12.0, eave), (-.3, 0))
    q.eave((block - .3, 12.0, eave), (block - .3, 9.6, eave), (.3, 0))

    def solid(x0, x1, y0, y1, z1, z0=BASE + .4):
        block_solid(q, x0, x1, y0, y1, z0, z1)

    solid(0, 1.9, 0, 3.4, 7.8)
    solid(1.9, bay, 0, 7.0, 7.8)
    solid(1.55, 1.9, 7.0, 9.2, 6.8)
    if waist < 7:
        solid(bay, jog, 0, waist, wall)
    solid(jog if waist < 7 else bay, stair, 0, 7.2, wall)
    solid(stair, post, 0, front, wall)
    solid(post, block, 0, back, wall)
    solid(block - 1.15, block, back, 8.9, 1.4)
    solid(block, face, 0, 11.7, wall)
    solid(face, face + 4, 0, 12.4, wall)
    solid(face + 4, outer, 6.6, 11.7, wall)
    solid(face + 4, max(face + 4.1, notch), 3.8, 6.6, wall)
    solid(face + 4, tip, 0, 3.8, wall)


def middle_stair(q, v):
    """Open stair in the middle of a long side, drawn across the centre line."""
    storey, top = 2.75, v["ridge"]
    main = lambda y: top + .05 - .37 * y
    back, front = 3.4, 9.2
    head = main(front) - .3
    for x, s in ((1.55, -1), (-1.55, 1)):
        a, b = (x, front), (x, back)
        ends = (a, b, head, main(back) - .3) if s < 0 else (b, a, main(back) - .3, head)
        q.wall(ends[0], ends[1], BASE, ends[2], "stucco", top=ends[3])
        out = -s * 1.9
        a, b = (out, 7.0), (out, front)
        ends = (a, b, main(7) - .1, head + .15) if s < 0 else (b, a, head + .15, main(7) - .1)
        q.wall(ends[0], ends[1], BASE, ends[2], "stucco", top=ends[3])
        q.wall((max(x, out), front), (min(x, out), front), BASE, head + .1, "stucco")
    q.wall((1.55, back), (-1.55, back), BASE, main(back) - .3, "stucco")
    q.face("shade", [(-1.55, front, head), (1.55, front, head), (1.55, back, main(back) - .3), (-1.55, back, main(back) - .3)])
    q.deck(-1.55, 1.55, back, front - .02, 0, thick=1.4)
    for floor in (1, 2):
        q.deck(-1.55, 1.55, back, 4.8, floor * storey)
        q.rail((-.05, 4.8), (-1.5, 4.8), floor * storey)
    for floor in range(3):
        z = floor * storey
        q.face("door", [(-.3, back + .03, z + .03), (-1.2, back + .03, z + .03), (-1.2, back + .03, z + 2.1), (-.3, back + .03, z + 2.1)])
    q.flight(.1, 1.45, 8.7, 4.8, 0, storey)
    q.flight(-1.45, -.1, 4.8, 7.6, storey, 1.5 * storey)
    q.deck(-1.55, 1.55, 7.6, 9.75, 1.5 * storey, thick=.3)
    q.rail((1.55, 9.7), (-1.55, 9.7), 1.5 * storey)
    q.flight(.1, 1.45, 7.6, 4.8, 1.5 * storey, 2 * storey)
    q.roof((2.1, 9.55, main(9.55)), (-2.1, 9.55, main(9.55)), (-2.1, 6.9, main(6.9)), (2.1, 6.9, main(6.9)))
    q.eave((2.1, 9.55, main(9.55)), (-2.1, 9.55, main(9.55)), (0, -.35))
    for x, s in ((2.1, 1), (-2.1, -1)):
        rake = [(x, 7.2, main(7.2) - .2), (x, 9.55, main(9.55) - .2), (x, 9.55, main(9.55)), (x, 7.2, main(7.2))]
        q.face("trim", rake if s > 0 else rake[::-1])
    block_solid(q, 0, 1.5, 3.4, 8.6, BASE + .4, 1.4)


def block_solid(q, x0, x1, y0, y1, z0, z1):
    ring = [q.at(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    q.m.solids["rings"].append([[round(c, 3) for c in p] for p in (ring[::-1] if q.flip else ring)])
    q.m.solids["ringLevels"].append([z0, z1])


# The two sizes in the scan: buildings 25, 27, 30 and buildings 24, 29, 31.
WINGS = {
    "stepped": {"ridge": 10.35, "drop": 2.35, "dip": .65, "end": 8.8, "waist": 5.65, "jog": 11.5, "stair": 15.1,
                "block": 17.6, "cross": 21.8, "outer": 28.2},
    "straight": {"ridge": 10.75, "drop": 2.85, "dip": 1.0, "end": 9.4, "waist": 7.0, "jog": 12.6, "stair": 16.2,
                 "block": 19.0, "cross": 23.3, "outer": 29.5},
}


def winged(m):
    place, v = m.recipe["place"], WINGS[m.recipe["size"]]
    signs = m.solids["numberSigns"] = []

    def sign(q, p, out):
        p, out = q.at(*p), q.at(*out)
        signs.append([round(c, 3) for c in (*p, out[0] - p[0], out[1] - p[1], m.level(3.9), 1.1)])

    for sy in (1, -1):
        middle_stair(Quarter(m, place, 1, sy), v)
        for sx in (1, -1):
            q = Quarter(m, place, sx, sy)
            wings(q, v)
            x = v["block"] + 5.3
            sign(q, (x, 12.4), (x, 13.4))
            if sy > 0:
                sign(q, (v["outer"] - 1.0, 0), (v["outer"], 0))


def balconies(q, x0, x1, front, back, door, window=None, storey=3.0, top=9.15, open_end=False, floors=3):
    """Set-back balconies on each floor between x0 and x1, with slab edges and railings."""
    q.wall((x1, back), (x0, back), BASE, top, "stucco", 5.4)
    beam = top - .53
    for floor in range(floors):
        z = floor * storey
        q.face("slider" if window is None else "door",
               [(door + .5, back + .03, z + .06), (door - .5, back + .03, z + .06),
                (door - .5, back + .03, z + 2.15), (door + .5, back + .03, z + 2.15)])
        if window is not None:
            q.plain_window((x1, back), (x0, back), x1 - window, 1.0, z + .75, height=1.4)
        if floor:
            q.deck(x0, x1, back, front, z + .03, thick=.42, ends=(1,) if open_end else ())
        q.rail((x1, front - .06), (x0, front - .06), z + .04)
        if open_end:
            q.rail((x1 - .04, back), (x1 - .04, front - .3), z + .04)
    q.deck(x0, x1, back, front, 0, thick=1.4, under=False)
    q.face("trim", [(x1, front, beam), (x0, front, beam), (x0, front, top), (x1, front, top)])
    q.face("shade", [(x0, front, beam), (x1, front, beam), (x1, back, beam), (x0, back, beam)])
    if open_end:                                            # beam and corner post
        q.face("trim", [(x1, back, beam), (x1, front, beam), (x1, front, top), (x1, back, top)])
        q.wall((x1, front - .35), (x1, front + .02), BASE, beam, "stucco", 12)
        q.wall((x1, front + .02), (x1 - .35, front + .02), BASE, beam, "stucco", 12)
        q.wall((x1 - .35, front + .02), (x1 - .35, front - .35), BASE, beam, "stucco", 12)


def gable(q, x, half, z, slope, y0, y1, tile, vent=0, base=None, size=4.0, both=True, top=9.15, roof=True):
    """Roof with its ridge along y at x, a gable face 30 cm behind y1, and rake boards."""
    low, face = z - slope * half, y1 - .3
    if roof:
        q.roof((x + half, y1, low), (x + half, y0, low), (x, y0, z), (x, y1, z), 1, 2)
    if both and roof:
        q.roof((x - half, y0, low), (x - half, y1, low), (x, y1, z), (x, y0, z), 1, 2)
    inner = half - .35 if base is None else (z - base) / slope
    foot = z - slope * inner
    rise = min(1, (z - foot) / size)
    if base is None:                                     # wall between the eaves and the gable
        q.wall((x + inner, face), (x - inner if both else x, face), top, foot, tile, size)
    for s in (1, -1) if both else (1,):                  # each half of the face at real brick scale
        tri = [(x + inner, face, foot), (x, face, foot), (x, face, z)]
        uv = [(0, 0), (min(1, inner / size), 0), (min(1, inner / size), rise)]
        if s < 0:
            tri = [(x, face, foot), (x - inner, face, foot), (x, face, z)]
            uv = [(0, 0), (min(1, inner / size), 0), (0, rise)]
        q.face(tile, tri, uv)
        rake = [(x + s * half, y1, low - .22), (x, y1, z - .22), (x, y1, z), (x + s * half, y1, low)]
        back = [(x + s * half, face, low - .22), (x, face, z - .22), rake[1], rake[0]]
        q.face("trim", rake if s > 0 else rake[::-1])
        q.face("soffit", back if s > 0 else back[::-1])
    if vent and (both or q.sx > 0):
        q.vent(x, face, z - 1.15, vent)


def pavilion_quarter(q, stairs, inner, middle_only=False):
    """Quarter of the Phase 8 type: half the middle pavilion, a passage, and an end pavilion.

    `inner` puts the stair beside the middle pavilion, where the mapped footpath keeps to the other side.
    `middle_only` draws just the half pavilion and half the closed link to its twin (building 59).
    """
    storey, eave, top = 3.0, 9.3, 9.15
    q.pickets = .42
    brick = lambda a, b, z0=BASE, z1=top, **k: q.wall(a, b, z0, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z0=BASE, z1=top, **k: q.wall(a, b, z0, z1, "stucco", 5.4, **k)
    sunk = dict(sill=.75, head=2.4, storey=storey)

    # Middle pavilion: a stucco gable over wide balconies, between narrow brick walls
    stucco((4.1, 11.85), (2.75, 11.85))
    stucco((4.1, 10.2), (4.1, 11.85))
    stucco((2.75, 11.85), (2.75, 9.9))
    balconies(q, 0, 2.75, 11.85, 9.9, 2.05, .85)
    q.wall((.13, 11.87), (0, 11.87), BASE, 8.62, "trim", 12)
    q.wall((.13, 11.6), (.13, 11.87), BASE, 8.62, "trim", 12)
    brick((6.25, 10.2), (4.1, 10.2))
    for floor in range(3):
        q.plain_window((6.25, 10.2), (4.1, 10.2), 1.05, 1.0, floor * storey + .8, height=1.6)
    brick((6.25, 6.1), (6.25, 10.2))
    q.roof((6.65, 0, eave - .06), (6.65, 10.6, eave - .06), (0, 5.5, 12.7), (0, 0, 12.7), 2, 2)
    q.face("shingle", [(6.65, 10.6, eave - .06), (0, 10.6, eave - .06), (0, 5.5, 12.7)], [(0, 0), (1, 0), (1, 1)])
    q.eave((6.65, 10.6, eave - .06), (4.1, 10.6, eave - .06), (0, -.4))
    q.eave((6.65, 6.1, eave - .06), (6.65, 10.6, eave - .06), (-.4, 0))
    gable(q, 0, 4.5, 11.55, .513, 6.8, 12.15, "stucco", .34, both=False)
    q.eave((4.5, 10.6, eave - .06), (4.5, 12.15, eave - .06), (-.4, 0))

    if middle_only:
        stucco((7, 6.1), (6.25, 6.1))
        q.roof((7, 6.5, eave - .05), (5.45, 6.5, eave - .05), (5.45, 0, 11.85), (7, 0, 11.85))
        q.eave((7, 6.5, eave - .05), (6.25, 6.5, eave - .05), (0, -.35))
        for box in ((0, 4.1, 0, 11.85), (4.1, 6.25, 0, 10.2), (6.25, 7, 0, 6.1)):
            block_solid(q, *box, BASE + .4, top)
        return

    # End pavilion: corner balconies, a brick front with its own gable, stucco, and the end wall
    stucco((8.95, 10.3), (8.95, 6.1))
    stucco((9.95, 10.3), (8.95, 10.3))
    stucco((9.95, 8.5), (9.95, 10.3))
    balconies(q, 9.95, 13.2, 10.3, 8.5, 11.2)
    brick((13.2, 11.35), (13.2, 8.5))
    q.windows((18.5, 11.35), (13.2, 11.35), BASE, top, "brick", [(2.1, 3.2)], size=2.9, **sunk)
    brick((18.5, 10.2), (18.5, 11.35))
    stucco((22.1, 10.2), (18.5, 10.2))
    brick((22.1, 2.6), (22.1, 10.2))
    brick((20.9, 2.6), (22.1, 2.6))
    stucco((20.9, 0), (20.9, 2.6))
    for a, b, t in (((22.1, 10.2), (18.5, 10.2), 1.8), ((22.1, 2.6), (22.1, 10.2), 3.8), ((20.9, 0), (20.9, 2.6), 1.3)):
        for floor in range(3):
            q.plain_window(a, b, t, 1.0, floor * storey + .8, height=1.6)

    ridge, pitch = 14.8, .54                                 # main roof; its gable stands behind the front
    at = lambda x: 12.7 - pitch * abs(x - ridge)
    q.roof((8.55, 8.35, at(8.55)), (8.55, 0, at(8.55)), (ridge, 0, 12.7), (ridge, 8.35, 12.7), 2, 2)
    q.roof((21.3, 0, at(21.3)), (21.3, 8.35, at(21.3)), (ridge, 8.35, 12.7), (ridge, 0, 12.7), 2, 2)
    skirt = at(8.55) + pitch * 2.35
    q.face("shingle", [(8.55, 10.7, at(8.55)), (8.55, 8.35, at(8.55)), (10.9, 8.35, skirt)], [(0, 0), (.6, 0), (.6, .6)])
    q.roof((19.6, 10.7, at(8.55)), (8.55, 10.7, at(8.55)), (10.9, 8.35, skirt), (19.6, 8.35, skirt), 2)
    gable(q, ridge, 4.05, 12.7, pitch, 7.6, 8.65, "stucco", .3, base=skirt - .1)
    q.eave((13.2, 10.7, at(8.55)), (8.55, 10.7, at(8.55)), (0, -.4))
    q.eave((8.55, 10.7, at(8.55)), (8.55, 6.1, at(8.55)), (.4, 0))
    gable(q, 15.85, 3.0, 11.2, .625, 7.8, 11.65, "brick", size=2.9)
    # small gable over each half of the end wall, its ridge running back into the main roof
    crown, slope = 10.95, .39
    low = crown - slope * 4.2
    q.roof((22.4, 10.6, low), (17.6, 10.6, low), (17.6, 6.4, crown), (22.4, 6.4, crown))
    q.roof((17.6, 2.2, low), (22.4, 2.2, low), (22.4, 6.4, crown), (17.6, 6.4, crown))
    q.face("stucco", [(22.1, 2.6, top), (22.1, 10.2, top), (22.1, 6.4, crown)], [(0, 0), (1, 0), (.5, .45)])
    for y in (2.2, 10.6):
        rake = [(22.4, y, low - .22), (22.4, 6.4, crown - .22), (22.4, 6.4, crown), (22.4, y, low)]
        q.face("trim", rake if y < 6 else rake[::-1])
    q.eave((22.4, 10.6, low), (18.5, 10.6, low), (0, -.4))
    q.eave((21.3, 0, at(21.3)), (21.3, 2.4, at(21.3)), (-.4, 0))

    # Passage between the pavilions, open from side to side under its own roof
    l, r = 6.25, 8.95
    stucco((r, 6.1), (r, 0))
    stucco((l, 0), (l, 6.1))
    q.roof((r + 2, 6.5, eave - .05), (l - .8, 6.5, eave - .05), (l - .8, 0, 11.85), (r + 2, 0, 11.85))
    q.eave((r, 6.5, eave - .05), (l, 6.5, eave - .05), (0, -.35))
    q.face("shade", [(l, 6.2, top), (r, 6.2, top), (r, 0, top), (l, 0, top)])
    q.deck(l, r, 0, 6.3, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(3):
            z = floor * storey + .03
            door = [(x, .45, z), (x, 1.4, z), (x, 1.4, z + 2.1), (x, .45, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    lane = 7.6                                               # stair on one side, walkway on the other
    s0, s1, w0, w1 = (l, lane, lane, r) if inner else (lane, r, l, lane)
    for floor in (1, 2):
        z = floor * storey
        if stairs:                                          # a landing in front lets the stair turn back
            q.deck(l, r, 0, 1.9, z)
            q.deck(w0, w1, 1.9, 6.1, z)
            q.pickets = .84                                 # inside the passage, seldom seen
            q.rail(*(((lane, 1.9), (lane, 6.1)) if inner else ((lane, 6.1), (lane, 1.9))), z)
            q.pickets = .42
            if floor == 1:
                q.deck(l, r, 6.1, 7.2, z, ends=(1,))
                q.rail((r, 7.16), (l, 7.16), z)
            else:
                q.rail((w1, 6.06), (w0, 6.06), z)
            q.flight(s0 + .05, s1 - .05, 6.05, 1.9, z - storey, z, rise=.25)
        else:
            q.deck(l, r, 0, 6.1, z)
            q.rail((r, 6.06), (l, 6.06), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(0, 4.1, 0, 11.85, foot, top)
    solid(4.1, l, 0, 10.2, foot, top)
    solid(r, 13.2, 0, 10.3, foot, top)
    solid(13.2, 18.5, 0, 11.35, foot, top)
    solid(18.5, 20.9, 0, 10.2, foot, top)
    solid(20.9, 22.1, 2.6, 10.2, foot, top)
    solid(l, r, 0, 6.1, storey - .3, storey)
    if stairs:
        solid(s0, s1, 1.9, 5.6, foot, 1.6)


def pavilions(m):
    place = m.recipe["place"]
    signs = m.solids["numberSigns"] = []
    twin = m.recipe.get("twin", 0)                          # half the distance between two middle pavilions
    along = math.radians(place[2])
    for sx in (1, -1):
        spot = [place[0] + sx * twin * math.cos(along), place[1] + sx * twin * math.sin(along), place[2]]
        for sy in (1, -1):
            if twin:
                pavilion_quarter(Quarter(m, spot, -sx, sy), False, False, True)
            q = Quarter(m, spot, sx, sy)
            pavilion_quarter(q, sy > 0, m.recipe.get("innerStair", [False, False])[sx > 0])
            for p, out in [((14.25, 11.35), (14.25, 12.35))] + ([((22.1, 4.6), (23.1, 4.6))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(4.5), 1.0)])
    if box := m.recipe.get("porch"):                        # low room against one long side, from the scan
        q = Quarter(m, place, *box[:2])
        x0, x1, y0, y1 = box[2:]
        for a, b in (((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            q.wall(a, b, BASE, 2.95, "brick", 2.9)
        q.roof((x1 + .3, y1 + .3, 2.95), (x0 - .3, y1 + .3, 2.95), (x0 - .3, y0, 3.8), (x1 + .3, y0, 3.8), 2)
        q.eave((x1 + .3, y1 + .3, 2.95), (x0 - .3, y1 + .3, 2.95), (0, -.3))
        for x, s in ((x0, -1), (x1, 1)):
            side = [(x, y0, 2.9), (x, y1, 2.9), (x, y1, 3.0), (x, y0, 3.75)]
            q.face("stucco", side if s > 0 else side[::-1])
        block_solid(q, x0, x1, y0, y1, BASE + .4, 3)


def gabled_quarter(q, stairs, long=False):
    """Quarter of the Phase 4 to 6 type: half the long body, a stair passage, and a wing with a crossing gable.

    The `long` buildings have a second crossing gable instead of the body's balconies, and everything
    from the stair outwards stands 4.05 m further from the middle.
    """
    storey, top = 2.65, 7.72
    q.pickets = .48
    brick = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "stucco", 5.4, **k)
    main = lambda y: 10.35 - .37 * y
    shed = lambda y: 7.62 - .34 * (y - 7)                    # roof over the stair

    def plain(a, b, *spots, width=1.0):
        for t in spots:
            for floor in range(3):
                q.plain_window(a, b, t, width, floor * storey + .75, height=1.5)

    if long:
        inner_wing(q, plain, main, storey, top)
        q.dx = 4.05
    else:                                                   # stucco with windows, and balconies next to the stair
        stucco((4.2, 6.85), (0, 6.85))
        plain((4.2, 6.85), (0, 6.85), 1.1, 3.0)
        stucco((4.2, 5.2), (4.2, 6.85))
        balconies(q, 4.2, 7.1, 6.85, 5.2, 5.5, storey=storey, top=top)
        stucco((7.1, 6.85), (7.1, 5.2))
        q.roof((18.65, 7.25, main(7.25)), (0, 7.25, main(7.25)), (0, 0, main(0)), (18.65, 0, main(0)), 4, 2)
        q.eave((7.1, 7.25, main(7.25)), (0, 7.25, main(7.25)), (0, -.4))
        crest, front = (5.75, 4.5, 9.3), 7.32
        a, b, c = (2.55, front, 7.7), (8.95, front, 7.7), (5.75, 2.84, 9.3)
        q.face("shingle", [b, a, crest], [(0, 0), (1, 0), (.5, .7)])
        q.face("shingle", [a, c, crest], [(0, 0), (.9, .7), (.6, .7)])
        q.face("shingle", [c, b, crest], [(.1, .7), (1, 0), (.4, .7)])

    # Wing: brick under an offset gable, balconies under a sloping roof, the crossing gable behind
    q.windows((15.2, 9.9), (10.3, 9.9), BASE, top, "brick", [(1.9, 3.0)], size=2.9, sill=.7, head=2.25, storey=storey)
    brick((15.2, 8.2), (15.2, 9.9))
    balconies(q, 15.2, 18.4, 9.88, 8.2, 16.4, storey=storey, top=top, open_end=True)
    stucco((18.4, 6.85), (18.4, 8.2))
    brick((10.3, 9.9), (10.3, 6.85))
    ridge, pitch = 14.25, .68
    at = lambda x: 10.75 - pitch * abs(x - ridge)
    near, far, eave = 9.95, 18.75, at(18.75)
    q.roof((near, 7.5, at(near)), (near, 0, at(near)), (ridge, 0, 10.75), (ridge, 7.5, 10.75), 2)
    q.roof((far, 0, eave), (far, 7.5, eave), (ridge, 7.5, 10.75), (ridge, 0, 10.75), 2)
    skirt, turn = 9.25, ridge + (10.75 - 9.25) / pitch
    q.roof((far, 10.25, eave), (12.75, 10.25, eave), (12.75, 7.5, skirt), (turn, 7.5, skirt), 2)
    q.face("shingle", [(far, 7.5, eave), (far, 10.25, eave), (turn, 7.5, skirt)], [(0, 0), (.6, 0), (0, .6)])
    gable(q, ridge, 2.6, 10.75, pitch, 7.3, 7.95, "stucco", .3, base=skirt - .1, top=top)
    gable(q, 12.75, 2.85, 9.7, pitch, 7.3, 10.25, "stucco", .3, top=top)
    q.eave((far, 10.25, eave), (15.25, 10.25, eave), (0, -.4))
    q.eave((far, 7.25, eave), (far, 10.25, eave), (-.35, 0))

    # End bay under the hipped end of the long roof, with a small gable in the middle
    side, low = 22.75, main(7.25)
    brick((22.35, 6.85), (18.4, 6.85))
    plain((22.35, 6.85), (18.4, 6.85), 1.95, width=1.1)
    brick((22.35, 2.6), (22.35, 6.85))
    stucco((22.35, 0), (22.35, 2.6))
    plain((22.35, 0), (22.35, 6.85), 1.35, 4.7)
    q.face("shingle", [(side, 7.25, low), (18.65, 7.25, low), (18.65, 0, main(0))], [(0, 0), (.9, 0), (.9, 1)])
    q.face("shingle", [(side, 0, low), (side, 7.25, low), (18.65, 0, main(0))], [(0, 0), (1, 0), (0, .9)])
    q.roof((22.85, 1.85, 8.0), (20.4, 1.85, 8.0), (20.4, 0, 9.1), (22.85, 0, 9.1))
    q.face("stucco", [(22.36, 0, 7.6), (22.36, 1.7, 7.6), (22.36, 1.7, 8.05), (22.36, 0, 9.05)], [(0, 0), (.4, 0), (.4, .1), (0, .35)])
    q.face("trim", [(22.85, 0, 8.88), (22.85, 1.85, 7.78), (22.85, 1.85, 8.0), (22.85, 0, 9.1)])
    q.eave((side, 7.25, low), (18.4, 7.25, low), (0, -.4))
    q.eave((side, 1.6, low), (side, 7.25, low), (-.4, 0))

    # Stair passage, open from side to side, with a brick pier and its own roof in front
    l, r, pier, tip = 7.1, 10.7, 7.45, 9.9
    stucco((l, 0), (l, 6.85))
    stucco((r, 6.85), (r, 0))
    stucco((10.3, 6.85), (r, 6.85))
    if not long:                                            # else the inner wing stands against it
        brick((l, tip), (l, 6.85), shed(tip) - .1, top=shed(6.85) - .1)
    brick((pier, 6.85), (pier, tip), shed(6.85) - .1, top=shed(tip) - .1)
    brick((pier, tip), (l, tip), shed(tip) - .1)
    q.roof((10.3, 10.2, shed(10.2)), (6.85, 10.2, shed(10.2)), (6.85, 6.9, shed(6.9)), (10.3, 6.9, shed(6.9)))
    q.eave((10.3, 10.2, shed(10.2)), (6.85, 10.2, shed(10.2)), (0, -.35), drop=.3)
    if not long:
        q.face("trim", [(6.85, 10.2, shed(10.2) - .3), (6.85, 7.2, shed(7.2) - .3), (6.85, 7.2, shed(7.2)), (6.85, 10.2, shed(10.2))])
    q.face("shade", [(l, tip, shed(tip) - .2), (10.3, tip, shed(tip) - .2), (10.3, 6.85, shed(6.85) - .2), (l, 6.85, shed(6.85) - .2)])
    q.face("shade", [(l, 6.85, top - .3), (r, 6.85, top - .3), (r, 0, top - .3), (l, 0, top - .3)])
    q.deck(l, r, 0, 6.85, 0, thick=1.4, under=False)
    q.deck(pier, 10.3, 6.85, tip, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(3):
            z = floor * storey + .03
            door = [(x, .5, z), (x, 1.45, z), (x, 1.45, z + 2.1), (x, .5, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    lane, back, lip = 8.6, 5.2, 9.3                          # stair by the body, walkway by the wing
    for floor in (1, 2):
        z = floor * storey
        if stairs:
            q.deck(l, r, 0, back, z)
            q.deck(lane, 10.3, back, lip, z)
            q.pickets = .84
            q.rail((lane, back), (lane, lip), z)
            q.pickets = .48
            if floor == 1:                                  # landing out in front, where the stair turns back
                q.deck(pier, 10.3, lip, 11.1, z)
                q.rail((10.3, 11.06), (pier, 11.06), z)
            else:
                q.rail((10.3, lip - .04), (lane, lip - .04), z)
            q.flight(pier + .05, lane - .05, lip - .05, back, z - storey, z, rise=.25)
        else:
            q.deck(l, r, 0, 6.85, z)
            q.rail((r, 6.8), (l, 6.8), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(-q.dx, l, 0, 6.85, foot, top)
    if long:
        solid(3.5 - q.dx, l, 6.85, tip, foot, top)
    solid(l, pier, 6.85, tip, foot, shed(tip))
    solid(r, 18.4, 0, tip, foot, top)
    solid(10.3, r, 6.85, tip, foot, top)
    solid(18.4, 22.35, 0, 6.85, foot, top)
    solid(l, r, 0, 6.85, storey - .3, storey)
    if stairs:
        solid(pier, lane, back, lip - .5, foot, 1.4)


def inner_wing(q, plain, main, storey, top):
    """The long type's middle: a short stucco link, then a wing with one sloping roof across its front."""
    brick = lambda a, b: q.wall(a, b, BASE, top, "brick", 2.9)
    stucco = lambda a, b: q.wall(a, b, BASE, top, "stucco", 5.4)
    stucco((3.5, 6.85), (0, 6.85))
    plain((3.5, 6.85), (0, 6.85), 1.75)
    stucco((3.5, 9.9), (3.5, 6.85))
    stucco((3.9, 9.9), (3.5, 9.9))
    stucco((3.9, 8.2), (3.9, 9.9))
    balconies(q, 3.9, 6.9, 9.88, 8.2, 5.3, storey=storey, top=top)
    brick((6.9, 9.9), (6.9, 8.2))
    q.windows((11.15, 9.9), (6.9, 9.9), BASE, top, "brick", [(1.6, 2.7)], size=2.9, sill=.7, head=2.25, storey=storey)

    # short walls from the lower stair roof up to the roofs beside and behind it
    q.wall((11.15, 6.85), (11.15, 9.9), 6.3, 7.8, "stucco", 5.4)
    q.wall((14.35, 6.85), (11.15, 6.85), 7.3, 8.05, "stucco", 5.4)

    ridge, pitch, near, far, eave, skirt = 7.75, .68, 3.3, 11.75, 7.72, 9.35
    side = 10.75 - pitch * (far - ridge)
    turn = (10.75 - skirt) / pitch
    # long roof: the part between the two crossing gables is 30 cm higher
    q.roof((ridge, 7.25, main(7.25)), (0, 7.25, main(7.25)), (0, 0, main(0)), (ridge, 0, main(0)), 2, 2)
    q.roof((18.3, 7.25, main(7.25) + .3), (ridge, 7.25, main(7.25) + .3), (ridge, 0, main(0) + .3), (18.3, 0, main(0) + .3), 2, 2)
    q.roof((22.7, 7.25, main(7.25)), (18.3, 7.25, main(7.25)), (18.3, 0, main(0)), (22.7, 0, main(0)), 1, 2)
    q.eave((3.5, 7.25, main(7.25)), (0, 7.25, main(7.25)), (0, -.4))
    # crossing gable, and the sloping roof below it
    q.roof((near, 7.5, eave), (near, 0, eave), (ridge, 0, 10.75), (ridge, 7.5, 10.75), 2)
    q.roof((far, 0, side), (far, 7.5, side), (ridge, 7.5, 10.75), (ridge, 0, 10.75), 2)
    hip = 10.25 - 2.75 * (side - eave) / (skirt - eave)
    q.face("shingle", [(ridge, 10.25, eave), (near, 10.25, eave), (ridge - turn, 7.5, skirt), (ridge, 7.5, skirt)],
           [(1, 0), (.1, 0), (.55, .65), (1, .65)])
    q.face("shingle", [(far, 10.25, eave), (ridge, 10.25, eave), (ridge, 7.5, skirt), (ridge + turn, 7.5, skirt), (far, hip, side)],
           [(.9, 0), (0, 0), (0, .65), (.45, .65), (.9, .12)])
    q.face("shingle", [(near, 10.25, eave), (near, 7.5, eave), (ridge - turn, 7.5, skirt)], [(0, 0), (.6, 0), (.6, .6)])
    q.face("shingle", [(far, 7.5, side), (far, hip, side), (ridge + turn, 7.5, skirt)], [(0, 0), (.5, 0), (0, .5)])
    gable(q, ridge, 2.4, 10.75, pitch, 7.3, 7.95, "stucco", .3, base=skirt - .1, top=top)
    q.eave((far, 10.25, eave), (near, 10.25, eave), (0, -.4))
    q.eave((near, 10.25, eave), (near, 7.2, eave), (.25, 0))
    q.eave((far, 6.9, side), (far, hip, side), (-.65, 0), drop=.3)


def gabled(m):
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, m.recipe["place"], sx, sy)
            gabled_quarter(q, sy > 0, m.recipe.get("long", False))
            for p, out in [((14.4, 9.9), (14.4, 10.9))] + ([((22.35, 3.4), (23.35, 3.4))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(4.1), 1.0)])


def rake(q, height, x, y0, y1, s):
    """Board along the sloping edge of a roof whose height depends on y, facing +x (s = 1) or -x."""
    b, c = x - .35 * s, .22
    board = [(x, y0, height(y0) - c), (x, y1, height(y1) - c), (x, y1, height(y1)), (x, y0, height(y0))]
    below = [(b, y0, height(y0) - c), (b, y1, height(y1) - c), (x, y1, height(y1) - c), (x, y0, height(y0) - c)]
    for tile, quad in (("trim", board), ("soffit", below)):
        q.face(tile, quad if s > 0 else quad[::-1])


def steep_quarter(q, stairs, outer, porch=False):
    """Quarter of the Phase 1 type: a low side under the long roof, then a gabled wing with a stair passage.
    `outer` puts the stair on the passage's outer side, so that it keeps clear of the footpath. `porch` opens the
    balconies to the passage as well, each with a corner pier (the owner's photos 4 and 5 of Building 12)."""
    storey, top, low, ridge = 2.65, 7.72, 5.4, 11.65
    front, side = 9.95, 9.5                                 # walls of the gabled wing and of the low sides
    q.pickets = .48
    main = lambda y: ridge - .64 * y
    under = lambda y: main(y) - .08
    brick = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "stucco", 5.4, **k)

    def plain(a, b, *spots, floors=3, width=1.0):
        for t in spots:
            for floor in range(floors):
                q.plain_window(a, b, t, width, floor * storey + .75, height=1.5)

    def sloped(x, y0, y1, columns):
        """Brick wall facing +x under the long roof, its courses kept level."""
        for i in range(columns):
            a, b = y0 + (y1 - y0) * i / columns, y0 + (y1 - y0) * (i + 1) / columns
            brick((x, a), (x, b), under(b))
            w, h = (b - a) / 2.9, (under(a) - under(b)) / 2.9
            q.face("brick", [(x, a, under(b)), (x, b, under(b)), (x, a, under(a))], [(0, 0), (w, 0), (0, h)])

    def slim(a, b, *spots, floors=2):
        for t in spots:
            for floor in range(floors):
                q.plain_window(a, b, t, .5, floor * storey + .8, height=1.3)

    # Middle link, three storeys, and the low inner side
    stucco((1.5, 5.6), (0, 5.6), under(5.6))
    plain((1.5, 5.6), (0, 5.6), .75, width=.9)
    stucco((1.5, side), (1.5, 5.6), under(side), top=under(5.6))
    brick((6.2, side), (1.5, side), low)
    slim((6.2, side), (1.5, side), 3.9)

    # Gabled wing: stucco piers, with balconies on three floors on both sides of the passage
    l, r = 9.9, 13.1
    for x0, x1 in ((7.35, 9.25), (13.75, 15.65)):
        balconies(q, x0, x1, front - .02, 8.3, (x0 + x1) / 2, storey=storey, top=top)
        if not porch or x0 > 11:
            stucco((x1, front), (x1, 8.3))
        if not porch or x0 < 11:
            stucco((x0, 8.3), (x0, front))
    for x0, x1 in ((6.2, 7.35), (9.25, l), (r, 13.75), (15.65, 16.8)):
        stucco((x1, front), (x0, front))
    stucco((6.2, front), (6.2, side), low)
    stucco((16.8, side), (16.8, front), low)
    for x, s in ((6.2, -1), (16.8, 1)):                     # wall between the low roof and the wing's eave
        cheek = [(x, front, 5.1), (x, 5.4, 8.1), (x, front, 8.1)]
        q.face("stucco", cheek if s < 0 else cheek[::-1], [(0, 0), (.85, .55), (0, .55)] if s < 0 else [(0, .55), (.85, .55), (0, 0)])
    cross, pitch = 11.5, .632
    eave = ridge - .03 - pitch * 5.65
    gable(q, cross, 5.65, ridge - .03, pitch, 0, front + .3, "stucco", 0, size=5.4, top=top)
    q.eave((cross + 5.65, 5.6, eave), (cross + 5.65, front + .3, eave), (-.35, 0))
    q.eave((cross - 5.65, front + .3, eave), (cross - 5.65, 5.6, eave), (.35, 0))

    # Low outer side, and the end wall under the long roof's gable
    brick((21.6, side), (16.8, side), low)
    sloped(21.6, 5.6, side, 2)
    slim((21.6, 5.6), (21.6, side), 2.5)
    brick((23.0, 5.6), (21.6, 5.6), under(5.6))
    sloped(23.0, 0, 5.6, 4)
    slim((23.0, 0), (23.0, 5.6), .7, floors=3)

    # Long roof: under the crossing gable only the parts that stand above it are drawn
    q.roof((6.2, 6, main(6)), (0, 6, main(6)), (0, 0, ridge), (6.2, 0, ridge), 1, 2)
    q.roof((6.2, 9.9, main(9.9)), (1.2, 9.9, main(9.9)), (1.2, 6, main(6)), (6.2, 6, main(6)))
    q.roof((23.3, 6, main(6)), (16.8, 6, main(6)), (16.8, 0, ridge), (23.3, 0, ridge), 1, 2)
    q.roof((21.9, 9.9, main(9.9)), (16.8, 9.9, main(9.9)), (16.8, 6, main(6)), (21.9, 6, main(6)))
    q.face("shingle", [(6.2, 5.7, main(5.7)), (6.2, 0, ridge), (cross + .1, 0, ridge)], [(0, 0), (0, 1), (1, 1)])
    q.face("shingle", [(16.8, 0, ridge), (16.8, 5.7, main(5.7)), (cross - .1, 0, ridge)], [(1, 1), (1, 0), (0, 1)])
    q.eave((1.5, 6, main(6)), (0, 6, main(6)), (0, -.4))
    q.eave((6.2, 9.9, main(9.9)), (1.2, 9.9, main(9.9)), (0, -.4))
    q.eave((21.9, 9.9, main(9.9)), (16.8, 9.9, main(9.9)), (0, -.4))
    rake(q, main, 23.3, 0, 6, 1)
    rake(q, main, 21.9, 5.6, 9.9, 1)
    rake(q, main, 1.2, 5.6, 9.9, -1)

    # Stair passage, open from side to side
    lane, back, lip = 11.9 if outer else 11.2, 4.1, 8.35
    walk, climb = ((l, lane), (lane, r)) if outer else ((lane, r), (l, lane))
    if porch:
        for s in (1, -1):
            open_side(q, s, 9.25, l, 8.3, 9.3, front, storey, top)
    else:
        stucco((l, 0), (l, front))
        stucco((r, front), (r, 0))
    head = top - .3
    q.face("trim", [(r, front, head), (l, front, head), (l, front, top), (r, front, top)])
    q.face("shade", [(l, front, head), (r, front, head), (r, 0, head), (l, 0, head)])
    q.deck(l, r, 0, front, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(3):
            z = floor * storey + .03
            door = [(x, .5, z), (x, 1.45, z), (x, 1.45, z + 2.1), (x, .5, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    for floor in (1, 2):
        z = floor * storey
        if stairs:                                          # stair on one side, walkway on the other
            q.deck(l, r, 0, back, z)
            q.deck(*walk, back, front - .05, z)
            q.pickets = .84
            edge = (lane, back), (lane, lip if floor == 1 else front - .05)
            q.rail(*(edge[::-1] if outer else edge), z)
            q.pickets = .48
            if floor == 1:                                  # front landing, where the stair turns back
                q.deck(*climb, lip, front - .05, z)
            q.rail((r if floor == 1 else walk[1], front - .1), (l if floor == 1 else walk[0], front - .1), z)
            q.flight(climb[0] + .05, climb[1] - .05, lip - .05, back, z - storey, z, rise=.25)
        else:
            q.deck(l, r, 0, front - .05, z)
            q.rail((r, front - .1), (l, front - .1), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(0, 1.5, 0, 5.6, foot, top)
    solid(1.5, 6.2, 0, side, foot, low)
    solid(6.2, l, 0, front, foot, top)
    solid(r, 16.8, 0, front, foot, top)
    solid(16.8, 21.6, 0, side, foot, low)
    solid(21.6, 23.0, 0, 5.6, foot, top)
    solid(l, r, 0, front, storey - .3, storey)
    if stairs:
        solid(*climb, back, lip - .5, foot, 1.4)


def open_side(q, s, inner, lane, back, pier, front, storey, top):
    """Side of a stair passage (s = 1 at low x, -1 mirrored about x = 11.5) with the balcony open to it."""
    X = lambda x: x if s > 0 else 23.0 - x
    beam = top - .53

    def wall(a, b, z0=BASE, z1=top):
        a, b = (X(a[0]), a[1]), (X(b[0]), b[1])
        q.wall(*((a, b) if s > 0 else (b, a)), z0, z1, "stucco", 5.4)

    def face(tile, points):
        points = [(X(p[0]), *p[1:]) for p in points]
        q.face(tile, points if s > 0 else points[::-1])

    wall((lane, 0), (lane, back))
    wall((lane, pier), (lane, front))
    wall((inner, front), (inner, pier))
    wall((inner, pier), (lane, pier), z1=beam)
    wall((lane, back), (inner, back), z1=beam)
    wall((lane, back), (lane, pier), beam)
    wall((inner, pier), (inner, back), beam)
    face("shade", [(inner, pier, beam), (lane, pier, beam), (lane, back, beam), (inner, back, beam)])
    for floor in range(3):
        z = floor * storey + .05
        face("deck", [(inner, back, z), (lane, back, z), (lane, pier, z), (inner, pier, z)])
        if floor:
            face("shade", [(inner, pier, z - .42), (lane, pier, z - .42), (lane, back, z - .42), (inner, back, z - .42)])
        face("trim", [(lane, back, z - .42), (lane, pier, z - .42), (lane, pier, z), (lane, back, z)])
        a, b = (X(lane - .05), back), (X(lane - .05), pier)
        q.rail(*((a, b) if s > 0 else (b, a)), z)


def steep(m):
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, m.recipe["place"], sx, sy)
            steep_quarter(q, sy * m.recipe.get("stairSide", 1) > 0, m.recipe["stairOuter"][0 if sx > 0 else 1],
                          m.recipe.get("porch", False))
            for p, out in [((16.22, 9.95), (16.22, 10.95))] + ([((21.6, 6.7), (22.6, 6.7))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(4.1), 1.0)])


def tall_quarter(q, stairs, inner):
    """Quarter of the short Phase 1 type. `inner` puts the stair beside the middle block, else beside the wing."""
    storey, top = 2.65, 7.72
    q.pickets = .48
    mid = lambda y: 13.95 - .59 * y                          # roof of the middle block
    main = lambda y: 12.8 - .575 * y                         # roof of the links, running into the wings
    brick = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "stucco", 5.4, **k)
    sunk = dict(size=2.9, sill=.7, head=2.25, storey=storey)

    def plain(a, b, *spots):
        for t in spots:
            for floor in range(3):
                q.plain_window(a, b, t, 1.0, floor * storey + .75, height=1.5)

    # Middle block: a set-back stucco centre between brick bays with corner balconies
    stucco((2.4, 8.1), (0, 8.1), mid(8.1) - .08)
    plain((2.4, 8.1), (0, 8.1), 1.15)
    brick((2.4, 9.7), (2.4, 8.1), 8.1)
    q.face("stucco", [(2.4, 9.7, 8.1), (2.4, 8.1, 8.1), (2.4, 8.1, mid(8.1) - .08)], [(0, 0), (.3, 0), (.3, .2)])
    q.windows((4.6, 9.7), (2.4, 9.7), BASE, 8.1, "brick", [(.55, 1.65)], **sunk)
    brick((4.6, 8.1), (4.6, 9.7), 8.1)
    balconies(q, 4.6, 7.2, 9.68, 8.1, 5.7, storey=storey, top=8.1, open_end=True)
    q.roof((7.75, 8.5, mid(8.5)), (0, 8.5, mid(8.5)), (0, 0, mid(0)), (7.75, 0, mid(0)), 2, 2)
    q.roof((7.75, 10.1, mid(10.1)), (2.1, 10.1, mid(10.1)), (2.1, 8.5, mid(8.5)), (7.75, 8.5, mid(8.5)))
    q.eave((2.4, 8.5, mid(8.5)), (0, 8.5, mid(8.5)), (0, -.4))
    q.eave((7.75, 10.1, mid(10.1)), (2.1, 10.1, mid(10.1)), (0, -.4))
    rake(q, mid, 7.75, 0, 10.1, 1)
    rake(q, mid, 2.1, 8.1, 10.1, -1)
    # its end wall above the lower roof of the link
    x = 7.42
    q.face("stucco", [(x, 0, main(0) - .1), (x, 4.6, main(4.6) - .1), (x, 4.6, mid(4.6)), (x, 0, mid(0))], [(0, 0), (.85, 0), (.85, .25), (0, .25)])
    q.face("stucco", [(x, 4.6, main(4.6) - .1), (x, 8.4, 7.7), (x, 9.75, 7.7), (x, 9.75, mid(9.75)), (x, 4.6, mid(4.6))],
           [(0, 0), (.7, 0), (.95, 0), (.95, .1), (0, .25)])
    q.face("soffit", [(7.15, 9.75, 7.75), (x, 9.75, 7.75), (x, 8.1, 7.75), (7.15, 8.1, 7.75)][::-1])

    # Wing: brick beside open corner balconies under a small gable, and the broad gable behind
    high = 7.95
    brick((10.4, 9.8), (10.4, 8.1))
    q.windows((13.1, 9.8), (10.4, 9.8), BASE, top, "brick", [(.4, 1.5)], **sunk)
    brick((13.1, 8.1), (13.1, 9.8))
    balconies(q, 13.1, 16.0, 9.78, 8.1, 14.5, storey=storey, top=top, open_end=True)
    brick((18.3, 8.1), (16.0, 8.1), high)
    plain((18.3, 8.1), (16.0, 8.1), 1.15)
    brick((18.3, 2.6), (18.3, 8.1), high)
    stucco((18.3, 0), (18.3, 2.6), high)
    plain((18.3, 0), (18.3, 8.1), 1.3, 3.9, 6.6)
    low, small = 11.95 - .9 * 4.3, 10.5 - .88 * 3.1
    gable(q, 14.3, 4.3, 11.95, .9, 0, 8.45, "stucco", .4, size=5.4, top=top)
    gable(q, 13.2, 3.1, 10.5, .88, 8.1, 10.1, "stucco", .3, size=5.4, top=top)
    q.eave((18.6, 0, low), (18.6, 8.45, low), (-.35, 0))
    q.eave((16.3, 8.1, small), (16.3, 10.1, small), (-.35, 0))
    q.eave((10.1, 10.1, small), (10.1, 8.1, small), (.35, 0))
    # the link's roof runs into the wing and ends in its own gable above the wing's outer slope
    q.roof((10.2, 8.6, main(8.6)), (7.42, 8.6, main(8.6)), (7.42, 0, main(0)), (10.2, 0, main(0)), 1, 2)
    q.roof((16.7, 4.9, main(4.9)), (10.2, 4.9, main(4.9)), (10.2, 0, main(0)), (16.7, 0, main(0)), 2)
    q.face("shingle", [(10.2, 8, main(8)), (10.2, 4.9, main(4.9)), (12.3, 4.9, main(4.9))], [(0, 0), (0, .8), (.5, .8)])
    q.eave((10.4, 8.6, main(8.6)), (7.42, 8.6, main(8.6)), (0, -.5))
    q.face("stucco", [(16.4, 0, 9.9), (16.4, 5.0, 9.9), (16.4, 0, main(0) - .03)], [(0, 0), (.9, 0), (0, .5)])
    rake(q, main, 16.7, 0, 4.9, 1)

    # Stair passage, open from side to side
    l, r, front, back, lip, head = 7.2, 10.4, 8.1, 3.0, 7.1, top - .3
    stucco((l, 0), (l, front))
    stucco((r, front), (r, 0))
    q.face("trim", [(r, front, head), (l, front, head), (l, front, top), (r, front, top)])
    q.face("shade", [(l, front, head), (r, front, head), (r, 0, head), (l, 0, head)])
    q.deck(l, r, 0, front, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(3):
            z = floor * storey + .03
            door = [(x, .5, z), (x, 1.45, z), (x, 1.45, z + 2.1), (x, .5, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    lane = 8.65 if inner else 9.0
    s0, s1, w0, w1 = (l, lane, lane, r) if inner else (lane, r, l, lane)
    for floor in (1, 2):
        z = floor * storey
        if stairs:
            q.deck(l, r, 0, back, z)
            q.deck(w0, w1, back, front - .05, z)
            edge = (lane, back), (lane, lip if floor == 1 else front - .05)
            q.pickets = .84
            q.rail(*(edge if inner else edge[::-1]), z)
            q.pickets = .48
            if floor == 1:                                  # front landing, where the stair turns back
                q.deck(s0, s1, lip, front - .05, z)
            q.rail((r if floor == 1 else w1, front - .1), (l if floor == 1 else w0, front - .1), z)
            q.flight(s0 + .05, s1 - .05, lip - .05, back, z - storey, z, rise=.25)
        else:
            q.deck(l, r, 0, front - .05, z)
            q.rail((r, front - .1), (l, front - .1), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(0, 2.4, 0, 8.1, foot, top)
    solid(2.4, l, 0, 9.7, foot, top)
    solid(r, 16.0, 0, 9.8, foot, top)
    solid(16.0, 18.3, 0, 8.1, foot, top)
    solid(l, r, 0, front, storey - .3, storey)
    if stairs:
        solid(s0, s1, back, lip - .5, foot, 1.4)


def tall(m):
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, m.recipe["place"], sx, sy)
            tall_quarter(q, sy > 0, m.recipe.get("innerStair", False))
            for p, out in [((10.98, 9.8), (10.98, 10.8))] + ([((18.3, 5.25), (19.3, 5.25))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(4.1), .9)])


def compact_quarter(q, stairs):
    """Quarter of buildings 17 and 18: half the raised middle, a stair passage, a gabled wing and the end bay."""
    storey, top = 2.65, 7.72
    q.pickets = .48
    mid = lambda y: 11.3 - .385 * y
    main = lambda y: 10.4 - .385 * y                         # the stair roof continues this slope
    brick = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "stucco", 5.4, **k)
    sunk = dict(size=2.9, sill=.7, head=2.25, storey=storey)

    def plain(a, b, *spots):
        for t in spots:
            for floor in range(3):
                q.plain_window(a, b, t, 1.0, floor * storey + .75, height=1.5)

    # Middle: balconies between two brick bays
    balconies(q, 0, 2.2, 7.58, 6.0, 1.1, storey=storey, top=8.1)
    brick((2.2, 7.6), (2.2, 6.0), 8.1)
    q.windows((4.4, 7.6), (2.2, 7.6), BASE, 8.1, "brick", [(.6, 1.7)], **sunk)
    q.roof((5.0, 8, mid(8)), (0, 8, mid(8)), (0, 0, mid(0)), (5.0, 0, mid(0)), 1, 2)
    q.eave((5.0, 8, mid(8)), (0, 8, mid(8)), (0, -.4))
    rake(q, mid, 5.0, 0, 8, 1)
    q.face("stucco", [(4.7, 0, main(0) - .05), (4.7, 7.9, main(7.9) - .05), (4.7, 7.9, mid(7.9)), (4.7, 0, mid(0))],
           [(0, 0), (1, 0), (1, .17), (0, .17)])

    # Gabled wing in brick, and the end bay under a hipped roof
    q.windows((11.3, 7.0), (8.1, 7.0), BASE, top, "brick", [(.9, 2.0)], **sunk)
    brick((11.3, 5.9), (11.3, 7.0), 8.5)
    ridge, crown, pitch, half = 9.4, 9.75, .55, 2.25
    low = crown - pitch * half
    gable(q, ridge, half, crown, pitch, 0, 7.3, "stucco", .28, size=5.4, top=7.6)
    q.eave((ridge + half, 4.8, low), (ridge + half, 7.3, low), (-.35, 0))
    q.eave((ridge - half, 7.3, low), (ridge - half, 4.8, low), (.35, 0))
    q.face("stucco", [(7.5, 7.0, main(7) - .1), (7.5, 4.7, low), (7.5, 7.0, low)], [(0, 0), (.4, .2), (0, .2)])
    q.face("stucco", [(11.3, 4.8, low), (11.3, 5.9, main(5.9) - .1), (11.3, 5.9, low)], [(0, .1), (.2, 0), (.2, .1)])
    side, eave = 15.3, main(6.3)
    brick((14.9, 5.9), (11.3, 5.9), 7.8)
    plain((14.9, 5.9), (11.3, 5.9), 1.1, 2.6)
    brick((14.9, 2.2), (14.9, 5.9), 7.8)
    stucco((14.9, 0), (14.9, 2.2), 7.8)
    plain((14.9, 0), (14.9, 5.9), 1.15, 4.3)
    q.roof((11.7, 6.3, eave), (8.4, 6.3, eave), (8.4, 0, main(0)), (11.7, 0, main(0)), 1, 2)
    q.face("shingle", [(side, 6.3, eave), (11.7, 6.3, eave), (11.7, 0, main(0))], [(0, 0), (.8, 0), (.8, 1)])
    q.face("shingle", [(side, 0, eave), (side, 6.3, eave), (11.7, 0, main(0))], [(0, 0), (1, 0), (0, .9)])
    q.eave((side, 6.3, eave), (11.3, 6.3, eave), (0, -.4))
    q.eave((side, 1.6, eave), (side, 6.3, eave), (-.4, 0))
    q.roof((15.4, 1.85, 8.35), (13.2, 1.85, 8.35), (13.2, 0, 9.4), (15.4, 0, 9.4))
    q.face("stucco", [(14.91, 0, 7.75), (14.91, 1.7, 7.75), (14.91, 1.7, 8.4), (14.91, 0, 9.36)], [(0, 0), (.4, 0), (.4, .12), (0, .32)])
    q.face("trim", [(15.4, 0, 9.18), (15.4, 1.85, 8.13), (15.4, 1.85, 8.35), (15.4, 0, 9.4)])

    # Stair passage, open from side to side, with brick piers under the stair roof
    l, r, front, head = 4.4, 8.1, 9.0, top - .3
    under = main(front) - .15
    stucco((l, 0), (l, 7.6))
    stucco((r, 7.0), (r, 0))
    for x0, x1, y in ((l - .05, l + .35, 7.6), (r - .35, r + .05, 7.0)):
        brick((x1, front), (x0, front), under)
        brick((x1, y), (x1, front), under)
        brick((x0, front), (x0, y), under)
        peak, w = main(y) - .1, (front - y) / 2.9           # level courses up to the sloping roof
        h = (peak - under) / 2.9
        q.face("brick", [(x1, y, under), (x1, front, under), (x1, y, peak)], [(0, 0), (w, 0), (0, h)])
        q.face("brick", [(x0, front, under), (x0, y, under), (x0, y, peak)], [(0, 0), (w, 0), (w, h)])
    q.roof((8.4, 4.7, main(4.7)), (4.7, 4.7, main(4.7)), (4.7, 0, main(0)), (8.4, 0, main(0)))
    q.roof((8.4, 9.35, main(9.35)), (4.05, 9.35, main(9.35)), (4.05, 4.7, main(4.7)), (8.4, 4.7, main(4.7)))
    q.eave((8.4, 9.35, main(9.35)), (4.05, 9.35, main(9.35)), (0, -.35), drop=.35)
    rake(q, main, 8.4, 6.2, 9.35, 1)
    rake(q, main, 4.05, 7.6, 9.35, -1)
    q.face("shade", [(l, 6.8, head), (r, 6.8, head), (r, 0, head), (l, 0, head)])
    q.face("shade", [(l, front, under - .1), (r, front, under - .1), (r, 6.8, head), (l, 6.8, head)])
    q.deck(l, r, 0, front, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(3):
            z = floor * storey + .03
            door = [(x, .5, z), (x, 1.45, z), (x, 1.45, z + 2.1), (x, .5, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    lane, back, lip = 6.75, 2.9, 6.9                         # walkway by the middle, stair by the wing
    for floor in (1, 2):
        z, out = floor * storey, (front - .3, 7.2)[floor - 1]
        if stairs:
            q.deck(l, r, 0, back, z)
            q.deck(l, lane, back, out, z)
            q.pickets = .84
            q.rail((lane, lip if floor == 1 else out), (lane, back), z)
            q.pickets = .48
            if floor == 1:                                  # front landing, where the stair turns back
                q.deck(lane, r, lip, out, z)
            q.rail((r if floor == 1 else lane, out - .05), (l, out - .05), z)
            q.flight(lane + .05, r - .05, lip - .05, back, z - storey, z, rise=.25)
        else:
            q.deck(l, r, 0, out, z)
            q.rail((r, out - .05), (l, out - .05), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(0, l, 0, 7.6, foot, top)
    solid(l, l + .35, 7.6, front, foot, under)
    solid(r - .35, r, 7.0, front, foot, under)
    solid(r, 11.3, 0, 7.0, foot, top)
    solid(11.3, 14.9, 0, 5.9, foot, top)
    solid(l, r, 0, 7.6, storey - .3, storey)
    if stairs:
        solid(lane, r, back, lip - .5, foot, 1.4)


def compact(m):
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, m.recipe["place"], sx, sy)
            compact_quarter(q, sy > 0)
            for p, out in [((8.8, 7.0), (8.8, 8.0))] + ([((14.9, 2.75), (15.9, 2.75))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(4.1), .9)])


def offset_half(q, p):
    """Half of buildings 14 and 22 at +x. `q` looks at its deep side (+y), `p` at its shallow side (its y is -y)."""
    storey, top = 2.65, 5.2
    deep = lambda y: 8.29 - .355 * y                         # roof slopes: the ridge is 1.6 m off the middle
    flat = lambda y: 7.16 - .355 * y                         # shared with the passage roof
    for f in (q, p):
        f.pickets = .48
    brick = lambda f, a, b, z1=top: f.wall(a, b, BASE, z1, "brick", 2.9)
    stucco = lambda f, a, b, z1=top: f.wall(a, b, BASE, z1, "stucco", 5.4)
    sunk = dict(size=2.9, sill=.7, head=2.25, storey=storey, floors=2)

    def plain(f, a, b, *spots):
        for t in spots:
            for floor in range(2):
                f.plain_window(a, b, t, 1.0, floor * storey + .75, height=1.5)

    # Deep side: brick, balconies, stucco and a brick corner
    q.windows((4.6, 7.7), (1.85, 7.7), BASE, top, "brick", [(.5, 1.6)], **sunk)
    brick(q, (4.6, 6.1), (4.6, 7.7))
    balconies(q, 4.6, 7.8, 7.68, 6.1, 5.5, 6.9, storey=storey, top=top, floors=2)
    stucco(q, (7.8, 7.7), (7.8, 6.1))
    stucco(q, (10.0, 7.7), (7.8, 7.7))
    plain(q, (10.0, 7.7), (7.8, 7.7), 1.1)
    q.windows((12.4, 7.7), (10.0, 7.7), BASE, top, "brick", [(.65, 1.75)], **sunk)
    brick(q, (1.85, 7.7), (1.85, 4.7))
    q.face("stucco", [(1.85, 7.7, top), (1.85, 4.7, top), (1.85, 4.7, deep(4.7) - .05), (1.85, 7.7, deep(7.7) - .05)],
           [(0, 0), (.55, 0), (.55, .25), (0, .05)])
    # End: a corner bay stands 1.1 m out
    brick(q, (12.4, 2.2), (12.4, 7.7))
    plain(q, (12.4, 2.2), (12.4, 7.7), 1.4)
    brick(p, (12.4, -2.2), (11.3, -2.2))
    stucco(q, (11.3, -4.7), (11.3, 2.2))
    plain(q, (11.3, -4.7), (11.3, 2.2), 1.5, 5.0)
    # Shallow side: stucco with a brick bay under a small gable
    stucco(p, (11.3, 4.7), (7.35, 4.7))
    plain(p, (11.3, 4.7), (7.35, 4.7), 1.2, 2.8)
    brick(p, (7.35, 4.7), (7.35, 5.2))
    p.windows((7.35, 5.2), (3.25, 5.2), BASE, top, "brick", [(.6, 1.7), (2.4, 3.5)], **sunk)
    brick(p, (3.25, 5.2), (3.25, 4.7))
    stucco(p, (3.25, 4.7), (1.85, 4.7))

    # Roof
    end, low = 7.9, 5.38
    q.roof((end, 8.15, deep(8.15)), (1.55, 8.15, deep(8.15)), (1.55, 1.6, deep(1.6)), (end, 1.6, deep(1.6)), 2, 2)
    p.roof((end, 5.15, flat(5.15)), (1.8, 5.15, flat(5.15)), (1.8, -1.6, flat(-1.6)), (end, -1.6, flat(-1.6)), 2, 2)
    p.roof((1.8, 5.15, flat(5.15)), (-1.8, 5.15, flat(5.15)), (-1.8, 0, flat(0)), (1.8, 0, flat(0)))
    A, B, C = (9.87, 5.1, 6.48), (10.98, 5.1, 6.48), (end, 1.6, deep(1.6))
    corner, notch, inner = (12.8, 8.15, deep(8.15)), (12.8, 2.0, low), (11.67, 2.0, low)
    south, half = (11.7, -5.15, flat(5.15)), (11.7, -1.6, low)

    def tiles(along, *points):
        """Shingles with their courses level: `along` is the axis (0 = x, 1 = y) the eave runs on."""
        a0, z0 = min(v[along] for v in points), min(v[2] for v in points)
        rise = 1.55 if along == 0 else 2.6                  # metres of height per texture tile
        q.face("shingle", points, [(min(1, (v[along] - a0) / 4.65), min(1, (v[2] - z0) / rise)) for v in points])

    tiles(0, (A[0], 8.15, deep(8.15)), (end, 8.15, deep(8.15)), C, A)
    tiles(0, (B[0], 8.15, deep(8.15)), (A[0], 8.15, deep(8.15)), A, B)
    tiles(0, corner, (B[0], 8.15, deep(8.15)), B)
    tiles(1, notch, corner, B)
    tiles(0, inner, notch, B, A)
    tiles(1, south, half, C)
    tiles(1, half, inner, C)
    tiles(1, inner, A, C)
    p.face("shingle", [(11.7, 5.15, flat(5.15)), (end, 5.15, flat(5.15)), (end, -1.6, flat(-1.6))], [(0, 0), (.8, 0), (.8, 1)])
    q.eave(corner, (1.55, 8.15, deep(8.15)), (0, -.45))
    q.eave(notch, corner, (-.4, 0))
    q.eave(south, inner, (-.4, 0))
    p.eave((12.8, -2.0, low), (11.67, -2.0, low), (0, -.2))
    p.eave((11.7, 5.15, flat(5.15)), (7.4, 5.15, flat(5.15)), (0, -.45))
    p.eave((3.2, 5.15, flat(5.15)), (-1.8, 5.15, flat(5.15)), (0, -.45))
    rake(q, deep, 1.55, 1.6, 8.15, -1)
    q.face("stucco", [(1.8, 5.15, flat(5.15) - .05), (1.8, 0, flat(0) - .05), (1.8, 1.6, deep(1.6)), (1.8, 5.15, deep(5.15))],
           [(1, 0), (0, .35), (.3, .45), (1, .2)])
    gable(p, 5.3, 2.4, 7.0, .62, .4, 5.5, "stucco", .26, size=5.4, top=top)
    eave = 7.0 - .62 * 2.4
    p.eave((7.7, 4.7, eave), (7.7, 5.5, eave), (-.35, 0))
    p.eave((2.9, 5.5, eave), (2.9, 4.7, eave), (.35, 0))

    foot = BASE + .4
    block_solid(q, 1.85, 11.3, -4.7, 7.7, foot, top)
    block_solid(q, 11.3, 12.4, 2.2, 7.7, foot, top)
    block_solid(p, 3.25, 7.35, 4.7, 5.2, foot, top)


def offset_passage(q, p, side=1.85, end=4.7, back=.4, lip=4.4, lane=-.45):
    """The open passage between the halves, with a stair that keeps clear of the diagonal footpath."""
    storey, top = 2.65, 5.2
    head = top - .3
    for f in (q, p):
        f.pickets = .48
        f.wall((-side, 0), (-side, end), BASE, head, "stucco", 5.4)
        f.wall((side, end), (side, 0), BASE, head, "stucco", 5.4)
        f.face("trim", [(side, end, head), (-side, end, head), (-side, end, top), (side, end, top)])
        f.face("shade", [(-side, end, head), (side, end, head), (side, 0, head), (-side, 0, head)])
        f.deck(-side, side, 0, end, 0, thick=1.4, under=False)
        for x, s in ((-side + .03, 1), (side - .03, -1)):
            for z in (.03, storey + .03):
                door = [(x, -1.7, z), (x, -.75, z), (x, -.75, z + 2.1), (x, -1.7, z + 2.1)]
                if f is q:
                    f.face("door", door if s > 0 else door[::-1])
    p.deck(-side, side, 0, end - .05, storey)
    q.deck(-side, side, 0, back, storey)
    q.deck(lane, side, back, end - .05, storey)
    p.rail((side, end - .1), (-side, end - .1), storey)
    q.rail((side, end - .1), (lane, end - .1), storey)
    q.pickets = .84
    q.rail((lane, end - .1), (lane, back), storey)
    q.flight(-side + .05, lane - .05, lip, back, 0, storey, rise=.22)
    block_solid(q, -side, side, -end, end, storey - .3, storey)
    block_solid(q, -side, lane, back, lip - .4, BASE + .4, 1.4)


def offset(m):
    place = m.recipe["place"]
    signs = m.solids["numberSigns"] = []
    for s in (1, -1):
        q = Quarter(m, place, s, s)
        offset_half(q, Quarter(m, place, s, -s))
        for a, b in (((2.4, 7.7), (2.4, 8.7)), ((12.4, 5.3), (13.4, 5.3))):
            a, b = q.at(*a), q.at(*b)
            signs.append([round(v, 3) for v in (*a, b[0] - a[0], b[1] - a[1], m.level(2.9), .9)])
    offset_passage(Quarter(m, place, 1, 1), Quarter(m, place, 1, -1))


def square_quarter(q):
    storey, top = 2.65, 5.2
    main = lambda y: 10.2 - .577 * y
    q.pickets = .6
    sunk = dict(size=2.9, sill=.7, head=2.25, storey=storey, floors=2)

    square_wing(q, storey, top)
    q.wall((12.2, 8.1), (9.3, 8.1), BASE, top, "brick", 2.9)
    for floor in range(2):
        q.plain_window((12.2, 8.1), (9.3, 8.1), 1.45, 1.0, floor * storey + .73, height=1.5)
    # End: brick with two columns of windows towards each corner, as in an aerial photo
    q.windows((12.2, 0), (12.2, 8.1), BASE, top, "brick", [(3.55, 4.55), (6.7, 7.7)], **sunk)

    # Long roof: its end stands above the wings as a gable
    wing = lambda x: 9.3 - .95 * abs(x - 8.3)
    v = lambda x, y: (x, y, main(y))
    q.shingles(0, [v(4.15, 8.4), v(0, 8.4), v(0, 0), v(8.3, 0), v(8.3, 1.56)])
    q.shingles(0, [v(11.7, 2.5), v(8.87, 2.5), v(8.3, 1.56), v(8.3, 0), v(11.7, 0)])
    low = wing(11.4)
    q.face("stucco", [(11.4, 0, low), (11.4, 2.45, low), (11.4, 2.45, main(2.45) - .05), (11.4, 0, main(0) - .05)],
           [(0, 0), (.45, 0), (.45, .44), (0, .71)])
    q.face("stucco", [(11.4, 2.45, low), (8.87, 2.45, main(2.5)), (11.4, 2.45, main(2.5))], [(0, 0), (.47, .44), (0, .44)])
    rake(q, main, 11.7, 0, 2.5, 1)
    q.eave(v(11.7, 2.5), v(8.87, 2.5), (0, -.05), drop=.15)
    q.eave(v(4.15, 8.4), v(0, 8.4), (0, -2.3))      # the ceiling of the walkway

    # Wing and bay
    gable(q, 8.3, 4.4, 9.3, .95, 0, 8.4, "stucco", .3, size=5.4, top=top, roof=False)
    w = lambda x, y: (x, y, wing(x))
    q.shingles(1, [w(12.7, 8.4), w(12.7, 0), w(11.4, 0), w(11.4, 2.45), w(8.87, 2.45), w(8.3, 1.56), w(8.3, 8.4)])
    q.shingles(1, [w(4.15, 8.4), w(8.3, 8.4), w(8.3, 1.56)])
    q.eave((12.7, 0, wing(12.7)), (12.7, 8.4, wing(12.7)), (-.5, 0))
    gable(q, 6.8, 2.7, 7.95, 1.0, 8.0, 9.75, "stucco", .26, size=5.4, top=top, roof=False)
    for x in (9.5, 4.1):
        a, b = (x, 9.75, 5.25), (x, 8.05, 5.25)
        c, d = (6.8, 8.05, 7.95), (6.8, 9.75, 7.95)
        q.shingles(1, [a, b, c, d] if x > 6.8 else [b, a, d, c])
    q.eave((9.5, 8.1, 5.25), (9.5, 9.75, 5.25), (-.35, 0))
    q.eave((4.1, 9.75, 5.25), (4.1, 8.1, 5.25), (.35, 0))

    foot = BASE + .4
    block_solid(q, 0, 4.3, 0, 6.1, foot, top)
    block_solid(q, .95, 1.55, 7.5, 8.1, foot, top)
    block_solid(q, 4.3, 12.2, 0, 8.1, foot, top)
    block_solid(q, 4.3, 9.3, 8.1, 9.45, foot, top)


def square_wing(q, storey, top):
    """Front of a corner wing (photos 1 and 2): a balcony on each floor, open to the front and to the walkway,
    between a slim corner post and the broad pier that carries the building's sign."""
    inner, post, pier, outer, back, front = 4.3, 4.85, 7.9, 9.3, 7.35, 9.45
    beam = top - .5
    stucco = lambda a, b, z0=BASE, z1=top: q.wall(a, b, z0, z1, "stucco", 5.4)
    stucco((outer, front), (pier, front))
    stucco((outer, 8.1), (outer, front))
    stucco((pier, front), (pier, back))
    stucco((pier, back), (inner, back))
    stucco((inner, back), (inner, 6.1))
    corner = [(post, front), (inner, front), (inner, front - .55), (post, front - .55)]
    for a, b in zip(corner, corner[1:] + corner[:1]):
        stucco(a, b, BASE, beam)
    stucco((pier, front), (inner, front), beam)
    stucco((inner, front), (inner, back), beam)
    q.face("soffit", [(inner, front, beam), (pier, front, beam), (pier, back, beam), (inner, back, beam)])
    for floor in range(2):
        z = floor * storey
        q.plain_window((pier, back), (inner, back), 1.75, 2.0, z + .06, "slider", 2.05)
        q.deck(inner, pier, back, front - .04, z, thick=.42 if floor else 1.4, under=bool(floor))
        low = z - .4 if floor else BASE
        q.face("trim", [(inner, front - .55, low), (inner, back, low), (inner, back, z + .02), (inner, front - .55, z + .02)])
        q.rail((pier, front - .08), (post, front - .08), z)
        q.rail((inner + .06, front - .55), (inner + .06, back), z)


def square_stairs(q, storey, top):
    """Middle of a long side (photos 1 and 2), left to right as seen from the lawn: a bay with a wide window
    and a flat's door, a brick pier, the stair, a second pier and a matching bay."""
    back, line, edge = 6.1, 8.1, 4.3
    q.wall((edge, back), (-edge, back), BASE, top, "stucco", 5.4)
    for x0, x1 in ((.95, 1.55), (-1.55, -.95)):
        ring = [(x1, line), (x0, line), (x0, line - .6), (x1, line - .6)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            q.wall(a, b, BASE, top + .2, "brick", 2.9)
    q.deck(-edge, edge, back, line - .04, 0, thick=1.4, under=False)
    for x in (edge, -4.15):                                  # ceiling out to the wings, past the end of the long eave
        q.face("soffit", [(x - .15, line, 5.15), (x, line, 5.15), (x, back, 5.15), (x - .15, back, 5.15)])
    q.deck(1.55, edge, back, line, storey, thick=.42)
    q.deck(-edge, -1.55, back, line, storey, thick=.42)
    for x in (1.55, 1.45):                                   # wall between the window bay and the stair
        a, b = (x, line - .6), (x, back)
        q.wall(*((b, a) if x > 1.5 else (a, b)), BASE, top, "stucco", 5.4)
    for floor in range(2):
        z = floor * storey
        for x in (2.95, -2.95):
            q.plain_window((edge, back), (-edge, back), edge - x, 2.0, z + .75)
        # each bay has a flat's door in the side of the wing, next to its balcony (owner, 2026-12-26)
        q.plain_window((edge, 7.35), (edge, back), .62, .92, z + .04, "door", 2.08)
        q.plain_window((-edge, back), (-edge, 7.35), .63, .92, z + .04, "door", 2.08)
    q.plain_window((edge, back), (-edge, back), edge + .3, .9, storey + .85, height=1.25)
    q.rail((edge, line - .05), (1.55, line - .05), storey)
    q.rail((-1.55, line - .05), (-edge, line - .05), storey)
    # Up from the lawn to a landing, then three more steps to the doors
    count, short = 14, 3
    rise = storey / count
    land, y1, foot = storey - short * rise, 7.1, 9.85
    q.flight(-.9, .3, foot, y1, 0, land)
    q.deck(-.95, .95, back, y1, land, thick=.25)
    for i in range(6):                                       # balusters down both sides, the first a post
        y, wide = foot - .05 + (y1 - foot + .1) * i / 5, .035 if i in (0, 5) else .014
        z = land * (foot - y) / (foot - y1)
        for x, out in ((-.9, -1), (.3, 1)):
            post = [(x, y + wide, z), (x, y - wide, z), (x, y - wide, z + .9), (x, y + wide, z + .9)]
            q.face("rail", post if out > 0 else post[::-1])
    q.rail((.95, y1 - .03), (.3, y1 - .03), land)
    x, run = -.7, .28
    for i in range(short):
        z, X = land + rise * i, x - run
        q.face("step", [(x, y1, z), (x, back, z), (x, back, z + rise), (x, y1, z + rise)])
        q.face("deck", [(X, back, z + rise), (x, back, z + rise), (x, y1, z + rise), (X, y1, z + rise)])
        x = X
    x0, z0 = -.7, land
    q.face("rail", [(x0, y1, z0 - .22), (x, y1, storey - .22), (x, y1, storey + .02), (x0, y1, z0 + .02)][::-1])
    q.face("rail", [(x0, y1, z0 + .86), (x, y1, storey + .86), (x, y1, storey + .94), (x0, y1, z0 + .94)][::-1])
    q.face("shade", [(x0, back, z0 - .22), (x0, y1, z0 - .22), (x, y1, storey - .22), (x, back, storey - .22)][::-1])
    q.face("deck", [(-1.0, foot, .12), (.4, foot, .12), (.4, foot + .3, .12), (-1.0, foot + .3, .12)])       # foot block
    for a, b in (((.4, foot + .3), (-1.0, foot + .3)), ((-1.0, foot + .3), (-1.0, foot)), ((.4, foot), (.4, foot + .3))):
        q.wall(a, b, BASE, .12, "stucco", 5.4)
    block_solid(q, -.9, .3, y1, foot - .3, BASE + .4, 1.6)


def square(m):
    place = m.recipe["place"]
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, place, sx, sy)
            square_quarter(q)
            for p, out in [((8.6, 9.45), (8.6, 10.45))] + ([((12.2, 5.2), (13.2, 5.2))] if sx == sy else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(3.6), .9)])
    for turn in (1, -1):
        q = Quarter(m, place, turn, turn)
        q.pickets = .6
        square_stairs(q, 2.65, 5.2)


def dutch(q, x, half, crown, pitch, inner=None):
    """Wing roof with its ridge along y at x: a hip at the front below a small stucco gable with a vent."""
    main = lambda y: 8.08 - .37 * y
    front, face, lip = 10.3, 7.55, 5.25
    step = 6.76                                             # where the gable stands on the hip
    for s in (1, -1):
        run = half if s > 0 or inner is None else inner     # the inner eave can stop short
        p = lambda d, y: (x + s * d, y, crown - pitch * d)
        d = min(run, (crown - main(face)) / pitch + .1)
        top = .85 if s < 0 and inner is None else .35       # past the valley with the lower main roof
        lower = [p(0, 0), p(top, 0), p(d, face)] + ([p(run, face)] if d < run else []) + [p(0, face)]
        q.shingles(1, lower if s > 0 else lower[::-1])
        w = (crown - step) / pitch
        if run == half:
            corner = [p(run, face), (x + s * run, front, lip), p(w, face)]
            q.shingles(1, corner if s > 0 else corner[::-1])
            q.eave(*[(x + s * run, y, lip) for y in ((face, front) if s > 0 else (front, face))], (-.3 * s, 0))
        foot = (x + s * (crown - 6.6) / pitch, face + .25, 6.6)      # the overhang comes down onto the hip
        board = [(*foot[:2], 6.42), (x, face + .25, crown - .22), (x, face + .25, crown), foot]
        q.face("trim", board if s > 0 else board[::-1])
        lap = [p(w, face), foot, (x, face + .25, crown), p(0, face)]
        q.shingles(1, lap if s > 0 else lap[::-1])
    q.face("stucco", [(x + w, face, step - .15), (x - w, face, step - .15), (x, face, crown)], [(0, 0), (.8, 0), (.4, .3)])
    q.vent(x, face, crown - .8, .24)


def twin_quarter(q, stairs, outer):
    """Quarter of buildings 26 and 28: two storeys, two hipped wings with small gables, a stair passage between them."""
    storey, top = 2.65, 5.2
    q.pickets = .48
    main = lambda y: 8.08 - .37 * y                         # the stair roof continues this slope
    mid = lambda y: main(y) - .33
    brick = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    stucco = lambda a, b, z1=top, **k: q.wall(a, b, BASE, z1, "stucco", 5.4, **k)

    def plain(a, b, *spots, width=1.05):
        for t in spots:
            for floor in range(2):
                q.plain_window(a, b, t, width, floor * storey + .75, height=1.45)

    # Recessed middle
    stucco((3.3, 6.9), (0, 6.9))
    plain((3.3, 6.9), (0, 6.9), 1.5)
    q.shingles(0, [(3.4, 7.2, mid(7.2)), (0, 7.2, mid(7.2)), (0, 0, mid(0)), (7.4, 0, mid(0))])
    q.eave((3.0, 7.2, mid(7.2)), (0, 7.2, mid(7.2)), (0, -.3))

    # Inner wing: a brick front between stucco sides
    brick((3.3, 9.95), (3.3, 6.9))
    q.windows((11.5, 9.95), (3.3, 9.95), BASE, top, "brick", [(1.3, 2.4), (5.8, 6.9)], size=2.9, sill=.75, head=2.2, storey=storey, floors=2)
    brick((11.5, 0), (11.5, 9.95))
    dutch(q, 7.4, 4.5, 8.2, .656)
    q.eave((11.9, 10.3, 5.25), (2.9, 10.3, 5.25), (0, -.35))

    # Outer wing: balconies under a small gable, then brick
    stucco((14.75, 9.95), (14.75, 0))
    stucco((15.35, 9.95), (14.75, 9.95))
    stucco((15.35, 8.4), (15.35, 9.95))
    balconies(q, 15.35, 18.35, 9.95, 8.4, 17.3, window=16.05, storey=storey, top=top, floors=2)
    stucco((18.35, 9.95), (18.35, 8.4))
    stucco((19.1, 9.95), (18.35, 9.95))
    brick((22.8, 9.95), (19.1, 9.95))
    plain((22.8, 9.95), (19.1, 9.95), 1.85)
    brick((22.8, 6.85), (22.8, 9.95))
    dutch(q, 18.35, 4.45, 8.25, .674, inner=3.85)
    peak, crest, left, right = 16.74, 7.17, 14.5, 19.34      # small gable, level with the wing roof on its inner side
    edge = crest - .674 * (peak - left)
    q.shingles(1, [(left, 10.3, edge), (left, 7.55, edge), (peak, 7.55, crest), (peak, 10.3, crest)])
    slope = lambda x: crest - .62 * (x - peak)
    q.shingles(1, [(peak, 10.3, crest), (peak, 7.5, crest), (17.4, 7.5, slope(17.4)), (right, 9.65, slope(right)), (right, 10.3, slope(right))])
    q.face("stucco", [(right - .25, 9.95, top - .05), (left + .25, 9.95, top - .05), (left + .25, 9.95, edge + .1),
                      (peak, 9.95, crest - .05), (right - .25, 9.95, slope(right) + .1)], [(0, 0), (.9, 0), (.9, .1), (.45, .36), (0, .1)])
    for x, z, s in ((right, slope(right), 1), (left, edge, -1)):
        board = [(x, 10.3, z - .22), (peak, 10.3, crest - .22), (peak, 10.3, crest), (x, 10.3, z)]
        below = [(x, 9.95, z - .22), (peak, 9.95, crest - .22), board[1], board[0]]
        q.face("trim", board if s > 0 else board[::-1])
        q.face("soffit", below if s > 0 else below[::-1])
    q.eave((left, 10.3, edge), (left, 6.6, edge), (.25, 0))
    q.vent(peak, 9.95, crest - .85, .24)
    q.eave((22.8, 10.3, 5.25), (right, 10.3, 5.25), (0, -.35))

    # Hips over the fronts of both wings
    q.shingles(0, [(11.9, 10.3, 5.25), (2.9, 10.3, 5.25), (5.2, 7.55, 6.76), (9.6, 7.55, 6.76)])
    q.shingles(0, [(22.8, 10.3, 5.25), (19.2, 10.3, 5.25), (17.5, 7.55, 6.76), (20.56, 7.55, 6.76)])

    # End bay under a hipped roof
    side, eave = 26.85, main(7.15)
    brick((26.5, 6.85), (22.8, 6.85), 5.35)
    plain((26.5, 6.85), (22.8, 6.85), 1.85)
    brick((26.5, 0), (26.5, 6.85), 5.35)
    plain((26.5, 0), (26.5, 6.85), 1.5, 4.7)
    q.shingles(0, [(side, 7.15, eave), (22.7, 7.15, eave), (18.35, 0, main(0)), (22.6, 0, main(0))])
    q.shingles(1, [(side, 0, eave), (side, 7.15, eave), (22.6, 0, main(0))])
    q.eave((side, 7.15, eave), (22.8, 7.15, eave), (0, -.3))
    q.eave((side, 0, eave), (side, 7.15, eave), (-.35, 0))

    # Stair passage, open from side to side, with brick piers under the stair roof
    l, r, front, head = 11.5, 14.75, 11.9, top - .3
    under = main(front) - .15
    for x0, x1 in ((l - .4, l), (r - .4, r)):
        brick((x1, front), (x0, front), under)
        for a, b, x in (((x1, 9.95), (x1, front), x1), ((x0, front), (x0, 9.95), x0)):
            z = [main(p[1]) - .12 for p in (a, b)]
            brick(a, b, z[0], top=z[1])
    q.shingles(0, [(15.05, 12.25, main(12.25)), (10.8, 12.25, main(12.25)), (10.8, 7.0, main(7)), (15.05, 7.0, main(7))])
    q.shingles(0, [(15.3, 7.0, main(7)), (10.8, 7.0, main(7)), (7.4, 0, main(0)), (18.35, 0, main(0))])
    q.eave((15.05, 12.25, main(12.25)), (10.8, 12.25, main(12.25)), (0, -.4), drop=.3)
    rake(q, main, 15.05, 9.6, 12.25, 1)
    rake(q, main, 10.8, 9.6, 12.25, -1)
    q.face("shade", [(l, 8.0, head), (r, 8.0, head), (r, 0, head), (l, 0, head)])
    q.face("shade", [(l, front, under - .1), (r, front, under - .1), (r, 8.0, head), (l, 8.0, head)])
    q.deck(l, r, 0, front, 0, thick=1.4, under=False)
    for x, s in ((l + .03, 1), (r - .03, -1)):
        for floor in range(2):
            z = floor * storey + .03
            door = [(x, .5, z), (x, 1.45, z), (x, 1.45, z + 2.1), (x, .5, z + 2.1)]
            q.face("door", door if s > 0 else door[::-1])
    back, lip, z = 2.9, 6.9, storey                         # stair on one side, clear of the footpath
    if stairs:
        lane = r - 1.15 if outer else l + 1.1
        walk, climb = ((l, lane), (lane, r)) if outer else ((lane, r), (l, lane))
        q.deck(l, r, 0, back, z)
        q.deck(*walk, back, lip, z)
        q.pickets = .84
        edge = (lane, back), (lane, lip)
        q.rail(*(edge[::-1] if outer else edge), z)
        q.pickets = .48
        q.rail((walk[1], lip - .05), (walk[0], lip - .05), z)
        q.flight(climb[0] + .05, climb[1] - .05, lip - .05, back, 0, z, rise=.25)
    else:
        q.deck(l, r, 0, lip, z)
        q.rail((r, lip - .05), (l, lip - .05), z)

    solid = lambda *box: block_solid(q, *box)
    foot = BASE + .4
    solid(0, 3.3, 0, 6.9, foot, top)
    solid(3.3, l, 0, 9.95, foot, top)
    solid(l - .4, l, 9.95, front, foot, under)
    solid(r - .4, r, 9.95, front, foot, under)
    solid(r, 22.8, 0, 9.95, foot, top)
    solid(22.8, 26.5, 0, 6.85, foot, top)
    solid(l, r, 0, lip, storey - .3, storey)
    if stairs:
        solid(*climb, back, lip - .5, foot, 1.4)


def twin(m):
    signs = m.solids["numberSigns"] = []
    for sx in (1, -1):
        for sy in (1, -1):
            q = Quarter(m, m.recipe["place"], sx, sy)
            twin_quarter(q, sy > 0, m.recipe["stairOuter"][0 if sx > 0 else 1])
            for p, out in [((7.4, 9.95), (7.4, 10.95))] + ([((26.5, 3.1), (27.5, 3.1))] if sy > 0 else []):
                p, out = q.at(*p), q.at(*out)
                signs.append([round(v, 3) for v in (*p, out[0] - p[0], out[1] - p[1], m.level(2.9), .9)])


def club_frame(q, a, b):
    """Point t metres along the wall a to b and `out` metres in front of it."""
    length = math.dist(a, b)
    u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return lambda t, out=0: (a[0] + u[0] * t + u[1] * out, a[1] + u[1] * t - u[0] * out)


def club_end(q, a, b, profile, tile, foot, vent=.3, over=.4):
    """Gable end over the wall a to b with rake boards. `profile`: (metres along the wall, height) of the roof
    from its left edge over the ridge to its right edge."""
    length = math.dist(a, b)
    at = club_frame(q, a, b)
    (t0, z0), (mid, peak), (t1, z1) = profile
    z = lambda t: (z0 + (peak - z0) * (t - t0) / (mid - t0) if t < mid else peak + (z1 - peak) * (t - mid) / (t1 - mid)) - .04
    size = 2.9 if tile == "brick" else 5.4
    cuts = sorted({0, mid, length, *(size * i for i in range(1, math.ceil(length / size)))})
    for l, r in zip(cuts, cuts[1:]):                         # one piece per tile width, at the wall's own scale
        n = math.floor((l + r) / 2 / size)
        piece = [p for p in ((l, foot), (r, foot), (r, z(r)), (l, z(l))) if p[1] >= foot]
        q.face(tile, [(*at(t), h) for t, h in piece], [(t / size - n, min(1, (h - foot) / size)) for t, h in piece])
    for (l, h0), (r, h1) in zip(profile, profile[1:]):
        p, e = at(l, over), at(r, over)
        q.face(q.edge, [(*p, h0 - .24), (*e, h1 - .24), (*e, h1), (*p, h0)])
        q.face("soffit", [(*at(l), h0 - .24), (*at(r), h1 - .24), (*e, h1 - .24), (*p, h0 - .24)])
    if vent:
        ring = [(math.cos(i * math.tau / 10), math.sin(i * math.tau / 10)) for i in range(10)]
        for finish, r, out in (("ring", vent * 1.3, .05), ("louvre", vent, .07)):
            q.face(finish, [(*at(mid + r * c, out), peak - 2.9 * vent + r * s) for c, s in ring],
                   [(.5 + .5 * c, .5 + .5 * s) for c, s in ring])


def club_gable(q, a, b, low, peak, tile, foot, vent=.3, over=.4, reach=.4):
    """Even gable over the wall a to b. `low` is the roof height `reach` beyond the wall."""
    length = math.dist(a, b)
    club_end(q, a, b, [(-reach, low), (length / 2, peak), (length + reach, low)], tile, foot, vent, over)


def club_wing(q, a, b, low, peak, back, crest, reach=.35, over=.4):
    """Roof behind the gable a to b: its eaves run back `back` metres and its ridge `crest` metres."""
    length = math.dist(a, b)
    at = club_frame(q, a, b)
    axis = 0 if abs(b[1] - a[1]) > abs(b[0] - a[0]) else 1
    ridge = (*at(length / 2, over), peak), (*at(length / 2, -crest), peak)
    left = (*at(-reach, over), low), (*at(-reach, -back), low)
    right = (*at(length + reach, over), low), (*at(length + reach, -back), low)
    q.shingles(axis, [left[1], left[0], ridge[0], ridge[1]])
    q.shingles(axis, [right[0], right[1], ridge[1], ridge[0]])
    for p, r, t in ((*left[::-1], 0), (*right, length)):
        wall, edge = at(t), at(-reach if t == 0 else length + reach)
        q.eave(p, r, (wall[0] - edge[0], wall[1] - edge[1]))


def club_pier(q, x0, x1, y0, y1, z1):
    """Brick pier, solid for the cart."""
    for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        q.wall(a, b, BASE, z1, "brick", 2.9)
    block_solid(q, x0, x1, y0, y1, BASE + .4, z1)


def club_floor(q, m, x0, x1, y0, y1):
    """Porch floor, level with the doors, that can be walked on."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    q.face("deck", [(*p, .05) for p in ring])
    for a, b in zip(ring, ring[1:] + ring[:1]):
        q.face("trim", [(*a, -1.4), (*b, -1.4), (*b, .05), (*a, .05)])
    m.solids["paving"].append([[*q.at(*p), .05] for p in ring])


def club_post(q, a, b, t, z0, z1, wide=.09, out=.09):
    """Downpipe on the wall a to b."""
    at = club_frame(q, a, b)
    for (t0, d0), (t1, d1) in (((-wide, 0), (-wide, out)), ((-wide, out), (wide, out)), ((wide, out), (wide, 0))):
        p, r = at(t + t0 / 2, d0), at(t + t1 / 2, d1)
        q.face("trim", [(*p, z0), (*r, z0), (*r, z1), (*p, z1)])


def club_door(q, a, b, t, width, tile="door", height=2.15):
    """Door in a raised frame."""
    at = club_frame(q, a, b)
    for grow, out, finish in ((.11, .04, "trim"), (0, .07, tile)):
        p, r = at(t - width / 2 - grow, out), at(t + width / 2 + grow, out)
        q.face(finish, [(*p, .03), (*r, .03), (*r, height + grow), (*p, height + grow)])


def club_lamp(q, a, b, t, z=2.2):
    """Small wall lamp, as beside the doors in the photo."""
    at = club_frame(q, a, b)
    l, r, L, R = at(t - .09), at(t + .09), at(t - .09, .16), at(t + .09, .16)
    for p, s in ((L, R), (l, L), (R, r)):
        q.face("rail", [(*p, z), (*s, z), (*s, z + .26), (*p, z + .26)])
    q.face("rail", [(*L, z + .26), (*R, z + .26), (*r, z + .26), (*l, z + .26)])


def club_phase_4(m):
    """Phase 4 Clubhouse. The pool side is web photo 103, confirmed by the owner; the roof is the laser scan's.

    x runs across the building and y along it; the pool lies at -x. A hipped main roof has gables to the east
    and south, a lower gabled wing to the north, and on the pool side a brick gable (north) and an open
    gabled porch on brick piers. The north, east and south walls are in no photo: their doors are the mapped
    entrances and their windows are unverified.
    """
    q = Quarter(m, m.recipe["place"], 1, 1)
    q.pickets = .16
    top, low = 2.62, 2.6                                     # wall top and roof edge
    brick = lambda a, b, z0=BASE, z1=top, **k: q.wall(a, b, z0, z1, "brick", 2.9, **k)
    glazed = lambda a, b, *spans: q.windows(a, b, BASE, top, "brick", spans, size=2.9, sill=.72, head=2.2, storey=3, floors=1)

    # Main roof: one long west slope, the raised middle with its hips, and the east and south wings
    N, C, X, S = (-1.06, 4.745), (1.75, .3, 6.29), (3.4, -1.15, 5.4), (3.4, -5.56, 5.4)
    hip, end, west = (1.75, -3.94, 6.29), (-1.06, 2.81, N[1]), -4.96
    q.shingles(1, [(west, 11.75, low), (west, -10.65, low), hip, C, end, (N[0], 11.75, N[1])])
    q.shingles(1, [(2.84, 6.3, low), (2.84, 11.75, low), (N[0], 11.75, N[1]), end])
    q.shingles(0, [(8.96, 6.3, low), (2.84, 6.3, low), end, C, (8.96, .3, C[2])])
    q.shingles(0, [(7.77, -5.7, low), (8.96, -5.7, low), (8.96, .3, C[2]), C, X])
    q.shingles(1, [X, C, hip, S])
    q.shingles(0, [(west, -10.65, low), (-.97, -10.65, low), S, hip])
    q.shingles(1, [(7.77, -10.65, low), (7.77, -5.7, low), X, (3.4, -10.65, X[2])])
    q.shingles(1, [(-.97, -10.65, low), (3.4, -10.65, X[2]), S])

    # Roofs of the two gables on the pool side, running back into the west slope
    def wing(x, y, half, peak, front=None):
        back = west + (peak - low) / .55
        q.shingles(0, [(west, y + half, low), (x, y + half, low), (x, y, peak), (back, y, peak)])
        q.shingles(0, [(x, y - half, low), (west, y - half, low), (back, y, peak), (x, y, peak)])
        q.eave((west, y + half, low), (x, y + half, low), (0, -.35))
        q.eave((x, y - half, low), (west, y - half, low), (0, .35))
    wing(-7.5, 8.46, 3.29, 4.3)
    wing(-6.2, -6.5, 2.2, 4.12)

    # Eaves with their gutters
    for a, b, inward in (((west, 5.17), (west, -4.3), (.39, 0)), ((west, -8.7), (west, -10.65), (.39, 0)),
                         ((2.84, 6.3), (2.84, 11.75), (-.41, 0)), ((8.96, 6.3), (2.84, 6.3), (0, -.4)),
                         ((7.77, -5.7), (8.96, -5.7), (0, .37)), ((7.77, -10.65), (7.77, -5.7), (-.4, 0)),
                         ((west, -10.65), (-.97, -10.65), (0, .4))):
        q.eave((*a, low), (*b, low), inward)

    # Pool side, north to south
    door, side = (-7.1, 11.35), (-7.1, 5.58)
    brick(door, side)
    club_gable(q, door, side, low, 4.3, "brick", top, vent=0)
    club_door(q, door, side, 2.3, 1.05, "shade")
    club_lamp(q, door, side, 3.35, 1.62)
    club_lamp(q, door, side, 2.3, 2.42)
    brick(side, (-4.57, 5.58))
    long = (-4.57, 5.58), (-4.57, -4.4)
    glazed(*long, (2.6, 3.8))
    club_door(q, *long, 8.55, 1.0, "slider")
    club_post(q, *long, .16, 0, 2.45)

    # Porch: brick piers under a stucco gable, open to the front and the north
    front, inner, l, r = -5.8, -3.3, -8.65, -4.35
    club_pier(q, front, front + .7, -5.25, r, 2.4)
    club_pier(q, front, front + .7, l, l + .9, 2.4)
    brick((-4.57, l), (-4.57, -10.25))
    brick((front + .7, l), (-4.57, l))
    brick((-4.57, r), (inner, r))
    brick((inner, r), (inner, l))
    brick((inner, l), (-4.57, l))
    brick((-4.57, l), (front + .7, l), z1=2.38)
    club_door(q, (inner, r), (inner, l), 1.5, 1.7, "slider")
    club_gable(q, (front, r), (front, l), low, 4.12, "stucco", 2.38, vent=.27, reach=.05)
    q.face("trim", [(front - .03, r, 2.34), (front - .03, l, 2.34), (front - .03, l, 2.5), (front - .03, r, 2.5)])
    q.face("soffit", [(front, l, 2.38), (front, r, 2.38), (inner, r, 2.38), (inner, l, 2.38)])
    q.wall((-4.57, r), (front, r), 2.38, top, "stucco", 5.4)
    q.deck(front, inner, l, r, 0, thick=1.4, under=False)
    q.face("trim", [(front, r, -1.4), (front, l, -1.4), (front, l, .02), (front, r, .02)])
    q.rail((front + .3, -5.25), (front + .3, l + .9), 0, 1.25)
    club_lamp(q, (front, r), (front, l), .45, 1.95)
    club_lamp(q, (front, r), (front, l), 3.85, 1.95)

    # South: the hip corner and the south gable
    south = (-4.57, -10.25), (7.37, -10.25)
    glazed(*south, (1.4, 2.6), (5.9, 7.3), (8.7, 10.1))
    club_gable(q, (-.57, -10.25), (7.37, -10.25), low, X[2], "stucco", top)
    club_post(q, *south, .16, 0, 2.45)

    # East: the entrance under the main gable
    glazed((7.37, -10.25), (7.37, -5.33), (1.7, 3.1))
    brick((7.37, -5.33), (8.56, -5.33))
    east = (8.56, -5.33), (8.56, 5.93)
    glazed(*east, (4.9, 6.3), (7.6, 9.0))
    club_door(q, *east, 1.97, 1.8, "slider")
    club_gable(q, *east, low, C[2], "stucco", top, vent=.36)
    club_post(q, *east, 11.1, 0, 2.45)
    glazed((8.56, 5.93), (2.43, 5.93), (1.3, 2.5), (3.9, 5.1))

    # East porch: the scan's gable over the mapped canopy; its piers repeat the pool porch
    edge, y, half, peak = 10.8, -2.7, 2.6, 4.4
    for y0, y1 in ((y - half, y - half + .8), (y + half - .8, y + half)):
        club_pier(q, edge - .8, edge, y0, y1, 2.4)
    club_wing(q, (edge, y - half), (edge, y + half), low, peak, 2.3, 2.3)
    club_gable(q, (edge, y - half), (edge, y + half), low, peak, "stucco", 2.38, reach=.35)
    for a, b in (((8.56, y - half), (edge, y - half)), ((edge, y + half), (8.56, y + half))):
        q.wall(a, b, 2.38, top, "stucco", 5.4)
    q.face("soffit", [(8.56, y + half, 2.38), (edge, y + half, 2.38), (edge, y - half, 2.38), (8.56, y - half, 2.38)])
    club_floor(q, m, 8.56, edge, y - half, y + half)
    club_lamp(q, (edge, y - half), (edge, y + half), .4, 1.95)
    club_lamp(q, (edge, y - half), (edge, y + half), 4.8, 1.95)

    # North wing
    glazed((2.43, 5.93), (2.43, 11.35), (2.1, 3.3))
    north = (2.43, 11.35), (-4.57, 11.35)
    glazed(*north, (1.0, 2.2), (5.5, 6.7))
    club_door(q, *north, 4.15, 1.8, "slider")
    club_gable(q, *north, low, N[1], "stucco", top)
    brick(north[1], door)

    # Vents and pipes on the west slope, as in the photo
    slope = lambda x: low + .55 * (x - west)
    for x, y, r, h in ((-1.2, 1.6, .06, .5), (-2.3, 3.4, .06, .4), (.4, -1.2, .17, .22), (-1.6, -2.6, .06, .4)):
        z0, z1 = slope(x - r) - .02, slope(x + r) + h
        ring = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            q.face("rail", [(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
        q.face("rail", [(*p, z1) for p in ring])

    for cfg in m.recipe.get("access", []):
        m.access(cfg)
    foot = BASE + .4
    for box in ((-4.57, 2.43, 5.93, 11.35), (-7.1, -4.57, 5.58, 11.35), (-4.57, 8.56, r, 5.93), (inner, 7.37, l, r),
                (-4.57, 7.37, -10.25, l), (7.37, 8.56, -5.33, r)):
        block_solid(q, *box, foot, top)
    block_solid(q, front + .25, front + .35, l + .9, -5.25, foot, 1.25)


def club_phase_2(m):
    """Phase 2 Clubhouse. The roof is the laser scan's. The village aerial (reference 21) shows the north half of the
    pool side: a tall gable on piers, then a covered walk along a brick wall to a post at the corner.

    x runs across the building with the pool at +x, y along it. The long roof steps back three times on its west
    side. The doors are the mapped entrances; windows and the west, north and south walls are in no photo.
    The map draws the building 1.2 m west of the scan; the model stands on the mapped spot, by its paths.
    """
    q = Quarter(m, m.recipe["place"], 1, 1)
    brick = lambda a, b, z1, **k: q.wall(a, b, BASE, z1, "brick", 2.9, **k)
    glazed = lambda a, b, z1, *spans: q.windows(a, b, BASE, z1, "brick", spans, size=2.9, sill=.72, head=2.2, storey=3, floors=1)
    east = lambda x: 7.1 - .5 * x
    face, post, lip, short = 6.9, 8.95, 9.3, 7.3             # east wall, piers, eave over the walk, eave without it
    g0, g1, high = .6, 5.8, 3.3                             # tall gable on the pool side

    # Long roof in four steps: [wall, eave, height at x = 0, ridge, from, to]
    A, B, C = (-6.2, -6.6, 5.7, 1.4), (-4.0, -4.4, 4.8, 2.3), (-2.65, -3.05, 4.05, 3.05)
    for (wall, eave, rise, ridge), y0, y1 in ((B, -11.4, -8.3), (A, -8.6, -6.1), (A, -6.1, -.3), (A, -.3, 2.4),
                                             (B, 2.1, 8.6), (C, 8.3, 11.4)):
        z = lambda x: rise + .5 * x
        gable = y0 == -6.1                                   # behind the west gable the roof starts at the wall
        eave = wall if gable else eave
        q.shingles(1, [(eave, y1, z(eave)), (eave, y0, z(eave)), (ridge, y0, z(ridge)), (ridge, y1, z(ridge))])
        if not gable:
            q.eave((eave, y1, z(eave)), (eave, y0, z(eave)), (wall - eave, 0))
    for x, ridge, y0, y1 in ((short, 2.3, -11.4, -8.6), (short, 1.4, -8.6, -4.1), (lip, 1.4, -4.1, g0), (short, 1.4, g0, 2.4),
                             (short, 2.3, 2.4, g1), (lip, 2.3, g1, 8.6), (lip, 3.05, 8.6, 11.4)):
        q.shingles(1, [(x, y0, east(x)), (x, y1, east(x)), (ridge, y1, east(ridge)), (ridge, y0, east(ridge))])
    q.eave((short, -11.4, east(short)), (short, -4.1, east(short)), (face - short, 0))
    for y0, y1 in ((-4.1, g0), (g1, 11.4)):
        q.eave((lip, y0, east(lip)), (lip, y1, east(lip)), (-.4, 0))

    # Walls and boards where the roof steps
    for (wall, eave, rise, ridge), (inner, _, drop, crest), y, s in ((A, B, -8.3, -1), (A, B, 2.1, 1), (B, C, 8.3, 1)):
        z, low = (lambda x: rise + .5 * x), (lambda x: drop + .5 * x)
        a, b = ((wall, y), (inner, y)) if s < 0 else ((inner, y), (wall, y))
        foot, head = z(wall) - .05, low(inner)
        brick(a, b, foot if s < 0 else head, top=head if s < 0 else foot)
        cheek = [(wall, y, foot), (inner, y, head), (crest, y, low(crest)), (ridge, y, z(ridge)), (wall, y, z(wall))]
        flat = [(.05 + (p[0] - wall) / 9.5, min(1, (p[2] - foot) / 5.4)) for p in cheek]
        q.face("stucco", cheek if s < 0 else cheek[::-1], flat if s < 0 else flat[::-1])
        for x0, x1 in ((eave, ridge), (ridge, crest)):
            h = z if x1 == ridge else east
            board = [(x0, y + .3 * s, h(x0) - .22), (x1, y + .3 * s, h(x1) - .22), (x1, y + .3 * s, h(x1)), (x0, y + .3 * s, h(x0))]
            q.face("trim", board if s < 0 else board[::-1])

    # West: a steep gable over a recessed entrance
    y0, y1, low, peak = -5.7, -.7, 2.6, 5.35
    front = -6.2
    club_wing(q, (front, y1), (front, y0), low, peak, 0, 5.55, reach=.4)
    club_gable(q, (front, y1 + .4), (front, y0 - .4), low, peak, "stucco", 2.38, vent=.36, reach=.01)
    d0, d1, inner = -4.6, -1.8, -4.6
    brick((front, y1), (front, d1), 2.4)
    brick((front, d0), (front, y0), 2.4)
    brick((front, d1), (inner, d1), 2.4)
    brick((inner, d1), (inner, d0), 2.4)
    brick((inner, d0), (front, d0), 2.4)
    club_door(q, (inner, d1), (inner, d0), 1.4, 1.8, "slider")
    q.face("soffit", [(front, d0, 2.38), (front, d1, 2.38), (inner, d1, 2.38), (inner, d0, 2.38)])
    club_floor(q, m, front, inner, d0, d1)
    for t in (.55, 4.45):
        club_lamp(q, (front, y1), (front, y0), t, 1.95)
    glazed((-6.2, 2.1), (-6.2, y1), 2.55, (.7, 2.1))
    glazed((-6.2, y0), (-6.2, -8.3), 2.55, (.6, 2.0))
    glazed((-4.0, 8.3), (-4.0, 2.1), 2.75, (1.0, 2.4), (3.8, 5.2))
    brick((-4.0, -8.3), (-4.0, -11.0), 2.75)
    glazed((-2.65, 11.0), (-2.65, 8.3), 2.7, (.8, 1.9))
    club_post(q, (-4.0, 8.3), (-4.0, 2.1), 6.0, 0, 2.6)

    # South and north ends
    south = (-4.0, -11.0), (face, -11.0)
    glazed(*south, 2.6, (1.0, 2.4))
    for t in (4.84, 8.92):
        club_door(q, *south, t, 1.0)
        club_lamp(q, *south, t, 2.35)
    club_end(q, *south, [(-.4, 2.6), (6.3, 5.95), (11.3, east(short))], "stucco", 2.6, vent=.36)
    north = (face, 11.0), (-2.65, 11.0)
    brick(*north, 2.38)
    for t in (3.44, 6.94):
        club_door(q, *north, t, 1.0)
        club_lamp(q, *north, t, 2.35 - .15)
    club_end(q, (post, 11.0), (-2.65, 11.0), [(post - lip, east(lip)), (5.9, 5.575), (12.0, 2.525)], "stucco", 2.38, vent=.36)

    # Pool side: windows to the south, then the covered walk and the tall gable
    glazed((face, -11.0), (face, -4.1), 3.45, (1.2, 2.6), (4.2, 5.6))
    brick((face, -4.1), (face, g0), 2.4)
    q.windows((face, g0), (face, g1), BASE, high, "brick", [(.5, 1.6), (3.6, 4.7)], size=2.9, sill=.3, head=2.4, storey=3, floors=1)
    club_door(q, (face, g0), (face, g1), 2.6, 1.7, "slider")
    brick((face, g1), (face, 11.0), 2.4)
    for y0, y1, z1 in ((-4.0, -3.55, 2.4), (g0, g0 + .6, high), (g1 - .6, g1, high), (10.55, 11.0, 2.4)):
        club_pier(q, post - .45, post, y0, y1, z1)
    for y0, y1 in ((-4.1, g0), (g1, 11.0)):
        q.face("soffit", [(face, y1, 2.38), (post, y1, 2.38), (post, y0, 2.38), (face, y0, 2.38)])
        q.wall((post, y0), (post, y1), 2.38, 2.6, "stucco", 5.4)
    q.wall((face, -4.1), (post, -4.1), 2.38, east(face) - .05, "stucco", 5.4, top=east(post) - .05)
    club_wing(q, (post, g0), (post, g1), 3.45, 5.35, post - 7.3, post - 3.5, reach=.4)
    club_gable(q, (post, g0), (post, g1), 3.45, 5.35, "stucco", high - .02, vent=.32)
    q.face("soffit", [(face, g1, high), (post, g1, high), (post, g0, high), (face, g0, high)])
    for y, s in ((g0, 1), (g1, -1)):                         # sides of the raised bay, inside and above the walk's roof
        side = [(face, y, 2.38), (post, y, 2.38), (post, y, high), (face, y, high)]
        q.face("stucco", side[::-1] if s > 0 else side, [(0, 0), (.4, 0), (.4, .2), (0, .2)])
        side = [(post, y, east(post)), (7.3, y, 3.45), (post, y, 3.45)]
        q.face("stucco", side[::-1] if s > 0 else side, [(0, 0), (.3, .15), (0, .15)])
    for t in (.3, 4.9):
        club_lamp(q, (post, g0), (post, g1), t, 2.3)

    for cfg in m.recipe.get("access", []):
        m.access(cfg)
    for box in ((-6.2, inner, -8.3, d0), (-6.2, inner, d1, 2.1), (inner, face, -8.3, 2.1), (-4.0, face, -11.0, -8.3),
                (-4.0, face, 2.1, 8.3), (-2.65, face, 8.3, 11.0)):
        block_solid(q, *box, BASE + .4, 2.6)


def club_laundry(m):
    """Phase 1 Laundry. The roof is the laser scan's. The village aerial (reference 21) shows the south side: a row of
    windows to the right of a gabled porch. The door is the mapped entrance; the other sides are in no photo."""
    q = Quarter(m, m.recipe["place"], 1, 1)
    x0, x1, y0, y1, low, ridge = -5.0, 6.8, -3.2, 3.4, 2.6, 5.38
    glazed = lambda a, b, *spans: q.windows(a, b, BASE, low, "brick", spans, size=2.9, sill=.8, head=2.1, storey=3, floors=1)
    mid = (y0 + y1) / 2
    q.shingles(0, [(x0 - .4, y0 - .4, low), (x1 + .4, y0 - .4, low), (x1 + .4, mid, ridge), (x0 - .4, mid, ridge)])
    q.shingles(0, [(x1 + .4, y1 + .4, low), (x0 - .4, y1 + .4, low), (x0 - .4, mid, ridge), (x1 + .4, mid, ridge)])
    q.eave((x1 + .4, y1 + .4, low), (x0 - .4, y1 + .4, low), (0, -.4))

    # South side with its porch
    door, half, front, peak = -1.48, 2.1, -4.75, 4.0
    q.eave((x0 - .4, y0 - .4, low), (door - half - .35, y0 - .4, low), (0, .4))
    q.eave((door + half + .35, y0 - .4, low), (x1 + .4, y0 - .4, low), (0, .4))
    glazed((x0, y0), (x1, y0), (.35, 1.25), (6.2, 7.2), (7.7, 8.7), (9.2, 10.2), (10.6, 11.4))
    club_door(q, (x0, y0), (x1, y0), door - x0, 1.7, "slider")
    a, b = (door - half, front), (door + half, front)
    club_wing(q, a, b, low, peak, 1.15, 1.15 + 1.4 / .742)
    club_gable(q, a, b, low, peak, "stucco", 2.38, vent=.26, reach=.35)
    for x in (a[0], b[0] - .6):
        club_pier(q, x, x + .6, front, front + .6, 2.4)
    for p, r in (((a[0], y0), a), (b, (b[0], y0))):
        q.wall(p, r, 2.38, low, "stucco", 5.4)
    q.face("soffit", [(a[0], y0, 2.38), (b[0], y0, 2.38), (*b, 2.38), (*a, 2.38)])
    club_floor(q, m, a[0], b[0], front, y0)
    club_lamp(q, a, b, .3, 1.95)
    club_lamp(q, a, b, 2 * half - .3, 1.95)

    # The other sides
    glazed((x1, y0), (x1, y1), (2.6, 4.0))
    glazed((x1, y1), (x0, y1), (2.2, 3.4), (7.8, 9.0))
    glazed((x0, y1), (x0, y0))
    club_door(q, (x0, y1), (x0, y0), 3.3, 1.0)
    for wall in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        club_gable(q, *wall, low, ridge, "stucco", low, vent=.32)
    club_post(q, (x0, y0), (x1, y0), 11.65, 0, 2.45)
    for x, y, h in ((1.8, 1.5, .5), (4.4, 1.2, .4), (.4, -1.0, .4)):       # dryer and pipe vents
        z = ridge - .742 * abs(y - mid)
        ring = [(x - .09, y - .09), (x + .09, y - .09), (x + .09, y + .09), (x - .09, y + .09)]
        for p, r in zip(ring, ring[1:] + ring[:1]):
            q.face("rail", [(*p, z - .1), (*r, z - .1), (*r, z + h), (*p, z + h)])
        q.face("rail", [(*p, z + h) for p in ring])

    for cfg in m.recipe.get("access", []):
        m.access(cfg)
    block_solid(q, x0, x1, y0, y1, BASE + .4, low)


def mail_shelter(m):
    """Mail shelter: an open porch with a wall of mailboxes, and a brick room behind it.

    The owner's photo 48 (the one beside Building 67) shows the front and one side; the owner says all the shelters
    look alike. Roof sizes, heights and directions are from the scan, where Phases 2 and 3 have a pyramid instead of
    gables. The back is in no photo. The open end faces the nearest street or walk, which only photo 48 confirms.
    """
    place, wide, deep, peak = (m.recipe[k] for k in ("place", "wide", "deep", "peak"))
    q = Quarter(m, place, 1, 1)
    q.edge = "white"
    OVER, LOW, OPEN = .4, 2.75, 2.45
    x1, y1 = wide / 2 - OVER, deep / 2 - OVER
    x0, y0 = -x1, -y1                                        # the front is y0
    back = y0 + min(3.2, (y1 - y0) * .52)                    # wall with the mailboxes
    front, rear = ((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))
    a, b, c, d = ((x, y, LOW) for x, y in ((x0 - OVER, y0 - OVER), (x1 + OVER, y0 - OVER), (x1 + OVER, y1 + OVER), (x0 - OVER, y1 + OVER)))
    if m.recipe.get("hipped"):
        top = (0, 0, peak)
        for p, r, axis, inward in ((a, b, 0, (0, OVER)), (b, c, 1, (-OVER, 0)), (c, d, 0, (0, -OVER)), (d, a, 1, (OVER, 0))):
            q.shingles(axis, [p, r, top])
            q.eave(p, r, inward)
        q.wall(*front, OPEN, LOW, "stucco", 5.4)
        q.wall(*rear, BASE, LOW, "brick", 2.9)
    else:
        f, g = (0, y0 - OVER, peak), (0, y1 + OVER, peak)
        q.shingles(1, [b, c, g, f])
        q.shingles(1, [d, a, f, g])
        q.eave(b, c, (-OVER, 0))
        q.eave(d, a, (OVER, 0))
        club_gable(q, *front, LOW, peak, "stucco", OPEN, vent=.27)
        q.wall(*rear, BASE, LOW, "brick", 2.9)
        club_gable(q, *rear, LOW, peak, "brick", LOW, vent=0)
        rise = (peak - LOW) * OVER / (x1 + OVER)              # closes the ends of the eaves
        for s, y in ((1, y0), (-1, y1)):
            q.face("white", [(s * x1, y, LOW - .2), (s * (x1 + OVER), y, LOW - .2), (s * x1, y, LOW + rise)])
            q.face("white", [(-s * x1, y, LOW + rise), (-s * (x1 + OVER), y, LOW - .2), (-s * x1, y, LOW - .2)])
    # porch: ceiling, corner posts, beams over the open sides
    q.face("soffit", [(x0, back, OPEN), (x1, back, OPEN), (x1, y0, OPEN), (x0, y0, OPEN)])
    q.wall((x1, y0), (x1, back), OPEN, LOW, "stucco", 5.4)
    q.wall((x0, back), (x0, y0), OPEN, LOW, "stucco", 5.4)
    for l, r in ((x0, x0 + .6), (x1 - .6, x1)):
        n = y0 + .5
        for p, s in (((l, y0), (r, y0)), ((r, y0), (r, n)), ((r, n), (l, n)), ((l, n), (l, y0))):
            q.wall(p, s, BASE, OPEN, "stucco", 5.4)
        block_solid(q, l, r, y0, n, BASE + .4, OPEN)
    club_floor(q, m, x0 + .03, x1 - .03, y0 + .03, back)      # just inside the posts' faces
    # wall of mailboxes in its white frame, with a notice board beside it
    q.wall((x0, back), (x1, back), .05, OPEN, "stucco", 5.4)
    half, mid = min(1.55, x1 - .75), .3
    for grow, out, tile in ((.1, .04, "white"), (0, .07, "mail")):
        q.face(tile, [(mid - half - grow, back - out, .85 - grow), (mid + half + grow, back - out, .85 - grow),
                      (mid + half + grow, back - out, 1.8 + grow), (mid - half - grow, back - out, 1.8 + grow)])
    l, r = mid - half - .7, mid - half - .2
    q.face("white", [(l, back - .05, .8), (r, back - .05, .8), (r, back - .05, 1.85), (l, back - .05, 1.85)])
    q.face("ring", [(l + .05, back - .07, .85), (r - .05, back - .07, .85), (r - .05, back - .07, 1.8), (l + .05, back - .07, 1.8)])
    # brick room: a tall louvre on one side, a door on the other
    q.wall((x1, back), (x1, y1), BASE, LOW, "brick", 2.9)
    q.wall((x0, y1), (x0, back), BASE, LOW, "brick", 2.9)
    at = club_frame(q, (x1, back), (x1, y1))
    t = (y1 - back) * .45
    q.face("louvre", [(*at(t - .4, .04), .85), (*at(t + .4, .04), .85), (*at(t + .4, .04), 2.45), (*at(t - .4, .04), 2.45)])
    if y1 - back > 1.6:
        club_door(q, (x0, y1), (x0, back), (y1 - back) / 2, .95)
    block_solid(q, x0, x1, back, y1, BASE + .4, LOW)
    club_lamp(q, *front, x1 - x0 - .3, 1.95)
    club_post(q, (x1, y0), (x1, back), .12, 0, OPEN, .05, .08)
    q.face("rail", [(x1 - .5, y0 - .03, 1.5), (x1 - .1, y0 - .03, 1.5), (x1 - .1, y0 - .03, 1.78), (x1 - .5, y0 - .03, 1.78)])
    # roof vent
    x, y = x1 * .3, (back + y1) / 2
    z = LOW + (peak - LOW) * min(1 - abs(x) / (x1 + OVER), 1 - abs(y) / (y1 + OVER) if m.recipe.get("hipped") else 1)
    ring = [(x - .13, y - .13), (x + .13, y - .13), (x + .13, y + .13), (x - .13, y + .13)]
    for p, r in zip(ring, ring[1:] + ring[:1]):
        q.face("shade", [(*p, z - .12), (*r, z - .12), (*r, z + .45), (*p, z + .45)])
    q.face("shade", [(*p, z + .45) for p in ring])


def clubhouse(m):
    {"phase_4": club_phase_4, "phase_2": club_phase_2, "laundry": club_laundry}[m.recipe["club"]](m)


FORMS = {"village_walk_up": walk_up, "village_wings": winged, "village_pavilions": pavilions,
         "village_gabled": gabled, "village_steep": steep,
         "village_tall": tall, "village_compact": compact,
         "village_offset": offset, "village_square": square, "village_twin": twin,
         "village_club": clubhouse, "village_mail": mail_shelter}

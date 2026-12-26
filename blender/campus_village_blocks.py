"""The other University Village apartments and clubhouses: one light design shaped by each mapped outline.

Heights are the 2018 USGS scan's. It shows four families: blocks of cross-gabled pavilions joined by
lower links (33 to 67), long gabled blocks, often two shifted halves (2 to 18), low two-storey blocks
(14, 22, 26, 28) and one-storey clubhouses. Finishes follow web photo 47 (building 53), photo 101 and
aerials 21 and 59: brick fronts, stucco between them, grey shingles, balconies beside the brick and
open stairs in the links. Window and balcony positions repeat a rhythm; they are not surveyed.
"""
import math

from atlas_buildings import along, side
from campus_core import Kit, ccw, edges
from campus_forms import BASE


class Block(Kit):
    def __init__(self, m):
        super().__init__(m, "brick", "trim", door="door", roof="shingle")
        ring = self.outline()
        # Long axis: the wall direction (modulo a right angle) that carries the most wall.
        best = max((math.atan2(b[1] - a[1], b[0] - a[0]) % (math.pi / 2) for a, b in edges(ring) if math.dist(a, b) > 1),
                   key=lambda t: sum(math.dist(a, b) for a, b in edges(ring)
                                     if abs(math.sin(2 * (math.atan2(b[1] - a[1], b[0] - a[0]) - t))) < .12))
        self.c = tuple(sum(p[k] for p in ring) / len(ring) for k in range(2))
        for turn in (0, math.pi / 2):
            self.e = (math.cos(best + turn), math.sin(best + turn))
            loc = [self.local(p) for p in ring]
            if max(p[0] for p in loc) - min(p[0] for p in loc) >= max(p[1] for p in loc) - min(p[1] for p in loc):
                break
        # Square the outline: mapped corners are a few degrees off, and roofs are square.
        pts = []
        for i, p in enumerate(loc):
            if not pts or math.dist(p, pts[-1]) > .5:
                pts.append(p)
        if math.dist(pts[0], pts[-1]) < .5:
            pts.pop()
        self.ring = pts

    def local(self, p):
        x, y = p[0] - self.c[0], p[1] - self.c[1]
        return x * self.e[0] + y * self.e[1], y * self.e[0] - x * self.e[1]

    def at(self, x, y):
        return self.c[0] + x * self.e[0] - y * self.e[1], self.c[1] + x * self.e[1] + y * self.e[0]

    def span(self, x):
        """Lowest and highest y of the outline at x."""
        ys = [a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in edges(self.ring) if (a[0] > x) != (b[0] > x)]
        return (min(ys), max(ys)) if ys else (0, 0)

    def strips(self):
        xs = sorted(p[0] for p in self.ring)
        cuts = [xs[0]]
        for x in xs[1:]:
            if x - cuts[-1] > .6:
                cuts.append(x)
        return [(a, b, *self.span((a + b) / 2)) for a, b in zip(cuts, cuts[1:])]

    def gable(self, x0, x1, y0, y1, eave, ridge, across=False, vents=True, ends=(True, True), over=.4):
        """Roof on a rectangle in building axes; the ridge runs along x, or along y if `across`."""
        if across:
            put = lambda s, t: self.at(-t, s)
            x0, x1, y0, y1 = y0, y1, -x1, -x0
        else:
            put = self.at
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2
        rise = (ridge - eave) / half
        z = lambda t: ridge - rise * abs(t - mid)
        lo, hi, l, r = y0 - over, y1 + over, x0 - (over if ends[0] else 0), x1 + (over if ends[1] else 0)
        n = max(1, round((r - l) / 7))
        for i in range(n):
            a, b = l + (r - l) * i / n, l + (r - l) * (i + 1) / n
            self.flat([(put(a, lo), z(lo)), (put(b, lo), z(lo)), (put(b, mid), ridge), (put(a, mid), ridge)], "shingle")
            self.flat([(put(b, hi), z(hi)), (put(a, hi), z(hi)), (put(a, mid), ridge), (put(b, mid), ridge)], "shingle")
        self.sheet(put(l, lo), put(r, lo), z(lo) - .2, z(lo), "trim")
        self.sheet(put(r, hi), put(l, hi), z(hi) - .2, z(hi), "trim")
        under = z(lo) - .2
        self.flat([(put(x0, hi), under), (put(x1, hi), under), (put(x1, lo), under), (put(x0, lo), under)], "soffit")
        for wanted, x, edge, s in ((ends[0], x0, l, -1), (ends[1], x1, r, 1)):
            if not wanted:
                continue
            a, b = (y1, y0) if s < 0 else (y0, y1)
            self.tri((put(x, mid), ridge), (put(x, a), eave - .1), (put(x, b), eave - .1), "stucco")
            for p, q in ((lo, mid), (mid, hi)):
                strip = [(put(edge, p), z(p) - .22), (put(edge, q), z(q) - .22), (put(edge, q), z(q)), (put(edge, p), z(p))]
                self.flat(strip if s > 0 else [strip[1], strip[0], strip[3], strip[2]], "trim")
            if vents and ridge - eave > 1.8:
                c, d = (put(x + s * .04, mid + k * s * .36) for k in (-1, 1))
                self.sheet(c, d, ridge - 1.45, ridge - .73, "louvre")

    def balcony(self, a, u, n, t, z, width):
        """Open balcony: dark reveal, sliding door, slab and three-bar rail."""
        w, d = width / 2, 1.05
        p, q = along(a, u, n, t - w, .02), along(a, u, n, t + w, .02)
        self.sheet(p, q, z, z + 2.45, "shade")
        c, e = along(a, u, n, t - .95, .05), along(a, u, n, t + .95, .05)
        self.sheet(c, e, z + .04, z + 2.1, "slider")
        if z < 1:
            return
        P, Q = along(a, u, n, t - w, d), along(a, u, n, t + w, d)
        self.sheet(P, Q, z - .28, z + .02, "trim")
        self.flat([(p, z - .28), (q, z - .28), (Q, z - .28), (P, z - .28)], "shade")
        self.flat([(P, z + .02), (Q, z + .02), (q, z + .02), (p, z + .02)], "deck")
        for x, y in ((P, Q), (p, P), (Q, q)):
            for h in (.3, .62, .96):
                self.sheet(x, y, z + h, z + h + .07, "rail")

    def stair(self, a, u, n, t, z1, floors, storey, width=2.7, depth=2.6):
        """Open stair in a recess of a wall that has been left out between t - width/2 and t + width/2."""
        w = width / 2
        l, r = along(a, u, n, t - w), along(a, u, n, t + w)
        L, R = along(a, u, n, t - w, -depth), along(a, u, n, t + w, -depth)
        self.sheet(L, R, BASE, z1, "stucco")
        self.sheet(l, L, BASE, z1, "stucco")
        self.sheet(R, r, BASE, z1, "stucco")
        self.flat([(l, .03), (r, .03), (R, .03), (L, .03)], "deck")
        self.sheet(l, r, BASE, .03, "trim")
        mid = along(a, u, n, t)
        for k in range(floors):
            z = k * storey
            c, d = along(a, u, n, t + .2, .04 - depth), along(a, u, n, t + 1.1, .04 - depth)
            self.sheet(c, d, z + .04, z + 2.1, "door")
            if k:
                self.sheet(l, r, z - .3, z + .03, "trim")
                self.flat([(L, z - .3), (R, z - .3), (r, z - .3), (l, z - .3)], "shade")
                self.flat([(l, z + .03), (r, z + .03), (R, z + .03), (L, z + .03)], "deck")
                for h in (.35, .7, 1.0):
                    self.sheet(l, r, z + h, z + h + .06, "rail")
            if k < floors - 1:                               # one flight, seen as a sloping stringer
                p, q = along(a, u, n, t - w + .1, -.3), along(a, u, n, t + w - .1, -.3)
                self.flat([(p, z), (q, z + storey - .35), (q, z + storey), (p, z + .35)], "step")


def tag(m, f, spots, storey):
    signs = m.solids["numberSigns"] = []
    for (a, b) in spots:
        length, u, n = side(a, b)
        p = along(a, u, n, length / 2)
        signs.append([round(v, 3) for v in (*p, *n, m.level(1.5 * storey + .3), 1.1)])


def apartments(m):
    cfg = m.recipe
    f = Block(m)
    floors, eave, ridge = cfg["floors"], cfg["eave"], cfg["ridge"]
    storey = min(3.05, eave / floors)
    strips = f.strips()
    first, last = strips[0][0], strips[-1][1]
    deepest = max(s[3] - s[2] for s in strips)
    parts = []                                               # (x0, x1, y0, y1, ridge across?)
    if link := cfg.get("link"):
        inner = [s for s in strips if s[0] > first + 6 and s[1] < last - 6]
        cut = (min(s[3] - s[2] for s in inner) + deepest) / 2
        links = []
        for s in inner:
            if s[3] - s[2] < cut:
                if links and abs(links[-1][1] - s[0]) < .1:
                    links[-1] = (links[-1][0], s[1], min(links[-1][2], s[2]), max(links[-1][3], s[3]))
                else:
                    links.append(s)
        links = [s for s in links if s[1] - s[0] > 1.5]
        stops = [first, *(x for s in links for x in s[:2]), last]
        for x0, x1 in zip(stops[::2], stops[1::2]):
            inside = [s for s in strips if s[0] > x0 - .1 and s[1] < x1 + .1]
            parts.append((x0, x1, min(s[2] for s in inside), max(s[3] for s in inside), True))
        for x0, x1, y0, y1 in links:
            l, r = ((p[0] + p[1]) / 2 for p in (max((p for p in parts if p[1] <= x0 + .1), key=lambda p: p[1]),
                                                min((p for p in parts if p[0] >= x1 - .1), key=lambda p: p[0])))
            f.gable(l, r, y0, y1, eave, link, ends=(False, False))
            parts.append((x0, x1, y0, y1, None))
    else:
        halves = [strips]
        score = lambda i: abs(centre(strips[:i]) - centre(strips[i:]))
        centre = lambda ss: sum((s[2] + s[3]) / 2 * (s[1] - s[0]) for s in ss) / sum(s[1] - s[0] for s in ss)
        options = [i for i in range(1, len(strips)) if strips[i][0] - first > 8 and last - strips[i][0] > 8]
        if options and score(k := max(options, key=score)) > 1.2:
            halves = [strips[:k], strips[k:]]
        for part in halves:
            parts.append((part[0][0], part[-1][1], min(s[2] for s in part), max(s[3] for s in part), False))
    for x0, x1, y0, y1, across in parts:
        if across is not None:
            f.gable(x0, x1, y0, y1, eave, ridge, across)

    signs = {}
    stairs = {}
    walls = [(f.at(*a), f.at(*b), a, b) for a, b in edges(f.ring)]
    home = lambda x: min((p for p in parts), key=lambda p: max(p[0] - x, x - p[1], 0))
    kinds = []
    for A, B, a, b in walls:
        lengthwise = abs(b[0] - a[0]) > abs(b[1] - a[1])
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        part, up = home(x), b[0] < a[0]
        depth = (part[3] - y) if up else (y - part[2])       # how far the wall stands behind its front
        front = lengthwise and depth < 1.6 and part[4] is not None
        end = not lengthwise and min(abs(x - first), abs(x - last)) < 2.5
        kinds.append((lengthwise, front, end, part, up))
        length = math.dist(A, B)
        if lengthwise and length > 4 and (part[4] is None or (not cfg.get("link") and not end)):
            key = (part, up)                                 # one stair for each link, or each half, on each side
            rank = (not front, length)
            if key not in stairs or rank > stairs[key][0]:
                stairs[key] = (rank, len(kinds) - 1)
    chosen = {i for _, i in stairs.values()}
    top = eave - .02
    for i, (A, B, a, b) in enumerate(walls):
        lengthwise, front, end, part, up = kinds[i]
        length, u, n = side(A, B)
        tile = "brick" if front or end else "stucco"
        size = 4.0 if tile == "brick" else 5.5
        gap = None
        if i in chosen:
            gap = length / 2
            for p, q in ((A, along(A, u, n, gap - 1.35)), (along(A, u, n, gap + 1.35), B)):
                f.wall(p, q, BASE, top, tile, scale=size)
            f.stair(A, u, n, gap, top, floors, storey)
        else:
            f.wall(A, B, BASE, top, tile, scale=size)
        balcony = None
        if front and length > 6.4 and gap is None:
            balcony = length - 2.0 if up else 2.0
            for k in range(floors):
                f.balcony(A, u, n, balcony, k * storey + .02, 3.0)
        elif front and 3.2 < length <= 6.4 and gap is None and (part, up) not in signs and not end:
            balcony = None
        if length < 2.2:
            continue
        count = max(1, int(length // 3.9))
        for j in range(count):
            t = length * (j + .5) / count
            if gap is not None and abs(t - gap) < 2.2 or balcony is not None and abs(t - balcony) < 2.3:
                continue
            c, d = along(A, u, n, t - .6, .04), along(A, u, n, t + .6, .04)
            for k in range(floors):
                f.sheet(c, d, k * storey + .8, k * storey + 2.22, "window")
        key = up if lengthwise else ("end", x_side(a, first, last))
        if (front or end) and gap is None and length > signs.get(key, (0,))[0]:
            # Between two windows, clear of the balcony; beside the window on a short wall.
            slots = [length * j / count for j in range(1, count)] or [.75]
            slots = [t for t in slots if balcony is None or abs(t - balcony) > 2.1] or [.75 if up else length - .75]
            t = min(slots, key=lambda t: abs(t - length / 2))
            signs[key] = (length, (along(A, u, n, t - .5), along(A, u, n, t + .5)))
    f.solid([f.at(*p) for p in f.ring], -1.2, eave)
    if cfg.get("number", True):
        tag(m, f, [s[1] for s in signs.values()], storey)


def x_side(a, first, last):
    return abs(a[0] - first) < abs(a[0] - last)


def clubhouse(m):
    """One storey of brick on the mapped outline. `roofs`: [along, across, length, width, turn, eave, ridge]
    in building axes, from the scan; without them one gable covers the outline."""
    cfg = m.recipe
    f = Block(m)
    eave, ridge = cfg["eave"], cfg["ridge"]
    xs, ys = ([p[k] for p in f.ring] for k in range(2))
    roofs = cfg.get("roofs") or [[min(xs), max(xs), min(ys), max(ys), False, eave, ridge]]
    for x0, x1, y0, y1, across, low, high in roofs:
        f.gable(x0, x1, y0, y1, low, high, across)
    for a, b in edges(f.ring):
        A, B = f.at(*a), f.at(*b)
        length, u, n = side(A, B)
        f.wall(A, B, BASE, eave - .02, "brick", scale=4.0)
        if length < 2.4:
            continue
        count = max(1, int(length // 4.2))
        for j in range(count):
            t = length * (j + .5) / count
            c, d = along(A, u, n, t - .65, .04), along(A, u, n, t + .65, .04)
            f.sheet(c, d, .85, 2.3, "window")
    f.solid([f.at(*p) for p in f.ring], -1.2, eave)
    f.entries()


FORMS = {"village_block": apartments, "village_clubhouse": clubhouse}

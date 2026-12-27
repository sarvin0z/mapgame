"""Buildings modelled individually from photographs and the USGS laser scan.

Plan edges and roof heights come from the 2018 USGS 3DEP point cloud (public domain; see
scripts/lidar/). Storey levels, openings and finishes come from the photographs listed in
reconstruction/observations.json, scaled by those heights. Sides without a photograph repeat
the documented side.

A recipe opts in with "form": "<slug>". The function receives the atlas `Model`, so the parts
used for the picture also produce the collision data. Heights are metres above the building's
ground-floor seat. Rings run counter-clockwise, which puts the outside on the right of a->b.
"""
import math

from atlas_buildings import along, side, signed_area

SHEET = 4.0  # metres of wall covered by one texture tile
BASE = -1.6  # walls run below the lowest ground, so these models need no separate foundation


class Forms:
    def __init__(self, model):
        self.m = model

    # ------------------------------------------------------------------ surfaces
    def wall(self, a, b, z0, z1, tiles, out=0.0, scale=SHEET):
        """Vertical wall at real texture scale. Weathering starts at the top edge of each pour."""
        if z1 - z0 < .01 or math.dist(a, b) < .01:
            return
        tiles = tiles if isinstance(tiles, (list, tuple)) else [tiles]
        length, u, n = side(a, b)
        columns = max(1, round(length / scale))
        rows = max(1, math.ceil((z1 - z0) / scale - .15))
        height = (z1 - z0) / rows
        for i in range(columns):
            p, q = (along(a, u, n, length * k / columns, out) for k in (i, i + 1))
            for j in range(rows):
                lo = z1 - (j + 1) * height
                tile = tiles[(i * 7 + j * 3 + round(abs(a[0]) + abs(a[1]))) % len(tiles)]
                v0 = max(0, 1 - height / scale)
                u1 = min(1, length / columns / scale)
                self.m.quad(tile, [(p, lo), (q, lo), (q, lo + height), (p, lo + height)],
                            ((0, v0), (u1, v0), (u1, 1), (0, 1)))

    def glass(self, a, b, z0, z1, tile="pane", bay=3.0, out=0.0):
        """Glazing with one painted window unit per bay."""
        length, u, n = side(a, b)
        count = max(1, round(length / bay))
        for i in range(count):
            p, q = (along(a, u, n, length * k / count, out) for k in (i, i + 1))
            self.m.quad(tile, [(p, z0), (q, z0), (q, z1), (p, z1)])

    def slab(self, ring, z, tile, down=False, holes=()):
        self.m.horizontal(ring, z, tile, down=down, holes=holes)

    def flat(self, points, tile):
        """A sloped or level quad given as (map point, height) corners, seen from its front."""
        self.m.quad(tile, points)

    def box(self, x0, y0, x1, y1, z0, z1, tiles, roof="roof", collide=True, bottom=False, soffit="cast_plain"):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.prism(ring, z0, z1, tiles, roof, collide, bottom, soffit)

    def prism(self, ring, z0, z1, tiles, roof="roof", collide=True, bottom=False, soffit="cast_plain"):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            self.wall(a, b, z0, z1, tiles)
        if roof:
            self.slab(ring, z1, roof)
        if bottom:
            self.slab(ring, z0, soffit, down=True)
        if collide:
            self.solid(ring, z0, z1)

    def solid(self, ring, z0, z1):
        s = self.m.solids
        ring = [[round(p[0], 3), round(p[1], 3)] for p in ring]
        if z0 <= 0:
            s["rings"].append(ring)
            s["ringLevels"].append([round(z0, 3), round(z1, 3)])
        else:
            s["volumes"].append({"ring": ring, "height": [round(z0, 3), round(z1, 3)]})

    # ------------------------------------------------------------------ openings
    def niche(self, a, b, z0, z1, depth, tile="cast_plain", floor=None, ceiling="soffit"):
        """The four returns of a rectangular recess behind the wall plane a-b."""
        _, u, n = side(a, b)
        c, d = along(a, u, n, 0, -depth), along(b, u, n, 0, -depth)
        self.flat([(b, z0), (d, z0), (d, z1), (b, z1)][::-1], tile)
        self.flat([(a, z0), (c, z0), (c, z1), (a, z1)], tile)
        self.flat([(a, z1), (b, z1), (d, z1), (c, z1)][::-1], ceiling)
        self.flat([(a, z0), (b, z0), (d, z0), (c, z0)], floor or tile)
        return c, d

    def facade(self, a, b, top, levels, tiles, base=BASE, trim=None):
        """Wall with rows of openings: levels = (z0, z1, [(from, to)], glazing, bay, depth)."""
        length, u, n = side(a, b)
        at = lambda t: along(a, u, n, t)
        z = base
        for z0, z1, spans, glazing, bay, depth in levels:
            self.wall(a, b, z, z0, tiles)
            t = 0
            for s, e in spans:
                self.wall(at(t), at(s), z0, z1, tiles)
                c, d = self.niche(at(s), at(e), z0, z1, depth, tile=trim or "soffit", floor=trim or "soffit")
                self.glass(c, d, z0, z1, glazing, bay)
                t = e
            self.wall(at(t), b, z0, z1, tiles)
            z = z1
        self.wall(a, b, z, top, tiles)

    def coping(self, ring, z, height, tile, thick=.35, back=None):
        """Flashing along the top of a wall, with the inner face of the parapet when `back` is its foot."""
        for a, b in zip(ring, ring[1:] + ring[:1]):
            _, u, n = side(a, b)
            c, d = along(a, u, n, 0, -thick), along(b, u, n, 0, -thick)
            self.flat([(a, z), (b, z), (b, z + height), (a, z + height)], tile)
            self.flat([(a, z + height), (b, z + height), (d, z + height), (c, z + height)], tile)
            if back is not None:
                self.flat([(d, back), (c, back), (c, z + height), (d, z + height)], "soffit")

    def mass(self, ring, top, tiles, levels=None, base=BASE, parapet=.4, cope="soffit", band=.14, solid=True,
             trim=None):
        """A block with parapet and roof. levels(a, b, length) gives the openings of each side."""
        for a, b in zip(ring, ring[1:] + ring[:1]):
            rows = levels(a, b, math.dist(a, b)) if levels else []
            self.facade(a, b, top - band, rows or [], tiles, base, trim)
        self.coping(ring, top - band, band, cope, back=top - parapet)
        self.slab(ring, top - parapet, "roof")
        if solid:
            self.solid(ring, base + .4 if base < 0 else base, top)

    def pave(self, x0, y0, x1, y1, tile, step=2.0, lift=.09):
        """Paving laid on the terrain under a roof, where the lawn would otherwise show."""
        nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
        at = lambda i, j: (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)
        for i in range(nx):
            for j in range(ny):
                self.flat([(p, self.m.ground(p) + lift) for p in (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))],
                          tile)

    def tri(self, a, b, c, tile):
        mid = (tuple((b[0][k] + c[0][k]) / 2 for k in range(2)), (b[1] + c[1]) / 2)
        self.m.quad(tile, [a, b, mid, c], ((.5, 1), (0, 0), (.5, 0), (1, 0)))

    def splayed(self, a, b, z0, z1, count, depth=.85, fin=.17):
        """A row of deep windows with sloped sills, separated by thin concrete fins."""
        length, u, n = side(a, b)
        pitch = (length - fin) / count
        at = lambda t, d=0: along(a, u, n, t, -d)
        for i in range(count + 1):
            self.flat([(at(i * pitch), z0), (at(i * pitch + fin), z0),
                       (at(i * pitch + fin), z1), (at(i * pitch), z1)], "cast_plain")
        for i in range(count):
            l, r = i * pitch + fin, (i + 1) * pitch
            li, ri, sill, head = l + .1, r - .1, z0 + .52, z1 - .22
            self.flat([(at(l), z0), (at(r), z0), (at(ri, depth), sill), (at(li, depth), sill)], "sill")
            self.flat([(at(li, depth), head), (at(ri, depth), head), (at(r), z1), (at(l), z1)], "soffit")
            self.flat([(at(l), z0), (at(li, depth), sill), (at(li, depth), head), (at(l), z1)], "cast_plain")
            self.flat([(at(ri, depth), sill), (at(r), z0), (at(r), z1), (at(ri, depth), head)], "cast_plain")
            self.flat([(at(li, depth), sill), (at(ri, depth), sill), (at(ri, depth), head), (at(li, depth), head)],
                      "pane")

    def plate(self, p, u, n, z0, z1, depth, thick, tile, cut=0.0):
        """A concrete or metal blade standing out from the wall at p; `cut` slopes its lower edge."""
        l, r = (along(p, u, n, s * thick / 2, 0) for s in (-1, 1))
        L, R = (along(p, u, n, s * thick / 2, depth) for s in (-1, 1))
        low = z0 + cut
        self.flat([(L, z0), (R, z0), (R, z1), (L, z1)], tile)
        self.flat([(l, low), (L, z0), (L, z1), (l, z1)], tile)
        self.flat([(R, z0), (r, low), (r, z1), (R, z1)], tile)
        self.flat([(l, low), (r, low), (R, z0), (L, z0)], tile)

    def letters(self, text, point, normal, height, size, width, tile="letters", sign=False):
        """A name. Drawn only on a sign, screen or banner: see LETTERING in atlas_buildings.py."""
        self.m.lettering({"normal": normal, "point": point, "height": height, "size": size, "tile": tile, "onSign": sign,
                          "lettering": [{"text": text, "span": [-width / 2, width / 2]}]})

    def doors(self, p, u, n, z=.03, width=1.9, out=.05, height=2.3):
        a, b = (along(p, u, n, s * width / 2, out) for s in (-1, 1))
        self.m.quad("doors", [(a, z), (b, z), (b, z + height), (a, z + height)])

    def ramps(self):
        for cfg in self.m.recipe.get("access", []):
            self.m.access(cfg)


def bays(length, width, gap, margin=1.2):
    """Openings of one width spread evenly along a side."""
    count = int((length - 2 * margin + gap) // (width + gap))
    if count < 1:
        return []
    space = (length - count * width) / count
    return [(space / 2 + i * (width + space), space / 2 + i * (width + space) + width) for i in range(count)]


def lerp(p, q, t):
    return tuple(p[k] + (q[k] - p[k]) * t for k in range(2))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


CAST = ("cast_a", "cast_b", "cast_a")
ROUGH = ("rough_a", "rough_b")


# ---------------------------------------------------------------------- Cecil H. Green Hall
def green_hall(m):
    """Pinwheel plan: four arms, each a stair tower, a set-back wing and a block over an arcade.

    The west arm is documented by photo 09; the scan shows the other three are the same.
    """
    f = Forms(m)
    TOP, TOWER = 13.15, 15.9
    G, B0, B1, L1, W0, W1 = 2.76, 4.28, 5.27, 7.1, 8.55, 11.3
    ARCADE = 2.3
    core = []  # ground-floor line, for collision

    def block(a, b):
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        post, bay = .4, 6.05
        bays = max(1, round((length - 2 * post + 3.5) / (bay + 3.5)))
        pier = (length - 2 * post - bays * bay) / max(1, bays - 1)
        if pier > 4.6 or pier < 2.4:
            bay = (length - 2 * post - (bays - 1) * 3.5) / bays
            pier = 3.5
        supports = [(0, post)] + [(post + bay + i * (bay + pier), post + bay + i * (bay + pier) + pier)
                                  for i in range(bays - 1)] + [(length - post, length)]
        f.wall(a, b, W1, TOP, CAST)
        for s, e in supports:
            f.wall(at(s), at(e), BASE, W1, "cast_plain" if e - s < 1 else CAST)
            f.solid([at(s, -ARCADE), at(s), at(e), at(e, -ARCADE)][::-1]
                    if signed_area([at(s, -ARCADE), at(s), at(e), at(e, -ARCADE)]) < 0
                    else [at(s, -ARCADE), at(s), at(e), at(e, -ARCADE)], -1.2, G)
        for (_, s), (e, _) in zip(supports, supports[1:]):
            p, q = at(s), at(e)
            # Open arcade with dark glazing at the back.
            c, d = f.niche(p, q, 0, G, ARCADE, floor="paving")
            f.glass(c, d, .02, G, "storefront", 3.0)
            f.wall(p, q, G, B0, CAST)
            # Second-floor balcony behind a slotted parapet.
            c, d = f.niche(p, q, B0, L1, ARCADE, floor="soffit")
            f.glass(c, d, B0, L1, "pane", 3.0)
            half = (s + e) / 2
            for x0, x1 in ((s + .04, half - .04), (half + .04, e - .04)):
                f.wall(at(x0), at(x1), B0 + .42, B1, "cast_plain")
                f.wall(at(x0), at(x0 + .32), B0, B0 + .42, "cast_plain")
                f.wall(at(x1 - .32), at(x1), B0, B0 + .42, "cast_plain")
                f.wall(at(x0 + .3), at(x1 - .3), B0, B0 + .43, "dark", out=-.16)
                f.flat([(at(x0), B1), (at(x1), B1), (at(x1, -.2), B1), (at(x0, -.2), B1)], "sill")
                f.wall(at(x1, -.2), at(x0, -.2), B0, B1, "cast_plain")
            f.wall(p, q, L1, W0, CAST)
            f.splayed(p, q, W0, W1, 4)

    def wing(a, b, doors=True, name=False):
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        f.wall(a, b, W1, TOP, CAST)
        f.splayed(a, b, W0, W1, max(2, round(length / 1.52)))
        f.wall(a, b, L1, W0, CAST)
        # Second floor: wide dark windows under a hood, with tapered fins running past the sill.
        low, high = 4.35, L1
        c, d = f.niche(a, b, low, high, .7, floor="sill")
        f.glass(c, d, low, high, "pane", 3.0)
        count = max(1, round(length / 3.0))
        for i in range(count + 1):
            t = min(length - .12, max(.12, length * i / count))
            f.plate(at(t, -.7), u, n, low - .62, high, .78, .2, "cast_plain", cut=.55)
        f.wall(a, b, G, low, CAST)
        # Entrance glazing.
        f.niche(a, b, 0, G, .45, floor="paving")
        f.glass(at(0, -.45), at(length, -.45), .02, G, "storefront", 3.0)
        if doors:
            for t in ([.3, .7] if length > 9 else [.5]):
                f.doors(at(length * t, -.45), u, n)
        if name:
            for word, t, width in (("Green", .3, 1.35), ("Hall", .7, .95)):
                f.letters(word, at(length * t, -.38), n, 2.38, .28, width, "letters_white")

    N, E, S, W = 351.3, 262.3, 281.0, 193.8
    faces = [
        ("block", (226.5, N), (200.45, N)), ("wing", (233.2, 342.8), (226.5, 342.8)),
        ("solid", (226.5, 342.8), (226.5, N)), ("block", (E, 342.75), (239.6, 342.75)),
        ("block", (E, 316.2), (E, 342.75)), ("wing", (256.0, 309.7), (256.0, 316.2)),
        ("solid", (256.0, 316.2), (E, 316.2)), ("block", (255.55, S), (255.55, 303.4)),
        ("block", (229.25, S), (255.55, S)), ("wing", (223.6, 284.35), (229.25, 284.35)),
        ("solid", (229.25, 284.35), (229.25, S)), ("block", (W, 284.4), (217.3, 284.4)),
        ("block", (W, 310.25), (W, 284.4)), ("wing", (203.45, 322.3), (203.45, 310.25)),
        ("solid", (203.45, 310.25), (W, 310.25)), ("block", (200.45, N), (200.45, 328.3)),
    ]
    for kind, a, b in faces:
        if kind == "solid":
            f.wall(a, b, BASE, TOP, CAST)
        elif kind == "wing":
            wing(a, b, name=a[0] == 203.45)
        else:
            block(a, b)

    outline = [(200.45, N), (200.45, 326), (203.45, 326), (203.45, 310.25), (W, 310.25), (W, 284.4), (229.25, 284.4),
               (229.25, S), (255.55, S), (255.55, 306), (256.0, 306), (256.0, 316.2), (E, 316.2), (E, 342.75),
               (226.5, 342.75), (226.5, N)]
    f.slab(outline, TOP - .35, "roof")
    for a, b in zip(outline, outline[1:] + outline[:1]):  # parapet back and coping
        length, u, n = side(a, b)
        c, d = along(a, u, n, 0, -.3), along(b, u, n, 0, -.3)
        f.flat([(a, TOP), (b, TOP), (d, TOP), (c, TOP)], "sill")
        f.wall(d, c, TOP - .35, TOP, "cast_plain")
    f.solid(outline, G, TOP)
    k = ARCADE
    f.solid([(200.45 + k, N - k), (200.45 + k, 326), (203.45, 326), (203.45, 310.25), (W + k, 310.25), (W + k, 284.4 + k),
             (229.25, 284.4 + k), (229.25, S + k), (255.55 - k, S + k), (255.55 - k, 306), (256.0, 306), (256.0, 316.2),
             (E - k, 316.2), (E - k, 342.75 - k), (226.5, 342.75 - k), (226.5, N - k)], -1.2, G)
    for x0, y0, x1, y1 in ((192.2, 322.3, 203.6, 328.3), (233.2, 339.6, 239.6, 351.4),
                           (254.2, 303.4, 264.5, 309.7), (217.3, 275.2, 223.6, 285.4)):
        f.box(x0, y0, x1, y1, BASE, TOWER, CAST)
    f.ramps()


# ---------------------------------------------------------------------- shared 1970s ribbon elevation
def ribbon(f, a, b, levels, top, base=BASE, bay=6.7, reveal=1.0):
    """Long elevation of deep horizontal windows between smooth and hammered concrete bands."""
    length, u, n = side(a, b)
    z = base
    count = max(1, round(length / bay))
    for z0, z1 in levels:
        f.wall(a, b, z, z0, CAST)
        c, d = f.niche(a, b, z0, z1, reveal, floor="sill")
        f.glass(c, d, z0, z1, "pane", bay / 2)
        for i in range(1, count):
            p = along(a, u, n, length * i / count, -reveal)
            f.plate(p, u, n, z0, z1, reveal - .12, .42, "cast_plain")
        # Slim precast rail across the opening, casting a shadow line on the glass.
        rail = z0 + (z1 - z0) * .3
        f.wall(a, b, rail, rail + .26, "cast_plain", out=-.12)
        f.flat([(along(a, u, n, 0, -.12), rail + .26), (along(b, u, n, 0, -.12), rail + .26),
                (along(b, u, n, 0, -.34), rail + .26), (along(a, u, n, 0, -.34), rail + .26)], "sill")
        z = z1
    f.wall(a, b, z, top, CAST)


# ---------------------------------------------------------------------- Lloyd V. Berkner Hall
def berkner_bridge(m, f):
    """Bent glass bridge to Engineering and Computer Science North, on round columns.

    From the owner's photos 34 to 37: metal bands above and below three rows of panes. Outline from the map,
    roof height from the scan, underside estimated from the photos.
    """
    LOW, SILL, HEAD, HIGH = 3.77, 4.72, 7.62, 8.67
    east = [(4.82, 148.6), (4.8, 150.8), (5.0, 158.9), (7.7, 170.6), (10.9, 183.5), (11.0, 185.6), (10.95, 188.7)]
    west = [(1.95, 147.8), (1.98, 150.8), (2.1, 159.4), (4.9, 170.7), (8.0, 182.6), (8.3, 184.2), (8.3, 187.75)]
    for line in (east, west[::-1]):
        for a, b in zip(line, line[1:]):
            f.wall(a, b, LOW, SILL, "panel")
            f.glass(a, b, SILL, HEAD, "lobby", 3.0)
            f.wall(a, b, HEAD, HIGH, "panel")
    for a, b, c, d in zip(west, east, east[1:], west[1:]):
        f.slab([a, b, c, d], HIGH, "roof")
        f.slab([a, b, c, d], LOW, "sill", down=True)
        f.solid([a, b, c, d], LOW, HIGH)
    for p in ((3.6, 159.5), (6.1, 169.8), (9.5, 183.9)):
        m.post(p, LOW, .42, "sill", sides=12)


def berkner_walk(m, f):
    """Planter curb and black stone wall along the south walk, and two bins at the south-west doors.

    From the owner's photos 38 to 40 and photo 89, by eye: lengths and exact places are estimates.
    """
    def curb(points, height, thick, tile):
        for a, b in zip(points, points[1:]):
            length, u, n = side(a, b)
            count = max(1, round(length / 5))
            for i in range(count):
                p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
                P, Q = (along(v, u, n, 0, -thick) for v in (p, q))
                zp, zq = m.ground(p) + height, m.ground(q) + height
                f.flat([(p, zp - height - .3), (q, zq - height - .3), (q, zq), (p, zp)], tile)
                f.flat([(p, zp), (q, zq), (Q, zq), (P, zp)], tile)
                f.flat([(Q, zq - height - .3), (P, zp - height - .3), (P, zp), (Q, zq)], tile)
                f.solid([p, q, Q, P], min(zp, zq) - height - .5, max(zp, zq))

    curb([(-37.0, 187.4), (-37.0, 179.9), (3.0, 179.9), (3.0, 187.4)], .42, .4, "sill")
    curb([(-40.4, 186.4), (-40.4, 179.9)], .6, .7, "screen")
    for x in (-46.2, -42.2):
        f.prism([(x + .27 * math.cos(k * math.tau / 6), 187.0 + .27 * math.sin(k * math.tau / 6)) for k in range(6)],
                m.ground((x, 187.0)) - .05, m.ground((x, 187.0)) + 1.0, "dark", roof="dark", collide=False)


def berkner_hall(m):
    """Three low storeys of hammered and smooth precast, four stair cores, two rooftop rooms.

    Photo 89 shows one corner: overhanging end pavilion, stair core, recessed entrance and the
    long ribbon elevation. The scan shows the other three corners are the same.
    """
    f = Forms(m)
    TOP, CORE = 8.95, 11.5
    berkner_bridge(m, f)
    X0, X1, Y0, Y1 = -46.72, 11.8, 187.72, 232.9     # long body
    EX0, EX1, EY0, EY1 = -57.3, 26.95, 198.2, 222.5  # end pavilions
    DOOR = 5.1

    for a, b, sign in (((X0, Y0), (X1, Y0), 1), ((X1, Y1), (X0, Y1), -1)):
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        ribbon(f, at(DOOR), at(length - DOOR), [(.75, 2.75), (4.75, 6.85)], TOP)
        # Recessed entrances beside the stair cores.
        for s, e, wall_at in ((0, DOOR, 0), (length - DOOR, length, length)):
            f.wall(at(s), at(e), 7.2, TOP, CAST)
            f.wall(at(s), at(e), 4.5, 7.2, ROUGH)
            f.wall(at(s), at(e), 3.0, 4.5, CAST)
            c, d = f.niche(at(s), at(e), 0, 3.0, 4.7, tile="rough_a", floor="paving")
            f.glass(c, d, .02, 3.0, "storefront", 2.6)
            # Three door leaves (the owner's photo 40): the tile's pair and one more half of it.
            f.doors(along(c, u, n, DOOR / 2 - .47, 0), u, n)
            p, q = (along(c, u, n, DOOR / 2 + v, .05) for v in (.48, 1.43))
            m.quad("doors", [(p, .03), (q, .03), (q, 2.33), (p, 2.33)], ((0, 0), (.5, 0), (.5, 1), (0, 1)))
            for v, w in ((.12, DOOR / 2 - 1.45), (DOOR / 2 + 1.46, DOOR - .12)):
                f.wall(along(c, u, n, v), along(c, u, n, w), .95, 1.13, "timber", out=.05)
            f.letters("BERKNER HALL", at((s + e) / 2, .04), n, 3.35, .34, 3.7, "letters")
    for x, y0, y1, flip in ((EX0, EY0, EY1, True), (EX1, EY0, EY1, False)):
        a, b = ((x, y1), (x, y0)) if flip else ((x, y0), (x, y1))
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        f.wall(a, b, 7.2, TOP, CAST)
        f.wall(a, b, 4.5, 7.2, ROUGH)
        f.wall(a, b, 2.9, 4.5, CAST)
        c, d = f.niche(a, b, 0, 2.9, 1.5, tile="cast_plain", floor="paving")
        mid = length / 2
        f.wall(c, along(c, u, n, mid - 3.2, 0), BASE, 2.9, ROUGH)
        f.wall(along(c, u, n, mid + 3.2, 0), d, BASE, 2.9, ROUGH)
        f.glass(along(c, u, n, mid - 3.2, 0), along(c, u, n, mid + 3.2, 0), .02, 2.9, "storefront", 3.2)
        f.doors(along(c, u, n, mid, 0), u, n)
        f.wall(at(0), at(.5), BASE, 2.9, "cast_plain")
        f.wall(at(length - .5), at(length), BASE, 2.9, "cast_plain")
    # The long body stands about a metre proud of the stair cores.
    for a, b in (((X0, 189.4), (X0, Y0)), ((X0, Y1), (X0, 231.8)), ((X1, Y0), (X1, 188.7)), ((X1, 231.4), (X1, Y1))):
        f.wall(a, b, BASE, TOP, CAST)
    # Side returns of the end pavilions, with the full-height window slot at the joint.
    for x0, x1, y, north in ((EX0, X0, EY0, False), (X1, EX1, EY0, False), (EX0, X0, EY1, True), (X1, EX1, EY1, True)):
        a, b = ((x1, y), (x0, y)) if north else ((x0, y), (x1, y))
        length, u, n = side(a, b)
        west = x0 == EX0
        joint_first = west == north
        slot = 1.7
        reach = 5.9 if west else 6.1  # width of the stair core that covers the inner part
        s, e = (reach, length) if joint_first else (0, length - reach)
        g0, g1 = (s, s + slot) if joint_first else (e - slot, e)
        p0, p1 = (s + slot, e) if joint_first else (s, e - slot)
        at = lambda t, d=0: along(a, u, n, t, d)
        f.glass(at(g0, -.5), at(g1, -.5), .3, 7.2, "pane", slot)
        f.niche(at(g0), at(g1), .3, 7.2, .5)
        f.wall(at(g0), at(g1), 7.2, TOP, CAST)
        f.wall(at(g0), at(g1), BASE, .3, "cast_plain")
        f.wall(at(p0), at(p1), 7.2, TOP, CAST)
        f.wall(at(p0), at(p1), 4.5, 7.2, ROUGH)
        f.wall(at(p0), at(p1), 2.9, 4.5, CAST)
        f.wall(at(p0), at(p1), BASE, 2.9, ROUGH)
    ring = [(X0, Y0), (X1, Y0), (X1, EY0), (EX1, EY0), (EX1, EY1), (X1, EY1), (X1, Y1), (X0, Y1), (X0, EY1),
            (EX0, EY1), (EX0, EY0), (X0, EY0)]
    f.slab(ring, TOP - .02, "roof")
    f.solid(ring, 2.9, TOP)
    k = 1.5
    f.solid([(X0 + DOOR, Y0), (X1 - DOOR, Y0), (X1 - DOOR, Y0 + 4.7), (X1, Y0 + 4.7), (X1, EY0), (EX1 - k, EY0), (EX1 - k, EY1),
             (X1, EY1), (X1, Y1 - 4.7), (X1 - DOOR, Y1 - 4.7), (X1 - DOOR, Y1), (X0 + DOOR, Y1), (X0 + DOOR, Y1 - 4.7),
             (X0, Y1 - 4.7), (X0, EY1), (EX0 + k, EY1), (EX0 + k, EY0), (X0, EY0), (X0, Y0 + 4.7), (X0 + DOOR, Y0 + 4.7)],
            -1.2, 2.9)
    # Stair cores: hammered base and shaft with smooth bands.
    for x0, y0, x1, y1 in ((-52.65, 189.38, X0 + .02, EY0 + .02), (-52.65, EY1 - .02, X0 + .02, 231.8),
                           (X1 - .02, 188.67, 17.92, EY0 + .02), (X1 - .02, EY1 - .02, 17.92, 231.42)):
        r = rect(x0, y0, x1, y1)
        for lo, hi, finish in ((BASE, 3.0, ROUGH), (3.0, 4.5, CAST), (4.5, 9.5, ROUGH), (9.5, CORE, CAST)):
            f.prism(r, lo, hi, finish, roof="roof" if hi == CORE else None, collide=False)
        f.solid(r, -1.2, CORE)
    for y0, y1 in ((191.0, 201.8), (217.4, 228.9)):
        f.box(-32.3, y0, -8.6, y1, TOP - .1, 13.05, "metal")
    # Cross-roof duct run that the scan shows over the middle.
    f.box(-39.0, 208.6, -2.0, 211.0, TOP - .1, 11.6, "metal", roof="metal", collide=False)
    berkner_walk(m, f)
    f.ramps()


# ---------------------------------------------------------------------- Eugene McDermott Library
def mcdermott_library(m):
    """A low metal skirt roof wraps the ground floor; the upper floors step back behind it.

    Photo 02 gives the elevation. The scan gives the skirt, the four corner cores, the sloped
    upper roof and the rooftop screen wall.
    """
    f = Forms(m)
    X0, X1, Y0, Y1 = 219.3, 281.4, 83.2, 161.4       # eave of the upper roof
    SX0, SX1, SY1 = 211.0, 289.4, 169.9               # edge of the skirt roof
    EAVE, SKIRT, HIGH = 11.5, 2.95, 4.5
    CORE = 17.95
    west, east, north, south = 216.0, 282.7, 165.4, 84.3   # ground-floor line (map outline)
    cores = [(213.44, 142.2, 230.3, 152.2), (270.6, 142.2, 285.67, 152.2),
             (213.2, 92.8, 230.0, 102.8), (270.4, 92.8, 285.26, 102.8)]

    # Ground floor: dark glazing between concrete piers.
    nw, sw = 218.9, 213.15  # the west side steps in and out between the cores
    ground = [((nw, north), (nw, 152.2)), ((west, 142.2), (west, 102.8)), ((sw, 92.8), (sw, south)),
              ((sw, south), (east, south)), ((east, south), (east, 92.8)), ((east, 102.8), (east, 142.2)),
              ((east, 152.2), (east, north)), ((east, north), (nw, north))]
    for a, b in ground:
        length, u, n = side(a, b)
        f.wall(a, b, BASE, .06, "cast_plain")
        f.glass(a, b, .06, SKIRT + .4, "storefront", 3.1)
        count = max(1, round(length / 6.2))
        for i in range(count + 1):
            t = min(length - .35, max(.35, length * i / count))
            f.plate(along(a, u, n, t, 0), u, n, -.4, SKIRT + .4, .42, .62, "cast_plain")
    for p, u, n in (((249.27, north), (-1, 0), (0, 1)), ((nw, 156.0), (0, -1), (-1, 0)), ((285.67, 147.86), (0, 1), (1, 0))):
        f.doors(p, u, n, out=.07)
    f.letters("EUGENE McDERMOTT LIBRARY", (249.3, SY1 + .02), (0, 1), SKIRT + .06, .3, 7.4)

    # Skirt roof, fascia and soffit on the west, north and east sides.
    outer = [(SX0, south), (SX0, SY1), (SX1, SY1), (SX1, south)]
    inner = [(X0 + 1, south), (X0 + 1, Y1 - 1), (X1 - 1, Y1 - 1), (X1 - 1, south)]
    line = [(nw, south), (nw, north), (east, north), (east, south)]
    lip = SKIRT + .42
    for (a, b), (c, d), (g, h) in zip(zip(outer, outer[1:]), zip(inner, inner[1:]), zip(line, line[1:])):
        length = math.dist(a, b)
        f.wall(b, a, SKIRT, lip, "cast_plain")
        count = max(1, round(length / 5))
        lerp = lambda p, q, t: tuple(p[k] + (q[k] - p[k]) * t for k in range(2))
        for i in range(count):
            s, e = i / count, (i + 1) / count
            f.flat([(lerp(b, a, s), lip), (lerp(b, a, e), lip), (lerp(d, c, e), HIGH), (lerp(d, c, s), HIGH)], "seam")
            f.flat([(lerp(a, b, s), SKIRT), (lerp(a, b, e), SKIRT), (lerp(g, h, e), SKIRT), (lerp(g, h, s), SKIRT)],
                   "soffit")
    for x0, x1, flip in ((SX0, X0 + 1, False), (X1 - 1, SX1, True)):   # south ends of the skirt
        lo, hi = ((x0, south), lip), ((x1, south), HIGH)
        if flip:
            lo, hi = ((x0, south), HIGH), ((x1, south), lip)
        f.flat([((x0, south), SKIRT), ((x1, south), SKIRT), hi, lo], "cast_plain")
    f.wall((X0 + 1, Y0 + 1), (X1 - 1, Y0 + 1), SKIRT + .1, HIGH - .1, CAST)
    for x0, x1 in ((sw, X0 + 1), (X1 - 1, east)):  # close the ends of the south ground floor
        f.wall((x0, south), (x1, south), SKIRT + .1, HIGH - .1, "cast_plain")
    f.solid(rect(SX0, south, SX1, SY1), SKIRT, 3.5)
    f.solid([(sw, south), (east, south), (east, north), (nw, north), (nw, 147), (west, 147), (west, 97), (sw, 97)], -1.2, SKIRT)

    # Upper floors: ribbon window, deep spandrel, finned top windows, overhanging roof slab.
    wall_ring = rect(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1)
    spans = {0: [((230.0, Y0 + 1), (270.4, Y0 + 1)), ((X0 + 1, Y0 + 1), (230.0, Y0 + 1)), ((270.4, Y0 + 1), (X1 - 1, Y0 + 1))],
             1: [((X1 - 1, Y0 + 1), (X1 - 1, 92.8)), ((X1 - 1, 102.8), (X1 - 1, 142.2)), ((X1 - 1, 152.2), (X1 - 1, Y1 - 1))],
             2: [((X1 - 1, Y1 - 1), (X0 + 1, Y1 - 1))],
             3: [((X0 + 1, Y1 - 1), (X0 + 1, 152.2)), ((X0 + 1, 142.2), (X0 + 1, 102.8)), ((X0 + 1, 92.8), (X0 + 1, Y0 + 1))]}
    for spans_on_side in spans.values():
        for a, b in spans_on_side:
            length, u, n = side(a, b)
            at = lambda t, d=0: along(a, u, n, t, d)
            parts = [(0, length)]
            if length > 30:  # tall lobby window interrupts the long elevations
                parts = [(0, length * .36), (length * .36 + 6, length)]
                g0, g1 = length * .36, length * .36 + 6
                f.glass(at(g0, -.35), at(g1, -.35), HIGH, 10.9, "lobby", 3.0)
                f.niche(at(g0), at(g1), HIGH, 10.9, .35)
            for s, e in parts:
                p, q = at(s), at(e)
                f.wall(p, q, 6.0, 8.95, CAST)
                c, d = f.niche(p, q, HIGH - .1, 6.0, .9, floor="sill")
                f.glass(c, d, HIGH - .1, 6.0, "pane", 3.1)
                c, d = f.niche(p, q, 8.95, 10.9, .9, floor="sill")
                f.glass(c, d, 8.95, 10.9, "pane", 3.1)
                fins = max(1, round((e - s) / 3.1))
                for i in range(fins + 1):
                    t = min(e - .12, max(s + .12, s + (e - s) * i / fins))
                    f.plate(at(t, -.9), u, n, 8.5, 10.9, 1.78, .2, "cast_plain", cut=0)
                    if i % 2 == 0:
                        f.plate(at(t, -.9), u, n, HIGH - .1, 6.0, .88, .55, "cast_plain")
    ring = rect(X0, Y0, X1, Y1)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        f.wall(a, b, 10.9, EAVE, "cast_plain")
    f.slab(ring, 10.9, "soffit", down=True)
    rim = rect(229.6, 93.4, 271.0, 151.4)
    for a, b, c, d in zip(ring, ring[1:] + ring[:1], rim, rim[1:] + rim[:1]):
        count = max(1, round(math.dist(a, b) / 6))
        lerp = lambda p, q, t: tuple(p[k] + (q[k] - p[k]) * t for k in range(2))
        for i in range(count):
            s, e = i / count, (i + 1) / count
            f.flat([(lerp(a, b, s), EAVE), (lerp(a, b, e), EAVE), (lerp(c, d, e), 13.45), (lerp(c, d, s), 13.45)], "roof")
    inside = rect(230.6, 94.4, 270.0, 150.4)
    f.prism(rim, 13.3, 16.1, CAST, roof=None, collide=False)
    for a, b in zip(inside, inside[1:] + inside[:1]):
        f.wall(b, a, 13.05, 16.1, "cast_plain")
    f.slab(rim, 16.1, "sill", holes=[inside])
    f.slab(inside, 13.05, "roof")
    f.box(246.2, 119.5, 254.3, 127.5, 13.0, 15.6, "cast_plain")
    f.solid(wall_ring, 3.5, 13.0)
    for x0, y0, x1, y1 in cores:
        f.box(x0, y0, x1, y1, BASE, CORE, CAST)
        for z in (9.6, 10.2, 10.8):  # stepped corbels under the roof where it meets the core
            for y, d in ((y0, -1), (y1, 1)):
                x = x0 + 2.2 if x0 < 240 else x1 - 2.2
                r = rect(x - 1.6, min(y, y + d * (z - 9.2) * .7), x + 1.6, max(y, y + d * (z - 9.2) * .7))
                f.prism(r, z, z + .6, "cast_plain", roof="sill", collide=False, bottom=True)
    f.ramps()


# ---------------------------------------------------------------------- Founders Building
def ribs(f, a, b, z0, z1, pitch=1.25, deep=.34, tile="cast_plain"):
    """Deep vertical concrete ribs, as in the rock garden photo."""
    length, u, n = side(a, b)
    count = max(1, round(length / pitch))
    step = length / count
    for i in range(count):
        l, r = i * step + step * .22, i * step + step * .78
        p, q = along(a, u, n, l), along(a, u, n, r)
        P, Q = along(a, u, n, l + .08, deep), along(a, u, n, r - .08, deep)
        f.flat([(P, z0), (Q, z0), (Q, z1), (P, z1)], tile)
        f.flat([(p, z0), (P, z0), (P, z1), (p, z1)], "soffit")
        f.flat([(Q, z0), (q, z0), (q, z1), (Q, z1)], "soffit")
    f.wall(a, b, z0, z1, "cast_plain")


def stone(m, tile, points, slab=1.8, size=.24):
    """Quad (sloped or level) laid with slabs of speckled stone, at a scale that shows the grain."""
    (a, za), (b, zb), (c, zc), (d, zd) = points
    across = max(1, math.ceil(math.dist(a, b) / slab - .05))
    w, deep = math.dist(a, b) / across * size, min(.9, max(.1, math.dist((*a, za), (*d, zd))) * size)
    for i in range(across):
        l, r = i / across, (i + 1) / across
        k = i * 5 + round(za * 7)                             # another part of the tile for every slab
        u, v = .04 + (.92 - w) * (k % 4) / 3, .04 + (.92 - deep) * (k * 3 % 7) / 6
        m.quad(tile, [(lerp(a, b, l), za), (lerp(a, b, r), zb), (lerp(d, c, r), zc), (lerp(d, c, l), zd)],
               ((u, v), (u + w, v), (u + w, v + deep), (u, v + deep)))


def founders_stairs(m, f):
    """Walled stairs up the slope to the south-east door, with stone planters beside them.

    From the owner's photos 20 to 23. Landing, wall and planter heights are from the laser scan; the number of
    steps is counted from photo 22.
    """
    at = lambda z: z - 208.53                                 # scan elevation to height above the building's seat
    W, E, FOOT, LAND, UP, HEAD, DOOR = 154.3, 156.8, 180.0, 182.3, 184.6, 192.0, 194.3
    low, mid, high = m.ground((155.5, FOOT)) + .02, at(209.0), at(211.72)

    def flight(y0, y1, z0, z1, x1, steps):
        for i in range(steps):
            y, z = y0 + (y1 - y0) * i / steps, z0 + (z1 - z0) * (i + 1) / steps
            n = y0 + (y1 - y0) * (i + 1) / steps
            stone(m, "roof", [((W, y), z - (z1 - z0) / steps), ((x1, y), z - (z1 - z0) / steps), ((x1, y), z), ((W, y), z)])
            stone(m, "roof", [((W, y), z), ((x1, y), z), ((x1, n), z), ((W, n), z)])
        m.solids["paving"].append([[W, y0, z0], [x1, y0, z0], [x1, y1, z1], [W, y1, z1]])

    flight(FOOT, LAND, low, mid, E, 6)
    flight(UP, HEAD, mid, high, E, 16)
    for y0, y1, z in ((LAND, UP, mid), (HEAD, DOOR, high)):
        stone(m, "roof", [((W, y0), z), ((E, y0), z), ((E, y1), z), ((W, y1), z)])
        m.solids["paving"].append([[W, y0, z], [E, y0, z], [E, y1, z], [W, y1, z]])

    def block(x0, y0, x1, y1, top):
        f.box(x0, y0, x1, y1, BASE, at(top), "block", roof="sill")

    for y0, y1, top in ((179.4, 180.7, 209.3), (180.7, 183.0, 210.3), (183.0, 187.0, 211.0), (187.0, 190.0, 212.0), (190.0, DOOR, 213.0)):
        block(W - .42, y0, W, y1, top)
    for y0, y1, top in ((181.3, 187.6, 210.85), (187.6, 190.0, 212.0), (190.0, DOOR, 213.0)):
        block(E, y0, E + .4, y1, top)
    block(E - .02, 180.85, E + .48, 181.35, 211.05)           # pier at the front of the wall
    # Upper planter against the wall, a lower one in front of it and one beside the plaza.
    for x0, y0, x1, y1, top, leaf in ((E + .4, 181.6, 161.3, 187.4, 210.85, .5), (E + .48, 180.4, 161.9, 181.6, 209.0, .45),
                                      (161.3, 181.6, 165.4, 187.4, 208.1, .5)):
        block(x0, y0, x1, y1, top)
        l, r, s, e = x0 + .15, x1 - .15, y0 + .15, y1 - .1    # one planted mass with an uneven top
        nx, ny = max(2, round((r - l) / .9)), max(1, round((e - s) / 1.4))
        def at_grid(i, j, l=l, r=r, s=s, e=e, nx=nx, ny=ny, top=top, leaf=leaf):
            x, y = l + (r - l) * i / nx, s + (e - s) * j / ny
            rough = ((i * 7 + j * 11 + round(l)) % 5) / 5
            inset = .1 + .08 * rough
            x += inset * ((i == 0) - (i == nx))
            y += inset * ((j == 0) - (j == ny))
            return (x, y), at(top) + leaf * (.8 + .4 * rough)
        for i in range(nx):
            for j in range(ny):
                m.turf([at_grid(i, j), at_grid(i + 1, j), at_grid(i + 1, j + 1), at_grid(i, j + 1)])
        rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
        for (i, j), (k, n) in zip(rim, rim[1:] + rim[:1]):
            p, q = ((l + (r - l) * g / nx, s + (e - s) * h / ny) for g, h in ((i, j), (k, n)))
            m.turf([(p, at(top)), (q, at(top)), at_grid(k, n), at_grid(i, j)])
    # Pale handrails on both sides.
    for x in (W + .08, E - .08):
        line = [(FOOT, low), (LAND, mid), (UP, mid), (HEAD, high)]
        for (y0, z0), (y1, z1) in zip(line, line[1:]):
            m.beam((x, y0), (x, y1), z0 + .9, z1 + .9, .05, .05, "fin")
        m.beam((x, FOOT), (x, FOOT), low, low + .9, .05, .05, "fin")
    # Door at the top, one storey above the pavilion's floor.
    f.doors((155.5, DOOR), (1, 0), (0, -1), z=high + .02)
    f.glass((154.5, DOOR - .05), (156.5, DOOR - .05), high + 2.36, high + 3.5, "pane", 2)


def founders_building(m):
    """1960s concrete building with a renovated east pavilion of glass, metal fins and a broad roof.

    Photo 12 shows the pavilion and a corner of the older building behind it. The older
    elevations have no photograph: they follow Berkner Hall, its contemporary. The side towards
    Founders North is ribbed beside the rock garden (web photos 73 and 83, confirmed by the owner).
    """
    f = Forms(m)
    TOP, GRADE = 11.85, 2.1
    X0, X1, Y0, Y1 = 67.35, 157.0, 188.6, 230.2
    for a, b in (((X0, Y0), (105.9, Y0)), ((115.25, Y0), (X1 - 3.7, Y0)), ((X1 - 2.8, Y1), (115.9, Y1))):
        ribbon(f, a, b, [(3.1, 5.0), (7.4, 9.5)], TOP, base=BASE, bay=6.4)
    ribs(f, (105.8, Y1), (X0, Y1), BASE, TOP)
    f.wall((115.9, Y1), (105.8, Y1), BASE, TOP, CAST)       # under and above the bridge to Founders North
    f.doors((110.7, Y1), (-1, 0), (0, 1), z=m.ground((102, 232)) + .71)       # on the raised floor there
    # South entrance set back between the two halves.
    f.wall((105.9, Y0), (105.9, 191.9), BASE, TOP, ROUGH)
    f.wall((115.25, 191.9), (115.25, Y0), BASE, TOP, ROUGH)
    f.wall((105.9, 191.9), (115.25, 191.9), 5.6, TOP, CAST)
    f.glass((105.9, 191.9), (115.25, 191.9), -.3, 5.6, "storefront", 3.1)
    f.doors((110.04, 191.9), (1, 0), (0, -1), z=max(.03, m.ground((110.04, 191.2)) + .04))
    for x, flip in ((X0, True), (X1 - 3.7, False)):
        for y0, y1 in ((Y0, 194.3), (224.1, Y1)):
            a, b = ((x, y1), (x, y0)) if flip else ((x, y0), (x, y1))
            f.wall(a, b, BASE, TOP, ROUGH)
    ring = [(X0, Y0), (105.9, Y0), (105.9, 191.9), (115.25, 191.9), (115.25, Y0), (X1 - 3.7, Y0), (X1 - 3.7, Y1), (X0, Y1)]
    f.slab(ring, TOP, "roof")
    f.solid(ring, -1.2, TOP)
    # Stair and service cores across both ends, the roof spine and the plant room.
    for x0, x1 in ((60.95, 67.5), (153.2, 161.4)):
        r = rect(x0, 194.3, x1, 224.2)
        for lo, hi, finish in ((BASE, 6.2, ROUGH), (6.2, 7.2, CAST), (7.2, 13.6, ROUGH), (13.6, 15.9, CAST)):
            f.prism(r, lo, hi, finish, roof="roof" if hi == 15.9 else None, collide=False)
        f.solid(r, -1.2, 15.9)
    f.box(67.4, 208.6, 153.3, 211.4, TOP - .05, 15.2, "cast_plain")
    f.box(91.8, 199.0, 132.4, 219.4, TOP - .05, 17.0, ROUGH)
    f.doors((60.95, 210.05), (0, -1), (-1, 0), z=max(.03, m.ground((60.3, 210)) + .04))

    # East pavilion.
    x0, x1, y0, y1 = 161.3, 172.1, 192.7, 226.2
    base, band0, band1, soffit = -1.25, 1.95, 2.95, 10.6

    def ground_glass(a, b, bay):                             # the lower two of the six rows of panes in the tile
        length, u, n = side(a, b)
        count = max(1, round(length / bay))
        for i in range(count):
            p, q = (along(a, u, n, length * k / count) for k in (i, i + 1))
            m.quad("curtain", [(p, base + .12), (q, base + .12), (q, band0), (p, band0)], ((0, 0), (1, 0), (1, 1 / 3), (0, 1 / 3)))

    faces = [((x0, y0), (x1, y0), 0), ((x1, y0), (x1, y1 - 3.0), 1), ((x1, y1), (x0, y1), 2)]
    for a, b, which in faces:
        length, u, n = side(a, b)
        at = lambda t, d=0: along(a, u, n, t, d)
        f.wall(a, b, BASE, base + .12, "cast_plain", out=-.5)
        ground_glass(at(0, -.5), at(length, -.5), 2.8)
        if which == 2:
            a = at(3.0)
            length -= 3.0
        f.glass(along(a, u, n, 0, -.5), along(a, u, n, length, -.5), band1, soffit, "curtain", 2.8)
        count = max(2, round(length / 2.72))
        for i in range(count + 1):
            t = min(length - .1, max(.1, length * i / count))
            f.plate(along(a, u, n, t, .12), u, n, band1 + .2, soffit - .3, 1.15, .16, "fin")
    f.wall((x1 - .5, y1 - 3.0), (x1 - .5, y1 - .5), BASE, base + .12, "cast_plain")
    ground_glass((x1 - .5, y1 - 3.0), (x1 - .5, y1 - .5), 2.5)
    # Open corner bay on the north-east with its balcony.
    f.glass((x1 - 3.0, y1 - 3.0), (x1 - 3.0, y1 - .5), band1, soffit, "curtain", 2.8)
    f.glass((x1 - .5, y1 - 3.0), (x1 - 3.0, y1 - 3.0), band1, soffit, "curtain", 2.8)
    f.wall((x1, y1 - 3.0), (x1, y1), 6.3, 7.1, "panel")
    f.wall((x1, y1), (x1 - 3.0, y1), 6.3, 7.1, "panel")
    f.slab(rect(x1 - 3, y1 - 3, x1, y1), 6.35, "panel")
    f.slab(rect(x1 - 3, y1 - 3, x1, y1), 6.3, "panel", down=True)
    f.plate((x1 + .12, y1 - 1.5), (0, 1), (1, 0), band1 + .2, soffit - .3, 1.15, .16, "fin")
    # Metal band and columns.
    band = rect(x0, y0 - .15, x1 + .15, y1 + .15)
    f.prism(band, band0, band1, "panel", roof="panel", collide=False, bottom=True, soffit="panel")
    for x, y in ((x1 + .2, y0 - .1), (x1 + .2, y0 + 11), (x1 + .2, y1 - 11), (x1 + .2, y1 + .1), (x0 + 1, y0 - .1), (x0 + 1, y1 + .1)):
        f.box(x - .3, y - .3, x + .3, y + .3, base - .4, soffit + .1, "panel", roof=None)
    # Broad roof whose soffit rises to a thin edge.
    r_in, r_out = rect(x0, y0 - .2, x1 + .3, y1 + .2), rect(x0, y0 - 1.3, 175.1, y1 + 1.3)
    for k in (0, 1, 2):
        a, b, c, d = r_out[k], r_out[k + 1], r_in[k], r_in[k + 1]
        count = max(1, round(math.dist(a, b) / 4))
        lerp = lambda p, q, t: tuple(p[i] + (q[i] - p[i]) * t for i in range(2))
        for i in range(count):
            s, e = i / count, (i + 1) / count
            f.flat([(lerp(a, b, e), 11.25), (lerp(a, b, s), 11.25), (lerp(c, d, s), soffit), (lerp(c, d, e), soffit)], "metal")
        f.wall(a, b, 11.25, 11.5, "panel")
    f.slab(r_in, soffit, "metal", down=True)
    f.slab(r_out, 11.5, "panel")
    f.solid(rect(x0 - .2, y0 + .4, x1 - .4, y1 - .4), -1.6, band0)
    f.solid(band, band0, band1)
    f.solid(rect(x0, y0 + .4, x1 - .4, y1 - 3), band1, soffit)
    f.solid(r_out, 11.2, 11.5)
    for p, u, n in (((x1 - .5, 209.88), (0, 1), (1, 0)), ((165.64, y0 + .5), (1, 0), (0, -1)), ((165.97, y1 - .5), (-1, 0), (0, 1))):
        f.doors(p, u, n, z=max(base + .12, m.ground(along(p, u, n, 0, 1)) + .04), width=2.4)
    founders_stairs(m, f)
    f.ramps()


FORMS = {
    "cecil_h_green_hall": green_hall,
    "lloyd_v_berkner_hall": berkner_hall,
    "eugene_mcdermott_library": mcdermott_library,
    "founders_building": founders_building,
}

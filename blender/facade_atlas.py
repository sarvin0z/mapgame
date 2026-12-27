"""Original facade textures for the building generator.

Tiles are painted in sRGB, with a padded border for atlas filtering. The
geometry subdivides long surfaces at repeat boundaries, so there is no need
for a building-sized texture or a material per finish.
"""
import struct
import zlib
from pathlib import Path

import bpy
import numpy as np

GRID = 4
PADDING = 8


def fin_screen(tile, x, y):
    """Height and mask for three different zinc blade depths on a glazed bay."""
    count = tile.get("divisions", 10)
    column = (x * count).astype(int)
    u = x * count % 1
    depth = np.take([.8, 1, .43, .63, .82], column % 5)
    width = np.take([.24, .40, .24, .32, .36], column % 5)
    # Some blades stop short of the sill, just as on the long lab elevation.
    tip = np.take([.98, .88, .75, .97, .65], column % 5)
    vertical = ((y < tip) | (y > .935)) if tile.get("stagger", True) else np.ones_like(y, dtype=bool)
    bevel = np.clip(np.minimum(u - .13, .13 + width - u) * 28, 0, 1)
    height = depth * bevel * vertical
    return height, bevel > 0, vertical


def paint_normal(tile, color):
    size = color.shape[0]
    kind = tile.get("pattern")
    y, x = (np.indices((size, size), dtype=float) + .5) / size
    if kind == "finScreen":
        height, _, _ = fin_screen(tile, x, y)
    else:
        luminance = color.astype(float).mean(axis=2)
        height = (luminance - (np.roll(luminance, 1, 1) + np.roll(luminance, -1, 1)) * .5) / 75
    dy, dx = np.gradient(height)
    v = np.stack((-dx * 1.9, dy * 1.3, np.ones_like(height)), axis=-1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return np.rint((v * .5 + .5) * 255).astype(np.uint8)


def write_png(path, pixels):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    height, width, _ = pixels.shape
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in pixels)
    Path(path).write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    )


def label_image(image, tile):
    """Rasterize Blender's built-in lettering into one or more atlas regions."""
    size = image.shape[0]
    labels = tile["labels"]
    for i, label in enumerate(labels):
        font = bpy.data.curves.new("Atlas lettering", "FONT")
        font.body = label
        obj = bpy.data.objects.new("Atlas lettering", font)
        bpy.context.scene.collection.objects.link(obj)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            points = np.array([(v.co.x, v.co.y) for v in mesh.vertices])
            low, high = points.min(axis=0), points.max(axis=0)
            # Leave a small background border so the sign reads as a shallow plaque.
            points = (points - low) / (high - low)
            first, last = i * size // len(labels), (i + 1) * size // len(labels)
            points[:, 0] = 5 + points[:, 0] * (size - 10)
            points[:, 1] = first + (1 - points[:, 1]) * (last - first - 10) + 5
            background = list(bytes.fromhex(tile.get("labelBackground", "484c4b")))
            foreground = list(bytes.fromhex(tile["color"]))
            mask = np.zeros((last - first, size), dtype=bool)
            for face in mesh.loop_triangles:
                a, b, c = points[list(face.vertices)]
                x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int)
                x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
                if x0 == x1 or y0 == y1:
                    continue
                yy, xx = np.mgrid[y0:y1, x0:x1] + .5
                def edge(p, q):
                    return (xx - p[0]) * (q[1] - p[1]) - (yy - p[1]) * (q[0] - p[0])
                sides = np.array([edge(a, b), edge(b, c), edge(c, a)])
                inside = np.all(sides >= 0, axis=0) | np.all(sides <= 0, axis=0)
                mask[y0 - first:y1 - first, x0:x1] |= inside
            if tile.get("boldLabels"):
                padded = np.pad(mask, 1)
                mask = (mask | padded[:-2, 1:-1] | padded[2:, 1:-1] |
                        padded[1:-1, :-2] | padded[1:-1, 2:])
            image[first:last] = background
            image[first:last][mask] = foreground
        finally:
            evaluated.to_mesh_clear()
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(font)
    return image


def cloud(rng, size, cells):
    """Smooth noise in -1..1 from a coarse random grid."""
    grid = rng.uniform(-1, 1, (cells + 1, cells + 1))
    t = (np.arange(size) + .5) / size * cells
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    rows = grid[i] * (1 - f)[:, None] + grid[i + 1] * f[:, None]
    return rows[:, i] * (1 - f) + rows[:, i + 1] * f


def paint_surface(tile, rng, x, y):
    """Weathered finishes for walls seen at real scale (one tile covers about 4 m). y runs down."""
    size = x.shape[0]
    rgb = np.array(list(bytes.fromhex(tile["color"])), dtype=float)
    kind = tile["pattern"]
    metre = tile.get("metres", 4.0)
    px = metre / size
    grain = rng.normal(0, 1, x.shape)
    tone = 5 * cloud(rng, size, 3) + 4 * cloud(rng, size, 9) + 3 * cloud(rng, size, 40)
    warm = 2.5 * cloud(rng, size, 5)
    if kind == "cast":
        tone += 2.2 * grain
        # Air holes, a few form-tie plugs and rain streaks that start at the top edge.
        pits = rng.random(x.shape) > .9985
        tone -= 26 * pits
        if tile.get("ties", True):
            for cx in (.19, .5, .81):
                for cy in (.22, .72):
                    d = np.hypot(x - cx, y - cy) * metre
                    tone -= 17 * (d < .028) + 6 * ((d < .05) & (d >= .028))
        streaks = np.zeros(size)
        for _ in range(tile.get("streaks", 9)):
            c, w = rng.random(), rng.uniform(.004, .028)
            streaks += rng.uniform(.25, 1) * np.exp(-((x[0] - c) / w) ** 2)
        reach = np.exp(-y / (.16 + .22 * (cloud(rng, size, 24) + 1)))
        tone -= 21 * np.minimum(streaks, 1.2) * reach + 9 * np.exp(-y / .035)
        if tile.get("joints", True):
            tone -= 34 * (np.minimum(x, 1 - x) * metre < .011) + 30 * (np.minimum(y, 1 - y) * metre < .011)
            tone += 9 * ((x * metre > .011) & (x * metre < .022))
        if courses := tile.get("reveals"):
            # Horizontal grooves cast into the panel: a dark slot with a lit lower lip.
            slot = y * courses % 1 * metre / courses
            tone -= 40 * (slot < .03)
            tone += 12 * ((slot >= .03) & (slot < .055))
            tone += np.take(tile.get("bands", [0]), (y * courses).astype(int), mode="wrap")
    elif kind == "hammered":
        # Vertical ribs broken by hand tooling, exposing dark and pale pebbles.
        ribs = np.sin(x * metre / .062 * 2 * np.pi + 1.1 * cloud(rng, size, 30))
        rough = cloud(rng, size, size // 5) + .8 * cloud(rng, size, size // 9)
        tone += 7 * ribs + 10 * rough + 4 * grain - 5 * (ribs < -.55)
        tone -= 10 * np.exp(-y / .05)
        tone -= 40 * (np.minimum(x, 1 - x) * metre < .014) + 34 * (np.minimum(y, 1 - y) * metre < .014)
    elif kind == "seam":
        n = tile.get("divisions", 9)
        u = x * n % 1
        tone += rng.uniform(-7, 7, n)[(x * n).astype(int)] + 1.2 * grain
        tone += 30 * (u < .05) - 26 * ((u >= .05) & (u < .11))
        if gap := tile.get("gap"):  # shadow between separate fins
            tone -= tile.get("shadow", 46) * (u > 1 - gap)
        tone -= 9 * (cloud(rng, size, 12) > .35) * y
    elif kind == "gravel":
        tone += 11 * cloud(rng, size, size // 4) + 6 * grain
    elif kind == "pebble":
        # Exposed-aggregate paving with saw-cut joints.
        a = cloud(rng, size, size // 6)
        tone += 17 * a + 4 * grain
        warm += 8 * cloud(rng, size, size // 6)
        tone -= 38 * ((x * 2 % 1) * metre / 2 < .012) + 38 * ((y * 2 % 1) * metre / 2 < .012)
    elif kind == "sheet":
        columns, rows = tile.get("courses", [2, 4])
        tone = .35 * tone + 1.0 * grain * .6 + 6 * (.5 - y)
        edge = lambda t, n: np.minimum(t * n % 1, 1 - t * n % 1) * metre / n
        tone -= 46 * ((edge(x, columns) < .009) | (edge(y, rows) < .009))
    elif kind in ("darkGlass", "teal"):
        columns, rows = tile.get("courses", [2, 1])
        col, row = (x * columns).astype(int), (y * rows).astype(int)
        # Sky reflected at the top fading to the dim room; each pane sits at a slightly different angle.
        lift = rng.uniform(.4, 1.2, (rows, columns))[row, col]
        local = y * rows % 1
        sky = np.array(tile.get("sky", [70, 84, 96]), dtype=float)
        amount = np.clip(.5 * lift * (1 - y) + .12 * cloud(rng, size, 6), 0, .75)[..., None]
        color = rgb * (1 - amount) + sky * amount
        if tile.get("ceiling"):
            color += 17 * (np.abs(local - .16) < .02)[..., None] * (np.abs((x * columns % 1) - .5) < .3)[..., None]
        bar = tile.get("bar", .05)
        width, height = tile.get("unit", [3.0, 2.6])
        ex = np.minimum(x * columns % 1, 1 - x * columns % 1) * width / columns
        ey = np.minimum(local, 1 - local) * height / rows
        frame = np.array(tile.get("frame", [46, 42, 38]), dtype=float)
        color[(ex < bar / 2) | (ey < bar / 2) | (np.minimum(x, 1 - x) * width < bar) |
              (np.minimum(y, 1 - y) * height < bar)] = frame
        if transom := tile.get("transom"):
            color[(np.abs(y - transom) * height < bar / 2) |
                  ((y > transom) & (np.minimum(x * columns * 2 % 1, 1 - x * columns * 2 % 1) * width / columns / 2 < bar / 2))] = frame
        for level in tile.get("lines", []):
            color[np.abs(y - level) * height < bar / 2] = frame
        if floor := tile.get("floor"):
            color[y * height < floor] = tile.get("floorColor", [214, 218, 218])
        if pier := tile.get("pier"):  # solid cladding between window groups
            color[np.minimum(x, 1 - x) * width < pier / 2] = frame - 14
        if tile.get("doors"):
            color[(np.abs(x - .5) < .11) & (np.abs(y - .56) < .012)] = [168, 166, 158]
        return np.clip(color + grain[..., None] * .8, 0, 255).astype(np.uint8)
    elif kind == "scales":
        # Diamond shingles in several anodised colours; each one laps the one below.
        across, down = tile.get("courses", [10, 14])
        a, b = x * across + y * down, x * across - y * down
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        # Cells repeat across the tile edges, so neighbouring tiles line up.
        key = ((i + j) % (2 * across), (i - j) % (2 * down))
        pick = rng.random((2 * across, 2 * down))[key]
        drift = .5 + .3 * cloud(rng, size, 3)
        shades = np.asarray([list(bytes.fromhex(c)) for c in tile["tones"]], dtype=float)
        choice = np.clip((drift + .55 * (pick - .5)) * len(shades), 0, len(shades) - 1).astype(int)
        rgb = shades[choice]
        if spots := tile.get("spots"):
            rgb = np.where((pick > .996)[..., None], np.array(list(bytes.fromhex(spots)), dtype=float), rgb)
        fa, fb = a % 1, b % 1
        tone = .5 * tone + .8 * grain + 9 * (fa - fb)
        tone -= 30 * ((fa > .93) | (fb < .07)) - 13 * ((fa < .09) | (fb > .91))
        warm = warm * .3
    elif kind == "ashlar":
        # Split limestone in uneven courses.
        cuts = np.concatenate(([0], np.cumsum(rng.uniform(.6, 1.5, tile.get("rows", 26)))))
        cuts /= cuts[-1]
        row = np.clip(np.searchsorted(cuts, y[:, 0], side="right") - 1, 0, len(cuts) - 2)
        edge = np.minimum(y[:, 0] - cuts[row], cuts[row + 1] - y[:, 0]) * metre
        for r in range(len(cuts) - 1):
            lines = row == r
            joints = np.sort(rng.random(rng.integers(5, 9)))
            stone = np.searchsorted(joints, x[0]) % len(joints)
            tone[lines] += rng.uniform(-13, 11, len(joints))[stone]
            gap = np.min(np.abs(x[0][:, None] - joints[None]), axis=1) * metre
            tone[lines] -= 30 * (gap < .012)
        tone += 9 * cloud(rng, size, size // 6) + 3 * grain
        tone -= (34 * (edge < .012) - 9 * ((edge >= .012) & (edge < .03)))[:, None]
    elif kind == "masonry":
        # Running-bond brick at real size, with a little mortar relief.
        across, down = tile.get("courses", [18, 52])
        row = (y * down).astype(int)
        u = (x * across + .5 * (row % 2)) % across
        tone += tile.get("spread", 1) * rng.uniform(-15, 13, (down, across))[row, u.astype(int)]
        if tones := tile.get("tones"):  # bricks of several colours
            shades = np.asarray([list(bytes.fromhex(c)) for c in tones], dtype=float)
            rgb = shades[rng.integers(0, len(shades), (down, across))[row, u.astype(int)]]
        joint = (u % 1 < .06) | (y * down % 1 < .16)
        rgb = np.where(joint[..., None], np.array(list(bytes.fromhex(tile.get("mortar", "a59a8c"))), dtype=float), rgb)
        tone = np.where(joint, .4 * tone, tone)
    elif kind == "shingle":
        across, down = tile.get("courses", [34, 40])
        row = (y * down).astype(int)
        u = (x * across + rng.uniform(0, 1, down)[row]) % across
        tone += rng.uniform(-11, 11, (down, across))[row, u.astype(int)] - 17 * (y * down % 1 > .86) - 9 * (u % 1 < .06)
    elif kind == "boards":
        n = tile.get("divisions", 26)
        u = x * n % 1
        tone += rng.uniform(-13, 13, n)[(x * n).astype(int)] + 4 * cloud(rng, size, 60) - 36 * (u < .09)
    out = rgb + tone[..., None] + warm[..., None] * np.array([1, .3, -1])
    return np.clip(out, 0, 255).astype(np.uint8)


def paint_windows(tile, image, rng, x, y):
    """Punched windows in a storey-high wall bay: cast surround, frame, glazing and a head shadow.

    Each entry is (x0, x1, y0, y1, columns, rows) as fractions of the bay, y from the top.
    """
    out = image.astype(float)
    mean = out.mean(axis=(0, 1))
    for x0, x1, y0, y1, color in tile.get("strips", []):  # panels of another colour in the same bay
        area = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
        out[area] = (out - mean + np.array(list(bytes.fromhex(color)), dtype=float))[area]
    if not tile.get("windows"):
        return np.clip(out, 0, 255).astype(np.uint8)
    width, height = tile.get("unit", [3.6, 3.5])
    frame = np.array(tile.get("frame", [222, 220, 210]), dtype=float)
    trim = np.array(tile.get("trim", [214, 204, 184]), dtype=float)
    glass = np.array(tile.get("glass", [44, 62, 66]), dtype=float)
    sky = np.array(tile.get("sky", [104, 130, 138]), dtype=float)
    for x0, x1, y0, y1, columns, rows in tile["windows"]:
        inside = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
        dx = np.maximum(np.maximum(x0 - x, x - x1), 0) * width
        dy = np.maximum(np.maximum(y0 - y, y - y1), 0) * height
        sill = tile.get("surround", .1)
        out[(~inside) & (dx < sill) & (dy < sill)] = trim
        out[(~inside) & (dx < sill + .05) & (y > y1) & (dy >= sill) & (dy < sill + .05)] *= .72
        u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        lift = rng.uniform(.25, .75) * np.clip(1 - v, 0, 1) + .1 * cloud(rng, x.shape[0], 5)
        pane = glass + (sky - glass) * np.clip(lift, 0, 1)[..., None]
        pane *= np.where(v * (y1 - y0) * height < .12, .55, 1)[..., None]  # shadow under the head
        ex = np.minimum(u * columns % 1, 1 - u * columns % 1) * (x1 - x0) * width / columns
        ey = np.minimum(v * rows % 1, 1 - v * rows % 1) * (y1 - y0) * height / rows
        pane[(ex < .035) | (ey < .035)] = frame
        out[inside] = pane[inside]
    return np.clip(out, 0, 255).astype(np.uint8)


PALETTE_GRID = 3  # a palette tile holds up to nine plain finishes, or grid x grid


def paint_palette(tile, rng, size):
    """Small plain finishes (sills, soffits, lettering) that do not need a tile each."""
    grid = tile.get("grid", PALETTE_GRID)
    cells = np.zeros((grid, grid, 3))
    for i, color in enumerate(tile["finishes"].values()):
        cells[i // grid, i % grid] = list(bytes.fromhex(color))
    index = np.minimum(np.arange(size) * grid // size, grid - 1)
    pixels = cells[index][:, index] + (2.5 * cloud(rng, size, 60) + rng.normal(0, 1.2, (size, size)))[..., None]
    return np.clip(pixels, 0, 255).astype(np.uint8)


SURFACES = {"cast", "hammered", "seam", "gravel", "pebble", "sheet", "darkGlass", "teal", "scales", "ashlar", "boards",
            "masonry", "shingle"}


def paint(tile, seed, size):
    rng = np.random.default_rng(seed)
    y, x = (np.indices((size, size), dtype=float) + 0.5) / size
    kind = tile.get("pattern", "plain")
    if kind == "palette":
        return paint_palette(tile, rng, size)
    if kind in SURFACES:
        return paint_windows(tile, paint_surface(tile, rng, x, y), rng, x, y)
    rgb = np.array(list(bytes.fromhex(tile["color"])), dtype=float)
    detail = rng.normal(0, 1.3, x.shape)
    if tile.get("labels"):
        return label_image(np.empty((size, size, 3), dtype=np.uint8), tile)

    if kind == "cableScreen":
        # Open parking decks behind metal mesh, columns and silver cables. Bands run from the top.
        width, height = tile["unit"]
        across, down = x * width, y * height
        out = np.empty((*x.shape, 3))
        for y0, y1, color, mesh in tile["bands"]:
            row = (down >= y0) & (down < y1)
            weave = mesh * (np.sin(across * 2 * np.pi / .16) - .6)
            out[row] = (np.array(list(bytes.fromhex(color)), dtype=float) + weave[..., None])[row]
        gap = (across % (width / 4) > width / 4 - .35) & (((across * 4 / width).astype(int) % 2) == 1)
        out[gap] *= .6
        out[across < .55] = rgb
        out += (6 * cloud(rng, x.shape[0], 5) + detail)[..., None]
        post = across % (width / 4)
        out[(post < .07) | (down % tile.get("cables", .95) < .075)] = [150, 156, 158]
        return np.clip(out, 0, 255).astype(np.uint8)
    if kind == "spectra":
        # Small glazed tiles in tall panels of several blues, crossed by short bright bars like emission lines.
        columns, width, height = tile["columns"], *tile["unit"]
        blues = np.asarray([list(bytes.fromhex(c)) for c in tile["tones"]], dtype=float)
        bars = np.asarray([list(bytes.fromhex(c)) for c in tile["bars"]], dtype=float)
        out = np.empty((*x.shape, 3))
        for i in range(columns):
            inside = (x * columns).astype(int) == i
            cuts = np.sort(rng.uniform(.1, .9, 3))
            shade = blues[rng.integers(0, len(blues), 4)]
            out[inside] = shade[np.searchsorted(cuts, y)][inside]
            for _ in range(tile.get("lines", 11)):
                at, u = rng.random(), x * columns - i
                out[inside & (np.abs(y - at) * height < .055) & (u > .08) & (u < .92)] = bars[rng.integers(len(bars))]
        joint = ((x * width / .2) % 1 < .12) | ((y * height / .2) % 1 < .12)
        out -= 13 * joint[..., None] + 26 * ((x * columns) % 1 < .03)[..., None]
        return np.clip(out + detail[..., None], 0, 255).astype(np.uint8)
    if kind == "finScreen":
        height, blade, vertical = fin_screen(tile, x, y)
        glass = np.array(tile.get("glass", [36, 74, 106]))
        pane = (x * 4) % 1
        window = np.broadcast_to(glass, (*x.shape, 3)).copy()
        window += np.rint(15 * (.66 - y))[..., None].astype(int)
        window[(pane < .022) | (abs(y - .52) < .023) | (y < .035) | (y > .957)] = [55, 60, 64]
        u = (x * tile.get("divisions", 10)) % 1
        gray = rgb + (16 * height + 11 * (u < .20) - 14 * (u > .36) + detail)[..., None]
        return np.clip(np.where((blade & vertical)[..., None], gray, window), 0, 255).astype(np.uint8)
    if kind == "steelScales":
        columns, rows = tile.get("courses", [5, 12])
        row = (y * rows).astype(int)
        along = (x * columns + .5 * (row % 2)) % columns
        col = along.astype(int)
        shades = np.asarray(tile["tones"], dtype=float)
        field = .54 + .2 * np.sin(8 * x + 6 * y) + .16 * np.cos(13 * y - x * 5)
        choices = np.clip((field + rng.normal(0, .15, (rows, columns))[row, col]) * len(shades),
                          0, len(shades) - 1).astype(int)
        seam = y * rows % 1
        edge = .045 + .075 * (2 * (along % 1) - 1) ** 2
        lap = 16 * ((seam >= edge) & (seam < edge + .06)) - 28 * (seam < edge)
        lap -= 22 * (along % 1 < .035)
        return np.clip(shades[choices] + (detail + lap)[..., None], 0, 255).astype(np.uint8)
    if kind in ("stone", "brick"):
        columns, rows = tile.get("courses", [3, 8])
        row = np.floor(y * rows).astype(int)
        along = (x * columns + (row % 2) * 0.5) % columns
        block = along.astype(int)
        detail += rng.uniform(-9, 9, (rows, columns))[row, block]
        detail -= 25 * ((along % 1 < 0.017) | (y * rows % 1 < (0.036 if kind == "brick" else 0.012)))
        detail += 1.6 * np.sin((y * 70 + x * 3) * np.pi)
    elif kind in ("panels", "ribs", "timber", "zinc"):
        n = tile.get("divisions", 8)
        u = (x * n) % 1
        column = (x * n).astype(int)
        detail += rng.uniform(-8, 8, n)[column]
        detail -= (31 if kind != "panels" else 14) * (u < (0.20 if kind == "timber" else 0.025))
        if kind in ("ribs", "timber"):
            detail += 14 * np.cos(u * 2 * np.pi) + 5 * np.sin(u * 4 * np.pi)
        if kind == "zinc":
            density = 0.30 + 0.15 * np.sin(x * 16 + y * 10)
            dots = ((x * 62 - .5) % 1 - .5) ** 2 + ((y * 91 - .5) % 1 - .5) ** 2
            detail -= 19 * (dots < density ** 2)
            detail += 23 * (u < .07) - 10 * (u > .91)
        if kind == "panels":
            detail -= 17 * (y * tile.get("rows", 3) % 1 < 0.013)
    elif kind == "perforated":
        dots = ((x * 32) % 1 - .5) ** 2 + ((y * 32 + (x * 32).astype(int) % 2 * .5) % 1 - .5) ** 2
        detail -= 68 * (dots < 0.12)
        detail += 14 * ((x < .018) | (x > .982) | (y < .025) | (y > .975))
    elif kind == "fluted":
        # Vary the length and depth of individual cast reliefs across a panel.
        for i in range(148):
            cx, cy = rng.random(2)
            sx, sy = rng.uniform(.003, .010), rng.uniform(.016, .105)
            skew = rng.uniform(-.036, .036)
            u = (x - cx - skew * (y - cy)) / sx
            v = (y - cy) / sy
            mask = np.maximum(0, 1 - np.abs(u)) * (v * v < 1)
            detail += mask * (8 + u * 28) * np.maximum(0, 1 - v * v) ** .25
        detail -= 21 * ((x * 3 % 1 < .018) | (y < .007))
    elif kind == "punched":
        gap = tile.get("gap", .35)
        hole = (x > gap / 2) & (x < 1 - gap / 2) & (y > .025) & (y < .975)
        frame = ((x < gap / 2 + .025) | (x > 1 - gap / 2 - .025) | (y < .07) | (y > .94)
                 | (abs(x - .5) < .012) | (abs(y - .67) < .012))
        colors = np.broadcast_to(rgb, (*x.shape, 3)).copy() + detail[..., None]
        colors[hole] = (np.array(tile.get("glass", [62, 86, 97])) + (14 * (.64 - y))[..., None])[hole]
        colors[frame & hole] = tile.get("frame", [170, 171, 158])
        return np.clip(colors, 0, 255).astype(np.uint8)
    elif kind in ("glass", "doors"):
        n = tile.get("divisions", 2)
        u = (x * n) % 1
        detail += 33 * (0.71 - y) + rng.uniform(-12, 12, n)[(x * n).astype(int)]
        detail += 8 * np.exp(-((y - (0.48 + .25 * x)) / .16) ** 2)
        bars = (u < 0.022) | (u > .978) | (abs(y - .24) < .009) | (y < .014) | (y > .982)
        if kind == "doors":
            bars |= (abs(y - .69) < .013) | (abs(x - .5) < .016)
        colors = rgb + detail[..., None]
        colors[bars] = tile.get("frame", [50, 58, 61])
        if kind == "doors":
            colors[(abs(y - .70) < .013) & (abs(x - .5) < .13)] = [155, 155, 144]
        return np.clip(colors, 0, 255).astype(np.uint8)
    return np.clip(rgb + detail[..., None], 0, 255).astype(np.uint8)


MATERIAL_PROPERTIES = {"facade": (0, .83), "glass": (.55, .11), "glassWarm": (.24, .16),
                       "glassLobby": (.13, .13), "metal": (.46, .42), "roof": (0, .91)}
RELIEF_PATTERNS = {"finScreen", "fluted", "steelScales", "stone", "brick", "ribs", "timber", "zinc"}


class FacadeAtlas:
    def __init__(self, name, tiles, path, atlas_size=1024, detail=False):
        # A tile with "within" is painted in the lower half of another tile's cell, which keeps the upper half.
        guests = {t["within"]: key for key, t in tiles.items() if "within" in t}
        halved = {**{host: 0 for host in guests}, **{key: 1 for key in guests.values()}}
        self.halves = {}
        shared = tiles
        tiles = {key: t for key, t in tiles.items() if "within" not in t}
        if not 0 < len(tiles) <= GRID ** 2:
            raise ValueError(f"{name}: atlas must have 1 to {GRID ** 2} tiles")
        size = atlas_size
        self.tile_size = tile_size = size // GRID
        usable = tile_size - 2 * PADDING
        data = np.zeros((size, size, 3), dtype=np.uint8)
        relief_patterns = RELIEF_PATTERNS if detail else {"finScreen"}
        has_relief = any(t.get("pattern") in relief_patterns for t in tiles.values())
        normal_data = np.empty_like(data) if has_relief else None
        orm_data = np.full_like(data, (255, 212, 0)) if detail else None
        if normal_data is not None:
            normal_data[:] = (128, 128, 255)
        normal_groups = set()
        self.tiles = {}
        self.finishes = {}  # finish name -> (palette tile, cell)
        materials = {}
        for i, (key, tile) in enumerate(tiles.items()):
            column, row = i % GRID, i // GRID
            x, y = column * tile_size, row * tile_size
            area = np.s_[y:y + tile_size, x:x + tile_size]
            padding = ((PADDING, PADDING), (PADDING, PADDING), (0, 0))
            color = paint(tile, i + 123, usable)
            if key in guests:
                guest = shared[guests[key]]
                half = usable // 2 - PADDING
                shrink = lambda image: np.stack([rows.mean(axis=0) for rows in np.array_split(image.astype(float), half)])
                color = np.concatenate([np.pad(np.rint(shrink(image)).astype(np.uint8), pad, mode="edge") for image, pad in (
                    (color, ((0, PADDING), (0, 0), (0, 0))),
                    (paint(guest, guest["seed"], usable), ((PADDING, 0), (0, 0), (0, 0))))])
                self.tiles[guests[key]] = (column, row, tile.get("material", "facade"))
                for name in (key, guests[key]):
                    self.halves[name] = (halved[name], half / usable)
            data[area] = np.pad(color, padding, mode="edge")
            group = tile.get("material", "facade")
            if detail and group in {"metal", "roof"}:
                metal, rough = MATERIAL_PROPERTIES[group]
                group = "facade"
            else:
                metal, rough = MATERIAL_PROPERTIES[group]
            if detail and group == "facade":
                orm = np.full_like(color, (255, round(rough * 255), round(metal * 255)))
                variation = (color.astype(float).mean(axis=2) - color.mean()) * .35
                orm[..., 1] = np.clip(orm[..., 1] + variation, 10, 255).astype(np.uint8)
                orm_data[area] = np.pad(orm, padding, mode="edge")
            if tile.get("pattern") in relief_patterns:
                normal_data[area] = np.pad(paint_normal(tile, color), padding, mode="edge")
                normal_groups.add(group)
            self.tiles[key] = (column, row, group)
            for cell, finish in enumerate(tile.get("finishes", {})):
                self.finishes[finish] = (key, cell, tile.get("grid", PALETTE_GRID))
            materials[group] = None
        write_png(path, data)
        img = bpy.data.images.load(str(path), check_existing=False)
        img.name = name + "_atlas"
        img.pack()
        def data_image(label, data):
            data_path = path.with_name(label + ".png")
            write_png(data_path, data)
            result = bpy.data.images.load(str(data_path), check_existing=False)
            result.name = name + "_" + label
            result.colorspace_settings.name = "Non-Color"
            result.pack()
            return result

        normal_img = data_image("normal", normal_data) if has_relief else None
        orm_img = data_image("surface", orm_data) if detail else None
        self.materials = {}
        for group in materials:
            metal, rough = MATERIAL_PROPERTIES[group]
            mat = bpy.data.materials.new("CampusAtlas_" + group)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            shader = nodes.get("Principled BSDF")
            shader.inputs["Metallic"].default_value = metal
            shader.inputs["Roughness"].default_value = rough
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
            if detail and group == "facade":
                surface = nodes.new("ShaderNodeTexImage")
                surface.image = orm_img
                channels = nodes.new("ShaderNodeSeparateColor")
                mat.node_tree.links.new(surface.outputs["Color"], channels.inputs["Color"])
                mat.node_tree.links.new(channels.outputs["Green"], shader.inputs["Roughness"])
                mat.node_tree.links.new(channels.outputs["Blue"], shader.inputs["Metallic"])
            if group == "glassWarm":
                shader.inputs["Emission Color"].default_value = (.65, .31, .106, 1)
                shader.inputs["Emission Strength"].default_value = .12
            elif group == "glassLobby":
                shader.inputs["Alpha"].default_value = .60
                mat.surface_render_method = "BLENDED"
            if group in normal_groups:
                normal_tex = nodes.new("ShaderNodeTexImage")
                normal_tex.image = normal_img
                normal = nodes.new("ShaderNodeNormalMap")
                normal.inputs["Strength"].default_value = .82
                mat.node_tree.links.new(normal_tex.outputs["Color"], normal.inputs["Color"])
                mat.node_tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
            self.materials[group] = mat

    def material(self, key):
        key = self.finishes.get(key, (key,))[0]
        return self.materials[self.tiles[key][2]]

    def uv(self, key, u, v):
        if key in self.halves:
            lower, share = self.halves[key]
            v = v * share + (0 if lower else 1 - share)
        if key in self.finishes:
            key, cell, grid = self.finishes[key]
            # Stay in the middle of the cell so mipmaps do not mix neighbours.
            u = (cell % grid + .3 + .4 * u) / grid
            v = 1 - (cell // grid + .3 + .4 * (1 - v)) / grid
        column, row, _ = self.tiles[key]
        usable = self.tile_size - 2 * PADDING - 1
        size = GRID * self.tile_size
        return ((column * self.tile_size + PADDING + .5 + u * usable) / size,
                1 - (row * self.tile_size + PADDING + .5 + (1 - v) * usable) / size)

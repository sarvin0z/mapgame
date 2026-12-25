"""Trees and street furniture for the campus grounds, modelled from the reference photos.

    blender -b --factory-startup --python blender/build_grounds.py -- public/models/grounds.glb [preview.png]

Trees are unit sized (height 1, canopy radius 1) and scaled per tree in the game. Each kind has a
Trunk, the Leaves (cards for the leaf-spray texture) and a Lite crown with a third of the cards.
Props are in metres, standing on y = 0. Coordinates below are the game's: x right, y up, z front.

References: live oaks and racks and bench, 97_Karl_Hoblitzelle_Hall_Exterior; magnolias and walk
lamp, 27_Student_Services_Building; walk lamp, 58_Sirius_Hall_Exterior_2024.
"""
import math
import random
import sys

import bpy
from mathutils import Quaternion, Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUT, PREVIEW = args[0], args[1] if len(args) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
B = lambda v: (v[0], -v[2], v[1])  # game axes to Blender axes
UP = Vector((0, 1, 0))
MATERIALS = {}


class Mesh:
    """Faces with per-corner-vertex normals, UVs and colours."""

    def __init__(self):
        self.v, self.n, self.uv, self.c, self.f = [], [], [], [], []

    def face(self, pts, normals, uvs, col):
        i = len(self.v)
        if isinstance(normals, Vector):
            normals = [normals] * len(pts)
        cols = col if isinstance(col[0], (tuple, list)) else [col] * len(pts)
        self.v += pts
        self.n += normals
        self.uv += uvs
        self.c += cols
        self.f.append(tuple(range(i, i + len(pts))))

    def tube(self, path, radii, seg, col=(1, 1, 1), cap=False, vscale=1.0):
        """Smooth tube along a path; `radii` per point."""
        rings, along = [], 0.0
        ref = None
        for k, p in enumerate(path):
            a, b = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
            d = (b - a).normalized()
            if ref is None:
                ref = d.cross(Vector((0.31, 0.17, 0.93)))
            side = (ref - d * ref.dot(d)).normalized()
            ref, other = side, d.cross(side)
            along += (p - path[k - 1]).length if k else 0
            rings.append([(p + (side * math.cos(t) + other * math.sin(t)) * radii[k], (side * math.cos(t) + other * math.sin(t)), (j / seg, along * vscale))
                          for j in range(seg + 1) for t in [j / seg * math.tau]])
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(seg):
                q = [r0[j], r0[j + 1], r1[j + 1], r1[j]]
                self.face([x[0] for x in q], [x[1] for x in q], [x[2] for x in q], col)
        if cap:
            r = rings[-1][:-1]
            self.face([x[0] for x in r], (path[-1] - path[-2]).normalized(), [x[2] for x in r], col)

    def lathe(self, profile, seg, col=(1, 1, 1)):
        """Revolve (radius, height) points about the vertical axis; flat along the profile, smooth around."""
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            L = math.hypot(r1 - r0, y1 - y0) or 1
            nr, ny = (y1 - y0) / L, (r0 - r1) / L
            for j in range(seg):
                a, b = j / seg * math.tau, (j + 1) / seg * math.tau
                P = lambda r, y, t: Vector((math.cos(t) * r, y, math.sin(t) * r))
                N = lambda t: Vector((math.cos(t) * nr, ny, math.sin(t) * nr))
                pts, ns = [P(r0, y0, a), P(r0, y0, b), P(r1, y1, b), P(r1, y1, a)], [N(a), N(b), N(b), N(a)]
                if r1 < 1e-4:
                    pts, ns = pts[:3], ns[:3]
                elif r0 < 1e-4:
                    pts, ns = [pts[0]] + pts[2:], [ns[0]] + ns[2:]
                self.face(pts, ns, [(0, 0)] * len(pts), col)

    def box(self, lo, hi, col=(1, 1, 1), skip=""):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        V = lambda *p: Vector(p)
        for key, n, q in (("t", V(0, 1, 0), [V(x0, y1, z0), V(x0, y1, z1), V(x1, y1, z1), V(x1, y1, z0)]),
                          ("b", V(0, -1, 0), [V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)]),
                          ("r", V(1, 0, 0), [V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x1, y0, z1)]),
                          ("l", V(-1, 0, 0), [V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1), V(x0, y1, z0)]),
                          ("f", V(0, 0, 1), [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)]),
                          ("k", V(0, 0, -1), [V(x0, y0, z0), V(x0, y1, z0), V(x1, y1, z0), V(x1, y0, z0)])):
            if key not in skip:
                self.face(q, n, [(0, 0), (1, 0), (1, 1), (0, 1)], col)

    def build(self, name, x=0.0, colour=(0.5, 0.5, 0.5)):
        # Wind every face so that it agrees with its normals.
        faces = []
        for f in self.f:
            a, b, c = (self.v[f[k]] for k in (0, 1, 2))
            g = (b - a).cross(c - a)
            faces.append(f if g.dot(sum((self.n[k] for k in f), Vector())) >= 0 else tuple(reversed(f)))
        me = bpy.data.meshes.new(name)
        me.from_pydata([B(p) for p in self.v], [], faces)
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            u = self.uv[loop.vertex_index]
            uv.data[loop.index].uv = u
        ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(self.c):
            ca.data[i].color = (*c, 1)
        me.color_attributes.active_color = ca
        me.normals_split_custom_set_from_vertices([Vector(B(n)).normalized() for n in self.n])
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.location = (x, 0, 0)
        scene.collection.objects.link(ob)
        print(f"{name:18s} {sum(len(p.vertices) - 2 for p in me.polygons):5d} triangles")
        return ob


# ---------------------------------------------------------------- trees
# H: height of a typical tree in canopy radii, so shapes are designed in true proportion and then
# squeezed to the unit tree. Clusters are (x, y, z, radius) in canopy radii.


def crown(rng, clusters, H, cards, size, weights=None, fill=0.3):
    total = [0.0]
    for i, c in enumerate(clusters):
        total.append(total[-1] + (weights[i] if weights else c[3] ** 2))
    cx = sum(c[0] * c[3] for c in clusters) / sum(c[3] for c in clusters)
    cz = sum(c[2] * c[3] for c in clusters) / sum(c[3] for c in clusters)
    lo, hi = min(c[1] - c[3] for c in clusters), max(c[1] + c[3] for c in clusters)
    full, lite = Mesh(), Mesh()
    for i in range(cards):
        # Even spread over the clusters by surface, and over each cluster by the golden angle.
        t = (i * 0.754877666) % 1 * total[-1]
        k = next(j for j in range(len(clusters)) if t <= total[j + 1])
        c = clusters[k]
        y = 1 - 2 * ((i * 0.569840291) % 1)
        a = i * 2.399963 + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a) * math.sqrt(1 - y * y), y, math.sin(a) * math.sqrt(1 - y * y)))
        depth = 1 - fill * rng.random() ** 2
        p = Vector(c[:3]) + d * c[3] * depth
        # Cards lie roughly along the crown's surface; some tip outward to break the outline.
        face = (d + Vector([rng.uniform(-1, 1) for _ in range(3)]) * 0.62).normalized()
        q = Vector((0, 0, 1)).rotation_difference(face) @ Quaternion((0, 0, 1), rng.uniform(0, math.tau))
        s = size * rng.uniform(0.8, 1.25)
        hue = rng.uniform(0.95, 1.05)
        light = 0.92 + 0.16 * rng.random()
        for mesh, scale in ((full, 1.0), (lite, 1.55)) if i % 3 == 0 else ((full, 1.0),):
            pts, ns, cols = [], [], []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                w = p + q @ Vector((u * s * scale / 2, v * s * scale / 2, 0))
                # Shading follows the whole crown, not the card: outward and a little up.
                o = Vector((w.x - cx, (w.y - (lo * 0.55 + hi * 0.45)) * 0.8, w.z - cz)).normalized() * 0.65 + (w - Vector(c[:3])).normalized() * 0.35
                ns.append((o + UP * 0.35).normalized())
                h = (w.y - lo) / (hi - lo)
                shade = (0.86 + 0.34 * max(0, min(1, h * 1.25))) * (1 - 0.6 * (1 - depth)) * light
                cols.append((shade * hue, shade, shade * (2 - hue)))
                pts.append(Vector((w.x, w.y / H, w.z)))
            mesh.face(pts, ns, [(0, 0), (1, 0), (1, 1), (0, 1)], cols)
    return full, lite


def trunk(H, height, r, limbs, seg=6):
    """Flared trunk and curved limbs. Limbs: (start height, end point, radius)."""
    m = Mesh()
    sq = lambda p: Vector((p[0], p[1] / H, p[2]))
    m.tube([sq((0, -0.03, 0)), sq((0.01, height * 0.22, 0)), sq((0.02, height, 0.01))], [r * 1.5, r, r * 0.78], seg, vscale=1.0)
    for y, end, rad in limbs:
        a, e = Vector((0.015, y, 0.005)), Vector(end)
        mid = a.lerp(e, 0.5) + Vector((e.x * 0.12, -0.02, e.z * 0.12))
        m.tube([sq(a), sq(mid), sq(e)], [rad, rad * 0.75, rad * 0.4], 3)
    return m


def ring(n, r, y, size, rng, start=0.0, dy=0.05):
    return [(math.cos(a) * r * k, y + rng.uniform(-dy, dy), math.sin(a) * r * k, size * rng.uniform(0.9, 1.1))
            for i in range(n) for a in [start + i / n * math.tau + rng.uniform(-0.15, 0.15)] for k in [rng.uniform(0.92, 1.06)]]


def tree(name, H, clusters, cards, size, trunk_h, trunk_r, limb_count, seed, x, weights=None):
    rng = random.Random(seed)
    cl = clusters(rng)
    full, lite = crown(rng, cl, H, cards, size, weights)
    low = sorted(cl, key=lambda c: c[1])[:limb_count]
    limbs = [(trunk_h * (0.72 + 0.28 * (i % 2)), (c[0] * 0.8, c[1], c[2] * 0.8), trunk_r * 0.6) for i, c in enumerate(low)]
    trunk(H, trunk_h, trunk_r, limbs).build(f"{name}_Trunk", x, (0.2, 0.17, 0.14))
    full.build(f"{name}_Leaves", x, (0.07, 0.13, 0.04))
    lite.build(f"{name}_Lite", x, (0.07, 0.13, 0.04))


# Live oak: a broad, lumpy dome on low forking limbs.
tree("spreading", 1.42, lambda g: ring(6, 0.6, 0.72, 0.36, g) + ring(4, 0.34, 1.02, 0.36, g, 0.6) + [(0, 1.1, 0, 0.34)],
     285, 0.395, 0.42, 0.055, 5, 3, 0)
# Red oak and elm: an upright oval.
tree("round", 2.3, lambda g: ring(5, 0.5, 0.98, 0.42, g) + ring(4, 0.42, 1.45, 0.42, g, 0.5) + [(0.03, 1.88, 0, 0.4), (0, 1.25, 0, 0.45)],
     225, 0.48, 0.72, 0.06, 4, 5, 3)
# Bald cypress and young trees: narrow and tall.
tree("columnar", 6.4, lambda g: [(math.cos(k * 2.4) * 0.22, 0.95 + k * 0.78, math.sin(k * 2.4) * 0.22, 0.86 - k * 0.075) for k in range(7)],
     170, 0.72, 0.7, 0.1, 0, 9, 6)
# Southern magnolia on the mall: dense, clothed nearly to the ground, full width most of the way up, round top.
tree("cone", 2.75, lambda g: [(math.cos(k * 2.4) * 0.3 * (1 - k / 9), 0.68 + k * 0.262, math.sin(k * 2.4) * 0.3 * (1 - k / 9), 0.64 - 0.2 * (k / 6) ** 3) for k in range(7)],
     188, 0.465, 0.4, 0.035, 0, 13, 9)

# ---------------------------------------------------------------- street furniture

GREY, DARK, CREAM, GREEN = (0.30, 0.31, 0.32), (0.03, 0.033, 0.038), (0.85, 0.82, 0.72), (0.012, 0.07, 0.042)

# Walk lamp: slim pole on a round foot, under a 1.05 m saucer that is lit from below.
m = Mesh()
m.lathe([(0.16, -0.1), (0.06, 0.14), (0.055, 4.5)], 5, GREY)
m.lathe([(0.53, 4.6), (0.53, 4.64), (0, 4.71)], 10, GREY)
m.build("WalkLamp_Pole", 12, GREY)
m = Mesh()
m.lathe([(0.055, 4.49), (0.53, 4.6)], 10)
for f in range(len(m.n)):  # the underside looks down
    m.n[f] = Vector((m.n[f].x, -abs(m.n[f].y), m.n[f].z))
m.build("WalkLamp_Head", 12, (0.9, 0.8, 0.5))

# Street lamp: a tall tapered pole with a gently rising arm toward +z.
m = Mesh()
m.lathe([(0.23, -0.1), (0.21, 0.5), (0.1, 0.52), (0.06, 6.9)], 5, DARK)
m.tube([Vector((0, 6.62, 0)), Vector((0, 6.86, 0.5)), Vector((0, 6.92, 1.0))], [0.045, 0.04, 0.035], 4, DARK)
m.box((-0.17, 6.87, 0.9), (0.17, 6.98, 1.5), DARK, "b")
m.build("StreetLamp_Pole", 14, DARK)
m = Mesh()
m.box((-0.15, 6.85, 0.95), (0.15, 6.87, 1.47), skip="t")
m.build("StreetLamp_Head", 14, (0.9, 0.8, 0.5))

# Slatted steel bench, 1.8 m, facing +z.
m = Mesh()
for z, y in ((0.2, 0.44), (0.07, 0.43), (-0.06, 0.43), (-0.19, 0.44)):
    m.box((-0.88, y - 0.02, z - 0.045), (0.88, y + 0.02, z + 0.045), skip="lr")
for y, z in ((0.58, -0.25), (0.7, -0.28), (0.82, -0.31)):
    m.box((-0.88, y - 0.045, z - 0.015), (0.88, y + 0.045, z + 0.015), skip="lr")
for x in (-0.88, 0.88):
    m.tube([Vector((x, 0, 0.24)), Vector((x, 0.62, 0.22)), Vector((x, 0.62, -0.24))], [0.028] * 3, 4)
    m.tube([Vector((x, 0, -0.24)), Vector((x, 0.42, -0.21)), Vector((x, 0.88, -0.33))], [0.028] * 3, 4, cap=True)
m.build("Bench", 16, GREEN)

# Serpentine bike rack: one bent tube, three humps, along x.
path, w = [], 0.3
for k in range(6):
    x, up = (k - 2.5) * w, k % 2 == 0
    path += [Vector((x, 0 if k == 0 else 0.28, 0)), Vector((x, 0.7, 0))] if up else [Vector((x, 0.7, 0)), Vector((x, 0 if k == 5 else 0.28, 0))]
    if k < 5:
        s = 1 if up else -1
        y0 = 0.7 if up else 0.28
        path += [Vector((x + w / 2 - 0.09, y0 + s * 0.12, 0)), Vector((x + w / 2 + 0.09, y0 + s * 0.12, 0))]
m = Mesh()
m.tube(path, [0.03] * len(path), 5)
m.build("BikeRack", 18, CREAM)

bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
print("exported", OUT)

if PREVIEW:
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 23
    for ob in list(scene.objects):  # show props larger than unit trees would allow
        if ob.type == "MESH" and ("Lamp" in ob.name):
            ob.scale = (0.3, 0.3, 0.3)
        elif ob.type == "MESH" and ob.name.split("_")[0] in ("spreading", "round", "columnar", "cone"):
            H = {"spreading": 1.42, "round": 2.3, "columnar": 6.4, "cone": 2.75}[ob.name.split("_")[0]]
            ob.scale = (1, 1, H) if H < 5 else (0.4, 0.4, H * 0.4)
            ob.hide_render = ob.name.endswith("_Lite")
    cam.location, cam.rotation_euler = (9, -30, 5), (math.radians(83), 0, 0)
    scene.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    scene.collection.objects.link(sun)
    sun.data.energy, sun.rotation_euler = 4, (math.radians(50), 0, math.radians(30))
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.55, 0.6, 1)
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 420
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)

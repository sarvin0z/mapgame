"""Makes the game's cart (public/models/uemr_cart.glb) from the detailed Blender cart.

The source has about 450,000 triangles in over 1,000 objects. The game version keeps the
visible shape in about 35,000 triangles as drawn (four wheels) and a handful of meshes:

  Body           every plain-coloured part, one material (Cart_Palette: a small colour table)
  Wheel          one wheel (rim facing +x), copied to the four hubs by the game
  SteeringWheel  turns about its local axis
  Decals         seal, lettering and banner, one texture
  Glass          windshield and lamp covers
  Headlight, Brake   lamps the game brightens
  LEDs           all light bars; u picks the bar's cell in a table the game writes every frame.
                 Its "bars" property lists each bar's position and colour.

The roof sits ROOF_DROP lower than in the source: the posts and windshield between LOW and HIGH
shorten, and everything above comes down with them. The source's lettering with the university's
name and phone number is left out; the game writes its own into the decal sheet.

  blender -b --disable-autoexec SOURCE.blend --python blender/optimize_cart.py -- OUT.glb [preview folder]
"""
import json, math, re, sys
import bpy, mathutils
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, PREVIEW = argv[0], (argv[1] if len(argv) > 1 else None)
scene = bpy.context.scene
V = mathutils.Vector
base = lambda n: re.sub(r'\.\d+$', '', n)

# ---------- What happens to each kind of part ----------
# Too small to see from outside or from the driver's seat, or hidden behind other parts.
DROP = {'SM_Barcode', 'SM_Mic slot', 'SM_Knurl', 'SM_Status', 'SM_Mode', 'SM_Clamp screw', 'SM_Sill fastener', 'SM_Rivet',
        'SM_Keychain', 'SM_Index', 'SM_Zipper', 'SM_Fresnel', 'SM_Prism', 'SM_Lens rib', 'SM_Inspection sticker', 'SM_Reinforcement',
        'SM_Medallion', 'SM_Key', 'SM_Ignition', 'SM_Raised grip', 'SM_Blade', 'SM_Terminal', 'SM_Lead', 'SM_Conduit', 'SM_Harness',
        'SM_Seat channel', 'SM_Seat bracket', 'SM_Mount', 'SM_Suspension shackle', 'SM_Service cutout', 'SM_Bumper anchor', 'SM_Standoff',
        'SM_Directional tread', 'SM_Sidewall', 'SM_Coil',  # made fresh, see tyre() and shocks()
        'SM_Hex mat'}  # a 3 mm pattern on the floor pan
# Triangles to aim for, per object, for the dense shapes.
TARGET = {'SM_Bolstered back': 480, 'SM_Pleated cushion': 480, 'SM_Cowl': 1300, 'SM_Storm flap': 220, 'SM_Welt': 28,
          'SM_Cup trim': 40, 'SM_Cup': 40, 'SM_Cable': 60, 'SM_Side reflex': 60,
          'SM_Wheel arch': 260, 'SM_Spiral lead': 320, 'SM_Barrel': 120, 'SM_seal': 900, 'SM_call': 200,
          'SM_Coachline': 80, 'SM_Steering wheel': 420, 'SM_Steering hub': 90, 'SM_Bucket': 80, 'SM_Crystal': 60, 'SM_Reflector': 90,
          'SM_Inner bezel': 130, 'SM_Light pocket': 140, 'SM_Stop': 100, 'SM_Torch': 70, 'SM_Master': 40, 'SM_Lens hood': 40, 'SM_Instrument': 60,
          'SM_Clip': 40, 'SM_Lens': 40, 'SM_Bow end': 40, 'SM_Stud': 24, 'SM_Keeper': 40, 'SM_Projector': 12, 'SM_Selector': 40, 'SM_Fork': 12, 'SM_Arm rail': 100, 'SM_Arm web': 72, 'SM_Binding': 64, 'SM_Seal': 56, 'SM_Rolled side curtain': 240}
STEERING = {'SM_Steering wheel', 'SM_Steering hub', 'SM_Spoke', 'TXT_E-Z-GO'}
KEEP_SMALL = {'SM_Diode', 'SM_Keycap', 'SM_Projector', 'SM_Selector', 'TXT_WHELEN', 'SM_Wheel hardware', 'SM_Fork', 'SM_Stud'}


def simplify(o):
    """Cheaper settings on the live object, before it is turned into a plain mesh."""
    d = o.dimensions
    if o.type == 'CURVE':
        c = o.data
        thick = c.bevel_depth
        c.bevel_resolution = 1 if thick > 0.012 else 0
        for s in c.splines: s.resolution_u = min(s.resolution_u, 5)
        c.resolution_u = min(c.resolution_u, 5)
        c.render_resolution_u = 0
    for m in list(o.modifiers):
        if m.type == 'BEVEL':
            if sorted(d)[1] > 0.05 and max(d) > 0.12: m.segments = 1
            else: o.modifiers.remove(m)


def tri_count(me):
    me.calc_loop_triangles()
    return len(me.loop_triangles)


# ---------- Gather ----------
sources = [o for o in scene.objects if o.type in ('MESH', 'CURVE', 'FONT') and o.name != 'Studio floor' and not o.hide_render]
bezels = sorted((o for o in sources if base(o.name) == 'SM_Bezel'), key=lambda o: o.name)
ROOF_DROP, LOW, HIGH = 0.18, 1.05, 1.55


def lowered(z): return z - ROOF_DROP * min(1.0, max(0.0, (z - LOW) / (HIGH - LOW)))


bars = [{'at': sum((o.matrix_world @ V(c) for c in o.bound_box), V()) / 8, 'color': None} for o in bezels]
for bar in bars: bar['at'].z = lowered(bar['at'].z)
hub = bpy.data.objects['HUB.003']
picked = []
for o in sources:
    b = base(o.name)
    small = max(o.dimensions) < 0.022 and b not in KEEP_SMALL
    if b == 'SM_Bead' and o.data.materials and o.data.materials[0].name == 'MAT_Radial rubber': continue
    if o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'MAT_utd': continue
    if b in DROP or small or (o.type == 'FONT' and b not in ('TXT_WHELEN',)): continue
    if o.parent and o.parent.name.startswith('HUB') and o.parent != hub: continue
    if o.data.users > 1: o.data = o.data.copy()
    simplify(o)
    picked.append(o)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()

parts = {k: [] for k in ('Body', 'Wheel', 'SteeringWheel', 'Decals', 'Glass', 'Headlight', 'Brake', 'LEDs')}
tally = {}
for o in picked:
    b = base(o.name)
    ev = o.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
    me.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: me.flip_normals()
    # Only what reaches up to the roof or its posts: the seat backs stay as they are.
    if max((v.co.z for v in me.vertices), default=0) > 1.45:
        for v in me.vertices: v.co.z = lowered(v.co.z)
    mat = me.materials[0].name if me.materials else 'MAT_Powder coat'
    n = bpy.data.objects.new('part', me)
    scene.collection.objects.link(n)
    n['src'], n['mat'] = b, mat
    count = tri_count(me)
    want = TARGET.get(b)
    if want is None and b == 'SM_Wheel hardware': want = max(16, min(count, 96 if max(o.dimensions) > 0.1 else 12))
    if want is None and b == 'SM_Bead': want = 64
    if want is None and o.type == 'CURVE': want = 160
    if want is None: want = 110
    if count > want * 1.15:
        # Seams between unwelded faces stop the decimation short.
        w = n.modifiers.new('w', 'WELD'); w.merge_threshold = 0.0004
        m = n.modifiers.new('d', 'DECIMATE'); m.ratio = want / count; m.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(n.evaluated_get(dg), depsgraph=dg)
        n.modifiers.clear(); n.data = me2
    if mat.startswith('MAT_') and mat[4:] in ('aed', 'call', 'seal', 'utd', 'visor'): group = 'Decals'
    elif mat == 'MAT_Folding acrylic': group = 'Glass'
    elif b == 'SM_Diode': group = 'LEDs'
    elif b in ('SM_Projector', 'SM_Optic') or (b == 'SM_Reflector' and mat == 'MAT_Machined'): group = 'Headlight'
    elif b in ('SM_Stop', 'SM_Master') and mat == 'MAT_Tail lens': group = 'Brake'
    elif o.parent == hub: group = 'Wheel'
    elif b in STEERING: group = 'SteeringWheel'
    else: group = 'Body'
    if group == 'LEDs':
        at = sum((n.data.vertices[i].co for i in range(len(n.data.vertices))), V()) / len(n.data.vertices)
        i = min(range(len(bars)), key=lambda k: (bars[k]['at'] - at).length)
        n['bar'] = i
        bars[i]['color'] = mat.replace('MAT_', '').replace(' strobe', '').lower()
    parts[group].append(n)
    t = tally.setdefault((group, b), [0, 0]); t[0] += 1; t[1] += tri_count(n.data)


def tyre():
    """A turned tyre with two tread grooves: the source's 7,200 triangles as about 900."""
    half = [(0.163, 0.088), (0.19, 0.103), (0.215, 0.106), (0.24, 0.096), (0.2525, 0.074), (0.255, 0.04), (0.247, 0.032), (0.255, 0.024)]
    ring = [(r, x) for r, x in half] + [(r, -x) for r, x in reversed(half[:-1])]
    ring.insert(len(half), (0.255, -0.024))
    N, at = 22, hub.matrix_world.translation
    vs = [(at.x + x, at.y + r * math.cos(2 * math.pi * i / N), at.z + r * math.sin(2 * math.pi * i / N)) for i in range(N) for r, x in ring]
    k = len(ring)
    fs = [(i * k + j, i * k + j + 1, (i + 1) % N * k + j + 1, (i + 1) % N * k + j) for i in range(N) for j in range(k - 1)]
    me = bpy.data.meshes.new('tyre'); me.from_pydata(vs, [], fs); me.update()
    f = max(me.polygons, key=lambda p: (p.center - at).cross(V((1, 0, 0))).length)
    out = f.center - at; out.x = 0
    if f.normal.dot(out) < 0: me.flip_normals()
    n = bpy.data.objects.new('part', me); scene.collection.objects.link(n)
    n['src'], n['mat'] = 'tyre', 'MAT_Radial rubber'
    parts['Wheel'].append(n); tally['Wheel', 'tyre'] = [1, tri_count(me)]


def shocks():
    """The four coil springs as plain cylinders: they sit in the dark behind the wheels."""
    for o in [o for o in sources if base(o.name) == 'SM_Coil']:
        box = [o.matrix_world @ V(c) for c in o.bound_box]
        lo, hi = V(min(p[i] for p in box) for i in range(3)), V(max(p[i] for p in box) for i in range(3))
        c, rad = (lo + hi) / 2, (hi.x - lo.x) / 2 * 0.85
        ring = [(c.x + rad * math.cos(math.pi * i / 4), c.y + rad * math.sin(math.pi * i / 4)) for i in range(8)]
        me = bpy.data.meshes.new('shock')
        me.from_pydata([(x, y, lo.z) for x, y in ring] + [(x, y, hi.z) for x, y in ring], [], [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)])
        n = bpy.data.objects.new('part', me); scene.collection.objects.link(n)
        n['src'], n['mat'] = 'shock', 'MAT_Powder coat'
        parts['Body'].append(n)


tyre()
shocks()

# ---------- Colour table ----------
def principled(m): return next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
# The floor is matt: at a low sun the source's shine turned it the colour of the sky.
floor = bpy.data.materials['MAT_Radial rubber'].copy(); floor.name = 'MAT_Floor'
principled(floor).inputs['Roughness'].default_value = 0.95; principled(floor).inputs['Specular IOR Level'].default_value = 0
for n in parts['Body']:
    if n['src'] == 'SM_Pan': n['mat'] = 'MAT_Floor'
# The banner reads from the front.
for n in parts['Decals']:
    if n['src'] == 'SM_visor' and n.data.polygons[0].normal.y > 0: n.data.flip_normals()
names = sorted({n['mat'] for g in ('Body', 'Wheel', 'SteeringWheel') for n in parts[g]})
GRID, CELL = 8, 4
colour = np.zeros((GRID * CELL, GRID * CELL, 4), np.float32); colour[..., 3] = 1
orm = colour.copy()
srgb = lambda v: 12.92 * v if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
cell_uv = {}
for i, nm in enumerate(names):
    p = principled(bpy.data.materials[nm]).inputs
    x, y = i % GRID, i // GRID
    s = np.s_[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL]
    colour[s] = [*(srgb(c) for c in p['Base Color'].default_value[:3]), 1]
    orm[s] = [1, p['Roughness'].default_value, p['Metallic'].default_value, 1]
    cell_uv[nm] = ((x + 0.5) / GRID, (y + 0.5) / GRID)


def image(name, px, data=False):
    im = bpy.data.images.new(name, px.shape[1], px.shape[0], alpha=True)
    if data: im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(px.astype(np.float32).ravel()); im.update(); im.pack()
    return im


def material(name, img=None, orm_img=None, color=(1, 1, 1, 1), rough=0.3, metal=0.0, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, p = m.node_tree, principled(m)
    p.inputs['Base Color'].default_value = color; p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
        else: t.interpolation = 'Closest'
    if orm_img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = orm_img; t.interpolation = 'Closest'
        s = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], s.inputs['Color'])
        nt.links.new(s.outputs['Green'], p.inputs['Roughness']); nt.links.new(s.outputs['Blue'], p.inputs['Metallic'])
    m.use_backface_culling = True
    return m


# ---------- Decal sheet ----------
ATLAS = 1024
place = {}
sheet = np.zeros((ATLAS, ATLAS, 4), np.float32); sheet[..., :3] = 1
imgs = {}
for k in ('seal', 'call', 'aed', 'visor'):
    im = next(x.image for x in bpy.data.materials['MAT_' + k].node_tree.nodes if x.type == 'TEX_IMAGE')
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    imgs[k] = a.reshape(im.size[1], im.size[0], 4); print('DECAL', k, tuple(im.size))
# Boxes in the sheet (x, y, w, h), with the pictures' own proportions kept inside them.
BOX = {'seal': (4, 4, 600, 600), 'aed': (612, 4, 408, 408), 'visor': (4, 612, 1016, 200), 'call': (4, 820, 1016, 200)}
for k, (bx, by, bw, bh) in BOX.items():
    a = imgs[k]; h, w = a.shape[:2]
    f = min(bw / w, bh / h); tw, th = max(1, int(w * f)), max(1, int(h * f))
    # Area average (the originals are larger), colours weighted by alpha so edges stay clean.
    pre = a.copy(); pre[..., :3] *= pre[..., 3:]
    c = np.pad(pre.cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0)))
    ys = np.linspace(0, h, th + 1).astype(int); xs = np.linspace(0, w, tw + 1).astype(int)
    y0, y1, x0, x1 = ys[:-1], np.maximum(ys[1:], ys[:-1] + 1).clip(max=h), xs[:-1], np.maximum(xs[1:], xs[:-1] + 1).clip(max=w)
    if th > h or tw > w: r = pre[np.minimum(ys[:-1], h - 1)][:, np.minimum(xs[:-1], w - 1)]
    else: r = (c[y1][:, x1] - c[y0][:, x1] - c[y1][:, x0] + c[y0][:, x0]) / ((y1 - y0)[:, None, None] * (x1 - x0)[None, :, None])
    al = r[..., 3:]; r = np.concatenate([np.where(al > 1e-3, r[..., :3] / np.maximum(al, 1e-3), 1), al], 2)
    if k == 'aed': sheet[by:by + th, bx:bx + tw] = r  # the rest is drawn by the game
    else: sheet[by:by + th, bx:bx + tw, 3] = 0
    place[k] = (bx / ATLAS, by / ATLAS, tw / ATLAS, th / ATLAS)
    print('PLACE', k, 'canvas x y w h', bx, ATLAS - by - th, tw, th)

pal = material('Cart_Palette', image('cart_colours', colour), image('cart_surface', orm, True))
mats = {'Body': pal, 'Wheel': pal, 'SteeringWheel': pal, 'Decals': material('Cart_Decals', image('cart_decals', sheet), alpha=True, rough=0.29),
        'Glass': material('Glass', color=(0.136, 0.235, 0.311, 1), rough=0.05, metal=0.0), 'Headlight': material('Headlight', color=(0.5, 0.52, 0.55, 1), rough=0.2, metal=0.2),
        'Brake': material('Brake', color=(0.523, 0.0, 0.006, 1), rough=0.19), 'LEDs': material('LEDs', color=(1, 1, 1, 1), rough=0.2)}

# ---------- Join ----------
def finish(group, origin=None):
    objs = parts[group]
    for n in objs:
        me = n.data
        old = me.uv_layers.active
        src = np.empty(len(me.loops) * 2, np.float32)
        if group == 'Decals': old.data.foreach_get('uv', src)
        uv = src.reshape(-1, 2)
        if group == 'Decals':
            x, y, w, h = place[n['mat'][4:]]; uv = uv.clip(0, 1) * [w, h] + [x, y]
        elif group == 'LEDs': uv[:] = [(n['bar'] + 0.5) / 32, 0.5]
        elif group in ('Body', 'Wheel', 'SteeringWheel'): uv[:] = cell_uv[n['mat']]
        else: uv[:] = 0.5
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel())
        me.materials.clear(); me.materials.append(mats[group])
        for a in list(me.color_attributes): me.color_attributes.remove(a)
        me.shade_smooth()
        if group in ('Decals', 'Glass') and not n['src'] in ('SM_seal', 'SM_call', 'SM_Crystal'): continue
        me.set_sharp_from_angle(angle=math.radians(80 if n['src'] in ('tyre', 'shock') else 50))
    bpy.ops.object.select_all(action='DESELECT')
    for n in objs: n.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = objs[0]; o.name = o.data.name = group
    o.data.validate()
    # Large faces keep their flat shading and the bevels round off between them.
    w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
    bpy.ops.object.modifier_apply(modifier='n')
    for k in ('src', 'mat', 'bar'):
        if k in o: del o[k]
    if origin is not None:
        o.data.transform(origin.inverted()); o.matrix_world = origin
    return o


wheel_ring = next(n for n in parts['SteeringWheel'] if n['src'] == 'SM_Steering wheel')
pts = np.array([v.co for v in wheel_ring.data.vertices]); c = (pts.min(0) + pts.max(0)) / 2
axis = V(np.linalg.svd(pts - pts.mean(0))[2][2]); axis = axis if axis.z > 0 else -axis
print('STEER centre', c, 'axis', axis)
# The game turns it about the node's up axis; pointing that down the column makes a left turn anticlockwise to the driver.
steer = mathutils.Matrix.Translation(V(c)) @ (-axis).to_track_quat('Z', 'X').to_matrix().to_4x4()
out = [finish(g, steer if g == 'SteeringWheel' else mathutils.Matrix.Translation(hub.matrix_world.translation) if g == 'Wheel' else None) for g in parts]
led = bpy.data.objects['LEDs']
led['bars'] = json.dumps([{'at': [round(b['at'].x, 3), round(b['at'].z, 3), round(-b['at'].y, 3)], 'color': b['color']} for b in bars])

total = 0
for g, o in zip(parts, out):
    t = tri_count(o.data); total += t * (4 if g == 'Wheel' else 1); print('MESH', g, t)
print('TOTAL as drawn', total)
for k, v in sorted(tally.items(), key=lambda x: -x[1][1])[:45]: print('  ', *k, v)
print('BARS', led['bars'])

bpy.ops.object.select_all(action='DESELECT')
for o in out: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_yup=True, export_animations=False,
                          export_image_format='WEBP', export_image_quality=88, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                          export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12)

if PREVIEW:
    # The same views of the source (rendered first, from a fresh copy) and of the result.
    for o in sources: o.hide_render = True
    for i in (1, 2, 3):
        w = bpy.data.objects.new('w', bpy.data.objects['Wheel'].data); scene.collection.objects.link(w)
        h = [bpy.data.objects[x] for x in ('HUB', 'HUB.001', 'HUB.002')][i - 1].matrix_world.translation
        w.location = h
        if h.x < 0: w.rotation_euler.z = math.pi
    principled(mats['Glass']).inputs['Alpha'].default_value = 0.08
    import importlib.util
    spec = importlib.util.spec_from_file_location('views', PREVIEW + '/views.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.render(PREVIEW + '/lite')

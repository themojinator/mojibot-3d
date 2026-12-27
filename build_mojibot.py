# Builds Mojibot in 3D from the measurements in themojinator-mojibot.svg.
# Run: Blender -b --factory-startup -P build_mojibot.py -- <output folder>
# 1 SVG unit = 0.02 m. Origin: bottom-centre of the head. Mojibot faces -Y.
import math
import os
import sys

import bpy
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
K = 0.02

# ---- knobs to play with -------------------------------------------------
HEAD_HALF_DEPTH = 29     # SVG units, front to centre
HEAD_PUFF = 3.0          # 2 = balloon, 5 = flat-faced box
NUB_HALF_DEPTH = 11
FEATURE_RAISE = 1.7      # how far eye / wink / smile stand off the face

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = bpy.data.collections.new("Mojibot")
stage = bpy.data.collections.new("Stage")
scene.collection.children.link(col)
scene.collection.children.link(stage)


def P(x, y):
    """SVG point -> (x, z) in SVG-sized units, origin bottom-centre of head."""
    return (x - 60.0, 104.0 - y)


def material(name, rgb, rough, coat=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, 1)
    return m


YELLOW = material("Moji Yellow", (1.0, 0.584, 0.045), 0.38, 0.25)
INK = material("Ink", (0.0080, 0.0065, 0.0123), 0.28, 0.3)
BLUE = material("Signal Blue", (0.033, 0.091, 1.0), 0.22, 0.4, 0.25)


def empty(name, loc, parent=None, size=0.2):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = [c * K for c in loc]
    e.parent = parent
    col.objects.link(e)
    return e


def mesh_obj(name, verts, faces, m, parent, origin=(0, 0, 0)):
    """verts are in bot space; origin sets the pivot; parents sit at PIVOTS."""
    me = bpy.data.meshes.new(name)
    o = Vector(origin)
    me.from_pydata([(Vector(v) - o) * K for v in verts], [], faces)
    me.validate()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    base = Vector(parent["pivot"]) if parent and "pivot" in parent else Vector()
    ob.location = (o - base) * K
    col.objects.link(ob)
    return ob


def rrect(w, h, r, n_corner=14, n_side=10):
    pts = []
    corners = [(w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)]
    for i, (cx, cz, a0) in enumerate(corners):
        for j in range(n_corner + 1):
            a = math.radians(a0 + 90 * j / n_corner)
            pts.append((cx + r*math.cos(a), cz + r*math.sin(a)))
        nx, nz, na = corners[(i + 1) % 4]
        a = math.radians(na)
        end = (nx + r*math.cos(a), nz + r*math.sin(a))
        s = pts[-1]
        if math.dist(s, end) > 1e-6:
            pts += [(s[0]+(end[0]-s[0])*t/n_side, s[1]+(end[1]-s[1])*t/n_side) for t in range(1, n_side)]
    # drop coincident neighbours (pill shapes have zero-length sides)
    return [p for i, p in enumerate(pts) if math.dist(p, pts[i-1]) > 1e-6]


def pillow(outline, cx, cz, half_depth, puff, rings=22):
    """Closed puffy solid whose front silhouette is exactly `outline`."""
    n = len(outline)
    verts, faces, loops = [], [], []
    for i in range(1, 2 * rings):
        th = math.pi * i / (2 * rings)
        u = math.sin(th) ** (2 / puff)
        c = math.cos(th)
        y = -math.copysign(abs(c) ** (2 / puff), c) * half_depth
        loops.append(len(verts))
        verts += [(cx + x*u, y, cz + z*u) for x, z in outline]
    front, back = len(verts), len(verts) + 1
    verts += [(cx, -half_depth, cz), (cx, half_depth, cz)]
    for a, b in zip(loops, loops[1:]):
        faces += [(a+j, a+(j+1) % n, b+(j+1) % n, b+j) for j in range(n)]
    faces += [(front, loops[0]+(j+1) % n, loops[0]+j) for j in range(n)]
    faces += [(back, loops[-1]+j, loops[-1]+(j+1) % n) for j in range(n)]
    return verts, faces


HEAD = rrect(80, 68, 26)
HC = P(60, 70)


def head_y(x, z):
    """Front surface of the head at (x, z), by solving for the ring it sits on."""
    dx, dz = x - HC[0], z - HC[1]
    d = math.hypot(dx, dz)
    if d < 1e-6:
        return -HEAD_HALF_DEPTH
    ang = math.atan2(dz, dx)
    ux, uz = math.cos(ang), math.sin(ang)
    lo, hi = 0.0, 80.0
    for _ in range(40):
        t = (lo + hi) / 2
        qx, qz = max(abs(t*ux) - 14, 0), max(abs(t*uz) - 8, 0)
        inside = math.hypot(qx, qz) <= 26
        lo, hi = (t, hi) if inside else (lo, t)
    u = min(d / lo, 1)
    return -HEAD_HALF_DEPTH * (1 - u ** HEAD_PUFF) ** (1 / HEAD_PUFF)


def stroke(pts, r, depth, sides=20, cap=7):
    """Round-capped tube along (x, z) points, centred on y = 0."""
    n = len(pts)
    rings = []
    tang = []
    for i in range(n):
        a, b = pts[max(i-1, 0)], pts[min(i+1, n-1)]
        L = math.dist(a, b)
        tang.append(((b[0]-a[0])/L, (b[1]-a[1])/L))
    for j in range(1, cap):
        a = math.pi/2 * j / cap
        rings.append((pts[0], tang[0], math.sin(a), -math.cos(a)*r))
    rings += [(pts[i], tang[i], 1.0, 0.0) for i in range(n)]
    for j in range(cap-1, 0, -1):
        a = math.pi/2 * j / cap
        rings.append((pts[-1], tang[-1], math.sin(a), math.cos(a)*r))
    verts, faces = [], []
    for (x, z), (tx, tz), s, shift in rings:
        for k in range(sides):
            a = 2*math.pi*k/sides
            o = r*s*math.cos(a)
            verts.append((x + tx*shift - tz*o, depth*s*math.sin(a), z + tz*shift + tx*o))
    for i in range(len(rings)-1):
        A, B = i*sides, (i+1)*sides
        faces += [(A+k, A+(k+1) % sides, B+(k+1) % sides, B+k) for k in range(sides)]
    for p, t, base, sg in ((pts[0], tang[0], 0, -1), (pts[-1], tang[-1], (len(rings)-1)*sides, 1)):
        c = len(verts)
        verts.append((p[0] + sg*t[0]*r, 0, p[1] + sg*t[1]*r))
        faces += [(c, base+k, base+(k+1) % sides) for k in range(sides)]
    return verts, faces


def quad(p0, p1, p2, n=28):
    out = []
    for i in range(n+1):
        t = i/n
        out.append(P(*[(1-t)**2*a + 2*t*(1-t)*b + t*t*c for a, b, c in zip(p0, p1, p2)]))
    return out


def on_face(verts):
    return [(x, y + head_y(x, z), z) for x, y, z in verts]


def pivot(name, svg_xy, parent, y=0):
    x, z = P(*svg_xy)
    base = Vector(parent["pivot"])
    e = empty(name, Vector((x, y, z)) - base, parent, 0.12)
    e["pivot"] = (x, y, z)
    return e


# ---- Mojibot -------------------------------------------------------------
root = empty("Mojibot", (0, 0, 0), size=0.5)
root["pivot"] = (0.0, 0.0, 0.0)

mesh_obj("Head", *pillow(HEAD, *HC, HEAD_HALF_DEPTH, HEAD_PUFF, 28), YELLOW, root)

for name, x in (("Nub.R", 17), ("Nub.L", 103)):      # his right / his left
    c = P(x, 69)
    inner = 22 if x < 60 else 98
    pv = pivot(name + " pivot", (inner, 69), root)
    mesh_obj(name, *pillow(rrect(10, 26, 5), *c, NUB_HALF_DEPTH, 2.5, 16), INK, pv, pv["pivot"])

ant = pivot("Antenna pivot", (60, 38), root)
stem = [P(59 + 5*t, 40 - 20*t) for t in [i/12 for i in range(13)]]
mesh_obj("Antenna stem", *stroke(stem, 3.5, 3.5), INK, ant, ant["pivot"])
bx, bz = P(65.5, 14)
circle = [(8*math.cos(2*math.pi*i/48), 8*math.sin(2*math.pi*i/48)) for i in range(48)]
mesh_obj("Antenna tip", *pillow(circle, bx, bz, 8, 2.0, 16), BLUE, ant, (bx, 0, bz))


def feature(name, geo, centre):
    x, z = P(*centre)
    v, f = geo
    return mesh_obj(name, on_face(v), f, INK, root, (x, head_y(x, z), z))


feature("Eye", pillow(rrect(11, 17, 5.499), *P(43.5, 63.5), FEATURE_RAISE, 2.4, 14), (43.5, 63.5))
feature("Wink", stroke(quad((69, 66), (76.5, 57), (84, 66)), 3.25, FEATURE_RAISE), (76.5, 62))
feature("Smile", stroke(quad((43, 82), (60, 95), (77, 82)), 3.25, FEATURE_RAISE), (60, 86))

# ---- stage ---------------------------------------------------------------
def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, loc, target, lens=85, ortho=None):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    if ortho:
        c.type, c.ortho_scale = "ORTHO", ortho
    ob = bpy.data.objects.new(name, c)
    ob.location = loc
    look_at(ob, target)
    stage.objects.link(ob)
    return ob


def area(name, loc, size, power, rgb=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA")
    l.size, l.energy, l.color = size, power, rgb
    ob = bpy.data.objects.new(name, l)
    ob.location = loc
    look_at(ob, (0, 0, 0.8))
    stage.objects.link(ob)


area("Key", (-3.2, -4.2, 4.6), 2.5, 190, (1, 0.97, 0.92))
area("Fill", (4.2, -3.6, 2.2), 3.5, 70, (0.92, 0.95, 1))
area("Rim", (2.0, 4.0, 4.0), 2.0, 170)

me = bpy.data.meshes.new("Floor")
prof = [(-14, 0), (3, 0)] + [(3 + 3*math.sin(a), 3 - 3*math.cos(a)) for a in
                             [math.pi/2*i/16 for i in range(1, 17)]] + [(6, 14)]
v = [(x, y, z) for y, z in prof for x in (-20, 20)]
me.from_pydata(v, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(prof)-1)])
me.polygons.foreach_set("use_smooth", [True]*len(me.polygons))
me.materials.append(material("Paper", (0.86, 0.86, 0.88), 0.7))
floor = bpy.data.objects.new("Floor", me)
stage.objects.link(floor)

front = camera("Cam Front (matches SVG)", (0, -10, 44*K), (0, 0, 44*K), ortho=120*K)
beauty = camera("Cam Three-quarter", (3.1, -6.6, 2.0), (0.02, 0, 0.84), 88)
side = camera("Cam Side", (10, 0, 44*K), (0, 0, 44*K), ortho=120*K)
back = camera("Cam Back", (-4.0, 6.4, 2.4), (0.02, 0, 0.84), 88)

ref_png = os.path.join(OUT, "mojibot_reference.png")
if os.path.exists(ref_png):
    img = bpy.data.images.load(ref_png)
    img.pack()
    ref = bpy.data.objects.new("2D reference", None)
    ref.empty_display_type, ref.data = "IMAGE", img
    ref.empty_display_size = 120*K
    ref.location = (-2.6, 0, 44*K)
    ref.rotation_euler = (math.pi/2, 0, 0)
    stage.objects.link(ref)

w = bpy.data.worlds.new("World")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 1, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
scene.world = w
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 64
scene.eevee.use_raytracing = True
scene.view_settings.view_transform = "Standard"     # keeps the brand hexes true
scene.render.resolution_x = scene.render.resolution_y = 1000

os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
for cam, fn in ((front, "front"), (side, "side"), (beauty, "three_quarter"), (back, "back")):
    scene.camera = cam
    floor.hide_render = cam in (front, side, back)
    scene.render.filepath = os.path.join(OUT, "renders", fn + ".png")
    bpy.ops.render.render(write_still=True)
floor.hide_render = False
scene.camera = beauty
scene.render.filepath = "//renders/"

for ob in bpy.data.objects:
    ob.select_set(False)
bpy.context.view_layer.objects.active = root

# open on the 3/4 camera with real materials showing
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active
            sp.shading.type = "MATERIAL"
            sp.region_3d.view_perspective = "CAMERA"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mojibot.blend"))
print("BUILT", len(col.objects), "objects")

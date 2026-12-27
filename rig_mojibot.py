# Rigs mojibot.blend -> mojibot_rigged.blend
# Run: Blender -b --factory-startup mojibot.blend -P rig_mojibot.py -- <folder>
import ast, math, os, sys
import bpy, bmesh
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])

# reuse the shape functions and knobs from the build script (without running it)
keep = {"K", "HEAD_HALF_DEPTH", "HEAD_PUFF", "NUB_HALF_DEPTH", "FEATURE_RAISE", "HEAD", "HC"}
tree = ast.parse(open(os.path.join(OUT, "build_mojibot.py")).read())
tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) or
             (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in keep)]
col = bpy.data.collections["Mojibot"]
exec(compile(tree, "build_mojibot.py", "exec"))
INK = bpy.data.materials["Ink"]
scene = bpy.context.scene
vl = bpy.context.view_layer
D = bpy.data.objects

# ---- 1. flatten the old pivots: meshes go straight into bot space ---------
vl.update()
meshes = [o for o in col.objects if o.type == "MESH"]
world = {o: o.matrix_world.copy() for o in meshes}
for o in meshes:
    o.parent = None
    o.data.transform(world[o])
    o.matrix_world.identity()
for o in [o for o in col.objects if o.type == "EMPTY"]:
    D.remove(o)

# ---- 2. face shapes --------------------------------------------------------
def sgnpow(v, p):
    return math.copysign(abs(v) ** p, v)

N, SIDES, CAP = 29, 20, 7
def eye_open(cx, cz):
    """Tall pill, laid out ring for ring like stroke() so it can morph to an arc."""
    rows = [(-5.5, 3*math.sin(math.pi/2*j/CAP), 0) for j in range(1, CAP)]
    for i in range(N):
        x = 5.5 * math.sin(math.pi/2 * (-1 + 2*i/(N-1)))
        rows.append((x, 3 + math.sqrt(max(5.5**2 - x*x, 0)), max(1-abs(x/5.5)**2.4, 0)**(1/2.4)))
    rows += [(5.5, 3*math.sin(math.pi/2*j/CAP), 0) for j in range(CAP-1, 0, -1)]
    v = []
    for x, h, d in rows:
        for k in range(SIDES):
            a = 2*math.pi*k/SIDES
            v.append((cx+x, FEATURE_RAISE*d*sgnpow(math.sin(a), 2/2.4), cz + h*sgnpow(math.cos(a), 2/2.4)))
    return v + [(cx-5.5, 0, cz), (cx+5.5, 0, cz)]

def eye_arc(X):          # X = SVG x of the arc's middle
    return stroke(quad((X-7.5, 66), (X, 57), (X+7.5, 66)), 3.25, FEATURE_RAISE)

def rebuild(name, basis, faces):
    old = D[name]
    D.remove(old)
    return mesh_obj(name, on_face(basis), faces, INK, None)

def key(ob, name, raw):
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis")
    sk = ob.shape_key_add(name=name, from_mix=False)
    for i, c in enumerate(on_face(raw)):
        sk.data[i].co = Vector(c) * K
    sk.slider_min, sk.slider_max = 0, 1

def shift(raw, dx, dz):
    return [(x+dx, y, z+dz) for x, y, z in raw]

LOOK = 6.0
arcR, faces = eye_arc(43.5)
arcL, _ = eye_arc(76.5)
openR, openL = eye_open(*P(43.5, 63.5)), eye_open(*P(76.5, 63.5))
eyeR = rebuild("Eye", openR, faces);  eyeR.name = "Eye.R"
eyeL = rebuild("Wink", arcL, faces);  eyeL.name = "Eye.L"
key(eyeR, "Closed", arcR)
key(eyeL, "Open", openL)
for ob, raw in ((eyeR, openR), (eyeL, arcL)):
    for n, dx, dz in (("Look +X", LOOK, 0), ("Look -X", -LOOK, 0), ("Look Up", 0, LOOK), ("Look Down", 0, -LOOK)):
        key(ob, n, shift(raw, dx, dz))

smile_raw, sf = stroke(quad((43, 82), (60, 95), (77, 82)), 3.25, FEATURE_RAISE)
mouth = rebuild("Smile", smile_raw, sf); mouth.name = "Mouth"
key(mouth, "Flat", stroke(quad((47, 86), (60, 86), (73, 86)), 3.25, FEATURE_RAISE)[0])
key(mouth, "Sad", stroke(quad((46, 91), (60, 80), (74, 91)), 3.25, FEATURE_RAISE)[0])
opened = []
for i, (x, y, z) in enumerate(smile_raw):
    ring, k = divmod(i, SIDES)
    t = max(-1, min(1, (ring - (CAP-1)) / (N-1) * 2 - 1))
    if i >= len(smile_raw)-2: t, k = 1, 5
    lower = (1 - math.cos(2*math.pi*k/SIDES)) / 2
    opened.append((x, y, z - 9.0*(1-t*t)*lower + 3.0*(1-t*t)*(1-lower)))
key(mouth, "Open", opened)

# ---- 3. armature -----------------------------------------------------------
arm = bpy.data.armatures.new("Mojibot Rig")
rig = D.new("Mojibot Rig", arm)
col.objects.link(rig)
rig.show_in_front = True
vl.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")

def bone(name, head, tail, parent=None, deform=False, inherit="FULL"):
    b = arm.edit_bones.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    b.align_roll((0, 0, 1) if name == "root" else (0, -1, 0))   # local Z faces the viewer
    b.use_deform, b.inherit_scale = deform, inherit
    if parent: b.parent = arm.edit_bones[parent]
    return b

def S(x, y, d=0):
    px, pz = P(x, y)
    return Vector((px*K, d*K, pz*K))

bone("root", (0, 0, 0), (0, .3, 0))
bone("body", (0, 0, 0), (0, 0, .5), "root", True)
bone("nub.R", S(22, 69), S(12, 69), "body", True, "NONE")
bone("nub.L", S(98, 69), S(108, 69), "body", True, "NONE")
A0, A1 = S(60, 38), S(65.5, 14)
bone("antenna", A0, A1, "body", inherit="NONE")
for i in range(3):
    b = bone(f"antenna_bend.{i+1}", A0.lerp(A1, i/3), A0.lerp(A1, (i+1)/3),
             f"antenna_bend.{i}" if i else "body", True, "FULL" if i else "NONE")
    b.use_connect = i > 0
LOOKPOS = S(60, 64, -33)
bone("eyes_look", LOOKPOS, LOOKPOS + Vector((0, 0, .2)), "body")

# slider board: name, label, handle's resting place on the track (0 left, 1 right)
SL, SLIDERS = 0.5, [("wink", "WINK", 1), ("blink", "BLINK", 0), ("smile", "SMILE", 1),
                    ("talk", "TALK", 0), ("wobble", "WOBBLE", 0)]
BX = 1.35
for i, (n, label, r) in enumerate(SLIDERS):
    z = 1.42 - i*0.26
    bone("track_"+n, (BX, 0, z), (BX, 0, z+.1), "root")
    bone(n, (BX+SL*r, 0, z), (BX+SL*r, 0, z+.1), "root")
bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones
for b in pb: b.rotation_mode = "XYZ"

# ---- 4. control shapes -----------------------------------------------------
wcol = bpy.data.collections.new("Rig widgets")
scene.collection.children.link(wcol)
def widget(name, verts, edges):
    me = bpy.data.meshes.new("WGT_"+name)
    me.from_pydata(verts, edges, [])
    ob = D.new("WGT_"+name, me)
    wcol.objects.link(ob)
    return ob
def ring(name, r, axis, n=48, sx=1):
    pts = [(r*sx*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]
    v = [(a, 0, b) if axis == "Y" else (a, b, 0) for a, b in pts]
    return widget(name, v, [(i, (i+1) % n) for i in range(n)])
def label_mesh(name, text):
    cu = bpy.data.curves.new("tmp", "FONT")
    cu.body, cu.size, cu.resolution_u, cu.align_x = text, .1, 2, "LEFT"
    o = D.new("tmp", cu); scene.collection.objects.link(o); vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new(); bm.from_mesh(me)
    edges_keep = [e for e in bm.edges if len(e.link_faces) < 2]
    idx = {v: i for i, v in enumerate(bm.verts)}
    v = [(p.co.x, p.co.y + .06, 0) for p in bm.verts]
    e = [(idx[a.verts[0]], idx[a.verts[1]]) for a in edges_keep]
    bm.free(); D.remove(o)
    base = len(v)
    v += [(0, 0, 0), (SL, 0, 0), (0, -.03, 0), (0, .03, 0), (SL, -.03, 0), (SL, .03, 0)]
    e += [(base, base+1), (base+2, base+3), (base+4, base+5)]
    return widget(name, v, e)
def dress(b, w, palette, shift=(0, 0, 0)):
    p = pb[b]
    p.custom_shape, p.use_custom_shape_bone_size = w, False
    p.custom_shape_translation = shift
    p.custom_shape_wire_width = 1.0 if b.startswith("track") else 3.0
    for c in (arm.bones[b].color, p.color):
        c.palette = "CUSTOM"
        c.custom.normal, c.custom.select, c.custom.active = palette, (1, 1, 1), (1, 1, 1)

dress("root", ring("root", 1.3, "Z"), (.45, .45, .5))
dress("body", ring("body", 1.12, "Y", sx=1), (.1, .35, 1), (0, .12, 0))
nub_w = ring("nub", .32, "Y")
for n in ("nub.L", "nub.R"): dress(n, nub_w, (1, .15, .35), (0, .27, 0))
dress("antenna", ring("antenna", .24, "Z"), (.1, .35, 1), (0, (A1-A0).length, 0))
rr = rrect(1.02, .42, .2)
dress("eyes_look", widget("look", [(x, z, 0) for x, z in rr], [(i, (i+1) % len(rr)) for i in range(len(rr))]), (0, .75, .35))
handle = ring("handle", .045, "Z", 20)
for n, label, r in SLIDERS:
    dress(n, handle, (1, .15, .35))
    dress("track_"+n, label_mesh("track_"+n, label), (.05, .05, .08))
    arm.bones["track_"+n].hide_select = True

cc, dc = arm.collections.new("Controls"), arm.collections.new("Bend bones")
for b in arm.bones: (dc if b.name.startswith("antenna_bend") else cc).assign(b)
dc.is_visible = False
vl.layer_collection.children["Rig widgets"].exclude = True

# ---- 5. limits, constraints, drivers ---------------------------------------
def lock(b, loc=None, rot=None, scale=None):
    if loc: pb[b].lock_location = loc
    if rot: pb[b].lock_rotation = rot
    if scale: pb[b].lock_scale = scale
ALL = (True,)*3
def limit(b, **lim):
    c = pb[b].constraints.new("LIMIT_LOCATION")
    c.owner_space, c.use_transform_limit = "LOCAL", True
    for k, (lo, hi) in lim.items():
        setattr(c, "use_min_"+k, True); setattr(c, "use_max_"+k, True)
        setattr(c, "min_"+k, lo); setattr(c, "max_"+k, hi)

for n, _, r in SLIDERS:
    lock(n, (False, True, True), ALL, ALL)
    limit(n, x=(-SL*r, SL*(1-r)), y=(0, 0), z=(0, 0))
LR = LOOK*K
lock("eyes_look", (False, False, True), ALL, ALL)
limit("eyes_look", x=(-LR, LR), y=(-LR, LR), z=(0, 0))
for n in ("nub.L", "nub.R", "antenna"): lock(n, loc=ALL)
lock("antenna", scale=ALL)
lock("body", scale=(True, False, True))
mv = pb["body"].constraints.new("MAINTAIN_VOLUME")
mv.free_axis, mv.owner_space = "SAMEVOL_Y", "LOCAL"

def drive(target, path, expr, index=-1, **vars):
    fc = target.driver_add(path, index) if index >= 0 else target.driver_add(path)
    d = fc.driver
    d.type = "SCRIPTED"
    for v, (b, axis) in vars.items():
        dv = d.variables.new(); dv.name, dv.type = v, "TRANSFORMS"
        t = dv.targets[0]
        t.id, t.bone_target, t.transform_type, t.transform_space = rig, b, "LOC_"+axis, "LOCAL_SPACE"
    d.expression = expr
    assert d.is_simple_expression, expr      # simple = never needs "Allow Execution"

def kb(ob, name): return ob.data.shape_keys.key_blocks[name]
drive(kb(eyeR, "Closed"), "value", f"b/{SL}", b=("blink", "X"))
drive(kb(eyeL, "Open"), "value", f"-w/{SL}*(1-b/{SL})", w=("wink", "X"), b=("blink", "X"))
for ob in (eyeR, eyeL):
    drive(kb(ob, "Look +X"), "value", f"max(0,v/{LR})", v=("eyes_look", "X"))
    drive(kb(ob, "Look -X"), "value", f"max(0,-v/{LR})", v=("eyes_look", "X"))
    drive(kb(ob, "Look Up"), "value", f"max(0,v/{LR})", v=("eyes_look", "Y"))
    drive(kb(ob, "Look Down"), "value", f"max(0,-v/{LR})", v=("eyes_look", "Y"))
# smile handle: right = smile, middle = flat, left = sad
drive(kb(mouth, "Flat"), "value", f"1-abs(1+s/{SL/2})", s=("smile", "X"))
drive(kb(mouth, "Sad"), "value", f"max(0,-1-s/{SL/2})", s=("smile", "X"))
drive(kb(mouth, "Open"), "value", f"t/{SL}", t=("talk", "X"))
for i in range(3):
    n = f"antenna_bend.{i+1}"
    c = pb[n].constraints.new("COPY_ROTATION")
    c.target, c.subtarget, c.mix_mode, c.influence = rig, "antenna", "ADD", 1/3
    c.target_space = c.owner_space = "LOCAL"
    drive(pb[n], "rotation_euler", f"w/{SL}*0.22*sin(frame*0.5236-{i}*0.8)", 2, w=("wobble", "X"))

# ---- 6. skinning -----------------------------------------------------------
def bind(ob, weights):
    for i, v in enumerate(ob.data.vertices):
        for b, w in weights(v.co).items():
            g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
            g.add([i], w, "REPLACE")
    ob.parent = rig
    ob.modifiers.new("Rig", "ARMATURE").object = rig
ax = (A1-A0)
def bend(co):
    t = max(.5, min(2.5, (co-A0).dot(ax)/ax.length_squared*3))
    lo = min(int(t-.5), 1); f = t-.5-lo
    return {f"antenna_bend.{lo+1}": 1-f, f"antenna_bend.{lo+2}": f}
for n in ("Head", "Eye.R", "Eye.L", "Mouth"): bind(D[n], lambda c: {"body": 1})
for n in ("Nub.R", "Nub.L"): bind(D[n], lambda c, n=n: {n.replace("Nub", "nub"): 1})
bind(D["Antenna stem"], bend)
bind(D["Antenna tip"], lambda c: {"antenna_bend.3": 1})

# ---- 7. test animation: look, wave hello, hop ------------------------------
def keys(b, path, idx, pairs):
    for f, v in pairs:
        getattr(pb[b], path)[idx] = v
        pb[b].keyframe_insert(path, index=idx, frame=f)
R = math.radians
keys("wink", "location", 0, [(1, 0), (10, 0), (14, -SL), (88, -SL), (92, 0), (96, 0)])
keys("blink", "location", 0, [(1, 0), (19, 0), (21, SL), (24, 0), (62, 0), (64, SL), (67, 0), (96, 0)])
keys("eyes_look", "location", 0, [(1, 0), (24, 0), (29, LR), (54, LR), (60, 0), (96, 0)])
keys("eyes_look", "location", 1, [(1, 0), (68, 0), (73, LR*.8), (84, 0), (96, 0)])
keys("talk", "location", 0, [(1, 0), (32, 0), (35, SL*.9), (39, SL*.2), (43, SL*.8), (49, 0), (68, 0), (74, SL), (86, 0), (96, 0)])
keys("body", "rotation_euler", 2, [(1, 0), (24, 0), (31, R(7)), (54, R(7)), (61, 0), (96, 0)])
keys("nub.L", "rotation_euler", 2, [(1, 0), (26, 0), (31, R(48)), (36, R(10)), (41, R(48)), (46, R(10)), (51, R(48)), (58, 0), (68, 0), (74, R(40)), (84, R(-15)), (90, 0), (96, 0)])
keys("nub.R", "rotation_euler", 2, [(1, 0), (68, 0), (74, R(-40)), (84, R(15)), (90, 0), (96, 0)])
keys("body", "scale", 1, [(1, 1), (63, 1), (69, .8), (73, 1.14), (78, 1), (82, 1.08), (85, .82), (90, 1.04), (94, 1), (96, 1)])
keys("body", "location", 1, [(1, 0), (24, 0), (31, .036), (54, .036), (61, 0), (70, 0), (77, .3), (83, 0), (96, 0)])
keys("antenna", "rotation_euler", 2, [(1, 0), (24, 0), (30, R(-22)), (36, R(12)), (42, R(-7)), (50, 0), (58, R(16)), (64, R(-8)), (70, 0), (96, 0)])
keys("antenna", "rotation_euler", 0, [(1, 0), (66, 0), (70, R(-14)), (76, R(26)), (83, R(-30)), (87, R(20)), (91, R(-8)), (96, 0)])
act = rig.animation_data.action
act.name, act.use_fake_user = "Hello hop (test)", True
scene.frame_start, scene.frame_end = 1, 96
scene.render.fps = 24
D["Cam Three-quarter"].data.lens = 72
scene.frame_set(1)

# ---- 8. leave a tidy file: pose mode, controls visible -----------------------
for n in ("2D reference", "Cam Front (matches SVG)", "Cam Side", "Cam Back"):
    D[n].hide_set(True)
D["Floor"].hide_select = True
for m in meshes[:0]: pass
for ob in col.objects:
    if ob.type == "MESH": ob.hide_select = True     # clicks always land on the controls
for b in arm.bones: b.select = b.name == "nub.L"
arm.bones.active = arm.bones["nub.L"]
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active
            sp.shading.type = "MATERIAL"
            sp.shading.use_scene_lights = sp.shading.use_scene_world = True
            sp.overlay.show_floor = sp.overlay.show_axis_x = sp.overlay.show_axis_y = False
            sp.overlay.show_relationship_lines = False
            sp.overlay.show_cursor = sp.overlay.show_extras = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mojibot_rigged.blend"))
print("RIGGED", len(arm.bones), "bones")

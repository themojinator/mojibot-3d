# mojibot_rigged.blend -> mojibot_intro.blend  (5.5 s, 30 fps, 1920x1080)
# Run: Blender -b --factory-startup mojibot_rigged.blend -P intro_mojibot.py -- <folder>
import ast, math, os, re, sys
import bpy, bmesh
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
def borrow(path, names=None):
    t = ast.parse(open(path).read())
    t.body = [n for n in t.body if isinstance(n, ast.FunctionDef) and (not names or n.name in names)]
    exec(compile(t, path, "exec"), globals())
borrow(os.path.join(OUT, "build_mojibot.py"), {"stroke", "pillow", "rrect"})
borrow(os.path.join(OUT, "svg_paths.py"), {"svg_subpaths"})

scene, D, M = bpy.context.scene, bpy.data.objects, bpy.data.materials
rig = D["Mojibot Rig"]; pb = rig.pose.bones
INK, YELLOW, BLUE = M["Ink"], M["Moji Yellow"], M["Signal Blue"]
R, U, HEADZ, RISE = math.radians, 0.025, 0.68, 1.17
END = 180
CZ = HEADZ + RISE                       # height of the "o" centre in the logo
scene.render.fps, scene.frame_start, scene.frame_end = 30, 1, END
wm = bpy.data.collections.new("Wordmark"); scene.collection.children.link(wm)

def W(x, y): return ((x-152)*U, (70-y)*U)      # wordmark SVG -> metres from the "o" centre

def obj(name, geo, mat, parent=None, loc=(0, 0, 0)):
    v, f = geo
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); me.materials.append(mat)
    o = D.new(name, me); o.parent, o.location = parent, loc
    wm.objects.link(o); return o

def empty(name, loc, parent=None):
    e = D.new(name, None); e.location, e.parent, e.empty_display_size = loc, parent, .2
    wm.objects.link(e); return e

def resample(p, step):
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        n = max(1, round(math.dist(a, b)/step))
        out += [(a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n) for i in range(1, n+1)]
    return [q for i, q in enumerate(out) if i == 0 or math.dist(q, out[i-1]) > 1e-6]

def split_corners(p):
    runs, cur = [], [p[0]]
    for i in range(1, len(p)):
        cur.append(p[i])
        if i < len(p)-1:
            a, b = Vector(p[i])-Vector(p[i-1]), Vector(p[i+1])-Vector(p[i])
            if a.length > 1e-6 and b.length > 1e-6 and a.angle(b) > R(35):
                runs.append(cur); cur = [p[i]]
    return runs + [cur]

def loop_tube(p, r, depth, sides=20):
    n, v, f = len(p), [], []
    for i in range(n):
        a, b = p[i-1], p[(i+1) % n]; L = math.dist(a, b); tx, tz = (b[0]-a[0])/L, (b[1]-a[1])/L
        for k in range(sides):
            w = 2*math.pi*k/sides; o = r*math.cos(w)
            v.append((p[i][0]-tz*o, depth*math.sin(w), p[i][1]+tx*o))
    for i in range(n):
        A, C = i*sides, (i+1) % n*sides
        f += [(A+k, A+(k+1) % sides, C+(k+1) % sides, C+k) for k in range(sides)]
    return v, f

def tubes(d, r, depth, to):
    V, F = [], []
    for sub in svg_subpaths(d):
        for run in split_corners(sub):
            q = resample(run, 2.5)
            if math.dist(q[0], q[-1]) < 1e-3:
                v, f = loop_tube([to(*c) for c in q[:-1]], r, depth)
                F += [tuple(i+len(V) for i in x) for x in f]; V += v
                continue
            v, f = stroke([to(*c) for c in q], r, depth)
            F += [tuple(i+len(V) for i in x) for x in f]; V += v
    return V, F

# ---- the logo "o" -----------------------------------------------------------
HD, PUFF = .58, 3.0
circle = [(math.cos(2*math.pi*i/112)*30*U, math.sin(2*math.pi*i/112)*30*U) for i in range(112)]
def disc_y(x, z): return -HD*(1-min(math.hypot(x, z)/(30*U), 1)**PUFF)**(1/PUFF)
def onto(geo): return [(x, y+disc_y(x, z), z) for x, y, z in geo[0]], geo[1]
o_ctrl = empty("o (Mojibot becomes this)", (0, 0, CZ))
o_parts = [obj("o disc", pillow(circle, 0, 0, HD, PUFF, 28), YELLOW, o_ctrl)]
def facebit(name, geo, svg):
    x, z = W(*svg); y = disc_y(x, z)
    v, f = onto(geo)
    o = obj(name, ([(a-x, b-y, c-z) for a, b, c in v], f), INK, o_ctrl, (x, y, z)); o_parts.append(o); return o
def dot(cx, cy, r): return pillow([(math.cos(2*math.pi*i/40)*r*U, math.sin(2*math.pi*i/40)*r*U) for i in range(40)], *W(cx, cy), 1.5*U, 2.2, 10)
o_eye = facebit("o eye", dot(142, 64, 4.6), (142, 64))
o_eye2 = facebit("o eye before wink", dot(162, 64, 4.6), (162, 64))
o_wink = facebit("o wink", tubes("M156 66q6 -7 12 0", 2.6*U, 1.4*U, W), (162, 63))
facebit("o smile", tubes("M137 76Q152 92 167 76", 2.6*U, 1.4*U, W), (152, 82))
o_parts.append(obj("o antenna", tubes("M151 45.6L157 24", 3*U, 3*U, W), INK, o_ctrl))
tx, tz = W(158.5, 18)
ball = [(math.cos(2*math.pi*i/48)*7*U, math.sin(2*math.pi*i/48)*7*U) for i in range(48)]
o_tip = obj("o antenna tip", pillow(ball, 0, 0, 7*U, 2, 16), BLUE, o_ctrl, (tx, 0, tz)); o_parts.append(o_tip)

# ---- letters ----------------------------------------------------------------
# name, path, anchor x, first frame
LET = [("m", "M16 92V70A22 22 0 0 1 60 70V92M60 76V70A22 22 0 0 1 104 70V92", 60, 87),
       ("j", "M200 48V108A18 18 0 0 1 182 126", 198, 87), ("i", "M228 48V92", 228, 89),
       ("n", "M254 92V70A22 22 0 0 1 298 70V92", 276, 91),
       ("a", "M324 70a22 22 0 1 0 44 0a22 22 0 1 0 -44 0M368 48V92", 346, 93),
       ("t", "M398 26V80A12 12 0 0 0 410 92H416M388 48H414", 402, 95),
       ("o2", "M438 70a22 22 0 1 0 44 0a22 22 0 1 0 -44 0", 460, 97), ("r", "M508 92V70A22 22 0 0 1 530 48H534", 520, 99)]
THE = [("the_t", "M18 26V80A12 12 0 0 0 30 92H36M8 48H34", 22, 104), ("the_h", "M62 18V92M62 76V70A22 22 0 0 1 106 70V92", 84, 106),
       ("the_e", "M132 70H176A22 22 0 1 0 169.56 85.56", 154, 108)]
def curve_set(o, interp):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = interp
def key(o, path, f, v):
    setattr(o, path, v); o.keyframe_insert(path, frame=f)
letters = {}
def letter(name, d, ax, s, r, to, small=False):
    hx, hz = to(ax, 70)
    g = tubes(d, r, r, lambda x, y: (to(x, y)[0]-hx, to(x, y)[1]-hz))
    home = Vector((hx, 0, CZ+hz))
    o = obj("letter "+name, g, INK, None, home); letters[name] = o
    start = home + Vector((0, 0, 2.2)) if small else Vector((hx*.35, .5, CZ+hz*.35))
    lean = R(-14 if hx > 0 else 14)
    for f, p, sc, ro in ((s, start, 0, lean), (s+8, home+Vector((hx*.015, 0, -.06 if small else .1)), 1.1, -lean*.5),
                         (s+13, home, .97, lean*.15), (s+17, home, 1, 0)):
        key(o, "location", f, p); key(o, "scale", f, (sc,)*3); key(o, "rotation_euler", f, (0, ro, 0))
    hide(o, 1, True); hide(o, s, False)
def hide(o, f, v):
    o.hide_render = o.hide_viewport = v
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)
for n, d, ax, s in LET: letter(n, d, ax, s, 8*U, W)
for n, d, ax, s in THE: letter(n, d, ax, s, 8*.34*U, lambda x, y: W(6+.34*x, -28+.34*y), True)
for n, x, s in (("j dot", 200, 97), ("i dot", 228, 99)):
    a, b = W(x, 24)
    c = [(math.cos(2*math.pi*i/40)*9*U, math.sin(2*math.pi*i/40)*9*U) for i in range(40)]
    o = obj(n, pillow(c, 0, 0, 9*U, 2, 14), INK); H = Vector((a, 0, CZ+b))
    for f, dz, sx, szz in ((s, 2.0, .9, 1.15), (s+6, -.05, 1.2, .75), (s+10, .22, .97, 1.05), (s+14, 0, 1.08, .92), (s+18, 0, 1, 1)):
        key(o, "location", f, H+Vector((0, 0, dz))); key(o, "scale", f, (sx, sx, szz))
    hide(o, 1, True); hide(o, s, False)

# ---- let the rigged head morph into the disc while his back is turned --------
def disc_key(ob, fn):
    if not ob.data.shape_keys: ob.shape_key_add(name="Basis")
    sk = ob.shape_key_add(name="Become o", from_mix=False)
    for i, v in enumerate(ob.data.vertices): sk.data[i].co = fn(v.co)
    return sk
def head_fn(c):
    dx, dz = c.x, c.z-HEADZ; d = math.hypot(dx, dz)
    if d < 1e-6: return c
    ux, uz = dx/d, dz/d; lo, hi = 0, 2
    for _ in range(40):
        t = (lo+hi)/2
        ok = math.hypot(max(abs(t*ux)-.28, 0), max(abs(t*uz)-.16, 0)) <= .52
        lo, hi = (t, hi) if ok else (lo, t)
    u = d/lo*30*U
    return Vector((ux*u, c.y, HEADZ+uz*u))
L = lambda x, y: Vector(((x-60)*.02, 0, (104-y)*.02))
OW = lambda x, y: Vector((W(x, y)[0], 0, HEADZ+W(x, y)[1]))
a0, a1, b0, b1 = L(59, 40), L(64, 20), OW(151, 45.6), OW(157, 24)
def stem_fn(c):
    ax = a1-a0; t = (c-a0).dot(ax)/ax.length_squared
    return b0.lerp(b1, t) + (c-a0-ax*t)*(3*U/.07)
tip0, tip1 = L(65.5, 14), OW(158.5, 18)
morphs = [disc_key(D["Head"], head_fn), disc_key(D["Antenna stem"], stem_fn),
          disc_key(D["Antenna tip"], lambda c: tip1+(c-tip0)*(7*U/.16))]

# ---- Mojibot's performance ---------------------------------------------------
act = bpy.data.actions.new("Intro"); act.use_fake_user = True
for b in pb: b.location = (0,)*3; b.rotation_euler = (0,)*3; b.scale = (1,)*3
rig.animation_data.action = act
def back(t, c): t = max(0, min(1, t)); return 1+(c+1)*(t-1)**3+c*(t-1)**2
def height(f):
    if f <= 12: return 3.6*(1-((f-1)/11)**2)
    if 15 < f < 24: t = (f-15)/9; return 1.6*t*(1-t)
    return RISE*back((f-68)/19, 1.9) if f > 68 else 0
def spin(f):
    s = lambda t: (lambda t: t*t*(3-2*t))(max(0, min(1, t)))
    return R(-14)*s((f-59)/7) + R(374)*s((f-66)/23)
SWAP = next(f for f in range(69, 100) if spin(f) >= math.pi)
for f in range(1, 101):
    pb["root"].location[2] = height(f); pb["root"].keyframe_insert("location", index=2, frame=f)
    pb["root"].rotation_euler[2] = spin(f); pb["root"].keyframe_insert("rotation_euler", index=2, frame=f)
    key(o_ctrl, "location", f, (0, 0, height(f)+HEADZ)); key(o_ctrl, "rotation_euler", f, (0, 0, spin(f)))
for fc in act.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
curve_set(o_ctrl, "LINEAR")
def keys(b, path, idx, pairs):
    for f, v in pairs:
        getattr(pb[b], path)[idx] = v; pb[b].keyframe_insert(path, index=idx, frame=f)
SL, LR = .5, .12
keys("body", "scale", 1, [(1, 1.18), (11, 1.22), (14, .66), (18, 1.12), (22, 1.05), (25, .85), (29, 1.04), (33, 1), (60, 1), (66, .7), (70, 1.25), (74, 1.03), (77, 1)])
keys("wink", "location", 0, [(1, -SL), (55, -SL), (58, 0), (90, 0)])
keys("blink", "location", 0, [(1, 0), (11, 0), (13, SL), (17, SL), (20, 0), (90, 0)])
keys("talk", "location", 0, [(1, SL*.8), (10, SL), (13, 0), (32, 0), (35, SL), (39, SL*.25), (43, SL*.85), (50, 0), (90, 0)])
keys("eyes_look", "location", 0, [(1, 0), (90, 0)])
keys("eyes_look", "location", 1, [(1, -LR), (10, -LR), (15, 0), (60, 0), (66, LR), (90, LR)])
keys("body", "rotation_euler", 2, [(1, 0), (26, 0), (33, R(8)), (50, R(8)), (57, R(-5)), (63, 0), (90, 0)])
keys("body", "location", 1, [(1, 0), (26, 0), (33, .04), (50, .04), (57, .025), (63, 0), (90, 0)])
keys("nub.L", "rotation_euler", 2, [(1, R(45)), (11, R(50)), (15, R(-15)), (21, R(15)), (28, 0), (33, R(50)), (37, R(8)), (41, R(50)), (45, R(8)), (49, R(50)), (55, 0), (61, 0), (66, R(-18)), (71, R(35)), (76, 0)])
keys("nub.R", "rotation_euler", 2, [(1, R(-45)), (11, R(-50)), (15, R(15)), (21, R(-15)), (28, 0), (61, 0), (66, R(18)), (71, R(-35)), (76, 0)])
for n in ("nub.L", "nub.R"):
    for i in range(3): keys(n, "scale", i, [(1, 1), (SWAP-4, 1), (SWAP-1, .02)])
keys("antenna", "rotation_euler", 0, [(1, 0), (11, R(-8)), (14, R(38)), (18, R(-28)), (23, R(18)), (28, R(-10)), (33, 0), (62, 0), (67, R(20)), (71, R(-18)), (75, 0)])
keys("antenna", "rotation_euler", 2, [(1, 0), (28, 0), (34, R(-22)), (40, R(12)), (46, R(-8)), (52, R(4)), (58, R(14)), (64, 0), (75, 0)])
q = next(f for f in range(69, 100) if spin(f) >= R(85))
for m in morphs:
    for f, v in ((1, 0), (max(q, SWAP-3), 0), (SWAP-1, 1)):
        m.value = v; m.keyframe_insert("value", frame=f)
for o in o_parts: hide(o, 1, True); hide(o, SWAP, False)
for o in [c for c in rig.children if c.type == "MESH"]: hide(o, 1, False); hide(o, SWAP, True)

# ---- the "o" takes over: pop as letters fly, then the closing wink ------------
for f, s in ((SWAP, 1), (85, 1), (88, 1.16), (93, .95), (98, 1.02), (102, 1), (118, 1), (122, .94), (126, 1.1), (131, .98), (135, 1)):
    key(o_ctrl, "scale", f, (2-s if f in (122,) else s, s, s))
def pop(o, frames):
    for f, v in frames: key(o, "scale", f, v)
pop(o_eye2, ((1, (1, 1, 1)), (121, (1, 1, 1)), (124, (1.3, 1, .12))))
hide(o_eye2, 124, True)
hide(o_wink, SWAP, True); hide(o_wink, 124, False)
pop(o_wink, ((124, (1.0, 1, .25)), (127, (1.2, 1, 1.3)), (132, (1, 1, 1))))
pop(o_tip, ((1, (1,)*3), (123, (1,)*3), (127, (1.45,)*3), (131, (.92,)*3), (135, (1,)*3)))

# ---- camera, light, set ------------------------------------------------------
cam = bpy.data.cameras.new("Cam Intro"); cam.lens = 50
co = D.new("Cam Intro", cam); wm.objects.link(co)
aim = empty("Camera aim", (0, 0, 1))
c = co.constraints.new("TRACK_TO"); c.target, c.track_axis, c.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
cx = (274-152)*U; cz = CZ+(70-54.6)*U
for f, p, a in ((1, (2.6, -8.6, 1.9), (0, 0, 1.12)), (64, (2.1, -8.0, 1.6), (0, 0, 1.08)), (76, (1.6, -10.5, 1.9), (.1, 0, 1.6)),
                (106, (cx, -25.2, cz+.1), (cx, 0, cz-.1)), (END, (cx, -24.2, cz+.1), (cx, 0, cz-.1))):
    key(co, "location", f, p); key(aim, "location", f, a)
for o in (co, aim):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
scene.camera = co
for v in D["Floor"].data.vertices:
    v.co.x *= 2.5
    if v.co.y < -5: v.co.y = -40
    elif v.co.y >= 3: v.co.y += 3
def light(n, loc, size, power, at=(1.5, 0, 1.5)):
    o = D[n]; o.location, o.data.size, o.data.energy = loc, size, power
    o.rotation_euler = (Vector(at)-o.location).to_track_quat("-Z", "Y").to_euler()
light("Key", (-6, -11, 11), 6, 1300); light("Fill", (10, -10, 6), 9, 600); light("Rim", (3, 5, 9), 5, 900)
rimmed = bpy.data.collections.new("Rim light receivers")
for o in list(wm.objects)+list(rig.children):
    if o.type == "MESH": rimmed.objects.link(o)
D["Rim"].light_linking.receiver_collection = rimmed
fl = M["Paper"].node_tree.nodes["Principled BSDF"].inputs
fl["Base Color"].default_value = (.58, .58, .6, 1); fl["Emission Color"].default_value = (.95, .96, 1, 1); fl["Emission Strength"].default_value = .26; fl["Specular IOR Level"].default_value = .1
ik = INK.node_tree.nodes["Principled BSDF"].inputs
ik["Coat Weight"].default_value = .1; ik["Specular IOR Level"].default_value = .3

scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, .5
scene.eevee.taa_render_samples = 32
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = "//intro_frames/f_"
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mojibot_intro.blend"))
print("INTRO swap frame", SWAP, "morph from", max(q, SWAP-3), "spin", [round(math.degrees(spin(f))) for f in range(SWAP-5, SWAP+3)])

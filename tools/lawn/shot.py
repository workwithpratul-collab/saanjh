"""Saanjh: the lawn. args: list.json   entries {set:dusk|haldi|sangeet|pheras|reception|hall, guests, cam:d|p, w,h,spp, out, view?}
+Y runs away from the gate. 1 unit = 1 m. Every kind of light is its own layer."""
import bpy, bmesh, math, random, json, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, noise
ARG = sys.argv[sys.argv.index("--") + 1:]; SC = os.path.join(D, "..", "scans"); OUT = os.path.join(D, "..", "out", "saanjh"); os.makedirs(OUT, exist_ok=True)
GROUPS = ["nat", "strings", "diya", "stage", "house"]; R = random.Random(11); pi = math.pi; rad = math.radians
GPU = os.name == "nt"
M = {}; T0 = time.time()
def log(*a): print(round(time.time() - T0), *a, flush=True)

# ---------- small tools
def reset():
    global sc, col
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection; M.clear(); LIB.clear(); R.seed(11)
def img(p, data=False):
    i = bpy.data.images.load(p, check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i
def mat(name, c=(.5, .5, .5), rough=.5, metal=0, emit=None, power=0, coat=0, bump=0, bs=300, trans=0, sheen=0, tex=None, ts=1., tint=1., var=0):
    if name in M: return M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    s = b.inputs; s["Base Color"].default_value = (*c, 1); s["Roughness"].default_value = rough; s["Metallic"].default_value = metal; s["Coat Weight"].default_value = coat; s["Sheen Weight"].default_value = sheen
    if emit: s["Emission Color"].default_value = (*emit, 1); s["Emission Strength"].default_value = power
    P = os.path.join(SC, "tex", (tex or "none") + "_diff.jpg"); co = None
    if tex and os.path.exists(P):
        geo = n.new("ShaderNodeNewGeometry"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (ts, ts, ts); l.new(geo.outputs["Position"], mp.inputs[0])
        def T(k, data):
            t = n.new("ShaderNodeTexImage"); t.image = img(os.path.join(SC, "tex", f"{tex}_{k}.jpg"), data); t.projection = "BOX"; t.projection_blend = .3; l.new(mp.outputs[0], t.inputs[0]); return t
        co = T("diff", False); mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1; l.new(co.outputs[0], mul.inputs[6]); mul.inputs[7].default_value = tuple(x * tint for x in c) + (1,)
        l.new(mul.outputs[2], s["Base Color"])
        if os.path.exists(P.replace("diff", "rough")): l.new(T("rough", True).outputs[0], s["Roughness"])
        if os.path.exists(P.replace("diff", "nor")): nm = n.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .8; l.new(T("nor", True).outputs[0], nm.inputs[1]); l.new(nm.outputs[0], s["Normal"])
    elif var:
        oi = n.new("ShaderNodeNewGeometry" if name == "blade" else "ShaderNodeObjectInfo"); hs = n.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = (*c, 1); mr = n.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - var; mr.inputs["To Max"].default_value = 1 + var; 
        if name == "blade": nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = .55; nz.inputs["Detail"].default_value = 5; l.new(oi.outputs["Position"], nz.inputs[0]); l.new(nz.outputs[0], mr.inputs[0]); mr.inputs["From Min"].default_value = .3; mr.inputs["From Max"].default_value = .7; hr = n.new("ShaderNodeMapRange"); hr.inputs["To Min"].default_value = .485; hr.inputs["To Max"].default_value = .51; l.new(nz.outputs[0], hr.inputs[0]); l.new(hr.outputs[0], hs.inputs["Hue"])
        else: l.new(oi.outputs["Random"], mr.inputs[0])
        l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], s["Base Color"])
    if bump:
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bs; bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .01; tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["Object"], t.inputs[0]); l.new(t.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], s["Normal"])
    if trans:   # thin cloth, petals and leaves let light through
        tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (*[min(1, x * 1.15) for x in c], 1); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = trans; o = n["Material Output"]; l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    if emit and power > 20:
        lp = n.new("ShaderNodeLightPath"); mr = n.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = power; mr.inputs["To Max"].default_value = {"bulb": 9., "fairy": 11., "flame": 10., "fire": 4.5}.get(name, 9.); l.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); l.new(mr.outputs[0], s["Emission Strength"])
    M[name] = m; return m
def add(name, v, f, m, smooth=False, ang=.7, link=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(x) for x in f]); me.materials.append(m); me.update()
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=ang)
    o = bpy.data.objects.new(name, me)
    if link: col.objects.link(o)
    return o
def box(x0, x1, y0, y1, z0, z1, m, bev=.006, name="box"):
    o = add(name, [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2; b.harden_normals = True; o.data.shade_smooth()
    return o
def turn(prof, m, loc=(0, 0, 0), k=32, name="turn", link=True):
    v = [(r * math.cos(2 * pi * i / k), r * math.sin(2 * pi * i / k), z) for r, z in prof for i in range(k)]; n = len(prof)
    o = add(name, v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range((n - 1) * k, n * k))], m, True, link=link); o.location = loc; return o
def tubev(pts, r, k=8):
    v, f = [], []; pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = d.orthogonal().normalized() if abs(d.z) > .99 else d.cross(Vector((0, 0, 1))).normalized(); b = d.cross(a)
        v += [tuple(p + (a * math.cos(2 * pi * j / k) + b * math.sin(2 * pi * j / k)) * r) for j in range(k)]
    for i in range(len(pts) - 1): f += [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for j in range(k)]
    return v, f
def merge(name, parts, m, smooth=True, link=True, ang=.7):
    v, f = [], []
    for pv, pf in parts: b = len(v); v += pv; f += [tuple(i + b for i in q) for q in pf]
    return add(name, v, f, m, smooth, ang, link)
def tube(pts, r, m, k=8, name="tube"): return merge(name, [tubev(pts, r, k)], m)
def inst(o, loc, rz=0, s=1, rx=0, ry=0):
    q = bpy.data.objects.new(o.name, o.data); q.location = loc; q.rotation_euler = (rx, ry, rz); q.scale = (s, s, s) if isinstance(s, (int, float)) else s
    for md in o.modifiers:
        if md.type == "BEVEL": b = q.modifiers.new("b", "BEVEL"); b.width = md.width; b.segments = md.segments; b.harden_normals = True
    q.lightgroup = o.lightgroup; col.objects.link(q); return q
def sag(p, q, s, n=20): p, q = Vector(p), Vector(q); return [p.lerp(q, i / n) - Vector((0, 0, s * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
def area(loc, aim, e, c, sx, sy, g, spread=pi):
    L = bpy.data.lights.new("a", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = sx, sy; L.energy = e; L.color = c; L.spread = spread; o = bpy.data.objects.new("a", L); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.lightgroup = g; col.objects.link(o); o.visible_camera = False; return o
def point(loc, e, c, r, g):
    L = bpy.data.lights.new("p", "POINT"); L.energy = e; L.color = c; L.shadow_soft_size = r; o = bpy.data.objects.new("p", L); o.location = loc; o.lightgroup = g; col.objects.link(o); o.visible_camera = False; return o
def spot(loc, aim, e, c, ang, g, r=.08):
    L = bpy.data.lights.new("s", "SPOT"); L.energy = e; L.color = c; L.spot_size = rad(ang); L.spot_blend = .8; L.shadow_soft_size = r; o = bpy.data.objects.new("s", L); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.lightgroup = g; col.objects.link(o); return o
LIB = {}
def scan(i, height=None, pick=None, drop=None):
    """A free scan as one mesh, standing on z = 0. None when it is not on this machine."""
    if i in LIB: return LIB[i]
    p = os.path.join(SC, "m", i, i + ".gltf"); LIB[i] = None
    if not os.path.exists(p): p = os.path.join(SC, i, i + ".gltf")
    if not os.path.exists(p): return None
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in before]; me = [o for o in new if o.type == "MESH"]
    if pick is not None: me = [o for o in me if pick in o.name] or me[:1]
    bm = bmesh.new(); mats = []
    for o in me:
        k = len(mats); b2 = len(bm.faces); mats += [s.material for s in o.material_slots]; tmp = o.data.copy(); tmp.transform(o.matrix_world); bm.from_mesh(tmp); bm.faces.ensure_lookup_table()
        for f in bm.faces[b2:]: f.material_index += k
    out = bpy.data.meshes.new(i); bm.to_mesh(out); bm.free(); [out.materials.append(m) for m in mats]
    for o in new: bpy.data.objects.remove(o)
    z = np.empty(len(out.vertices) * 3, np.float32); out.vertices.foreach_get("co", z); z = z.reshape(-1, 3); lo, hi = z.min(0), z.max(0); s = height / (hi[2] - lo[2]) if height else 1
    out.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); LIB[i] = bpy.data.objects.new(i, out); log("scan", i, len(out.polygons), "size", [round(float(q), 2) for q in (hi - lo) * s]); return LIB[i]

# ---------- flowers and cloth
def blossom(kind, r):
    """One marigold (or jasmine) head, petal by petal."""
    v, f = [], []; rows = [(1., 12, .05), (.88, 12, .3), (.72, 10, .55), (.52, 8, .75), (.3, 6, .9)] if kind != "small" else [(1., 8, .1), (.6, 6, .6)]
    for e, (q, n, h) in enumerate(rows):
        for i in range(n):
            a = 2 * pi * (i + .5 * (e % 2)) / n + R.uniform(-.1, .1); w = pi / n * 1.35; ln = r * q * R.uniform(.92, 1.08); z = r * h * .8; b = len(v)
            for s, t, up in ((.25, -.5, -.15), (.25, .5, -.15), (.8, .9, .05), (1., .35, .12), (1.02, -.35, .12), (.8, -.9, .05)): x = ln * s; v.append((x * math.cos(a + w * t * .8), x * math.sin(a + w * t * .8), z + r * up * (1 + e * .3)))
            f.append(tuple(range(b, b + 6)))
    return v, f
def place(vf, p, q): q = q.to_matrix() if hasattr(q, "to_matrix") else q; p = Vector(p); return [tuple(q @ Vector(x) + p) for x in vf[0]], vf[1]
def rq(): return Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).to_track_quat("Z", "Y")
MARI = [("mari", (.86, .27, .008)), ("mariy", (.93, .52, .02)), ("jas", (.86, .84, .74)), ("rose", (.62, .02, .07))]
def fmat(k): return mat(k, dict(MARI)[k], .55, trans=.25, sheen=.2)
def strand(k, length, r=.032, gap=.052, name="strand", alt=None):
    """A hanging string of flowers, hung from its own origin."""
    n = max(1, int(length / gap)); parts, parts2 = [], []
    for i in range(n):
        (parts2 if alt and (i // 5) % 2 else parts).append(place(blossom("full" if r > .025 else "small", r * R.uniform(.85, 1.12)), (R.uniform(-.006, .006), R.uniform(-.006, .006), -gap * i - r), rq()))
    o = merge(name, parts, fmat(k), False, link=False)
    if parts2:
        p = merge(name, parts2, fmat(alt), False, link=False); bm = bmesh.new(); bm.from_mesh(o.data); a = len(bm.faces); bm.from_mesh(p.data); bm.faces.ensure_lookup_table()
        for f in bm.faces[a:]: f.material_index = 1
        bm.to_mesh(o.data); bm.free(); o.data.materials.append(fmat(alt))
    return o
def garland(pts, k, r=.036, gap=.055, alt=None):
    L = [(pts[i] - pts[i - 1]).length for i in range(1, len(pts))]; tot = sum(L); n = int(tot / gap); a, b = [], []
    for i in range(n):
        d = tot * i / n; j = 0
        while d > L[j] and j < len(L) - 1: d -= L[j]; j += 1
        (b if alt and (i // 6) % 2 else a).append(place(blossom("full", r * R.uniform(.85, 1.15)), pts[j].lerp(pts[j + 1], d / L[j]) + Vector((R.uniform(-.01, .01),) * 3), rq()))
    if a: merge("garland", a, fmat(k), False)
    if b: merge("garland", b, fmat(alt), False)
def sheet(p00, p10, p01, p11, m, folds=9, deep=.05, drop=0, nu=90, nv=26, gather=0, seed=0, name="cloth"):
    """Hanging or slung cloth between four corners. u runs along the top."""
    a, b, c, d = (Vector(x) for x in (p00, p10, p01, p11)); N = (b - a).cross(c - a).normalized(); v = []
    for j in range(nv + 1):
        t = j / nv
        for i in range(nu + 1):
            u = i / nu; g = gather * math.sin(pi * t) * (.5 - u) if gather else 0; q = a.lerp(b, u + g).lerp(c.lerp(d, u + g), t); w = math.sin(u * folds * 2 * pi + seed + .9 * noise.noise((u * 3, t * 2, seed))) * deep * (.35 + .65 * t) + .5 * deep * noise.noise((u * 7, t * 5, seed + 3.))
            q = q + N * w; q.z -= drop * 4 * u * (1 - u) * (1 if not gather else t); v.append(q)
    w = nu + 1; return add(name, v, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)], m, True, 3.)

# ---------- the place itself
def ground(far=24.6):
    g = mat("lawn", (.80, 1.0, .62), .9, tex="leafy_grass", ts=.42, tint=.95); add("lawn", [(-90, -30, 0), (90, -30, 0), (90, 150, 0), (-90, 150, 0)], [(0, 1, 2, 3)], g)
    st = mat("stone", (1., .86, .72), .6, tex="red_sandstone_pavement", ts=.36, tint=1.25); box(-1.25, 1.25, -12, far, -.05, .035, st, .01, "path"); petals(far)
    for s in (-1, 1): box(s * 1.25 - .07, s * 1.25 + .07, -12, far, -.05, .06, mat("kerb", (.42, .35, .29), .7, bump=.3, bs=60), .015, "kerb")
    # mown grass, blade by blade where the eye can tell
    blade = mat("blade", (.13, .235, .045), .5, trans=.4, var=.34); tiles = []
    for t in range(4):
        v, f = [], []
        for i in range(5200):
            x, y = R.uniform(-.5, .5), R.uniform(-.5, .5); h = R.uniform(.026, .062); a = R.uniform(0, 2 * pi); w = R.uniform(.0016, .003); l = R.uniform(0, .03); dx, dy = math.cos(a), math.sin(a); b = len(v)
            v += [(x - dy * w, y + dx * w, 0), (x + dy * w, y - dx * w, 0), (x + dx * l * .4 + dy * w * .8, y + dy * l * .4 - dx * w * .8, h * .6), (x + dx * l * .4 - dy * w * .8, y + dy * l * .4 + dx * w * .8, h * .6), (x + dx * l, y + dy * l, h)]; f += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4)]
        tiles.append(add(f"g{t}", v, f, blade, True, 3., False))
    n = 0
    for iy in range(-3, 40):
        half = 7 + int(max(0, iy) * .8)
        for ix in range(-half, half + 1):
            if abs(ix) < 2 and iy < far: 
                if ix == 0: continue
                x = ix * 1.82
            else: x = ix + (.32 if ix > 0 else -.32)
            inst(tiles[R.randrange(4)], (x, iy + .5, 0), R.randrange(4) * pi / 2, (1, 1, R.uniform(.85, 1.2))); n += 1
    log("grass tiles", n)
def petals(far):
    """Loose petals on the stone and one rangoli of whole flowers."""
    P = {"mari": [], "mariy": [], "rose": []}
    for i in range(1500):
        y = -3.6 + (far + 3) * R.random() ** 1.7; x = (1.2 - abs(R.gauss(0, .3))) * R.choice((-1, 1)); a = R.uniform(0, 6.28); q = R.uniform(.012, .022); t = R.uniform(-.4, .4); b = [(-1, 0, 0), (-.4, .55, .25), (.6, .5, .3), (1, 0, .12), (.6, -.5, .3), (-.4, -.55, .25)]
        P[R.choices(list(P), (5, 3, 2.4))[0]].append(([(x + q * (u * math.cos(a) - v * math.sin(a)), y + q * (u * math.sin(a) + v * math.cos(a)), .037 + q * max(0, w + t * u * .4)) for u, v, w in b], [tuple(range(6))]))
    cy = 4.3; rings = [(.0, 1, "rose"), (.1, 7, "mariy"), (.2, 13, "mariy"), (.3, 20, "jas"), (.4, 27, "mari"), (.49, 33, "mari"), (.58, 39, "rose"), (.68, 46, "jas"), (.78, 53, "mariy")]; P["jas"] = []
    for r0, n, k in rings:
        for i in range(n): a = 2 * pi * i / n; w = r0 * (1 + (.07 * math.cos(8 * a) if r0 > .5 else 0)); P[k].append(place(blossom("full", .05 * R.uniform(.92, 1.08)), (w * math.cos(a), cy + w * math.sin(a), .04), Vector((R.uniform(-.15, .15), R.uniform(-.15, .15), 1)).to_track_quat("Z", "Y")))
    for i in range(16):
        a = 2 * pi * i / 16
        for e in range(4): P["mari" if i % 2 else "rose"].append(place(blossom("full", .045 - .006 * e), ((.86 + .075 * e) * math.cos(a), cy + (.86 + .075 * e) * math.sin(a), .04), Vector((0, 0, 1)).to_track_quat("Z", "Y")))
    [merge("petals", v, fmat(k), False) for k, v in P.items() if v]
def arch(w, h, n=14):
    """Outline of a pointed, scalloped arch, from bottom left to bottom right."""
    sp = h - w * .62; L = [(-w / 2, 0), (-w / 2, sp)]
    for i in range(1, n): t = i / n; L.append((-w / 2 + w / 2 * (1 - math.cos(t * pi / 2)), sp + (h - sp) * math.sin(t * pi / 2) ** .92 + .05 * abs(math.sin(t * pi * 2.5)) * w * .35 - .0))
    L.append((0, h + .06 * w)); return L + [(-x, z) for x, z in L[::-1][1:]]
def wall(pts, holes, y, thick, m, name="wall"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = thick / 2; cu.bevel_depth = .012; cu.bevel_resolution = 1
    for L in [pts] + holes: s = cu.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True; [setattr(p, "co", (x, z, 0, 1)) for p, (x, z) in zip(s.points, L)]
    cu.materials.append(m); o = bpy.data.objects.new(name, cu); o.rotation_euler = (pi / 2, 0, 0); o.location = (0, y, 0); col.objects.link(o); return o
def house():
    Y = 58; pl = mat("plaster", (.86, .76, .62), .85, tex="white_plaster_02", ts=.25, tint=1.0); tr = mat("trim", (.80, .66, .50), .7, bump=.2, bs=30); ins = mat("inside", (.75, .55, .36), .9)
    W = 23; bays = 11; bw = 2 * W / bays; at = lambda L, x, z: [(a + x, b + z) for a, b in L]
    wall([(-W, 0), (W, 0), (W, 9.4), (-W, 9.4)], [at(arch(bw * .7, 3.5), -W + bw * (i + .5), .55) for i in range(bays)] + [at(arch(bw * .42, 2.5), -W + bw * (i + .5), 5.6) for i in range(bays)], Y, .5, pl)
    box(-W, W, Y + 4.2, Y + 4.5, 0, 9.4, ins, 0); box(-W, W, Y, Y + 4.4, 4.55, 4.8, ins, 0); box(-W, W, Y, Y + 4.5, 9.2, 9.45, pl, 0); box(-W - .2, W + .2, Y - 2.6, Y + 4, 0, .5, mat("stone2", (.66, .5, .38), .7, tex="red_sandstone_pavement", ts=.3, tint=1.1), .02)
    for z, d, h in ((4.55, .55, .16), (4.75, .3, .2), (9.4, .7, .18), (9.6, .4, .25)): box(-W - d * .4, W + d * .4, Y - .25 - d, Y - .2, z, z + h, tr, .02)
    for i in range(int(2 * W / .62)): box(-W + .62 * i + .08, -W + .62 * i + .54, Y - .4, Y - .22, 9.85, 10.5, pl, .03)
    for i in range(bays + 1): turn([(.24, .5), (.24, .72), (.15, .85), (.13, 2.6), (.2, 2.8), (.24, 2.95), (.24, 3.05)], tr, (-W + bw * i, Y - .42, 0), 16)
    for x in (-W + 2.2, W - 2.2, -4.2, 4.2):   # little domed towers
        for a in range(6): turn([(.09, 10.3), (.08, 12), (.13, 12.15)], tr, (x + 1.15 * math.cos(a * pi / 3), Y + 1.4 + 1.15 * math.sin(a * pi / 3), 0), 10)
        turn([(1.75, 12.1), (1.72, 12.2), (1.3, 12.3), (1.32, 12.7), (1.22, 13.1), (.95, 13.5), (.5, 13.85), (.14, 14.0), (.1, 14.2), (.14, 14.3), (.02, 14.7)], pl, (x, Y + 1.4, 0), 28)
    dr = mat("door", (.16, .07, .03), .45, bump=.3, bs=14, coat=.2); cu = mat("clivory2", (.7, .6, .46), .8, trans=.3)
    for i in range(bays):
        x = -W + bw * (i + .5)
        if i % 2 == 0: [box(x + a, x + b, Y + 4.05, Y + 4.2, .5, 3.1, dr, .02) for a, b in ((-.75, -.02), (.02, .75))]; box(x - .95, x + .95, Y + 4.0, Y + 4.2, 3.1, 3.3, tr, .02)
        else: box(x - .7, x + .7, Y + 4.1, Y + 4.2, 1.3, 3.0, dr, .02)
        [sheet((x + s * bw * .34, Y + .35, 3.9), (x + s * bw * .14, Y + .35, 3.9), (x + s * bw * .36, Y + .4, .5), (x + s * bw * .27, Y + .4, .5), cu, 4, .05, 0, 30, 10, seed=i) for s in (-1, 1)]; tube([(x, Y + 2.2, 4.5), (x, Y + 2.2, 3.75)], .01, dr, 5); o = turn([(.05, .0), (.13, .06), (.15, .2), (.1, .34), (.03, .4)], mat("lamp", (1, .7, .4), emit=(1, .56, .22), power=5), (x, Y + 2.2, 3.35), 14); o.lightgroup = "house"
    warm = (1, .62, .3)
    for i in range(bays):
        x = -W + bw * (i + .5); area((x, Y + 2.3, 3.3), (x, Y + 2.2, 0), 60, warm, .5, .5, "house"); area((x, Y + 2.3, 9.0), (x, Y + 2.2, 5), 26, warm, 1.2, 1.2, "house"); spot((x + bw / 2, Y - 1.1, .55), (x + bw / 2, Y - .2, 9), 260, (1, .6, .28), 46, "house")
def trees():
    jac, isl = scan("jacaranda_tree", 11.5), scan("island_tree_02", 9.5); s1, s2 = scan("shrub_04", 1.1), scan("shrub_02", .9); bulbs = []
    spots = [(-15.5, 12, 1.0), (15.8, 15, 1.05), (-17, 23, 1.1), (17.4, 27, 1.0), (-16.5, 35, 1.05), (17, 39, 1.15), (-19, 47, 1.2), (20, 51, 1.1), (-25, 17, 1.2), (26, 21, 1.25), (-27, 33, 1.3), (28, 36, 1.2), (-29, 50, 1.3), (30, 52, 1.35), (-35, 64, 1.5), (36, 66, 1.5), (-14, 69, 1.35), (13, 70, 1.4), (0, 73, 1.4), (-25, 71, 1.4), (26, 72, 1.4), (-10.5, 2.5, .95), (11.5, 4.5, 1.)]
    for i, (x, y, s) in enumerate(spots):
        o = isl if i % 5 == 1 and isl else jac
        if o is None: turn([(.25, 0), (.2, 3)], mat("trunk", (.1, .07, .05), .9), (x, y, 0), 10); add("t", [((x + math.sin(a) * math.cos(b) * 3.5), y + math.sin(a) * math.sin(b) * 3.5, 6 + math.cos(a) * 3) for a in [pi * k / 8 for k in range(9)] for b in [2 * pi * k / 12 for k in range(12)]], [(p * 12 + q, p * 12 + (q + 1) % 12, p * 12 + 12 + (q + 1) % 12, p * 12 + 12 + q) for p in range(8) for q in range(12)], mat("leaf", (.05, .1, .02), .7), True); P = [Vector((x + .28 * math.cos(k * .9), y + .28 * math.sin(k * .9), .2 + k * .035)) for k in range(80)]
        else:
            rz = R.uniform(0, 6.28); inst(o, (x, y, -.1), rz, s); P = []
            if i < 14:   # fairy lights wound round the trunk: points of the scan itself
                me = o.data; idx = {k for k, mt in enumerate(me.materials) if mt and not any(w in mt.name.lower() for w in ("leaf", "leaves", "flower"))}; vs = set()
                for p in me.polygons:
                    if p.material_index in idx and .3 < p.center.z < 5.6 and p.center.xy.length < 2.6: vs.add(p.vertices[0])
                vs = sorted(vs); mw = Matrix.Translation((x, y, -.1)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(s, 4)
                if vs: P = [mw @ (me.vertices[k].co + me.vertices[k].normal * .025) for k in (vs[R.randrange(len(vs))] for _ in range(230 if y < 40 else 120))]
        if i < 14: bulbs += P
        if i < 14: spot((x * .93, y - 1.2, .15), (x, y, 6), 420, (1, .64, .34), 70, "house", .06)
    v, f = [], []
    for p in bulbs:
        b = len(v); r = .013; v += [tuple(p + Vector(d) * r) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]; f += [(b + a, b + c, b + d) for a, c, d in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    o = add("fairy", v, f, mat("fairy", (1, .7, .4), emit=(1, .56, .2), power=420)); o.lightgroup = "strings"; log("fairy", len(bulbs))
    for s in (-1, 1):
        for k in range(46):
            q = (s1 if k % 3 else s2)
            if q: inst(q, (s * (12.6 + R.uniform(-.3, .3) + (.6 if k > 30 else 0)), 5 + k * 1.05, -.02), R.uniform(0, 6.28), R.uniform(.8, 1.15))
def bounds():
    """The garden wall: closes the view under the trees, washed by small lamps."""
    pl = mat("gwall", (.62, .47, .34), .88, tex="white_plaster_02", ts=.3, tint=.8); tr = mat("trim", (.80, .66, .50), .7, bump=.2, bs=30)
    for x0, x1, y0, y1 in ((-34.4, -34, -12, 78), (34, 34.4, -12, 78), (-60, 60, 77.6, 78), (-34, -25, 63, 63.4), (25, 34, 63, 63.4)):
        box(x0, x1, y0, y1, 0, 3.0, pl, .02); box(x0 - .1, x1 + .1, y0 - .1, y1 + .1, 3.0, 3.16, tr, .03)
    for s in (-1, 1):
        for i in range(9): spot((s * 33.1, 6 + 7 * i, .1), (s * 34, 6 + 7 * i, 3), 90, (1, .62, .32), 80, "house", .05)
        spot((s * 29.5, 61.6, .1), (s * 29.5, 63, 3), 120, (1, .62, .32), 100, "house", .05)
def strings():
    """Bulbs on wires, across and across, over the lawn."""
    wire = mat("wire", (.012, .012, .012), .6); pole = mat("pole", (.05, .04, .035), .45, .6); w, g, caps = [], [], []; posts = [(s * 11.2, y) for y in (6, 13.5, 21, 28.5, 36) for s in (-1, 1)]
    for x, y in posts: tube([(x, y, 0), (x, y, 5.6)], .045, pole, 12); turn([(.16, 0), (.16, .03), (.06, .08)], pole, (x, y, 0), 16)
    L = [((-11.2, a, 5.55), (11.2, b, 5.55)) for a, b in ((6, 6), (6, 13.5), (13.5, 6), (13.5, 13.5), (13.5, 21), (21, 13.5), (21, 21), (21, 28.5), (28.5, 21), (28.5, 28.5), (28.5, 36), (36, 28.5), (36, 36))]
    for p, q in L:
        c = sag(p, q, 1.0, 26); w.append(tubev(c, .006, 5)); n = 30
        for i in range(1, n):
            t = i / n * 26; j = min(25, int(t)); b = c[j].lerp(c[j + 1], t - j) - Vector((0, 0, .055))
            caps.append(tubev([b + Vector((0, 0, .055)), b + Vector((0, 0, .02))], .012, 6)); k = 10; prof = [(.012, .02), (.024, .0), (.029, -.022), (.022, -.045), (.004, -.056)]
            g.append(([(b.x + r * math.cos(2 * pi * a / k), b.y + r * math.sin(2 * pi * a / k), b.z + z) for r, z in prof for a in range(k)], [(e * k + a, e * k + (a + 1) % k, (e + 1) * k + (a + 1) % k, (e + 1) * k + a) for e in range(4) for a in range(k)]))
    merge("wires", w, wire); merge("caps", caps, wire); o = merge("bulbs", g, mat("bulb", (1, .8, .5), emit=(1, .58, .24), power=250)); o.lightgroup = "strings"
def diyas(far=24):
    """Brass lanterns and clay lamps along the path."""
    la = scan("brass_diya_lantern", None); clay = mat("clay", (.38, .13, .05), .85, bump=.3, bs=90); oil = mat("oil", (.25, .12, .02), .1); fl = mat("flame", (1, .5, .1), emit=(1, .42, .09), power=520)
    dy = turn([(.0, .0), (.022, .0), (.036, .012), (.043, .026), (.04, .028), (.034, .02), (.0, .018)], clay, k=20, link=False); wick = turn([(.0001, 0), (.0042, .006), (.0052, .013), (.003, .024), (.0004, .036)], fl, k=10, link=False); wick.lightgroup = "diya"; E = (1, .5, .17)
    for i in range(int(far / 1.6) + 4):
        y = -3.4 + 1.6 * i
        for s in (-1, 1):
            x = s * 1.62 + R.uniform(-.03, .03)
            if i % 2 == 0:
                body(x, y); inst(wick, (x, y, .13), 0, 1.7); point((x, y, .17), 5.5, E, .02, "diya")
            for k in range(3):
                a, b = x - s * .27 + R.uniform(-.03, .03), y + .35 + k * .42 + R.uniform(-.05, .05); inst(dy, (a, b, .035 if abs(a) < 1.25 else .06), R.uniform(0, 6), 1.25); inst(wick, (a + .035, b, .1), 0, 1.15); point((a + .035, b, .13), .8, E, .012, "diya")
def body(x, y):
    """A small brass lantern: base, four posts, glass, roof, ring."""
    br = mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120); gl = glass(); q = lambda p, h, k=12: turn(p, br, (x, y, h), k)
    q([(.1, .0), (.1, .018), (.085, .03), (.075, .03)], .035, 24)
    for a in range(6): tube([(x + .078 * math.cos(a * pi / 3), y + .078 * math.sin(a * pi / 3), .06), (x + .078 * math.cos(a * pi / 3), y + .078 * math.sin(a * pi / 3), .3)], .005, br, 6)
    turn([(.071, .06), (.071, .3)], gl, (x, y, 0), 6); q([(.095, .3), (.092, .312), (.06, .345), (.03, .37), (.026, .385), (.012, .395), (.012, .41)], 0, 24); q([(.02, .0), (.03, .03), (.028, .05), (.02, .055)], .06, 16)
    tube([(x + .035 * math.cos(t), y, .44 + .035 * math.sin(t)) for t in [2 * pi * k / 14 for k in range(15)]], .0035, br, 6)
def glass():
    if "glass" in M: return M["glass"]
    m = bpy.data.materials.new("glass"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); o = n.new("ShaderNodeOutputMaterial"); mx = n.new("ShaderNodeMixShader"); fr = n.new("ShaderNodeFresnel"); t = n.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.95, .93, .88, 1); g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .03
    l.new(fr.outputs[0], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); M["glass"] = m; return m

# ---------- furniture
def chiavari():
    """The gold bamboo-style chair of every Indian reception."""
    g = mat("gold", (.72, .47, .17), .3, .85, coat=.3); P = []; rod = lambda a, b, r=.0125: P.append(tubev([a, b], r, 10))
    for s in (-1, 1):
        rod((s * .19, -.2, 0), (s * .185, -.19, .445)); P.append(tubev([(s * .175, .2, 0), (s * .175, .185, .45), (s * .172, .215, .7), (s * .165, .265, .915)], .0125, 10))
        for z in (.13, .25): rod((s * .188, -.195, z), (s * .176, .195, z), .008)
        for z in (.03, .09, .2, .32): P.append(tubev([(s * .19, -.199, z), (s * .19, -.199, z + .012)], .0165, 10))
    for z in (.15, .27): rod((-.188, -.195, z), (.188, -.195, z), .008); rod((-.176, .195, z), (.176, .195, z), .008)
    for z, y in ((.56, .197), (.62, .204), (.85, .248), (.905, .262)): rod((-.17, y, z), (.17, y, z), .0095)
    for i in range(7): x = -.129 + .043 * i; rod((x, .205, .62), (x, .247, .85), .0065)
    for a, b in (((-.19, -.2, .445), (.19, -.2, .445)), ((-.176, .19, .45), (.176, .19, .45)), ((-.19, -.2, .445), (-.176, .19, .45)), ((.19, -.2, .445), (.176, .19, .45))): rod(a, b, .014)
    o = merge("chair", P, g, link=False)
    def cush():
        v = []; n = 10
        for j in range(n + 1):
            for i in range(n + 1): u, w = i / n * 2 - 1, j / n * 2 - 1; e = (1 - u ** 6) * (1 - w ** 6); v.append((u * (.185 - .008 * (w + 1)), w * .195, .455 + .045 * e ** .5))
        return v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    c = merge("cush", [cush()], mat("ivory", (.78, .72, .6), .8, sheen=.4), link=False); bm = bmesh.new(); bm.from_mesh(o.data); a = len(bm.faces); bm.from_mesh(c.data); bm.faces.ensure_lookup_table()
    for f in bm.faces[a:]: f.material_index = 1
    bm.to_mesh(o.data); bm.free(); o.data.materials.append(M["ivory"]); return o
def table(m, r=.9, h=.76):
    """Round table, cloth to the grass, with a low arrangement and candles."""
    v = []; k = 160; rows = [(0, h), (r * .6, h), (r * .97, h), (r, h - .006), (r + .008, h - .03)] + [(r + .01 + .1 * t, h - .03 - (h - .04) * t) for t in (.12, .3, .5, .75, 1)]
    for e, (q, z) in enumerate(rows):
        d = max(0, e - 3) / 6
        for i in range(k): a = 2 * pi * i / k; w = 1 + d * .075 * math.sin(a * 17 + .7 * math.sin(a * 3)) + d * .02 * math.sin(a * 41); v.append((q * w * math.cos(a), q * w * math.sin(a), max(z, .012)))
    return add("table", v, [(e * k + i, e * k + (i + 1) % k, (e + 1) * k + (i + 1) % k, (e + 1) * k + i) for e in range(len(rows) - 1) for i in range(k)], m, True, 3., False)
def dressing():
    """What stands on a table: flowers in a brass bowl, glasses, plates, three candles."""
    pt = [turn([(.0, .0), (.07, .0), (.05, .02), (.09, .06), (.13, .1), (.125, .1), (.0, .08)], mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120), k=28, link=False)]
    for k, n in (("mari", 26), ("jas", 22), ("rose", 16)): pt.append(merge("fl", [place(blossom("full", R.uniform(.03, .045)), (Vector((R.gauss(0, 1), R.gauss(0, 1), abs(R.gauss(0, .9)))).normalized() * R.uniform(.1, .155)) + Vector((0, 0, .1)), rq()) for _ in range(n)], fmat(k), False, link=False))
    pl, gl = [], []
    for i in range(10):
        a = 2 * pi * i / 10; c = Vector((.68 * math.cos(a), .68 * math.sin(a), 0)); K = 20
        for prof, L, o in (([(.0, .004), (.08, .004), (.13, .016), (.132, .019), (.08, .009), (.0, .008)], pl, 0), ([(.0, .003), (.032, .003), (.004, .01), (.004, .08), (.03, .11), (.036, .16), (.031, .2)], gl, .24)):
            q = c + Vector((-math.sin(a) * o * .8 - math.cos(a) * o * .55, math.cos(a) * o * .8 - math.sin(a) * o * .55, 0)); L.append(([(q.x + r * math.cos(2 * pi * j / K), q.y + r * math.sin(2 * pi * j / K), z) for r, z in prof for j in range(K)], [(e * K + j, e * K + (j + 1) % K, (e + 1) * K + (j + 1) % K, (e + 1) * K + j) for e in range(len(prof) - 1) for j in range(K)]))
    pt += [merge("plates", pl, mat("china", (.8, .78, .74), .15, coat=.6), link=False), merge("glasses", gl, glass(), link=False)]; return pt
def candle_set():
    w = mat("wax", (.85, .75, .58), .5); f = M.get("flame") or mat("flame", (1, .5, .1), emit=(1, .42, .09), power=520); P = [(.23, .05, .1), (-.1, .22, .07), (-.13, -.2, .12)]
    a = merge("candles", [([(x + .022 * math.cos(2 * pi * j / 14), y + .022 * math.sin(2 * pi * j / 14), z) for z in (0, h, h) for j in range(14)], [(j, (j + 1) % 14, 14 + (j + 1) % 14, 14 + j) for j in range(14)] + [tuple(range(14, 28))]) for x, y, h in P], w, link=False)
    b = merge("fl", [([(x + r * math.cos(2 * pi * j / 8), y + r * math.sin(2 * pi * j / 8), h + z) for r, z in ((.0005, .006), (.0048, .013), (.0055, .021), (.0005, .044)) for j in range(8)], [(e * 8 + j, e * 8 + (j + 1) % 8, (e + 1) * 8 + (j + 1) % 8, (e + 1) * 8 + j) for e in range(3) for j in range(8)]) for x, y, h in P], f, link=False); b.lightgroup = "diya"; return a, b
def rounds(n, y0=9.0, reach=9.4, pts=None):
    """Round tables of ten on both sides of the path, nearest first, or wherever pts says."""
    cl = table(mat("damask", (.8, .74, .64), .75, sheen=.5, bump=.12, bs=500)); ch = chiavari(); dr = dressing(); ca, fl = candle_set(); T = n // 10; row = 0; given = pts is not None; pts = pts or []
    while not given and len(pts) < T and row < 11:
        y = y0 + row * 2.85; xs = [2.95 + 2.95 * k for k in range(3)]
        if row % 2: xs = [x + .55 for x in xs]
        for x in xs:
            for s in (-1, 1):
                if len(pts) < T and abs(x) < reach + .6: pts.append((s * x + R.uniform(-.1, .1), y + R.uniform(-.12, .12)))
        row += 1
    for x, y in pts:
        rz = R.uniform(0, 6.28); inst(cl, (x, y, 0), rz); [inst(d, (x, y, .764), rz) for d in dr]; inst(ca, (x, y, .764), rz); inst(fl, (x, y, .764), rz); point((x, y, .98), 2.6, (1, .52, .2), .04, "diya")
        for i in range(10): a = rz + 2 * pi * i / 10 + R.uniform(-.05, .05); q = 1.28 + R.uniform(-.05, .07); inst(ch, (x + q * math.cos(a), y + q * math.sin(a), 0), a - pi / 2 + R.uniform(-.12, .12))
    log("tables", len(pts))
LAST = []
def rows(n, y1, near=5.5, aisle=1.9, wide=17, board=None, flank=False):
    """Rows of chairs facing the far end, filling from the front."""
    ch = chiavari(); k = 0; r = 0
    for f in range(8 if flank else 0):   # beside the dance floor
        for i in range(10):
            for s in (-1, 1):
                if k < n: inst(ch, (s * (5.25 + i * .56) + R.uniform(-.02, .02), 19.6 - f * .95 + R.uniform(-.03, .03), 0), pi + R.uniform(-.05, .05) - s * .22); k += 1
    while k < n:
        y = y1 - r * .95
        if y < near: break
        for i in range(wide):
            for s in (-1, 1):
                if k < n and board and s < 0 and y < board[1] + .9 and abs(-(aisle + .27 + i * .56) - board[0]) < 1.0 and y > board[1] - 3.2: continue
                if k < n: P0 = (s * (aisle + .27 + i * .56 + (.25 if i > 6 else 0)), y); LAST[:] = [P0] if i == 1 and s > 0 else LAST; inst(ch, (s * (aisle + .27 + i * .56 + (.25 if i > 6 else 0)) + R.uniform(-.015, .015), y + R.uniform(-.03, .03), 0), pi + R.uniform(-.05, .05) - s * .10); k += 1
        r += 1
    log("chairs", k)
def dhol(x, y, z, rz=.4):
    b = mat("shell", (.42, .1, .03), .35, coat=.6, bump=.1, bs=20); sk = mat("skin", (.78, .68, .5), .6); rp = mat("rope", (.75, .68, .5), .9); L = .3; c = Matrix.Translation((x, y, z + .2)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(pi / 2, 4, "Y")
    a = turn([(.155, -L), (.175, -L + .08), (.19, 0), (.18, L - .08), (.165, L)], b, k=40); a.matrix_world = c
    for s in (-1, 1): q = turn([(.0, 0), (.162, 0), (.176, .008), (.176, .05), (.165, .05)], sk, k=40); q.matrix_world = c @ Matrix.Translation((0, 0, s * L)) @ (Matrix.Rotation(pi, 4, "X") if s > 0 else Matrix())
    P = []
    for i in range(24): p = i * pi / 12; P.append(tubev([(.186 * math.cos(p), .186 * math.sin(p), -L + .02), (.2 * math.cos(p + pi / 24), .2 * math.sin(p + pi / 24), 0), (.186 * math.cos(p + pi / 12), .186 * math.sin(p + pi / 12), L - .02)], .0045, 6))
    q = merge("rope", P, rp); q.matrix_world = c

# ---------- the four functions
def platform(w, d, h, y, m): box(-w / 2, w / 2, y, y + d, 0, h, m, .02); [box(-1.6, 1.6, y - .34 * (i + 1), y - .34 * i, 0, h - h / 3 * (i + 1), m, .015) for i in range(2)]
def curtain(k):
    c = {"ivory": (.80, .73, .62), "rani": (.55, .02, .16), "leaf": (.02, .16, .09), "gold": (.72, .42, .08), "haldi": (.88, .50, .04), "blush": (.72, .42, .36)}[k]; return mat("cl" + k, c, .7, trans=.3, sheen=.5)
def mandap(y=19.4, w=6.4, fire=True):
    pl = mat("dais", (.62, .5, .38), .6, tex="red_sandstone_pavement", ts=.5, tint=1.1); platform(w + 1.6, w + 1.2, .42, y - .6, pl); h = 4.3; wood = mat("post", (.6, .42, .2), .4, .5); st = [strand("mari", 1.25, name="s0"), strand("mariy", 1.05, name="s1"), strand("jas", 1.45, .02, .034, "s2"), strand("mari", .85, alt="jas", name="s3")]
    for sx in (-1, 1):
        for y1 in (y + .1, y + w - .5):
            x = sx * w / 2; tube([(x, y1, .42), (x, y1, .42 + h)], .07, wood, 16); garland([Vector((x + .13 * math.cos(t * 1.0), y1 + .13 * math.sin(t * 1.0), .5 + t * .052)) for t in range(int((h - .1) / .052))], "mari", .045, .06, "jas")
            for e in range(3): s = [.21, .16, .12][e]; turn([(.02, 0), (s * .7, 0), (s, s * .55), (s * .9, s), (s * .5, s * 1.25), (s * .55, s * 1.35), (s * .7, s * 1.4)], mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120), (x + sx * .42, y1 - .1, .42 + [0, .29, .51][e]), 28)
    top = .42 + h
    for a, b in (((-w / 2, y + .1), (w / 2, y + .1)), ((-w / 2, y + w - .5), (w / 2, y + w - .5)), ((-w / 2, y + .1), (-w / 2, y + w - .5)), ((w / 2, y + .1), (w / 2, y + w - .5))):
        p, q = Vector((*a, top)), Vector((*b, top)); tube([p, q], .05, wood, 12); garland([p, q], "mariy", .055, .05, "mari"); garland([p + Vector((0, 0, .07)), q + Vector((0, 0, .07))], "jas", .04, .045); garland(sag(p, q, .55), "mari", .045, .055, "jas"); n = int((q - p).length / .13)
        for i in range(n + 1):
            t = i / n; e = abs(t - .5) * 2; o = st[(i % 4)]; inst(o, p.lerp(q, t) - Vector((0, 0, .04)), R.uniform(0, 6), (1, 1, .35 + .75 * e ** 1.6))
    sheet((-w / 2, y + .1, top + .02), (w / 2, y + .1, top + .02), (-w / 2, y + w - .5, top + .02), (w / 2, y + w - .5, top + .02), curtain("ivory"), 7, .06, .35)
    for sx in (-1, 1): sheet((sx * w / 2, y + w - .55, top), (sx * (w / 2 - 1.7), y + w - .55, top), (sx * w / 2, y + w - .55, .45), (sx * (w / 2 - .55), y + w - .55, .45), curtain("ivory"), 6, .06, seed=sx)
    for x in (-1.15, -.4, .4, 1.15): box(x - .3, x + .3, y + 3.4, y + 3.95, .42, .62, mat("velvet", (.36, .012, .03), .7, sheen=1.), .05)
    warm = (1, .66, .36)
    for sx in (-1, 1): spot((sx * (w / 2 + 2.4), y - 3.2, .1), (sx * 1.2, y + 2, 3.2), 900, warm, 52, "stage"); area((sx * 1.6, y + 2.4, top - .25), (sx * 1.2, y + 2.4, 0), 70, warm, 1, 1, "stage")
    if fire:
        cx, cy = 0, y + 2.1; br = mat("brick", (.33, .12, .06), .9, bump=.4, bs=60)
        for z, s in ((.42, .5), (.53, .42), (.64, .36)): [box(cx + a, cx + b, cy + c, cy + d, z, z + .11, br, .008) for a, b, c, d in ((-s, s, -s, -s + .11), (-s, s, s - .11, s), (-s, -s + .11, -s, s), (s - .11, s, -s, s))]
        P = []
        for i in range(15):
            a, r0, H = R.uniform(0, 6.28), R.uniform(0, .17), R.uniform(.25, .72); x, yy = cx + r0 * math.cos(a), cy + r0 * math.sin(a); K = 8; pr = [(.03, 0), (.055, .16), (.045, .4), (.022, .72), (.001, 1)]
            P.append(([(x + r * (.7 + H) * math.cos(2 * pi * j / K) + .06 * noise.noise((z * 2, i, 1)) * z * 3, yy + r * (.7 + H) * math.sin(2 * pi * j / K) + .06 * noise.noise((z * 2, i, 5)) * z * 3, .62 + z * H) for r, z in pr for j in range(K)], [(e * K + j, e * K + (j + 1) % K, (e + 1) * K + (j + 1) % K, (e + 1) * K + j) for e in range(4) for j in range(K)]))
        o = merge("fire", P, mat("fire", (1, .4, .05), emit=(1, .30, .035), power=60)); o.lightgroup = "stage"; point((cx, cy, 1.05), 160, (1, .43, .12), .16, "stage")
        [tube([(cx + R.uniform(-.25, .25), cy + R.uniform(-.25, .25), .6), (cx + R.uniform(-.2, .2), cy + R.uniform(-.2, .2), .8)], .02, mat("log", (.04, .025, .02), .95), 7) for _ in range(9)]
def stage(y=21.5):
    dk = mat("deck", (.03, .028, .028), .28, coat=.5); platform(13, 6, .8, y, dk); W = 6.6; H = 5.6
    for i in range(6): x0 = -W + 2.2 * i; sheet((x0, y + 5.6, H), (x0 + 2.2, y + 5.6, H), (x0, y + 5.6, .8), (x0 + 2.2, y + 5.6, .8), curtain("rani" if i % 2 else "gold"), 5, .07, seed=i)
    sheet((-W, y + 5.4, H + .1), (W, y + 5.4, H + .1), (-W, y + 5.4, H - .9), (W, y + 5.4, H - .9), curtain("rani"), 16, .08); st = strand("mari", 2.3, .036, .058, "l0", "mariy"); s2 = strand("jas", 2.6, .022, .036, "l1")
    for i in range(61): x = -4.8 + 9.6 * i / 60; inst(s2 if i % 3 == 2 else st, (x, y + 5.15, H - .15), R.uniform(0, 6), (1, 1, .55 + .7 * abs(x / 4.8) ** 1.5))
    garland([Vector((-W, y + 5.15, H)), Vector((W, y + 5.15, H))], "mariy", .07, .055, "mari"); tr = mat("truss", (.35, .35, .36), .35, 1.)
    for s in (-1, 1):   # truss, lights, speakers
        for a, b in ((-.13, -.13), (.13, -.13), (.13, .13), (-.13, .13)): tube([(s * 7.2 + a, y + .5 + b, 0), (s * 7.2 + a, y + .5 + b, 6.2)], .025, tr, 8); tube([(-7.2, y + .5 + b, 6.2 + a), (7.2, y + .5 + b, 6.2 + a)], .025, tr, 8) if s > 0 else None
        for k in range(20): z = .3 * k; tube([(s * 7.2 - .13, y + .37, z), (s * 7.2 + .13, y + .37, z + .3)], .012, tr, 6)
        bk = mat("speaker", (.012, .012, .013), .6, bump=.3, bs=500)
        for z in (0, .75, 1.5): box(s * 8.6 - .42, s * 8.6 + .42, y - .4, y + .4, z, z + .73, bk, .02); [turn([(.0, 0), (.09, .02), (.27, .07), (.31, .07), (.31, .09)], mat("cone", (.03, .03, .032), .5), k=32).__setattr__("matrix_world", Matrix.Translation((s * 8.6, y - .41, z + .37)) @ Matrix.Rotation(pi / 2, 4, "X")) for _ in (0,)]
    for i in range(48): x = -7 + 14 * i / 47; tube([(x, y + .37, 6.07), (x + .3, y + .37, 6.33)], .01, tr, 5)
    for i in range(9): x = -6 + 1.5 * i; turn([(.05, 0), (.09, .05), (.1, .3), (.07, .34)], mat("can", (.02, .02, .02), .5), (x, y + .5, 5.75), 14); spot((x, y + .5, 5.78), (x * .75, y + 5, 2.4), 900, (1, 1, 1), 44, "stage")
    for i in range(7): x = -5.4 + 1.8 * i; spot((x, y + 5.0, .86), (x, y + 5.7, 5), 260, (1, 1, 1), 60, "stage")
    for i, x in enumerate((-7.2, 7.2)): spot((x * .9, y + .4, 6.0), (0, y - 5, 0), 1500, (1, 1, 1), 60, "stage")
    fb, fw = mat("fblack", (.012, .012, .014), .08, coat=1), mat("fwhite", (.72, .7, .66), .1, coat=1)   # dance floor
    for i in range(9):
        for j in range(8): box(-4.5 + i, -3.5 + i, y - 9.4 + j, y - 8.4 + j, 0, .05, fw if (i + j) % 2 else fb, .004)
    turn([(.2, .8), (.2, .83), (.03, .85), (.03, 1.25), (.2, 1.28), (.2, 1.33)], mat("stool", (.2, .1, .05), .5), (-2.2, y + 1.6, 0), 24); dhol(-2.2, y + 1.6, 1.33)
    for x in (1.0, 2.6): tube([(x, y + 1.3, .8), (x, y + 1.3, 2.25)], .012, mat("stand", (.03, .03, .03), .4, .8), 8); turn([(.13, .8), (.13, .82), (.02, .83)], M["stand"], (x, y + 1.3, 0), 20); turn([(.012, 0), (.016, .1), (.026, .13), (.026, .17), (.01, .19)], M["stand"], (x, y + 1.3, 2.22), 14)
def haldi(n, y=13.8):
    """Low seating, marigold and a swing, in the late sun."""
    st = [strand("mari", 1.9, name="h0"), strand("mariy", 1.6, name="h1"), strand("mari", 2.3, alt="mariy", name="h2"), strand("jas", 1.7, .02, .034, "h3")]; wood = mat("post2", (.42, .24, .1), .5, bump=.2, bs=30); pts = [(-4.2, y), (4.2, y), (-4.2, y + 4.4), (4.2, y + 4.4)]; H = 3.9
    for x, yy in pts: tube([(x, yy, 0), (x, yy, H)], .06, wood, 14); garland([Vector((x + .1 * math.cos(t), yy + .1 * math.sin(t), .05 + t * .05)) for t in range(76)], "mariy", .04, .055, "mari")
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)): p, q = Vector((*pts[a], H)), Vector((*pts[b], H)); tube([p, q], .05, wood, 12); garland([p, q], "mari", .05, .05); garland(sag(p, q, .6), "mariy", .042, .055, "mari")
    for i in range(66): x = -4.1 + 8.2 * i / 65; inst(st[i % 4], (x, y + 4.4, H - .05), R.uniform(0, 6), (1, 1, .55 + .9 * abs(x / 4.1) ** 1.7)); inst(st[(i + 1) % 3], (x, y, H - .05), R.uniform(0, 6), (1, 1, .1 + .62 * abs(x / 4.1) ** 2.4))
    for i in range(5): x = -4 + 1.6 * i; sheet((x, y, H + .02), (x + 1.55, y, H + .02), (x, y + 4.4, H + .02), (x + 1.55, y + 4.4, H + .02), curtain(("haldi", "ivory", "rani", "ivory", "haldi")[i]), 2, .05, .12, 24, 40, seed=i)
    box(-1.0, 1.0, y + 1.9, y + 2.55, .52, .6, wood, .015)   # the swing
    for sx in (-1, 1): tube([(sx * .92, y + 2.22, .6), (sx * .92, y + 2.22, H)], .012, mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120), 8); garland([Vector((sx * .92, y + 2.22, .6 + .06 * k)) for k in range(54)], "mari", .036, .055, "jas")
    mt = mat("gadda", (.84, .8, .7), .85, sheen=.4, bump=.15, bs=90); tb = [mat("t1", (.86, .47, .03), .7, sheen=.6), mat("t2", (.58, .02, .14), .7, sheen=.6), mat("t3", (.02, .22, .16), .7, sheen=.6)]
    box(-.85, .85, y + 1.95, y + 2.5, .6, .69, mt, .04)
    for i in range(7): x0 = -4.1 + 8.2 * i / 7; sheet((x0, y + 4.55, H), (x0 + 8.2 / 7, y + 4.55, H), (x0, y + 4.55, .04), (x0 + 8.2 / 7, y + 4.55, .04), curtain(("haldi", "ivory")[i % 2]), 4, .06, 0, 40, 14, seed=i)
    for i, (a, b) in enumerate(((6, 6), (6, 13.5), (13.5, 6), (13.5, 13.5), (13.5, 21), (21, 13.5))):   # dupattas slung from pole to pole
        p, q, w = Vector((-11.2, a, 5.3)), Vector((11.2, b, 5.3)), Vector((0, .55, 0)); sheet(p - w, q - w, p + w, q + w, curtain(("haldi", "rani", "ivory")[i % 3]), 26, .05, 1.15, 160, 8, seed=i)
def haldi_guests(n, bd, y=13.8):
    """Gaddas for five on a striped dhurrie, then round tables as the family grows."""
    mt = mat("gadda", (.84, .8, .7), .85, sheen=.4, bump=.15, bs=90); tb = [mat("t1", (.86, .47, .03), .7, sheen=.6), mat("t2", (.58, .02, .14), .7, sheen=.6), mat("t3", (.02, .22, .16), .7, sheen=.6)]
    deep = {150: 3, 300: 6, 600: 6}.get(n, 3); front = y - 1.4 - (deep - 1) * 1.5 - 1.05; stripe = [("r1", (.82, .74, .6)), ("r2", (.70, .30, .03)), ("r1", 0), ("r3", (.50, .03, .10)), ("r1", 0), ("r4", (.06, .22, .20))]
    for i in range(int((y - .5 - front) / .22)): nm, c = stripe[i % 6]; box(-9.2, 9.2, front + .22 * i, front + .22 * i + .22, .036, .05, mat(nm, c or (.8, .7, .5), .95, bump=.25, bs=160), 0, "dhurrie")
    k = 0
    for r in range(deep):
        for i in range(5):
            for sx in (-1, 1):
                x, yy = sx * (2.35 + 1.62 * i), y - 1.4 - r * 1.5
                if x < 0 and abs(x - bd[0]) < 1.15 and yy < bd[1] + 1.3: continue
                box(x - .74, x + .74, yy - .5, yy + .45, .05, .17, mt, .045, "gadda"); q = turn([(.0, -.33), (.085, -.33), (.1, -.3), (.105, 0), (.1, .3), (.085, .33)], tb[(k + r) % 3], k=20); q.matrix_world = Matrix.Translation((x, yy + .34, .27)) @ Matrix.Rotation(pi / 2, 4, "Y"); q2 = add("cush", [(a * .2, b * .2, c * .06) for a, b, c in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (0, 0, 1), (0, 0, -1), (0, -.85, .6), (.85, 0, .6), (0, .85, .6), (-.85, 0, .6))], [(0, 6, 4, 9), (6, 1, 7, 4), (4, 7, 2, 8), (9, 4, 8, 3), (0, 3, 5), (3, 2, 5), (2, 1, 5), (1, 0, 5)], tb[(k + 1) % 3], True, 3.); s = q2.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2; q2.location = (x + R.uniform(-.4, .4), yy + .2, .25); q2.rotation_euler = (.5, 0, R.uniform(-.6, .6)); k += 1
    bw = lambda x, yy, s: (turn([(.0, .0), (.2 * s, .0), (.36 * s, .09 * s), (.42 * s, .16 * s), (.4 * s, .165 * s), (.3 * s, .09 * s), (0, .06 * s)], mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120), (x, yy, .05), 40), add("w", [(x + .37 * s * math.cos(a), yy + .37 * s * math.sin(a), .05 + .14 * s) for a in [2 * pi * j / 40 for j in range(40)]], [tuple(range(40))], mat("water", (.02, .03, .03), .02, coat=1)), [merge("fl", [place(blossom("full", R.uniform(.035, .055)), (x + r * math.cos(a), yy + r * math.sin(a), .07 + .14 * s), Vector((R.uniform(-.2, .2), R.uniform(-.2, .2), 1)).to_track_quat("Z", "Y")) for r, a in [(.34 * s * R.random() ** .5, R.uniform(0, 6.28)) for _ in range(int(34 * s))]], fmat(c), False) for c in ("mari", "mariy", "rose")])
    bw(-1.9, front - .25, 1.15); bw(1.95, front + .5, .9); bw(-2.9, y - .9, 1.); bw(2.9, y - .9, 1.)
    side = [(s * x, 14.2 + 2.95 * r) for r in range(11) for x in (6.6, 9.8) for s in (-1, 1)]
    near = [(s * x, yy) for yy in (6.3, 3.4) for x in (3.5, 6.5, 9.5) for s in (-1, 1)] + [(s * x, .6) for x in (3.6, 6.6) for s in (-1, 1)]
    near = [p for p in near if math.hypot(p[0] - bd[0], p[1] - bd[1]) > 1.9 and not (p[0] < 0 and p[1] < bd[1] and p[0] > -4)]
    more_tables({600: side[:23]}.get(n, near + side[:60 - len(near)] if n > 600 else []))
def more_tables(P):
    """Extra guests sit at round tables beside the canopy, and then in front of it."""
    if not P: return
    cl = table(mat("damask", (.8, .74, .64), .75, sheen=.5, bump=.12, bs=500)); ch = chiavari(); ov = turn([(.0, .77), (.62, .77), (.7, .765), (.8, .6)], curtain("haldi"), k=48, link=False); dr = dressing()
    for x, yy in P:
        inst(cl, (x, yy, 0), R.uniform(0, 6)); inst(ov, (x, yy, 0)); [inst(d, (x, yy, .772), .5) for d in dr]; a0 = R.uniform(0, 6)
        for i in range(10): a = a0 + 2 * pi * i / 10; inst(ch, (x + 1.3 * math.cos(a), yy + 1.3 * math.sin(a), 0), a - pi / 2 + R.uniform(-.1, .1))
    log("haldi tables", len(P))
def buffet(x, y0, y1, side):
    """The food line down one side."""
    n = int((y1 - y0) / 2.1); w = mat("damask", (.8, .74, .64), .75, sheen=.5, bump=.12, bs=500); s = mat("steelw", (.62, .6, .57), .22, 1.)
    for i in range(n):
        y = y0 + 2.1 * i; box(x - .42, x + .42, y, y + 2.04, .78, .81, w, .01); sheet((x - side * .43, y, .8), (x - side * .43, y + 2.04, .8), (x - side * .46, y, .01), (x - side * .46, y + 2.04, .01), w, 9, .025, seed=i)
        for k in range(2): yy = y + .5 + k * 1.02; box(x - .22, x + .22, yy - .32, yy + .32, .81, 1.0, s, .02); q = turn([(.0, .2), (.12, .185), (.21, .12), (.24, .0)], s, (x, yy, 1.0), 28); q.scale = (.95, 1.35, 1); tube([(x - side * .1, yy - .07, 1.2), (x - side * .1, yy, 1.24), (x - side * .1, yy + .07, 1.2)], .008, s, 6)
        point((x, y + 1, 2.2), 26, (1, .62, .32), .08, "house"); tube([(x + side * .5, y + 1, 0), (x + side * .5, y + 1, 2.5), (x, y + 1, 2.45)], .015, mat("pole", (.05, .04, .035), .45, .6), 8); turn([(.14, 0), (.13, .02), (.05, .12), (.02, .15)], mat("shade", (.55, .35, .12), .35, .9), (x, y + 1, 2.3), 24)
def reception_stage(y=24.5):
    pl = mat("dais2", (.7, .62, .5), .5, coat=.2); platform(11, 5, .5, y, pl); H = 5; W = 5.4
    for i in range(6): x0 = -W + 1.8 * i; sheet((x0, y + 4.7, H), (x0 + 1.8, y + 4.7, H), (x0, y + 4.7, .5), (x0 + 1.8, y + 4.7, .5), curtain("blush" if i in (0, 5) else "ivory"), 5, .07, seed=i + 2)
    P = {"jas": [], "rose": [], "mariy": []}   # a great ring of flowers
    for i in range(1500):
        a = R.uniform(-.35, pi + .35); r = 2.15 + R.gauss(0, .17); P[R.choices(list(P), (6, 3, 1.4))[0]].append(place(blossom("full", R.uniform(.05, .1)), (r * math.cos(a), y + 4.35 + R.uniform(-.2, .12), 1.75 + r * math.sin(a)), (Vector((math.cos(a) * .4, -1, math.sin(a) * .4)) + Vector((R.gauss(0, .4), 0, R.gauss(0, .4)))).to_track_quat("Z", "Y")))
    for k, v in P.items(): merge("ring", v, fmat(k), False)
    iv = mat("sofa", (.75, .66, .52), .75, sheen=.8); g = mat("gold", (.72, .47, .17), .3, .85, coat=.3); box(-1.15, 1.15, y + 2.4, y + 3.15, .78, .98, iv, .07); box(-1.2, 1.2, y + 3.05, y + 3.28, .85, 1.6, iv, .1)
    for s in (-1, 1): box(s * 1.2 - .1, s * 1.2 + .1, y + 2.4, y + 3.2, .7, 1.2, iv, .08); [tube([(s * 1.1, yy, .5), (s * 1.05, yy, .8)], .03, g, 10) for yy in (y + 2.5, y + 3.1)]
    warm = (1, .7, .42)
    for i in range(6): x = -4.5 + 1.8 * i; spot((x, y + 4.0, .56), (x, y + 4.8, 4.4), 300, warm, 62, "stage")
    for s in (-1, 1): spot((s * 6.5, y - 4, 4.8), (0, y + 3, 1.6), 1500, warm, 40, "stage"); tube([(s * 6.5, y - 4, 0), (s * 6.5, y - 4, 4.8)], .04, mat("pole", (.05, .04, .035), .45, .6), 10)
def shawl(x, y):
    """Someone left a shawl on a chair."""
    s = sheet((x - .15, y - .29, .93), (x + .13, y - .285, .93), (x - .17, y - .31, .3), (x + .1, y - .32, .38), curtain("rani"), 3, .018, 0, 40, 20, seed=4.); sheet((x - .15, y - .28, .935), (x + .13, y - .275, .935), (x - .15, y - .17, .55), (x + .13, y - .17, .5), curtain("rani"), 3, .015, 0, 40, 20, seed=4.)
def welcome(cam):
    """A board on an easel. The names are laid on it by the website."""
    x, y = (-1.12, 4.6) if cam == "p" else (-2.75, 5.3); w, h = (.62, .8) if cam == "p" else (.8, 1.0); z = .7; rz = .2; wd = mat("easel", (.2, .1, .045), .5, bump=.2, bs=40); mw = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(-.1, 4, "X")
    O = [box(-w / 2, w / 2, -.012, .012, z, z + h, mat("board", (.62, .55, .44), .9, bump=.12, bs=260), .004), box(-w / 2 - .06, w / 2 + .06, -.05, .03, z - .04, z, wd, .006)]
    for s in (-1, 1): O.append(tube([(s * (w / 2 - .02), .03, 0), (s * (w / 4), .03, z + h + .25)], .018, wd, 8))
    O.append(tube([(0, .6, 0), (0, .04, z + h + .1)], .016, wd, 8))
    for o in O: o.matrix_world = mw
    garland([mw @ Vector(p) for p in ((-w / 2 - .02, -.03, z + h * .55), (-w / 2 - .02, -.03, z + h), (-w * .1, -.03, z + h + .02))], "mari", .045, .04, "jas"); garland([mw @ Vector(p) for p in ((w / 2 + .02, -.03, z + h * .4), (w / 2 + .02, -.03, z), (w * .15, -.03, z - .02))], "mari", .042, .04, "jas")
    return [tuple(mw @ Vector(p)) for p in ((-w / 2 + .05, -.014, z + h - .06), (w / 2 - .05, -.014, z + h - .06), (w / 2 - .05, -.014, z + .05), (-w / 2 + .05, -.014, z + .05))]

def hall(n):
    """Where everyone goes when it rains: a pillared hall, open to the garden on both sides."""
    W, L, H = 9.6, 34, 6.2; pl = mat("plaster", (.86, .76, .62), .85, tex="white_plaster_02", ts=.25); tr = mat("trim", (.80, .66, .50), .7, bump=.2, bs=30); fl = mat("marble", (.62, .56, .48), .13, coat=.5, bump=.02, bs=8, tex="marble_01", ts=.4, tint=1.25)
    box(-W, W, -6, L, -.05, 0, fl, 0); n_a = 10; bw = 3.6
    for s in (-1, 1):
        o = wall([(-6, 0), (-6 + n_a * bw, 0), (-6 + n_a * bw, H), (-6, H)], [[(a - 6 + bw * (i + .5), b + .02) for a, b in arch(bw * .76, 4.4)] for i in range(n_a)], 0, .45, pl); o.rotation_euler = (pi / 2, 0, pi / 2); o.location = (s * W, 0, 0)
        for i in range(n_a + 1): turn([(.27, .0), (.27, .25), (.17, .4), (.15, 3.0), (.22, 3.2), (.27, 3.35), (.27, 3.5)], tr, (s * (W - .35), -6 + bw * i, 0), 20)
        box(s * (W - .3) - .2, s * (W - .3) + .2, -6, L, H - .35, H, tr, .03)
        for i in range(n_a):
            y = -6 + bw * (i + .5); [sheet((s * (W - .3), y + t * bw * .36, 4.5), (s * (W - .3), y + t * bw * .16, 4.5), (s * (W - .35), y + t * bw * .38, .03), (s * (W - .35), y + t * bw * .30, .03), curtain("ivory"), 4, .05, 0, 30, 12, seed=i) for t in (-1, 1)]; spot((s * (W - .6), y + bw / 2, .1), (s * W, y + bw / 2, 6), 90, (1, .62, .3), 44, "house")
    box(-W, W, L, L + .4, 0, H, pl, 0); box(-W, W, -6, L, H, H + .2, mat("ceil", (.72, .62, .5), .8), 0); [box(-W, W, -6 + bw * i - .16, -6 + bw * i + .16, H - .5, H, mat("beam", (.16, .08, .035), .5, bump=.3, bs=12), .02) for i in range(n_a + 1)]
    br = mat("brass", (.72, .45, .14), .27, 1, bump=.08, bs=120); g = []
    for k in range(5):   # rings of small lamps
        y = 5.5 + 5.6 * k; z = 4.3
        for R0, dz, m in ((1.25, 0, 22), (.75, .42, 14)):
            tube([(R0 * math.cos(t), y + R0 * math.sin(t), z + dz) for t in [2 * pi * i / 48 for i in range(49)]], .022, br, 8)
            for i in range(m): a = 2 * pi * i / m; c = Vector((R0 * math.cos(a), y + R0 * math.sin(a), z + dz + .03)); q = 10; pr = [(.012, 0), (.03, .03), (.036, .06), (.026, .1), (.003, .13)]; g.append(([(c.x + rr * math.cos(2 * pi * j / q), c.y + rr * math.sin(2 * pi * j / q), c.z + zz) for rr, zz in pr for j in range(q)], [(e * q + j, e * q + (j + 1) % q, (e + 1) * q + (j + 1) % q, (e + 1) * q + j) for e in range(4) for j in range(q)]))
        [tube([(1.25 * math.cos(a), y + 1.25 * math.sin(a), z), (0, y, z + 1.5)], .008, br, 5) for a in (0, 2.1, 4.2)]; tube([(0, y, z + 1.5), (0, y, H)], .014, br, 6); point((0, y, z + .35), 120, (1, .66, .36), .5, "strings")
    o = merge("bulbs", g, mat("bulb", (1, .8, .5), emit=(1, .58, .24), power=250)); o.lightgroup = "strings"
    petals(20); diyas(17); reception_stage(26); rounds({150: 150, 300: 300}.get(n, 340), 8.2, 6.4); buffet(-8.3, 9, 9 + 2.1 * 6, 1)
    global_garden(); sky("night")
def global_garden():
    g = mat("wetlawn", (.12, .2, .06), .35, tex="leafy_grass", ts=.42, tint=.8); add("lawn", [(-60, -30, -.12), (60, -30, -.12), (60, 90, -.12), (-60, 90, -.12)], [(0, 1, 2, 3)], g); jac = scan("jacaranda_tree", 11.5); s1 = scan("shrub_04", 1.1)
    for i in range(12):
        for s in (-1, 1):
            if jac: x, y = s * R.uniform(18, 27), -2 + 4 * i; inst(jac, (x, y, -.1), R.uniform(0, 6), R.uniform(.8, 1.1)); spot((x * .86, y, .1), (x, y, 6), 700, (1, .64, .34), 70, "house", .06)
            if s1: [inst(s1, (s * R.uniform(11.4, 12.6), -4 + 3 * i + j, -.1), R.uniform(0, 6), R.uniform(.9, 1.3)) for j in (0, 1.4)]

# ---------- natural light, camera, picture
def sky(kind):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]; w.lightgroup = "nat"
    f, st, rz, tint, sun = {"dusk": ("industrial_sunset_02_puresky", .5, 63, (1.12, .86, .86), None), "night": ("belfast_sunset_puresky", .03, 50, (.36, .56, 1.25), (-48, 40, .12, (.6, .75, 1))), "dawn": ("kiara_1_dawn", .16, 180, (.75, .85, 1.15), None), "day": ("evening_road_01_puresky", .55, 60, (1.05, .97, .88), (-72, 41, 6.5, (1, .80, .55)))}[kind]
    p = os.path.join(SC, "hdri", f + "_4k.hdr")
    if os.path.exists(p):
        t = n.new("ShaderNodeTexEnvironment"); t.image = img(p); mp = n.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = rad(rz); tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["Generated"], mp.inputs[0]); l.new(mp.outputs[0], t.inputs[0]); mu = n.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1; l.new(t.outputs[0], mu.inputs[6]); mu.inputs[7].default_value = (*tint, 1); l.new(mu.outputs[2], bg.inputs[0])
    else: bg.inputs[0].default_value = (.4, .45, .6, 1)
    bg.inputs[1].default_value = st
    if sun:
        L = bpy.data.lights.new("sun", "SUN"); L.energy = sun[2]; L.color = sun[3]; L.angle = rad(.9); o = bpy.data.objects.new("sun", L); az, el = rad(sun[0]), rad(sun[1]); d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.lightgroup = "nat"; col.objects.link(o)
def passing(t):
    """0 is a clear afternoon, .72 the sun has set, 1 is night."""
    w = sc.world; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]; k = min(1, t / .74); el = 41 * (1 - k) ** .9 - 3.2 * k; az = -72 + 62 * k; k2 = max(0, (t - .62) / .38)
    if "sk" not in n: a = n.new("ShaderNodeTexSky"); a.name = "sk"; a.sky_type = "MULTIPLE_SCATTERING"; a.sun_disc = False; a.aerosol_density = 1.6; m = n.new("ShaderNodeMix"); m.name = "mx"; m.data_type = "RGBA"; l.new(a.outputs[0], m.inputs[6]); m.inputs[7].default_value = (.012, .02, .055, 1); l.new(m.outputs[2], bg.inputs[0])
    n["sk"].sun_elevation = rad(max(el, -4)); n["sk"].sun_rotation = rad(az); n["mx"].inputs[0].default_value = min(1, k2) ** .8; bg.inputs[1].default_value = .11 + .16 * k * (1 - k2)
    o = bpy.data.objects["sun"]; d = Vector((math.sin(rad(az)) * math.cos(rad(el)), math.cos(rad(az)) * math.cos(rad(el)), math.sin(rad(el)))); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); f = max(0, min(1, (el + .5) / 14)); o.data.energy = 6.5 * f ** .7; o.data.color = (1, .55 + .27 * min(1, el / 40) if el > 0 else .5, .25 + .32 * min(1, max(el, 0) / 40))
def camera(k):
    c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); col.objects.link(o); sc.camera = o; c.clip_end = 400; loc, aim, fov = {"d": ((.0, -2.6, 1.72), (0, 20, 2.75), 62), "p": ((0, -4.2, 1.7), (0, 20, 2.35), 66)}[k]
    c.sensor_fit = "VERTICAL" if k == "p" else "HORIZONTAL"; c.angle = rad(fov); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); c.dof.use_dof = False; return o
def engine(q):
    sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = q["spp"]; c.use_adaptive_sampling = True; c.adaptive_threshold = q.get("noise", .02); c.use_denoising = False; c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_light_tree = True; c.blur_glossy = 1
    sc.render.resolution_x, sc.render.resolution_y = q["w"], q["h"]; sc.render.resolution_percentage = 100; sc.render.use_persistent_data = False
    if GPU:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; c.device = "GPU"
    vl = sc.view_layers[0]; [vl.lightgroups.add(name=g) for g in GROUPS if g not in vl.lightgroups]; vl.use_pass_z = True; vl.cycles.denoising_store_passes = True
def nodes(out):
    """Cleans each layer of noise on its own, then writes it as light, not as a picture."""
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = t; sc.render.use_compositing = True; n, l = t.nodes, t.links; rl = n.new("CompositorNodeRLayers"); names = [s.name for s in rl.outputs]
    fo = n.new("CompositorNodeOutputFile"); fo.directory = out; fo.file_name = "x"; fo.format.media_type = "MULTI_LAYER_IMAGE"; fo.format.color_depth = "16"; fo.format.exr_codec = "ZIP"
    for g in GROUPS:
        s = [x for x in names if x.lower().endswith("_" + g) or x == "Combined_" + g][0]; d = n.new("CompositorNodeDenoise"); l.new(rl.outputs[s], d.inputs["Image"]); l.new(rl.outputs["Denoising Albedo"], d.inputs["Albedo"]); l.new(rl.outputs["Denoising Normal"], d.inputs["Normal"]); fo.file_output_items.new("RGBA", g); l.new(d.outputs[0], fo.inputs[g])
    fo.file_output_items.new("FLOAT", "depth"); l.new(rl.outputs["Depth"], fo.inputs["depth"])
def dress(q):
    """Everything that stays the same whatever the number of guests."""
    k, cam = q["set"], q["cam"]
    if k == "hall": hall(q["guests"]); return welcome(cam)
    far = {"haldi": 8.2, "sangeet": 11.8, "pheras": 18, "reception": 23.6}.get(k, 24.6); LAST.clear(); ground(far); house(); trees(); bounds(); strings(); diyas(4.4 if k == "haldi" else far - .5); board = welcome(cam); sky({"dusk": "dusk", "night": "night", "pass": "day", "haldi": "day", "sangeet": "night", "pheras": "dawn", "reception": "night"}[k])
    {"haldi": lambda: haldi(0), "sangeet": stage, "pheras": mandap, "reception": reception_stage}.get(k, lambda: None)()
    return board
def guests(q):
    """Chairs and tables. Seats fill from the front towards the gate, so an empty lawn looks empty and a full one comes up to you."""
    k, n, cam = q["set"], q["guests"], q["cam"]; bd = (-1.12, 4.6) if cam == "p" else (-2.75, 5.3); R.seed(n); LAST.clear()
    if k == "haldi": haldi_guests(n, bd)
    if k == "sangeet": rows({150: 150, 300: 260, 600: 380}.get(n, 520), 11.6, .6, 1.75, 17, bd, True)
    if k == "pheras": rows({150: 150, 300: 300, 600: 440}.get(n, 560), 16.6, .4, 1.9, 17, bd)
    if k == "reception":
        T, cols, gap = {150: (15, 2, 2.95), 300: (30, 3, 2.85), 600: (48, 4, 2.75)}.get(n, (66, 4, 2.5)); P = []; r = 0
        while len(P) < T:
            for c in range(cols):
                for s in (-1, 1):
                    p = (s * (2.85 + 2.7 * c + (.35 if r % 2 else 0)) + R.uniform(-.08, .08), 21 - r * gap + R.uniform(-.1, .1))
                    if len(P) < T and not (math.hypot(p[0] - bd[0], p[1] - bd[1]) < 1.75 or (p[0] < 0 and p[1] < bd[1] and p[0] > -3.6)): P.append(p)
            r += 1
        rounds(0, pts=P); x = 11.2 if n < 600 else 12.7; [buffet(s * x, 12, 12 + 2.1 * {150: 3, 300: 4, 600: 6}.get(n, 7), -s) for s in ((1,) if n < 300 else (-1, 1))]
    if LAST and k in ("sangeet", "pheras"): shawl(*LAST[0])
if __name__ == "__main__":
    base, board, before = None, None, set()
    for q in json.load(open(ARG[0] if os.path.isabs(ARG[0]) else os.path.join(D, ARG[0]))):
        T0 = time.time(); key = (q["set"], q["cam"])
        if key != base or q["set"] in ("hall", "pass"): reset(); board = dress(q); base = key; before = set(o.name for o in bpy.data.objects)
        else: [bpy.data.objects.remove(o) for o in [o for o in bpy.data.objects if o.name not in before]]
        guests(q); cam = camera(q["cam"]); engine(q); name = q["out"]; tmp = os.path.join(OUT, "exr", name); os.makedirs(tmp, exist_ok=True); nodes(tmp + os.sep)
        from bpy_extras.object_utils import world_to_camera_view as W2; bpy.context.view_layer.update(); at = [[round(a, 5) for a in W2(sc, cam, Vector(p))[:2]] for p in board]
        log("scene", name, "objects", len(bpy.data.objects))
        if "frames" in q:
            sc.render.use_compositing = False; sc.cycles.use_denoising = True; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = "OPEN_EXR"; sc.view_settings.view_transform = "Standard"; [o.__setattr__("hide_render", True) for o in list(bpy.data.objects) if o.lightgroup in ("strings", "diya", "stage", "house")]
            for i in range(q["frames"]): passing(i / (q["frames"] - 1)); sc.render.filepath = os.path.join(tmp, f"f{i:03d}.exr"); bpy.ops.render.render(write_still=True); log("frame", i)
            json.dump({"board": at}, open(os.path.join(OUT, name + ".json"), "w")); continue
        sc.render.filepath = os.path.join(tmp, "c.png"); bpy.ops.render.render(write_still=False); json.dump({"board": at}, open(os.path.join(OUT, name + ".json"), "w")); log("done", name, os.listdir(tmp))

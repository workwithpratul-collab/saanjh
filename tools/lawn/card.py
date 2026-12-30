# The gate-fold card and its wax seal. Writes card-d.png, card-p.png, seal.png with see-through holes.
import bpy, math, os, random
from mathutils import Vector, noise
OUT = os.path.join(D, "..", "out", "saanjh"); os.makedirs(OUT, exist_ok=True); pi = math.pi; GPU = os.name == "nt"; R = random.Random(4)
def fresh(w, h, W, H, name):
    bpy.ops.wm.read_factory_settings(use_empty=True); global sc, col; sc = bpy.context.scene; col = sc.collection; sc.render.engine = "CYCLES"; sc.cycles.samples = 160 if GPU else 12; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    if GPU: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "GPU"
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = max(W, H); o = bpy.data.objects.new("c", c); o.location = (0, 0, 8); col.objects.link(o); sc.camera = o; sc.render.filepath = os.path.join(OUT, name + ".png"); wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.55, .42, .4, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = .55
def area(p, e, c, s):
    L = bpy.data.lights.new("a", "AREA"); L.size = s; L.energy = e; L.color = c; o = bpy.data.objects.new("a", L); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler(); col.objects.link(o)
def mat(n, c, rough, metal=0, bump=.0, bs=200, trans=0, sheen=0, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen
    if bump:
        co = t.nodes.new("ShaderNodeTexCoord"); a = t.nodes.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = bs; a.inputs["Detail"].default_value = 6; p = t.nodes.new("ShaderNodeBump"); p.inputs["Strength"].default_value = bump; p.inputs["Distance"].default_value = .004; t.links.new(co.outputs["Object"], a.inputs[0]); t.links.new(a.outputs[0], p.inputs["Height"]); t.links.new(p.outputs[0], b.inputs["Normal"])
    return m
def flat(outer, holes, z, thick, m, bev=.003):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = thick; cu.bevel_depth = bev; cu.bevel_resolution = 2
    for L in [outer] + holes: s = cu.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True; [setattr(p, "co", (x, y, 0, 1)) for p, (x, y) in zip(s.points, L)]
    cu.materials.append(m); o = bpy.data.objects.new("c", cu); o.location.z = z; col.objects.link(o); return o
def ring(L, w, z, m): return line(L + [L[0]], w, z, m)
def line(L, w, z, m):
    cu = bpy.data.curves.new("l", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = w; cu.bevel_resolution = 3; s = cu.splines.new("POLY"); s.points.add(len(L) - 1); [setattr(p, "co", (x, y, 0, 1)) for p, (x, y) in zip(s.points, L)]; cu.materials.append(m); o = bpy.data.objects.new("l", cu); o.location.z = z; o.scale.z = .35; col.objects.link(o); return o
def mehrab(w, y0, y1, k=1., n=70):
    """A pointed arch with lobes, as an outline."""
    hw = w / 2; rise = min(hw * 1.15, (y1 - y0) * .45); sp = y1 - rise; L = [(-hw, y0), (hw, y0), (hw, sp)]
    for i in range(1, n + 1): t = i / n; a = t * pi / 2; x = hw * math.cos(a) ** .9; y = sp + rise * math.sin(a) ** 1.05; b = abs(math.sin(t * pi * 4.5)) * hw * .055 * k * (1 - t * .5); L.append((x + b * math.cos(a), y + b * math.sin(a)))
    return L + [(-x, y) for x, y in L[:1:-1]]
def inside(p, L):
    c = False; j = len(L) - 1
    for i in range(len(L)):
        if (L[i][1] > p[1]) != (L[j][1] > p[1]) and p[0] < (L[j][0] - L[i][0]) * (p[1] - L[i][1]) / (L[j][1] - L[i][1]) + L[i][0]: c = not c
        j = i
    return c
def jaali(a, clip, keep):
    H = []; r1, r2 = a / 2, a / 2 * .7654; star = [((r1 if i % 2 == 0 else r2) * math.cos(pi * i / 8), (r1 if i % 2 == 0 else r2) * math.sin(pi * i / 8)) for i in range(16)]
    cross = []
    for q in range(4):   # the space between four stars
        cx, cy = [(-a / 2, -a / 2), (a / 2, -a / 2), (a / 2, a / 2), (-a / 2, a / 2)][q]; seg = [[0, 1, 2, 3, 4], [4, 5, 6, 7, 8], [8, 9, 10, 11, 12], [12, 13, 14, 15, 0]][q]; cross += [(cx + star[i][0], cy + star[i][1]) for i in (seg[::-1])][:-1]
    c0 = [(x, y) for x, y in cross]
    def tidy(P): return sorted(P, key=lambda p: math.atan2(p[1], p[0]))
    c0 = tidy(c0); n = 60
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            for (ox, oy, S, k) in ((i * a, j * a, star, .84), ((i + .5) * a, (j + .5) * a, c0, .80)):
                P = [(ox + x * k, oy + y * k) for x, y in S]
                if all(inside(p, clip) for p in P) and keep(ox, oy, a): H.append(P)
    return H
def card(name, w, h, W, H, a, aw, seal, lo=-.43, hi=.40):
    fresh(w, h, W, H, name); paper = mat("paper", (.33, .012, .035), .78, bump=.35, bs=260, sheen=.35); gold = mat("gold", (1., .70, .30), .3, 1., bump=.05, bs=400); under = mat("under", (.24, .008, .025), .85, bump=.3, bs=260)
    y0, y1 = H * lo, H * hi; A = mehrab(aw, y0, y1); inn = mehrab(aw * .955, y0 + aw * .022, y1 - aw * .02, .9); big = [(-W, -H), (W, -H), (W, H), (-W, H)]
    keep = lambda x, y, a: math.hypot(x, y - seal[1]) > seal[0] and abs(x) > a * .30
    holes = jaali(a, inn, keep); left = [p for p in holes]; o = flat(big, holes, 0, .006, paper)
    for k, r in ((1.0, .0075), (1.05, .0035), (1.085, .0065)): B = mehrab(aw * k, y0 - aw * (k - 1) / 2, y1 + aw * (k - 1) * .6); ring(B, r * W / 4.2 * 1.3, .011, gold)
    # a border of small paisley-like buds in foil, and a line down each edge
    e0, e1 = (y0, y1) if W < H else (-H, H)   # on the upright card the words sit above and below the arch
    for s in (-1, 1): line([(s * .012, e0), (s * .012, e1)], .004, .009, gold)
    m = 1.16; B = mehrab(aw * m, y0 - aw * (m - 1) / 2, y1 + aw * (m - 1) * .62, .6, 90); B = B + B[:1]; d = 0; st = a * .42
    for i in range(1, len(B)):
        p, q = Vector(B[i - 1]), Vector(B[i]); L = (q - p).length; t = st - d
        while t < L:
            c = p.lerp(q, t / L); dr = (q - p).normalized(); n = Vector((dr.y, -dr.x)); u = a * .13; bud = [c + n * u * 1.5 * math.sin(s) ** 1. * 1. + dr * u * .55 * math.sin(2 * s) for s in [pi * e / 14 for e in range(15)]]; flat([(v.x, v.y) for v in bud], [], .0098, .0014, gold, .001); t += st
        d = (d + L) % st
    # solid medallion for the seal
    cir = lambda r: [(r * math.cos(2 * pi * i / 90), seal[1] + r * math.sin(2 * pi * i / 90)) for i in range(90)]
    [ring(cir(seal[0] * k), .006 * e, .009, gold) for k, e in ((.93, 1.2), (.86, .6))]
    for i in range(24): t = 2 * pi * i / 24; c = Vector((math.cos(t), math.sin(t))); n = Vector((-c.y, c.x)); b = seal[0]; P = [c * (b * (.62 + .2 * e / 12)) + n * (b * .055 * math.sin(pi * e / 12)) for e in range(13)] + [c * (b * (.62 + .2 * e / 12)) - n * (b * .055 * math.sin(pi * e / 12)) for e in range(11, 0, -1)]; flat([(v.x, v.y + seal[1]) for v in P], [], .0098, .0014, gold, .001)
    area((-3.2, 3.6, 2.6), 170, (1, .82, .62), 1.2); area((3.5, -2.5, 3.5), 60, (1, .75, .65), 2.5); area((0, 3.2, 5), 45, (1, .85, .6), 3); bpy.ops.render.render(write_still=True); print(name, len(holes), flush=True)
def seal():
    fresh(520, 520, 1.3, 1.3, "seal"); wax = mat("wax", (.62, .33, .055), .26, .35, bump=.05, bs=30, coat=.7); n, m = 300, 130; v, f = [], []
    def hgt(r, t):
        rim = 1 + .05 * noise.noise((math.cos(t) * 1.3, math.sin(t) * 1.3, 2.)) + .028 * noise.noise((math.cos(t) * 4, math.sin(t) * 4, 7.)); q = r / (.52 * rim); e = max(0, 1 - q ** 9) ** .5 * .085
        if q < .80: e -= .032 * min(1, (.80 - q) / .035)
        x, y = r * math.cos(t), r * math.sin(t); up = 0
        # a clay lamp and its flame, pressed into the wax
        b = (x / .235) ** 2; bowl = -.03 - .125 * (1 - b) ** .5 if b < 1 else 9
        if b < 1 and bowl < y < -.03 + .018 * b: up = max(up, min(1, min(y - bowl, -.03 + .018 * b - y) / .014 + .25))
        fy = (y - .015) / .235
        if 0 < fy < 1: wd = .062 * math.sin(pi * fy ** .62) ** 1.1; up = max(up, min(1, (wd - abs(x - .012 * math.sin(fy * 3))) / .016)) if abs(x) < wd + .01 else up
        for i in range(24): a = 2 * pi * i / 24; d = math.hypot(x - .365 * math.cos(a), y - .365 * math.sin(a)); up = max(up, min(1, max(0, (.017 - d) / .009)))
        return e + .022 * max(0, up), rim
    for j in range(m + 1):
        for i in range(n): t = 2 * pi * i / n; r = .56 * j / m; z, rim = hgt(r, t); r2 = r * 1.0; v.append((r2 * math.cos(t) * rim / 1.0, r2 * math.sin(t) * rim, z))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)]; f = [q for q in f if max(v[k][2] for k in q) > .001]
    me = bpy.data.meshes.new("s"); me.from_pydata(v, [], f); me.materials.append(wax); me.shade_smooth(); o = bpy.data.objects.new("s", me); col.objects.link(o); area((-2, 2.4, 1.7), 70, (1, .9, .75), .6); area((2.4, -1.4, 2), 16, (1, .7, .6), 1.4); bpy.ops.render.render(write_still=True); print("seal", flush=True)
S = 1 if GPU else 4
card("card-d", 2400 // S, 1350 // S, 4.267, 2.4, .115, 2.02, (.29, -.06)); card("card-p", 1200 // S, 2500 // S, 1.2, 2.5, .092, .98, (.2, -.15), -.325, .30); seal()

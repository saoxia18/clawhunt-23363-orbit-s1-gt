"""Orbit S1 / edition 02. Dimensions in mm, generated directly in SI."""

import bpy as b, math, sys, os
from math import pi, sin, cos, radians as rad
from mathutils import Vector as V
from pathlib import Path

R = Path(__file__).resolve().parents[1]
D = b.data
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.unit_settings.system = "METRIC"
s.unit_settings.length_unit = "MILLIMETERS"


def vec(x):
    return V(x) * 0.001


def coll(n):
    global C
    C = D.collections.new(n)
    s.collection.children.link(C)
    return C


def obj(n, data, p, xyz):
    o = D.objects.new(n, data)
    C.objects.link(o)
    o.location = vec(xyz)
    o.parent = p
    return o


def asm(n, p=None, pos=(0, 0, 0)):
    o = obj(n, None, p, pos)
    o.empty_display_size = 0.012
    o.empty_display_type = "PLAIN_AXES"
    return o


def mat(n, h, m=0, r=0.35, t=0, noise=0, emit=0):
    a = D.materials.new(n)
    a.use_nodes = True
    c = tuple((int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)
    a.diffuse_color = c
    nt = a.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = c
    for key, val in [
        ("Metallic", m),
        ("Roughness", r),
        ("Transmission Weight", t),
        ("IOR", 1.49),
        ("Coat Weight", 0.28 if r < 0.32 else 0.035),
        ("Coat Roughness", 0.19),
    ]:
        bs.inputs[key].default_value = val
    if emit:
        bs.inputs["Emission Color"].default_value = c
        bs.inputs["Emission Strength"].default_value = emit
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.location = (-610, 10)
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 2
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-290, 10)
        bump.inputs["Strength"].default_value = 0.45
        bump.inputs["Distance"].default_value = 0.00032
        nt.links.new(tex.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    return a


white = mat("Porcelain • satin ABS", "E4E8E6", 0.08, 0.29)
ice = mat("Mist • ceramic lid", "F5F3EB", 0.12, 0.26)
nav = mat("Abyss • PC", "203340", 0.21, 0.32)
rim = mat("Anodized titanium", "82969F", 0.82, 0.26)
ink = mat("Obsidian • sensor resin", "0D1A24", 0.09, 0.115)
soft = mat("EPDM • soft bumper", "1D262D", 0, 0.58)
gold = mat("Solar • champagne alloy", "DAA36B", 0.86, 0.24)
contact = mat("Pogo • Au", "F8BA54", 0.83, 0.22)
teal = mat("Lagoon • elastomer", "168B91", 0.15, 0.34)
led = mat("Ice • active indicator", "5BF8EC", 0.06, 0.2, emit=1.8)
glass = mat("LiDAR • smoked optical glass", "507787", 0.02, 0.105, 0.88)
cloth = mat("Microfibre • stipple", "75A9AE", 0, 0.88, noise=114)
pile = mat("Microfibre • radial nap", "A7C7C8", 0, 0.78, noise=47)
dark = mat("Tread • graphite", "35444B", 0, 0.55)
red = mat("Amber • release", "EF8541", 0.18, 0.32)
tank = mat("Tinted reservoir • PC", "2B6876", 0.05, 0.23, 0.25)
floorMat = mat("Slate cyclorama", "526577", 0, 0.76)


def mesh(n, v, f, m, p, xyz, edge=0, smooth=True):
    d = D.meshes.new(n)
    d.from_pydata([vec(q) for q in v], [], f)
    d.update()
    o = obj(n, d, p, xyz)
    d.materials.append(m)
    for poly in d.polygons:
        poly.use_smooth = smooth
    if edge:
        mod = o.modifiers.new("Radius • %.2f mm" % edge, "BEVEL")
        mod.width = edge * 0.001
        mod.segments = 4
        mod.limit_method = "ANGLE"
        mod.angle_limit = rad(24)
        mod.harden_normals = True
        w = o.modifiers.new("Face balanced", "WEIGHTED_NORMAL")
        w.keep_sharp = True
        w.weight = 45
    return o


def prism(n, xy, z, h, m, p, x, y, e):
    k = len(xy)
    v = [(a, c, t) for t in (-h / 2, h / 2) for a, c in xy]
    f = [tuple(reversed(range(k))), tuple(range(k, 2 * k))] + [
        (i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)
    ]
    return mesh(n, v, f, m, p, (x, y, z), e, e > 0)


def box(n, x, y, z, w, l, h, m, p, e=0.35, r=0, angle=0):
    pts = []
    if r:
        for i, (a, c) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(13):
                t = (i + j / 12) * pi / 2
                pts.append((a * (w / 2 - r) + r * cos(t), c * (l / 2 - r) + r * sin(t)))
    else:
        pts = [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)]
    o = prism(n, pts, z, h, m, p, x, y, e)
    o.rotation_euler.z = rad(angle)
    return o


def cyl(n, x, y, z, r, h, m, p, e=0.35, k=96, axis="Z"):
    o = prism(
        n,
        [(r * cos(i * 2 * pi / k), r * sin(i * 2 * pi / k)) for i in range(k)],
        z,
        h,
        m,
        p,
        x,
        y,
        e,
    )
    if axis == "X":
        o.rotation_euler.y = pi / 2
    if axis == "Y":
        o.rotation_euler.x = pi / 2
    return o


def profile(n, x, y, z, path, m, p, e=0.14, k=160, start=0, end=360):
    closed = end - start == 360
    v = []
    f = []
    l = len(path)
    for i in range(k + int(not closed)):
        t = rad(start + (end - start) * i / k)
        v.extend((r * cos(t), r * sin(t), h) for r, h in path)
    for i in range(k):
        j = (i + 1) % k if closed else i + 1
        for a in range(l):
            c = (a + 1) % l
            f.append((i * l + a, j * l + a, j * l + c, i * l + c))
    if not closed:
        f.extend([tuple(range(l)), tuple(reversed(range(l * k, l * k + l)))])
    return mesh(n, v, f, m, p, (x, y, z), e)


def ring(n, x, y, z, a, c, h, m, p, e=0.12, k=160, start=0, end=360):
    return profile(
        n,
        x,
        y,
        z,
        [(a, -h / 2), (a, h / 2), (c, h / 2), (c, -h / 2)],
        m,
        p,
        e,
        k,
        start,
        end,
    )


def array(o, count, step):
    a = o.modifiers.new("Pitch • %.2f mm" % step, "ARRAY")
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (step * 0.001, 0, 0)
    a.count = count
    return o


def mirror(o, p):
    a = o.modifiers.new("Matched pair • centre datum", "MIRROR")
    a.mirror_object = p
    return o


def wire(n, pts, r, m, p, bezier=False):
    d = D.curves.new(n, "CURVE")
    d.dimensions = "3D"
    d.resolution_u = 20
    d.bevel_depth = r * 0.001
    d.bevel_resolution = 4
    d.use_fill_caps = True
    d.materials.append(m)
    sp = d.splines.new("BEZIER" if bezier else "POLY")
    a = sp.bezier_points if bezier else sp.points
    a.add(len(pts) - 1)
    for q, v in zip(a, pts):
        if bezier:
            q.co = vec(v)
            q.handle_left_type = q.handle_right_type = "AUTO"
        else:
            q.co = (*vec(v), 1)
    return obj(n, d, p, (0, 0, 0))


coll("01   /   Monocoque")
root = asm("ROBOT_ROOT")
body = asm("ASM_CHASSIS", root)
root["datum"] = "floor z=0 • forward -Y"
root["envelope_mm"] = 340
low = cyl("Hull • pocketed belly", 0, 0, 32, 159, 32, nav, body, 2, 256)
seal = cyl("Hull • isolator", 0, 0, 49, 159, 2, soft, body, 0.42, 256)
upper = cyl("Hull • upper tub", 0, 0, 67, 159, 34, white, body, 2.4, 256)
deck = cyl("Deck • floating finish", 0, 0, 86, 153, 4, ice, body, 1.3, 256)
coll("02   /   Live pocket tools")
tools = asm("DATUM • subtractive volumes", root)


def cut(n, x, y, a, c, w, l, r, shells):
    t = box("CUT_" + n, x, y, (a + c) / 2, w, l, c - a, nav, tools, 0, r)
    t.display_type = "WIRE"
    t.hide_render = True
    t.hide_set(True)
    t["role"] = "negative volume"
    for ob in shells:
        mod = ob.modifiers.new("Pocket / " + n, "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = t
        mod.solver = "EXACT"
        ob.modifiers.move(len(ob.modifiers) - 1, 0)


for sign in (-1, 1):
    cut("suspension" + str(sign), sign * 113, 0, 8, 68, 46, 74, 6, [low, seal, upper])
cut("intake", 0, -43, 8, 38, 147, 45, 4, [low])
cut("caster", 0, -116, 8, 32, 39, 36, 6, [low])
cut("twin cassette", 0, 103, 54, 94, 143, 44, 7, [upper, deck])
coll("03   /   Collision skirt")
bum = asm("ASM_BUMPER", root)
# Stepped continuous liners mount directly on the cylinder; angular seams aligned.
for name, z, h, r, m in [
    ("Sill", 25, 10, 166, soft),
    ("Apron", 35, 10, 168, white),
    ("Horizon sensor belt", 51, 22, 169, ink),
    ("Copper gasket", 63, 2, 169, gold),
    ("Impact cap", 71, 14, 170, white),
]:
    ring(name, 0, 0, z, r, 159, h, m, bum, min(0.85, h * 0.22), 256)
for i in range(9):
    t = 202.5 + i * 16.875
    ring(
        "IR • bezel %02d" % i,
        0,
        0,
        52,
        169.7,
        169,
        10,
        nav,
        bum,
        0.12,
        4,
        t - 2.8125,
        t + 2.8125,
    )
    ring(
        "IR • aperture %02d" % i,
        0,
        0,
        52,
        170.1,
        169.7,
        6,
        rim if i == 4 else ink,
        bum,
        0.075,
        2,
        t - 1.40625,
        t + 1.40625,
    )
for u in (-1, 1):
    t = 270 + u * 9.84375
    ring(
        "Charge • nose " + str(u),
        0,
        0,
        35,
        169.4,
        168,
        7,
        contact,
        bum,
        0.22,
        4,
        t - 2.8125,
        t + 2.8125,
    )
ring("Deck • satin edge", 0, 0, 85, 156.5, 153, 2, rim, body, 0.29, 256)
ring("Deck • fine witness line", 0, 0, 88.11, 147, 146.5, 0.22, gold, body, 0.04, 256)
coll("04   /   Scanner • 70 × 24")
li = asm("ASM_LIDAR", root, (0, 30, 88))
li["diameter_mm"] = 70
li["height_mm"] = 24
li["task_id"] = "TASK-LIDAR-01"
base = cyl("LIDAR_base", 0, 0, 2, 35, 4, nav, li, 0.61, 192)
base.data.materials.append(gold)
# annular housing: reduced waist leaves free radial space for the glass
path = [
    (34.5, 4),
    (34.5, 6),
    (30, 6),
    (30, 15),
    (34.5, 15),
    (34.5, 17),
    (34.9, 17),
    (34.9, 18.4),
    (34.5, 18.4),
    (34.5, 20),
    (3, 20),
    (3, 4),
]
h = profile("LIDAR_rotating_housing", 0, 0, 0, path, white, li, 0.18, 192)
h.data.materials.append(ink)
h.data.materials.append(gold)
for f in h.data.polygons:
    j = f.index % len(path)
    f.material_index = 1 if j in [1, 2, 3, 10] else 2 if j in [5, 6, 7] else 0
g = ring("LIDAR_optical_window", 0, 0, 10.5, 34.1, 32.7, 9, glass, li, 0.16, 192)
# cap, coin turned reveal, fine brass inlay and optical alignment marks, single closed shell
cp = [
    (34.5, -2),
    (34.5, 0.95),
    (34.23, 1.56),
    (33.55, 2),
    (30.7, 2),
    (30.7, 1.63),
    (29.55, 1.63),
    (29.55, 2),
    (26, 2),
    (25.95, 1.94),
    (23.35, 1.94),
    (23.3, 2),
    (12, 2),
    (11.8, 1.82),
    (11.2, 1.82),
    (11, 2),
]
cap = profile("LIDAR_topcap", 0, 0, 22, cp, ice, li, 0.064, 240)
d = cap.data
v = [tuple(q.co * 1000) for q in d.vertices]
l = len(cp)
f = [tuple(q.vertices) for q in d.polygons if q.index % l != l - 1]
f.extend(
    [
        tuple(i * l + l - 1 for i in range(240)),
        tuple(i * l for i in reversed(range(240))),
    ]
)
d.clear_geometry()
d.from_pydata([vec(q) for q in v], [], f)
d.update()
for m in [gold, rim, nav, white]:
    d.materials.append(m)
for q in d.polygons:
    i, j = divmod(q.index, l - 1)
    q.use_smooth = True
    if i < 240:
        q.material_index = (
            1
            if j in (5, 13)
            else 2
            if j in (4, 6)
            else (3 if i % 10 == 0 else 4)
            if j == 9
            else 0
        )
    elif q.index == len(f) - 2:
        q.material_index = 4
# Faceted index sectors on glass backing are native material partitions.
h.data.materials.append(rim)
for f in h.data.polygons:
    if f.index % len(path) == 2 and (f.index // len(path)) % 24 in (0, 1):
        f.material_index = 3
coll("05   /   Controls & access")
svc = asm("ASM_SERVICE", root)
for n, z, ht, w, l, m in [
    ("Water • removable tank", 60, 12, 138, 39, tank),
    ("Dust • cassette", 75, 18, 138, 39, nav),
    ("Cassette • flange", 86, 4, 141, 42, rim),
    ("Cassette • lid", 88.7, 1.4, 139, 40, white),
]:
    box(n, 0, 103, z, w, l, ht, m, svc, 0.55 if ht > 1.5 else 0.3, 6.8)
lid = D.objects["Cassette • lid"]
flange = D.objects["Cassette • flange"]
flange.data.materials[0] = nav
for side in [-1, 1]:
    o = box(
        "CUT_filter " + str(side),
        side * 42 - 18,
        103,
        89,
        2.4,
        20,
        4,
        nav,
        tools,
        0,
        1.1,
    )
    array(o, 10, 4)
    o.hide_render = True
    o.hide_set(True)
    o.display_type = "WIRE"
    boolean = lid.modifiers.new("Filter • through slots", "BOOLEAN")
    boolean.operation = "DIFFERENCE"
    boolean.object = o
    boolean.solver = "EXACT"
    lid.modifiers.move(len(lid.modifiers) - 1, 0)
box("Latch • frame", 0, 103, 90, 33, 15, 1.2, nav, svc, 0.3, 6)
box("Latch • key", 0, 103, 91.4, 28, 11, 1.6, teal, svc, 0.45, 5)
array(box("Latch • ribs", -6, 103, 92.4, 1, 6, 0.4, white, svc, 0.12, 0.4), 5, 3)
ctl = asm("ASM_CONTROLS", root, (0, -75, 88))
box("Console • chamfer", 0, 0, 1, 108, 35, 2, gold, ctl, 0.46, 17)
box("Console • smoked panel", 0, 0, 2.6, 105, 32, 1.2, ink, ctl, 0.43, 15)
for x in (-34, 0, 34):
    cyl("Key seat " + str(x), x, 0, 3.6, 12, 0.8, rim, ctl, 0.17)
    cyl("Key " + str(x), x, 0, 4.5, 11, 1, nav, ctl, 0.34)
ring("Power icon", 0, 0, 5.13, 5, 4, 0.26, led, ctl, 0.05, 72, 122, 418)
box("Power stem", 0, 3.7, 5.13, 1, 5, 0.26, led, ctl, 0.05, 0.4)
for i, pts in enumerate(
    [
        [(-39, 0), (-34, 5), (-29, 0), (-29, -4), (-39, -4), (-39, 0)],
        [(30, 5), (30, -5)],
        [(34, 5), (34, -5)],
        [(38, 5), (38, -5)],
    ]
):
    wire("Symbol " + str(i), [(x, y, 5.4) for x, y in pts], 0.4, white, ctl)
array(box("Charge bar", -9, -27, 0.2, 4.5, 1.6, 0.4, teal, ctl, 0.1, 0.7), 4, 6)
# mirrored perimeter service studs and tactile deck detail
for i in range(7):
    t = rad(-40 + i * 13)
    x = 138 * cos(t)
    y = 138 * sin(t)
    mirror(
        cyl("Deck • lock " + str(i), x, y, 88.3, 1.95, 0.6, rim, svc, 0.15, 32), root
    )
    mirror(
        box("Lock slot " + str(i), x, y, 88.66, 2.4, 0.5, 0.12, nav, svc, 0.03), root
    )
coll("06   /   Traction")
drive = asm("ASM_DRIVE", root)
for u in [-1, 1]:
    w = asm("Wheel " + str(u), drive, (113 * u, 0, 32))
    cyl("Tyre", 0, 0, 0, 30, 24, soft, w, 0.86, 144, "X")
    for i in range(36):
        a = 10 * i
        o = ring(
            "Lug %s %02d" % (u, i),
            0,
            0,
            0,
            32,
            30,
            22,
            dark,
            w,
            0.27,
            2,
            a - 2.5,
            a + 2.5,
        )
        o.rotation_euler.y = pi / 2
    for k in [-1, 1]:
        cyl("Wheel • boss", k * 13, 0, 0, 20, 2, rim, w, 0.43, 72, "X")
        cyl("Wheel • bearing", k * 15, 0, 0, 9, 2, gold, w, 0.34, 64, "X")
        cyl("Wheel • pin", k * 17, 0, 0, 4, 2, ink, w, 0.16, 36, "X")
        box("Wheel • swing arm", k * 19.5, 0, 15, 3, 16, 42, rim, w, 0.38, 1)
# Caster and horizontal spindle
ca = asm("ASM_CASTER", drive, (0, -116, 0))
cyl("Caster • swivel", 0, 0, 29, 14, 6, nav, ca, 0.46)
cyl("Caster • tread", 0, 0, 12, 12, 13, dark, ca, 0.84, 96, "X")
for u in [-1, 1]:
    cyl("Caster • pin", u * 7.5, 0, 12, 3, 2, gold, ca, 0.16, 48, "X")
    box("Caster • fork", u * 10, 0, 17, 3, 12, 18, rim, ca, 0.51, 1)
coll("07   /   Dual helical pickup")
br = asm("ASM_CLEANING", root, (0, -43, 0))
cyl("Roll • TPU mandrel", 0, 0, 15, 10, 120, nav, br, 0.32, 144, "X")
for u in [-1, 1]:
    cyl("Roll • bearing", 62 * u, 0, 15, 9, 4, gold, br, 0.4, 64, "X")
    cyl("Roll • stub", 65 * u, 0, 15, 4, 2, ink, br, 0.3, 36, "X")
    box("Roll • carrier", 69 * u, 0, 23, 6, 28, 30, rim, br, 0.63, 2)
for i in range(6):
    v = []
    f = []
    for j in range(97):
        x = (j - 48) * 1.21
        t = rad(i * 60 + 90 * abs(j - 48) / 48)
        for r, q in [(10, -4), (15, -2.7), (15, 2.7), (10, 4)]:
            v.append((x, r * cos(t + rad(q)), r * sin(t + rad(q))))
        if j:
            a = 4 * (j - 1)
            for k in range(4):
                l = (k + 1) % 4
                f.append((a + k, a + l, a + l + 4, a + k + 4))
    f.extend([(3, 2, 1, 0), (384, 385, 386, 387)])
    mesh("Flex • chevron " + str(i), v, f, red if i % 2 else teal, br, (0, 0, 15), 0.1)
for y in [-26, 26]:
    box("Pickup • frame", 0, y, 14.5, 154, 6, 3, rim, br, 0.55, 2)
    box("Pickup • lip", 0, y, 11, 127, 1.8, 4, teal, br, 0.31, 0.7)
for x in [-78, 78]:
    box("Spring clasp", x, 0, 14, 8, 42, 4, red, br, 0.63, 3)
# swept bundles, tangential to ground at the capped bottom
edge = asm("ASM_EDGE_BRUSH", root, (107, -100, 0))
cyl("Sweeper • column", 0, 0, 13.5, 9, 5, nav, edge, 0.44)
cyl("Sweeper • hub", 0, 0, 8, 11, 6, teal, edge, 0.45)
cyl("Sweeper • screw", 0, 0, 4.45, 4, 1.1, gold, edge, 0.21)
for i in range(3):
    arm = asm("Bristle bank " + str(i), edge)
    arm.rotation_euler.z = rad(15 + i * 120)
    # hub-mounted arcuate shoe, conformal inner radius
    ring("Sweeper • shoe", 0, 0, 8, 36, 11, 3, nav, arm, 0.23, 12, -11.25, 11.25)
    for j in range(15):
        t = rad((j - 7) * 1.43)
        a = rad((j - 7) * 2.0 + 10)
        wire(
            "Filament %d.%02d" % (i, j),
            [
                (36 * cos(t), 36 * sin(t), 8),
                (38 * cos(t), 38 * sin(t), 8),
                (44 * cos(t), 44 * sin(t) + 2, 5),
                (58 * cos(a), 58 * sin(a), 0.36),
                (60 * cos(a), 60 * sin(a), 0.36),
            ],
            0.36,
            teal if j % 3 == 0 else dark,
            arm,
        )
coll("08   /   Wet clean & service")
mop = asm("ASM_MOP", root)
for u in (-1, 1):
    p = asm("Spin pad " + str(u), mop, (u * 64, 81, 0))
    cyl("Pad • gear", 0, 0, 13.5, 27, 5, nav, p, 0.6)
    cyl("Pad • backing", 0, 0, 9.5, 46, 3, teal, p, 0.58, 144)
    cyl("Pad • textile", 0, 0, 4.3, 44, 7.4, cloth, p, 1.1, 144)
    for i in range(28):
        ring(
            "Pad • radial tuft",
            0,
            0,
            0.3,
            42,
            13,
            0.6,
            pile,
            p,
            0.15,
            8,
            i * 360 / 28,
            i * 360 / 28 + 10.4,
        )
    cyl("Pad • weave", 0, 0, 0.3, 11, 0.6, pile, p, 0.2, 64)
box("Battery • plate", 0, 11, 14.8, 140, 43, 2.4, dark, mop, 0.51, 6)
for x in [-61, 61]:
    for y in [-2, 24]:
        cyl("Battery • captive button", x, y, 13.1, 2.5, 1, rim, mop, 0.17, 36)
        box("Battery • slot", x, y, 12.54, 3, 0.5, 0.12, ink, mop, 0.024)
array(box("Battery • ribs", -39, 11, 13.2, 2.5, 18, 0.8, nav, mop, 0.16, 1), 14, 6)
for i, a in enumerate((0, 42, 90, 138, 180, 225, 242, 298)):
    x, y = 149 * cos(rad(a)), 149 * sin(rad(a))
    box("Cliff sensor • seat", x, y, 15, 21, 10, 2, rim, mop, 0.5, 4, a + 90)
    box("Cliff sensor • lens", x, y, 13.55, 17, 7, 0.9, ink, mop, 0.19, 3, a + 90)
coll("09   /   Dock")
dock = asm("DOCK_ROOT", None, (230, 172, 0))
dock["paired_pitch_mm"] = 58
box("Dock • foundation", 0, 0, 3, 164, 133, 6, nav, dock, 1.5, 15)
box("Dock • plinth", 0, 0, 7, 160, 129, 2, rim, dock, 0.61, 14)
box("Dock • tread", 0, -13, 9, 152, 96, 2, soft, dock, 0.35, 10)
box("Dock • mast", 0, 48, 71, 148, 24, 126, white, dock, 2.7, 8)
box("Dock • floating fascia", 0, 34, 77, 126, 4, 97, nav, dock, 0.92, 1.8)
box("Dock • homing glass", 0, 31, 92, 112, 2, 50, ink, dock, 0.75, 0.9)
box("Dock • heartbeat", 0, 29.65, 97, 34, 0.7, 2, led, dock, 0.28)
box("Dock • pinstripe", 0, 31.5, 61, 109, 1, 1.4, gold, dock, 0.3)
for u in [-1, 1]:
    x = u * 29
    box("Dock • pogo socket", x, 29, 37, 24, 6, 14, dark, dock, 1.2, 2)
    box("Dock • spring", x, 24, 37, 19, 4, 10, rim, dock, 0.68, 1)
    box("Dock • gold contact", x, 20, 37, 16, 4, 7, contact, dock, 0.91, 1.5)
    box("Dock • alignment rail", u * 60, -14, 12.5, 9, 84, 5, teal, dock, 0.98, 4)
array(
    box("Dock • traction strip", -42, -17, 10.45, 4, 68, 0.9, dark, dock, 0.23, 1.8),
    8,
    12,
)
# back jack and strain relief. Planar free end carries a low profile cable connector.
cyl("DC • socket", 0, 62, 24, 8, 4, nav, dock, 0.55, 64, "Y")
cyl("DC • gland", 0, 69, 24, 5, 10, soft, dock, 0.65, 64, "Y")
cyl("DC • sleeve", 0, 77, 24, 3.6, 6, dark, dock, 0.4, 64, "Y")
cord = wire(
    "Power • flexible lead",
    [
        (0, 80, 24),
        (0, 97, 24),
        (-10, 117, 19),
        (-36, 128, 9),
        (-66, 126, 3.4),
        (-104, 117, 2.8),
        (-137, 117, 2.8),
    ],
    2.8,
    soft,
    dock,
    True,
)
sp = cord.data.splines[0].bezier_points
for j, t in [(0, (0, 6, 0)), (-1, (-10, 0, 0)), (-2, (-9, 0, 0)), (-3, (-10, -2, 0))]:
    q = sp[j]
    q.handle_left_type = q.handle_right_type = "FREE"
    q.handle_left = q.co - vec(t)
    q.handle_right = q.co + vec(t)
box("DC • terminal", -149, 117, 3.5, 24, 14, 7, nav, dock, 0.88, 2.2)
box("DC • reversible tip", -165, 117, 3.5, 8, 9, 3, rim, dock, 0.64, 1)
coll("10   /   Studio")
studio = asm("STUDIO")
box("Floor", 0, 0, -3, 3400, 3400, 6, floorMat, studio, 0)


def point(o, t):
    o.rotation_euler = (vec(t) - o.location).to_track_quat("-Z", "Y").to_euler()


for i, (pos, pow, w, l, col) in enumerate(
    [
        ((-270, -300, 530), 5.3, 0.46, 0.29, (1, 0.91, 0.8)),
        ((420, 160, 425), 6, 0.33, 0.2, (0.71, 0.86, 1)),
        ((-352, 290, 310), 3.2, 0.38, 0.065, (0.89, 0.95, 1)),
        ((250, -470, 180), 2, 0.1, 0.34, (0.75, 0.87, 1)),
        ((-100, -170, -410), 4, 0.32, 0.22, (1, 0.94, 0.84)),
        ((280, 140, -360), 3, 0.27, 0.15, (0.72, 0.91, 1)),
    ]
):
    a = D.lights.new("Silk " + str(i), "AREA")
    o = obj(a.name, a, studio, pos)
    point(o, (32, 25, 42))
    a.shape = "RECTANGLE"
    a.energy = pow
    a.size = w
    a.size_y = l
    a.color = col
s.world = D.worlds.new("Blue hour")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.32,
    0.41,
    0.53,
    1,
)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.42
for i, (n, loc, t, scale) in enumerate(
    [
        ("Hero", (440, -787, 624), (69, 66, 51), 674),
        ("Top", (0, 0, 900), (0, 0, 0), 616),
        ("Underside", (100, -209, -930), (0, -8, 16), 645),
        ("Detail", (128, -205, 185), (0, 30, 101), 126),
    ]
):
    name = "CAM_0%d_%s" % (i + 1, n)
    d = D.cameras.new(name)
    o = obj(name, d, studio, loc)
    point(o, t)
    d.type = "ORTHO"
    d.ortho_scale = scale * 0.001
    d.clip_start = 0.001
    d.clip_end = 10
    d.display_size = 0.04
    if i == 0:
        s.camera = o
s.view_settings.exposure = -0.82
s.render.engine = "CYCLES"
s.cycles.samples = 32
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.cycles.transmission_bounces = 4
s.cycles.seed = 23363
s.render.resolution_x = 3840
s.render.resolution_y = 2400
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.filepath = "//../renders/hero.png"
s["GT"] = "23363 • unbranded concept / static / no rig, GN, simulation or animation"
s["source"] = "Native procedural design • see README"
s["units"] = "Metres; drawing values in mm"
s["service"] = (
    "02 = Boolean tooling. Use render_scene.py for underside and isolated studies."
)
for area in b.context.screen.areas:
    if area.type == "VIEW_3D":
        a = area.spaces.active
        a.region_3d.view_distance = 0.72
        a.region_3d.view_location = (0.055, 0.05, 0.05)
        a.region_3d.view_rotation = s.camera.rotation_euler.to_quaternion()
        a.overlay.show_overlays = False
        a.shading.color_type = "MATERIAL"
        a.clip_start = 0.001
b.context.preferences.filepaths.save_version = 0
b.context.view_layer.update()
print("SCENE", len(s.objects))
b.ops.wm.save_as_mainfile(filepath=str(R / "delivery/Orbit-S1.blend"), compress=True)

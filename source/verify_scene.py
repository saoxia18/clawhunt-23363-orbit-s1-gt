import bpy, bmesh, numpy as np, json, hashlib, itertools, collections, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path

R = Path(__file__).resolve().parents[1]
F = R / "delivery/Orbit-S1.blend"
bpy.ops.wm.open_mainfile(filepath=str(F), load_ui=False, use_scripts=False)
s = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
O = s.objects
bad = []
nodes = {}
parts = []
counts = collections.Counter()
signature = hashlib.sha256()
floors = {}
tris = 0
for o in sorted(O, key=lambda q: q.name):
    if o.type not in ("MESH", "CURVE"):
        continue
    counts.update(m.type for m in o.modifiers)
    assert (
        o.is_editable
        and o.data.is_editable
        and o.data.materials
        and all(m and m.use_nodes for m in o.data.materials)
    )
    if o.hide_render:
        assert o.name.startswith("CUT_")
        continue
    if o.name == "Floor":
        continue
    e = o.evaluated_get(dg)
    d = e.to_mesh()
    assert len(d.vertices) > 0 and len(d.polygons) > 0
    bm = bmesh.new()
    bm.from_mesh(d)
    if o.type == "MESH" and (
        not all(q.is_manifold and q.is_contiguous for q in bm.edges)
        or bm.calc_volume(signed=True) <= 0
    ):
        bad.append(o.name)
    bm.free()
    v = np.array([tuple((e.matrix_world @ q.co) * 1000) for q in d.vertices])
    f = [tuple(q.vertices) for q in d.loop_triangles]
    tris += len(f)
    signature.update(o.name.encode())
    signature.update(np.round(v, 3).astype("<f4").tobytes())
    signature.update(np.array(f, dtype="<i4").tobytes())
    tree = BVHTree.FromPolygons(v.tolist(), f, all_triangles=True)
    e.to_mesh_clear()
    lo = v.min(0)
    hi = v.max(0)
    nodes[o.name] = (v, tree, lo, hi)
    parts.append(o.name)
    if lo[2] < 0.05:
        floors[o.name] = round(float(lo[2]), 5)
print("BAD", bad, "GROUND", floors, flush=True)
# Test evaluated surfaces. Point to triangle proximity (mm), confirm depth by ray parity.
links = {k: set() for k in parts}
penetrations = []
tested = 0
ray = Vector((0.8121, 0.4532, 0.34)).normalized()


def inside(b, p):
    n = 0
    for _ in range(64):
        q, normal, idx, d = b.ray_cast(p, ray)
        if q is None:
            break
        n += 1
        p = q + ray * 0.00025
    return n % 2


for a, b in itertools.combinations(parts, 2):
    va, ta, la, ha = nodes[a]
    vb, tb, lb, hb = nodes[b]
    L = np.maximum(la, lb)
    H = np.minimum(ha, hb)
    if (L > H + 0.08).any():
        continue
    tested += 1
    gap = 1e6
    deep = 0
    for pts, tree in ((va, tb), (vb, ta)):
        mask = ((pts >= L - 0.08) & (pts <= H + 0.08)).all(axis=1)
        for v in pts[mask]:
            point = Vector(v)
            q, n, _, d = tree.find_nearest(point)
            gap = min(gap, d)
            if (
                d > max(deep, 0.03)
                and (point - q).dot(n) < -0.02
                and (H - L > 0.03).all()
                and inside(tree, point)
            ):
                deep = d
    if gap < 0.08 or deep or ta.overlap(tb):
        links[a].add(b)
        links[b].add(a)
    if deep:
        penetrations.append((a, b, round(deep, 4)))


def walk(n):
    visited = {n}
    todo = [n]
    while todo:
        for k in links[todo.pop()] - visited:
            visited.add(k)
            todo.append(k)
    return visited


robot = walk("Hull • pocketed belly")
dock = walk("Dock • foundation")
free = sorted(set(parts) - robot - dock)
print("DEPTH", penetrations[:35], len(penetrations))
print("LOOSE", free[:35], len(free))
print("sizes", len(robot), len(dock), tris, counts)
images = [
    im.name for im in bpy.data.images if im.source == "FILE" and not im.packed_file
]
assert not images and not bpy.data.libraries
for name in [
    "ASM_DRIVE",
    "ASM_MOP",
    "ASM_CASTER",
    "ASM_CLEANING",
    "ASM_EDGE_BRUSH",
    "ASM_LIDAR",
    "ASM_SERVICE",
    "DOCK_ROOT",
    "ASM_CONTROLS",
]:
    assert O[name].type == "EMPTY" and O[name].children
for name in ["CAM_01_Hero", "CAM_02_Top", "CAM_03_Underside", "CAM_04_Detail"]:
    assert O[name].type == "CAMERA"
assert (
    not bpy.data.actions
    and not bpy.data.armatures
    and not bpy.data.node_groups
    and not any(o.animation_data for o in O)
)
report = dict(
    version=bpy.app.version_string,
    blend_sha256=hashlib.sha256(F.read_bytes()).hexdigest(),
    geometry_digest=signature.hexdigest(),
    objects=len(O),
    physical_parts=len(parts),
    triangles=tris,
    modifiers=counts,
    materials=len(bpy.data.materials),
    external_images=images,
    mesh_errors=bad,
    pairs_broad_phase=tested,
    ground_min_mm=floors,
    penetrations_over_003mm=penetrations,
    loose=free,
    robot_connected=len(robot),
    dock_connected=len(dock),
    scope="Evaluated vertex to surface signed depths with ray parity; proximity graph 0.08 mm, mesh objects as nodes, floor excluded. Not exact solid collision or mechanical testing.",
)
(R / "evidence/scene.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
assert (
    not free
    and not bad
    and not robot & dock
    and min(floors.values()) >= -0.01
    and counts["BOOLEAN"] >= 10
    and counts["MIRROR"]
    and counts["ARRAY"]
)
# Verify service groups against mounting surfaces, not just the ground or the parent.
assert not penetrations
contact_checks = {}
for prefix, required in [
    ("Lug ", 2),
    ("Caster • tread", 1),
    ("Pad • weave", 2),
    ("Dock • foundation", 1),
    ("DC • terminal", 1),
    ("Filament ", 45),
    ("Flex • chevron", 1),
    ("Power • flexible lead", 1),
]:
    contact_checks[prefix.strip()] = sum(
        n.startswith(prefix) and abs(z) < 0.02 for n, z in floors.items()
    )
    assert (
        sum(n.startswith(prefix) and abs(z) < 0.02 for n, z in floors.items())
        >= required
    ), prefix
for n, partner in [
    ("LIDAR_base", "Deck • floating finish"),
    ("Water • removable tank", "Hull • upper tub"),
    ("Dust • cassette", "Water • removable tank"),
    ("Dock • mast", "Dock • plinth"),
    ("DC • socket", "Dock • mast"),
    ("Power • flexible lead", "DC • sleeve"),
    ("Power • flexible lead", "DC • terminal"),
    ("Sweeper • column", "Hull • pocketed belly"),
]:
    assert partner in links[n], (n, partner)
for name in (
    "Charge bar",
    "Dock • traction strip",
    "Battery • ribs",
    "Latch • ribs",
    "CUT_filter -1",
    "CUT_filter 1",
):
    q = O[name]
    ar = next(m for m in q.modifiers if m.type == "ARRAY")
    xs = [v.co.x for v in q.data.vertices]
    assert (
        ar.constant_offset_displace.x > max(xs) - min(xs) and not ar.use_relative_offset
    )
for q in O:
    if any(m.type == "MIRROR" for m in q.modifiers):
        assert min((q.matrix_world @ v.co).x for v in q.data.vertices) > 0.08
report.update(
    ground_checked=contact_checks,
    seat_checks=8,
    modifier_spacing=True,
    passed=True,
    physical_mesh_objects=sum(O[n].type == "MESH" for n in parts),
    physical_curve_objects=sum(O[n].type == "CURVE" for n in parts),
)
(R / "evidence/scene.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
print("ASSEMBLY PASS")

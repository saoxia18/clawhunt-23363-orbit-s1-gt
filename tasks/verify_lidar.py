"""Standalone Blender assessment. Run on the candidate .blend, never saves it."""

import bpy as b, bmesh, sys, math, argparse, json, tempfile, hashlib, struct
import numpy as np
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

N = ["LIDAR_" + x for x in ("base", "rotating_housing", "optical_window", "topcap")]


def test(scene, image):
    O = scene.objects
    dg = b.context.evaluated_depsgraph_get()
    result = {"checks": {}, "measurements": {}}
    checks = result["checks"]
    obs = result["measurements"]

    def record(k, x):
        checks[k] = bool(x)

    p = O.get("ASM_LIDAR")
    parts = [O.get(n) for n in N]
    record(
        "independent_meshes",
        all(
            o
            and o.type == "MESH"
            and o.is_editable
            and o.data.is_editable
            and not o.hide_render
            and o.visible_get()
            and len(o.data.vertices) >= 32
            and len(o.data.polygons) >= 16
            and o.data.users == 1
            and len(o.data.materials) > 0
            and all(m and m.node_tree for m in o.data.materials)
            for o in parts
        )
        and len(set(o.data for o in parts)) == 4,
    )
    if not checks["independent_meshes"]:
        return result
    record(
        "parent_and_bevel",
        p
        and p.type == "EMPTY"
        and all(o.parent == p for o in parts)
        and len([q for q in p.children_recursive if q.type == "MESH"]) == 4
        and all(
            any(
                m.type == "BEVEL"
                and m.show_viewport
                and m.show_render
                and m.width > 0
                and m.segments >= 2
                for m in o.modifiers
            )
            for o in parts
        )
        and all(m.show_render == m.show_viewport for o in parts for m in o.modifiers),
    )
    vs = []
    trees = []
    valid = True
    for o in parts:
        e = o.evaluated_get(dg)
        d = e.to_mesh()
        v = np.array([tuple(e.matrix_world @ q.co) for q in d.vertices]) * 1000
        vs.append(v)
        trees.append(
            BVHTree.FromPolygons(
                v.tolist(),
                [tuple(f.vertices) for f in d.loop_triangles],
                all_triangles=True,
            )
        )
        bm = bmesh.new()
        bm.from_mesh(d)
        valid &= (
            all(ed.is_manifold and ed.is_contiguous for ed in bm.edges)
            and bm.calc_volume() > 1e-10
            and len(d.vertices) > len(o.data.vertices)
        )
        bm.free()
        e.to_mesh_clear()
    record("closed_and_effective", valid)
    V0 = np.concatenate(vs)
    dims = np.ptp(V0, axis=0)
    obs["dimensions_mm"] = dims.tolist()
    record(
        "envelope",
        all(abs(dims - [70, 70, 24]) <= 0.5)
        and abs(scene.unit_settings.scale_length - 1) < 1e-6
        and scene.unit_settings.system == "METRIC",
    )
    lo = np.array([v.min(0) for v in vs])
    hi = np.array([v.max(0) for v in vs])
    sizes = hi - lo
    centers = (lo + hi) * 0.5
    obs["part_sizes_mm"] = sizes.tolist()
    obs["center_offsets_mm"] = (centers[:, :2] - centers[0, :2]).tolist()
    record(
        "coaxial_seats",
        np.max(np.abs(centers[:, :2] - centers[0, :2])) < 0.25
        and np.min(sizes[:, :2]) > 64
        and max(abs(hi[0, 2] - lo[1, 2]), abs(hi[1, 2] - lo[3, 2])) < 0.12
        and lo[2, 2] > lo[1, 2]
        and hi[2, 2] < hi[1, 2]
        and sizes[2, 2] > 5
        and sizes[3, 2] >= 1,
    )
    # The subtask runs on the supplied deck. Probe four supports below the base.
    seats = []
    deck = O.get("Deck • floating finish")
    if deck and deck.type == "MESH" and not deck.hide_render:
        deck = deck.evaluated_get(dg)
        for dx, dy in [(22, 0), (-22, 0), (0, 22), (0, -22)]:
            pt = V((centers[0, 0] + dx, centers[0, 1] + dy, lo[0, 2]))
            origin = deck.matrix_world.inverted() @ ((pt + V((0, 0, 1))) * 0.001)
            ok, hit, _, _ = deck.ray_cast(origin, V((0, 0, -1)))
            seats.append(
                bool(
                    ok
                    and abs((deck.matrix_world @ hit).z * 1000 - pt.z) < 0.08
                    and trees[0].find_nearest(pt)[3] < 0.08
                )
            )
    obs["mount_probes"] = seats
    record(
        "deck_seat",
        abs(lo[0, 2] - 88) < 0.08
        and abs(centers[0, 0]) < 0.2
        and abs(centers[0, 1] - 30) < 0.2
        and len(seats) == 4
        and all(seats),
    )
    # Rays cast in mm, in the local horizontal plane of the world-space band.
    gaps = []
    thickness = []
    for i in range(48):
        a = math.tau * (i + 0.31) / 48
        v = V((math.cos(a), math.sin(a), 0))
        center = V(centers[2])
        inside = trees[2].ray_cast(center, v)[3]
        outside = trees[2].ray_cast(center + v * 45, -v)[3]
        back = trees[1].ray_cast(center + v * 45, -v)[3]
        if None not in (inside, outside, back):
            gaps.append(inside - (45 - back))
            thickness.append(45 - outside - inside)
    record(
        "annular_clearance",
        len(gaps) == 48
        and min(gaps) >= -0.02
        and min(thickness) > 0.2
        and max(thickness) < 4
        and max(gaps) < 8,
    )
    obs["radial_samples"] = len(gaps)
    if gaps:
        obs["min_clearance_mm"] = min(gaps)

    def glass(m):
        for out in m.node_tree.nodes:
            if out.type != "OUTPUT_MATERIAL" or not out.is_active_output:
                continue
            for link in out.inputs["Surface"].links:
                node = link.from_node
                if node.type not in ("BSDF_GLASS", "BSDF_PRINCIPLED"):
                    continue
                if (
                    not 1.3 <= node.inputs["IOR"].default_value <= 1.8
                    or node.inputs["Roughness"].default_value > 0.32
                ):
                    continue
                if node.type == "BSDF_GLASS" or (
                    not node.inputs["Transmission Weight"].is_linked
                    and node.inputs["Transmission Weight"].default_value >= 0.65
                    and node.inputs["Metallic"].default_value < 0.2
                ):
                    return True
        return False

    window = parts[2].data
    record(
        "optical_shader",
        all(
            glass(window.materials[k])
            for k in {f.material_index for f in window.polygons}
        ),
    )
    c = O.get("CAM_04_Detail")
    record(
        "detail_camera",
        c
        and c.type == "CAMERA"
        and c.data.type == "ORTHO"
        and c.data.ortho_scale > 0
        and scene.render.resolution_x == 3840
        and scene.render.resolution_y == 2400
        and scene.render.resolution_percentage == 100,
    )
    if not checks["detail_camera"]:
        return result
    proj = np.array(
        [tuple(world_to_camera_view(scene, c, V(v) * 0.001)) for v in V0[::6]]
    )
    obs["frame_width_fraction"] = float(np.ptp(proj[:, 0]))
    record(
        "framing",
        np.all(proj[:, :2] > 0.01)
        and np.all(proj[:, :2] < 0.99)
        and 0.36 < np.ptp(proj[:, 0]) < 0.94
        and proj[:, 2].min() > c.data.clip_start
        and proj[:, 2].max() < c.data.clip_end,
    )
    visible = dict.fromkeys(N, 0)
    dir = c.matrix_world.to_quaternion() @ V((0, 0, -1))
    w = c.data.ortho_scale
    for y in range(60):
        for x in range(96):
            q = c.matrix_world @ V(((x - 47.5) * w / 96, (y - 29.5) * w / 96, 0))
            hit = scene.ray_cast(dg, q, dir, distance=c.data.clip_end)[4]
            if hit and hit.name in visible:
                visible[hit.name] += 1
    obs["camera_first_hits"] = visible
    record("visibility", min(visible.values()) >= 12)

    def pixels(f):
        im = b.data.images.load(str(f.resolve()), check_existing=False)
        try:
            x, y = im.size
            a = np.empty(x * y * 4, dtype="f")
            im.pixels.foreach_get(a)
            rgb = a.reshape(60, y // 60, 96, x // 96, 4)[:, :, :, :, :3]
            return rgb.mean(axis=(1, 3))
        finally:
            b.data.images.remove(im)

    record("actual_png", False)
    if not image.is_file():
        return result
    data = image.read_bytes()
    obs["png_sha256"] = hashlib.sha256(data).hexdigest()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", data[16:24]) != (
        3840,
        2400,
    ):
        return result
    candidate = pixels(image)
    record("actual_png", candidate.std() > 0.035)
    if not all(checks.values()):
        return result
    with tempfile.TemporaryDirectory() as tmp:
        scene.camera = c
        scene.render.engine = "CYCLES"
        scene.render.resolution_x = 480
        scene.render.resolution_y = 300
        scene.render.image_settings.file_format = "PNG"
        scene.cycles.samples = 5
        scene.cycles.use_denoising = True
        scene.cycles.device = "CPU"
        f = Path(tmp) / "reference.png"
        scene.render.filepath = str(f)
        b.ops.render.render(write_still=True)
        ref = pixels(f)
    diff = float(np.mean(abs(ref - candidate)))
    corr = float(np.corrcoef(ref.ravel(), candidate.ravel())[0, 1])
    obs.update(linear_rgb_mae=diff, correlation=corr)
    record("fresh_render_matches", diff < 0.065 and corr > 0.91)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = {"task": "TASK-LIDAR-01", "passed": False}
    try:
        out.update(test(b.context.scene, args.render))
        out["passed"] = (
            all(out["checks"].values())
            and out["checks"].get("fresh_render_matches") == True
        )
    except Exception as exc:
        out["error"] = str(exc)
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(out, indent=2))
    print(out)
    sys.exit(0 if out["passed"] else 1)

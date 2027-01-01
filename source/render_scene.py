import bpy as b, math, sys, json, hashlib, time
from pathlib import Path
from mathutils import Vector as V

R = Path(__file__).resolve().parents[1]
F = R / "delivery/Orbit-S1.blend"
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
mode = args[0] if args else "final"
draft = mode == "draft"
qc = mode == "inspection"
out = Path(args[1]) if draft else R / ("inspection" if qc else "renders")
out.mkdir(exist_ok=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


id = sha(F)
b.ops.wm.open_mainfile(filepath=str(F), load_ui=False, use_scripts=False)
s = b.context.scene
O = s.objects
try:
    pref = b.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "METAL"
    pref.refresh_devices()
    for d in pref.devices:
        d.use = d.type == "METAL"
    if any(d.use for d in pref.devices):
        s.cycles.device = "GPU"
except Exception:
    pass
s.cycles.samples = 4 if draft else 6 if qc else 32
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = (
    (900, 720) if qc else (960, 600) if draft else (3840, 2400)
)
s.render.use_persistent_data = True
s.render.image_settings.color_mode = "RGB"
records = {}


def shoot(key, c, solo=False, below=False):
    s.camera = c
    O["Floor"].hide_render = below
    for o in O["DOCK_ROOT"].children_recursive:
        o.hide_render = solo
    f = out / (key + ".png")
    s.render.filepath = str(f)
    t = time.time()
    b.ops.render.render(write_still=True)
    assert sha(F) == id
    records[key] = dict(
        camera=c.name,
        location=list(c.location),
        rotation=list(c.rotation_euler),
        width_m=c.data.ortho_scale,
        isolated_robot=solo,
        floor_removed=below,
        seconds=round(time.time() - t, 2),
        sha256=sha(f),
    )
    print("DONE", key, records[key]["seconds"], flush=True)
    if not draft:
        (R / "evidence" / (mode + ".json")).write_text(
            json.dumps(
                dict(
                    blend_sha256=id,
                    blender=b.app.version_string,
                    engine="CYCLES",
                    samples=s.cycles.samples,
                    size=[s.render.resolution_x, s.render.resolution_y],
                    images=records,
                ),
                indent=2,
            )
        )


if not qc:
    for i, key in enumerate(["Hero", "Top", "Underside", "Detail"]):
        shoot(key.lower(), O["CAM_0%d_%s" % (i + 1, key)], i != 0, i == 2)
else:
    c = O["CAM_01_Hero"]

    def view(n, t, az, el, span, solo=False):
        a, e = map(math.radians, (az, el))
        v = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        c.location = V(t) * 0.001 + v
        c.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        if el == 90:
            c.rotation_euler = (0, 0, 0)
        c.data.ortho_scale = span * 0.001
        shoot(n, c, solo, el < 0)

    for i in range(8):
        view(
            "orbit-%02d" % (i + 1),
            (63, 61, 54),
            45 * i,
            13 if i % 2 == 0 else 34,
            715 if i % 2 else 690,
        )
    view("overhead", (65, 63, 0), 0, 90, 654)
    for i, (t, a, e, w) in enumerate(
        [
            ((0, -130, 46), 10, 12, 210),
            ((0, 103, 83), 175, 64, 208),
            ((0, -43, 12), 0, -70, 224),
            ((108, -46, 12), 10, -65, 237),
            ((0, 81, 6), 180, -76, 267),
        ]
    ):
        view("body-%02d" % (i + 1), t, a, e, w, True)
    for i, a in enumerate((0, 75, 145, 215, 295)):
        view("lidar-%02d" % (i + 1), (0, 30, 100), a, [8, 24, 40, 17, 63][i], 106, True)
    for i, (t, a, e, w) in enumerate(
        [
            ((230, 172, 61), 0, 18, 234),
            ((230, 172, 51), 65, 42, 259),
            ((230, 205, 68), 140, 10, 242),
            ((230, 187, 34), 12, 22, 128),
            ((159, 250, 20), 196, 63, 275),
        ]
    ):
        view("dock-%02d" % (i + 1), t, a, e, w)

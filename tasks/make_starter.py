"""Strip the answer and camera from a disposable copy; do not distribute the GT to solvers."""

from pathlib import Path
import sys, bpy

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
assert out.suffix == ".blend" and not out.exists()
bpy.ops.wm.open_mainfile(
    filepath=str(root / "delivery/Orbit-S1.blend"), load_ui=False, use_scripts=False
)
objects = bpy.data.objects
parent = objects["ASM_LIDAR"]
removed = [o.name for o in parent.children_recursive] + [parent.name, "CAM_04_Detail"]
for name in removed:
    bpy.data.objects.remove(objects[name], do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.context.scene.render.filepath = "//candidate.png"
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=False, use_scripts=False)
assert (
    not any(n in bpy.data.objects for n in removed)
    and "Deck • floating finish" in bpy.context.scene.objects
)
print("STARTER OK", len(bpy.context.scene.objects))

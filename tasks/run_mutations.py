"""Negative controls, never save edited blend."""

from pathlib import Path
import bpy, sys, json

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "tasks"))
sys.dont_write_bytecode = True
from verify_lidar import test, N

failed = {}
for kind in [
    "delete_window",
    "tiny_housing",
    "no_bevel",
    "cap_lift",
    "glass_name_only",
    "detached",
    "assembly_floats",
    "wrong_camera",
    "wrong_picture",
]:
    bpy.ops.wm.open_mainfile(
        filepath=str(R / "delivery/Orbit-S1.blend"), load_ui=False, use_scripts=False
    )
    O = bpy.context.scene.objects
    base, h, g, cap = [O[n] for n in N]
    pic = R / "renders/detail.png"
    if kind == "delete_window":
        bpy.data.objects.remove(g, do_unlink=True)
    elif kind == "tiny_housing":
        h.scale.x = 0.8
    elif kind == "no_bevel":
        base.modifiers.clear()
    elif kind == "cap_lift":
        cap.location.z += 0.002
    elif kind == "glass_name_only":
        g.active_material.node_tree.nodes.get("Principled BSDF").inputs[
            "Transmission Weight"
        ].default_value = 0
    elif kind == "detached":
        g.parent = None
    elif kind == "assembly_floats":
        base.parent.location.z += 0.004
    elif kind == "wrong_camera":
        O["CAM_04_Detail"].location.x += 0.3
    else:
        pic = R / "renders/top.png"
    bpy.context.view_layer.update()
    r = test(bpy.context.scene, pic)
    failed[kind] = [k for k, v in r["checks"].items() if not v]
    assert failed[kind], kind
(R / "evidence/negative-controls.json").write_text(json.dumps(failed, indent=2))
print(failed)

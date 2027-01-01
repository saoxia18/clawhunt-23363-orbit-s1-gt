"""Run under system Python, using a scratch directory; never overwrite the submitted blend."""

from pathlib import Path
import tempfile, sys, json, os, subprocess, shutil

R = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    env = dict(
        os.environ,
        BLENDER_USER_CONFIG=str(t / "cfg"),
        BLENDER_USER_SCRIPTS=str(t / "scripts"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    for folder in ("source", "evidence", "delivery"):
        (t / folder).mkdir()
    for n in ("build_scene.py", "verify_scene.py"):
        p = t / "source" / n
        shutil.copy2(R / "source" / n, p)
        subprocess.run(
            [
                sys.argv[1] if len(sys.argv) > 1 else "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(p),
            ],
            cwd=t,
            check=True,
            env=env,
        )
    a, b = [json.loads((f / "evidence/scene.json").read_text()) for f in (R, t)]
    keys = [
        "geometry_digest",
        "objects",
        "physical_parts",
        "triangles",
        "modifiers",
        "materials",
        "mesh_errors",
        "loose",
        "penetrations_over_003mm",
        "robot_connected",
        "dock_connected",
    ]
    same = {k: a[k] == b[k] for k in keys}
    print(same)
    (R / "evidence/rebuild.json").write_text(
        json.dumps(
            dict(
                matches=same,
                original=a["blend_sha256"],
                rebuild=b["blend_sha256"],
                digest=b["geometry_digest"],
            ),
            indent=2,
        )
    )
    assert all(same.values())

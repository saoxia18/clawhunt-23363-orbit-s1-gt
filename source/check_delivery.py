"""Verify saved scene and image receipts with stock Python 3 (no Blender needed)."""

import hashlib, json, struct, zlib
from pathlib import Path

R = Path(__file__).resolve().parents[1]


def read(n):
    return json.loads((R / "evidence" / f"{n}.json").read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


id = sha(R / "delivery/Orbit-S1.blend")
seen = set()
q = read("scene")
u = read("rebuild")
assert (
    q["passed"]
    and q["blend_sha256"] == id == u["original"]
    and all(u["matches"].values())
)
for n, folder, size, keys in [
    ("final", "renders", (3840, 2400), ["hero", "top", "underside", "detail"]),
    (
        "inspection",
        "inspection",
        (900, 720),
        ["overhead"]
        + [
            f"{k}-{i + 1:02d}"
            for k, c in [("orbit", 8), ("body", 5), ("lidar", 5), ("dock", 5)]
            for i in range(c)
        ],
    ),
]:
    d = read(n)
    assert d["blend_sha256"] == id and set(d["images"]) == set(keys) == {
        p.stem for p in (R / folder).glob("*.png")
    }
    for k, v in d["images"].items():
        p = R / folder / (k + ".png")
        a = p.read_bytes()
        assert sha(p) == v["sha256"] and v["sha256"] not in seen
        seen.add(v["sha256"])
        assert a[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", a[16:24]) == size
        off = 8
        while off < len(a):
            length = int.from_bytes(a[off : off + 4], "big")
            part = a[off + 4 : off + 8 + length]
            assert zlib.crc32(part) == int.from_bytes(
                a[off + 8 + length : off + 12 + length], "big"
            )
            off += length + 12
        assert off == len(a) and part == b"IEND"
l = read("task_lidar_qc")
assert (
    l["passed"]
    and len(l["checks"]) == 13
    and all(l["checks"].values())
    and l["measurements"]["png_sha256"] == sha(R / "renders/detail.png")
)
neg = read("negative-controls")
assert len(neg) == 9 and all(neg.values())
print(
    "PASS: 1 GT, 4 full-size PNGs, 24 inspection PNGs, independent rebuild, 13 task checks, 9 negative controls"
)

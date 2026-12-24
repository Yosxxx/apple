"""Make the light files for the live history: src/live/history, one small model and one screen for each year, and phones.json.

Usage: site_history.py   (needs Pillow; run it again after new phones or new poses in history/scenes.html)
Everything of one material becomes one shape, in whole numbers inside one box for the whole phone, so the page can stretch a phone into the next one with a single rule.
phones.json: the sizes, the poses and the light of every year, the same numbers as in the scroll page. The 2023 phone is the clean one, never the one with borrowed art.
"""
import array, io, json, pathlib, struct, sys
sys.dont_write_bytecode = True
from PIL import Image

from paths import ORIGINALS, SITE, TOOLS
sys.path[:0] = [str(TOOLS / "history"), str(TOOLS / "models")]
import make_scenes, shots
OUT = SITE / "src/live/history"
OUT.mkdir(parents=True, exist_ok=True)

def slim(year):
    b = (ORIGINALS / f"history/{year}.glb").read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g, data = json.loads(b[20:20 + n]), b[28 + n:]
    def read(i, kind, width):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return array.array(kind, data[at:at + a["count"] * width * struct.calcsize(kind)])
    groups, lenses = {}, {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        assert not {"rotation", "scale", "matrix"} & set(node), node
        move = node.get("translation", [0, 0, 0])
        for prim in g["meshes"][node["mesh"]]["primitives"]:
            at, name = prim["attributes"], g["materials"][prim["material"]]["name"]
            part = node["name"].split("_")
            if part[0] == "lens" and part[-1] == "core":
                continue                                    # it is in the picture of the lens
            if part[0] == "lens" and part[-1] in ("barrel", "glass"):
                name = f"lens_{part[1]}"
            pos = read(at["POSITION"], "f", 3)
            for i in range(0, len(pos), 3):
                for k in range(3):
                    pos[i + k] += move[k]
            if part[0] == "lens" and part[-1] == "barrel":
                lo, hi = [min(pos[k::3]) for k in range(2)], [max(pos[k::3]) for k in range(2)]
                lenses[int(part[1])] = [round((lo[0] + hi[0]) / 2, 5), round((lo[1] + hi[1]) / 2, 5), round((hi[0] - lo[0]) / 2 * 1.016, 5)]
            box = groups.setdefault(name, dict(pos=array.array("f"), nor=array.array("f"), uv=array.array("f"), idx=[], mat=prim["material"]))
            start = len(box["pos"]) // 3
            box["pos"].extend(pos); box["nor"].extend(read(at["NORMAL"], "f", 3))
            if "TEXCOORD_0" in at:
                box["uv"].extend(read(at["TEXCOORD_0"], "f", 2))
            box["idx"].extend(start + v for v in read(prim["indices"], {5123: "H", 5125: "I"}[g["accessors"][prim["indices"]]["componentType"]], 1))
    lo = [min(min(b["pos"][k::3]) for b in groups.values()) for k in range(3)]
    hi = [max(max(b["pos"][k::3]) for b in groups.values()) for k in range(3)]
    mid, size = [(a + b) / 2 for a, b in zip(lo, hi)], max(b - a for a, b in zip(lo, hi)) / 2
    out, views, accessors, nodes, meshes, mats = b"", [], [], [], [], []
    def add(raw, stride=None, **more):
        nonlocal out
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(raw), **({"byteStride": stride} if stride else {})})
        out += raw + b"\0" * (-len(raw) % 4)
        accessors.append({"bufferView": len(views) - 1, **more})
        return len(accessors) - 1
    for name, b in groups.items():
        count = len(b["pos"]) // 3
        q, d = array.array("h"), array.array("b")
        for i in range(count):
            q.extend([round((b["pos"][i * 3 + k] - mid[k]) / size * 32767) for k in range(3)] + [0])
            d.extend([max(-127, min(127, round(b["nor"][i * 3 + k] * 127))) for k in range(3)] + [0])
        at = {"POSITION": add(q.tobytes(), 8, componentType=5122, normalized=True, count=count, type="VEC3", min=[min(q[k::4]) for k in range(3)], max=[max(q[k::4]) for k in range(3)]),
              "NORMAL": add(d.tobytes(), 4, componentType=5120, normalized=True, count=count, type="VEC3")}
        if len(b["uv"]) == count * 2:
            at["TEXCOORD_0"] = add(b["uv"].tobytes(), componentType=5126, count=count, type="VEC2")
        assert count < 65536
        m = {k: v for k, v in g["materials"][b["mat"]].items() if k != "emissiveTexture"}
        mats.append({**m, "name": name.split(".")[0]})
        meshes.append({"primitives": [{"attributes": at, "indices": add(array.array("H", b["idx"]).tobytes(), componentType=5123, count=len(b["idx"]), type="SCALAR"), "material": len(mats) - 1}]})
        nodes.append({"name": name.split(".")[0], "mesh": len(meshes) - 1, "translation": mid, "scale": [size] * 3})
    new = dict(asset={"version": "2.0"}, scene=0, scenes=[{"nodes": list(range(len(nodes)))}], nodes=nodes, meshes=meshes, materials=mats, accessors=accessors, bufferViews=views, buffers=[{"byteLength": len(out)}],
               extensionsUsed=["KHR_mesh_quantization"], extensionsRequired=["KHR_mesh_quantization"])
    text = json.dumps(new, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    (OUT / f"{year}.glb").write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(out)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(out), 0x004E4942) + out)
    (im,) = g["images"]
    v = g["bufferViews"][im["bufferView"]]; at = v.get("byteOffset", 0)
    im = Image.open(io.BytesIO(data[at:at + v["byteLength"]])).convert("RGB")
    w = min(im.width, 760)
    im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(OUT / f"{year}.webp", quality=88, method=6)
    return dict(mid=[round(v, 6) for v in mid], size=round(size, 6), lenses=[lenses[k] for k in sorted(lenses)])

phones = []
for year, poses, rim in zip(shots.YEARS, shots.POSES, shots.RIM):
    p = make_scenes.PHONES[int(year)]
    (sw, sh, sr), d = p["screen"], p["d"] / 2000
    phones.append(dict(year=year, body=[p["w"] / 2000, p["h"] / 2000, p["r"] / 1000, d], screen=[sw / 2000, sh / 2000, sr / 1000, d], rim=rim, poses=[[round(q[k], 4) for k in ("x", "y", "size", "turn", "tip", "roll", "foot")] for q in poses], **slim(year)))
(OUT / "phones.json").write_text(json.dumps(dict(phones=phones, duo=[[round(q[k], 4) for k in ("x", "y", "size", "turn", "tip", "roll", "foot")] for q in shots.DUO]), separators=(",", ":")), encoding="utf-8")
import gzip
print(len(phones), "phones,", sum(len(gzip.compress(f.read_bytes())) if f.suffix == ".glb" else f.stat().st_size for f in OUT.iterdir()) // 1024, "KB together, compressed")

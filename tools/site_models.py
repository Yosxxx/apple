"""Make the light files for the live 3D parts of the site: src/assets.

Usage: site_models.py   (needs Pillow; run it again after a new render or a new web model)
The models without their pictures, the screens as WebP, the finishes, and one small picture of the three lenses and the flash taken from the still.
macbook.glb, duo.glb and airpods.glb are also packed: places as 16-bit and directions as 8-bit numbers (16 for the glossy buds), half the size without a visible difference.
keyboard.json says where each key lies and which key of your own keyboard it is.
"""
import array, json, pathlib, re, shutil, struct
from PIL import Image

import logo
from paths import COLOURS, ORIGINALS, SITE, TOOLS, WALLPAPERS
OUT = SITE / "src/assets"
for folder in ("models/macbook", "models/airpods", "colours", "shared"):
    (OUT / folder).mkdir(parents=True, exist_ok=True)

def packed(g, data, fine=False):
    """KHR_mesh_quantization: every shape in whole numbers inside its own box; its node carries the size and place of that box"""
    out, views = b"", []
    def add(raw, stride=None):
        nonlocal out
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(raw), **({"byteStride": stride} if stride else {})})
        out += raw + b"\0" * (-len(raw) % 4)
        return len(views) - 1
    def read(i, kind, width):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        assert v.get("byteStride") in (None, struct.calcsize(kind) * width)
        return array.array(kind, data[at:at + a["count"] * width * struct.calcsize(kind)])
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        (prim,) = g["meshes"][node["mesh"]]["primitives"]
        at, uses = prim["attributes"], g["accessors"]
        a = uses[at["POSITION"]]; n = a["count"]
        mid = [(lo + hi) / 2 for lo, hi in zip(a["min"], a["max"])]
        size = max(hi - lo for lo, hi in zip(a["min"], a["max"])) / 2
        pos, nor = read(at["POSITION"], "f", 3), read(at["NORMAL"], "f", 3)
        q, d, top = array.array("h"), array.array("h" if fine else "b"), 32767 if fine else 127
        for k in range(n):
            q.extend([round((pos[k * 3 + j] - mid[j]) / size * 32767) for j in range(3)] + [0])
            d.extend([max(-top, min(top, round(nor[k * 3 + j] * top))) for j in range(3)] + [0])
        ends = [[f(q[j::4]) for j in range(3)] for f in (min, max)]
        uses[at["POSITION"]] = {"bufferView": add(q.tobytes(), 8), "componentType": 5122, "normalized": True, "count": n, "type": "VEC3", "min": ends[0], "max": ends[1]}
        uses[at["NORMAL"]] = {"bufferView": add(d.tobytes(), 8 if fine else 4), "componentType": 5122 if fine else 5120, "normalized": True, "count": n, "type": "VEC3"}
        if "TEXCOORD_0" in at:
            uses[at["TEXCOORD_0"]] = {"bufferView": add(read(at["TEXCOORD_0"], "f", 2).tobytes()), "componentType": 5126, "count": n, "type": "VEC2"}
        i = uses[prim["indices"]]
        faces = read(prim["indices"], {5123: "H", 5125: "I"}[i["componentType"]], 1)
        uses[prim["indices"]] = {"bufferView": add(array.array("H" if n < 65536 else "I", faces).tobytes()), "componentType": 5123 if n < 65536 else 5125, "count": i["count"], "type": "SCALAR"}
        node["translation"] = [t + m for t, m in zip(node.get("translation", [0, 0, 0]), mid)]
        node["scale"] = [size] * 3
    g["bufferViews"] = views
    kept = {}                                               # only the shapes that a node still shows
    for node in g["nodes"]:
        if "mesh" in node:
            (prim,) = g["meshes"][node["mesh"]]["primitives"]
            for box, k in [(prim["attributes"], k) for k in prim["attributes"]] + [(prim, "indices")]:
                box[k] = kept.setdefault(box[k], len(kept))
    g["accessors"] = [g["accessors"][i] for i in kept]
    shown = [n["mesh"] for n in g["nodes"] if "mesh" in n]
    g["meshes"] = [g["meshes"][i] for i in shown]
    for i, n in enumerate(n for n in g["nodes"] if "mesh" in n):
        n["mesh"] = i
    for k in ("extensionsUsed", "extensionsRequired"):
        g[k] = [*g.get(k, []), "KHR_mesh_quantization"]
    return out

def without(g, names):
    """leave out these groups and everything in them"""
    gone = {i for i, n in enumerate(g["nodes"]) if n.get("name") in names}
    gone |= {c for i in gone for c in g["nodes"][i].get("children", [])}
    new = {old: k for k, old in enumerate(i for i in range(len(g["nodes"])) if i not in gone)}
    g["nodes"] = [{**n, **({"children": [new[c] for c in n["children"]]} if "children" in n else {})} for i, n in enumerate(g["nodes"]) if i not in gone]
    for s in g["scenes"]:
        s["nodes"] = [new[i] for i in s["nodes"] if i in new]

def without_pictures(source, target, pack=False, fine=False, leave=()):
    """the same model, minus the pictures inside it: the page brings its own, one for each finish"""
    b = source.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g, data = json.loads(b[20:20 + n]), b[28 + n:]
    drop = {im["bufferView"] for im in g.pop("images", [])}
    for k in ("textures", "samplers"):
        g.pop(k, None)
    for m in g["materials"]:
        m.pop("emissiveTexture", None)
    new, views, moved = b"", [], {}
    for i, v in enumerate(g["bufferViews"]):
        if i not in drop:
            at = v.get("byteOffset", 0)
            moved[i] = len(views); views.append({**v, "byteOffset": len(new)})
            new += data[at:at + v["byteLength"]]; new += b"\0" * (-len(new) % 4)
    for a in g["accessors"]:
        a["bufferView"] = moved[a["bufferView"]]
    g["bufferViews"], g["buffers"] = views, [{"byteLength": len(new)}]
    without(g, leave)
    if pack:
        new = packed(g, new, fine); g["buffers"] = [{"byteLength": len(new)}]
    text = json.dumps(g, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    target.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(new)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(new), 0x004E4942) + new)

# every product has one model for all pages. These two come from here, all others from apple-drafts/pack_web.py
without_pictures(ORIGINALS / "macbook.glb", OUT / "models/macbook/macbook-pro-14.glb", pack=True)
without_pictures(ORIGINALS / "airpods.glb", OUT / "models/airpods/airpods-pro-3.glb", pack=True, fine=True, leave=("case", "lid"))
logo.add_logo(OUT / "models/macbook/macbook-pro-14.glb", "macbook-pro-14")

# the keys, from the same rows that build them in macbook.py; metres, and the name that a browser gives to each key
code = (TOOLS / "models/macbook.py").read_text(encoding="utf-8")
room = {}
exec("\n".join(re.findall(r"^(?:P, GAP|KY, KW, KD) = .*$", code, re.M)) + "\n" + re.search(r"^ROWS = \[.*?^    return out$", code, re.M | re.S)[0], room)
NAMES = ("Escape F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 Power Backquote Digit1 Digit2 Digit3 Digit4 Digit5 Digit6 Digit7 Digit8 Digit9 Digit0 Minus Equal Backspace "
         "Tab KeyQ KeyW KeyE KeyR KeyT KeyY KeyU KeyI KeyO KeyP BracketLeft BracketRight Backslash CapsLock KeyA KeyS KeyD KeyF KeyG KeyH KeyJ KeyK KeyL Semicolon Quote Enter "
         "ShiftLeft KeyZ KeyX KeyC KeyV KeyB KeyN KeyM Comma Period Slash ShiftRight Fn ControlLeft AltLeft MetaLeft Space MetaRight AltRight ArrowLeft ArrowUp ArrowDown ArrowRight").split()
keys = room["layout"]()
assert len(keys) == len(NAMES)
(OUT / "shared/keyboard.json").write_text(json.dumps([[n, *(round(v / 1000, 5) for v in (x, -y, w, d))] for n, (_, x, y, w, d) in zip(NAMES, keys)], separators=(",", ":")), encoding="utf-8")

def bare_screen(phone, colour, cover=False):
    """a wallpaper of the main page, without icons: its place in src/assets/screens"""
    return f"without-icons/{'iphone-18-pro' if phone == 'iphone' else 'iphone-duo'}/{colour.lower().replace(' ', '-')}{'-cover' if cover else ''}.webp"
bare = {"macbook-blue.jpg": "without-icons/macbook-pro/blue.webp"}
for name in ("iphone", "duo"):
    finishes = json.loads((COLOURS / f"{name}.colours.json").read_text(encoding="utf-8"))
    bare |= {f[k]: bare_screen(name, f["name"], k == "cover") for f in finishes for k in ("screen", "cover") if k in f}
    small = [dict(name=f["name"], hex=f["hex"], screens=[bare_screen(name, f["name"], k == "cover") for k in ("screen", "cover") if k in f], parts=f["parts"]) for f in finishes]
    (OUT / f"colours/{name}.json").write_text("[\n" + ",\n".join("  " + json.dumps(f) for f in small) + "\n]\n", encoding="utf-8")
screens = [(f["screen"], 900) for f in json.loads((COLOURS / "iphone.colours.json").read_text(encoding="utf-8"))]
for name, most in [*screens, ("macbook-blue.jpg", 1700), *[(f"duo-{k}.jpg", 1300) for k in ("day", "night")], *[(f"duo-cover-{k}.jpg", 800) for k in ("day", "night")]]:
    im = Image.open(WALLPAPERS / name).convert("RGB")
    (OUT / "screens" / bare[name]).parent.mkdir(parents=True, exist_ok=True)
    w = min(im.width, most)
    im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(OUT / "screens" / bare[name], quality=88, method=6)

# the lenses: 6.4 mm around the middle of each, side by side. The still shows 150 mm from top to bottom
LENSES, R = [(-.0226, .0614), (-.0226, .0446), (-.0056, .053)], .0064
still = Image.open(ORIGINALS / "stills/iphone-back.png").convert("RGBA")
flat = Image.new("RGBA", still.size, "#000"); flat.alpha_composite(still)
box, px = still.getchannel("A").getbbox(), still.height / .15
strip = Image.new("RGB", (288 * 4, 288))
for i, (x, y) in enumerate(LENSES):
    cx, cy = (box[0] + box[2]) / 2 + x * px, (box[1] + box[3]) / 2 - y * px
    strip.paste(flat.convert("RGB").resize((288, 288), Image.LANCZOS, (cx - R * px, cy - R * px, cx + R * px, cy + R * px)), (288 * i, 0))
FLASH, F = (.024, .062), .0022 * 1.14                       # and the flash, as the fourth
cx, cy = (box[0] + box[2]) / 2 + FLASH[0] * px, (box[1] + box[3]) / 2 - FLASH[1] * px
strip.paste(flat.convert("RGB").resize((288, 288), Image.LANCZOS, (cx - F * px, cy - F * px, cx + F * px, cy + F * px)), (288 * 3, 0))
strip.save(OUT / "shared/lenses.webp", quality=92, method=6)
print("done")

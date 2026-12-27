"""Put Apple's logo on a finished 3D model: a thin shape that follows the surface, a part of its own called "logo".

add_logo(file, product) does it for one model. site_models.py and apple-drafts/pack_web.py call it after they pack a model, so you never run this by hand. It needs numpy.
The places and sizes were measured on photos of the real products (Wikimedia Commons: "Original iPhone rear", "iPhone 7 - A1778", "Back of the iPhone 13 Pro", "iPhone 18 Pro Max rear", "iPhone Duo rear",
"M2 Macbook Air Midnight model - 2", "Apple AirTag.svg", "Back side of iPod nano red" and others). The real logo is flat in the surface; here it lies 0.04 mm above it, which nobody can see.
"""
import functools
import json
import re
import struct

import numpy as np

# the outline: a body with the bite, and the leaf. y goes down, as in every SVG
OUTLINE = (
    "M788.1 340.9c-5.8 4.5-108.2 62.2-108.2 190.5 0 148.4 130.3 200.9 134.2 202.2-.6 3.2-20.7 71.9-68.7 141.9-42.8 61.6-87.5 123.1-155.5 123.1s-85.5-39.5-164-39.5"
    "c-76.5 0-103.7 40.8-165.9 40.8s-105.6-57-155.5-127C46.7 790.7 0 663 0 541.8c0-194.4 126.4-297.5 250.8-297.5 66.1 0 121.2 43.4 162.7 43.4 39.5 0 101.1-46 176.3-46 28.5 0 130.9 2.6 198.3 99.2z"
    "m-234-181.5c31.1-36.9 53.1-88.1 53.1-139.3 0-7.1-.6-14.3-1.9-20.1-50.6 1.9-110.8 33.7-147.1 75.8-28.5 32.4-55.1 83.6-55.1 135.5 0 7.8 1.3 15.6 1.9 18.1 3.2.6 8.4 1.3 13.6 1.3 45.4 0 102.5-30.4 135.5-71.3z"
)
ABOVE = 0.00004  # metres

# the lid lit up until 2016, and again since the MacBook Pro of late 2026
GLOWS = {f"macbook-{n}" for n in (
    "air-2008 air-11-2010 air-13-2010 aluminium black white-2006 white-unibody pro-13-unibody pro-13-retina "
    "pro-15-2006 pro-15-unibody pro-15-retina pro-17-2006 pro-17-unibody pro-proled-xdr-14").split()}

# which part it lies on, how far down its middle is (0 is the top of the product, 1 the bottom), and its height, as a part of the height of the product
PHONES = {"2007": (0.225, 0.14), "2008": (0.225, 0.14), "2009": (0.225, 0.14), "2010": (0.25, 0.135), "2011": (0.25, 0.135)}
UPPER_PHONES = "2012 2013 c-2013 se-2016 2014 plus-2014 2015 plus-2015 2016 plus-2016 eight-2017 plus-2017 2017 2018 max-2018 xsmax-2018 xr-2018".split()
IPODS = {
    "ipod-mini": (0.265, 0.115), "ipod-mini-2": (0.265, 0.115), "ipod-nano": (0.33, 0.11), "ipod-nano-2": (0.35, 0.11), "ipod-nano-3": (0.36, 0.16),
    "ipod-nano-4": (0.35, 0.11), "ipod-nano-5": (0.42, 0.11), "ipod-nano-6": (0.5, 0.3), "ipod-nano-7": (0.36, 0.13),
    "ipod-shuffle": (0.4, 0.1), "ipod-shuffle-2": (0.5, 0.3), "ipod-shuffle-3": (0.42, 0.13), "ipod-shuffle-4": (0.5, 0.3),
    "ipod-touch": (0.37, 0.115), "ipod-touch-2": (0.37, 0.115), "ipod-touch-3": (0.37, 0.115), "ipod-touch-4": (0.37, 0.115),
    "ipod-touch-5": (0.41, 0.105), "ipod-touch-6": (0.41, 0.105), "ipod-touch-7": (0.41, 0.105),
}


def family_of(product):
    return next((f for f in ("macbook", "airpods", "airtag", "ipod") if product.startswith(f)), "iphone")


def place_of(product):
    """how far down, and how high"""
    family = family_of(product)
    if family == "macbook":
        return 0.5, 0.2
    if family == "airtag":
        return 0.5, 0.35
    if family == "ipod":
        return IPODS.get(product, (0.3, 0.13))
    if product == "duo-2026":
        return 0.5, 0.17
    if product in PHONES:
        return PHONES[product]
    if product in UPPER_PHONES:
        return 0.26, 0.128
    if product in ("2026", "promax-2026", "pro-2025", "promax-2025"):
        return 0.61, 0.128  # in the middle of the glass below the cameras
    return 0.5, 0.128


# ---- colour ----


def mix(a, b, part):
    return "#" + "".join("%02x" % round(int(a[i:i + 2], 16) * (1 - part) + int(b[i:i + 2], 16) * part) for i in (1, 3, 5))


def lightness(colour):
    return sum(int(colour[i:i + 2], 16) * w for i, w in ((1, 0.3), (3, 0.59), (5, 0.11))) / 255


def logo_colour(product, surface):
    """the colour of the logo on a product of this colour"""
    family = family_of(product)
    if product in GLOWS:
        return "#f4f6fa"
    if family == "airtag":
        return "#fbfbfc"
    if product == "2007":
        return "#17171a"
    if product in ("2008", "2009", "2010", "2011"):
        return "#a4a6aa"
    light = lightness(surface)
    if family == "ipod":
        parts = [int(surface[i:i + 2], 16) for i in (1, 3, 5)]
        if max(parts) - min(parts) < 24 or "touch" in product:
            return mix(surface, "#ffffff", 0.4) if light < 0.35 else mix(surface, "#000000", 0.45)
        return mix(surface, "#ffffff", 0.75)
    if light < 0.2:
        return mix(surface, "#ffffff", 0.24)
    if family == "macbook" or product in UPPER_PHONES:
        return mix(surface, "#000000", 0.6)
    return mix(surface, "#000000", 0.18 if light > 0.75 else 0.34)  # since 2019: only a little darker than the glass


def finish_of(product):
    """how much it is like metal, and how rough"""
    if product in GLOWS:
        return 0, 0.4
    family = family_of(product)
    if family == "airtag":
        return 0.4, 0.5
    if family == "ipod":
        return 0.5, 0.4
    if family == "iphone" and product not in PHONES and product not in UPPER_PHONES:
        return 0.5, 0.3
    return 0.85, 0.2


# ---- shape ----


def outlines():
    """the two outlines as points, one unit high, with 0 in the middle and y up"""
    shapes, at, start = [], np.zeros(2), np.zeros(2)
    for letter, numbers in re.findall(r"([MmCcSsz])([^MmCcSsz]*)", OUTLINE):
        n = [float(v) for v in re.findall(r"-?(?:\d+\.\d+|\.\d+|\d+)", numbers)]
        base = lambda: at if letter.islower() else np.zeros(2)
        if letter in "Mm":
            at = base() + n
            start = at
            shapes.append([at])
            handle = at
        elif letter in "CcSs":
            width = 6 if letter in "Cc" else 4
            for k in range(0, len(n), width):
                zero, points = base(), [np.array(n[k + i:k + i + 2]) for i in range(0, width, 2)]
                points = [zero + p for p in points]
                if letter in "Ss":
                    points.insert(0, 2 * at - handle)
                a, b, end = points
                for t in np.linspace(0, 1, 13)[1:]:
                    shapes[-1].append((1 - t) ** 3 * at + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3 * end)
                handle, at = b, end
        else:
            at = start
    everything = np.concatenate([np.array(s) for s in shapes])
    low, high = everything.min(0), everything.max(0)
    middle, size = (low + high) / 2, high[1] - low[1]
    out = []
    for shape in shapes:
        points = (np.array(shape) - middle) / size * [1, -1]
        keep = np.linalg.norm(points - np.roll(points, 1, 0), axis=1) > 1e-6
        points = points[keep]
        x, y = points.T
        if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
            points = points[::-1]
        out.append(points)
    return out


def triangles(points):
    """cut an outline into triangles, ear by ear"""
    left, out = list(range(len(points))), []
    while len(left) > 3:
        ring = points[left]
        before, after = np.roll(ring, 1, 0), np.roll(ring, -1, 0)

        def beside(a, b):
            """for every corner (rows) and every point (columns): is the point on the inner side of a to b?"""
            way = (b - a)[:, None]
            to = ring[None] - a[:, None]
            return way[..., 0] * to[..., 1] - way[..., 1] * to[..., 0]

        inside = (beside(before, ring) >= 0) & (beside(ring, after) >= 0) & (beside(after, before) >= 0)
        turn = (ring - before)[:, 0] * (after - ring)[:, 1] - (ring - before)[:, 1] * (after - ring)[:, 0]
        # its own three corners always count as inside
        ears = np.flatnonzero((turn > 1e-12) & (inside.sum(1) <= 3))
        k = ears[np.linalg.norm(before - after, axis=1)[ears].argmin()]  # the shortest cut first gives the best triangles
        out.append((left[k - 1], left[k], left[(k + 1) % len(left)]))
        left.pop(k)
    return [*out, tuple(left)]


@functools.cache
def cut():
    points, faces = [], []
    for outline in outlines():
        faces += [tuple(i + len(points) for i in face) for face in triangles(outline)]
        points += list(outline)
    return points, faces


def shape(longest):
    """points and triangles, with no side longer than this, so the shape can bend with a round surface"""
    points, faces = (list(part) for part in cut())
    while True:
        middles = {}

        def between(a, b):
            if np.linalg.norm(points[a] - points[b]) <= longest:
                return None
            key = (min(a, b), max(a, b))
            if key not in middles:
                middles[key] = len(points)
                points.append((points[a] + points[b]) / 2)
            return middles[key]

        new = []
        for a, b, c in faces:
            ab, bc, ca = between(a, b), between(b, c), between(c, a)
            ring = [p for p in (a, ab, b, bc, c, ca) if p is not None]
            if len(ring) == 6:
                new += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            elif len(ring) == 3:
                new.append((a, b, c))
            else:
                first = ring.index(next(p for p in (ab, bc, ca) if p is not None))
                ring = ring[first:] + ring[:first]
                new += [(ring[0], ring[i], ring[i + 1]) for i in range(1, len(ring) - 1)]
        faces = new
        if not middles:
            return np.array(points), np.array(faces)


# ---- on the model ----

KINDS = {5120: ("i1", 127), 5121: ("u1", 255), 5122: ("<i2", 32767), 5123: ("<u2", 65535), 5125: ("<u4", 1), 5126: ("<f4", 1)}


def numbers(g, data, index):
    a = g["accessors"][index]
    view = g["bufferViews"][a["bufferView"]]
    kind, top = KINDS[a["componentType"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    size = np.dtype(kind).itemsize
    step = view.get("byteStride", size * width) // size
    at = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    flat = np.frombuffer(data, kind, (a["count"] - 1) * step + width, at)
    out = np.stack([flat[k::step][: a["count"]] for k in range(width)], 1)
    return out / top if a.get("normalized") else out


def surface(g, data, node):
    """the points, directions and triangles of a part, in the numbers of what it belongs to"""
    (part,) = g["meshes"][node["mesh"]]["primitives"]
    assert "rotation" not in node, node["name"]
    points = numbers(g, data, part["attributes"]["POSITION"]) * node.get("scale", [1, 1, 1]) + node.get("translation", [0, 0, 0])
    return points, numbers(g, data, part["attributes"]["NORMAL"]).astype(float), numbers(g, data, part["indices"])[:, 0].reshape(-1, 3).astype(int)


def directions(product, points, faces):
    """which way the surface looks, and which way is up on it"""
    if family_of(product) == "macbook":  # the lid leans back: take the largest flat side that looks away from you
        a, b, c = (points[faces[:, k]] for k in range(3))
        looks = np.cross(b - a, c - a)
        behind = looks[looks[:, 2] < 0]
        area = np.linalg.norm(behind, axis=1)
        largest = behind[area.argmax()] / area.max()
        same = behind[(behind / area[:, None]) @ largest > 0.999].sum(0)
        out = same / np.linalg.norm(same)
        up = np.cross(out, [1, 0, 0])
        return out, up * np.sign(up[1])
    return np.array([0, 0, 1.0 if family_of(product) == "iphone" else -1.0]), np.array([0, 1.0, 0])


def lay(product, points, normals, faces, whole, longest=0.25):
    """the logo on this surface. whole: the lowest and highest point of the product. longest: the longest side of a triangle"""
    out, up = directions(product, points, faces)
    right = np.cross(up, out)
    down, part = place_of(product)
    along = points @ up
    low, high = (along.min(), along.max()) if family_of(product) == "macbook" else whole
    height = part * (high - low)
    across = points @ right
    middle_x, middle_y = (across.min() + across.max()) / 2, high - down * (high - low)
    flat, logo_faces = shape(longest)
    u, v = (flat * height + [middle_x, middle_y]).T

    # look straight at the surface, and take what is nearest
    tri = np.stack([across, along, points @ out], 1)[faces]
    near = (tri[:, :, 0].min(1) <= u.max()) & (tri[:, :, 0].max(1) >= u.min()) & (tri[:, :, 1].min(1) <= v.max()) & (tri[:, :, 1].max(1) >= v.min())
    tri, directions_of = tri[near], normals[faces[near]]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    whole_area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    seen = abs(whole_area) > 1e-16
    a, b, c, whole_area, directions_of = a[seen], b[seen], c[seen], whole_area[seen], directions_of[seen]
    placed, looking = [], []
    for x, y in zip(u, v):
        wb = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / whole_area
        wc = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / whole_area
        inside = np.flatnonzero((wb >= -1e-6) & (wc >= -1e-6) & (wb + wc <= 1 + 1e-6))
        assert len(inside), f"{product}: the logo hangs over the edge"
        depth = a[inside, 2] * (1 - wb[inside] - wc[inside]) + b[inside, 2] * wb[inside] + c[inside, 2] * wc[inside]
        k = inside[depth.argmax()]
        n = directions_of[k, 0] * (1 - wb[k] - wc[k]) + directions_of[k, 1] * wb[k] + directions_of[k, 2] * wc[k]
        n = n / np.linalg.norm(n)
        placed.append(right * x + up * y + out * depth.max() + n * ABOVE)
        looking.append(n)
    if longest == 0.25 and min(n @ looking[0] for n in looking) < 0.99999:  # a round back needs smaller triangles
        return lay(product, points, normals, faces, whole, 0.0007 / height)
    return np.array(placed), np.array(looking), logo_faces


def linear(colour):
    values = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [round(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 5) for v in values]


def colour_of(material):
    values = material.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1])[:3]
    return "#" + "".join("%02x" % round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in values)


def add_logo(file, product):
    """write the logo into this model. Returns its colour, or None for a product that has none"""
    family = family_of(product)
    if family == "airpods":
        return None
    raw = file.read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    g, data = json.loads(raw[20:20 + size]), raw[28 + size:]
    names = {n.get("name"): n for n in g["nodes"]}
    assert "logo" not in names, f"{file.name} has a logo already"
    parts = {"macbook": ["lid_shell"], "airtag": ["cap"], "ipod": ["clip", "back", "shell"], "iphone": ["panel", "back", "frame"]}[family]
    part = next(names[p] for p in parts if p in names)
    points, normals, faces = surface(g, data, part)
    boxes = [surface(g, data, n)[0][:, 1] for n in g["nodes"] if n.get("name") in ("frame", "frame_body", "back", "shell", "cap")]
    if family == "airtag" or part["name"] == "clip":
        boxes = [points[:, 1]]
    whole = (min(b.min() for b in boxes), max(b.max() for b in boxes)) if boxes else None
    places, looks, logo_faces = lay(product, points, normals, faces, whole)

    own = g["materials"][g["meshes"][part["mesh"]]["primitives"][0]["material"]]
    colour = logo_colour(product, colour_of(own))
    metal, rough = finish_of(product)
    material = {"name": "logo", "pbrMetallicRoughness": {"baseColorFactor": [*linear(colour), 1], "metallicFactor": metal, "roughnessFactor": rough}}
    if product in GLOWS:
        material["emissiveFactor"] = [0.75, 0.78, 0.82]
    g["materials"].append(material)

    data = data + b"\0" * (-len(data) % 4)
    first = len(g["accessors"])
    small = len(places) < 65536
    for values, kind, extra in (
        (places.astype("<f4"), 5126, {"type": "VEC3", "min": places.astype("<f4").min(0).tolist(), "max": places.astype("<f4").max(0).tolist()}),
        (looks.astype("<f4"), 5126, {"type": "VEC3"}),
        (logo_faces.ravel().astype("<u2" if small else "<u4"), 5123 if small else 5125, {"type": "SCALAR"}),
    ):
        block = values.tobytes()
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(data), "byteLength": len(block)})
        g["accessors"].append({"bufferView": len(g["bufferViews"]) - 1, "componentType": kind, "count": len(values), **extra})
        data += block + b"\0" * (-len(block) % 4)
    g["meshes"].append({"name": "logo", "primitives": [{"attributes": {"POSITION": first, "NORMAL": first + 1}, "indices": first + 2, "material": len(g["materials"]) - 1}]})
    g["nodes"].append({"name": "logo", "mesh": len(g["meshes"]) - 1})
    me, beside = len(g["nodes"]) - 1, g["nodes"].index(part)
    group = next((n for n in g["nodes"] if beside in n.get("children", [])), None)
    (group["children"] if group else g["scenes"][0]["nodes"]).append(me)
    g["buffers"] = [{"byteLength": len(data)}]
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    file.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(data)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + data)
    return colour

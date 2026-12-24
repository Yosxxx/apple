"""The photo studio: shapes, real materials, softboxes, cameras and the small web files.

Everything is modelled in millimetres (1 Blender unit = 1 mm), standing up: +X right, +Z up, -Y towards you at yaw 0.
A phone shows its BACK towards -Y and its screen towards +Y. A laptop's front edge is towards -Y, its feet on Z = 0.
In the web file the same thing is in metres with +Y up and the -Y side facing +Z.
"""
import json, math, pathlib, struct, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import COLOURS, ORIGINALS, TOOLS, WALLPAPERS
sys.path[:0] = [str(TOOLS / "backgrounds"), str(TOOLS / "preview")]
from stage import link, material, srgb
from add_wallpaper import add as add_picture

WEB = False                                                 # True while the light version for the web page is built
def fine(film, web):
    """how many steps to use: many for the pictures, few for the web file"""
    return web if WEB else film

# ---- shapes ----
def outline(w, h, r, n=None, flow=.0):
    """a rounded rectangle as N x 2 points, anticlockwise. flow 0 is a plain arc, up to 1 lets the curve run on into the sides like Apple's corners"""
    n = n or fine(40, 12)
    r = max(min(r, w / 2 - 1e-3, h / 2 - 1e-3), 1e-3)
    q = np.linspace(0, np.pi / 2, n + 1)
    reach = min(r * (1 + .28 * flow), w / 2 - 1e-3, h / 2 - 1e-3)
    p = 2 + .55 * flow                                      # a slightly squarer curve over a longer run
    c, s = np.cos(q) ** (2 / p) * reach, np.sin(q) ** (2 / p) * reach
    a, b = w / 2 - reach, h / 2 - reach
    return np.vstack([np.column_stack([a + c, b + s]), np.column_stack([-a - s, b + c]), np.column_stack([-a - c, -b - s]), np.column_stack([a + s, -b - c])])

def make(name, verts, faces, smooth=35):
    """a mesh from points and faces (lists of any length); smooth: edges sharper than this many degrees stay sharp"""
    me = bpy.data.meshes.new(name)
    V, faces = np.asarray(verts, float), [tuple(map(int, f)) for f in faces]
    C = V - V.mean(0)                                       # make sure the outside is outside
    T = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])
    if np.einsum("ij,ij->", C[T[:, 0]], np.cross(C[T[:, 1]], C[T[:, 2]])) < 0:
        faces = [f[::-1] for f in faces]
    me.from_pydata(V.tolist(), [], faces)
    me.validate(); me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return shade(ob, smooth)

def shade(ob, smooth=35):
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(smooth)); me.update()
    return ob

def loft(name, rings, smooth=35, caps=True):
    """a skin over rings of equal length (each N x 3), closed at both ends"""
    n, V = len(rings[0]), np.vstack(rings)
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    if caps:
        F += [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return make(name, V, F, smooth)

def slab(name, w, h, r, y0, y1, back=0, front=0, flow=0, at=(0, 0), n=None, steps=None):
    """an upright plate from y0 (towards you) to y1, w wide and h high, corners r.
    back / front: how far the edge is rounded on the y0 side and the y1 side; a number, or (inwards, along y) for a soft uneven curve"""
    steps = steps or fine(14, 5)
    pair = lambda e: (e, e) if np.isscalar(e) else e
    (bi, bd), (fi, fd) = pair(back), pair(front)
    q = np.linspace(0, np.pi / 2, steps + 1)
    side = [(bi * (1 - np.sin(a)), y0 + bd * (1 - np.cos(a))) for a in q] if bi else [(0, y0)]
    side += [(fi * (1 - np.cos(a)), y1 - fd * (1 - np.sin(a))) for a in q] if fi else [(0, y1)]
    rings = []
    for cut, y in side:
        o = outline(w - 2 * cut, h - 2 * cut, max(r - cut, .02), n, flow)
        rings.append(np.column_stack([o[:, 0] + at[0], np.full(len(o), y), o[:, 1] + at[1]]))
    return loft(name, rings)

def lie(ob):
    """turn an upright plate to lie flat: its y0 side becomes the top (for keys, trackpads, laptop shells). y becomes -z, z becomes y"""
    ob.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))); ob.data.update()
    return ob

def revolve(name, profile, at=(0, 0, 0), axis="y", segs=None, smooth=35):
    """spin (radius, height) points round an axis. axis "y": height goes towards you (-Y), as for lenses; "z": height goes up"""
    segs = segs or fine(128, 40)
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    V, F, rows = [], [], []
    for r, h in profile:
        if r < 1e-6:
            rows.append([len(V)]); V.append((0, 0, h))
        else:
            rows.append(list(range(len(V), len(V) + segs))); V += [(r * math.cos(t), r * math.sin(t), h) for t in a]
    for p, q in zip(rows, rows[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            if len(p) > 1 and len(q) > 1: F.append((p[k], p[j], q[j], q[k]))
            elif len(p) > 1: F.append((p[k], p[j], q[0]))
            elif len(q) > 1: F.append((p[0], q[j], q[k]))
    V = np.array(V)
    if axis == "y":
        V = V[:, [0, 2, 1]] * [1, -1, 1]
    return make(name, V + np.array(at), F, smooth)

def box(name, size, at=(0, 0, 0)):
    x, y, z = np.array(size) / 2
    V = np.array([(a, b, c) for c in (-z, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]) + np.array(at)
    return make(name, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

def rod(name, r, length, at=(0, 0, 0), axis="x", segs=None):
    """a plain cylinder"""
    segs = segs or fine(48, 16)
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    c, s, o = r * np.cos(a), r * np.sin(a), np.ones(segs) * length / 2
    order = dict(x=lambda k: (k * o, c, s), y=lambda k: (s, k * o, c), z=lambda k: (c, s, k * o))[axis]
    return loft(name, [np.column_stack(order(k)) + np.array(at) for k in (-1, 1)])

def join(name, obs):
    """several shapes as one mesh"""
    V, F, base = [], [], 0
    for ob in obs:
        M, me = ob.matrix_world, ob.data
        V += [M @ v.co for v in me.vertices]; F += [tuple(base + i for i in p.vertices) for p in me.polygons]
        base += len(me.vertices)
        bpy.data.objects.remove(ob)
    return make(name, V, F)

def apply(ob):
    """make the modifiers permanent"""
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear(); ob.data = me
    return ob

def cut(ob, *tools, smooth=35, how="DIFFERENCE"):
    """take shapes out of ob (or how="UNION" / "INTERSECT"); the tools are used up. Shapes must be closed"""
    bpy.context.view_layer.update()
    for t in tools:
        m = ob.modifiers.new("cut", "BOOLEAN"); m.operation, m.solver, m.object = how, "EXACT", t
    bpy.context.view_layer.update(); apply(ob)
    for t in tools:
        bpy.data.objects.remove(t)
    return shade(ob, smooth)

def soften(ob, width, segs=None, angle=30):
    """round every sharp edge a little, so it catches the light. This is what makes an edge look machined"""
    m = ob.modifiers.new("soften", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit, m.harden_normals = width, segs or fine(4, 1), "ANGLE", math.radians(angle), True
    apply(ob)
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    return ob

def subdivide(ob, levels):
    m = ob.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = levels
    return shade(apply(ob), 180)

# ---- materials ----
# name: what the part is called in <model>.colours.json and in the web file
def web_look(m, hex_, metal, rough, alpha=1):
    m["web"] = [*map(float, srgb(hex_)), metal, rough, alpha]
    return m

def shader(name, hex_, metal, rough, more={}, grain=None, web=None):
    """a Principled material. more: other sockets by name. grain: (size in mm, strength) of a fine bumpy surface. web: (metal, rough) if the web file needs other numbers"""
    def build(t):
        p = t.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in {"Base Color": (*srgb(hex_), 1), "Metallic": metal, "Roughness": rough, **more}.items():
            p.inputs[k].default_value = v
        if grain:
            at, n, b = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "Bump"))
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1 / grain[0], 2
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = grain[1], grain[0] * .3
            link(t, (at.outputs["Object"], n.inputs["Vector"]), (n.outputs[0], b.inputs["Height"]), (b.outputs[0], p.inputs["Normal"]))
        return p.outputs[0]
    return web_look(material(name, build), hex_, *(web or (metal, rough)))

aluminium = lambda name, hex_, rough=.34: shader(name, hex_, 1, rough, grain=(.09, .10), web=(.9, rough))          # bead blasted and anodised
steel = lambda name, hex_, rough=.09: shader(name, hex_, 1, rough, web=(.95, .16))                                # polished
satin_glass = lambda name, hex_, rough=.42: shader(name, hex_, 0, rough, {"Coat Weight": .35, "Coat Roughness": .28, "Specular IOR Level": .5}, web=(0, rough))   # the matt glass back of a Pro
gloss_glass = lambda name, hex_: shader(name, hex_, 0, .35, {"Coat Weight": 1, "Coat Roughness": .015, "Coat IOR": 1.5}, web=(0, .1))        # clear glass over colour
gloss_plastic = lambda name, hex_: shader(name, hex_, 0, .11, {"Subsurface Weight": .12, "Subsurface Radius": (1.2, 1.0, .8), "Subsurface Scale": 1.0, "IOR": 1.46, "Coat Weight": .3, "Coat Roughness": .03}, web=(0, .16))
silicone = lambda name, hex_: shader(name, hex_, 0, .48, {"Subsurface Weight": .5, "Subsurface Radius": (2.4, 2.0, 1.7), "Subsurface Scale": 1.0, "IOR": 1.41, "Sheen Weight": .1}, web=(0, .5))
plastic = lambda name, hex_, rough=.5: shader(name, hex_, 0, rough, grain=(.16, .12), web=(0, rough))              # keys, feet
dark = lambda name, hex_="#040405": shader(name, hex_, 0, .8, {"Specular IOR Level": .2}, web=(0, .9))            # the inside of holes
face_glass = lambda name, hex_="#040405": shader(name, hex_, 0, .06, {"IOR": 1.5}, web=(0, .1))                    # the glass round a screen
coated = lambda name, hex_, film=420, rough=.02: shader(name, hex_, .0, rough, {"IOR": 1.8, "Coat Weight": 1, "Coat Roughness": .01, "Thin Film Thickness": float(film), "Thin Film IOR": 1.38}, web=(1, .06))   # lens elements: dark glass with a coating that reflects blue, green or violet by its thickness in nm

def clear_glass(name, hex_="#05050a", shine=1.0):
    """a thin clear pane: you see through it, and it reflects more the flatter you look at it"""
    def build(t):
        see, gloss, mix, f = (t.nodes.new("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfGlossy", "MixShader", "Fresnel"))
        gloss.inputs["Roughness"].default_value, f.inputs["IOR"].default_value = .01, 1 + .5 * shine
        link(t, (f.outputs[0], mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (gloss.outputs[0], mix.inputs[2]))
        return mix.outputs[0]
    return web_look(material(name, build), hex_, 0, .03, .14)

def screen(name, picture, power=1.0):
    """a lit screen under glass; the picture shows its true colours. Give the part's faces to lay_picture() too"""
    def build(t):
        tex, p = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeBsdfPrincipled")
        tex.image, tex.extension, tex.interpolation = bpy.data.images.load(str(picture)), "EXTEND", "Cubic"
        for k, v in {"Base Color": (0, 0, 0, 1), "Roughness": .05, "IOR": 1.33, "Specular IOR Level": .2, "Emission Strength": power}.items():
            p.inputs[k].default_value = v
        link(t, (tex.outputs["Color"], p.inputs["Emission Color"]))
        return p.outputs[0]
    m = web_look(material(name, build), "#000000", 0, .2)
    m["picture"] = str(picture)
    return m

def lay_picture(ob, mirror=True):
    """spread the picture over the part, by width and height. mirror: the screen faces +Y, as on a phone. Do this while the screen is upright"""
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    i = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", i)
    x, z = (-v[:, 0] if mirror else v[:, 0]), v[:, 2]
    uv = np.column_stack([(x - x.min()) / np.ptp(x), (z - z.min()) / np.ptp(z)])
    me.uv_layers.new(name="uv").data.foreach_set("uv", uv[i].astype(np.float32).ravel())
    return ob

# ---- the product ----
PARTS, GROUPS, FINISH = [], {}, {}
FLAT = set()                                               # names of the parts that should not mirror the lamps in front
def tone(name, hex_):
    """the colour of a part in the finish that is being made (from <model>.colours.json), or the given one"""
    return FINISH.get("materials", {}).get(name, hex_)

def part(ob, mat, group=None, web=True):
    """add a finished shape to the product. web False: only in the pictures; "only": only in the web file"""
    if web == "only" and not WEB or web is False and WEB:
        bpy.data.objects.remove(ob)
        return None
    ob.data.materials.clear(); ob.data.materials.append(mat)
    ob["group"] = group or ""
    PARTS.append(ob)
    return ob

def group(name, pivot=(0, 0, 0)):
    """a set of parts that moves together, round this point: "lid", "bud_left" ..."""
    GROUPS[name] = pivot

def assemble():
    """hang the parts on their groups, and the groups on one root"""
    root = bpy.data.objects.new("root", None); bpy.context.collection.objects.link(root)
    for name, pivot in GROUPS.items():
        e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
        e.parent, e.location, e["rest"] = root, pivot, pivot
    for ob in PARTS:
        g = ob["group"]
        ob.parent = bpy.data.objects[g] if g else root
        ob.matrix_parent_inverse = Matrix.Translation(-Vector(GROUPS[g])) if g else Matrix()
    bpy.context.view_layer.update()
    return root

def corners(obs):
    """all points of some objects, where they are now"""
    out = []
    for ob in obs:
        v = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", v)
        M = np.array(ob.matrix_world); out.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.vstack(out)

# ---- light ----
def softbox(rig, at, w, h, power, hex_="#ffffff", spread=math.pi, seen=True, fade=.3):
    """a light at a place seen from the camera: x right, y up, z towards you, in product sizes; it always points at the product"""
    d = bpy.data.lights.new("softbox", "AREA")
    S = rig["size"]
    d.shape, d.size, d.size_y, d.color, d.spread = "RECTANGLE", w * S, h * S, srgb(hex_) if isinstance(hex_, str) else hex_, spread
    d.energy = power * S * S * w * h * 4
    d.use_nodes = True                                      # brightest in the middle, fading to nothing at its edges, so reflections look soft
    t = d.node_tree; t.nodes.clear()
    g, xyz, e, o = (t.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "Emission", "OutputLight"))
    link(t, (g.outputs["Parametric"], xyz.inputs[0]), (e.outputs[0], o.inputs[0]))
    ends = []
    for k in "XY":
        tent, r = t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeMapRange")
        tent.operation, r.interpolation_type = "PINGPONG", "SMOOTHERSTEP"; tent.inputs[1].default_value = .5
        for n, v in zip(("From Min", "From Max", "To Min", "To Max"), (0, fade, 0, 1)):
            r.inputs[n].default_value = v
        link(t, (xyz.outputs[k], tent.inputs[0]), (tent.outputs[0], r.inputs["Value"])); ends.append(r.outputs[0])
    both = t.nodes.new("ShaderNodeMath"); both.operation = "MULTIPLY"
    link(t, (ends[0], both.inputs[0]), (ends[1], both.inputs[1]), (both.outputs[0], e.inputs["Strength"]))
    ob = bpy.data.objects.new("softbox", d); bpy.context.collection.objects.link(ob)
    ob.parent, ob.location = rig, Vector(at) * S
    ob.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera, ob.visible_glossy = False, seen
    return ob

def room(rig, ahead, above, below, behind):
    """the soft light of the room itself, brighter in front and above"""
    w = bpy.context.scene.world
    t = w.node_tree; t.nodes.clear()
    at, up, fwd = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeVectorMath")
    M = rig.matrix_world.to_3x3().normalized()
    for n, axis in ((up, 1), (fwd, 2)):
        n.operation = "DOT_PRODUCT"; n.inputs[1].default_value = M.col[axis]
        t.links.new(at.outputs["Generated"], n.inputs[0])
    def ramp(source, a, b):
        r = t.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (-.7, .8, a, b)):
            r.inputs[k].default_value = v
        t.links.new(source.outputs["Value"], r.inputs["Value"])
        return r
    m = t.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"
    a, b = ramp(up, below, above), ramp(fwd, behind, ahead)
    bg, out = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeOutputWorld")
    link(t, (a.outputs[0], m.inputs[0]), (b.outputs[0], m.inputs[1]), (m.outputs[0], bg.inputs["Strength"]), (bg.outputs[0], out.inputs[0]))
    bg.inputs["Color"].default_value = (1, 1, 1, 1)

def flat_glass():
    """the shiny parts that are as flat as a mirror: screens and glass backs"""
    found = []
    for ob in PARTS:
        me, p = ob.data, next((n for n in ob.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not p or p.inputs["Metallic"].default_value > .5 or min(p.inputs["Roughness"].default_value, p.inputs["Coat Roughness"].default_value if p.inputs["Coat Weight"].default_value > .3 else 1) > .15:
            continue
        a, n = np.empty(len(me.polygons)), np.empty(len(me.polygons) * 3)
        me.polygons.foreach_get("area", a); me.polygons.foreach_get("normal", n)
        if a[np.abs(n.reshape(-1, 3)[:, 1]) > .999].sum() > .6 * a.sum():
            found.append(ob)
    return found

def lamp(rig, at, w, h, power, **more):
    """a softbox in front. Flat glass would show it as a grey smudge, so there it gives light but no reflection, like a lamp that is flagged off"""
    first = softbox(rig, at, w, h, power, **more)
    flats = FLAT and [ob for ob in PARTS if ob.name in FLAT]
    if flats:
        second = softbox(rig, at, w, h, power, **{**more, "seen": False})
        for one, obs in ((first, [ob for ob in PARTS if ob not in flats]), (second, flats)):
            c = bpy.data.collections.new("lit"); one.light_linking.receiver_collection = c
            for ob in obs:
                c.objects.link(ob)

def light_up(rig, shot):
    """two set-ups. day: a bright room, for the product pages. stage: a dark room with coloured light from behind, for the history"""
    if shot.get("rig") == "stage":
        room(rig, 1, .55, .12, .35)
        lamp(rig, (-1.5, 1.6, 1.7), 1.7, 1.9, 5)
        lamp(rig, (2.1, .2, .9), .34, 2.6, 6)
        rim = np.array(shot["rim"])
        softbox(rig, (-2.0, .2, -1.0), .7, 2.6, 9, rim)
        softbox(rig, (1.8, .5, -1.5), .8, 2.4, 8, rim)
    else:
        room(rig, 1, 1.15, .55, .22)
        lamp(rig, (-1.5, 1.6, 1.5), 1.7, 1.9, 3.6)
        lamp(rig, (2.1, .25, .6), .34, 2.6, 4)
        lamp(rig, (-2.2, .1, -.5), .3, 2.4, 2)
    more = shot.get("lights")
    if more:
        more(rig)

# ---- pictures ----
def shoot(name, shot, root, quality, out):
    s = bpy.context.scene
    w, h = (max(8, round(v * quality)) for v in shot["box"])
    for old in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("rig")]:
        bpy.data.objects.remove(old)
    # move the groups
    hidden = set(shot.get("hide", "").split())
    for g in GROUPS:
        e = bpy.data.objects[g]
        e.location = Vector(e["rest"]) + Vector((shot.get("nudge", {}).get(g, 0) * 1000, 0, 0)) + Vector(shot.get("shift", {}).get(g, (0, 0, 0)))
        e.rotation_euler = (shot.get("lid", 0) if g == "lid" else 0, 0, shot.get("turn", {}).get(g, 0))
    root.matrix_world = Matrix(); bpy.context.view_layer.update()
    shown = [ob for ob in PARTS if ob["group"] not in hidden]
    for ob in PARTS:
        ob.hide_render = ob not in shown
    if "pose" in shot:                                      # turned round its own middle, exactly as the scroll page does it
        turn, tip, roll = shot["pose"]
        p = corners(shown); mid = (p.min(0) + p.max(0)) / 2
        Y, X, Z = Matrix.Rotation(turn, 4, "Z"), Matrix.Rotation(tip, 4, "X"), Matrix.Rotation(-roll, 4, "Y")
        root.matrix_world = Z @ X @ Y @ Matrix.Translation(-Vector(mid)); bpy.context.view_layer.update()
    tx, ty, tz = (v * 1000 for v in shot.get("target", (0, 0, 0)))
    yaw, pitch, dist, half = shot.get("yaw", 0), shot.get("pitch", 0), shot["dist"] * 1000, shot["half"] * 1000
    target = Vector((tx, -tz, ty))
    toward = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    right = Vector((math.cos(yaw), math.sin(yaw), 0)); up = toward.cross(right)
    M = Matrix((right, up, toward)).transposed().to_4x4()
    cam = bpy.data.cameras.new("cam"); eye = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(eye)
    eye.matrix_world = Matrix.Translation(target + toward * dist) @ M
    s.camera = eye
    shift = (0, 0)
    pts = corners(shown)
    if "slide" in shot:                                     # slide the picture by so many metres, without moving the camera
        shift = tuple(v * 1000 / half / 2 for v in shot["slide"])
    if "fit" in shot:                                       # zoom and slide the picture, without moving the camera, until the product fills it
        p = (pts - np.array(eye.location)) @ np.array(M.to_3x3())
        u, v = p[:, 0] / -p[:, 2] * dist, p[:, 1] / -p[:, 2] * dist
        half = max(np.ptp(u) / 2, np.ptp(v) / 2 * w / h) * (1 + 1 / w)
        cx = (u.max() + u.min()) / 2
        cy = v.min() + half * h / w if shot["fit"] == "bottom" else (v.max() + v.min()) / 2
        shift = (cx / half / 2, cy / half / 2)
    cam.sensor_fit, cam.sensor_width, cam.lens = "HORIZONTAL", 36, 18 * dist / half
    cam.shift_x, cam.shift_y = shift
    cam.clip_start, cam.clip_end = dist * .05, dist * 4
    if shot.get("blur"):                                    # (aperture radius in mm, distance in mm in front of the target that is sharp)
        cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, dist - shot["blur"][1], cam.lens / (2 * shot["blur"][0])
    rig = bpy.data.objects.new("rig", None); bpy.context.collection.objects.link(rig)
    middle = Vector((pts.min(0) + pts.max(0)) / 2)
    rig.matrix_world = Matrix.Translation(middle) @ M
    rig["size"] = float(np.ptp(pts, axis=0).max())
    bpy.context.view_layer.update()
    light_up(rig, shot)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.cycles.samples = max(16, round(shot.get("samples", 128) * min(1, quality * 1.4)))
    s.render.filepath = str(pathlib.Path(out) / (name + ".png"))
    bpy.ops.render.render(write_still=True)

def set_up():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear(); GROUPS.clear(); FLAT.clear()
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("room"); s.world.use_nodes = True
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    c = s.cycles
    c.device, c.use_denoising, c.denoiser, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", True, "OPENIMAGEDENOISE", True, .015
    c.caustics_reflective = c.caustics_refractive = False
    c.max_bounces, c.transparent_max_bounces, c.transmission_bounces = 10, 24, 8
    s.render.film_transparent, s.render.use_persistent_data = True, True
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.view_settings.view_transform = "Khronos PBR Neutral"  # keeps the colours of screens and paints true

# ---- the web file ----
def save_web(path):
    """write a small .glb: one node per part, its colours, and the picture on the part called "display" """
    data, views, accessors, meshes, materials, nodes = bytearray(), [], [], [], [], []
    def store(a, kind, target, box=False):
        data.extend(b"\0" * (-len(data) % 4))
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=target)); data.extend(a.tobytes())
        accessors.append(dict(bufferView=len(views) - 1, componentType={"f": 5126, "H": 5123, "I": 5125}[a.dtype.char if a.dtype.char != "L" else "I"], count=len(a) if kind != "SCALAR" else a.size, type=kind))
        if box:
            accessors[-1].update(min=a.min(0).tolist(), max=a.max(0).tolist())
        return len(accessors) - 1
    index, images, picture, total, by_group = {}, {}, None, 0, {g: [] for g in GROUPS}
    several = len({ob.data.materials[0]["picture"] for ob in PARTS if "picture" in ob.data.materials[0]}) > 1
    top = []
    for ob in PARTS:
        me, mat = ob.data, ob.data.materials[0]
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", tri)
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        no = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", no)
        turn = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]])
        p, n = turn(co.reshape(-1, 3)[vi[tri]] / 1000), turn(no.reshape(-1, 3)[tri])
        _, first, back = np.unique(np.round(np.hstack([p * 1e6, n * 200])).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        p, n, back = p[first].astype(np.float32), n[first].astype(np.float32), back.ravel()
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        if mat.name not in index:
            *c, metal, rough, alpha = mat["web"]
            index[mat.name] = len(materials)
            materials.append(dict(name=mat.name, pbrMetallicRoughness=dict(baseColorFactor=[*c, alpha], metallicFactor=metal, roughnessFactor=rough), **(dict(alphaMode="BLEND") if alpha < 1 else {})))
        attributes = dict(POSITION=store(p, "VEC3", 34962, True), NORMAL=store(n, "VEC3", 34962))
        if "picture" in mat and not several:
            picture = mat["picture"]
        elif "picture" in mat:                              # more than one screen: each brings its own picture
            uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)[tri][first] * [1, -1] + [0, 1]
            attributes["TEXCOORD_0"] = store(uv.astype(np.float32), "VEC2", 34962)
            if mat["picture"] not in images:
                raw = pathlib.Path(mat["picture"]).read_bytes()
                data.extend(b"\0" * (-len(data) % 4)); views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(raw))); data.extend(raw)
                images[mat["picture"]] = len(views) - 1
            materials[index[mat.name]].update(emissiveFactor=[1, 1, 1], emissiveTexture=dict(index=list(images).index(mat["picture"])))
        meshes.append(dict(name=ob.name, primitives=[dict(attributes=attributes, indices=store(back.astype(np.uint16 if len(p) < 65536 else np.uint32), "SCALAR", 34963), material=index[mat.name])]))
        node = dict(name=ob.name, mesh=len(meshes) - 1)
        g = ob["group"]
        if g:
            x, y, z = GROUPS[g]; node["translation"] = [-x / 1000, -z / 1000, y / 1000]
        (by_group[g] if g else top).append(len(nodes)); nodes.append(node)
        total += len(tri) // 3
    for g, children in by_group.items():
        x, y, z = GROUPS[g]
        top.append(len(nodes)); nodes.append(dict(name=g, children=children, translation=[x / 1000, z / 1000, -y / 1000]))
    data.extend(b"\0" * (-len(data) % 4))
    j = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=top)], nodes=nodes, meshes=meshes, materials=materials, accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(data))], **(dict(images=[dict(bufferView=v, mimeType="image/jpeg") for v in images.values()], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], textures=[dict(source=i, sampler=0) for i in range(len(images))]) if images else {})), separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    path = pathlib.Path(path)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(j) + len(data), len(j), 0x4E4F534A) + j + struct.pack("<II", len(data), 0x004E4942) + data)
    print(f"web: {path.name} {total:,} triangles, {path.stat().st_size:,} bytes")
    if picture:
        add_picture(path, pathlib.Path(picture), mirror=path.stem != "macbook")

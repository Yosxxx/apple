"""The laptop: a 14-inch class study model, built open with the lid at 105 degrees.

The base is drawn as it lies on the table. The lid is drawn upright round its hinge, then tilted back into place;
turning the group "lid" by +105 degrees (1.8326) about X shuts it again.
"""
from studio import *
from mathutils.bvhtree import BVHTree

W, D, R, FLOW = 312, 221, 11, .5                            # outer size and corners
FOOT, DECK = .8, 11.2                                       # underside and top of the base; the feet stand on 0
LID, TOP = 11.5, 15.5                                       # underside and top of the shut lid
HY, HZ, OPEN = 107.6, 8, math.radians(105)                  # the hinge, and how far the lid is open
P, GAP = 18.9, 2.0                                          # from key to key, and the gap between two
KY, KW, KD = 37.4, 14.5 * P + 1, 6 * P + 1                  # the keyboard well
KT, DIP = DECK - .05, .28                                   # top of the keys, and how deep they are dished
TY, TW, TD = -66, 125, 79                                   # the trackpad

def blasted(name, hex_):
    """bead-blasted aluminium: a silky metal that also scatters some light, so it stays bright where it mirrors a dark room"""
    return shader(name, hex_, .5, .47, {"Specular IOR Level": .7}, grain=(.09, .09), web=(.85, .38))

# ---- shapes that lie flat ----
def stack(name, w, h, r, profile, at=(0, 0), n=None, flow=0):
    """rounded rectangles on top of each other; profile: (how much bigger on every side, height)"""
    rings = []
    for g, z in profile:
        o = outline(w + 2 * g, h + 2 * g, max(r + g, .02), n, flow) + np.array(at)
        rings.append(np.column_stack([o, np.full(len(o), z)]))
    return loft(name, rings)

def pocket(w, h, r, floor, lip, at):
    """a tool that cuts a pocket into the deck and rounds its rim"""
    q = np.linspace(0, math.radians(80), fine(6, 2))
    top = [(lip * (1 - math.cos(a)), DECK - lip * (math.sin(q[-1]) - math.sin(a))) for a in q]
    return stack("pocket", w, h, r, [(0, floor), *top, (top[-1][0], DECK + 2)], at)

def tray(name, w, h, r, low, floor, rim, wall, at):
    """a shallow open box that lines a pocket"""
    return stack(name, w, h, r, [(0, low), (0, rim), (-wall, rim), (-wall, floor)], at, fine(16, 5))

def carve(ob, *tools):
    """cut() with Blender's quick solver; every shape must be closed"""
    for t in tools:
        m = ob.modifiers.new("carve", "BOOLEAN"); m.operation, m.solver, m.object = "DIFFERENCE", "MANIFOLD", t
    bpy.context.view_layer.update(); apply(ob)
    for t in tools: bpy.data.objects.remove(t)
    return shade(ob)

def film():
    """is this the version for the pictures, not the light one for the web?"""
    return fine(True, False)

def even(ob):
    """let big flat faces keep their own direction, so they reflect like a flat plate right up to their edges"""
    m = ob.modifiers.new("even", "WEIGHTED_NORMAL"); m.mode, m.weight, m.keep_sharp = "FACE_AREA", 100, True
    return apply(ob)

def raw(name, pieces, smooth=35):
    """many small meshes (points, faces) as one part, quickly; the faces must already point outwards"""
    V, F, base = [], [], 0
    for v, f in pieces:
        V.append(v); F += [tuple(base + i for i in q) for q in f]; base += len(v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.vstack(V).tolist(), [], F); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return shade(ob, smooth)

def skin(rings):
    """points and faces of rings from bottom to top, closed at both ends"""
    n = len(rings[0])
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    return np.vstack(rings), F + [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))]

# ---- the keyboard ----
# every row from the back: (what is printed, width in key units). Two signs stand above each other; words sit in a corner
ROWS = [
    [("esc", 1.5)] + [(f"F{i}", 1) for i in range(1, 13)] + [("", 1)],
    [(k, 1) for k in "~` !1 @2 #3 $4 %5 ^6 &7 *8 (9 )0 _- +=".split()] + [("delete", 1.5)],
    [("tab", 1.5)] + [(k, 1) for k in "QWERTYUIOP"] + [("{[", 1), ("}]", 1), ("|\\", 1)],
    [("caps lock", 1.75)] + [(k, 1) for k in "ASDFGHJKL"] + [(":;", 1), ("\"'", 1), ("return", 1.75)],
    [("shift", 2.25)] + [(k, 1) for k in "ZXCVBNM"] + [("<,", 1), (">.", 1), ("?/", 1), ("shift ", 2.25)],
    [("fn", 1), ("control", 1), ("option", 1), ("command", 1.25), ("", 5), ("command ", 1.25), ("option ", 1)],
]
def layout():
    """every key: (text, middle x, middle y, width, depth)"""
    out = []
    for r, row in enumerate(ROWS):
        u = -7.25
        for text, w in row:
            out.append((text, (u + w / 2) * P, KY + (2.5 - r) * P, w * P - GAP, P - GAP)); u += w
    half, y = (P - GAP) / 2 - .35, KY - 2.5 * P
    for text, u, side in (("left", 4.75, -1), ("up", 5.75, 1), ("down", 5.75, -1), ("right", 6.75, -1)):
        out.append((text, u * P, y + side * (half / 2 + .35), P - GAP, half))
    return out

def dish(x, y, w, d):
    """how far the top of a key lies below its rim at this place"""
    return DIP * (1 - np.abs(2 * x / w) ** (2 * max(1, w / d))).clip(0) * (1 - (2 * y / d) ** 2).clip(0) * min(1, d / 12)

def cap(w, d, dip=1):
    """one key, its middle at 0,0: straight sides, a rounded rim and a dished top"""
    e, n = .45, fine(8, 3)
    def ring(g, z):
        o = outline(w + 2 * g, d + 2 * g, 1.75 + g, n); return np.column_stack([o, np.full(len(o), z)])
    rings = [ring(.1, 9.75), ring(0, KT - e)]
    rings += [ring(-e * (1 - math.cos(a)), KT - e * (1 - math.sin(a))) for a in np.linspace(0, np.pi / 2, fine(6, 2))[1:]]
    rim = rings[-1]
    for s in fine((.975, .93, .86, .76, .64, .5, .34, .17, .03), (.86, .62, .36, .1)):
        o = rim * [s, s, 1]; o[:, 2] -= dip * dish(o[:, 0], o[:, 1], w, d); rings.append(o)
    return skin(rings)

def signs(keys, caps):
    """everything printed on the keys, laid on their dished tops"""
    todo = []                                               # (text, x, y of the foot of the letters, height of a capital, side)
    for t, x, y, w, d in keys:
        left, right, foot = x - w / 2 + 2.1, x + w / 2 - 2.1, y - d / 2 + 2.5
        if not t or t in ("left", "right", "up", "down"): continue
        if len(t) == 1: todo.append((t, x, y - 1.75, 3.5, "CENTER"))
        elif t[0] == "F": todo.append((t, x, foot, 1.75, "CENTER"))
        elif len(t) == 2 and t != "fn": todo += [(t[0], x, y + 1.7, 2.7, "CENTER"), (t[1], x, y - 4.5, 2.7, "CENTER")]
        elif t[-1] == " " or t in ("delete", "return"): todo.append((t.strip(), right, foot, 1.75, "RIGHT"))
        else: todo.append((t, left, foot, 1.75, "LEFT"))
    file = pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/fonts/Inter.woff2"        # comes with Blender
    font = bpy.data.fonts.load(str(file)) if file.exists() else None
    todo.insert(0, ("H", 0, 0, 1, "LEFT"))                  # only to measure how tall a capital is
    obs = []
    for t, x, y, h, side in todo:
        c = bpy.data.curves.new("sign", "FONT")
        c.body, c.align_x, c.resolution_u, c.fill_mode = t, side, fine(5, 2), "FRONT"
        if font: c.font = font
        ob = bpy.data.objects.new("sign", c); bpy.context.collection.objects.link(ob); obs.append(ob)
    bpy.context.view_layer.update(); graph = bpy.context.evaluated_depsgraph_get()
    pieces = []
    for ob, (t, x, y, h, side) in zip(obs, todo):
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(graph))
        pieces.append((np.array([p.co for p in me.vertices]), [tuple(p.vertices) for p in me.polygons]))
    for ob in obs: bpy.data.objects.remove(ob)
    unit = np.ptp(pieces[0][0][:, 1])
    pieces = [(v / unit * h + [x, y, 0], f) for (v, f), (t, x, y, h, side) in zip(pieces, todo)][1:]
    for t, x, y, w, d in keys:                              # plain triangles on the four small keys
        turn = {"right": 0, "up": 1, "left": 2, "down": 3}.get(t)
        if turn is not None:
            a = np.array([0, 2, 4]) * np.pi / 3 + turn * np.pi / 2
            pieces.append((np.column_stack([x + 1.4 * np.cos(a), y + 1.4 * np.sin(a), 0 * a]), [(0, 1, 2)]))
        if t == "caps lock":                                # its little lamp
            a = np.linspace(0, 2 * np.pi, fine(20, 6), endpoint=False)
            pieces.append((np.column_stack([x - w / 2 + 2.7 + .45 * np.cos(a), y + d / 2 - 3 + .45 * np.sin(a), 0 * a]), [tuple(range(len(a)))]))
    tops = {k: BVHTree.FromPolygons(v.tolist(), f) for k, (v, f) in caps.items()}
    for v, f in pieces:                                     # let every point down onto its key
        x, y, w, d = min((k[1:] for k in keys), key=lambda k: max(abs(v[:, 0].mean() - k[0]) - k[2] / 2, abs(v[:, 1].mean() - k[1]) - k[3] / 2))
        for p in v:
            p[2] = tops[w, d].ray_cast(Vector((p[0] - x, p[1] - y, 20)), Vector((0, 0, -1)))[0].z + fine(.012, .04)
    return raw("legends", pieces)

# ---- the base ----
def side_port(w, h, r, side, y, z=7.4, deep=5):
    """a tool for an opening in the left (-1) or right (1) wall"""
    o = outline(w, h, r, fine(16, 5))
    return loft("port", [np.column_stack([np.full(len(o), side * W / 2 + x), y + o[:, 0], z + o[:, 1]]) for x in (-side * deep, side * 2)])

PORTS = [(17, 3.4, 1.69, -1, 80), (8.9, 3.1, 1.54, -1, 56), (8.9, 3.1, 1.54, -1, 40), (3.7, 3.7, 1.84, -1, 24),      # charging, two USB-C, headphones
         (14.8, 4.6, .8, 1, 80), (8.9, 3.1, 1.54, 1, 56), (24.6, 2.3, 1.1, 1, 28)]                                  # HDMI, USB-C, memory card

def holes():
    """the places of the speaker holes, in staggered columns beside the keyboard"""
    s = fine(1.3, 1.62)
    cols, rows = fine(9, 7), int(111 / s)
    return [(side * 146.8 + (i - (cols - 1) / 2) * s * .87, KY + (j - (rows - 1) / 2 + (i % 2 - .5) / 2) * s) for side in (-1, 1) for i in range(cols) for j in range(rows)]

def base():
    metal = blasted("base_shell", tone("base_shell", "#d6d7d8"))
    shell = stack("base_shell", W, D, R, [(-5.5 * (1 - math.sin(a)), FOOT + 5.5 * (1 - math.cos(a))) for a in np.linspace(.001, np.pi / 2, fine(24, 7))] + [(-.32 * (1 - math.cos(a)), DECK - .32 * (1 - math.sin(a))) for a in np.linspace(0, np.pi / 2, fine(7, 3))], n=fine(40, 12), flow=FLOW)
    # the finger notch: a scoop that is widest at the deck
    t = np.linspace(.03, 1, fine(26, 8))
    cove = [np.sqrt(1 - (1 - t) ** 2.0), DECK - 4.5 * (1 - t)]
    scoop = stack("scoop", 40, .02, .01, [(3.3 * c, z) for c, z in zip(*cove)] + [(3.3, DECK + 2)], (0, -D / 2), fine(20, 6))
    # the soft rear edge, and the channel for the hinge, open to the back
    q = np.linspace(0, np.pi / 2, fine(16, 5))
    prism = lambda name, half, pts: loft(name, [np.column_stack([np.full(len(pts), x), pts]) for x in (-half, half)])
    rear = prism("rear", 170, [(107.93 + 2.6 * math.cos(a), DECK - 2.57 + 2.6 * math.sin(a)) for a in q] + [(107.93, 15), (116, 15), (116, 8.63)])
    a = np.linspace(np.pi, 1.5 * np.pi, fine(24, 6))
    slot = prism("slot", 126, [(HY + 3.3 * math.cos(v), HZ + 3.3 * math.sin(v)) for v in a] + [(116, HZ - 3.3), (116, 15), (HY - 3.3, 15)])
    carve(shell, scoop, rear, slot, *(side_port(*p) for p in PORTS))
    if film(): soften(shell, .16, 3)
    gap = fine(.25, .4)                                     # round the trackpad
    carve(shell, pocket(KW, KD, 3.4, 9, .3, (0, KY)), pocket(TW + 2 * gap, TD + 2 * gap, 3.5 + gap, 9.9, .13, (0, TY)))
    # the speakers: real holes over a dark strip; dark dots on the web
    a = np.linspace(0, 2 * np.pi, fine(18, 8), endpoint=False)
    at, r = holes(), fine(.4, .42)
    if film():
        drill = skin([np.column_stack([r * np.cos(a), r * np.sin(a), np.full(len(a), z)]) for z in (10, 13)])
        carve(shell, raw("drill", [(drill[0] + [x, y, 0], drill[1]) for x, y in at]))
    even(shell)
    part(shell, metal, "base")
    black = dark("speaker_grilles", "#08080a")
    part(raw("speaker_grilles", [(np.column_stack([x + r * np.cos(a), y + r * np.sin(a), np.full(len(a), DECK + .03)]), [tuple(range(len(a)))]) for x, y in at]), black, "base", web="only")
    part(join("speaker_strips", [stack("strip", 12, 113, 1, [(0, 9.8), (0, 10.4)], (s * 146.8, KY)) for s in (-1, 1)]), black, "base", web=False)

    # the keyboard
    well = shader("deck_well", "#0a0a0b", 0, .6, {"Specular IOR Level": .3}, web=(0, .7))
    part(tray("deck_well", KW - .04, KD - .04, 3.38, 9.1, 9.55, DECK - .32, .3, (0, KY)), well, "base")
    keys = layout()
    caps = {(w, d): cap(w, d) for _, _, _, w, d in keys}
    power = keys[len(ROWS[0]) - 1]                          # the only key without a dish: it carries the round sensor
    shape = lambda k: cap(k[3], k[4], 0) if k is power else caps[k[3:]]
    part(raw("keys", [(v + [k[1], k[2], 0], f) for k in keys for v, f in [shape(k)]], 40), shader("keys", "#1a1a1d", 0, .46, {"Specular IOR Level": .42}, grain=(.13, .1), web=(0, .8)), "base")
    ink = shader("legends", "#d4d4d6", 0, .55, web=(0, .6))
    part(signs(keys, caps), ink, "base")
    part(revolve("sensor", [(0, KT + .05), (5.05, KT + .05), (5.2, KT + .035), (5.27, KT), (5.27, KT - .1)], (power[1], power[2], 0), "z", 96), shader("sensor", "#0b0b0d", 0, .22, web=(0, .3)), "base", web=False)
    for t, x, y, w, d in keys:                              # the small ridges that your fingers find
        if t in ("F", "J"):
            part(raw("ridge_" + t, [skin([np.column_stack([outline(3.4 - g, .5 - g, .24 - g / 2, 6) + [x, y - 5.9], np.full(28, KT - .1 + z)]) for g, z in ((0, 0), (0, .14), (.1, .2), (.3, .22))])]), bpy.data.materials["keys"], "base", web=False)

    # the trackpad, with a hairline of shadow round it
    lining = dark("openings", "#060607")
    part(tray("trackpad_gap", TW + 2 * gap - .02, TD + 2 * gap - .02, 3.49 + gap, 9.8, 10, DECK - .2, .06, (0, TY)), lining, "base")
    q = np.linspace(0, np.pi / 2, fine(5, 2))
    pad = stack("trackpad", TW, TD, 3.5, [(0, 9.95)] + [(-.12 * (1 - math.cos(a)), DECK - .05 - .12 * (1 - math.sin(a))) for a in q], (0, TY), fine(24, 6))
    part(even(pad), shader("trackpad", tone("trackpad", "#cfd0d1"), .5, .42, {"Specular IOR Level": .5}, web=(.8, .36)), "base")

    # inside the ports
    part(join("port_floors", [loft("floor", [np.column_stack([np.full(4 * (fine(16, 5) + 1), s * (W / 2 - x)), y + o[:, 0], 7.4 + o[:, 1]]) for x in (5.3, 3.2)]) for w, h, r, s, y in PORTS for o in [outline(w + .1, h + .1, r + .05, fine(16, 5))]]), lining, "base")
    tongues = [box("tongue", (3, 6.6, .75), (s * (W / 2 - 2.4), y, 7.4)) for w, h, r, s, y in PORTS if w == 8.9] + [box("tongue", (3, 11.4, 1.3), (W / 2 - 2.4, 80, 7.9))]
    part(soften(join("port_tongues", tongues), .12, 2), plastic("port_tongues", "#26262a"), "base", web=False)

    rubber = plastic("feet", "#1a1a1c", .75)
    part(join("feet", [revolve("foot", [(0, 0), (6.6, 0), (7.2, .18), (7.6, .7), (7.6, 1.4), (0, 1.4)], (x, y, 0), "z", fine(96, 20)) for x in (-128, 128) for y in (-84, 84)]), rubber, "base")
    # the hinge: a long bar and its two end pieces
    bar = lambda a, b: revolve("bar", [(0, a), (2.85, a), (3.1, a + .25), (3.1, b - .25), (2.85, b), (0, b)], axis="z", segs=fine(64, 16))
    hinge = join("hinge", [bar(-114.8, 114.8), bar(-125.7, -115.1), bar(115.1, 125.7)])
    hinge.data.transform(Matrix.Translation((0, HY, HZ)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    part(hinge, shader("hinge", tone("hinge", "#0f0f11"), .2, .45, web=(.2, .5)), "base")

# ---- the lid: upright, x and z measured from the hinge; it is tilted back at the end ----
SX, SLOW, SHIGH = 151, 12, 213                              # the screen: half its width, its bottom and its top
def tilt(ob):
    ob.data.transform(Matrix.Translation((0, HY, HZ)) @ Matrix.Rotation(math.pi / 2 - OPEN, 4, "X")); ob.data.update()
    return ob

def sheet(name, pts, y):
    """a flat face that looks towards you"""
    return raw(name, [(np.column_stack([pts[:, 0], np.full(len(pts), y), pts[:, 1]]), [tuple(range(len(pts)))])])

def picture_edge():
    """round top corners, nearly square ones below, and the camera notch let into the top"""
    def arc(x, z, r, a, b):
        t = np.radians(np.linspace(a, b, fine(16, 5))); return np.column_stack([x + r * np.cos(t), z + r * np.sin(t)])
    n, low, f = 17.6, SHIGH - 6.2, 1.1
    return np.vstack([arc(SX - .6, SLOW + .6, .6, -90, 0), arc(SX - 5, SHIGH - 5, 5, 0, 90), arc(n + f, SHIGH - f, f, 90, 180), arc(n - 2, low + 2, 2, 0, -90),
                      arc(2 - n, low + 2, 2, -90, -180), arc(-n - f, SHIGH - f, f, 0, 90), arc(5 - SX, SHIGH - 5, 5, 90, 180), arc(.6 - SX, SLOW + .6, .6, 180, 270)])

def lid():
    mid, front, back = HY, LID - HZ, TOP - HZ               # the middle of the plate above the hinge; its two faces
    plate = lambda name, inset, y0, y1, **more: slab(name, W - 2 * inset, D - 2 * inset, R - inset, y0, y1, at=(0, mid), flow=FLOW, n=fine(40, 12), **more)
    shell = plate("lid_shell", 0, front, back, back=.28, front=(2.6, 2.1))
    carve(shell, plate("recess", 1.05, front - 3, front + .9))
    part(tilt(even(shell)), blasted("lid_shell", tone("lid_shell", "#d6d7d8")), "lid")
    # a thin rubber seal between the metal and the glass
    rings = [np.column_stack([o[:, 0], np.full(len(o), y), o[:, 1] + mid]) for inset, y in ((1.07, front + .8), (1.07, front + .02), (1.17, front - .08), (1.37, front - .08), (1.5, front + .05), (1.5, front + .8))
             for o in [outline(W - 2 * inset, D - 2 * inset, R - inset, fine(40, 12), FLOW)]]
    part(tilt(loft("seal", rings)), plastic("seal", "#0b0b0c", .6), "lid")
    # black border, picture, camera, and one pane of glass over them all
    eye = (0, front + .22, SHIGH - 3)
    border = plate("bezel", 1.45, front + .24, front + .7)
    carve(border, rod("eye", 1.2, 4, eye, "y"))             # the camera sits in a real hole
    part(tilt(even(border)), shader("bezel", "#030304", 0, .5, {"Specular IOR Level": .1}, web=(0, .1)), "lid")
    display = sheet("display", picture_edge(), front + .17)
    part(tilt(lay_picture(display, mirror=False)), screen("display", WALLPAPERS / "macbook-blue.jpg"), "lid")
    lens = lambda name, *profile: tilt(revolve(name, profile, eye, segs=fine(64, 16)))
    part(lens("camera_ring", (0, -.45), (1.6, -.45), (1.6, 0), (1.57, .05), (1.25, .05), (1.15, .02), (.95, -.35), (0, -.35)), shader("camera_ring", "#0c0c0e", .2, .3), "lid")
    part(lens("camera", (0, -.36), (.62, -.36), (.62, -.35), (.55, -.24), (.35, -.16), (0, -.13)), coated("camera", "#04060f", 330), "lid")
    pane = outline(W - 2.96, D - 2.96, R - 1.48, fine(40, 12), FLOW) + [0, mid]
    part(tilt(sheet("glass", pane, front + .1)), clear_glass("glass", shine=.2), "lid", web=False)
    # the strip that carries the lid on its hinge
    part(tilt(box("hinge_leaf", (244, .8, 1.8), (0, front - .2, 0))), bpy.data.materials["hinge"], "lid")

def build(model):
    group("base"); group("lid", (0, HY, HZ))
    base(); lid()

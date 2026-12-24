"""The 33 phones of the history: twenty yearly ones ("2007" ... "2026") and fifteen side models ("se-2016", "plus-2014" ...).

One recipe for all. PHONES and SIDE hold the published sizes in mm (positions seen from the back, 0,0 in the middle); LOOKS holds how each
kind of phone is put together. A phone is a stack along y: the back towards -Y, the screen towards +Y. Everything is simplified by us.
"""
import sys
from studio import *
import studio
from lens import lens, flash

BLACK, WHITE = "#050506", "#f1f1ee"
GLARE = .24                                                 # how much the front glass reflects; .5 is bare glass, less is coated so the screen stays readable
# w h d: size. r: corner. frame: colour of the band. back: colour of a glass back. face: colour of the glass round the screen.
# screen: w h corner. lenses: x y radius. bump: camera platform w h corner x y height. flash: x y radius.
PHONES = {
    "2007": dict(w=61, h=115, d=11.6, r=9, frame="#b6b8bb", screen=(49.3, 74, .4), lenses=[(-22, 49, 2.6)], foot=26),
    "2008": dict(w=62.1, h=115.5, d=12.3, r=10, frame="#efefec", screen=(49.3, 74, .4), lenses=[(-22, 49, 2.6)]),
    "2009": dict(w=62.1, h=115.5, d=12.3, r=10, frame="#0c0c0e", screen=(49.3, 74, .4), lenses=[(-22, 49, 2.8)]),
    "2010": dict(w=58.6, h=115.2, d=9.3, r=8.8, frame="#b9babd", back="#060607", screen=(49.3, 74, .4), lenses=[(-21.5, 50, 2.9)], flash=(-15.5, 50, 1.2)),
    "2011": dict(w=58.6, h=115.2, d=9.3, r=8.8, frame="#b9babd", back="#f0f0ed", screen=(49.3, 74, .4), lenses=[(-21.5, 50, 3)], flash=(-15.5, 50, 1.2), face=WHITE),
    "2012": dict(w=58.6, h=123.8, d=7.6, r=8.8, frame="#3b3f48", screen=(49.9, 88.5, .4), lenses=[(-22, 55, 2.9)], flash=(-15.5, 55, 1.2), strips=(10.5, 9), strip="#0d0e11"),
    "2013": dict(w=58.6, h=123.8, d=7.6, r=8.8, frame="#d3b98d", screen=(49.9, 88.5, .4), lenses=[(-22, 55, 3)], flash=(-15, 55, 1.6), strips=(10.5, 9), strip="#f3f1ec", face="#f3f1ec"),
    "2014": dict(w=67, h=138.1, d=6.9, r=10.5, frame="#d8c3a1", screen=(58.5, 104, .4), lenses=[(-24, 60.5, 3.6)], flash=(-16.5, 60.5, 1.5), lines="#f2ece0", face="#f1f0ec"),
    "2015": dict(w=67.1, h=138.3, d=7.1, r=10.5, frame="#dca99f", screen=(58.5, 104, .4), lenses=[(-24, 60.5, 3.8)], flash=(-16.3, 60.5, 1.5), lines="#f4e6e0", face="#f4f1ee"),
    "2016": dict(w=67.1, h=138.3, d=7.1, r=10.5, frame="#08080a", jet=True, screen=(58.5, 104, .4), lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6), lines="#0d0d0f"),
    "2017": dict(w=70.9, h=143.6, d=7.7, r=11.5, frame="#d5d6d8", back="#ececea", screen=(62.6, 135.4, 8.6), notch=(34, 5.4), bump=(10.8, 25.6, 5.3, -25.4, 54.4, 1.0), lenses=[(-25.4, 61.6, 4.3), (-25.4, 47.2, 4.3)], flash=(-25.4, 54.4, 1.3)),
    "2018": dict(w=70.9, h=143.6, d=7.7, r=11.5, frame="#d9a873", back="#e6c39f", screen=(62.6, 135.4, 8.6), notch=(34, 5.4), bump=(10.8, 25.6, 5.3, -25.4, 54.4, 1.0), lenses=[(-25.4, 61.6, 4.3), (-25.4, 47.2, 4.3)], flash=(-25.4, 54.4, 1.3)),
    "2019": dict(w=75.7, h=150.9, d=8.3, r=13, frame="#86bda6", back="#86cbb0", screen=(64.6, 139.8, 9), notch=(35, 5.6), bump=(29, 31, 8.4, -19.6, 56.6, 1.2), lenses=[(-26.4, 63.4, 6), (-26.4, 49.6, 6)], flash=(-13.2, 56.5, 2.1)),
    "2020": dict(w=71.5, h=146.7, d=7.4, r=12, frame="#2f4a66", back="#23405e", screen=(64.6, 139.8, 9.6), notch=(34, 5.4), bump=(27.5, 29, 7.8, -18.6, 55.5, 1.2), lenses=[(-25, 62, 5.6), (-25, 49, 5.6)], flash=(-12.6, 55.5, 2)),
    "2021": dict(w=71.5, h=146.7, d=7.65, r=12, frame="#e0a49c", back="#f0b4ad", screen=(64.6, 139.8, 9.6), notch=(26.8, 5.6), bump=(28.5, 30, 8, -18.2, 55, 1.4), lenses=[(-25, 62, 6), (-11.6, 48.2, 6)], flash=(-11.4, 62.4, 1.9)),
    "2022": dict(w=71.5, h=147.5, d=7.85, r=12.4, frame="#6a5f70", back="#594f61", screen=(65, 141, 10.4), island=(20.5, 6), bump=(35.5, 37, 9.8, -15, 52, 1.6), lenses=[(-23.6, 61.4, 7), (-23.6, 43.6, 7), (-6.6, 52.5, 7)], flash=(-6.6, 64.8, 2)),
    "2023": dict(w=70.6, h=146.6, d=8.25, r=12.8, frame="#8d877d", back="#77726a", screen=(65.1, 141.1, 11), island=(20.5, 6), bump=(36.5, 38, 10.4, -14.6, 51.2, 2.0), lenses=[(-23.4, 60.8, 7.3), (-23.4, 42.6, 7.3), (-6, 51.7, 7.3)], flash=(-6, 64.6, 2)),
    "2024": dict(w=71.6, h=147.6, d=7.8, r=12.8, frame="#7f8fdc", back="#909fea", screen=(64.8, 140.6, 10.8), island=(20.5, 6), bump=(15, 30, 7.4, -24.6, 54.6, 1.7), lenses=[(-24.6, 61.8, 5.9), (-24.6, 47.4, 5.9)], flash=(-12.2, 54.6, 1.9), camera=True),
    "2025": dict(w=71.5, h=149.6, d=7.95, r=13, frame="#a2b18f", back="#b7c5a4", screen=(66.4, 144.3, 11.4), island=(20.5, 6), bump=(15, 30, 7.4, -24.6, 55.6, 1.9), lenses=[(-24.6, 62.8, 6.1), (-24.6, 48.4, 6.1)], flash=(-12.2, 55.6, 1.9), camera=True),
    "2026": dict(w=71.9, h=150, d=8.75, r=13.2, frame="#66303b", screen=(66.2, 143.6, 11.4), island=(16, 5.4), bump=(66.4, 36.5, 10.5, 0, 53, 2.2), lenses=[(-22.6, 61.4, 7.2), (-22.6, 44.6, 7.2), (-5.6, 53, 7.2)], flash=(24, 62, 2.2), panel=(60, 92, 9, -18.5), panel_colour="#5b2a35", camera=True),
}
_mini, _plus = dict(w=64.2, h=131.5, r=11, screen=(57.7, 125, 8.8)), dict(w=77.9, h=158.2, r=11.5, screen=(68.5, 121.8, .4))
_tall = dict(w=77.8, h=160.9, d=7.8, r=13.4, screen=(71.2, 154.2, 11.4), island=(20.5, 6))
_pair = dict(bump=(30, 31.5, 8.4, -20.6, 61.3, 1.4), lenses=[(-27.7, 68.6, 6.4), (-13.4, 54, 6.4)], flash=(-13.4, 69, 1.9))
_e = dict(w=71.5, h=146.7, d=7.8, r=12, screen=(64.6, 139.8, 9.6), notch=(26.8, 5.6), lenses=[(-24.4, 62, 6.3)], flash=(-13.6, 62, 1.9))
SIDE = {
    "se-2016": dict(w=58.6, h=123.8, d=7.6, r=8.8, frame="#dca99f", screen=(49.9, 88.5, .4), lenses=[(-22, 55, 3)], flash=(-15, 55, 1.6), strips=(10.5, 9), strip="#f3f1ec", face="#f3f1ec"),
    "se-2020": dict(w=67.3, h=138.4, d=7.3, r=10.5, frame="#a5121f", back="#b3141f", screen=(58.5, 104, .4), lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6)),
    "se-2022": dict(w=67.3, h=138.4, d=7.3, r=10.5, frame="#d9d2c4", back="#efe8da", screen=(58.5, 104, .4), lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6)),
    "e-2025": dict(_e, frame="#d9d9d6", back="#f4f3ef"),
    "e-2026": dict(_e, frame="#e6b9bd", back="#f6d3d5"),
    "mini-2020": dict(_mini, d=7.4, frame="#a79fd0", back="#b9b0e4", notch=(34, 5.4), bump=(27.5, 29, 7.8, -14.95, 47.9, 1.2), lenses=[(-21.35, 54.4, 5.6), (-21.35, 41.4, 5.6)], flash=(-8.95, 47.9, 2)),
    "mini-2021": dict(_mini, d=7.65, frame="#2f5f80", back="#2c5878", notch=(26.8, 5.6), bump=(28.5, 30, 8, -14.55, 47.4, 1.4), lenses=[(-21.35, 54.4, 6), (-7.95, 40.6, 6)], flash=(-7.75, 54.8, 1.9)),
    "plus-2014": dict(_plus, w=77.8, h=158.1, d=7.1, frame="#8b8d92", lenses=[(-29.4, 70.4, 3.6)], flash=(-21.9, 70.4, 1.5), lines="#4a4b4f"),
    "plus-2015": dict(_plus, d=7.3, frame="#d3d4d7", lenses=[(-29.4, 70.4, 3.8)], flash=(-21.7, 70.4, 1.5), lines="#f4f4f3", face="#f4f3f0"),
    "plus-2016": dict(_plus, d=7.3, frame="#dcc6a0", bump=(25, 11.4, 5.5, -23.2, 69.2, 1.1), lenses=[(-30, 69.2, 4.3), (-16.6, 69.2, 4.3)], flash=(-6.6, 69.2, 1.6), lines="#f3ecdf", face="#f4f1ea"),
    "plus-2017": dict(_plus, w=78.1, h=158.4, d=7.5, frame="#d5d6d8", back="#f0efec", bump=(25, 11.4, 5.5, -23.2, 69.2, 1.1), lenses=[(-30, 69.2, 4.3), (-16.6, 69.2, 4.3)], flash=(-6.6, 69.2, 1.6), face="#f4f3f0"),
    "plus-2022": dict(_pair, w=78.1, h=160.8, d=7.8, r=13, frame="#e6cf6a", back="#f3dd78", screen=(71.2, 154, 10.6), notch=(26.8, 5.6)),
    "plus-2023": dict(_tall, **_pair, frame="#aebfc8", back="#c9dae2"),
    "plus-2024": dict(_tall, frame="#e08fbc", back="#f2a6d0", bump=(15, 30, 7.4, -27.7, 61.2, 1.7), lenses=[(-27.7, 68.4, 5.9), (-27.7, 54, 5.9)], flash=(-15.3, 61.2, 1.9), camera=True),
    "air-2025": dict(w=74.7, h=156.2, d=5.64, r=13.2, frame="#b9cedb", back="#c9dfec", screen=(69.6, 151.1, 11.6), island=(20.5, 6), bump=(66.5, 21, 10.2, 0, 64.2, 2.6), lenses=[(-22.6, 64.2, 7.4)], flash=(23.4, 64.2, 2.1), camera=True),
}

# How each kind is built. eb, ef: the curve at the back and front edge, (inwards, along y, how square: 2 is a plain ellipse).
# lb, lf: how far in the band ends and the glass begins. metal: alu, steel or titan. glass, plate: gloss or satin, for the back and the camera platform.
# flow: how softly the corners run into the sides
LOOKS = {
    "chrome": dict(flow=0, home=True, mute=True, port="dock"),
    "sandwich": dict(flow=0, home=True, mute=True, port="dock", metal="satin", glass="gloss"),
    "chamfer": dict(flow=0, home=True, mute=True, port="lightning", jack=True, metal="alu", eb=.55, ef=.55, lf=.62),
    "pebble": dict(flow=.6, home=True, mute=True, port="lightning", metal="alu", eb=(4.0, 3.9, 2.25), ef=(3.2, 2.6, 2.2), lf=1.05),
    "pebble-glass": dict(flow=.6, home=True, mute=True, port="lightning", metal="alu", glass="gloss", eb=(3.6, 3.2, 2.2), ef=(3.2, 2.6, 2.2), lb=1.2, lf=1.05),
    "round": dict(flow=1, mute=True, port="lightning", metal="steel", glass="gloss", plate="gloss", eb=(3.6, 3.3, 2.2), ef=(3.1, 2.8, 2.2), lb=1.25, lf=1.15),
    "flat": dict(flow=1, mute=True, port="lightning", metal="alu", glass="gloss", plate="satin", eb=(1.0, .75, 2), ef=(1.0, .75, 2), lb=.55, lf=.55),
    "soft": dict(flow=1, port="usb", metal="alu", glass="satin", plate="gloss", eb=(2.4, 2.1, 2.2), ef=(2.0, 1.7, 2.2), lb=1.1, lf=1.0),
}
KIND = {**dict.fromkeys(("2007", "2008", "2009"), "chrome"), **dict.fromkeys(("2010", "2011"), "sandwich"), **dict.fromkeys(("2012", "2013", "se-2016"), "chamfer"),
        **dict.fromkeys(("2014", "2015", "2016", "plus-2014", "plus-2015", "plus-2016"), "pebble"), **dict.fromkeys(("plus-2017", "se-2020", "se-2022"), "pebble-glass"),
        **dict.fromkeys(("2017", "2018", "2019"), "round"), **dict.fromkeys(("2020", "2021", "2022", "mini-2020", "mini-2021", "plus-2022", "e-2025", "e-2026"), "flat")}
OWN = {                                                     # what differs from its kind
    "2014": dict(jack=True), "2015": dict(jack=True), "plus-2014": dict(jack=True), "plus-2015": dict(jack=True),
    "2019": dict(metal="alu", plate="satin"),
    "2022": dict(metal="steel", glass="satin", plate="gloss"),
    "2023": dict(metal="titan"), "plus-2023": dict(mute=True),
    "2026": dict(eb=(3.0, 2.7, 2.2)),
    "e-2025": dict(mute=False, port="usb", glass="satin"), "e-2026": dict(mute=False, port="usb", glass="satin"),
    "air-2025": dict(metal="steel", eb=(1.8, 1.6, 2.2), ef=(1.6, 1.4, 2.2), lb=.8, lf=.8),
}

# ---- shapes ----
def inset(P, d):
    """an outline (N x 2, anticlockwise) moved inwards by d, evenly all round"""
    e = np.roll(P, -1, 0) - P
    n = np.column_stack([-e[:, 1], e[:, 0]]) / (np.linalg.norm(e, axis=1)[:, None] + 1e-12)
    m = np.roll(n, 1, 0)
    return P + d * (n + m) / (1 + (n * m).sum(1))[:, None]

def tidy(P):
    """without points that lie on top of each other"""
    return P[np.linalg.norm(np.roll(P, -1, 0) - P, axis=1) > 3e-3]

def curve(e, n=None):
    """a rounded edge as (inwards, deep) from the flat face to the side"""
    i, d, p = e
    a = np.linspace(0, np.pi / 2, (n or fine(26, 6)) + 1)
    return np.column_stack([i * (1 - np.sin(a) ** (2 / p)), d * (1 - np.cos(a) ** (2 / p))])

def split(e, at):
    """the curve of an edge in two: the part on the glass (further in than at) and the part on the band"""
    i, d, p = e
    a, b = np.arcsin((1 - at / i) ** (p / 2)), np.pi / 2
    make_ = lambda q: np.column_stack([i * (1 - np.sin(q) ** (2 / p)), d * (1 - np.cos(q) ** (2 / p))])
    return make_(np.linspace(0, a, fine(12, 4))), make_(np.linspace(a, b, fine(18, 5)))

def skin(name, P, profile, smooth=35, caps=True, at=(0, 0)):
    """a closed shape: the outline P moved inwards by each cut, at each y. The flat ends get an extra ring so they shade flat"""
    prof = [tuple(q) for q in profile]
    if caps:
        prof = [(prof[0][0] + .12, prof[0][1])] + prof + [(prof[-1][0] + .12, prof[-1][1])]
    rings = []
    for c, y in prof:
        o = inset(P, c)
        rings.append(np.column_stack([o[:, 0] + at[0], np.full(len(o), y), o[:, 1] + at[1]]))
    return loft(name, rings, smooth, caps)

def soft(e, y, way, n=None):
    """a small round edge at depth y; way 1: a back face (towards -Y), -1: a front face"""
    q = np.linspace(0, np.pi / 2, (n or fine(5, 1)) + 1)
    p = [(e * (1 - math.sin(a)), y + way * e * (1 - math.cos(a))) for a in q]
    return p if way > 0 else p[::-1]

def plate(name, P, y0, y1, back=0, front=0, at=(0, 0)):
    """a flat piece from y0 to y1 with small round edges"""
    return skin(name, P, (soft(back, y0, 1) if back else [(0, y0)]) + (soft(front, y1, -1) if front else [(0, y1)]), at=at)

def pill(w, h, r=None, n=None, flow=0):
    return tidy(outline(w, h, r or min(w, h) / 2, n or fine(20, 4), flow))

def disc(r, n=None):
    a = np.linspace(0, 2 * np.pi, n or fine(64, 20), endpoint=False)
    return np.column_stack([r * np.cos(a), r * np.sin(a)])

def turned(ob, side, at):
    """put a piece, made as if it lay on the back, on another side of the phone: left and right as seen from the front"""
    M = dict(left=Matrix.Rotation(math.pi / 2, 4, "Z"), right=Matrix.Rotation(-math.pi / 2, 4, "Z"), top=Matrix.Rotation(-math.pi / 2, 4, "X"), bottom=Matrix.Rotation(math.pi / 2, 4, "X"))[side]
    ob.data.transform(Matrix.Translation(at) @ M); ob.data.update()
    return ob

def slice_(ob, name, tool):
    """a copy of the part of ob that lies inside tool"""
    new = bpy.data.objects.new(name, ob.data.copy()); bpy.context.collection.objects.link(new)
    return cut(new, tool, how="INTERSECT")

# ---- materials ----
def streaks(name, hex_, rough, web, strength=.25):
    """metal brushed along the band: fine lines that run round the phone"""
    def build(t):
        p, at, m, n, b, r = (t.nodes.new("ShaderNode" + k) for k in ("BsdfPrincipled", "TexCoord", "Mapping", "TexNoise", "Bump", "MapRange"))
        m.inputs["Scale"].default_value = (.02, 7, .02)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1, 4
        p.inputs["Base Color"].default_value, p.inputs["Metallic"].default_value = (*srgb(hex_), 1), 1
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, .03
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = rough * .7, rough * 1.35
        link(t, (at.outputs["Object"], m.inputs[0]), (m.outputs[0], n.inputs["Vector"]), (n.outputs[0], b.inputs["Height"]), (b.outputs[0], p.inputs["Normal"]), (n.outputs[0], r.inputs["Value"]), (r.outputs[0], p.inputs["Roughness"]))
        return p.outputs[0]
    return web_look(material(name, build), hex_, *web)

def lifted(hex_, gain=1.12):
    """a metal colour as it must be given to come out as asked: the picture's tone curve takes a little off the darkest channel, which would make dark metals too deep"""
    c = srgb(hex_)
    m = c.min()
    x = math.sqrt(m / 6.25) if m < .04 else m + .04
    c = np.clip((c + (x - m) * .85) * gain, 0, .98)
    return "#" + "".join("%02x" % round(255 * (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)) for v in c)

def anodised(name, hex_, maker, *a):
    """a coloured metal; the web file keeps the plain colour"""
    m = maker(name, lifted(hex_), *a)
    m["web"] = [*map(float, srgb(hex_)), *list(m["web"])[3:]]
    return m

METAL = dict(
    alu=lambda n, c: anodised(n, c, aluminium, .36),
    steel=lambda n, c: anodised(n, c, steel, .1),
    satin=lambda n, c: streaks(n, c, .2, (.95, .24), .12),
    titan=lambda n, c: anodised(n, c, streaks, .34, (.9, .38)),
    jet=lambda n, c: shader(n, c, 0, .06, {"Specular IOR Level": .5}, web=(.3, .12)))

def lit(picture):
    """the screen reflects just like the glass round it, so it seems to lie under one pane"""
    m = screen("display", picture)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in {"Roughness": .06, "IOR": 1.5, "Specular IOR Level": GLARE}.items():
        p.inputs[k].default_value = v
    return m

# ---- the phone ----
class Phone:
    """what the steps below hand to each other"""

def build(model):
    p = {**PHONES, **SIDE}[model]
    kind = KIND.get(model, "soft")
    p = {**LOOKS[kind], "face": BLACK, "metal": "alu", **p, **OWN.get(model, {})}
    p["frame"] = tone("frame", p["frame"])
    q = Phone()
    q.p, q.model, q.kind, q.year = p, model, kind, int(model[-4:])
    q.w, q.h, q.r, q.g = p["w"], p["h"], p["r"], p["d"] / 2
    q.out = tidy(outline(q.w, q.h, q.r, fine(40, 20), p["flow"]))
    q.white = p["face"] != BLACK
    q.frame = METAL["jet" if p.get("jet") else p["metal"]]("frame", tone("frame", p["frame"]))
    q.dark, q.gap = dark("hole"), shader("gap", "#0a0a0b", 0, .6, web=(0, .8))
    q.face = shader("face", p["face"], 0, .06, {"IOR": 1.5, "Specular IOR Level": GLARE}, web=(0, .1))
    q.chrome = steel("chrome", "#d6d7d9", .06)
    dict(chrome=body_chrome, sandwich=body_sandwich).get(kind, body)(q)
    front(q)
    camera(q)

def paint_back(q, name, how, hex_):
    return (gloss_glass if how == "gloss" else satin_glass)(name, tone(name, hex_))

def add_glass(q, name, e, at, way):
    """a glass plate that carries on the curve of the band. e: the edge curve, at: where it begins, way 1: back, -1: front"""
    gap = fine(.07, .03)
    top = split(e, at)[0]
    face = [(c + gap, -way * q.g + way * d) for c, d in top]
    c, y = face[-1]
    face += [(c - .012, y + way * .03), (c - .015, y + way * .07)] if not WEB else []
    face += [(face[-1][0], y + way * .7)]
    ob = skin(name, q.out, face if way > 0 else face[::-1], smooth=50)
    return ob

def body(q):
    """a solid metal body with shallow beds for the glass, all but the first five phones"""
    p, g = q.p, q.g
    def shell(name, grow=0):
        prof = []
        chamfer = np.isscalar(p["eb"])
        for way, e, at in ((1, p["eb"], p.get("lb")), (-1, p["ef"], p.get("lf"))):
            if chamfer:
                side = [(e, 0), (0, e)]
                if way < 0: side = [(at, 0), (e, 0), (0, e)]
            elif at:
                side = [(c, d) for c, d in split(e, at)[1]]
            else:
                side = [(c, d) for c, d in curve(e)]
            if at:                                          # the lip, a tiny round edge, then down into the bed
                c, d = side[0]
                side = [(c, d + .75)] + ([] if WEB else [(c, d + .07), (c - .012, d + .03)]) + side[1 if not WEB else 0:]
            side = [(c - grow, -way * (g + grow) + way * d) for c, d in side]
            prof += side if way > 0 else side[::-1]
        return skin(name, q.out, prof)
    ob = shell("frame")
    if p.get("lines") or p.get("strips") or p.get("back") or "panel" in p:
        ghost = shell("ghost", fine(.012, .05))
        antenna(q, ghost)
        bpy.data.objects.remove(ghost)
    holes = sides(q)
    if p.get("strips"):
        holes += strips(q)
    if "panel" in p:
        holes += panel(q)
    if holes and not WEB:
        ob = cut(ob, join("holes", holes))
    elif holes:
        for h in holes: bpy.data.objects.remove(h)
    part(ob, q.frame)
    if np.isscalar(p["eb"]):                                # bright polished chamfers, cut after the colour went on
        e, up = p["eb"], fine(.012, .04)
        shine = anodised("chamfer", mixed(p["frame"], "#ffffff", .3 if q.year > 2012 else .45), steel, .07)
        for name, way in (("chamfer_back", 1), ("chamfer_front", -1)):
            y = lambda d: -way * g + way * d
            part(skin(name, q.out, [(e - .0, y(-up)), (-up, y(e)), (.2, y(e + .0)), (e, y(.2)), (e - .0, y(-up))], caps=False, smooth=20), shine)
    if p.get("back"):
        part(add_glass(q, "back", p["eb"], p["lb"], 1), paint_back(q, "back", p["glass"], p["back"]))
        d = split(p["eb"], p["lb"])[0][-1][1]
        part(plate("gasket_back", inset(q.out, p["lb"] - .1), -g + d + .5, -g + d + .74), q.gap, web=False)
    if np.isscalar(p["ef"]):
        part(plate("glass", inset(q.out, p["lf"] + fine(.07, .03)), g - .7, g, 0, .16), q.face)
        d = 0
    else:
        part(add_glass(q, "glass", p["ef"], p["lf"], -1), q.face)
        d = split(p["ef"], p["lf"])[0][-1][1]
    part(plate("gasket_front", inset(q.out, p["lf"] - .1), g - d - .74, g - d - .5), q.gap, web=False)

def mixed(a, b, k):
    return "#" + "".join("%02x" % round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (1, 3, 5))

def antenna(q, ghost):
    """thin plastic lines in the band. On the first aluminium ones they also cross the back"""
    p, w, h, g = q.p, q.w, q.h, q.g
    mat = shader("lines", p.get("lines") or mixed(p.get("strip") or p["frame"], "#101012" if q.year < 2013 else "#ffffff" if q.year < 2020 else "#808084", .12 if q.year < 2013 else .3 if q.year < 2020 else .22), 0, .45)
    if p.get("strips"):
        zs, t = (h / 2 - p["strips"][0], p["strips"][1] - h / 2), .5
    elif q.kind == "pebble":
        zs, t = (h / 2 - 13.4, 13.4 - h / 2), .95
    else:
        zs, t = (h / 2 - 16.6, 16.6 - h / 2), .7
    if q.year == 2016 and q.kind == "pebble":               # the line follows the top and bottom edge
        P = tidy(outline(w + 6, h - 6.8, 14, fine(60, 16)))
        a, b = P[P[:, 1] > h / 2 - 16], inset(P, .95)[P[:, 1] > h / 2 - 16]
        for k, s in enumerate((1, -1)):
            ring = np.vstack([a, b[::-1]]) * (1, s)
            part(slice_(ghost, f"line_{k}", prism("tool", ring if s > 0 else ring[::-1], -g - 1, g + 1)), mat)
        return
    for k, z in enumerate(zs):
        if q.kind == "pebble":
            part(slice_(ghost, f"line_{k}", box("tool", (w * 2, 4 * g, t), (0, 0, z))), mat)
        else:                                               # only on the two sides, so nothing hides under the glass
            for j, x in enumerate((-1, 1)):
                part(slice_(ghost, f"line_{k}_{j}", box("tool", (4, 4 * g, t), (x * (w / 2 + 1.4), 0, z))), mat)

def prism(name, P, y0, y1):
    """a straight piece with any outline, also a hollow one"""
    return loft(name, [np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]) for y in (y0, y1)])

def strips(q):
    """glass at the top and bottom of an aluminium back; returns the beds to cut"""
    p, g, tools = q.p, q.g, []
    a, b = p["strips"]
    glass = gloss_glass("strip", p["strip"])
    P = inset(q.out, p["eb"] + .12)
    for name, z0, s in (("strip_top", q.h / 2 - a, 1), ("strip_bottom", b - q.h / 2, -1)):
        top = P * (1, s)
        top = top[top[:, 1] > z0 * s]
        i = np.argsort(np.arctan2(top[:, 1] - z0 * s, top[:, 0]))
        top = np.vstack([top[i], (top[:, 0].min(), z0 * s), (top[:, 0].max(), z0 * s)]) * (1, s)
        if s < 0: top = top[::-1]
        tools.append(plate("bed", top, -g - 1, -g + .5))
        part(plate(name, inset(top, .05), -g - fine(.0, .04), -g + .45, .1), glass)
    return tools

def panel(q):
    """the separate glass panel low on the back of the last phone; returns the bed to cut"""
    w, h, r, z = q.p["panel"]
    P, g = tidy(outline(w, h, r, fine(40, 10), 1)), q.g
    part(plate("panel", inset(P, .09), -g - fine(.02, .05), -g + .4, .25, at=(0, z)), satin_glass("panel", tone("panel", q.p["panel_colour"]), .4))
    if WEB:
        part(plate("panel_gap", inset(P, -.12), -g - .025, -g + .1, at=(0, z)), q.gap)
    else:
        part(plate("panel_gap", inset(P, -.05), -g + .5, -g + .7, at=(0, z)), q.gap)
    return [plate("bed", P, -g - 1, -g + .6, at=(0, z))]

# ---- buttons, switches and ports ----
def sides(q):
    """buttons, mute switch, tray, port and speaker holes; returns the slots and holes to cut into the band"""
    p, w, h, g, year, tools = q.p, q.w, q.h, q.g, q.year, []
    early = q.kind == "chrome"
    mid = getattr(q, "mid", 0)                              # where the middle of the band is
    thick = min(2.9, p["d"] * .36) if year >= 2012 else 2.3
    metal = getattr(q, "button", None) or (q.frame if p["metal"] not in ("titan",) else anodised("buttons", p["frame"], streaks, .28, (.9, .3)))
    def key(name, side, at, long, thick, out=-.02 if early else .42, mat=None, deep=1.0, r=None, web=True, edge=.22):
        across = side in ("top", "bottom")
        P = pill(long, thick, r) if across else pill(thick, long, r)
        x, z = at
        spot = dict(left=(w / 2, mid, z), right=(-w / 2, mid, z), top=(x, mid, h / 2), bottom=(x, mid, -h / 2))[side]
        part(turned(plate(name, P, -out, deep - .1, min(edge, thick * .3)), side, spot), mat or metal, web=web)
        tools.append(turned(plate("slot", inset(P, -.1), -2, deep), side, spot))
    def hole(side, x, P, deep=1.6, floor=None, name=None):
        spot = (x, mid, h / 2 if side == "top" else -h / 2)
        tools.append(turned(plate("hole", P, -2, deep), side, spot))
        part(turned(plate(name or f"hole_{len(tools)}", inset(P, -.06), deep - .45, deep + .3), side, spot), floor or q.dark, web=False)
    # volume and mute on the left, power on the right; power on top until 2013
    if early:
        key("volume", "left", (0, h / 2 - 37.5), 19, 2.6)
    elif year < 2014 or q.kind == "chamfer":
        for k, z in enumerate((32, 43)):
            key(f"volume_{k}", "left", (0, h / 2 - z), 4.9, 4.9)
            for j, (a, b) in enumerate(((2.0, .32), (.32, 2.0))[:2 - k]):        # plus and minus
                part(turned(plate(f"sign_{k}_{j}", pill(b, a, .08, 3), -.432, -.3), "left", (w / 2, mid, h / 2 - z)), q.gap, web=False)
    else:
        big = year >= 2017 and "home" not in p
        for k, z in enumerate((33.5, 46) if big else (32, 43)):
            key(f"volume_{k}", "left", (0, h / 2 - z), 9.8 if big else 8.2, thick)
    if p.get("mute"):
        z, t = h / 2 - (20 if early or year < 2014 or q.kind == "chamfer" else 21), min(2.3, thick)
        P, spot = pill(t, 5.6), (w / 2, mid, z)
        tools.append(turned(plate("slot", P, -2, .75), "left", spot))
        part(turned(plate("mute", pill(t - .35, 3.0), .1 if early else -.18, .9, .2), "left", (w / 2, mid, z + 1.05)), metal)
        part(turned(plate("mute_floor", inset(P, -.04), .6, 1), "left", spot), q.gap, web=False)
    elif year >= 2023:
        key("action", "left", (0, h / 2 - 21), 5.6, thick)
    if year < 2014 or q.kind == "chamfer":
        key("power", "top", (-(w / 2 - 14), 0), 10, 2.6 if early else 2.9)
    else:
        key("power", "right", (0, h * .2), 11 if "home" in p else 17, thick)
    if p.get("camera"):                                     # the flat camera button, low on the right
        key("camera_button", "right", (0, -h * .13), 16, min(3.3, p["d"] * .5), .02, face_glass("camera_button", mixed(p["frame"], "#000000", .25)), edge=.12)
    # the tray: a hairline and a pin hole
    if 2010 <= year <= 2021:
        side, z = ("left", -4) if q.kind == "flat" else ("right", 6 if q.kind != "round" else -2)
        key("tray", side, (0, z), 17 if q.kind == "sandwich" else 14, 2.6, .004, q.frame, web=False, edge=.05)
        spot = (w / 2 if side == "left" else -w / 2, mid, z - (6.9 if q.kind == "sandwich" else 5.4))
        part(turned(plate("tray_pin", disc(.45, 24), -.03, .3), side, spot), q.dark, web=False)
    # the bottom
    if p["port"] == "dock":
        hole("bottom", 0, pill(22, 3.0, .7), 2.2)
        part(turned(plate("port_tongue", pill(19, .9, .2), .5, 2.5), "bottom", (0, mid, -h / 2)), q.gap, web=False)
        for x in (-17.2, 17.2):
            hole("bottom", x, pill(6.4, 2.6, .9 if q.kind == "sandwich" else None), .9, shader("mesh", "#1c1c1f", .6, .5, grain=(.25, .9)) if x < 0 else bpy.data.materials["mesh"])
        hole("top", w / 2 - 12, disc(2.0), 2.4)
    else:
        usb = p["port"] == "usb"
        hole("bottom", 0, pill(9.0, 3.1 if usb else 2.7), 3)
        if usb:
            part(turned(plate("port_tongue", pill(6.6, .75, .2), .7, 3), "bottom", (0, mid, -h / 2)), q.gap, web=False)
        n, x0, step = 6, 11.5, 2.2 if p.get("jack") else 2.35
        room = q.w / 2 - q.r - 2
        for s in (-1, 1):
            if s > 0 and p.get("jack"):
                hole("bottom", w / 2 - 14.5, disc(1.85), 3)
                part(turned(revolve("jack_ring", [(1.86, -.02), (2.15, -.02), (2.2, .02), (2.2, .1), (1.86, .1)], (0, 0, 0)), "bottom", (w / 2 - 14.5, mid, -h / 2 + .08)), q.chrome, web=False)
                continue
            for k in range(n):
                x = x0 + k * step
                if x < room:
                    hole("bottom", s * x, disc(.68, 28), 1.2)
    for s in (-1, 1):                                       # two tiny screws beside the port
        x = 7.2 if p["port"] != "dock" else 12.6
        if q.kind != "chrome":
            tools.append(turned(plate("hole", disc(.75, 32), -2, .25), "bottom", (s * x, mid, -h / 2)))
            part(turned(plate(f"screw_{s}", disc(.7, 32), .12, .6, .06), "bottom", (s * x, mid, -h / 2)), q.chrome, web=False)
    if WEB:                                                 # simple dark shapes instead of holes
        for name, x, P in (("port", 0, pill(22, 3, .7) if p["port"] == "dock" else pill(9, 2.8)),):
            part(turned(plate(name, P, -.03, .2), "bottom", (x, mid, -h / 2)), q.dark)
    return tools

# ---- the first phones ----
def body_chrome(q):
    """a deep back of aluminium or plastic, held to the glass by a chrome ring"""
    p, g, w, h = q.p, q.g, q.w, q.h
    seam = g - 3.3                                          # where the ring begins
    metal = q.model == "2007"
    # the back curves from the ring all the way to its middle; its corners grow rounder on the way
    deep, sq, reach = (g + seam), (2.7 if metal else 3.4), (15 if metal else 27)
    a = np.linspace(0, np.pi / 2, fine(64, 13))
    cuts = reach * (1 - np.cos(a) ** (2 / sq))
    ys = seam - .06 - deep * np.sin(a) ** (2 / sq)
    rings = []
    for c, y in zip(cuts, ys):
        W, H = w - 2 * c, h - 2 * c
        R = max(q.r - c * (.42 if metal else .2), 1.5)
        o = outline(W, H, min(R, W / 2 - .05), fine(40, 18))
        rings.append(np.column_stack([o[:, 0], np.full(len(o), y), o[:, 1]]))
    last = rings[-1]
    rings.append(last * (.97, 1, .99))
    first = rings[0].copy(); first[:, 0] *= 1 - 2 / w; first[:, 2] *= 1 - 2 / h
    shell = loft("back", [first] + rings, 40)
    q.mid = seam - 3.1
    q.button = q.chrome if not metal else plastic("buttons", "#1b1b1d", .4)
    tools = sides(q)
    x, z, r = p["lenses"][0]
    tools.append(revolve("hole", [(0, -2.5), (r * .92, -2.5), (r * .92, 3), (0, 3)], (x, -g, z)))
    if not WEB:
        shell = cut(shell, join("holes", tools))
    else:
        for o in tools: bpy.data.objects.remove(o)
    if metal:                                               # the black plastic foot, with a hairline above it
        zc, gap = p["foot"] - h / 2, .1
        foot = slice_(shell, "foot", box("tool", (200, 200, 200), (0, 0, zc - gap / 2 - 100)))
        shell = cut(shell, box("tool", (200, 200, 200), (0, 0, zc + gap / 2 - 100)))
        part(foot, plastic("foot", "#161618", .3))
        part(shell, anodised("back", tone("back", p["frame"]), aluminium, .4))
        part(skin("gap", inset(q.out, .5), [(0, seam - 1), (0, seam - .4)]), q.gap, web=False)
    else:
        part(shell, gloss_plastic("back", tone("back", p["frame"])))
    # the ring: round on the outside, a fine step down to the glass
    e, i = 1.3, 1.55
    q.lip = i
    edge = [(e * (1 - math.cos(a)), g - e * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, fine(16, 5))]
    ring = [(i, seam)] + [(.1, seam), (.0, seam + .1)] + edge + [(i - .06, g), (i, g - .06), (i, seam)]
    part(skin("ring", q.out, ring, caps=False), q.chrome)
    part(skin("ring_gap", q.out, [(.3, seam - .3), (.3, seam + .2)]), q.gap, web=False)
    part(plate("glass", inset(q.out, i + fine(.05, .02)), g - 1.2, g - .02, 0, .2), q.face)

def body_sandwich(q):
    """two sheets of glass on a flat steel band, with thin black gaskets between"""
    p, g = q.p, q.g
    half, lift = 2.95, .28                                  # half the height of the band; the gasket
    ob = skin("frame", q.out, soft(.12, -half, 1, 4) + soft(.12, half, -1, 4))
    ghost = skin("ghost", q.out, [(-.01, -half - .01), (-.01, half + .01)])
    black = shader("gap", "#0b0b0c", 0, .5)
    # the black breaks in the band that split it into antennas
    zs = [(1, q.h / 2 - 13.5), (-1, q.h / 2 - 13.5), (1, 13.5 - q.h / 2), (-1, 13.5 - q.h / 2)] if q.year == 2011 else [(1, 13.5 - q.h / 2), (-1, 13.5 - q.h / 2)]
    for k, (s, z) in enumerate(zs):
        part(slice_(ghost, f"line_{k}", box("tool", (4, 30, .75), (s * (q.w / 2 + 1.5), 0, z))), black)
    if q.year == 2010:
        part(slice_(ghost, "line_top", box("tool", (.75, 30, 4), (q.w / 2 - 17.5, 0, q.h / 2 + 1.5))), black)
    bpy.data.objects.remove(ghost)
    tools = sides(q)
    if not WEB:
        ob = cut(ob, join("holes", tools))
    else:
        for o in tools: bpy.data.objects.remove(o)
    part(ob, q.frame)
    part(skin("gasket", inset(q.out, .5), [(0, -half - lift - .1), (0, half + lift + .1)]), black)
    P = inset(q.out, .3)
    back = plate("back", P, -g, -half - lift, .22, .1)
    x, z, r = p["lenses"][0]
    if not WEB:
        back = cut(back, revolve("hole", [(0, -3), (r * .92, -3), (r * .92, 3), (0, 3)], (x, -g, z)))
    part(back, paint_back(q, "back", "gloss", p["back"]))
    part(plate("glass", P, half + lift, g, .1, .22), q.face)

# ---- the front ----
def front(q):
    """the screen, home button, earpiece, notch or island"""
    p, g = q.p, q.g
    sw, sh, sr = p["screen"]
    up = lambda k: fine(.006, .05) * k                      # tiny steps, so nothing lies in the same plane
    P = tidy(outline(sw, sh, sr, fine(24, 10), p["flow"] if sr > 1 else 0))
    art = WALLPAPERS / f"history-{q.model}-art.jpg"   # borrowed game art, for a private copy only: add --art to show it, and keep those files apart
    picture = art if q.model == "2023" and "--art" in sys.argv and art.exists() else WALLPAPERS / (FINISH.get("screen", "iphone-burgundy.jpg") if q.model == "2026" else f"history-{q.model}.jpg")
    part(lay_picture(plate("display", P, g - .2, g + up(1))), lit(picture))
    grey = shader("mesh_front", "#2a2a2d" if not q.white else "#4b4b4e", .5, .5, grain=(.2, .8), web=(0, .7))
    hole = shader("pit", "#010102", 0, .3, web=(0, .3))
    def eye(x, z, r, y=g):
        """a tiny front camera"""
        part(turned_front(revolve("front_camera", [(0, .0), (r * .45, .001), (r * .5, .004), (r, .004), (r, -.1)], segs=fine(48, 14)), x, z, y + up(1)), hole)
        part(turned_front(revolve("front_camera_glass", [(0, .012), (r * .3, .010), (r * .45, .004), (r * .45, -.1)], segs=fine(32, 10)), x, z, y + up(1.5)), coated("front_camera_glass", "#070b1c", 430))
    if p.get("home"):
        border = (q.h - sh) / 2
        z = -(sh / 2 + border / 2)
        glass = next(o for o in PARTS if o.name == "glass")
        cuts = []
        # the button
        R = 5.45
        mat = glass.data.materials[0]
        metal_ring = q.year >= 2013
        dish = [(0, -.34), (R * .5, -.28), (R * .85, -.12), (R - .25, -.03), (R - .1, -.02), (R - .04, -.06), (R - .04, -.5)] if not metal_ring else [(0, -.06), (R * .7, -.06), (R - .62, -.055), (R - .56, -.09), (R - .56, -.5)]
        if WEB:
            dish = [(0, .02), (R - .3, .02), (R - .3, -.05)]          # under the screen (.05), which grows over it while phones change
        part(turned_front(revolve("home", dish), 0, z, g), mat)
        if metal_ring:
            tint = p["frame"] if not p.get("jet") else "#1a1a1d"
            if q.white: tint = mixed(tint, "#ffffff", .15)
            ring = [(R - .54, -.4), (R - .54, -.02), (R - .48, .02), (R - .1, .02), (R - .04, -.02), (R - .04, -.4)] if not WEB else [(R - .55, .015), (R - .5, .035), (R - .05, .035), (R, .015)]
            part(turned_front(revolve("home_ring", ring), 0, z, g), anodised("home_ring", tint, steel, .16) if not p.get("jet") else METAL["jet"]("home_ring", tint))
        else:                                               # a small square with round corners
            o = tidy(outline(3.7, 3.7, 1.0, fine(12, 4)))
            y = g + (-.30 if not WEB else -.012)
            ring = skin("home_mark", o, [(0, y), (0, y + .05), (.42, y + .05), (.42, y), (0, y)], caps=False, at=(0, z))
            if not WEB:                                     # it follows the hollow of the button
                for v in ring.data.vertices:
                    v.co.y += .11 * (math.hypot(v.co.x, v.co.z - z) / 2.6) ** 2 - .035
            part(ring, shader("home_mark", "#8d8f94" if not q.white else "#9b9da1", 0, .4))
        cuts.append(turned_front(revolve("hole", [(0, -.6), (R, -.6), (R, 2), (0, 2)], segs=fine(128, 32)), 0, z, g))
        # the earpiece
        ez, ew, eh = sh / 2 + border / 2 + .5, (10.5 if q.year < 2014 else 10), 1.5
        P = pill(ew, eh)
        cuts.append(plate("hole", P, g - .35, g + 2, at=(0, ez)))
        part(plate("earpiece", inset(P, fine(-.03, 0)), g - .5, g - .22 if not WEB else g + .04, at=(0, ez)), grey)
        if not WEB:
            part(skin("earpiece_edge", P, [(0, g - .3), (0, g + .01), (.13, g + .01), (.16, g - .02), (.16, g - .3), (0, g - .3)], caps=False, at=(0, ez)), shader("earpiece_edge", "#101012" if not q.white else "#b9b9b6", .2, .3))
            glass = cut(glass, join("holes", cuts))
        else:
            for o in cuts: bpy.data.objects.remove(o)
        # the front camera came in 2010; first beside the earpiece, on the slim ones above it, later beside it again
        if q.kind == "sandwich": eye(9.2, ez, 1.25)
        elif q.kind == "chamfer": eye(0, ez + 4.1, .95)
        elif q.kind.startswith("pebble"):
            eye(9.6, ez, 1.35)
        if q.white and q.year >= 2010 and q.kind != "sandwich":     # the light sensor shows on white phones
            part(plate("sensor", pill(1.1, 1.1) if q.kind == "chamfer" else pill(1.6, 1.6), g - .2, g + up(1), at=(-4.6, ez + 4.1) if q.kind == "chamfer" else (0, ez + 4.0)), hole, web=False)
    if "notch" in p:
        nw, nh = p["notch"]
        part(notch(nw, nh, sh / 2, g + up(2)), q.face)
        y = g + up(2)
        narrow = nw < 30
        ez = sh / 2 + (.55 if narrow else -nh * .42)
        part(plate("earpiece", pill(9.5 if not narrow else 11, .9 if narrow else 1.2), g - .2, y + up(1), at=(0, ez)), grey)
        eye(nw / 2 - 5.6 if narrow else -8.6, sh / 2 - nh * .46, 1.45, y)
        if not narrow:
            part(plate("sensor", pill(1.7, 1.7), g - .2, y + up(1), at=(9.2, sh / 2 - nh * .46)), hole, web=False)
        else:
            part(plate("sensor", pill(3.6, 1.6), g - .2, y + up(1), at=(-nw / 2 + 5.6, sh / 2 - nh * .46)), hole, web=False)
    if "island" in p:
        iw, ih = p["island"]
        z = sh / 2 - 6.4
        part(plate("island", pill(iw, ih, n=fine(32, 10)), g - .1, g + up(2), at=(0, z)), q.face)
        eye(-(iw / 2 - ih / 2), z, ih * .27, g + up(2))
        # the earpiece is a slit between glass and band
        part(plate("earpiece", pill(12, .55), g - .4, g + up(1), at=(0, q.h / 2 - (p["lf"] if q.kind == "flat" else 1.9) - .75)), grey)

def turned_front(ob, x, z, y):
    """a spun piece on the front: its height goes towards +Y"""
    ob.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi, 4, "Z")); ob.data.update()
    return ob

def notch(w, h, top, y):
    """a black tab hanging from the top of the screen: round below, and flowing outwards into the edge above"""
    n, r, f = fine(20, 6), h * .62, 1.1
    a = np.linspace(0, np.pi / 2, n + 1)
    right = [(w / 2 + f - f * math.sin(t), -f + f * math.cos(t)) for t in a]            # the hollow shoulder
    low = [(w / 2 - r + r * math.cos(t), -h + r - r * math.sin(t)) for t in a]
    half = [(w / 2 + f, .25)] + right + low
    P = np.array([(-x, z) for x, z in half] + half[::-1])                               # anticlockwise seen from -Y
    P[:, 1] += top
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return prism("notch", tidy(P if area > 0 else P[::-1]), y - .1, y)

# ---- the camera ----
def camera(q):
    p, g = q.p, q.g
    c = p["frame"]
    ring = q.chrome if q.kind in ("chrome", "sandwich") else anodised("lens_ring", mixed(c, "#ffffff", .08), steel, .14) if not p.get("jet") else METAL["jet"]("lens_ring", c)
    y = -g
    if "bump" in p:
        w, h, r, x, z, up = p["bump"]
        P = tidy(outline(w, h, r, fine(40, 10), .6 if r < min(w, h) / 2 - .5 else 0))
        slim = q.kind in ("round", "pebble", "pebble-glass") and min(w, h) < 12          # a pill of black glass in a metal rim
        if slim:
            part(skin("bump", P, [(.75, y + .2), (.0, y + .2), (.0, y - up + .3)] + soft(.26, y - up, 1)[::-1] + [(.72, y - up), (.75, y - up + .03), (.75, y + .2)], caps=False, at=(x, z)), ring)
            part(plate("bump_glass", inset(P, .7), y - up + .06, y + .1, .04, at=(x, z)), face_glass("bump_glass", "#08080a"))
            y -= up - .06
        else:
            flare = .55 if q.model != "2026" else 1.3
            f = [(-flare * (1 - math.sin(a)), y + .02 - flare * (1 - math.cos(a)) * min(1, up / 2.2)) for a in np.linspace(0, math.pi / 2, fine(12, 4))]
            e = min(.55, up * .4) if q.model not in ("2026", "air-2025") else .95
            top = [(e * (1 - math.sin(a)), y - up + e * (1 - math.cos(a))) for a in np.linspace(math.pi / 2, 0, fine(14, 4))]
            prof = [(-flare, y + .25)] + f + top
            ob = skin("bump", P, prof[::-1], at=(x, z), smooth=50)
            if q.model == "2026":
                mat = q.frame
            else:
                mat = paint_back(q, "bump", p["plate"], mixed(p["back"], "#ffffff", .06 if p["plate"] == "satin" else 0))
            part(ob, mat)
            y -= up
    for k, (x, z, r) in enumerate(p["lenses"]):
        if q.kind in ("chrome", "sandwich"):
            if q.kind == "chrome":                          # the back is a little lower here than in the middle
                y = back_depth(q, x, z) - .02
            lens(f"lens_{k}", x, z, r, y, ring, .16, tint=k, deep=1.6 if not WEB else 0)
        elif q.kind == "chamfer":
            lens(f"lens_{k}", x, z, r, y - .02, ring, .3, tint=k)
        else:
            high = 1.1 if r > 4.5 else .8 if "bump" not in p else .45
            lens(f"lens_{k}", x, z, r if r < 4.31 and "bump" not in p else r * (.93 if r < 4.31 else 1), y, ring if r > 4.31 or "bump" not in p else steel("lens_rim", "#1d1d20", .2) if k == 0 else bpy.data.materials["lens_rim"], high, tint=k)
    if "flash" in p:
        x, z, r = p["flash"]
        flash("flash", x, z, r, y if "bump" in p and on(p["bump"], x, z) else -g)
        if q.year >= 2013:
            mic = (x + r + 1.6, z) if "bump" not in p or not on(p["bump"], x, z) else None
            if q.kind == "chamfer" or q.kind == "pebble": mic = ((p["lenses"][0][0] + x) / 2 + .4, z)
            if mic and q.kind != "sandwich":
                part(plate("mic", disc(.38, 24), -g - .012, -g + .2, at=mic), q.dark, web=False)

def on(bump, x, z):
    return abs(x - bump[3]) < bump[0] / 2 and abs(z - bump[4]) < bump[1] / 2

def back_depth(q, x, z):
    """the y of the curved back at this place"""
    ob = next(o for o in PARTS if o.name == "back")
    d = min((v.co for v in ob.data.vertices if v.co.y < -q.g + 2 and math.hypot(v.co.x - x, v.co.z - z) < 4.5), key=lambda v: v.y)
    return d.y

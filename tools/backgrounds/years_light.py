"""Backgrounds for 2021 (bars of light), 2022 (galaxy), 2024 (ring of light) and 2026 (red glass ribbons)."""
import json, pathlib
from stage import *

def bloom(strength, size=.6, threshold=1):
    """the soft halo a camera lens gives to very bright things"""
    s, g = bpy.context.scene, bpy.data.node_groups.new("bloom", "CompositorNodeTree")
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    view, glare, out = g.nodes.new("CompositorNodeRLayers"), g.nodes.new("CompositorNodeGlare"), g.nodes.new("NodeGroupOutput")
    for k, v in dict(Type="Bloom", Quality="High", Threshold=threshold, Strength=strength, Size=size).items():
        glare.inputs[k].default_value = v
    link(g, (view.outputs["Image"], glare.inputs["Image"]), (glare.outputs["Image"], out.inputs[0]))
    s.compositing_node_group = g

def unseen(ob):
    """a light source that only shows by what it lights"""
    ob.visible_camera = ob.visible_glossy = False
    return ob

def neon(edge, middle):
    """a tube of light: rich colour at its edge, hotter in the middle"""
    def build(t, color, alpha):
        e, w, m = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeLayerWeight"), t.nodes.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        m.inputs["From Max"].default_value, m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = .75, middle, edge
        link(t, (w.outputs["Facing"], m.inputs["Value"]), (m.outputs[0], e.inputs["Strength"]), (color, e.inputs["Color"]))
        return e.outputs[0]
    return tinted("neon", build)

def mix(stops, at):
    """colours along a line: stops are hex colours spread evenly from 0 to 1"""
    c = np.array([srgb(h) for h in stops])
    return np.column_stack([np.interp(at, np.linspace(0, 1, len(c)), c[:, i]) for i in range(3)])

# ---- 2021: leaning panels with light hidden behind their edges ----
def y2021():
    a = math.radians(35)
    along, up = np.array([math.cos(a), 0, -math.sin(a)]), np.array([math.sin(a), 0, math.cos(a)])
    # height of each lower edge, light colours from left to right, power
    bars = [(-10, "#1b3cff", "#2a55ff", .3), (-7.8, "#1b3cff", "#2a55ff", .3),
            (-5.6, "#1b3cff", "#2a55ff", .5), (-3.5, "#1a35ff", "#3b6bff", .7), (-1.5, "#2c3bff", "#6a4dff", 1), (.75, "#5a35ff", "#a25bff", .9),
            (2.9, "#d0367f", "#ff6f8e", 1.2), (4.8, "#ff6a72", "#ffb48a", 1.15), (6.9, "#ff8468", "#ffb7a4", .7), (9.1, "#8a3cff", "#c05cff", .7),
            (11.4, "#2c46ff", "#5a63ff", .7), (13.6, "#d0407f", "#ff8f8e", .5), (16, "#5a35ff", "#a25bff", .4),
            (18.4, "#2c46ff", "#5a63ff", .3), (20.8, "#1b3cff", "#2a55ff", .25)]
    matt = surface("matt", (.42, .42, .45), Roughness=.62, Specular_IOR_Level=.25)
    t = np.linspace(-24, 24, 120)
    # each panel seen from its end: (height above the lower edge, depth). The lower lip stands out and is a little rounded
    side = np.array([(3.1, 1.32), (.06, .02), (.02, .0), (0, .03), (0, .09), (.03, .12), (3.1, 1.42)])
    for low, left, right, power in bars:
        at = lambda h, y: (low + h) * up + t[:, None] * along + [0, 2 + y, 0]
        rows = np.concatenate([at(h, y) for h, y in side])
        mesh("panel", rows, grid(len(side), len(t)), matt).data.polygons.foreach_set("use_smooth", np.zeros((len(side) - 1) * (len(t) - 1), bool))
        x = at(0, 0)[:, 0]
        fade = smooth((x + 7.5) / 7) * (1 - .55 * smooth((x - 3) / 8))
        c = mix([left, right], (x + 5) / 10) * (fade * power)[:, None]
        strip = np.concatenate([at(.16, .3), at(.2, .42)])
        unseen(mesh("strip", strip, grid(2, len(t)), glowing(26), np.column_stack([np.vstack([c, c]), np.ones(2 * len(t))])))
    floor(.14)
    light((6, -12, 12), (0, 2, 4), 8, 3, "#8fa0ff", 60)
    return dict(samples=128, blur=0, exposure=0)

# ---- 2022: a spiral galaxy over a still black floor ----
def far(x, z, y):
    """where something must be at depth y to be seen at x, z"""
    return np.column_stack([x * (1 + y / 20), np.broadcast_to(y, x.shape), 1.7 + (z - 1.7) * (1 + y / 20)])

TILT, TURN, AT, PITCH = .46, .30, (-.5, 4.0), .27               # how flat it looks, how it leans, its middle, how open the arms are

def mist(u, v, seed, octaves):
    """soft noise from two turned layers, so no squares show"""
    return .5 + .72 * (cloud(u, v, seed, octaves) + cloud(u * .77 - v * .64 + 60, u * .64 + v * .77 + 60, seed + 50, octaves) - 1)

def y2022():
    rng = np.random.default_rng(22)
    R = 5.9
    # the haze, painted in the plane of the disc
    x, z = np.meshgrid(np.linspace(-8.5, 7.5, 2600), np.linspace(.1, 8.6, 1380))
    a, b = x - AT[0], z - AT[1]
    u, v = a * math.cos(TURN) + b * math.sin(TURN), (b * math.cos(TURN) - a * math.sin(TURN)) / TILT
    r, th = np.hypot(u, v) + 1e-3, np.arctan2(v, u)
    lane = th - np.log(r) / PITCH                               # the same all along an arm
    n1, n2 = mist(u * 1.1 + 40, v * 1.1 + 40, 5, 5), mist(u * 3 + 90, v * 3 + 90, 9, 6)
    thread = cloud(lane * 32 / np.pi, np.log(r) * 7 + 30, 17, 5)   # noise drawn out along the arms
    phase = 2 * lane + (n1 - .5) * 2.4 + (thread - .5) * 1.6
    arm = (.5 + .5 * np.cos(phase)) ** 1.8
    between = (.5 + .5 * np.cos(phase * 2 + 1.2)) ** 3 * .3
    disc = np.exp(-(r / 3.1) ** 1.4) * smooth((R + .9 - r) / 3)
    dust = (.5 + .5 * np.cos(phase - 1.25)) ** 4 * 1.2 + smooth((thread - .45) * 3.2) * .7 + smooth((n2 - .5) * 5) * .8
    clear = np.exp(-2.6 * dust * smooth((r - .25) / 1.2))
    body = disc * (.14 + 1.5 * arm + between) * (.15 + 1.7 * np.clip(n2, 0, 1) ** 1.3) * clear
    core = np.exp(-(r / .8) ** 1.1) * .55 * (.4 + .6 * clear) + np.exp(-(np.hypot(a, b * 1.25) / .5) ** 1.3) * .8   # the middle is a ball, not flat
    tone = np.clip(r / 4.8 + (n1 - .5) * .5, 0, 1)
    hue = mix(["#ffd0cc", "#f08fd0", "#a865f0", "#6a5cf5", "#4f86ff"], tone.ravel()).reshape(*r.shape, 3)
    knots = (smooth((mist(u * 6 + 7, v * 6 + 7, 3, 6) - .5) * 2.6) ** 2 * arm * disc * smooth(r - .8))[..., None] * srgb("#ff4f9a")
    rgb = body[..., None] * hue * 3.4 + knots * 1.7 + core[..., None] * srgb("#ffcfc0") * .7
    edge = smooth((x + 8.5) / 2) * smooth((7.5 - x) / 2) * smooth((z - .1) / 1.2) * smooth((8.6 - z) / 1.2)
    y = 6
    sheet("haze", far(np.array([-8.5, 7.5, 7.5, -8.5]), np.array([.1, .1, 8.6, 8.6]), y), np.dstack([rgb * edge[..., None], edge]))
    # the stars, thickest where the haze is bright
    n, many = 120000, ((body + .012 * disc) * edge).ravel() ** .8
    at = np.searchsorted(np.cumsum(many) / many.sum(), rng.random(n))
    px, pz = x.ravel()[at] + rng.normal(size=n) * .02, z.ravel()[at] + rng.normal(size=n) * .02
    glow = rng.random(n)
    c = (hue.reshape(-1, 3)[at] * .5 + .5) * (.2 + 1.6 * glow ** 6)[:, None]
    stars = discs("stars", far(px, pz, y - .1), .0032 + .003 * glow ** 6 + .009 * (glow > .997), c, glowing(1.6), 6)
    stars.visible_glossy = False                                # single stars would be streaks in the floor
    # the sky far behind
    n = 5200
    sx, sz = rng.uniform(-15, 15, n), rng.uniform(.5, 16, n)
    big = rng.random(n) ** 9
    c = mix(["#ffd8cc", "#ffffff", "#c9d4ff", "#b9a8ff"], rng.random(n)) * (.12 + 1.6 * big)[:, None] * (.35 + .65 * smooth((sx + 9) / 6))[:, None]
    sky = discs("sky", far(sx, sz, 6.6), .005 + .012 * big, c, glowing(2), 6)
    sky.visible_glossy = False
    def paint(x, z):
        n = cloud(x / 6 + 5, z / 6 + 5, 14, 5)
        near = np.exp(-((x + .5) / 9) ** 2 - ((z - 5) / 6.5) ** 2)
        low = np.exp(-((x + .5) / 7) ** 2 - ((z - .2) / 1.6) ** 2)
        return (near * (.25 + 1.2 * n ** 2))[..., None] * srgb("#3b2a86") * .10 + low[..., None] * srgb("#5a3fc0") * .07 + srgb("#06060f") * .5
    backdrop(7, paint)
    floor(.10, (.008, .008, .011))
    bloom(.35, .5, 1)
    return dict(samples=128, blur=0, exposure=.2)

# ---- 2024: a ring of light close to a dark wall ----
def y2024():
    n, w, h, r = 900, 4.25, 3.3, 1.45                           # points, half width, half height, corner
    # a rounded rectangle with even steps
    q = np.linspace(0, np.pi / 2, 200)
    P = np.vstack([np.column_stack([cx * (w - r) + r * np.cos(q + k * np.pi / 2), cz * (h - r) + r * np.sin(q + k * np.pi / 2)]) for k, (cx, cz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)])])
    P = np.vstack([P, P[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, d[-1], n)
    X, Z = np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])
    f = t / d[-1]
    wave = .09 * np.sin(2 * np.pi * 5 * f + .6) + .06 * np.sin(2 * np.pi * 8 * f + 2)
    size = np.hypot(X, Z)
    X, Z = X + wave * X / size, Z + wave * Z / size
    pts = np.column_stack([X - .55, .5 + .12 * np.sin(2 * np.pi * 3 * f), Z + 3.85])
    c = mix(["#ff7a1c", "#ff5fb0", "#b65cff", "#38c8ff", "#22d8ff", "#2f7bff", "#7a45ff", "#ff3fae", "#ff2b3c", "#ff5a1c", "#ff7a1c"], f)
    tubes("ring", [(pts, .052, c)], neon(.9, 3), 24)
    unseen(tubes("spill", [(pts + [0, .1, 0], .03, c)], glowing(75), 6))    # the same tube again, only for the light on the wall
    def build(t):                                               # dark plaster, brushed by hand
        p, co, a, b, bump, ro = (t.nodes.new("ShaderNode" + k) for k in ("BsdfPrincipled", "NewGeometry", "TexNoise", "TexNoise", "Bump", "MapRange"))
        a.inputs["Scale"].default_value, a.inputs["Detail"].default_value = 1.3, 8
        b.inputs["Scale"].default_value, b.inputs["Detail"].default_value = 9, 6
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .4, .06
        ro.inputs["To Min"].default_value, ro.inputs["To Max"].default_value = .24, .5
        p.inputs["Base Color"].default_value = (.075, .077, .085, 1)
        link(t, (co.outputs["Position"], a.inputs["Vector"]), (co.outputs["Position"], b.inputs["Vector"]), (a.outputs[0], ro.inputs["Value"]), (ro.outputs[0], p.inputs["Roughness"]), (b.outputs[0], bump.inputs["Height"]), (bump.outputs[0], p.inputs["Normal"]))
        return p.outputs[0]
    mesh("wall", [(-40, 1.75, -1), (40, 1.75, -1), (40, 1.75, 34), (-40, 1.75, 34)], [(0, 1, 2, 3)], material("wall", build))
    floor(.15)
    bloom(.8, .6, .6)
    return dict(samples=128, blur=0, exposure=0)

# ---- 2026: glass tubes with a hot core over red satin ----
def y2026():
    L = [np.array(l) for l in json.loads((pathlib.Path(__file__).parent / "ribbon.json").read_text())]
    lines = [L[0], L[1], L[2], L[3], np.vstack([L[4][1:], L[6]]), np.vstack([L[5][:1], L[7]])]
    wide, left, top, n = 12, -5.9, 7.45, 600
    core, outer, inner = [], [], []
    for i, l in enumerate(lines):
        if i == 1:
            l[:, 1] = np.minimum(l[:, 1], .575)                 # the lowest line stays above the floor
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(l[:, :2], axis=0).T))] * wide
        keep = np.r_[True, np.diff(d) > 1e-6]; l, d = l[keep], d[keep]
        t = np.linspace(0, d[-1], n)
        x, y, b = (np.interp(t, d, l[:, k]) for k in range(3))
        p = np.column_stack([left + x * wide, np.full(n, -.36 if i > 3 else 0), top - y * wide])   # the arcs pass in front
        soft, k = np.pad(p, ((20, 20), (0, 0)), "reflect", reflect_type="odd"), np.hanning(41) / np.hanning(41).sum()
        p = np.column_stack([np.convolve(q, k, "valid") for q in soft.T])   # round the short straight steps of the curves
        cap = np.sqrt(np.clip(1 - np.clip(1 - np.minimum(t, d[-1] - t) / .17, 0, 1) ** 2, .0004, 1))   # round ends
        fade = smooth((d[-1] - t - .15) / .6) if i > 3 else smooth(np.minimum(t, d[-1] - t) / .3 - .5)
        if i > 3:
            cap = cap * (.3 + .7 * smooth((d[-1] - t) / 1.4))   # drawn out to a point
        core.append((p, .021, srgb("#ff5a62") * (b ** 1.5 * fade)[:, None]))
        outer.append((p, .17 * cap, (1, 1, 1)))
        inner.append((p, .115 * cap, (1, 1, 1)))
    tubes("core", core, glowing(20), 10)
    for name, shape, color, ior in (("outer", outer, (1, .62, .64), 1.45), ("inner", inner, (1, 1, 1), 1 / 1.45)):
        g = tubes(name, shape, surface(name, color, Roughness=0, IOR=ior, Transmission_Weight=1), 48)
        g.visible_shadow = g.visible_diffuse = False            # the core lights the room straight through the glass
    x, z = np.meshgrid(np.linspace(-18, 18, 1400), np.linspace(-.5, 18, 720))
    q = x - 9                                                   # the best folds are behind the phones
    way = q * .85 + z * .3 + (cloud(q / 9 + 3, z / 13 + 3, 31, 2) - .5) * 6
    fold = .5 + .5 * np.sin(way * 2.1 + 1.1 * np.sin(way * .7))
    y = 1.85 - 1.05 * fold ** 1.2 - .25 * np.sin(way * .5 + 1) + .5 * (cloud(q / 5 + 9, z / 8 + 5, 12, 2) - .5)
    satin = surface("satin", (.17, .009, .022), Roughness=.3, Sheen_Weight=.35, Sheen_Roughness=.4, Sheen_Tint=(1, .35, .4, 1))
    mesh("satin", np.column_stack([x.ravel(), y.ravel(), z.ravel()]), grid(*x.shape), satin)
    floor(.11, (.012, .007, .008))
    light((12, -6, 25), (4, 1, 3), 26, 8, "#ff9ca2", 3000)              # one long lamp, seen as the fine line on every tube
    light((-9, -6, 8), (-1, 1, 4), .8, 7, "#ff7a88", 40)
    bloom(.3, .5, 1)
    return dict(samples=144, blur=.02, exposure=0)

# ---- the folding phone, first of the spin-offs: a wall of folded paper ----
def yduo():
    """rows of parallelograms that fold up like a map; every fold catches the light from another side"""
    S, L, V, H = 2.3, 2.5, 1.0, 1.25                        # width and height of a fold, how slanted it is, how deep
    i, j = np.meshgrid(np.arange(-10, 11), np.arange(-3, 10))
    x, z, y = S * i + .6, L * j + V * (i % 2) + .2, 5.5 + H * (j % 2)
    ob = mesh("paper", np.column_stack([x.ravel(), y.ravel(), z.ravel()]), grid(*i.shape), surface("paper", srgb("#cfc4dc"), Roughness=.7, Sheen_Weight=.2))
    ob.data.polygons.foreach_set("use_smooth", np.zeros(len(ob.data.polygons), bool))
    floor(.13, far=5)
    light((10, -4, 11), (2.5, 6, 5), 3, 5, "#ffb98c", 950)       # low evening sun from the upper right
    light((-7, -5, 6), (2, 6, 4), 3, 4, "#4f3bff", 330)          # violet dusk from the left
    light((3, -10, 3), (2, 6, 3), 5, 4, "#8a5cd0", 90)
    return dict(samples=112, blur=.12, exposure=0)

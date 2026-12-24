"""Backgrounds for 2017 (glass pavilion), 2018 (soap bubble planet), 2019 (glass cube at night) and 2020 (ring in a park)."""
from stage import *

# ---- shared by the places ----
def nodes(t, *kinds):
    return [t.nodes.new("ShaderNode" + k) for k in kinds]

def math_node(t, op, a, b=None, clamp=False):
    n = t.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None:
            t.links.new(v, n.inputs[i]) if hasattr(v, "is_output") else setattr(n.inputs[i], "default_value", v)
    return n.outputs[0]

def ramp(t, value, stops):
    """stops: (place, colour as #rrggbb, strength)"""
    n = t.nodes.new("ShaderNodeValToRGB"); e = n.color_ramp.elements
    while len(e) < len(stops):
        e.new(.5)
    for el, (at, hex_, power) in zip(e, stops):
        el.position, el.color = at, (*(srgb(hex_) * power), 1)
    t.links.new(value, n.inputs[0])
    return n.outputs[0]

def dusk(stops, clouds, strength=1, middle=.05, wide=.5):
    """an evening sky all round; stops go up from the horizon, clouds is their colour. It is brightest round x = middle"""
    w = bpy.context.scene.world; t = w.node_tree; t.nodes.clear()
    co, sep, scale, tex, mix, bg, out, side = nodes(t, "TexCoord", "SeparateXYZ", "Mapping", "TexNoise", "MixRGB", "Background", "OutputWorld", "MixRGB")
    link(t, (co.outputs["Generated"], sep.inputs[0]), (co.outputs["Generated"], scale.inputs["Vector"]), (scale.outputs[0], tex.inputs["Vector"]))
    scale.inputs["Scale"].default_value = (2.2, 2.2, 17)
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Distortion"].default_value = 1.6, 7, .5
    up = math_node(t, "MULTIPLY", sep.outputs["Z"], 1.6, True)
    thick = math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", tex.outputs[0], .5), 2.6, True)
    link(t, (ramp(t, up, stops), mix.inputs[1]), (thick, mix.inputs[0]))
    mix.inputs[2].default_value = (*srgb(clouds), 1)
    off = math_node(t, "DIVIDE", math_node(t, "SUBTRACT", sep.outputs["X"], middle), wide)
    near = math_node(t, "POWER", 2.718, math_node(t, "MULTIPLY", math_node(t, "MULTIPLY", off, off), -1))
    side.blend_type = "MULTIPLY"; side.inputs[0].default_value = .8
    link(t, (mix.outputs[0], side.inputs[1]), (near, side.inputs[2]), (side.outputs[0], bg.inputs[0]), (bg.outputs[0], out.inputs[0]))
    bg.inputs[1].default_value = strength

def unseen(lamp):
    """light that does not show up in glass or on the floor"""
    lamp.visible_glossy = False

def turned(name, profile, mat, at=(0, 0, 0), seg=384, e=.015):
    """a shape turned round an upright axis. profile: (radius, height) points; corners stay crisp"""
    p = np.asarray(profile, float); rows = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        d = (b - a) / np.linalg.norm(b - a); s = min(e, np.linalg.norm(b - a) / 5)
        rows += [a + d * s, a + d * s * 2, b - d * s * 2, b - d * s]
    rows = np.array(rows + [p[-1]]); th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = np.column_stack([np.outer(rows[:, 0], np.cos(th)).ravel(), np.outer(rows[:, 0], np.sin(th)).ravel(), np.repeat(rows[:, 1], seg)])
    ob = mesh(name, V, grid(len(rows), seg, True), mat); ob.location = at
    return ob

def thin_glass(name, clear=(.9, .95, .96), shine=.9, base=.05):
    """thin panes: see-through from the front, a mirror at a low angle"""
    def build(t):
        see, gloss, mix, face = nodes(t, "BsdfTransparent", "BsdfGlossy", "MixShader", "LayerWeight")
        see.inputs[0].default_value = (*clear, 1); gloss.inputs["Roughness"].default_value = .01
        f = math_node(t, "ADD", math_node(t, "MULTIPLY", math_node(t, "POWER", face.outputs["Facing"], 4), shine), base, True)
        link(t, (f, mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (gloss.outputs[0], mix.inputs[2]))
        return mix.outputs[0]
    return material(name, build)

def trees(places, sizes, tint, detail=2, seed=5, haze=None):
    """many round, lumpy trees in one mesh. tint: N x 3"""
    import bmesh
    rng, kinds = np.random.default_rng(seed), []
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=detail, radius=1)
    ball = np.array([v.co[:] for v in b.verts]); F = np.array([[v.index for v in f.verts] for f in b.faces]); b.free()
    for _ in range(12):                                     # a dozen different trees, each with its own bumps
        c = rng.normal(size=(26, 3)); c /= np.linalg.norm(c, axis=1)[:, None]
        r = .74 + .34 * np.clip((ball @ c.T).max(axis=1) - .72, 0, 1) / .28
        kinds.append(ball * r[:, None] * [1, 1, .95])
    n, m = len(places), len(ball)
    v, a = np.array(kinds)[rng.integers(0, 12, n)], rng.random(n) * 6.3
    x, y = v[..., 0] * np.cos(a)[:, None] - v[..., 1] * np.sin(a)[:, None], v[..., 0] * np.sin(a)[:, None] + v[..., 1] * np.cos(a)[:, None]
    s = np.asarray(sizes)[:, None]
    P = np.dstack([places[:, :1] + x * s, places[:, 1:2] + y * s, places[:, 2:3] + (v[..., 2] * rng.uniform(.9, 1.35, (n, 1)) + .8) * s])
    C = np.repeat(np.asarray(tint)[:, None], m, axis=1) * (.55 + .45 * smooth(v[..., 2:] * .6 + .6))
    def build(t, color, alpha):
        p, tex, bump, geo, mix = nodes(t, "BsdfPrincipled", "TexNoise", "Bump", "NewGeometry", "MixRGB")
        p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = .8, .2
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 9 / float(np.mean(sizes)) * .5, 4
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .9, float(np.mean(sizes)) * .35
        mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = .9
        link(t, (geo.outputs["Position"], tex.inputs["Vector"]), (tex.outputs[0], bump.inputs["Height"]), (bump.outputs[0], p.inputs["Normal"]),
             (color, mix.inputs[1]), (ramp(t, tex.outputs[0], [(.3, "#404040", 1), (.7, "#ffffff", 1.6)]), mix.inputs[2]), (mix.outputs[0], p.inputs["Base Color"]))
        return far_air(t, p.outputs[0], *haze) if haze else p.outputs[0]
    return mesh("trees", P.reshape(-1, 3), (F[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 3), tinted("trees", build),
                np.dstack([C, np.ones((n, m, 1))]).reshape(-1, 4))

def far_air(t, shader, hex_, power, start, depth):
    """things far away fade into the colour of the evening air"""
    geo, sep, air, mix = nodes(t, "NewGeometry", "SeparateXYZ", "Emission", "MixShader")
    air.inputs[0].default_value, air.inputs[1].default_value = (*srgb(hex_), 1), power
    link(t, (geo.outputs["Position"], sep.inputs[0]))
    k = math_node(t, "DIVIDE", math_node(t, "SUBTRACT", sep.outputs["Y"], start), depth, True)
    link(t, (k, mix.inputs[0]), (shader, mix.inputs[1]), (air.outputs[0], mix.inputs[2]))
    return mix.outputs[0]

def paving(name, color, rough, size, joint=.012, wet=0, far=160):
    """a stone floor in big slabs. wet: how much of it is covered by puddles"""
    def build(t):
        p, geo, brick, tex, big, mix, bump = nodes(t, "BsdfPrincipled", "NewGeometry", "TexBrick", "TexNoise", "TexNoise", "MixRGB", "Bump")
        brick.offset = .5; brick.inputs["Scale"].default_value = 1
        brick.inputs["Brick Width"].default_value, brick.inputs["Row Height"].default_value = size * 1.6, size
        brick.inputs["Mortar Size"].default_value, brick.inputs["Mortar Smooth"].default_value = joint, .4
        for k, f in (("Color1", 1), ("Color2", .82), ("Mortar", .4)):
            brick.inputs[k].default_value = (*(np.array(color) * f), 1)
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 6, 8
        big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = .42, 4
        mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = .35
        link(t, *((geo.outputs["Position"], n.inputs["Vector"]) for n in (brick, tex, big)))
        link(t, (brick.outputs["Color"], mix.inputs[1]), (tex.outputs[0], mix.inputs[2]), (mix.outputs[0], p.inputs["Base Color"]))
        dry = math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", big.outputs[0], .5 - (.5 - wet) * .25 if wet else .1), 7 if wet else 1, True)
        fine = math_node(t, "MULTIPLY", tex.outputs[0], dry)
        link(t, (math_node(t, "ADD", math_node(t, "MULTIPLY", fine, rough * 1.5), rough * (.12 if wet else .5)), p.inputs["Roughness"]))
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .25 if wet else .04, .02
        link(t, (fine, bump.inputs["Height"]), (bump.outputs[0], p.inputs["Normal"]))
        return p.outputs[0]
    return mesh(name, [(-120, -24, 0), (120, -24, 0), (120, far, 0), (-120, far, 0)], [(0, 1, 2, 3)], material(name, build))

# ---- 2017: a round glass pavilion at dusk ----
def y2017():
    rng, C = np.random.default_rng(17), (0, 14, 0)
    dusk([(0, "#ff9a56", .8), (.07, "#d9774f", .5), (.17, "#7a5a78", .3), (.36, "#24407c", .28), (.75, "#0c1b44", .22)], "#4a3a5c", .8)
    paving("stone", (.58, .56, .54), .11, 2.6, .02)
    top, glass, roof = 8.0, 7.35, 8.75
    # the roof: a thin silver wing with a sharp edge, pale and softly lit underneath
    turned("roof", [(.01, top + .85), (3, top + .8), (6, top + .62), (roof - .5, top + .38), (roof - .06, top + .3), (roof, top + .26), (roof - .06, top + .21), (roof - .7, top + .1), (glass + .12, top)],
           surface("silver", (.72, .74, .77), Metallic=1, Roughness=.24), C)
    def under(t):                                           # the ceiling glows more towards the middle
        geo, sep, p = nodes(t, "TexCoord", "SeparateXYZ", "BsdfPrincipled")
        link(t, (geo.outputs["Object"], sep.inputs[0]))
        r = math_node(t, "SQRT", math_node(t, "ADD", math_node(t, "POWER", sep.outputs["X"], 2), math_node(t, "POWER", sep.outputs["Y"], 2)))
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.7, .64, .56, 1), .5
        link(t, (ramp(t, math_node(t, "DIVIDE", r, glass), [(0, "#ffc98c", .6), (.7, "#ffb46c", .34), (.97, "#ff9d55", .16)]), p.inputs["Emission Color"]))
        p.inputs["Emission Strength"].default_value = 1
        return p.outputs[0]
    turned("ceiling", [(glass + .2, top + .01), (.01, top + .01)], material("ceiling", under), C)
    for r, n in ((6.6, 40), (5.2, 30), (3.8, 22)):          # small round lamps sunk in the ceiling
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            turned("lamp", [(.075, 0), (.001, 0)], bpy.data.materials.get("lamp") or surface("lamp", (0, 0, 0), Emission_Color=(*srgb("#ffd9a8"), 1), Emission_Strength=9),
                   (C[0] + r * math.cos(a), C[1] + r * math.sin(a), top - .02), 16)
    # the wall: tall curved panes with a fine joint between them
    count = 40
    turned("glass", [(glass, .05), (glass, top)], thin_glass("pane"), C, 480)
    joint = surface("joint", (.55, .6, .6), Roughness=.25, Emission_Color=(*srgb("#ffd2a0"), 1), Emission_Strength=.05)
    tubes("joints", [([(C[0] + glass * math.cos(a), C[1] + glass * math.sin(a), z) for z in (.05, 4, top)], .017, (1, 1, 1)) for a in np.linspace(0, 2 * np.pi, count, endpoint=False) + .06], joint, 6)
    turned("foot", [(glass + .06, 0), (glass + .06, .09), (glass - .06, .09), (glass - .06, 0)], surface("foot", (.5, .5, .52), Metallic=1, Roughness=.3), C)
    # inside: a low round wall of pale stone where the stairs go down, and light coming up out of it
    turned("well", [(3.0, 0), (3.0, 1.0), (2.8, 1.0), (2.8, 0)], surface("pale", (.62, .57, .5), Roughness=.35), (0, 15.5, 0))
    unseen(light((0, 14, top - .15), (0, 14, 0), 9.5, 9.5, "#ffb873", 2600))
    unseen(light((0, 15.5, .2), (0, 15.5, 8), 4, 4, "#ffc78a", 260))
    # trees far behind
    n, many = 24000, 170                                    # small lumps piled up, so the crowns look leafy
    crown = np.column_stack([rng.uniform(-80, 80, many), rng.uniform(54, 86, many), rng.uniform(1.6, 4.6, many)])[rng.integers(0, many, n)]
    a, h = rng.random(n) * 6.3, rng.random(n)
    out = crown[:, 2] * .8 * np.sqrt(np.clip(1 - (h * 1.5 - .5) ** 2, 0, 1)) * rng.random(n) ** .6
    P = np.column_stack([crown[:, 0] + out * np.cos(a), crown[:, 1] + out * np.sin(a), h * crown[:, 2] * 1.35 - .3])
    trees(P, rng.uniform(.12, .4, n) * rng.random(n) ** .4 + .05, srgb("#1c2a22") * rng.uniform(.4, 1.1, (n, 1)), 2, haze=("#5a4458", .09, 40, 160))
    unseen(light((-7, -12, 14), (1, 2, 0), 14, 5, "#c9d4f4", 1250))   # the cool sky behind you
    return dict(samples=144, blur=.05, exposure=0)

# ---- 2018: a planet that is really a soap bubble ----
def film(width=3072):
    """the colours of a stirred soap film, painted on the side of the ball that you see"""
    lon, lat = globe(width // 2)
    way = np.dstack([np.cos(lat) * np.sin(lon), -np.cos(lat) * np.cos(lon), np.sin(lat)])
    turn = np.arccos(np.minimum(np.abs(way[..., 1]), 1)); k = turn / (np.sin(turn) + 1e-4)
    x, z = way[..., 0] * k, way[..., 2] * k                # the far half is a mirror picture of the near half
    x, z = x * .94 + z * .34, z * .94 - x * .34             # the bands lie at a slant
    a, b, side = x, z, np.linspace(-5, 5, 1000)
    p, q = np.meshgrid(side, side)
    flow = cloud(p * 1.05 + 11.5, q * 1.5 + 5, 21, 3) + .22 * cloud(p * 3.4 + 2, q * 4.4 + 9, 22, 2)
    down, across = np.gradient(flow, side[1] - side[0])
    for _ in range(26):                                     # follow the flow backwards, so the bands curl up
        i, j = (np.clip((v + 5) * 99.9, 0, 998) for v in (b, a))
        m, n = i.astype(int), j.astype(int); f, g = i - m, j - n
        at = lambda v: (v[m, n] * (1 - g) + v[m, n + 1] * g) * (1 - f) + (v[m + 1, n] * (1 - g) + v[m + 1, n + 1] * g) * f
        a, b = a - at(down) * .026, b + at(across) * .026
    w = b * .8 + .12 * a + .4 * cloud(a * 1.1 + 4, b * 3 + 3, 23, 3) + .1 * cloud(a * 3, b * 15, 24, 3) + .75 * (1 - np.cos(turn)) ** 3   # thin rings close to the rim
    stops = ["#101f6e", "#2f63d0", "#9fc4ee", "#f6dc9a", "#eda23c", "#c8447a", "#6d1f86"]
    c = np.array([srgb(h) for h in stops + stops[:1]])
    s = (w * 1.15 % 1) * len(stops); i = np.minimum(s.astype(int), len(stops) - 1); f = smooth(s - i)[..., None]
    return np.dstack([c[i] * (1 - f) + c[i + 1] * f, np.ones(lon.shape)])

def y2018():
    backdrop(26, lambda x, z: np.exp(-((x + .5) / 13) ** 2 - ((z - 7) / 9) ** 2)[..., None] * srgb("#3b2c5e") * .4 + srgb("#07070c") * .4, 40, 40)
    floor(.075, (.02, .02, .026), 26)
    im = picture("film", film())
    def build(t):
        p, tex, uv, face, rim, add, see, mix = nodes(t, "BsdfPrincipled", "TexImage", "UVMap", "LayerWeight", "Emission", "AddShader", "BsdfTransparent", "MixShader")
        tex.image, tex.interpolation, tex.extension = im, "Cubic", "EXTEND"
        link(t, (uv.outputs[0], tex.inputs["Vector"]), (tex.outputs["Color"], p.inputs["Base Color"]), (tex.outputs["Color"], rim.inputs["Color"]))
        p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = .55, .3
        p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value, p.inputs["Coat IOR"].default_value = 1, .015, 1.6
        link(t, (math_node(t, "MULTIPLY", math_node(t, "POWER", face.outputs["Facing"], 5), 1.1), rim.inputs["Strength"]))
        # the film is half see-through in the middle, so the far side shows through it, and closes towards the rim
        body = math_node(t, "ADD", math_node(t, "MULTIPLY", math_node(t, "POWER", face.outputs["Facing"], 1.6), .6), .5, True)
        link(t, (p.outputs[0], add.inputs[0]), (rim.outputs[0], add.inputs[1]), (body, mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (add.outputs[0], mix.inputs[2]))
        return mix.outputs[0]
    bubble = ball("bubble", (0, 5, 4.27), 4.19, material("film", build), seg=384)
    for i in (0, 1):                                        # a tall window in six panes, seen curved on the bubble
        for j in (0, 1, 2):
            light((-11 + i * 2.4, -7 - i * 2.1, 4.6 + j * 3.7), (0, 5, 4.7), 2.7, 3.2, "#fff4e4", 360)
    light((13, -2, 7), (0, 5, 4), 2, 10, "#8fa8ff", 1000)
    low = light((2, -11, 1.5), (0, 5, 3), 10, 2, "#ffc0b8", 1500)   # fills the underside; it lights the bubble only, not the floor
    low.visible_glossy = False
    low.light_linking.receiver_collection = only = bpy.data.collections.new("only the bubble")
    only.objects.link(bubble)
    return dict(samples=128, blur=.03, exposure=.25)

# ---- 2019: a glass cube at night ----
def city(x, z, seed):
    """a street at night, far out of focus: dark buildings and big soft lights"""
    rng = np.random.default_rng(seed)
    out = np.exp(-np.clip(z, 0, None) / 13)[..., None] * srgb("#27305c") * .2 + srgb("#070a16") * .5
    for _ in range(34):                                     # buildings, soft at the edges
        at, w, h = rng.uniform(-46, 46), rng.uniform(1.6, 4.5), rng.uniform(8, 25)
        on = smooth((w - np.abs(x - at)) / .8 + .5) * smooth((h - z) / .8 + .5)
        out = out * (1 - on[..., None] * .8) + on[..., None] * srgb("#0f1526") * rng.uniform(.3, 1.2)
    step = x[0, 1] - x[0, 0]
    lights = ["#ffb765", "#ff8f4a", "#ffd9a0", "#7fb4ff", "#ff6a78", "#6fe0d0", "#c08cff"]
    for _ in range(330):                                    # each light is a soft disc, a little brighter at its rim
        at, up, r = rng.uniform(-44, 44), 1 + min(rng.exponential(4), 14), rng.uniform(.25, 1) ** 1.6 * 1.2
        i, j = np.searchsorted(x[0], [at - r * 1.3, at + r * 1.3]), np.searchsorted(z[:, 0], [up - r * 1.3, up + r * 1.3])
        cut = np.s_[j[0]:j[1], i[0]:i[1]]
        d = np.hypot(x[cut] - at, z[cut] - up) / r
        disc = smooth((1 - d) / (step / r + .14)) * (.62 + .5 * np.clip(d, 0, 1) ** 4)
        out[cut] += disc[..., None] * srgb(lights[rng.choice(7, p=[.3, .2, .16, .13, .08, .07, .06])]) * rng.uniform(.05, .5) * (1 if at > -15 else .3)
    return out

def y2019():
    rng = np.random.default_rng(19)
    backdrop(45, lambda x, z: city(x, z, 3), 50, 46, -4, 2600)
    backdrop(-60, lambda x, z: city(x, z, 8) * 1.6, 60, 46, -4, 1400)      # behind you: the glass reflects it
    paving("pavement", (.05, .05, .055), .32, 1.7, .015, .5, 44)
    s, high, a = 8.2, 7.45, math.radians(37)
    corner = np.array([.35, 2.5, 0])
    left, right = np.array([-math.cos(a), math.sin(a), 0]), np.array([math.sin(a), math.cos(a), 0])
    hues = [srgb(h) for h in ("#ff7a9c", "#ffab70", "#ffe08a", "#7fe6b8", "#66d2ee", "#7394ff", "#b483ff", "#ff86da")]
    V, F, C, base, m = [], [], [], 0, 7
    q, p = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m))
    walls = [(corner, left, -1), (corner, right, 1), (corner + left * s, right, 1), (corner + right * s, left, -1)]
    for start, way, turn in walls:
        out = np.cross(way, [0, 0, 1])
        for i in range(3):
            for j in range(3):
                k = 2.9 + turn * i * 1.05 + j * .75 + rng.uniform(-.45, .45)    # the rainbow runs round the corner and up
                lean = rng.uniform(-.012, .012, 2)          # no two panes sit quite the same, so the reflections break at the joints
                shift = (q - .5) * lean[0] * s / 3 + (p - .5) * lean[1] * high / 3
                V.append(start + ((i + q) * s / 3)[..., None] * way + ((j + p) * high / 3)[..., None] * [0, 0, 1] + shift[..., None] * out)
                h = (k + turn * q + p * .8) % 8; n = h.astype(int); f = (h - n)[..., None]
                H = np.array(hues + hues[:1]); C.append(H[n] * (1 - f) + H[n + 1] * f)
                F.append(grid(m, m) + base); base += m * m
    def build(t, color, alpha):                             # coloured film on thin glass: some light goes through, some stays in it
        see, gloss, soft, a1, a2, pale, face = nodes(t, "BsdfTransparent", "BsdfGlossy", "BsdfTranslucent", "MixShader", "MixShader", "MixRGB", "LayerWeight")
        pale.inputs[0].default_value, pale.inputs[1].default_value = .55, (1, 1, 1, 1); gloss.inputs["Roughness"].default_value = .015
        a1.inputs[0].default_value = .17
        f = math_node(t, "ADD", math_node(t, "MULTIPLY", math_node(t, "POWER", face.outputs["Facing"], 3), .8), .09, True)
        link(t, (color, pale.inputs[2]), (pale.outputs[0], see.inputs[0]), (color, soft.inputs[0]), (see.outputs[0], a1.inputs[1]), (soft.outputs[0], a1.inputs[2]),
             (f, a2.inputs[0]), (a1.outputs[0], a2.inputs[1]), (gloss.outputs[0], a2.inputs[2]))
        return a2.outputs[0]
    C = np.vstack([c.reshape(-1, 3) for c in C])
    mesh("panes", np.vstack([v.reshape(-1, 3) for v in V]), np.vstack(F), tinted("film glass", build), np.column_stack([C, np.ones(len(C))]))
    silver, bars = surface("silver", (.8, .82, .86), Metallic=1, Roughness=.32), []
    for start, way, _ in walls:
        for i in range(4):
            foot = start + way * s * i / 3
            bars.append(([foot, foot + [0, 0, high]], .055 if i in (0, 3) else .034, (1, 1, 1)))
            bars.append(([start + [0, 0, high * i / 3], start + way * s + [0, 0, high * i / 3]], .055 if i in (0, 3) else .034, (1, 1, 1)))
    tubes("bars", bars, silver, 12)
    # inside: warm round lamps at different heights over a pale floor
    mid = corner + (left + right) * s / 2
    P = lambda u, v, z: tuple(corner + left * s * u + right * s * v + np.array([0, 0, z]))
    mesh("inside", [P(.02, .02, .06), P(.02, .98, .06), P(.98, .98, .06), P(.98, .02, .06)], [(0, 1, 2, 3)], surface("inside", (.5, .45, .4), Roughness=.2))
    def bulb(t):                                            # a frosted globe: bright in the middle, deep orange at the edge
        e, face = nodes(t, "Emission", "LayerWeight")
        link(t, (ramp(t, face.outputs["Facing"], [(0, "#ffd9a0", 1.5), (.35, "#ffb060", 1), (.8, "#e0702a", .4), (1, "#8a3a14", .12)]), e.inputs[0]))
        return e.outputs[0]
    lamp = material("bulb", bulb)
    for u, v, z, r in ((.2, .75, 5.9, .30), (.86, .3, 4.6, .34), (.6, .2, 6.3, .26), (.75, .8, 2.9, .3), (.15, .3, 3.6, .28), (.3, .9, 1.6, .34), (.93, .7, 6.2, .24), (.5, .5, 4.2, .4)):
        ball("lamp", P(u, v, z), r, lamp, seg=64)
        tubes("cord", [([P(u, v, z), P(u, v, high)], .012, (1, 1, 1))], silver, 6)
    unseen(light((mid[0], mid[1], high - .2), tuple(mid), 6, 6, "#ffd2a4", 1100))
    unseen(light((mid[0], mid[1], 2.5), (corner[0], corner[1], 4), 5, 4, "#ffd8b0", 500))
    light((-9, -8, 9), (0, 4, 3), 2, 9, "#b4c4ff", 700)
    light((11, -5, 6), (2, 4, 4), 1.5, 9, "#ffe0f0", 600)
    light((0, -9, 15), (0, 5, 4), 14, 2, "#dfe6ff", 900)
    return dict(samples=112, blur=.07, exposure=0)

# ---- 2020: a ring in a park ----
def y2020():
    rng, C, R0, R1, high = np.random.default_rng(20), (0, 13, 0), 9.7, 12.0, 1.06
    dusk([(0, "#ffa050", 1), (.028, "#f07c48", .6), (.06, "#94587a", .34), (.11, "#46508c", .27), (.5, "#16244f", .24)], "#4a3550", .8, wide=.8)
    air = ("#8a5560", .11, 30, 130)
    # the land, flat round the ring, with low hills at the end
    x, y = np.meshgrid(np.linspace(-170, 170, 420), np.linspace(-18, 185, 260))
    z = smooth((y - 118) / 50) * (1.2 + 7 * cloud(x / 26 + 3, y / 40, 6, 5) ** 1.8) - .02
    def ground(t):
        p, geo, tex, big = nodes(t, "BsdfPrincipled", "NewGeometry", "TexNoise", "TexNoise")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, big.inputs["Scale"].default_value = 5, 8, .25
        link(t, (geo.outputs["Position"], tex.inputs["Vector"]), (geo.outputs["Position"], big.inputs["Vector"]))
        v = math_node(t, "ADD", math_node(t, "MULTIPLY", tex.outputs[0], .5), math_node(t, "MULTIPLY", big.outputs[0], .5))
        link(t, (ramp(t, v, [(.3, "#0d1c0f", 1), (.5, "#1c3018", 1), (.7, "#2c4422", 1)]), p.inputs["Base Color"]))
        p.inputs["Roughness"].default_value = .9
        return far_air(t, p.outputs[0], *air)
    mesh("land", np.column_stack([x.ravel(), y.ravel(), z.ravel()]), grid(*x.shape), material("land", ground))
    # the building: warm glass, four floors, and thin white canopies that stick out between them
    def rooms(t):
        co, sep, e, noise, grid_ = nodes(t, "TexCoord", "SeparateXYZ", "Emission", "TexWhiteNoise", "CombineXYZ")
        link(t, (co.outputs["Object"], sep.inputs[0]))
        turn = math_node(t, "MULTIPLY", math_node(t, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), 700 / (2 * math.pi))
        post = math_node(t, "GREATER_THAN", math_node(t, "FRACT", math_node(t, "ADD", turn, 1000)), .12)
        link(t, (math_node(t, "FLOOR", math_node(t, "DIVIDE", turn, 4)), grid_.inputs[0]), (math_node(t, "FLOOR", math_node(t, "DIVIDE", sep.outputs["Z"], high / 4)), grid_.inputs[1]), (grid_.outputs[0], noise.inputs[0]))
        link(t, (ramp(t, noise.outputs[0], [(0, "#ee8c3e", .5), (.4, "#ffa860", .66), (1, "#ffc88c", .85)]), e.inputs[0]))
        link(t, (math_node(t, "ADD", math_node(t, "MULTIPLY", post, .95), .1), e.inputs[1]))
        return e.outputs[0]
    warm, white, f = material("rooms", rooms), surface("white", (.74, .74, .74), Roughness=.35), high / 4
    turned("glass", [(R1, 0), (R1, high)], warm, C, 768); turned("glass", [(R0, high), (R0, 0)], warm, C, 768)
    for i in range(1, 5):
        out = .3 if i < 4 else .34
        for r, side in ((R1, 1), (R0, -1)):
            turned("canopy", [(r - side * .02, i * f - .028), (r + side * out, i * f - .012), (r + side * out, i * f + .012), (r - side * .02, i * f + .02)][::side], white, C, 768, .004)
    turned("roof", [(R1 + .34, high + .012), (R1 - .1, high + .07), (R0 + .1, high + .07), (R0 - .34, high + .012)], white, C, 768)
    # dark solar panels in rows on the roof, with a gap at each of the nine joints
    V = []
    for row in np.linspace(R0 + .3, R1 - .3, 10)[:-1]:
        deep, count = (R1 - R0 - .6) / 9 * .82, round(row * 26)
        for a in np.arange(count) * 2 * math.pi / count:
            if (a * 9 / (2 * math.pi)) % 1 > .03:
                b = a + 2 * math.pi / count * .88
                V += [(r * math.cos(k), r * math.sin(k), high + .085 + lift) for r, k, lift in ((row, a, 0), (row + deep, a, .012), (row + deep, b, .012), (row, b, 0))]
    mesh("solar", V, np.arange(len(V)).reshape(-1, 4), surface("solar", srgb("#141c33"), Roughness=.14, Metallic=.3, Coat_Weight=1)).location = C
    # a pond and pale paths
    path = surface("path", (.30, .27, .23), Roughness=.8)
    for r, w in ((R0 - .75, .1), (R1 + .8, .12), (4.6, .07), (15.6, .1)):
        turned("path", [(r + w, .012), (r - w, .012)], path, C, 512)
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False); r = 1 + .16 * np.sin(2 * a + 1) + .07 * np.sin(5 * a)
    pond = np.column_stack([2.5 * r * np.cos(a) + 1.2, 1.5 * r * np.sin(a) + 14.6, np.full(160, .02)])
    mesh("pond", np.vstack([pond, pond.mean(axis=0)]), np.column_stack([np.arange(160), (np.arange(160) + 1) % 160, np.full(160, 160)]), surface("pond", (.01, .015, .02), Roughness=.03))
    # trees everywhere but on the building, the paths and the pond
    n = 30000
    P = np.column_stack([rng.uniform(-60, 60, n), 88 * rng.random(n) ** 1.5 - 9, np.zeros(n)])
    P = P[np.abs(P[:, 0]) < (P[:, 1] + 24) * .68]
    d = np.hypot(P[:, 0], P[:, 1] - C[1]); size = rng.uniform(.13, .30, len(P))
    ok = (cloud(P[:, 0] / 3, P[:, 1] / 3, 7, 3) > np.where(P[:, 1] > 28, .3, .4)) & ((d < R0 - .5) | (d > R1 + .5)) & ~((np.abs(P[:, 0] - 1.2) < 3) & (np.abs(P[:, 1] - 14.6) < 1.9))
    for r in (R0 - .75, R1 + .8, 4.6, 15.6):
        ok &= np.abs(d - r) > .3
    P, size = P[ok], size[ok]
    green = np.array([srgb(h) for h in ("#3c5a2a", "#2c4a2a", "#56602a", "#6a5a2c")])[rng.choice(4, len(P), p=[.4, .35, .17, .08])] * rng.uniform(.6, 1.2, (len(P), 1))
    near = P[:, 1] < 12
    trees(P[near], size[near], green[near], 3, 5, air); trees(P[~near], size[~near], green[~near], 2, 6, air)
    # lamps along the paths and the lights of a city far away
    a = rng.random(260) * 2 * np.pi; r = rng.choice([R0 - .75, R1 + .8, 4.6, 15.6], 260)
    L = [np.column_stack([r * np.cos(a), r * np.sin(a) + C[1], np.full(260, .1)])]
    spot = np.column_stack([rng.normal(8, 42, 60), rng.uniform(70, 122, 60)])[rng.integers(0, 60, 1000)]   # in clusters, like streets
    L.append(np.column_stack([spot + rng.normal(size=(1000, 2)) * [3.5, 2], rng.uniform(.3, 1.2, 1000)]))
    L = np.vstack(L); tone = np.array([srgb(h) for h in ("#ffb060", "#ffd8a0", "#ff8a50", "#a8c4ff")])[rng.choice(4, len(L), p=[.5, .3, .12, .08])]
    discs("lamps", L, np.where(L[:, 1] > 60, rng.uniform(.03, .1, len(L)), .025), tone * rng.uniform(.4, 1.5, (len(L), 1)), glowing(2.6))
    sun((.1, -1, -.13), "#ff9550", 1.1, .1)
    sun((.25, .7, -1), "#a8c0e8", 1.5, 1.2)                 # what is left of the daylight, from the whole sky
    return dict(samples=112, blur=.03, exposure=.35, eye=6.2)

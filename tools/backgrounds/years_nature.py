"""Backgrounds for 2012 (rings on water), 2014 (Milky Way over mountains), 2015 (red silk) and 2016 (ink in water)."""
from stage import *

def noise(x, y, seed):
    """smooth noise about -1 to 1, without the square pattern of cloud()"""
    ang = (np.random.default_rng(seed).random(65536) * 2 * np.pi).astype(np.float32)
    cos, sin = np.cos(ang), np.sin(ang)
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    i, j = np.floor(x), np.floor(y)
    a, b = x - i, y - j
    i, j = i.astype(np.int32), j.astype(np.int32)
    u, v = (w * w * w * (w * (w * 6 - 15) + 10) for w in (a, b))
    def at(m, n):
        k = ((i + m) & 255) * 256 + ((j + n) & 255)
        return cos[k] * (a - m) + sin[k] * (b - n)
    low, high = at(0, 0), at(0, 1)
    low, high = low + (at(1, 0) - low) * u, high + (at(1, 1) - high) * u
    return 1.5 * (low + (high - low) * v)

def fbm(x, y, seed, octaves=5, fade=.5):
    """layers of noise, each finer and turned a little, about -1 to 1"""
    out, amp, total = 0, 1, 0
    for o in range(octaves):
        out, total = out + amp * noise(x, y, seed + o), total + amp
        x, y, amp = 1.6 * x + 1.2 * y + 5.3, 1.6 * y - 1.2 * x + 2.7, amp * fade
    return out / total

# ---- 2012: rings on deep blue water ----
def y2012():
    x, z = np.meshgrid(np.linspace(-13.4, 13.4, 1900), np.linspace(-4, 15, 1350))
    h = .05 * fbm(x / 5, z / 3.4, 4, 3) + .004 * fbm(x / .9, z / .65, 9, 3)
    h += .022 * np.clip(z - 7.4, 0, None) ** 2              # the far water leans away from the light, so the top stays dark
    wx, wz = x + .16 * fbm(x / 3.4, z / 3.4, 21, 2), z + .16 * fbm(x / 3.4, z / 3.4, 31, 2)
    # centre, height, distance between rings, how far they have come
    for a, b, high, gap, far in ((-.1, 3.2, .056, .68, 7.5), (-3.4, .5, .038, .58, 4.2), (3, 6.3, .038, .62, 5.0)):
        r = np.hypot(wx - a, (wz - b) / .74)                # flatter than a circle: seen at an angle
        turn = 2 * np.pi * r / gap * (1 + .035 * r)         # the outer rings run closer together
        crest = np.cos(turn) + .14 * np.cos(2 * turn)
        h += high * crest * np.exp(-r / far * 1.5) * smooth((far * 1.5 - r) / far) / np.sqrt(1 + r * .5) * (.6 + .4 * smooth(r / 1.6))
    def sky(x, z):                                          # a big soft light behind the camera; the water mirrors it
        n = fbm(x / 22, z / 22, 3, 3)
        top = np.exp(-((x - 7) / 30) ** 2 - ((z - 34 - 6 * n) / 15) ** 2)
        side = np.exp(-((x - 30) / 12) ** 2 - ((z - 5) / 24) ** 2)
        base = smooth((z + 34) / 80)
        return top[..., None] * srgb("#dcecff") * 1.5 + side[..., None] * srgb("#5a9ae6") * .5 + base[..., None] * srgb("#1f62b4") * .42 + srgb("#06182e") * .5
    backdrop(-42, sky, half=90, top=90, low=-60, n=900)
    mesh("water", np.column_stack([x.ravel(), 1 - h.ravel(), z.ravel()]), grid(*x.shape),
         surface("water", srgb("#5f9ddb"), Metallic=1, Roughness=.03))
    return dict(samples=96, blur=0, exposure=0)

# ---- 2014: the Milky Way over snowy mountains ----
def y2014():
    rng = np.random.default_rng(14)
    # the land: a sheet that widens with distance, so near and far have the same detail in the picture
    across, away = np.meshgrid(np.linspace(-13.5, 13.5, 2000), np.geomspace(31, 104, 900))
    x, y = across * away / 20, away - 20
    peaks = 0
    for a, b, high, wide in ((-9.5, 36, 12.5, 13), (5, 44, 11, 13), (17, 38, 10.5, 12), (-27, 46, 13, 15), (30, 52, 16, 16),
                             (-3, 62, 14, 16), (-44, 64, 18, 18), (14, 70, 17, 18), (46, 66, 18, 18), (-20, 74, 18, 20)):
        peaks = np.maximum(peaks, high * np.exp(-np.hypot(x - a, (y - b) * .9) / wide * 1.5))
    px, py = x / 13 + .3 * fbm(x / 7, y / 7, 60, 3), y / 13 + .3 * fbm(x / 7, y / 7, 70, 3)
    rough, amp, weight = 0, 1, 1
    for o in range(10):                                     # sharp ridges, with finer ridges on top of them and smooth valleys
        n = noise(px, py, 40 + o)
        ridge = (1.03 - np.sqrt(n * n + .0009 * 1.5 ** o)) ** 2 * weight
        rough, weight = rough + ridge * amp, np.clip(ridge * 1.7, 0, 1)
        px, py, amp = 1.6 * px + 1.2 * py + 3.1, 1.6 * py - 1.2 * px + 7.7, amp * .54
    rough = rough - 1
    shore = smooth((y - 13 - 2.2 * fbm(x / 6, y / 6, 90, 3)) / 16)
    z = shore * (peaks * (.68 + .24 * rough) + 1.2 * rough) + .5 * shore ** .5 - .12
    def snowy(t):
        new = lambda k: t.nodes.new("ShaderNode" + k)
        geo, tex, up, add, ramp, bump = new("NewGeometry"), new("TexNoise"), new("SeparateXYZ"), new("Math"), new("MapRange"), new("Bump")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.6, 10
        snow, rock, mix = new("BsdfPrincipled"), new("BsdfPrincipled"), new("MixShader")
        snow.inputs["Base Color"].default_value, snow.inputs["Roughness"].default_value = (.78, .83, .9, 1), .55
        rock.inputs["Base Color"].default_value, rock.inputs["Roughness"].default_value = (.035, .037, .045, 1), .8
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1, .5
        add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = .7       # snow stays where it is flat enough
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .95, 1.05
        haze, far, mist, air = new("Emission"), new("CameraData"), new("MapRange"), new("MixShader")
        haze.inputs["Color"].default_value, haze.inputs["Strength"].default_value = (*srgb("#4a5f9c"), 1), .16
        mist.inputs["From Min"].default_value, mist.inputs["From Max"].default_value, mist.inputs["To Max"].default_value = 40, 130, .75
        link(t, (geo.outputs["Position"], tex.inputs["Vector"]), (geo.outputs["Normal"], up.inputs[0]), (tex.outputs[0], add.inputs[0]),
             (up.outputs["Z"], add.inputs[2]), (add.outputs[0], ramp.inputs["Value"]), (tex.outputs[0], bump.inputs["Height"]),
             (bump.outputs[0], rock.inputs["Normal"]), (ramp.outputs[0], mix.inputs[0]), (rock.outputs[0], mix.inputs[1]), (snow.outputs[0], mix.inputs[2]),
             (far.outputs["View Distance"], mist.inputs["Value"]), (mist.outputs[0], air.inputs[0]), (mix.outputs[0], air.inputs[1]), (haze.outputs[0], air.inputs[2]))
        return air.outputs[0]
    mesh("land", np.column_stack([x.ravel(), y.ravel(), z.ravel()]), grid(*x.shape), material("snowy", snowy))
    # a dark forest along the shore
    low = np.flatnonzero((z > .06) & (z < 2.6) & (y < 44) & (fbm(x / 5, y / 5, 95, 4) > z * .16 - .1))
    low = low[rng.random(len(low)) < 16000 / len(low) * (away.ravel()[low] / 40)]
    foot, tall = np.column_stack([x.ravel()[low], y.ravel()[low], z.ravel()[low]]), rng.uniform(.22, .62, len(low))
    ang = np.linspace(0, 2 * np.pi, 7, endpoint=False)
    V, F = [], []
    for i in range(5):                                      # each tree is five skirts of branches
        wide = (.24 - .042 * i) * (1 + .3 * rng.uniform(-1, 1, (len(low), 7)))
        rim = np.dstack([wide * np.cos(ang), wide * np.sin(ang), np.full(wide.shape, .06 + .16 * i)])
        tip = np.array([0, 0, .36 + .16 * i])
        part = np.concatenate([rim, np.broadcast_to(tip, (len(low), 1, 3))], axis=1)
        F.append(np.column_stack([np.arange(7), (np.arange(7) + 1) % 7, np.full(7, 7)]) + i * 8)
        V.append(part)
    V = np.concatenate(V, axis=1) * tall[:, None, None] + foot[:, None]
    F = np.vstack(F)[None] + (np.arange(len(low)) * 40)[:, None, None]
    mesh("trees", V.reshape(-1, 3), F.reshape(-1, 3), surface("tree", (.012, .018, .02), Roughness=.8))
    # the sky, painted in the size it has on screen
    Y = 120
    k = (20 + Y) / 20
    def band(x, z):
        """how far along and across the galaxy a point is"""
        return (x + 1.7) * .43 + (z - 5) * .9, (x + 1.7) * .9 - (z - 5) * .43
    def paint(X, Z):
        x, z = X / k, 1.7 + (Z - 1.7) / k
        s, t = band(x, z)
        t = t + .35 * fbm(s / 3, t / 3, 5, 3)
        puff = fbm(s / 1.5, t / 1.1, 11, 7, .62)
        wide = 1.0 + .45 * np.exp(-((s - 1) / 3) ** 2)
        core = np.exp(-(t / wide) ** 2) * (.7 + .3 * np.exp(-((s - 1) / 4) ** 2))
        halo = np.exp(-(t / (wide * 2.3)) ** 2)
        lane = fbm(s / 1.7 + .8 * puff, t / 1.0 + .8 * puff, 23, 7, .62)
        dust = smooth((.5 - np.abs(t + .1 + .9 * lane)) / .55) * smooth(.8 + 1.3 * fbm(s / .9, t / .9, 33, 6, .65))
        dust = np.clip(dust + .7 * smooth((lane - .05) * 3.2) * core, 0, 1.2)[..., None]
        light_ = (core * np.clip(1 + 1.1 * puff, .1, 3))[..., None]
        grain = rng.gamma(.5, 2, x.shape)[..., None]        # the countless stars that are too small to see one by one
        c = light_ * (srgb("#ffd2ae") * .23 + srgb("#a99cff") * .12) * (.72 + .28 * grain) + (halo * (1 + .8 * puff))[..., None] * srgb("#5b6fd0") * .15
        c = c * np.exp(-dust * np.array([1.5, 2.1, 2.6]))
        low = np.exp(-np.clip(z - 1.7, 0, 30) / 2.6)[..., None]
        return c + srgb("#0d1838") * .5 + low * srgb("#3b5a9a") * .16
    backdrop(Y, paint, half=13.5 * k, top=1.7 + 14 * k, low=-20, n=2000)
    n = 9000
    a, b = rng.uniform(-13, 13, n), rng.uniform(1, 15, n)
    t = band(a, b)[1]
    keep = rng.random(n) < .35 + .65 * np.exp(-(t / 2) ** 2)
    a, b = a[keep], b[keep]
    size = .0058 + .004 * rng.pareto(2.6, len(a)).clip(0, 3)
    hue = np.array([srgb(c) for c in ("#ffffff", "#c8d8ff", "#a9c2ff", "#ffe2c0")])[rng.integers(0, 4, len(a))]
    bright = (.2 + 1.7 * rng.random(len(a)) ** 5)[:, None] * (size / .0075)[:, None] ** .7
    q = (19 + Y) / 20
    discs("stars", np.column_stack([a * q, np.full(len(a), Y - 1), 1.7 + (b - 1.7) * q]), size * q, hue * bright, glowing(1.1))
    def lake(t):                                            # still, with long faint ripples
        new = lambda k: t.nodes.new("ShaderNode" + k)
        p, geo, size, tex, bump = new("BsdfPrincipled"), new("NewGeometry"), new("Mapping"), new("TexNoise"), new("Bump")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.004, .006, .012, 1), .04
        size.inputs["Scale"].default_value = (.35, 1.1, 1)
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.2, 3
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .25, .018
        link(t, (geo.outputs["Position"], size.inputs[0]), (size.outputs[0], tex.inputs[0]), (tex.outputs[0], bump.inputs["Height"]), (bump.outputs[0], p.inputs["Normal"]))
        return p.outputs[0]
    mesh("lake", [(-140, -24, 0), (140, -24, 0), (140, 90, 0), (-140, 90, 0)], [(0, 1, 2, 3)], material("lake", lake))
    sun((-.88, .2, -.42), "#c4d5ff", 2.6, .01)             # the moon, low on the right
    return dict(samples=72, blur=0, exposure=.1)

# ---- 2015: a fan of red silk ----
def silk(t, color, alpha):
    """thin cloth: light comes through it, and it looks denser where it is seen from the side"""
    new = lambda k: t.nodes.new("ShaderNode" + k)
    geo, dot, side, thin, rim = new("NewGeometry"), new("VectorMath"), new("Math"), new("MapRange"), new("MapRange")
    through, face, body, clear, out = new("BsdfTranslucent"), new("BsdfPrincipled"), new("MixShader"), new("BsdfTransparent"), new("MixShader")
    dot.operation, side.operation = "DOT_PRODUCT", "ABSOLUTE"
    thin.inputs["From Min"].default_value, thin.inputs["From Max"].default_value = .15, 1
    thin.inputs["To Min"].default_value, rim.inputs["To Min"].default_value = 1, .1
    for k, v in dict(Roughness=.3, Sheen_Weight=.25, Sheen_Roughness=.3, Specular_IOR_Level=.9).items():
        face.inputs[k.replace("_", " ")].default_value = v
    face.inputs["Sheen Tint"].default_value = (1, .55, .55, 1)
    body.inputs[0].default_value = .5
    link(t, (geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]), (dot.outputs["Value"], side.inputs[0]), (side.outputs[0], thin.inputs["Value"]),
         (alpha, rim.inputs["Value"]), (rim.outputs[0], thin.inputs["To Max"]),
         (color, through.inputs["Color"]), (color, face.inputs["Base Color"]), (through.outputs[0], body.inputs[1]), (face.outputs[0], body.inputs[2]),
         (thin.outputs[0], out.inputs[0]), (clear.outputs[0], out.inputs[1]), (body.outputs[0], out.inputs[2]))
    return out.outputs[0]

def y2015():
    bpy.context.scene.cycles.transparent_max_bounces = 24
    cloth = tinted("silk", silk)
    deep, red, rose = srgb("#6a0424"), srgb("#b80f3c"), srgb("#f0788f")
    for layer, (y, size, start, end, folds) in enumerate(((2.3, 7.3, 7, 173, 11), (3.6, 8.3, 12, 168, 9))):
        u, r = np.meshgrid(np.linspace(0, 1, 2800), np.linspace(0, 1, 400))
        seed = 200 + 20 * layer
        turn = 2 * np.pi * (folds * u + 1.1 * noise(u * 5, r * .4, seed) + .16 * noise(u * 14, r * .9, seed + 1))
        reach = size * (1 + .2 * noise(u * 5.5, 0 * u, seed + 2) + .09 * noise(u * 21, 0 * u, seed + 3) + .03 * noise(u * 90, 0 * u, seed + 12))
        reach = reach * (.72 + .28 * np.sqrt(np.sin(np.pi * u))) * (.4 + .6 * smooth(np.minimum(u, 1 - u) * 9))     # shorter at both ends
        way = np.radians(start + (end - start) * u) + .75 * r ** 1.6 * noise(u * 2.2, r * 1.1, seed + 4) * np.sin(np.pi * u) - .08 * r * r * np.cos(np.pi * u)
        far = reach * r ** .9
        slide = far * (.042 * np.sin(2 * turn) + .012 * noise(u * 30, r * 2, seed + 5))     # folds lean over their neighbours
        depth = .72 * r ** 1.1 * np.sin(turn) + .3 * r * noise(u * 8, r * 3, seed + 6)
        pleat = np.sin(2 * np.pi * (210 * u + .8 * noise(u * 9, r * .8, seed + 7)))
        depth += .021 * r ** .7 * pleat + .3 * r ** 6 * noise(u * 42, r * 4, seed + 8)    # fine pleats, and a ruffled rim
        x = -.3 + (far * np.cos(way) - slide * np.sin(way)) * .84
        z = far * np.sin(way) + slide * np.cos(way)
        z = .12 + .5 * (z + np.sqrt(z * z + .04))         # never through the floor
        m = smooth(r * 1.5 - .1 + .25 * noise(u * 12, r * 2, seed + 9))[..., None]
        k = (smooth(r * 2.2 - 1.15 + .4 * noise(u * 9, r * 1.6, seed + 10)) * .7)[..., None]
        tint = (deep * (1 - m) + red * m) * (1 - k) + rose * k
        tint = tint * (.8 + .2 * pleat)[..., None] * (1 - .3 * layer)
        solid = 1 - .6 * smooth(r * 2.2 - 1.2 + .3 * noise(u * 26, r * 2, seed + 11)) - .3 * smooth(r * 12 - 11)    # thinner to the rim
        mesh("silk", np.column_stack([x.ravel(), (y - depth).ravel(), z.ravel()]), grid(*x.shape), cloth, np.dstack([tint, solid]).reshape(-1, 4))
    backdrop(14, lambda x, z: np.exp(-((x - .5) / 9) ** 2 - ((z - 6) / 8) ** 2)[..., None] * srgb("#5a0d24") * .5 + srgb("#0a0406") * .5)
    floor(.13)
    for at, to, w, h, c, power in (((1, 10, 3.5), (0, 2, 3), 8, 7, "#ffb4b4", 3800), ((8.5, .5, 7), (0, 2.5, 4), 1, 7, "#ffe0e2", 1300),
                                   ((-8, -1, 8), (-1, 2.5, 4), 1.5, 6, "#ff9ab4", 800), ((0, -12, 12), (0, 2, 4), 8, 3, "#ffe6ea", 420)):
        light(at, to, w, h, c, power).visible_glossy = False
    return dict(samples=88, blur=.02, exposure=.15)

# ---- 2016: ink let loose in black water ----
def swirls(n, size, fall, seed):
    """a flow that repeats every `size` units and never piles up: x, y and z speed on an n x n x n grid"""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n, 1 / n)
    k = np.stack(np.meshgrid(f, f, f, indexing="ij"))
    far = np.sqrt((k ** 2).sum(0)); far[0, 0, 0] = 1
    v = np.fft.fftn(rng.normal(size=(3, n, n, n)), axes=(1, 2, 3)) * far ** -fall * (far < n * .4)
    v -= k * (k * v).sum(0) / far ** 2
    v = np.fft.ifftn(v, axes=(1, 2, 3)).real
    return (v / v.std()).astype(np.float32), size

def look_up(field, x, y, z):
    """the value of a repeating field between its grid points"""
    v, size = field
    n = v.shape[-1]
    v = v.reshape(-1, n ** 3)
    a = [np.asarray(c, np.float32) * (n / size) for c in (x, y, z)]
    i = [np.floor(c) for c in a]
    w = [c - f for c, f in zip(a, i)]
    lo = [f.astype(np.int32) % n for f in i]
    hi = [(f + 1) % n for f in lo]
    out = 0
    for p in (0, 1):
        for q in (0, 1):
            for r in (0, 1):
                at = ((hi if p else lo)[0] * n + (hi if q else lo)[1]) * n + (hi if r else lo)[2]
                out = out + v[:, at] * ((w[0] if p else 1 - w[0]) * (w[1] if q else 1 - w[1]) * (w[2] if r else 1 - w[2]))
    return out

def blur3(a, r):
    for axis in range(3):
        for _ in range(2):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in range(3)], mode="edge"), axis=axis, dtype=np.float64)
            m = a.shape[axis]
            a = ((np.take(c, np.arange(2 * r + 1, m + 2 * r + 1), axis) - np.take(c, np.arange(m), axis)) / (2 * r + 1)).astype(np.float32)
    return a

def y2016():
    import openvdb, pathlib, tempfile
    step, low, count = .036, np.array([-6.9, .8, .05]), np.array([358, 100, 236])
    space = lambda every: np.stack(np.meshgrid(*(np.arange(0, c, every, dtype=np.float32) * step + l for c, l in zip(count, low)), indexing="ij"))
    x, y, z = space(1)
    # follow the water back to where each bit of ink came from
    flow, fine = swirls(64, 9, 2.3, 7), swirls(64, 3.2, 1.9, 8)
    q = start = space(2)
    for i in range(9):
        q = q - .12 * look_up(flow, *q) - .028 * look_up(fine, *q)
    q = q - start
    for axis in (1, 2, 3):                                  # worked out on every second point, then filled in between
        after = np.concatenate([np.take(q, range(1, q.shape[axis]), axis), np.take(q, [-1], axis)], axis)
        q = np.stack([q, (q + after) / 2], axis + 1).reshape([n * (2 if k == axis else 1) for k, n in enumerate(q.shape)])
    q = q + np.stack([x, y, z])
    # where the ink was let in: x, z, y, size, and 0 for red to 1 for blue
    drops = [(-4.3, 4.4, 2.6, .95, 1), (-4.9, 2.7, 2.3, .7, .9), (-3.9, 1.8, 2.8, .75, .75), (-3.2, 5.7, 2.7, 1.0, .25), (-1.5, 6.3, 2.5, 1.15, 0),
             (.3, 6.9, 2.9, .9, .1), (-1.7, 4.2, 3, 1.3, .1), (.7, 4.7, 2.9, 1.3, 0), (2.4, 6.0, 2.5, 1.1, 0), (3.7, 4.7, 2.7, .95, .15),
             (3.5, 2.9, 2.5, .8, .7), (3.3, 1.7, 2.7, .75, 1), (1.2, 2.5, 3, 1.1, .1), (-1.0, 1.9, 2.8, 1.0, .5), (-2.6, 3.0, 2.6, .85, .6)]
    puff = np.abs(look_up((fine[0][0], 4.1), *q)[0]) * .30 + np.abs(look_up((fine[0][1], 1.9), *q)[0]) * .13
    near, blue, total = np.full(x.shape, 9, np.float32), 0, 0
    for a, c, b, r, hue in drops:
        d = np.sqrt((q[0] - a) ** 2 + (q[1] - b) ** 2 + (q[2] - c) ** 2) - r
        near = np.minimum(near, d)
        w = np.exp(-4 * d); blue, total = blue + w * hue, total + w
    blue = smooth((blue / total - .5) * 1.8 + .5)[..., None]
    ink = smooth((puff - .12 - near) * 2.4) ** 1.7 + .05 * smooth((1.6 * puff - .05 - near) * 1.6)   # clouds, and thin veils round them
    edge = smooth(np.minimum(np.minimum(x - low[0], low[0] + count[0] * step - x) * 2, np.minimum(y - low[1], low[1] + count[1] * step - y) * 3))
    ink = (ink * edge * smooth((z - .1) * .9)).astype(np.float32)
    # light that reaches each point through the ink: from above, from the right, from the front, and soft light all round
    shade = lambda axis, back, k: np.exp(-k * step * np.flip(np.cumsum(np.flip(ink, axis), axis), axis)) if back else np.exp(-k * step * np.cumsum(ink, axis))
    top, right, front, soft = shade(2, 1, 8), shade(0, 1, 7), shade(1, 0, 9), np.exp(-3.4 * blur3(ink, 5))
    lit = (1.5 * top + 1.1 * right + .45 * front)[..., None] * np.array([1, .95, .97]) + soft[..., None] * .3
    color = srgb("#ff2458") * (1 - blue) + srgb("#2450ff") * blue
    color = color * (.05 + lit) + np.array([.5, .32, .5]) * lit ** 3 * .03
    path = str(pathlib.Path(tempfile.gettempdir()) / "ink-2016.vdb")
    grids = []
    for name, kind, a in (("density", openvdb.FloatGrid, ink), ("color", openvdb.Vec3SGrid, (color * ink[..., None]).astype(np.float32))):
        g = kind(); g.copyFromArray(a); g.name = name
        g.transform = openvdb.createLinearTransform([[step, 0, 0, 0], [0, step, 0, 0], [0, 0, step, 0], [*low, 1]])
        grids.append(g)
    openvdb.write(path, grids=grids)
    m = bpy.data.materials.new("ink"); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    thick, tint, strong, take, give, add, out = (t.nodes.new("ShaderNode" + k) for k in ("Attribute", "Attribute", "Math", "VolumeAbsorption", "Emission", "AddShader", "OutputMaterial"))
    thick.attribute_name, tint.attribute_name = "density", "color"
    strong.operation, strong.inputs[1].default_value = "MULTIPLY", 9
    take.inputs["Color"].default_value, give.inputs["Strength"].default_value = (0, 0, 0, 1), 9 * .5
    link(t, (thick.outputs["Fac"], strong.inputs[0]), (strong.outputs[0], take.inputs["Density"]), (tint.outputs["Color"], give.inputs["Color"]),
         (take.outputs[0], add.inputs[0]), (give.outputs[0], add.inputs[1]), (add.outputs[0], out.inputs["Volume"]))
    data = bpy.data.volumes.new("ink"); data.filepath = path
    data.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("ink", data))
    backdrop(9, lambda x, z: np.exp(-((x + .5) / 9) ** 2 - ((z - 6) / 8) ** 2)[..., None] * srgb("#141f48") * .6 + srgb("#05060a") * .5)
    floor(.13)
    return dict(samples=40, blur=0, exposure=0)

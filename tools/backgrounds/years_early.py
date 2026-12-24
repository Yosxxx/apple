"""Backgrounds for 2007 (Earth), 2008 (app tiles), 2009 (light trails) and 2011 (a spoken question as a wave)."""
import json, pathlib
from concurrent.futures import ThreadPoolExecutor
from stage import *

def bloom(strength=.4, size=.6, threshold=1):
    """a soft glow round bright things, as in a real lens"""
    t = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    pic, glare, out = (t.nodes.new(k) for k in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
    for k, v in dict(Type="Bloom", Quality="High", Threshold=threshold, Strength=strength, Size=size).items():
        glare.inputs[k].default_value = v
    link(t, (pic.outputs["Image"], glare.inputs["Image"]), (glare.outputs["Image"], out.inputs[0]))
    bpy.context.scene.compositing_node_group = t

def on_screen(x, z, y, eye=1.7):
    """the place at depth y that is seen at x, z"""
    k = (20 + y) / 20
    return x * k, y, eye + (z - eye) * k

def noise(x, y, seed, octaves):
    """cloud(), a strip at a time, which is much faster for big pictures"""
    with ThreadPoolExecutor(4) as pool:
        return np.vstack(list(pool.map(lambda k: cloud(x[k:k + 48], y[k:k + 48], seed, octaves), range(0, len(x), 48))))

# ---- 2007: the Earth ----
WEST = 86                                                   # the longitude that faces you, in degrees west

def blur(a, s):
    fy, fx = np.meshgrid(np.fft.fftfreq(a.shape[0]), np.fft.fftfreq(a.shape[1]), indexing="ij")
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2))).real

def continents(lon, lat):
    """1 on land, 0 at sea, with a soft step between them"""
    w = 1440
    x, y = np.meshgrid(np.linspace(-180, 180, w, endpoint=False), np.linspace(-90, 90, w // 2 + 1))
    on = np.zeros(x.shape, bool)
    for line in json.loads((pathlib.Path(__file__).parent / "land.json").read_text()):
        p = np.array(line, float).reshape(-1, 2)
        for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
            if ay != by:
                on ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    soft = blur(on.astype(float), 2.4)
    a, b = (lon + 180) % 360 / 360 * w, (lat + 90) * 4
    i, j = np.floor(a).astype(int), np.minimum(np.floor(b).astype(int), w // 2 - 1)
    u, v, i, i2 = a - i, b - j, i % w, (i + 1) % w
    return (soft[j, i] * (1 - u) + soft[j, i2] * u) * (1 - v) + (soft[j + 1, i] * (1 - u) + soft[j + 1, i2] * u) * v

def weather(u, v, lat):
    """how thick the clouds are: bands that follow the climate, stirred by storms"""
    for a, b, size, spin in ((-.60, .50, .17, 2.6), (.62, .55, .20, 2.8), (.52, .16, .09, 3.4), (-.50, -.66, .19, -2.6), (.42, -1.0, .2, -2.6), (-.62, .02, .12, 2), (.1, 1.02, .16, 2.2)):
        du, dv = u - a, v - b
        t = spin * np.exp(-np.hypot(du, dv) / size)
        u, v = a + du * np.cos(t) - dv * np.sin(t), b + du * np.sin(t) + dv * np.cos(t)
    p = u + .16 * (noise(u * 4, v * 4, 21, 5) - .5)
    q = v + .16 * (noise(u * 4 + 9, v * 4 + 5, 22, 5) - .5)
    big, fine = noise(p * 3.1 + 40, q * 5.2 + 40, 23, 7), noise(p * 19 + 40, q * 27 + 40, 24, 5)
    wet = .11 * np.exp(-((lat - 7) / 6) ** 2) + .08 * np.exp(-((np.abs(lat) - 54) / 13) ** 2) - .07 * np.exp(-((np.abs(lat) - 25) / 11) ** 2)
    body = np.clip((big + wet + .42 * (fine - .5) - .53) * 5.5, 0, 1)
    return body ** 1.4 * (.55 + .7 * fine) + np.clip((fine - .56) * 2, 0, 1) * np.clip((big + wet - .42) * 6, 0, 1) * .4

def y2007():
    x, lat = globe(3328)
    seen = np.abs(x[0]) < 1.75                              # only paint the side that faces you
    x, lat = x[:, seen], lat[:, seen]
    wrap = lambda rgba: np.pad(rgba, ((0, 0), (seen.argmax(), seen[::-1].argmax()), (0, 0)))
    away = np.arccos(np.clip(np.cos(lat) * np.cos(x), -1, 1)) + 1e-6
    u, v = away / np.sin(away + 1e-6) * np.cos(lat) * np.sin(x), away / np.sin(away + 1e-6) * np.sin(lat)   # even all over the side you see
    lon, lat = np.degrees(x) - WEST, np.degrees(lat)
    shake = lambda seed: (noise(u * 8 + 30, v * 8 + 30, seed, 6) - .5) * 15      # the outlines are rough, so break them into bays and capes
    soft = continents(lon + shake(8), lat + shake(9))
    rough, hills = noise(u * 9 + 30, v * 9 + 30, 5, 6), noise(u * 14 + 30, v * 14 + 30, 6, 6)
    spot = lambda a, b, w, h: np.exp(-((lon - a) / w) ** 2 - ((lat - b) / h) ** 2)
    edge = soft + (rough - .5) * 1.1 - 1.1 * spot(-87, 45, 2.2, 1.6) - 1.0 * spot(-81, 45, 1.8, 1) - .8 * spot(-115, 62, 2, 1.5) + .75 * spot(-81.3, 28, 1, 3) + .8 * spot(-71, 19, 2.4, .9) + .7 * spot(-66.5, 18.2, .9, .5)
    land = smooth((edge - .5) * 9 + .5)
    n = (noise(u * 5 + 30, v * 5 + 30, 7, 5) - .5) * 2
    dry = smooth(1.5 * spot(-110, 35, 13, 13) + 1.1 * spot(-102, 25, 6, 7) + 1.3 * spot(-70, -26, 5, 14) + 1.2 * spot(-69, -45, 6, 9) + .6 * spot(-42, -9, 6, 7) + 1.6 * spot(10, 23, 30, 9) + n * .55 - .12)
    cold, ice = smooth((lat - 50 + n * 9) / 14), smooth((lat - 66 + n * 10) / 6 + 1.6 * spot(-42, 72, 17, 12))
    mix = lambda a, b, k: a * (1 - k[..., None]) + b * k[..., None]
    green = mix(srgb("#2f4a20") + 0 * lon[..., None], srgb("#17351a"), smooth(1 - np.abs(lat + 3) / 20))
    ground = mix(green, srgb("#6d6a3a"), np.clip(hills * 1.6 - .55, 0, 1) * .7)
    ground = mix(ground, srgb("#9c8562"), dry)
    ground = mix(mix(ground, srgb("#4a4c39"), cold), srgb("#eef3f7"), ice) * (.62 + .76 * hills)[..., None]
    sea = mix(srgb("#04163a") + 0 * lon[..., None], srgb("#0d4d74"), smooth((edge - .12) * 2.4) * .8) * (.85 + .3 * rough)[..., None]
    colour = picture("ground", wrap(np.dstack([mix(sea, ground, land), land * (.35 + .65 * hills)])))
    thick = np.clip(weather(u, v, lat) * (1 - .75 * spot(-104, 34, 17, 14) - .5 * spot(-60, -14, 14, 15)), 0, 1)
    sky = picture("clouds", wrap(np.dstack([thick] * 3 + [np.ones_like(thick)])))

    def bumpy(t, height, strength, distance):
        b = t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, distance
        link(t, (height, b.inputs["Height"]))
        return b.outputs[0]
    def image(t, im):
        n = t.nodes.new("ShaderNodeTexImage"); n.image, n.interpolation = im, "Cubic"
        return n
    def planet(t):
        p, tex, r = t.nodes.new("ShaderNodeBsdfPrincipled"), image(t, colour), t.nodes.new("ShaderNodeMapRange")
        r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .3, .5, .95
        p.inputs["Specular IOR Level"].default_value = .3
        link(t, (tex.outputs["Color"], p.inputs["Base Color"]), (tex.outputs["Alpha"], r.inputs["Value"]), (r.outputs[0], p.inputs["Roughness"]),
             (bumpy(t, tex.outputs["Alpha"], .5, .035), p.inputs["Normal"]))
        return p.outputs[0]
    def cover(t):
        p, clear, m, tex = (t.nodes.new("ShaderNode" + k) for k in ("BsdfDiffuse", "BsdfTransparent", "MixShader", "TexImage"))
        tex.image, tex.interpolation = sky, "Cubic"
        p.inputs["Color"].default_value = (.9, .93, .97, 1)
        link(t, (tex.outputs["Color"], m.inputs[0]), (clear.outputs[0], m.inputs[1]), (p.outputs[0], m.inputs[2]), (bumpy(t, tex.outputs["Color"], .3, .03), p.inputs["Normal"]))
        return m.outputs[0]
    toward = np.array([.68, -.52, .56]); toward /= np.linalg.norm(toward)
    def air(t):                                             # brightest at the edge of the ground, gone a little further out, only on the day side
        g, look, day, ramp = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeValToRGB")
        look.operation = day.operation = "DOT_PRODUCT"; day.inputs[1].default_value = toward
        lit, front, e, clear, add = (t.nodes.new("ShaderNode" + k) for k in ("MapRange", "Math", "Emission", "BsdfTransparent", "AddShader"))
        lit.interpolation_type = "SMOOTHSTEP"
        lit.inputs["From Min"].default_value, lit.inputs["From Max"].default_value = -.22, .75
        front.operation = "MULTIPLY"
        stops = ((0, "#000000"), (.10, "#0a2a66"), (.20, "#4f9cf0"), (.25, "#7ab8ff"), (.33, "#2f69b8"), (.5, "#112c5a"), (1, "#040a16"))
        r = ramp.color_ramp
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for el, (at, c) in zip(r.elements, stops):
            el.position, el.color = at, (*srgb(c), 1)
        back = t.nodes.new("ShaderNodeMath"); back.operation = "SUBTRACT"; back.inputs[0].default_value = 1
        link(t, (g.outputs["Normal"], look.inputs[0]), (g.outputs["Incoming"], look.inputs[1]), (look.outputs["Value"], ramp.inputs[0]),
             (g.outputs["Normal"], day.inputs[0]), (day.outputs["Value"], lit.inputs["Value"]), (g.outputs["Backfacing"], back.inputs[1]),
             (lit.outputs[0], front.inputs[0]), (back.outputs[0], front.inputs[1]), (front.outputs[0], e.inputs["Strength"]),
             (ramp.outputs[0], e.inputs["Color"]), (e.outputs[0], add.inputs[0]), (clear.outputs[0], add.inputs[1]))
        return add.outputs[0]
    at, R, tilt = on_screen(.05, 3.95, 6), 4.4, .24
    ball("earth", at, R, material("earth", planet), tilt=tilt)
    ball("clouds", at, R * 1.007, material("clouds", cover), tilt=tilt)
    ball("air", at, R * 1.028, material("air", air), tilt=tilt).visible_shadow = False
    sun(-toward, "#fff6e8", 7.5)
    def space(x, z):
        k = cloud(x / 16 + 3, z / 16 + 3, 31, 6)
        return np.exp(-((x - 14 - z * .3) / 34) ** 2)[..., None] * srgb("#16345f") * (.10 + .28 * k ** 2)[..., None] + srgb("#05070c") * .5
    backdrop(70, space, half=62, top=60, low=-12)
    floor(.10, (0, 0, 0), far=69)
    rng = np.random.default_rng(3)
    k = 460
    X, _, Z = on_screen(rng.uniform(-12, 12, k), rng.uniform(1.2, 14, k), 45)
    s = .012 + .05 * rng.random(k) ** 7
    discs("stars", np.column_stack([X, np.full(k, 45), Z]), s, np.where(rng.random((k, 1)) < .3, srgb("#ffdcb8"), srgb("#c4d8ff")) * rng.uniform(.15, 1, (k, 1)), glowing(1.6))
    bloom(.25, .6)
    return dict(samples=112, blur=0, exposure=0)

# ---- 2008: a field of app tiles ----
def y2008():
    rng = np.random.default_rng(12)
    def paint(x, z):
        near = np.exp(-((x - 1) / 17) ** 2 - ((z - 7) / 10) ** 2)
        return near[..., None] * srgb("#4a6790") * .55 + srgb("#0a1018") * .4
    backdrop(40, paint, half=44, top=44, low=-8)
    floor(.13, far=39)
    light((2, -19, 11), (0, 2, 4), 15, 6, "#ffffff", 1700)       # the big soft window seen on the tiles that face up
    light((-4, -6, 14), (1, 2, 3), 7, 4, "#fff4e6", 900)
    light((11, -3, 6), (0, 3, 4), 1.2, 9, "#bcd4ff", 700)
    light((2, 26, 24), (0, 8, 3), 14, 5, "#8fb6ff", 3000)       # from behind, for bright edges
    shades = [srgb(h) for h in ("#eef0f3", "#eef0f3", "#1a6fe0", "#1a6fe0", "#5fb4f2", "#25a257", "#ee7f22", "#d93a48", "#7d5be0", "#0fa3b5", "#eab12a")]
    mats = [surface("tile", c, Roughness=.28, Coat_Weight=1, Coat_Roughness=.05) for c in shades]
    V, F = slab(1, 1, .46, .17, .1, 24, 10)
    X, Z, S = [], [], []
    def place(count, ys, sizes, box, room, tries=60):
        for _ in range(count):
            for _t in range(tries):
                x, z, y, s = rng.uniform(*box[:2]), rng.uniform(*box[2:]), rng.uniform(*ys), rng.uniform(*sizes)
                seen = s * 20 / (20 + y)
                if (x > -5.5 or rng.random() < .1) and all(np.hypot(a - x, b - z) > (seen + c) * room for a, b, c in zip(X, Z, S)):
                    X.append(x); Z.append(z); S.append(seen)
                    break
            else:
                continue
            ob = mesh("tile", V * s, F, mats[len(X) * 4 % len(mats)])
            ob.location = on_screen(x, z, y)
            ob.rotation_euler = (rng.uniform(-.38, .2), rng.uniform(-.28, .28), rng.uniform(-.55, .55))
    place(26, (.6, 2.6), (.5, .98), (-10.5, 11, 1.1, 8.2), 1.22)
    X, Z, S = [], [], []
    place(46, (9, 17), (.7, .95), (-11, 11, 1.4, 9.6), 1.15)
    X, Z, S = [], [], []
    place(80, (24, 36), (.8, 1.1), (-11, 11, 1.6, 11), 1.05)
    return dict(samples=112, blur=.2, exposure=.2)

# ---- 2009: speed ----
def y2009():
    rng = np.random.default_rng(9)
    away = np.array([0, 20, 4 - 1.7]); away /= np.linalg.norm(away)     # everything runs along this line, so it all meets at one point
    side, up = np.array([1, 0, 0.]), np.cross([1, 0, 0.], away)
    def paint(x, z):
        k = 80 / 20                                         # the backdrop is 80 away from the eye
        r = np.hypot((x / k), ((z - 1.7) / k + 1.7 - 4) * 1.15)
        return np.exp(-r / .3)[..., None] * srgb("#dcebff") * 2.2 + np.exp(-r / 1.1)[..., None] * srgb("#3f86e8") * .6 + np.exp(-r / 4)[..., None] * srgb("#12305e") * .35
    backdrop(60, paint, half=60, top=60, low=-10)
    colours = [srgb(h) for h in ("#ffffff", "#cfe3ff", "#7fb4ff", "#2f7bff", "#1b4fe0", "#ff9a3c")]
    lines = []
    for group in range(300):                                # bundles, like the lamps of one car after another, then single ones between them
        a, r = rng.uniform(0, 2 * np.pi), 1.1 + 9 * rng.random() ** 1.3
        hue, power = rng.choice(6, p=[.10, .18, .26, .24, .14, .08]), rng.uniform(.4, 1.2) * (1 - .75 * smooth(-np.cos(a) * r / 5)) * (1 - .5 * smooth(np.sin(a) * r / 5))   # calmer where the words are
        for _ in range(rng.integers(5, 20) if group < 48 else 1):
            p = np.array([r * np.cos(a), r * np.sin(a)]) + rng.normal(size=2) * .16 * (1 + r * .12)
            start, end = rng.uniform(5, 34), rng.uniform(55, 79)
            t = np.linspace(0, 1, 60)
            pts = np.array([0, -20, 1.7]) + p[0] * side + p[1] * up + (start + (end - start) * t[:, None] ** 1.5) * away
            fade = smooth(t * 2.2) * smooth((1 - t) * 1.6) * smooth((pts[:, 2] - .04) / 1.3)     # ends in a point, never in the floor
            on = fade > .001
            if on.sum() > 3:                                # thinner, not darker, where it fades
                lines.append((pts[on], (rng.uniform(.004, .02) * fade)[on], colours[hue] * power * 10 ** rng.uniform(-.9, .25)))
    tubes("trails", lines, glowing(2.8), 6)
    def wet(t):                                             # dark asphalt under a film of water: still in places, rippled in others
        n, big, small, r, b, g = (t.nodes.new("ShaderNode" + k) for k in ("BsdfPrincipled", "TexNoise", "TexNoise", "MapRange", "Bump", "NewGeometry"))
        big.inputs["Scale"].default_value, small.inputs["Scale"].default_value, small.inputs["Detail"].default_value = .35, 5, 6
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .4, .6
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .03, .1
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .05, .03
        n.inputs["Base Color"].default_value = (.008, .009, .012, 1)
        link(t, (g.outputs["Position"], big.inputs["Vector"]), (g.outputs["Position"], small.inputs["Vector"]), (big.outputs[0], r.inputs["Value"]),
             (r.outputs[0], n.inputs["Roughness"]), (small.outputs[0], b.inputs["Height"]), (b.outputs[0], n.inputs["Normal"]))
        return n.outputs[0]
    mesh("road", [(-90, -24, 0), (90, -24, 0), (90, 59, 0), (-90, 59, 0)], [(0, 1, 2, 3)], material("road", wet))
    bloom(.5, .7)
    return dict(samples=128, blur=.05, exposure=0)

# ---- 2011: a spoken question ----
def y2011():
    rng = np.random.default_rng(5)
    x = np.linspace(-13, 13, 1400)
    def paint(a, z):
        near = np.exp(-((a - .5) / 13) ** 2 - ((z - 6) / 8) ** 2)[..., None]
        return near * (srgb("#2b1a66") * (1 - smooth((a + 6) / 18))[..., None] + srgb("#5a1c58") * smooth((a + 6) / 18)[..., None]) * .55 + srgb("#06050c") * .5
    backdrop(26, paint, half=34, top=36)
    floor(.12, far=25)
    # syllables: where, how wide and how high
    words = ((-7.4, 1.5, .55), (-4.3, 1.25, 2.3), (-1.6, 1.3, 3.2), (.9, 1.0, 2.0), (3.4, 1.35, 2.8), (6.6, 1.4, 1.5), (9.5, 1.4, .7))
    loud = sum(h * np.exp(-((x - a) / w) ** 2) for a, w, h in words)
    def threads(count, depth, spread, high, radius, power, shift):
        out = []
        for s in np.linspace(-1, 1, count):
            phase = shift + s * .95
            wave = high * loud * np.sin(x * 1.33 + phase + .5 * np.sin(x * .43 + s)) * (.28 + .72 * np.cos(s * 1.25))
            z = 3.9 + np.where(wave > 0, 1.4, 1) * wave + .16 * np.sin(x * .7 + s * 3) * s
            y = depth + spread * s * (.55 + .45 * np.sin(x * .5 + 1)) + .4 * np.sin(x * .9 + s * 2)
            k = np.clip((x + 7) / 14 + .08 * s, 0, 1)[:, None]
            c = np.where(k < .5, srgb("#2467ff") * (1 - 2 * k) + srgb("#8a3cff") * 2 * k, srgb("#8a3cff") * (2 - 2 * k) + srgb("#ff4fa0") * (2 * k - 1))
            thin = smooth((x + 10) / 5) * smooth((13 - x) / 4)
            out.append((np.column_stack([x, y, z]), radius * rng.uniform(.6, 1.3) * thin, c * power * (.3 + .9 * rng.random() ** 2)))
        return out
    glow = glowing(6)
    tubes("voice", threads(42, 1.6, 1.9, 1, .0095, .8, .9), glow)
    tubes("echo", threads(16, 12, 3, 1.25, .02, .25, 2.4), glow)
    bloom(.55, .7)
    return dict(samples=128, blur=.07, exposure=0)

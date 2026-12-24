"""Backgrounds for 2010 (water), 2013 (gold) and 2025 (Liquid Glass)."""
from stage import *

# ---- 2010: water on a cold window ----
def y2010():
    rng = np.random.default_rng(41)
    def paint(x, z):
        n = cloud(x / 5, z / 5, 3, 3)
        glow = np.exp(-((x - .3) / 6.2) ** 2 - ((z - 6.2) / 3.6) ** 2)
        high = np.exp(-((x + 1) / 13) ** 2) * smooth((z - 5) / 9) * .55
        low = smooth((z + 2) / 7)
        v = (glow * (.55 + .7 * n) + high) * low
        return v[..., None] * srgb("#86aed6") * .72 + (glow ** 3)[..., None] * srgb("#e8f2ff") * .24 + srgb("#0a121c") * .5
    backdrop(7, paint)
    floor(.12)
    light((-7, -9, 11), (0, 0, 4), 5, 3, "#ffffff", 520)      # window light, seen as the bright spot on every drop
    light((9, -6, 5), (0, 0, 3), .8, 7, "#9cc4ff", 260)
    # where the drops are: big ones first, and small ones fill what is left. Runs leave a clean track
    runs = [(-3.35, 5.9, .24), (2.55, 6.6, .27), (-1.15, 8.6, .22), (3.55, 4.4, .2), (-5.4, 7.7, .22), (6.4, 7.2, .25), (-8.2, 6.3, .22)]
    X, Z, S = [np.zeros(0)] * 3
    for count, lo, hi in ((46, .30, .46), (150, .17, .30), (560, .08, .17), (2600, .03, .08), (8000, .010, .03)):
        for _ in range(count):
            for _try in range(14):
                x, z, s = rng.uniform(-11.8, 11.8), rng.uniform(.02, 14), lo + (hi - lo) * rng.random() ** 2
                if any(abs(x - a) < r * .95 + s and z > b for a, b, r in runs):
                    continue
                if not len(X) or (np.hypot(X - x, Z - z) > (S + s) * 1.03).all():
                    X, Z, S = np.append(X, x), np.append(Z, z), np.append(S, s)
                    break
    drops = [(x, z, s, 0) for x, z, s in zip(X, Z, S)] + [(a, b, r, 1) for a, b, r in runs]
    for a, b, r in runs:                                    # small beads left behind in each track
        z = b + r * 3
        while z < 14:
            drops.append((a + rng.normal() * r * .16, z, r * rng.uniform(.1, .3), 0)); z += r * rng.uniform(1, 3.4)
    V, F, base = [], [], 0
    for x, z, s, run in drops:
        seg, ring = (48, 14) if s > .08 else (24, 8) if s > .03 else (12, 5)
        t, p = np.linspace(0, 2 * np.pi, seg, endpoint=False), np.linspace(0, 1, ring)
        edge = 1 + .07 * np.sin(2 * t + rng.random() * 7) + .05 * np.sin(3 * t + rng.random() * 7) + .025 * np.sin(5 * t + rng.random() * 7)
        rad = np.sin(p * np.pi / 2)[1:, None]
        dx, dz = rad * edge * np.cos(t), rad * edge * np.sin(t)
        dz = np.where(dz < 0, dz * 1.04, dz * (2.1 if run else 1.02))          # heavier at the bottom, a tail on the runs
        if run:
            dx = dx * np.where(dz > 0, 1 - .3 * dz / 2.1, 1)
        depth = s * (.62 if s > .08 else .55) * np.cos(p * np.pi / 2)[1:, None] ** .8 * np.ones_like(dx) * (1 - .16 * np.clip(dz, -1, 1))
        V += [np.array([[x, -s * .62, z]]), np.column_stack([(x + s * dx).ravel(), -depth.ravel(), (z + s * dz).ravel()])]
        n = ring - 1
        k = np.arange(seg); k2 = (k + 1) % seg
        F.append(np.column_stack([np.full(seg, base), base + 1 + k, base + 1 + k2, np.full(seg, -1)]))
        for i in range(n - 1):
            a = base + 1 + i * seg
            F.append(np.column_stack([a + k, a + seg + k, a + seg + k2, a + k2]))
        base += 1 + n * seg
        V.append(np.array([[x, 0, z]])); last = base - seg   # flat back, against the window
        F.append(np.column_stack([np.full(seg, base), last + k2, last + k, np.full(seg, -1)]))
        base += 1
    F = np.vstack(F)
    tri = F[:, 3] < 0
    quads = F[~tri]
    F = np.vstack([F[tri][:, :3], quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    mesh("drops", np.vstack(V), F, surface("water", (1, 1, 1), Roughness=0, IOR=1.33, Transmission_Weight=1))
    return dict(samples=160, blur=.035, exposure=.1)

# ---- 2013: a fingerprint in gold ----
def ridges(n=640, size=9.2, period=.27, rounds=34):
    """Grow a fingerprint from noise: lines follow a direction field, so they split and end like real ones."""
    ax = np.linspace(-size / 2, size / 2, n)
    x, z = np.meshgrid(ax, ax)
    turn = lambda a, b: np.arctan2(z - b, x - a)
    way = .5 * (turn(-.12, .42) + turn(.16, -.5) - turn(-3.5, -3.7) - turn(3.7, -3.5)) + .22 * (cloud(x / 3, z / 3, 8, 2) - .5)
    f = np.fft.fftfreq(n, size / n)
    fx, fz = np.meshgrid(f, f)
    bins, keep = 24, []
    for b in range(bins):                                   # one filter for each direction
        a = math.pi * b / bins
        along, across = fx * math.cos(a) + fz * math.sin(a), -fx * math.sin(a) + fz * math.cos(a)
        keep.append(np.exp(-((np.abs(across) - 1 / period) ** 2 + along ** 2) / (2 * (.21 / period) ** 2)))
    at = (way % math.pi) / math.pi * bins
    lo, mix = np.floor(at).astype(int) % bins, at - np.floor(at)
    v = np.random.default_rng(12).normal(size=(n, n)) * .2
    for _ in range(rounds):
        F = np.fft.fft2(v)
        new = np.zeros_like(v)
        for b in range(bins):
            g = np.fft.ifft2(F * keep[b]).real
            new += g * ((lo == b) * (1 - mix) + ((lo + 1) % bins == b) * mix)
        v = np.tanh(new / (new.std() + 1e-9) * 1.5)
    v = np.fft.ifft2(np.fft.fft2(v) * np.exp(-(fx ** 2 + fz ** 2) * 2 * (math.pi * .03) ** 2)).real   # soften the forks
    return x, z, v

def y2013():
    n, size = 640, 9.2
    x, z, v = ridges(n, size)
    fine = 1500                                             # a finer grid, for smooth ridges
    k = np.linspace(0, n - 1, fine); i = np.minimum(k.astype(int), n - 2); f = k - i
    up = lambda a: (lambda r: r[:, i] * (1 - f) + r[:, i + 1] * f)(a[i] * (1 - f)[:, None] + a[i + 1] * f[:, None])
    x, z, v = up(x), up(z), up(v)
    wob = cloud(x / 1.1, z / 1.1, 5, 3) - .5
    edge = smooth((1 - np.hypot(x / (3.25 + wob * .7), (z - .1) / (4.15 + wob * .9))) * 4.5)
    h = np.sqrt(np.clip((v + .8) / 1.6, 0, 1)) * edge
    gold, dark = srgb("#ffd584"), srgb("#1b1410")
    m = smooth(h * 1.7)[..., None]
    tint = np.dstack([gold * m + dark * (1 - m), m])
    V = np.column_stack([x.ravel() * 1.1, (.37 - h * .24).ravel(), z.ravel() * 1.1 + 4.2])
    a = np.arange(fine * fine).reshape(fine, fine)
    F = np.column_stack([a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()])
    on = (V[F[:, 0], 2] > -.05) & (edge.ravel()[F].max(axis=1) > 0)   # only the print itself, the wall is behind it
    def build(t):
        p, c, r = t.nodes.new("ShaderNodeBsdfPrincipled"), t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeMapRange")
        c.layer_name = "tint"
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .55, .24
        t.links.new(c.outputs["Alpha"], r.inputs["Value"]); t.links.new(r.outputs[0], p.inputs["Roughness"])
        t.links.new(c.outputs["Color"], p.inputs["Base Color"]); p.inputs["Metallic"].default_value = 1
        return p.outputs[0]
    mesh("print", V, F[on], material("gold", build), tint.reshape(-1, 4))
    mesh("wall", [(-40, .36, -1), (40, .36, -1), (40, .36, 34), (-40, .36, 34)], [(0, 1, 2, 3)], surface("wall", srgb("#060403"), Roughness=.9, Specular_IOR_Level=.05))
    floor(.14)
    light((7.5, -3.2, 10.5), (0, 0, 4), 6, 1.6, "#ffdcae", 1500)   # low light across the ridges, so every one throws a shadow
    light((-7, -2.2, 6), (0, 0, 3.4), 1.4, 6, "#ffc07c", 420)
    light((1, -14, 9), (0, 0, 4), 9, 3, "#fff0da", 900)
    return dict(samples=128, blur=0, exposure=0)

# ---- 2025: Liquid Glass, buttons that bend the light ----
def pebble(x, y, z, a, r, t, tilt, mat, turn=0):
    """a rounded bar of glass: half length a, radius r, half thickness t. Steep at the rim, almost flat in the middle"""
    seg, ring = 192, 56
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    cx = np.where(np.cos(th) >= 0, a, -a)
    p = np.linspace(0, np.pi / 2, ring)
    side, face = np.cos(p) ** .5, np.sin(p) ** .5              # a rounded square: |side|^4 + |face|^4 = 1
    V = [np.column_stack([cx * min(1, q * 3) + r * q * np.cos(th), np.full(seg, -t * f), r * q * np.sin(th)]) for q, f in zip(side[::-1], face[::-1])]
    V += [np.column_stack([cx * min(1, q * 3) + r * q * np.cos(th), np.full(seg, t * f), r * q * np.sin(th)]) for q, f in zip(side[1:], face[1:])]
    k = np.arange(seg); k2 = (k + 1) % seg
    F = [np.column_stack([i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k]) for i in range(len(V) - 1)]
    ob = mesh("glass", np.vstack(V), np.vstack(F), mat)
    ob.location, ob.rotation_euler = (x, y, z), (0, -tilt, turn)
    return ob

def y2025():
    def paint(x, z):                                        # folds of coloured light, wide and soft
        n = cloud(x / 7 + 3, z / 7 + 7, 6, 2)
        w = x * .42 + z * .95 + (n - .5) * 7
        fold = lambda at, wide: np.exp(-((w - at) / wide) ** 2)[..., None]
        near = np.exp(-((x - .4) / 8) ** 2 - ((z - 4.2) / 5.5) ** 2)[..., None]
        c = fold(.6, 1.5) * srgb("#1c5fb4") + fold(2.9, 1.3) * srgb("#16857a") + fold(4.7, .8) * srgb("#a9e3c4") * .8 + fold(6.3, 1.0) * srgb("#fbe6b4") * .85 + fold(8.6, 1.5) * srgb("#3f8fd0") + fold(11.4, 1.6) * srgb("#176a62")
        return c * near * 1.15 + srgb("#04100f") * .35
    backdrop(6, paint)
    floor(.13)
    light((-5, -8, 12), (0, 0, 4), 7, 2, "#ffffff", 620)
    light((8, -5, 6), (0, 0, 4), .7, 8, "#d8fff0", 330)
    def build(t):                                           # red, green and blue bend by different amounts, as in real glass
        total = None
        for ior, c in ((1.435, (1, 0, 0, 1)), (1.455, (0, 1, 0, 1)), (1.478, (0, 0, 1, 1))):
            g = t.nodes.new("ShaderNodeBsdfGlass")
            g.inputs["Color"].default_value, g.inputs["IOR"].default_value, g.inputs["Roughness"].default_value = c, ior, 0
            if total:
                add = t.nodes.new("ShaderNodeAddShader")
                t.links.new(total, add.inputs[0]); t.links.new(g.outputs[0], add.inputs[1]); total = add.outputs[0]
            else:
                total = g.outputs[0]
        return total
    clear = material("clear", build)
    # glass controls, as big as the stage: a switch, two round buttons and a bar of tabs
    white, green = tuple(srgb("#ffffff")), tuple(srgb("#35c46a"))
    ink = glowing(1.1)
    def mark(x, y, z, a, b, r, color=white, tilt=0):         # a flat plain sign on the glass
        V, F = slab(a, b, r, .03, .02)
        c, s = math.cos(tilt), math.sin(tilt)
        V = np.column_stack([V[:, 0] * c - V[:, 2] * s + x, V[:, 1] + y, V[:, 0] * s + V[:, 2] * c + z])
        mesh("mark", V, F, ink, np.tile([*color, 1], (len(V), 1)))
    def ring(x, y, z, r, w):
        t = np.linspace(0, 2 * np.pi, 80)
        tubes("mark", [(np.column_stack([x + r * np.cos(t), 0 * t + y, z + r * np.sin(t)]), w, white)], ink)
    pebble(-3.3, .5, 5.25, .78, .74, .34, 0, clear)          # the switch, turned on
    mark(-3.3, 1.0, 5.25, 1.34, .58, .58, green)
    pebble(-2.74, -.35, 5.25, .22, .56, .3, 0, clear)
    mark(-2.74, .02, 5.25, .62, .42, .42)
    pebble(-3.06, .4, 3.35, 0, .8, .36, 0, clear)             # plus
    mark(-3.06, -.02, 3.35, .32, .045, .045); mark(-3.06, -.02, 3.35, .045, .32, .045)
    pebble(3.05, .6, 6.35, 0, .86, .38, 0, clear)             # search
    ring(2.98, .15, 6.43, .24, .042); mark(3.26, .15, 6.15, .15, .045, .045, tilt=-math.pi / 4)
    pebble(-.35, .9, 1.5, 3.25, .86, .38, 0, clear)           # tabs
    pebble(-3.0, .2, 1.5, .28, .58, .22, 0, clear)
    for i in range(2):
        for j in range(2):
            mark(-3.0 + (i - .5) * .3, -.1, 1.5 + (j - .5) * .3, .11, .11, .035)
    pebble(1.7, 3.6, 3.9, 0, 2.6, .8, 0, clear, -.15)         # one great lens behind it all
    return dict(samples=224, blur=.05, exposure=0)

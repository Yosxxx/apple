"""Wireless earbuds and their charging case (a generic study model).

The bud, the case and the lid are distance functions: a formula says how far a point is from the surface. Shapes melt into
each other with a soft minimum, openings are taken out the same way, and every edge gets its own small radius. skin() lays
a net over the surface, pulls each point exactly onto it and takes the shading from the formula itself, so there are no lumps.
A shape is kept as (points, faces, normals or None) until put() makes a part of it, so one bud can be mirrored into two.
"""
from studio import *
import studio
import bmesh
from concurrent.futures import ThreadPoolExecutor

# ---- distance functions; p is an array of points (... x 3) ----
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6
smax = lambda a, b, k: -smin(-a, -b, k)

def ease(v):
    t = np.clip(v, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)

def egg(p, c, r):
    """an ellipsoid (or an ellipse, in two dimensions)"""
    a = b = 0
    for k in range(p.shape[-1]):
        q = ((p[..., k] - c[k]) / r[k]) ** 2
        a, b = a + q, b + q / r[k] ** 2
    a = np.sqrt(a)
    return a * (a - 1) / np.maximum(np.sqrt(b), 1e-6)

class Oval:
    def __init__(s, a, b): s.a, s.b = s.reach = a, b
    def __call__(s, u, v): return egg(np.stack([u, v], -1), (0, 0), (s.a, s.b))
    def rim(s, n):
        q = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.column_stack([s.a * np.cos(q), s.b * np.sin(q)])

class Pill:
    """an upright slot, r wide to each side, with straight sides of 2 x h"""
    def __init__(s, r, h): s.r, s.h, s.reach = r, h, (r, h + r)
    def __call__(s, u, v): return np.hypot(u, np.maximum(np.abs(v) - s.h, 0)) - s.r
    def rim(s, n):
        q = np.linspace(0, np.pi, n // 2)
        a = np.column_stack([s.r * np.cos(q), s.h + s.r * np.sin(q)])
        return np.vstack([a, -a])

class Lying(Pill):
    def __init__(s, r, h): s.r, s.h, s.reach = r, h, (h + r, r)
    def __call__(s, u, v): return super().__call__(v, u)
    def rim(s, n): return super().rim(n)[:, ::-1] * [1, -1]

class Aim:
    """a place from where to look out through the surface: u right, v up, w outwards"""
    def __init__(s, at, *turns):
        s.at, M = np.array(at, float), Matrix.Identity(3)
        for angle, axis in turns:
            M = Matrix.Rotation(math.radians(angle), 3, axis) @ M
        s.R = np.array(M)
    def split(s, p):
        q = (p - s.at) @ s.R
        return q[..., 0], q[..., 1], q[..., 2]
    def out(s, u, v, w):
        return s.at + np.stack(np.broadcast_arrays(u, v, w), -1) @ s.R.T
    def onto(s, base, u, v, depth):
        """the points of the surface seen at u, v, sunk a little below it"""
        lo, hi = np.zeros(np.shape(u)), np.full(np.shape(u), 16.)
        for w in np.arange(16, -.01, -.5):                  # from outside, the first step that is inside
            inside = (base(s.out(u, v, np.full(np.shape(u), w))) + depth < 0) & (lo == 0)
            lo, hi = np.where(inside, w, lo), np.where(inside, w + .5, hi)
        for _ in range(24):
            m = (lo + hi) / 2
            inside = base(s.out(u, v, m)) + depth < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        return s.out(u, v, lo)

def opening(f, p, base, aim, shape, depth, edge=.3):
    """f with an opening of this shape, sunk this deep below the surface called base"""
    u, v, w = aim.split(p)
    a, b = shape.reach
    near = np.nonzero((np.abs(u) < a + 1.5) & (np.abs(v) < b + 1.5) & (w > 0))
    hole = smax(smax(shape(u[near], v[near]), -(base[near] + depth), .3), .5 - w[near], .1)
    f = f.copy(); f[near] = smax(f[near], -hole, edge)
    return f

# ---- nets over a distance function ----
def axis(*stops):
    """grid lines: from, step, to, step, to ... with a whole number of blocks of four"""
    out = [np.array([stops[0]])]
    for a, step, b in zip(stops[0::2], stops[1::2], stops[2::2]):
        out.append(np.linspace(a, b, 4 * max(1, math.ceil((b - a) / step / 4)) + 1)[1:])
    return np.concatenate(out)

crew = ThreadPoolExecutor(8)
def measure(f, p):
    """f at many points, a handful at a time, on several cores"""
    q = p.reshape(-1, 3)
    return np.concatenate(list(crew.map(f, np.array_split(q, max(1, len(q) // 30000))))).reshape(p.shape[:-1])

FOUR = np.array([(1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)])
def slope(f, p, e=1e-3):
    """the value and the direction in which it grows, from four points close by"""
    v = np.stack([measure(f, p + d * e) for d in FOUR], -1)
    return v.mean(-1), v @ FOUR / (4 * e)

def pull(f, p, times=6, limit=.15):
    """move points onto the surface; those that are there stay"""
    p, i = p.copy(), np.arange(len(p))
    for _ in range(times):
        v, g = slope(f, p[i])
        step = -v[:, None] * g / np.maximum((g * g).sum(1), 1e-4)[:, None]
        far = np.linalg.norm(step, axis=1)
        p[i] += step * np.minimum(1, limit / np.maximum(far, 1e-9))[:, None]
        i = i[far > 2e-4]
        if not len(i):
            break
    return p

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1), 1e-12)[..., None]

def net(f, axes):
    """points and squares that wrap f < 0. A rough look first, then a close one only near the surface"""
    grid = lambda a: np.stack(np.meshgrid(*a, indexing="ij"), -1)
    rough = measure(f, grid([a[::4] for a in axes]))
    size = np.sqrt(sum(np.diff(a[::4]).reshape([-1 if i == k else 1 for i in range(3)]) ** 2 for k, a in enumerate(axes)))
    low = np.abs(rough); inside = rough < 0
    for k in range(3):
        low = np.minimum(np.take(low, range(low.shape[k] - 1), k), np.take(low, range(1, low.shape[k]), k))
        inside = np.take(inside, range(inside.shape[k] - 1), k)
    block = low < size
    big = lambda a, end: np.pad(a.repeat(4, 0).repeat(4, 1).repeat(4, 2), [(0, 1)] * 3, **end)
    near = big(block, dict(mode="constant"))
    for k in range(3):
        near[tuple(slice(1, None) if i == k else slice(None) for i in range(3))] |= near[tuple(slice(None, -1) if i == k else slice(None) for i in range(3))].copy()
    F = np.where(big(inside, dict(mode="edge")), -1., 1.)
    i = np.nonzero(near)
    F[i] = measure(f, np.stack([axes[k][i[k]] for k in range(3)], -1))
    S = F < 0
    corner = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    part_of = lambda A, o: A[tuple(slice(o[k], A.shape[k] - 1 + o[k]) for k in range(3))]
    count = sum(part_of(S, o).astype(np.int8) for o in corner)
    cell = np.nonzero((count > 0) & (count < 8))
    ids = np.full(count.shape, -1, np.int64); ids[cell] = np.arange(len(cell[0]))
    value = {o: F[tuple(cell[k] + o[k] for k in range(3))] for o in corner}
    place = {o: np.stack([axes[k][cell[k] + o[k]] for k in range(3)], -1) for o in corner}
    total, hits = 0, 0
    for a in corner:
        for b in corner:
            if sum(b) == sum(a) + 1 and all(y >= x for x, y in zip(a, b)):
                fa, fb = value[a], value[b]
                cross = (fa < 0) != (fb < 0)
                t = np.where(cross, fa / np.where(cross, fa - fb, 1), 0)[:, None]
                total, hits = total + np.where(cross[:, None], place[a] * (1 - t) + place[b] * t, 0), hits + cross
    V = total / hits[:, None]
    Q = []
    for k in range(3):
        m, n = (k + 1) % 3, (k + 2) % 3
        cut_ = [slice(None)] * 3; cut_[m] = cut_[n] = slice(1, -1)
        first, second = cut_[:], cut_[:]
        first[k], second[k] = slice(None, -1), slice(1, None)
        a, b = S[tuple(first)], S[tuple(second)]
        at = np.nonzero(a != b)
        def side(dm, dn):
            i = list(at); i[m] = i[m] + 1 + dm; i[n] = i[n] + 1 + dn
            return ids[tuple(i)]
        q = np.stack([side(-1, -1), side(0, -1), side(0, 0), side(-1, 0)], 1)
        q[~a[at]] = q[~a[at]][:, ::-1]
        Q.append(q)
    return V, np.vstack(Q)

def even_out(f, V, Q, times=1):
    """slide the points along the surface to the middle of their neighbours"""
    a, b = np.concatenate([Q, np.roll(Q, 1, 1)]).ravel(), np.concatenate([np.roll(Q, 1, 1), Q]).ravel()
    for _ in range(times):
        n = np.bincount(a, minlength=len(V))
        mean = np.stack([np.bincount(a, V[b, k], len(V)) for k in range(3)], 1) / n[:, None]
        N, d = unit(slope(f, V)[1]), mean - V
        V = pull(f, V + .6 * (d - (d * N).sum(1)[:, None] * N), 3)
    return V

def skin(f, axes, web=4000, lines=()):
    """the surface f = 0 as a shape. lines: planes (point, direction) along which the net gets extra points, for hairline seams. web: triangles in the web file"""
    V, F = net(f, axes)
    V = even_out(f, pull(f, V), F)
    if studio.WEB or lines:
        ob = raw("tmp", V, F)
        if studio.WEB:
            m = ob.modifiers.new("fewer", "DECIMATE"); m.ratio = web / (2 * len(F)); m.use_collapse_triangulate = True
            apply(ob)
        else:
            bm = bmesh.new(); bm.from_mesh(ob.data)
            for at, way in lines:
                near = [v for v in bm.verts if abs((v.co - Vector(at)).dot(Vector(way))) < .4]
                faces = {g for v in near for g in v.link_faces}
                edges = {e for g in faces for e in g.edges}
                bmesh.ops.bisect_plane(bm, geom=list({v for g in faces for v in g.verts}) + list(edges) + list(faces), dist=1e-4, plane_co=at, plane_no=way)
            bm.to_mesh(ob.data); bm.free()
        ob.data.calc_loop_triangles()
        V = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        F = np.empty(len(ob.data.loop_triangles) * 3, np.int32); ob.data.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3)
        bpy.data.objects.remove(ob)
        V = pull(f, V, 4)
    print(f"  {f.__name__}: {len(V):,} points, {len(F):,} faces, off by {np.abs(f(V)).max():.4f}")
    return V, F, unit(slope(f, V)[1])

# ---- shapes made directly ----
def raw(name, V, F, N=None):
    """a mesh object from arrays; F is one array of faces, or a list of arrays"""
    F = [f for f in (F if isinstance(F, list) else [F]) if len(f)]
    me = bpy.data.meshes.new(name)
    count = np.concatenate([np.full(len(f), f.shape[1]) for f in F])
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    me.loops.add(int(count.sum())); me.loops.foreach_set("vertex_index", np.concatenate([f.ravel() for f in F]).astype(np.int32))
    me.polygons.add(len(count)); me.polygons.foreach_set("loop_start", (np.cumsum(count) - count).astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(count), bool))
    me.update(calc_edges=True)
    if N is not None:
        me.normals_split_custom_set_from_vertices(N.tolist())
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

def spin(aim, loop, wide=1, high=1, segs=None, closed=True):
    """turn a line of (radius, height) points round the w of aim; closed: the line comes back to its start"""
    segs = segs or fine(160, 32)
    q, n = np.linspace(0, 2 * np.pi, segs, endpoint=False), len(loop)
    r, h = np.array(loop).T
    V = aim.out(np.outer(r, np.cos(q)) * wide, np.outer(r, np.sin(q)) * high, h[:, None]).reshape(-1, 3)
    i, k = (a.ravel() for a in np.meshgrid(np.arange(n if closed else n - 1), np.arange(segs), indexing="ij"))
    j, l = (i + 1) % n, (k + 1) % segs
    return V, np.stack([i * segs + k, i * segs + l, j * segs + l, j * segs + k], 1), None

def curve(points, n):
    """a smooth closed line near these points (a cubic B-spline), n steps per point"""
    P, t = np.array(points, float), np.linspace(0, 1, n, endpoint=False)[:, None]
    a, b, c, d = (np.roll(P, -k, 0)[:, None] for k in (-1, 0, 1, 2))
    return (((1 - t) ** 3 * a + (3 * t ** 3 - 6 * t ** 2 + 4) * b + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) * c + t ** 3 * d) / 6).reshape(-1, 2)

def rims(aim, shape, steps, closed=False):
    """a skin over smaller and smaller outlines of a slot: (how much smaller, how far out)"""
    n = fine(96, 20)
    V = [np.column_stack([r_, np.full(n, w)]) for r_, w in ((type(shape)(shape.r - d, shape.h).rim(n), w) for d, w in steps)]
    i, k = (a.ravel() for a in np.meshgrid(np.arange(len(steps) if closed else len(steps) - 1), np.arange(n), indexing="ij"))
    j, l = (i + 1) % len(steps), (k + 1) % n
    return aim.out(*np.vstack(V).T), np.stack([i * n + k, i * n + l, j * n + l, j * n + k], 1), None

def inlay(aim, base, shape, depth, gap=0, roll=0):
    """a lid in the shape of an opening, following the surface. roll: how far its edge curves down"""
    rim = shape.rim(fine(120, 28))
    size = np.abs(rim).max()
    s = np.concatenate([np.linspace(.08, 1 - max(roll, .02) / size, fine(12, 3)), 1 - roll / size * (1 - np.sin(np.linspace(0, np.pi / 2, fine(8, 3))[1:]))]) if roll else np.linspace(.08, 1, fine(12, 4))
    drop = np.where(s > 1 - roll / size, roll * (1 - np.sqrt(np.clip(1 - ((s - 1) * size / roll + 1) ** 2, 0, 1))), 0) if roll else s * 0
    rim = rim * (1 - gap / np.linalg.norm(rim, axis=1))[:, None]
    n = len(rim)
    uv = np.vstack([[[0, 0]], (rim[None] * s[:, None, None]).reshape(-1, 2)])
    V = aim.onto(base, uv[:, 0], uv[:, 1], depth + np.concatenate([[0], drop.repeat(n)]))
    i, k = (a.ravel() for a in np.meshgrid(np.arange(len(s) - 1), np.arange(n), indexing="ij"))
    l = (k + 1) % n
    fan = np.stack([np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n], 1)
    F = np.stack([1 + i * n + k, 1 + (i + 1) * n + k, 1 + (i + 1) * n + l, 1 + i * n + l], 1)
    return V, [fan, F], None

def weave(aim, base, shape, depth, pitch=.23, r=.048, over=.1):
    """a cloth of fine wire laid across an opening, following the surface"""
    a, b = np.abs(shape.rim(200)).max(0) + over
    Vs, Fs, count = [], [], 0
    for flip, across, along in ((0, a, b), (1, b, a)):
        for i in range(-math.ceil(across / pitch), math.ceil(across / pitch) + 1):
            c = (i + .5) * pitch
            t = np.arange(-along, along, pitch / 4)
            u, v = (t, np.full(len(t), c)) if flip else (np.full(len(t), c), t)
            keep = shape(u, v) < over
            if keep.sum() < 4:
                continue
            t, u, v = t[keep], u[keep], v[keep]
            P = aim.onto(base, u, v, depth)
            N = unit(slope(base, P)[1]); T = unit(np.gradient(P, axis=0)); B = np.cross(N, T)
            P = P + N * (r * np.sin(np.pi * t / pitch) * (-1) ** (i + flip))[:, None]
            q = np.linspace(0, 2 * np.pi, 6, endpoint=False)
            V = (P[:, None] + r * (np.cos(q)[None, :, None] * N[:, None] + np.sin(q)[None, :, None] * B[:, None])).reshape(-1, 3)
            m, k = (x.ravel() for x in np.meshgrid(np.arange(len(t) - 1), np.arange(6), indexing="ij"))
            l = (k + 1) % 6
            Vs.append(V); Fs.append(count + np.stack([m * 6 + k, m * 6 + l, m * 6 + 6 + l, m * 6 + 6 + k], 1)); count += len(V)
    return np.vstack(Vs), np.vstack(Fs), None

def moved(shape, by=(0, 0, 0), flip=False):
    """a shape somewhere else, or mirrored left to right first"""
    V, F, N = shape
    F = F if isinstance(F, list) else [F]
    if flip:
        V, N, F = V * [-1, 1, 1], None if N is None else N * [-1, 1, 1], [f[:, ::-1] for f in F]
    return V + np.array(by), F, N

# ---- the bud: the right one, with its stem's foot near (-3.3, -3.7, 0) ----
HEAD = np.array([.2, .2, 22.9])
TIP = Aim(HEAD, (81.37, "Y"), (51.16, "Z"))                 # out of the ear side, along the sound tube
EAR = TIP.R[:, 2]
VENT = Aim(HEAD, (90, "X"), (14, "Y"), (-9, "X"), (-16, "Z")), Oval(1.5, 3.25), .62
SLOT = Aim((-2.95, -3.8, 7.2), (90, "X"), (2.6, "Y"), (-2, "Z")), Pill(.55, 2.0), .55
EYE = Aim(HEAD + [0, 0, -.6], (90, "X"), (-101, "Z")), Oval(1.15, 1.9), .4          # the sensor that feels the ear, on the inner side
SQUEEZE = Aim((-2.95, -3.8, 7.6), (90, "X"), (2.6, "Y"), (-2, "Z")), Pill(1.25, 3.5)
FOOT = Aim((-3.27, -3.71, 3.5), (180, "X")), Oval(1.75, 1.35), .4
SEAM_AT = HEAD + EAR * 1.1
CUT = 1.55                                                  # where the shell stops and the metal ring begins

def stem(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    t = z / 20
    a, b = 3.2 + .25 * t, 2.75 + .25 * t
    q = (np.abs((x + 3.3 - .9 * t) / a) ** 2.3 + np.abs((y + 3.7 + .25 * t) / b) ** 2.3) ** (1 / 2.3)
    d, r = (q - 1) * b + 1.5, np.maximum(1.5 - z, (z - 19.5) * .6 + 1.5)
    return np.hypot(np.maximum(d, 0), np.maximum(r, 0)) + np.minimum(np.maximum(d, r), 0) - 1.5

def body(p):
    """head, sound tube and stem melted together, with the shallow dent you squeeze"""
    head = smin(egg(p, HEAD, (7.7, 7.6, 8.1)), np.linalg.norm(p - HEAD - EAR * 5.9, axis=-1) - 4.8, 8)
    f = smin(head, stem(p), 8.5)
    aim, shape = SQUEEZE
    u, v, w = aim.split(p)
    return smax(f, -smax(shape(u, v), 2.46 + .025 * v - w, .35), .45)  # a flat floor, so it is deepest along the middle

def shell(p):
    b = f = body(p)
    u, v, h = TIP.split(p)                                  # the collar that the ear tip clicks onto
    r = np.hypot(u / 1.03, v / .96)
    f = smin(f, smax(np.abs(r - 2.4) - .65, np.abs(h - 8) - 3.45, .6), 1.5)
    for aim, shape, depth in (VENT, SLOT, EYE):
        f = opening(f, p, b, aim, shape, depth)
    if not studio.WEB:                                      # the hairline where the front shell meets the back
        f = f + .2 * np.exp(-(((p - SEAM_AT) @ EAR) / .055) ** 2)
    return smax(f, CUT - p[..., 2], .2)

def ring(p):
    b, (aim, shape, depth) = body(p), FOOT
    return smax(smax(b, p[..., 2] - CUT + .09, .25), -smax(shape(*aim.split(p)[:2]), p[..., 2] - 1.2, .2), .25)

# silicone: a thin skirt folded back over a tube, open right through. (radius, height along the sound tube)
_TIP = [(2.05, 11.2), (2.0, 12.2), (2.0, 13.4), (2.0, 14.6), (2.05, 15.6), (2.2, 16.3), (2.55, 16.72), (3.05, 16.75), (3.7, 16.45),
        (4.5, 15.75), (5.25, 14.75), (5.8, 13.5), (6.15, 12.2), (6.35, 11), (6.47, 10), (6.52, 9.4), (6.42, 9.12), (6.25, 9.2), (6.12, 9.7),
        (6.0, 10.7), (5.8, 11.9), (5.45, 13), (4.9, 14), (4.2, 14.8), (3.55, 15.1), (3.12, 14.8), (2.95, 14), (2.9, 13), (2.9, 12), (2.92, 11.2), (2.8, 10.85), (2.5, 10.75), (2.2, 10.85)]

def ribbon(aim, base, rows, n=72):
    """a narrow band round a shape, for lines too fine for the web mesh. rows: (height along w, how far below the surface)"""
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    out = []
    for h, depth in rows:
        lo, hi = np.zeros(n), np.full(n, 40.)
        for _ in range(30):
            m = (lo + hi) / 2
            inside = base(aim.out(m * np.cos(q), m * np.sin(q), h)) + depth < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        out.append(aim.out(lo * np.cos(q), lo * np.sin(q), h))
    i, k = (a.ravel() for a in np.meshgrid(np.arange(len(rows) - 1), np.arange(n), indexing="ij"))
    l = (k + 1) % n
    return np.vstack(out), np.stack([i * n + k, i * n + l, i * n + n + l, i * n + n + k], 1), None

def bud():
    """every shape of the right bud: name -> (shape, material, where it is drawn)"""
    step = .13 if not studio.WEB else .2
    out = {}
    lines = [(tuple(SEAM_AT + EAR * d), tuple(EAR)) for d in (-.12, -.07, -.035, 0, .035, .07, .12)]
    out["shell"] = skin(shell, (axis(-9, step, 11), axis(-9.5, step, 11.5), axis(1, step, 32)), 11000, () if studio.WEB else lines), "shell", True
    out["contact"] = skin(ring, (axis(-7.4, .1, 1), axis(-7.4, .1, 0), axis(-.4, .08, 1.8)), 900), "contact", True
    out["foot_gap"] = spin(Aim((-3.27, -3.71, 0)), [(.01, 1.3), (2.55, 1.3), (2.55, 1.7), (.01, 1.7)], 1.12, .95, closed=False), "vent", True
    out["ear_tip"] = spin(TIP, curve(_TIP, fine(8, 1)), 1.03, .96), "ear_tip", True
    for name, (aim, shape, depth) in dict(vent=VENT, slot=SLOT, foot=FOOT).items():
        if studio.WEB:
            out[name] = inlay(aim, body, shape, depth * .55, -.1), "vent", True
        else:
            out[name] = inlay(aim, body, shape, depth - .06, -.1), "vent", True
            out[name + "_mesh"] = weave(aim, body, shape, depth - .22), "grille", True
    flat = lambda p: TIP.split(p)[2] - 15.3                 # a level surface across the mouth of the tip
    if studio.WEB:
        out["seam"] = ribbon(TIP, body, [(1.05, -.012), (1.15, -.012)]), "case_seam", True
    out["speaker"] = inlay(TIP, lambda p: TIP.split(p)[2] - 11, Oval(1.8, 1.68), 0), "vent", False
    out["tip_mesh"] = (inlay(TIP, flat, Oval(2.06, 1.96), 0) if studio.WEB else weave(TIP, flat, Oval(2, 1.9), .1)), "grille", True
    out["sensor"] = inlay(EYE[0], body, EYE[1], -.02, .05, .12), "sensor", True
    return out

# ---- the case; its own middle is at (33.6, 0, 22.6) ----
MID = np.array([33.6, 0, 22.6])
WIDE, HIGH, CORNER, DEEP = 10.1, 2.4, 20.2, 10.85
LINE = 7.53                                                 # height of the lid line above the middle
LAMP, HINGE, BUTTON, PORT = Aim(MID + [0, 0, 1.6], (90, "X")), Aim(MID + [0, 0, 4.9], (90, "X"), (180, "Z")), Aim(MID - [0, 0, 5], (90, "X"), (180, "Z")), Aim(MID + [0, .7, 0], (180, "X"))      # a little to the back, so it does not nick the outline
HINGE_SHAPE, BUTTON_SHAPE, PORT_SHAPE = Lying(2.1, 9.4), Oval(2.6, 2.6), Lying(1.42, 2.95)
HOLES = [Aim(MID + [8.3 + 1.45 * k, .7, 0], (180, "X")) for k in range(5)]

def pebble(p):
    x, y, z = (p[..., k] - MID[k] for k in range(3))
    thick = DEEP * (1 - .07 * ((x / 30.3) ** 2 + z * z / 511))
    side = lambda v, flat: (np.maximum(np.abs(v) - flat, 0) / CORNER) ** 2.5
    return (((np.abs(y) / thick) ** 2.2 + side(x, WIDE) + side(z, HIGH)) ** (1 / 2.3) - 1) * 10.5

def nests(p):
    """the hollows that hold the buds"""
    q = p - MID
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    head = egg(np.stack([x, y, z], -1), (14.5, 0, LINE + 2.5), (10, 6.9, 9))
    leg = np.maximum(np.hypot(x - 8.2, y) - 3.7, np.abs(z + 1) - 14)
    return smin(head, leg, 3)

def case_body(p):
    b = f = pebble(p)
    z = p[..., 2] - MID[2]
    if studio.WEB:                                          # a plain flat top: thinning the net would nick anything finer
        f = smax(f, z - LINE + .07, .4)
    else:
        f = smax(f, z - LINE + .07 + .4 * ease((-b - .28) / .3), .4)  # behind the rim it drops a little, for the grey ring
        f = smin(f, smax(b + 2.1, z - LINE - 1.5, 1), .5)   # the step that the lid closes over
    f = smax(f, -nests(p), .8)
    f = opening(f, p, b, HINGE, HINGE_SHAPE, .6)
    if not studio.WEB:
        f = opening(f, p, b, BUTTON, BUTTON_SHAPE, .3, .12)
    f = opening(f, p, b, PORT, PORT_SHAPE, 5, .4)
    for h in HOLES:
        f = opening(f, p, b, h, Oval(.48, .48), 2, .2)
    return f

def case_lid(p):
    b, z = pebble(p), p[..., 2] - MID[2]
    return smax(smax(b, LINE + .07 - z, .4), -(b + 1.6), .5)

def gasket(p):
    """the grey ring just inside the lid line, so that the line reads as a shadow"""
    b, z = pebble(p), p[..., 2] - MID[2]
    return np.maximum(np.maximum(b + .45, -b - .95), np.abs(z - LINE + .2) - .22)

def glow(m):
    """a small lamp under the white shell: the plastic itself shines softly in one spot"""
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    at, d, r = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange"))
    d.operation, r.interpolation_type = "DISTANCE", "SMOOTHERSTEP"
    d.inputs[1].default_value = (MID[0], -10.8, MID[2] + 1.6)
    for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (.25, .8, .9, 0)):
        r.inputs[k].default_value = v
    e, c = t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeMix")
    e.operation, e.inputs[1].default_value, c.data_type = "MULTIPLY", .28, "RGBA"
    c.inputs[6].default_value, c.inputs[7].default_value = p.inputs["Base Color"].default_value, (*srgb("#4fc27c"), 1)
    link(t, (at.outputs["Object"], d.inputs[0]), (d.outputs["Value"], r.inputs["Value"]), (r.outputs[0], e.inputs[0]), (e.outputs[0], p.inputs["Emission Strength"]),
         (r.outputs[0], c.inputs[0]), (c.outputs[2], p.inputs["Base Color"]))
    p.inputs["Emission Color"].default_value = (*srgb("#35d070"), 1)
    return m

def soft(name, hex_):
    """clearer silicone than the studio's: more light goes through the thin skirt"""
    return shader(name, hex_, 0, .38, {"Subsurface Weight": .9, "Subsurface Radius": (3.4, 3.1, 2.8), "Subsurface Scale": 1.0, "IOR": 1.41, "Sheen Weight": .06}, web=(0, .5))

# ---- everything together ----
def put(name, shape, mat, group, web=True, smooth=None):
    ob = raw(name, *shape)
    if shape[2] is None and smooth:
        shade(ob, smooth)
    return part(ob, mat, group, web)

def build(model):
    white = tone("shell", "#f4f4f2")
    mats = dict(shell=gloss_plastic("shell", white), ear_tip=soft("ear_tip", tone("ear_tip", "#d9d9d7")), contact=steel("contact", tone("contact", "#c7c7c4"), .13),
                vent=dark("vent", "#08080a"), grille=shader("grille", "#56565b", 1, .34, web=(.5, .5)), sensor=face_glass("sensor", "#09090b"),
                case_seam=plastic("case_seam", tone("case_seam", "#999997"), .7))
    group("bud_left", (-45.43, -3.71, 0)); group("bud_right", (-28.57, -3.71, 0))
    group("case"); group("lid", (33.6, 10, 30.13))
    for name, (shape, mat, web) in bud().items():
        put(name + "_r", moved(shape, (-25.3, 0, -.08)), mats[mat], "bud_right", web, 40)
        put(name + "_l", moved(shape, (-48.7, 0, -.08), True), mats[mat], "bud_left", web, 40)

    k = fine(1, 1.6)
    X = axis(2.6, .45 * k, 21.4, .2 * k, 48.6, .45 * k, 64.6)
    Y = axis(-11.6, .45 * k, -2.2, .2 * k, 2.2, .45 * k, 9.4, .2 * k, 11.8)
    top = MID[2] + LINE
    Z = axis(-.6, .2 * k, .9, .45 * k, 14.4, .2 * k, top - .6, .07 * k, top + .3, .3 * k, top + 3)
    paint = gloss_plastic("case_body", tone("case_body", white))
    put("case_body", skin(case_body, (X, Y, Z), 13000), paint if studio.WEB else glow(paint), "case")
    even = axis(2.6, .45 * k, 64.6), axis(-11.6, .4 * k, 11.8)
    put("case_lid", skin(case_lid, (*even, axis(top - .3, .07 * k, top + .5, .45 * k, 46)), 7000), gloss_plastic("case_lid", tone("case_lid", white)), "lid")
    ring_ = ribbon(Aim(MID), pebble, [(LINE - .3, .45), (LINE, .45), (LINE, .95)], 144) if studio.WEB else skin(gasket, (*even, axis(top - .6, .1, top + .2)))
    put("case_seam", ring_, mats["case_seam"], "case", smooth=40)
    put("case_hinge", inlay(HINGE, pebble, HINGE_SHAPE, .02, .07, .25), steel("case_hinge", tone("case_hinge", "#ccccc9"), .24), "case", smooth=40)
    put("case_button", inlay(BUTTON, pebble, BUTTON_SHAPE, .0, .05, .08), paint, "case", web=False, smooth=40)
    put("status_light", inlay(LAMP, pebble, Oval(.6, .6), -.02), shader("status_light", "#5fcf88", 0, .3), "case", web="only", smooth=40)
    metal, dim = steel("port_metal", "#a9a9ab", .3), dark("port", "#0a0a0b")
    put("port_ring", rims(PORT, PORT_SHAPE, [(.02, 18), (.02, 22.0), (.1, 22.08), (.24, 22.08), (.3, 22.0), (.3, 18)], True), metal, "case", smooth=40)
    put("port", rims(PORT, PORT_SHAPE, [(.1, 18.2), (.9, 18.2), (1.41, 18.2)]), dim, "case", smooth=40)
    put("port_tongue", rims(PORT, Lying(.36, 2.75), [(0, 18), (0, 21.3), (.1, 21.4), (.35, 21.4)]), dim, "case", smooth=40)
    for i, h in enumerate(HOLES):
        put(f"speaker_{i}", inlay(h, pebble, Oval(.5, .5), 1.1), dim, "case", smooth=40)

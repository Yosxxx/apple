"""Building blocks for the background scenes: materials, meshes, lights, glowing lines and soft noise.

One unit is 100 px on the wide stage of scenes.html. x=0 is the middle of the phones, z=0 is the floor line,
y=0 is where the phones stand and +y goes away from you. The eye is at y=-20.
"""
import math
import bpy
import numpy as np

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c])

def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)

def cloud(x, y, seed, octaves=4):
    """soft noise, 0 to 1"""
    rng, out, amp, total = np.random.default_rng(seed), 0, 1, 0
    for o in range(octaves):
        grid, f = rng.random((64, 64)), 2 ** o
        a, b = x * f + 17.3 * o, y * f + 9.1 * o
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        u, v = smooth(a - i), smooth(b - j)
        g = lambda m, n: grid[(i + m) % 64, (j + n) % 64]
        out = out + amp * ((g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v)
        total, amp = total + amp, amp / 2
    return out / total

# ---- building blocks ----
def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(build(t), out.inputs["Surface"])
    return m

def surface(name, color, **settings):
    def build(t):
        n = t.nodes.new("ShaderNodeBsdfPrincipled")
        n.inputs["Base Color"].default_value = (*color, 1)
        for k, v in settings.items():
            n.inputs[k.replace("_", " ")].default_value = v
        return n.outputs[0]
    return material(name, build)

def mesh(name, verts, faces, mat, color=None):
    """verts N x 3, faces M x 4"""
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces, np.int32)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", np.asarray(verts, np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, faces.shape[1], dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if color is not None:
        a = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.asarray(color, np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    bpy.context.collection.objects.link(ob)
    return ob

def light(at, to, w, h, hex_, power):
    d = bpy.data.lights.new("light", "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", w, h, power, srgb(hex_)
    ob = bpy.data.objects.new("light", d)
    ob.location = at
    from mathutils import Vector
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    bpy.context.collection.objects.link(ob)
    return ob

def backdrop(y, paint, half=26, top=30, low=-6, n=1400):
    """a glowing picture far behind everything; paint(x, z) gives N x M x 3 light"""
    x, z = np.meshgrid(np.linspace(-half, half, n), np.linspace(low, top, round(n * (top - low) / (2 * half))))
    rgb = np.clip(paint(x, z), 0, None)
    im = bpy.data.images.new("backdrop", x.shape[1], x.shape[0], float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.dstack([rgb, np.ones(x.shape)]).astype(np.float32).ravel())
    im.pack()
    def build(t):
        tex, uv, e = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeEmission")
        tex.image, tex.extension = im, "EXTEND"
        t.links.new(uv.outputs["Generated"], (m := t.nodes.new("ShaderNodeSeparateXYZ")).inputs[0])
        c = t.nodes.new("ShaderNodeCombineXYZ")
        t.links.new(m.outputs["X"], c.inputs["X"]); t.links.new(m.outputs["Z"], c.inputs["Y"])
        t.links.new(c.outputs[0], tex.inputs["Vector"]); t.links.new(tex.outputs["Color"], e.inputs["Color"])
        return e.outputs[0]
    return mesh("backdrop", [(-half, y, low), (half, y, low), (half, y, top), (-half, y, top)], [(0, 1, 2, 3)], material("backdrop", build))

def floor(rough=.16, color=(.012, .012, .014), far=12):
    def build(t):                                           # a polished floor, a little uneven so it looks real
        n, tex, ramp = t.nodes.new("ShaderNodeBsdfPrincipled"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapRange")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = .9, 5
        co = t.nodes.new("ShaderNodeNewGeometry")
        t.links.new(co.outputs["Position"], tex.inputs["Vector"])
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = rough * .6, rough * 1.5
        t.links.new(tex.outputs[0], ramp.inputs["Value"]); t.links.new(ramp.outputs[0], n.inputs["Roughness"])
        n.inputs["Base Color"].default_value = (*color, 1)
        return n.outputs[0]
    return mesh("floor", [(-40, -24, 0), (40, -24, 0), (40, far, 0), (-40, far, 0)], [(0, 1, 2, 3)], material("floor", build))

def link(t, *pairs):
    for a, b in pairs:
        t.links.new(a, b)

def tris(quads):
    q = np.asarray(quads)
    return np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])

def grid(rows, cols, wrap=False):
    """faces of a rows x cols sheet of points; wrap joins the last column to the first"""
    a = np.arange(rows * cols).reshape(rows, cols)
    if wrap:
        a = np.hstack([a, a[:, :1]])
    return np.column_stack([a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()])

def tinted(name, build):
    """a material that starts from the colour stored in the mesh: build(tree, colour socket, alpha socket)"""
    def make(t):
        c = t.nodes.new("ShaderNodeVertexColor"); c.layer_name = "tint"
        return build(t, c.outputs["Color"], c.outputs["Alpha"])
    return material(name, make)

def glowing(strength):
    def build(t, color, alpha):
        e = t.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
        link(t, (color, e.inputs["Color"]))
        return e.outputs[0]
    return tinted("glowing", build)

def painted(**settings):
    def build(t, color, alpha):
        p = t.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in settings.items():
            p.inputs[k.replace("_", " ")].default_value = v
        link(t, (color, p.inputs["Base Color"]))
        return p.outputs[0]
    return tinted("painted", build)

def tubes(name, lines, mat, sides=8, ends=False):
    """lines: (points N x 3, radius, colour or N x 3 colours)"""
    V, F, C, base = [], [], [], 0
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for pts, radius, color in lines:
        p = np.asarray(pts, float)
        d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        up = np.where(np.abs(d[:, 1:2]) > .9, [[0., 0, 1]], [[0., 1, 0]])
        a = np.cross(d, up); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9
        b = np.cross(d, a)
        r = np.broadcast_to(np.asarray(radius, float), (len(p),))[:, None, None]
        V.append((p[:, None] + r * (a[:, None] * np.cos(ang)[None, :, None] + b[:, None] * np.sin(ang)[None, :, None])).reshape(-1, 3))
        C.append(np.repeat(np.broadcast_to(np.asarray(color, float), (len(p), 3)), sides, axis=0))
        F.append(grid(len(p), sides, True) + base); base += len(p) * sides
    c = np.vstack(C)
    return mesh(name, np.vstack(V), np.vstack(F), mat, np.column_stack([c, np.ones(len(c))]))

def discs(name, centers, radii, colors, mat, sides=8):
    """small flat dots that face you"""
    P, r, c = np.asarray(centers, float), np.asarray(radii, float), np.asarray(colors, float)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = P[:, None] + r[:, None, None] * np.column_stack([np.cos(ang), np.zeros(sides), np.sin(ang)])[None]
    V = np.concatenate([P[:, None], ring], axis=1).reshape(-1, 3)
    k = np.arange(sides)
    f = np.column_stack([np.zeros(sides, int), 1 + k, 1 + (k + 1) % sides])
    F = (f[None] + (np.arange(len(P)) * (sides + 1))[:, None, None]).reshape(-1, 3)
    return mesh(name, V, F, mat, np.repeat(np.column_stack([c, np.ones(len(c))]), sides + 1, axis=0))

def slab(a, b, r, t, e, seg=14, ring=7):
    """a block with rounded corners r and rounded edges e, half size a x b, half thickness t. Returns points and triangles"""
    q = np.concatenate([np.linspace(0, np.pi / 2, seg) + k * np.pi / 2 for k in range(4)])
    sx, sz = np.repeat([1, -1, -1, 1], seg), np.repeat([1, 1, -1, -1], seg)
    rows = []
    for p in np.linspace(-np.pi / 2, np.pi / 2, ring * 2):
        cut, y = e * (1 - np.cos(p)), (t - e) * np.sign(p) + e * np.sin(p)
        R = max(r - cut, .001)
        rows.append(np.column_stack([sx * (a - r) + R * np.cos(q), np.full(len(q), y), sz * (b - r) + R * np.sin(q)]))
    n = len(q); V = np.vstack(rows + [[[0, -t, 0]], [[0, t, 0]]])
    k = np.arange(n); k2 = (k + 1) % n; last = (len(rows) - 1) * n
    F = np.vstack([tris(grid(len(rows), n, True)), np.column_stack([np.full(n, len(V) - 2), k2, k]), np.column_stack([np.full(n, len(V) - 1), last + k, last + k2])])
    return V, F

def ball(name, at, R, mat, paint=None, seg=256, tilt=0, turn=0):
    """a sphere. paint(longitude, latitude) gives a picture, N x M x 4, wrapped round it as the colour 'picture' node"""
    lon, lat = np.meshgrid(np.linspace(-np.pi, np.pi, seg + 1), np.linspace(-np.pi / 2, np.pi / 2, seg // 2 + 1))
    V = np.column_stack([(R * np.cos(lat) * np.sin(lon)).ravel(), (-R * np.cos(lat) * np.cos(lon)).ravel(), (R * np.sin(lat)).ravel()])
    ob = mesh(name, V, grid(seg // 2 + 1, seg + 1), mat)
    me = ob.data
    uv = np.column_stack([(lon.ravel() + np.pi) / (2 * np.pi), (lat.ravel() + np.pi / 2) / np.pi])
    index = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", index)
    me.uv_layers.new(name="uv").data.foreach_set("uv", uv[index].astype(np.float32).ravel())
    ob.location, ob.rotation_euler = at, (tilt, 0, turn)
    return ob

def picture(name, rgba):
    im = bpy.data.images.new(name, rgba.shape[1], rgba.shape[0], float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.asarray(rgba, np.float32).ravel()); im.pack()
    return im

def globe(width=2048):
    """longitude and latitude of every pixel of a picture for ball()"""
    return np.meshgrid(np.linspace(-np.pi, np.pi, width), np.linspace(-np.pi / 2, np.pi / 2, width // 2))

def sheet(name, corners, rgba, strength=1):
    """a see-through glowing picture on a flat sheet; corners: bottom left, bottom right, top right, top left"""
    im = picture(name, rgba)
    def build(t):
        tex, e, clear, add = (t.nodes.new("ShaderNode" + k) for k in ("TexImage", "Emission", "BsdfTransparent", "AddShader"))
        tex.image, tex.extension = im, "CLIP"; e.inputs["Strength"].default_value = strength
        link(t, (tex.outputs["Color"], e.inputs["Color"]), (e.outputs[0], add.inputs[0]), (clear.outputs[0], add.inputs[1]))
        return add.outputs[0]
    ob = mesh(name, corners, [(0, 1, 2, 3)], material(name, build))
    ob.data.uv_layers.new(name="uv").data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32))
    return ob

def sun(direction, hex_, power, size=.03):
    from mathutils import Vector
    d = bpy.data.lights.new("sun", "SUN"); d.energy, d.color, d.angle = power, srgb(hex_), size
    ob = bpy.data.objects.new("sun", d); ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)
    return ob

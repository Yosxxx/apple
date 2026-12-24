"""The camera lens and the flash that all phones share. Status: ready to use.

lens(name, x, z, r, y, ring)   a whole lens of outer radius r, standing on the back at depth y and rising towards -Y
flash(name, x, z, r, y)        a small two-tone lamp behind a faceted lens
Nothing has to be cut out of the back for them.
"""
import studio
from studio import *

def once(name, maker, *a, **k):
    """the material of this name; made the first time it is asked for"""
    return bpy.data.materials.get(name) or maker(name, *a, **k)

LAMPS = (((-.564, .602, .565), .86, .975), ((.955, .114, .273), .93, .985))      # where the two big softboxes stand, seen from the camera (studio.light_up), and how far off a glint starts and is full

def coating(name, colours, strength, web):
    """a clear glass surface with a coating: dark, with coloured glints where it mirrors a softbox. The colour shifts towards the edge.
    strength: how much it reflects of the room, and of a softbox"""
    def build(t):
        new = lambda k, **v: [n := t.nodes.new("ShaderNode" + k), [setattr(n, a, b) for a, b in v.items()]][0]
        side, ramp, see, gloss, mix, geo, turn = (new(k) for k in ("LayerWeight", "ValToRGB", "BsdfTransparent", "BsdfGlossy", "MixShader", "NewGeometry", "VectorTransform"))
        side.inputs["Blend"].default_value = .5
        e = ramp.color_ramp.elements
        e.new(.5)
        for k, (at, c) in enumerate(zip((.02, .14, .4), colours)):
            e[k].position, e[k].color = at, (*srgb(c), 1)
        # the mirrored direction, seen from the camera
        back, flip = new("VectorMath", operation="REFLECT"), new("VectorMath", operation="SCALE")
        flip.inputs["Scale"].default_value = -1
        turn.vector_type, turn.convert_from, turn.convert_to = "VECTOR", "WORLD", "CAMERA"
        link(t, (geo.outputs["Incoming"], flip.inputs[0]), (flip.outputs[0], back.inputs[0]), (geo.outputs["Normal"], back.inputs[1]), (back.outputs[0], turn.inputs[0]))
        total = new("Math", operation="POWER"); total.inputs[1].default_value = 4
        link(t, (side.outputs["Facing"], total.inputs[0])); total = total.outputs[0]
        for (cx, cy, cz), start, full in LAMPS:
            dot, near, plus = new("VectorMath", operation="DOT_PRODUCT"), new("MapRange", interpolation_type="SMOOTHSTEP"), new("Math", operation="ADD")
            dot.inputs[1].default_value = (cx, cy, -cz)     # the camera looks along +z here
            for n, v in zip(("From Min", "From Max", "To Min", "To Max"), (start, full, 0, strength[1])):
                near.inputs[n].default_value = v
            link(t, (turn.outputs[0], dot.inputs[0]), (dot.outputs["Value"], near.inputs["Value"]), (near.outputs[0], plus.inputs[0]), (total, plus.inputs[1])); total = plus.outputs[0]
        base = new("Math", operation="ADD", use_clamp=True); base.inputs[1].default_value = strength[0]
        gloss.inputs["Roughness"].default_value = .015
        link(t, (total, base.inputs[0]), (side.outputs["Facing"], ramp.inputs[0]), (ramp.outputs[0], gloss.inputs["Color"]),
             (base.outputs[0], mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (gloss.outputs[0], mix.inputs[2]))
        return mix.outputs[0]
    return web_look(material(name, build), *web)

COATS = [("lens_glass", ("#3350ff", "#8ea2ff", "#7a4dff"), (.042, .30)), ("lens_glass_violet", ("#7a3dff", "#c07bff", "#ff8a70"), (.032, .26)), ("lens_glass_green", ("#1fae8c", "#7fe8d0", "#4f8dff"), (.026, .22))]
def coat(k):
    n, c, s = COATS[k % 3]
    return once(n, coating, c, s, ("#1b1d33", 1, .05))

def element(name, at, r, top, sag, slope, steps=None, segs=None):
    """one curved piece of glass: a cap of radius r with its middle at height top. sag: how deep it really curves.
    slope: how steep its edge looks (degrees). Phones are thin, so the light sees a rounder lens than there is room for; below 0 it is hollow"""
    n = steps or fine(7, 4)
    ob = revolve(name, [(r * k / n, top - sag * (k / n) ** 2) for k in range(n + 1)], at, segs=segs, smooth=180)
    me = ob.data
    if sum(p.normal.y * p.area for p in me.polygons) > 0:
        me.flip_normals()
    s = math.sin(math.radians(slope)) / r
    N = [((v.co.x - at[0]) * s, (v.co.z - at[2]) * s) for v in me.vertices]
    me.normals_split_custom_set_from_vertices([(a, -math.sqrt(max(0, 1 - a * a - b * b)), b) for a, b in N])
    return ob

def lens(name, x, z, r, y, ring, height=1.1, group=None, tint=0, deep=0):
    """a complete lens. ring: the material of its metal ring. tint: 0, 1, 2 give the coatings another order, so neighbours are not copies.
    deep: if you cut a hole of radius .9 r in the back, the inside may go this much below y"""
    at, H = (x, y, z), height
    low = .02 - deep
    S = H - low                                             # room for the inside
    d = lambda k: H - S * k                                 # a height inside: 0 at the top of the ring, 1 at the bottom
    add = lambda what, ob, mat, web=True: part(ob, mat, group, web)
    black = once("lens_barrel", shader, "#0a0a0c", 0, .27, {"Specular IOR Level": .5}, web=(0, .5))
    pit = once("lens_pit", dark, "#020203")

    # the turned metal ring, with small chamfers and a hairline at its foot
    e = min(.17, H * .24); f = e * .6; c = min(.06, H * .06)      # c: the top is slightly crowned
    foot = [(r - .05, -.04), (r - .05, .05), (r, .09)] if H > .6 and not studio.WEB else [(r, -.04)]
    inner = .865 * r
    a, b = r - e, inner + f                                 # the top runs from a to b
    top = [(r, H - e), (r - e * .1, H - e * .75 - c), (a + e * .12, H - c - e * .06), (a - .01, H - c)]
    top += [(a + (b - a) * k / 6, H - c * (2 * k / 6 - 1) ** 2) for k in range(1, 6)]
    top += [(b + .01, H - c), (b - f * .2, H - c - f * .1), (inner + f * .1, H - c - f * .8), (inner, H - c - f)]
    if studio.WEB: top = [(r, H - e), (r - e, H), (inner + f, H), (inner, H - f)]
    add("ring", revolve(name + "_ring", foot + top + [(inner, d(.45))], at, segs=fine(160, 40), smooth=28), ring)

    # the black barrel: a flat edge under the cover, then steps and fine grooves down to the front lens
    prof = [(.875, d(.085)), (.765, d(.085))]
    if studio.WEB:
        prof += [(.75, d(.24)), (.68, d(.26)), (.60, d(.5))]
    else:
        prof += [(.757, d(.095)), (.752, d(.20)), (.747, d(.21)), (.715, d(.21)), (.712, d(.23)), (.708, d(.25))]
        for k in range(5):                                  # grooves on the sloping wall
            a = .70 - .014 * k; b = .25 + .024 * k
            prof += [(a, d(b)), (a - .007, d(b + .003)), (a - .009, d(b + .017)), (a - .014, d(b + .021))]
        prof += [(.632, d(.375)), (.629, d(.325)), (.624, d(.315)), (.612, d(.315)), (.607, d(.325)), (.605, d(.45))]   # the lip that holds the glass
        prof += [(.59, d(.46)), (.587, d(.60)), (.565, d(.705)), (.562, d(.76)), (.54, d(.765)), (.537, d(.86)), (.18, d(.9))]
    add("barrel", revolve(name + "_barrel", [(a * r, h) for a, h in prof], at, segs=fine(128, 40), smooth=28), black)

    if studio.WEB:                                                 # one dark mirror-like lens with a blue heart
        add("glass", element(name + "_glass", at, .61 * r, d(.12), S * .3, 44, segs=36), coat(tint))
        add("core", element(name + "_core", at, .2 * r, d(.09), S * .06, 38, 2, 20), once("lens_core", shader, "#2b3d8f", 1, .12))
        return
    trim = once("lens_trim", steel, "#3a3b42", .22)
    add("trim", revolve(name + "_trim", [(a * r, d(h)) for a, h in ((.725, .212), (.725, .185), (.72, .178), (.712, .178), (.707, .185), (.707, .215))], at, segs=160, smooth=28), trim)
    add("glass", element(name + "_front", at, .61 * r, d(.11), S * .25, 39), coat(tint))
    add("glass", element(name + "_second", at, .575 * r, d(.47), -S * .06, -33), coat(tint + 1))
    add("glass", element(name + "_third", at, .55 * r, d(.55), S * .07, 43), coat(tint + 2))
    add("iris", revolve(name + "_iris", [(a * r, d(h)) for a, h in ((.545, .80), (.54, .77), (.525, .765), (.515, .79), (.44, .80), (.43, .785), (.415, .785), (.405, .81), (.235, .835), (.222, .84), (.215, .86))], at, segs=96), once("lens_iris", shader, "#060608", 0, .34))
    add("core", element(name + "_core", at, .22 * r, d(.85), S * .05, 40), once("lens_core", coating, ("#2a55ff", "#9fb4ff", "#7a4dff"), (.012, .14), ("#2b3d8f", 1, .12)))
    add("pit", revolve(name + "_pit", [(0, d(1)), (.45 * r, d(1)), (.45 * r, d(.92)), (0, d(.92))], at, segs=48), pit)
    # a clear cover over everything, almost flat
    add("cover", element(name + "_cover", at, inner + .004, d(.055), S * .008, 36), once("lens_cover", coating, ("#ffffff", "#f4f6ff", "#e8ecff"), (.005, .022), ("#05050a", 0, .03)), False)

GLOW = lambda hex_, power: {"Emission Color": (*srgb(hex_), 1), "Emission Strength": power}      # a lamp never looks grey

def flash(name, x, z, r, y, group=None):
    """the lamp: a warm and a cool half in a white cup, under a clear lens of ring-shaped facets. It rises .16 above y"""
    at = (x, y, z)
    add = lambda ob, mat, web=True: part(ob, mat, group, web)
    if studio.WEB:
        return add(revolve(name + "_lamp", [(r, -.03), (r, .08), (r * .9, .12), (0, .14)], at, segs=24), once("flash", shader, "#f3ecd8", 0, .3))
    add(revolve(name + "_rim", [(r, -.03), (r, .10), (r * .985, .125), (r * .95, .125), (r * .93, .10), (r * .93, 0)], at, segs=96), once("flash_rim", shader, "#1a1a1c", 0, .35))
    add(revolve(name + "_cup", [(r * .94, .10), (r * .80, .025), (0, .02)], at, segs=96), once("flash_cup", shader, "#f4f2ea", 0, .3, GLOW("#fff8ea", .22)))
    for k, (side, hex_) in enumerate((("warm", "#f3d48e"), ("cool", "#f6edc9"))):          # two square lamps side by side
        s = r * .60
        add(slab(f"{name}_{side}", s, s * 1.7, r * .1, y - .05, y - .01, back=.015, at=(x + (k - .5) * s * 1.16, z), n=8), once("flash_" + side, shader, hex_, 0, .45, GLOW(hex_, .35)))
    prof, n = [(r * .945, .06), (r * .945, .105)], 6
    for k in range(n):                                      # saw-tooth rings
        a, b = r * .93 * (1 - k / n), r * .93 * (1 - (k + 1) / n)
        prof += [(a, .10), (a - r * .012, .15), (b + r * .01, .108)] if k < n - 1 else [(a, .10), (a - r * .012, .15), (a * .5, .165), (0, .17)]
    add(revolve(name + "_lens", prof, at, segs=96, smooth=20), once("flash_lens", clear_glass, "#ffffff", .9))

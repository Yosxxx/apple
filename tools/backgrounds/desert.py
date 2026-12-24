"""The screens of the folding phone: our own desert with dunes and far mountains, by day (Star White) and by night (Night Sky).

Usage: blender -b --factory-startup -P desert.py -- [day,night] [quality 0.1-1] [out folder]
Writes wallpapers/duo-day.jpg and duo-night.jpg (the big screen), and duo-cover-day.jpg and duo-cover-night.jpg (the outer one).
"""
import math, pathlib, sys
import bpy
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]; sys.dont_write_bytecode = True
from paths import WALLPAPERS
from stage import *

VIEWS = {"duo": (1800, 1266, 34, (0, 0, 6.2), 2.2), "duo-cover": (1100, 1600, 27, (5.5, 0, 6.2), 1.2)}      # size, width of the view in degrees, eye, looking down
LOOKS = {
    "day": dict(sand="#eda35c", rock="#a9745c", sky=["#f3dcc8", "#b9d3ea", "#6fa9dc", "#2f76bd"], haze="#e9c6ae", thick=.4, sun=((1, .5, -.36), "#ffd49c", 6.4), air=1.0, exposure=-.25, grade="AgX - Very High Contrast"),
    "night": dict(sand="#9a86b4", rock="#6a5a94", sky=["#b07fc4", "#6d55a8", "#27377d", "#0d1743"], haze="#6f55a6", thick=.7, sun=((1, .42, -.36), "#bcb8ff", 5.2), air=1.5, exposure=-.25),
}

def dunes(x, y):
    """long ridges that wind away from you: a gentle side, a sharp crest and a steep side"""
    bend = 9 * cloud(x / 26 + 3, y / 30 + 5, 11, 2) + 2.2 * cloud(x / 9 + 9, y / 11 + 2, 4, 2)
    def ridge(p):
        p = p % 1
        up, down = np.clip(p / .72, 0, 1), np.clip((1 - p) / .28, 0, 1)
        return np.where(p < .72, up ** 1.5 * (1.12 - .12 * up), down ** 1.12)
    big = ridge((x * .72 + y * .3 + bend * 1.9) / 17)
    tall = .35 + 1.15 * cloud(x / 34 + 1, y / 38 + 8, 21, 2)
    small = ridge((x * .5 - y * .42 + bend) / 6.5) * smooth((y - 25) / 40)
    return 4.6 * big * tall + .55 * small * (1 - big) + 1.6 * cloud(x / 40, y / 40, 31, 2)

def peaks(x, y):
    """rugged mountains far away"""
    sharp = lambda s, f: 1 - np.abs(2 * cloud(x / f + s, y / f + s * 2, s, 1) - 1)
    h = .5 * sharp(41, 34) ** 1.6 + .3 * sharp(42, 15) ** 1.3 + .14 * sharp(43, 6.5) + .07 * sharp(44, 2.8) + .035 * sharp(45, 1.3)
    return h * (.45 + .9 * cloud(x / 60 + 6, y / 200, 47, 1))

def hazed(look, build):
    """a material that fades into the colour of the horizon with the distance"""
    def make(t):
        eye, far, glow, mix = (t.nodes.new("ShaderNode" + k) for k in ("CameraData", "MapRange", "Emission", "MixShader"))
        far.inputs["From Min"].default_value, far.inputs["From Max"].default_value, far.inputs["To Max"].default_value = 18, 300, look["thick"]
        glow.inputs[0].default_value = (*srgb(look["haze"]), 1)
        link(t, (eye.outputs["View Distance"], far.inputs["Value"]), (far.outputs[0], mix.inputs[0]), (build(t), mix.inputs[1]), (glow.outputs[0], mix.inputs[2]))
        return mix.outputs[0]
    return make

def land(look):
    n, m = 1700, 1500
    y = 1.5 * (170 / 1.5) ** np.linspace(0, 1, m)               # close rows near you, wide ones far away
    u, y = np.meshgrid(np.linspace(-1, 1, n), y); x = u * (4 + y * .5)
    def sand(t):
        p, wave, bump, geo = (t.nodes.new("ShaderNode" + k) for k in ("BsdfPrincipled", "TexWave", "Bump", "NewGeometry"))
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*srgb(look["sand"]), 1), .85
        wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value, wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 1.5, 7, 2, .5
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .22, .05
        link(t, (geo.outputs["Position"], wave.inputs["Vector"]), (wave.outputs["Fac"], bump.inputs["Height"]), (bump.outputs[0], p.inputs["Normal"]))
        return p.outputs[0]
    mesh("sand", np.column_stack([x.ravel(), y.ravel(), dunes(x, y).ravel()]), grid(m, n), material("sand", hazed(look, sand)))
    def rock(t):
        p = t.nodes.new("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*srgb(look["rock"]), 1), .95
        return p.outputs[0]
    x, y = np.meshgrid(np.linspace(-130, 130, 1500), np.linspace(165, 300, 500))
    z = 31 * peaks(x, y) * smooth((y - 165) / 60) + 1
    mesh("rock", np.column_stack([x.ravel(), y.ravel(), z.ravel()]), grid(500, 1500), material("rock", hazed(look, rock)))

def sky(look, night):
    w = bpy.context.scene.world; t = w.node_tree; t.nodes.clear()
    co, sep, ramp, bg, out = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB", "Background", "OutputWorld"))
    e = ramp.color_ramp.elements
    while len(e) < 4: e.new(.5)
    for el, at, c in zip(e, (.03, .11, .24, .5), look["sky"]): el.position, el.color = at, (*srgb(c), 1)
    link(t, (co.outputs["Generated"], sep.inputs[0]), (sep.outputs["Z"], ramp.inputs[0]), (ramp.outputs[0], bg.inputs[0]), (bg.outputs[0], out.inputs[0]))
    bg.inputs[1].default_value = look["air"]
    if night:                                               # a few quiet stars
        rng = np.random.default_rng(5); k = 420
        a, h = rng.uniform(-.5, .5, k), .1 + .42 * rng.random(k) ** .8
        r = .28 * rng.random(k) ** 5 + .1
        discs("stars", np.column_stack([np.sin(a) * 390, np.cos(a) * 390, 6 + 390 * np.tan(h)]), r * 1.5, np.outer(.25 + rng.random(k), srgb("#dfe4ff")), glowing(1.6))

def shoot(kind, quality, out):
    look = LOOKS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.world = bpy.data.worlds.new("sky"); s.world.use_nodes = True
    sky(look, kind == "night"); land(look)
    sun(look["sun"][0], look["sun"][1], look["sun"][2], .012)
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for card in ("OPTIX", "CUDA"):
        try: prefs.compute_device_type = card; prefs.get_devices()
        except TypeError: continue
        if any(d.type == card for d in prefs.devices):
            for d in prefs.devices: d.use = d.type == card
            s.cycles.device = "GPU"; break
    s.cycles.samples, s.cycles.use_denoising, s.cycles.denoiser, s.cycles.diffuse_bounces = max(24, round(160 * quality)), True, "OPENIMAGEDENOISE", 3
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", look.get("grade", "AgX - Medium High Contrast"), look["exposure"]
    s.render.image_settings.file_format, s.render.dither_intensity, s.render.use_persistent_data = "JPEG", 1, True
    s.render.image_settings.quality = 94
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); s.collection.objects.link(cam); s.camera = cam; cam.data.clip_end = 1000
    for name, (w, h, wide, eye, down) in VIEWS.items():
        high = float(dunes(np.array([eye[0]]), np.array([6.]))[0])
        cam.location, cam.rotation_euler = (eye[0], eye[1], max(eye[2], high + 2.4)), (math.pi / 2 - math.radians(down), 0, 0)
        cam.data.sensor_fit, cam.data.angle = "HORIZONTAL", math.radians(wide)
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, round(100 * quality)
        s.render.filepath = str(out / f"{name}-{kind}.jpg"); bpy.ops.render.render(write_still=True)
    print("done", kind)

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] + ["", "", ""]
    folder = pathlib.Path(args[2] or WALLPAPERS)
    for kind in (args[0] or "day,night").split(","):
        shoot(kind, float(args[1] or 1), folder)

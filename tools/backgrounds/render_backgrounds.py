"""Render the history backgrounds with real light and materials.

Usage: blender -b --factory-startup -P render_backgrounds.py -- YEAR[,YEAR] [wide|tall|both] [quality 0.1-1] [out folder]
Runs inside Blender 5.2. Writes backgrounds/YEAR-wide.png and YEAR-tall.png. The scenes are in years_*.py.
"""
import importlib, math, pathlib, re, sys
import bpy
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]; sys.dont_write_bytecode = True
from paths import ORIGINALS

SCENES = {}
for f in sorted(HERE.glob("years_*.py")):
    try:
        SCENES |= {k: v for k, v in vars(importlib.import_module(f.stem)).items() if re.fullmatch(r"y(\d{4}|duo)", k)}
    except Exception as why:                                # one broken file should not stop the other years
        print("Error:", f.name, repr(why))
# picture size in stage px, px per unit, where x=0 and the floor line are, and the scale it is saved at
VIEWS = dict(wide=(1440, 900, 100, 1057, 742, 1.5), tall=(1224, 844, 372 / 7.2, 612, 706, 2))
EYE = (0, -20, 1.7)

# ---- camera and render ----
def shoot(year, views, quality, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("dark"); s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background") or s.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.01, .012, .016, 1), 1
    look = SCENES["y" + year]()
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
        except TypeError:
            continue
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d.type == kind
            s.cycles.device = "GPU"; print("GPU", kind, found[0].name)
            break
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = max(16, round(look["samples"] * min(1, quality * 1.3))), True, .02
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.transmission_bounces, c.glossy_bounces, c.diffuse_bounces = 14, 12, 5, 2
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = look["exposure"]
    s.render.image_settings.file_format, s.render.dither_intensity = "PNG", 1
    s.render.use_persistent_data = True
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    s.collection.objects.link(cam); s.camera = cam
    eye = look.get("eye", EYE[2])                          # some places are seen from higher up
    cam.location, cam.rotation_euler = (*EYE[:2], eye), (math.pi / 2, 0, 0)
    for v in views:
        W, H, per, x0, y0, scale = VIEWS[v]
        wide, d = W / per, cam.data
        d.sensor_width, d.lens, d.clip_end = 36, 36 * -EYE[1] / wide, 200
        d.shift_x, d.shift_y = (W / 2 - x0) / W, ((y0 - H / 2) / per - eye) / wide
        if look["blur"]:
            d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, -EYE[1], d.lens / 1000 / (2 * look["blur"])
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = round(W * scale), round(H * scale), round(100 * quality)
        s.render.filepath = str(out / f"{year}-{v}.png")
        bpy.ops.render.render(write_still=True)

args = sys.argv[sys.argv.index("--") + 1:]
out = pathlib.Path(args[3]) if len(args) > 3 else ORIGINALS / "backgrounds"
out.mkdir(parents=True, exist_ok=True)
for y in args[0].split(","):
    shoot(y, ["wide", "tall"] if (args[1:2] or ["both"])[0] == "both" else [args[1]], float((args[2:3] or [1])[0]), out)

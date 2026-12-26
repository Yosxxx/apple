"""The three moving pictures of "Explore the full story" on the landing page: past the lenses, along the metal side, and round to the screen. They follow the scroll.

Usage: blender -b --factory-startup -P film.py -- FOLDER [first-last] [step]     renders the frames that are not there yet, as PNG without a background
Then: python film.py FOLDER       lays them on a dark glow and writes the three series to src/assets/story, and one still of each for the page without movement
"""
import math, pathlib, subprocess, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from paths import COLOURS, SITE
PI, FPS, LONG, SIZE = math.pi, 24, 72, (1920, 1080)          # every shot lasts three seconds
lerp = lambda a, b, t: a + (b - a) * t
ease = lambda t: t * t * (3 - 2 * t)

def shot(frame):
    """what the camera sees in this frame (see shots.py for the words)"""
    k, i = divmod(frame, LONG)
    t = i / (LONG - 1); s = lerp(t, ease(t), .5)
    look = dict(model="iphone", box=SIZE, rig="stage", rim=[1., .42, .42], samples=160)
    if k == 0:                                              # along the camera bar, close to the glass
        return dict(look, yaw=lerp(-.75, -.28, s), pitch=lerp(.34, .16, s), dist=.32, half=lerp(.034, .029, s), target=(lerp(-.026, -.006, s), lerp(.058, .052, s), .006), blur=(3.2, 4))
    if k == 1:                                              # along the metal side, lying down, past the buttons
        return dict(look, pose=(lerp(1.2, 1.42, s), lerp(.1, .02, s), PI / 2), dist=.34, half=lerp(.036, .032, s), target=(lerp(.034, -.026, s), .002, 0), blur=(2.4, 34), lights=lambda rig: (studio.softbox(rig, (.3, 1.5, 1.1), 2.4, .5, 6), studio.softbox(rig, (0, -1.2, 1.6), 2.6, .3, 5, [1., .6, .55])))
    return dict(look, yaw=PI + lerp(.72, .1, s), pitch=lerp(.12, .03, s), dist=.5, half=lerp(.078, .092, s), target=(0, lerp(.036, .026, s), 0))      # it turns to you and shows its screen

if "--" not in sys.argv:                                    # normal Python: the finishing
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from PIL import Image, ImageFilter
    folder = pathlib.Path(sys.argv[1]).resolve()
    glow = Image.new("RGB", (160, 90), "#0b0a0c")
    for y in range(90):
        for x in range(160):
            v = max(0, 1 - math.hypot((x - 88) / 92, (y - 44) / 60)) ** 1.6
            glow.putpixel((x, y), (round(11 + 62 * v), round(10 + 16 * v), round(12 + 24 * v)))
    glow = glow.resize(SIZE, Image.BICUBIC).filter(ImageFilter.GaussianBlur(14))
    grain = np.random.default_rng(1).normal(0, 1.1, (SIZE[1], SIZE[0], 1))      # a very fine grain, or the soft glow shows rings
    glow = Image.fromarray(np.clip(np.asarray(glow, float) + grain, 0, 255).astype('uint8'))
    def on_glow(n):
        im = glow.copy(); top = Image.open(folder / f"{n:04}.png").convert("RGBA"); im.paste(top, (0, 0), top)
        return im
    small = (240, 0, 1680, 1080)                             # the two small tiles are 4:3
    def write(job):
        name, shot_, k, step, box, width, still = job
        im = on_glow(shot_ * LONG + k * step)
        im = im.crop(box) if box else im
        out = SITE / f"src/assets/story/{name}/{k:02}.webp"; out.parent.mkdir(parents=True, exist_ok=True)
        im.resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(out, quality=82, method=6)
        if k * step == still:
            im.save(SITE / f"src/assets/main-page/story-{name}.webp", quality=88, method=6)
        return out.stat().st_size
    jobs = [(name, n, k, step, box, width, still) for name, n, step, box, width, still in (("lenses", 0, 1, small, 1120, 40), ("side", 1, 1, small, 1120, 60), ("phone", 2, 1, None, 1920, 52)) for k in range(LONG // step)]
    with ThreadPoolExecutor(6) as pool:
        print(len(jobs), "pictures,", sum(pool.map(write, jobs)) // 1024, "KB")
else:
    import json
    import studio
    args = sys.argv[sys.argv.index("--") + 1:]
    out = pathlib.Path(args[0]); out.mkdir(parents=True, exist_ok=True)
    first, last = (int(v) for v in (args[1] if len(args) > 1 else f"0-{3 * LONG - 1}").split("-"))
    studio.set_up()
    studio.bpy.context.scene.cycles.denoising_use_gpu = True      # not the OptiX cleaner: Colab does not have it
    studio.FINISH = json.loads((COLOURS / "iphone.colours.json").read_text(encoding="utf-8"))[0]
    import iphone
    iphone.build("iphone")
    studio.FLAT.update(["home", *(ob.name for ob in studio.flat_glass())])
    root = studio.assemble()
    for f in range(first, last + 1, int(args[2]) if len(args) > 2 else 1):
        if not (out / f"{f:04}.png").exists():
            studio.shoot(f"{f:04}", shot(f), root, 1, out)

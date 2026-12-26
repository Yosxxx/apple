"""Copy the finished pictures into the site, cut, sized and packed as WebP: src/assets.

Usage: site_pictures.py [name part ...]   (needs Pillow and Microsoft Edge; run it again after new renders)
Only our own artwork: the 2023 stage gets our own village, never the borrowed game art.
"""
import json, pathlib, re, sys, tempfile
sys.dont_write_bytecode = True
from paths import ORIGINALS, SITE, TOOLS
sys.path[:0] = [str(TOOLS / "history"), str(TOOLS / "models")]
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

STILLS, BACK, OUT = ORIGINALS / "stills", ORIGINALS / "backgrounds", SITE / "src/assets"
YEARS = [str(y) for y in range(2007, 2027)]
SIDE = ["se-2016", "se-2020", "se-2022", "e-2025", "e-2026", "mini-2020", "mini-2021", "air-2025", "plus-2014", "plus-2015", "plus-2016", "plus-2017", "plus-2022", "plus-2023", "plus-2024", "duo-2026"]
only = sys.argv[1:]
wanted = lambda name: not only or any(o in name for o in only)

def pack(job):
    source, name, quality, cut = job
    if not wanted(name):
        return 0
    im = Image.open(source)
    im = im.convert("RGBA" if source.suffix == ".png" and im.mode == "RGBA" else "RGB")
    if cut:                                                 # to its outline; the page sets the size from the pixels, so every phone keeps its scale
        im = im.crop(im.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox())
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] == 255:
        im = im.convert("RGB")
    path = OUT / (name + ".webp"); path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, quality=quality, method=5)
    return path.stat().st_size

def painted(folder):
    """2023 and the quiet moment of 2011 are painted by the scroll page; take them without words or shading"""
    sys.argv = ["make_scenes.py", "--own"]
    import make_scenes as m
    page = TOOLS / "history/scenes.html"
    read = pathlib.Path.read_text
    def patched(self, *a, **k):
        t = read(self, *a, **k)
        if self.name == "scenes.html":
            t = t.replace("const TALL={W:390,H:844,cx:195,", "const TALL={W:1224,H:844,cx:612,")
            t = t.replace("function shade(g,bright){", "function shade(g,bright){return;")
            t = t.replace('if(only==="scene"){', 'if(only==="scene"){return;')
        return t
    pathlib.Path.read_text = patched
    m.PAGE = folder / "page.html"
    m.main(["nothing"])                                     # only builds the page
    m.STILLS = folder
    shoot = m.subprocess.run
    m.subprocess.run = lambda cmd, **k: shoot([c.replace("--window-size=500,844", "--window-size=1224,844") for c in cmd], **k)
    crop = Image.Image.crop
    Image.Image.crop = lambda self, box=None: self            # the whole picture, not only the phone's part
    i = YEARS.index("2023")
    for name, layout, query, scale in (("2023-wide", "desktop", f"still={i}&only=scene", 1.5), ("2023-tall", "phone", f"still={i}&only=scene", 2), ("pause-wide", "desktop", "still=pause", 1.5), ("pause-tall", "phone", "still=pause", 2)):
        if wanted("stage/" + name):
            m.shoot((name, layout, query, scale))
    Image.Image.crop = crop; pathlib.Path.read_text = read
    return [(folder / f"{n}.jpg", f"stage/{n}", 84, False) for n in ("2023-wide", "2023-tall", "pause-wide", "pause-tall") if (folder / f"{n}.jpg").exists()]

jobs = [(STILLS / f"{n}.png", f"product/{n}", 90, False) for n in ["macbook-front", "macbook-keyboard", "airpods-pair", "duo-back", "duo-back-night", "duo-open", "duo-open-night"] + [f"iphone-{side}{c}" for side in ("back", "front") for c in ("", "-black", "-silver", "-glacier")]]
jobs += [(STILLS / f"history-{y}-front.png", f"lineup/{y}", 88, True) for y in YEARS] + [(STILLS / f"side-{n}-front.png", f"lineup/{n}", 88, True) for n in SIDE]
jobs += [(BACK / f"{y}-{k}.png", f"stage/{y}-{k}", 84, False) for y in [*YEARS, "duo"] for k in ("wide", "tall") if (BACK / f"{y}-{k}.png").exists()]
jobs += [(STILLS / f"pose-{y}{k}.png", f"pose/{y}{k}", 90, False) for y in [*YEARS, "duo"] for k in ("", "-phone")]
if any(wanted(f"stage/{n}") for n in ("2023-wide", "2023-tall", "pause-wide", "pause-tall")):
  with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    sizes = [pack(j) for j in painted(pathlib.Path(tmp))]
else:
    sizes = []
with ThreadPoolExecutor(4) as pool:
    sizes += list(pool.map(pack, jobs))
print(sum(s > 0 for s in sizes), "pictures,", round(sum(sizes) / 1e6, 1), "MB")

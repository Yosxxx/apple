"""Make the product pictures and the web files.

Usage: blender -b --factory-startup -P render.py -- MODEL [web | all | picture,picture] [quality 0.1-1] [out folder]
MODEL: macbook, airpods, iphone, or a phone of the history (2007 ... 2026, se-2016, plus-2014 ...), or several with commas.
2023 --art (after the other words) shows the borrowed game art on its screen: only for the private copy, and save it in another folder.
web writes only the .glb. Each model is a file here with a function build(model) that adds its parts; the pictures are in shots.py.
"""
import importlib, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import studio
from paths import COLOURS, ORIGINALS
from shots import SHOTS

models, what, quality, out = ([a for a in sys.argv[sys.argv.index("--") + 1:] if a != "--art"] + ["", "", "", ""])[:4]
quality, out = float(quality or 1), pathlib.Path(out or ORIGINALS / "stills")
out.mkdir(parents=True, exist_ok=True)

OWN = ("macbook", "airpods", "iphone", "duo")               # models with a file of their own

def wait_for_card():
    """let at most two of these runs use the graphics card at once; the place is free again when this program ends"""
    import msvcrt, tempfile, time
    while True:
        for k in range(2):
            f = open(pathlib.Path(tempfile.gettempdir()) / f"product-studio-{k}.lock", "a")
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                return f
            except OSError:
                f.close()
        time.sleep(1)

def build(model, finish, web=False):
    studio.set_up()
    studio.WEB = web
    file = COLOURS / f"{model}.colours.json"
    studio.FINISH = (json.loads(file.read_text(encoding="utf-8")) if file.exists() else [{}])[finish]
    code = importlib.import_module(model if model in OWN else "history")
    importlib.reload(code).build(model)                     # read again, so that its own copy of WEB is the right one
    if code.__name__ in ("history", "iphone", "duo"):
        studio.FLAT.update(["home", *(ob.name for ob in studio.flat_glass())])
    return studio.assemble()

place = wait_for_card() if what != "web" else None
for model in models.split(","):
    if what != "web":
        wanted = {n: s for n, s in SHOTS.items() if s["model"] == model and (what in ("", "all") or n in what.split(","))}
        for finish in sorted({s.get("finish", 0) for s in wanted.values()}):
            root = build(model, finish)
            for name, shot in wanted.items():
                if shot.get("finish", 0) == finish:
                    studio.shoot(name, shot, root, quality, out)
    if what in ("web", "all", ""):
        build(model, 0, web=True)
        real = quality == 1 and out == ORIGINALS / "stills"
        folder = out if not real else ORIGINALS if model in OWN else ORIGINALS / "history"
        folder.mkdir(parents=True, exist_ok=True)
        studio.save_web(folder / f"{model}.glb")

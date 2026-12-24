"""Make the original models and pictures again, and fill the site with small copies of them.

Usage: python tools/make.py STEP [STEP ...]

    screens       what the products show on their screens
    models        the 3D models, for the web
    pictures      every picture of the products (hours)
    backgrounds   the stages of the history (hours)
    film          the frames of "Explore the full story" (hours)
    site          small copies of all of this, into src/assets and src/live
    all           everything, in this order

You need Python with Pillow, Microsoft Edge, and Blender 5.2 or newer (not for "site"). The big files go to the folder ORIGINALS in paths.py.
One picture or one model is quicker: every script says at its top how to run it by itself.
"""
import subprocess
import sys

from paths import ORIGINALS, TOOLS, find_blender

YEARS = [str(year) for year in range(2007, 2027)]
SIDE_MODELS = [
    "se-2016", "se-2020", "se-2022", "e-2025", "e-2026", "mini-2020", "mini-2021", "air-2025",
    "plus-2014", "plus-2015", "plus-2016", "plus-2017", "plus-2022", "plus-2023", "plus-2024",
]
MODELS = ",".join(["macbook", "airpods", "iphone", "duo", *YEARS, *SIDE_MODELS])
# 2023 and the quiet moment of 2011 are painted by history/scenes.html
STAGES = ",".join([*(year for year in YEARS if year != "2023"), "duo"])


def python(script, *words):
    subprocess.run([sys.executable, TOOLS / script, *words], check=True)


def blender(script, *words):
    # without the exit code, Blender says that all is well even when a script fails
    options = ["-b", "--factory-startup", "--python-exit-code", "1"]
    subprocess.run([find_blender(), *options, "-P", TOOLS / script, "--", *words], check=True)


def screens():
    python("preview/add_wallpaper.py")
    python("history/screens.py")
    blender("backgrounds/desert.py", "day,night")


def models():
    blender("models/render.py", MODELS, "web")


def pictures():
    blender("models/render.py", MODELS, "all")
    python("models/make_poses.py")


def backgrounds():
    blender("backgrounds/render_backgrounds.py", STAGES, "both")


def film():
    frames = ORIGINALS / "film"
    blender("models/film.py", frames)
    python("models/film.py", frames)


def site():
    python("site_pictures.py")
    python("site_models.py")
    python("site_history.py")


STEPS = {step.__name__: step for step in (screens, models, pictures, backgrounds, film, site)}

if __name__ == "__main__":
    wanted = sys.argv[1:]
    if "all" in wanted:
        wanted = list(STEPS)
    if not wanted or any(name not in STEPS for name in wanted):
        raise SystemExit(__doc__)
    for name in wanted:
        print("----", name, flush=True)
        STEPS[name]()

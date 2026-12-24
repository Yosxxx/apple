"""Where everything is. Every script asks this file, so a folder only has to be changed here."""
import os
import pathlib
import shutil

TOOLS = pathlib.Path(__file__).resolve().parent
SITE = TOOLS.parent
COLOURS = TOOLS / "colours"                                 # the finishes of each product: these are written by hand

# The big files: models, pictures and backgrounds in full quality. They are not part of the site, and the scripts can make them again.
# Set APPLE_ORIGINALS to use another folder.
ORIGINALS = pathlib.Path(os.environ.get("APPLE_ORIGINALS") or SITE.parent / "apple-originals")
WALLPAPERS = ORIGINALS / "wallpapers"

# Microsoft Edge draws the screens and the scroll page
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def find_blender():
    """Set BLENDER to the program itself, or install Blender in the normal place."""
    if chosen := os.environ.get("BLENDER"):
        return pathlib.Path(chosen)
    installed = sorted(pathlib.Path(r"C:\Program Files\Blender Foundation").glob("Blender */blender.exe"))
    if installed:
        return installed[-1]
    if found := shutil.which("blender"):
        return pathlib.Path(found)
    raise SystemExit("Blender is not installed. Get version 5.2 or newer from https://www.blender.org, or set BLENDER to the path of blender.exe.")

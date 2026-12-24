"""Put the phones of each year together the way the scroll page does, from the single pictures pose-YEAR-0.png, -1.png ...

Usage: make_poses.py [folder of the pictures] [year ...]   (needs Pillow; run it with normal Python after render.py)
Writes pose-YEAR.png (1.5 pixels per stage pixel) and pose-YEAR-phone.png (2 pixels) next to them, and prints where each belongs on its stage.
"""
import json, pathlib, sys
sys.dont_write_bytecode = True
from PIL import Image
from shots import DUO, POSES, YEARS
from paths import ORIGINALS

STAGES = {"": dict(W=1440, H=900, cx=1057, floor=742, midY=430, k=1, scale=1.5), "-phone": dict(W=390, H=844, cx=195, floor=706, midY=540, k=.5, scale=2)}

def together(folder, year):
    found = {}
    for kind, L in STAGES.items():
        s, k = L["scale"], L["k"]
        stage = Image.new("RGBA", (round(L["W"] * s), round(L["H"] * s)))
        for i, q in enumerate(DUO if year == "duo" else POSES[YEARS.index(year)]):
            im = Image.open(folder / f"pose-{year}-{i}.png").convert("RGBA")
            size = round(.204 * q["size"] * k * s)          # shots.py: the picture shows .204 metres
            im = im.resize((size, size), Image.LANCZOS)
            x = L["cx"] + (q["x"] - 1057) * k
            y = L["floor"] + (q["y"] - 742) * k if q["foot"] else L["midY"] + (q["y"] - 430) * k
            stage.alpha_composite(im, (max(0, round(x * s - size / 2)), max(0, round(y * s - size / 2))), (max(0, -round(x * s - size / 2)), max(0, -round(y * s - size / 2))))
        box = stage.getchannel("A").point(lambda a: 255 * (a > 4)).getbbox()
        stage.crop(box).save(folder / f"pose-{year}{kind}.png", optimize=True)
        found[f"pose-{year}{kind}"] = [round(v / s, 2) for v in box]
    return found

if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINALS / "stills"
    print(json.dumps({k: v for y in sys.argv[2:] or [*YEARS, "duo"] for k, v in together(folder, y).items()}, indent=0))

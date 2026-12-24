"""The sizes of every phone, and our own drawings for their screens: wallpapers/history-<phone>.jpg.

Usage: screens.py [year or side model ...]   (needs Pillow)
Sizes are the published ones in millimetres. The screens are our own drawings, no Apple artwork. Blender builds the phones: models/history.py.
"""
import pathlib, sys
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import WALLPAPERS

BLACK, STEEL = "#0b0b0d", "#c9cacc"
# w h d: size. r: corner. eb ef: how round the back and front edges are. screen: w h corner. home: has a home button.
# back: colour of a separate back panel, or None. lenses: x y radius, seen from the back with 0,0 in the middle. bump: camera platform w h corner x y height
PHONES = {
    2007: dict(w=61, h=115, d=11.6, r=9, eb=4.2, ef=1.2, frame="#b9bbbe", metal=.9, back=None, screen=(49.3, 74, .4), home=True, lenses=[(-22, 49, 2.6)], band=26),
    2008: dict(w=62.1, h=115.5, d=12.3, r=10, eb=5, ef=1, frame="#efefec", metal=0, back=None, screen=(49.3, 74, .4), home=True, lenses=[(-22, 49, 2.6)]),
    2009: dict(w=62.1, h=115.5, d=12.3, r=10, eb=5, ef=1, frame="#1b1b1e", metal=0, back=None, screen=(49.3, 74, .4), home=True, lenses=[(-22, 49, 2.8)]),
    2010: dict(w=58.6, h=115.2, d=9.3, r=8.8, eb=.5, ef=.5, frame="#b4b6b9", metal=.95, back="#101012", screen=(49.3, 74, .4), home=True, lenses=[(-21.5, 50, 2.9)], flash=(-15.5, 50, 1.2)),
    2011: dict(w=58.6, h=115.2, d=9.3, r=8.8, eb=.5, ef=.5, frame="#b4b6b9", metal=.95, back="#f1f1ee", screen=(49.3, 74, .4), home=True, lenses=[(-21.5, 50, 3)], flash=(-15.5, 50, 1.2), face="#f3f3f0"),
    2012: dict(w=58.6, h=123.8, d=7.6, r=8.8, eb=.6, ef=.6, frame="#4a4e57", metal=.8, back=None, screen=(49.9, 88.5, .4), home=True, lenses=[(-22, 55, 2.9)], flash=(-15.5, 55, 1.2), strips=(10.5, 9)),
    2013: dict(w=58.6, h=123.8, d=7.6, r=8.8, eb=.6, ef=.6, frame="#d3b98d", metal=.8, back=None, screen=(49.9, 88.5, .4), home=True, lenses=[(-22, 55, 3)], flash=(-15, 55, 1.6), strips=(10.5, 9), strip_colour="#f3f1ec", face="#f3f1ec"),
    2014: dict(w=67, h=138.1, d=6.9, r=10.5, eb=3.1, ef=1.6, frame="#d8c3a1", metal=.8, back=None, screen=(58.5, 104, .4), home=True, lenses=[(-24, 60.5, 3.6)], flash=(-16.5, 60.5, 1.5), lines=True, face="#f1f0ec"),
    2015: dict(w=67.1, h=138.3, d=7.1, r=10.5, eb=3.1, ef=1.6, frame="#dca99f", metal=.8, back=None, screen=(58.5, 104, .4), home=True, lenses=[(-24, 60.5, 3.8)], flash=(-16.3, 60.5, 1.5), lines=True, face="#f4f1ee"),
    2016: dict(w=67.1, h=138.3, d=7.1, r=10.5, eb=3.1, ef=1.6, frame="#1d1d20", metal=.7, back=None, screen=(58.5, 104, .4), home=True, lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6)),
    2017: dict(w=70.9, h=143.6, d=7.7, r=11.5, eb=2.6, ef=2.2, frame="#d5d6d8", metal=.95, back="#ececea", screen=(62.6, 135.4, 8.6), notch=(34, 5.4), bump=(10.8, 25.6, 5.3, -25.4, 54.4, 1.0), lenses=[(-25.4, 61.6, 4.3), (-25.4, 47.2, 4.3)], flash=(-25.4, 54.4, 1.3)),
    2018: dict(w=70.9, h=143.6, d=7.7, r=11.5, eb=2.6, ef=2.2, frame="#d9a873", metal=.95, back="#e6c39f", screen=(62.6, 135.4, 8.6), notch=(34, 5.4), bump=(10.8, 25.6, 5.3, -25.4, 54.4, 1.0), lenses=[(-25.4, 61.6, 4.3), (-25.4, 47.2, 4.3)], flash=(-25.4, 54.4, 1.3)),
    2019: dict(w=75.7, h=150.9, d=8.3, r=13, eb=2.7, ef=2.3, frame="#86bda6", metal=.6, back="#86cbb0", screen=(64.6, 139.8, 9), notch=(35, 5.6), bump=(29, 31, 8.4, -19.6, 56.6, 1.2), lenses=[(-26.4, 63.4, 6), (-26.4, 49.6, 6)], flash=(-13.2, 56.5, 2.1)),
    2020: dict(w=71.5, h=146.7, d=7.4, r=12, eb=.5, ef=.5, frame="#2f4a66", metal=.8, back="#23405e", screen=(64.6, 139.8, 9.6), notch=(34, 5.4), bump=(27.5, 29, 7.8, -18.6, 55.5, 1.2), lenses=[(-25, 62, 5.6), (-25, 49, 5.6)], flash=(-12.6, 55.5, 2)),
    2021: dict(w=71.5, h=146.7, d=7.65, r=12, eb=.5, ef=.5, frame="#e0a49c", metal=.7, back="#f0b4ad", screen=(64.6, 139.8, 9.6), notch=(26.8, 5.6), bump=(28.5, 30, 8, -18.2, 55, 1.4), lenses=[(-25, 62, 6), (-11.6, 48.2, 6)], flash=(-11.4, 62.4, 1.9)),
    2022: dict(w=71.5, h=147.5, d=7.85, r=12.4, eb=.6, ef=.6, frame="#6a5f70", metal=.95, back="#594f61", screen=(65, 141, 10.4), island=(20.5, 6), bump=(35.5, 37, 9.8, -15, 52, 1.6), lenses=[(-23.6, 61.4, 7), (-23.6, 43.6, 7), (-6.6, 52.5, 7)], flash=(-6.6, 64.8, 2)),
    2023: dict(w=70.6, h=146.6, d=8.25, r=12.8, eb=1.7, ef=1.3, frame="#8d877d", metal=.85, back="#77726a", screen=(65.1, 141.1, 11), island=(20.5, 6), bump=(36.5, 38, 10.4, -14.6, 51.2, 2.0), lenses=[(-23.4, 60.8, 7.3), (-23.4, 42.6, 7.3), (-6, 51.7, 7.3)], flash=(-6, 64.6, 2)),
    2024: dict(w=71.6, h=147.6, d=7.8, r=12.8, eb=1.5, ef=1.2, frame="#7f8fdc", metal=.6, back="#909fea", screen=(64.8, 140.6, 10.8), island=(20.5, 6), bump=(15, 30, 7.4, -24.6, 54.6, 1.7), lenses=[(-24.6, 61.8, 5.9), (-24.6, 47.4, 5.9)], flash=(-12.2, 54.6, 1.9), camera=True),
    2025: dict(w=71.5, h=149.6, d=7.95, r=13, eb=1.5, ef=1.2, frame="#a2b18f", metal=.6, back="#b7c5a4", screen=(66.4, 144.3, 11.4), island=(20.5, 6), bump=(15, 30, 7.4, -24.6, 55.6, 1.9), lenses=[(-24.6, 62.8, 6.1), (-24.6, 48.4, 6.1)], flash=(-12.2, 55.6, 1.9), camera=True),
    2026: dict(w=71.9, h=150, d=8.75, r=13.2, eb=2.4, ef=1.4, frame="#66303b", metal=.75, back=None, screen=(66.2, 143.6, 11.4), island=(16, 5.4), bump=(66.4, 36.5, 10.5, 0, 53, 2.2), lenses=[(-22.6, 61.4, 7.2), (-22.6, 44.6, 7.2), (-5.6, 53, 7.2)], flash=(24, 62, 2.2), panel=(60, 92, 9, -18.5), panel_colour="#5b2a35"),
}

# The side models: the smaller, bigger and thinner phones sold next to the yearly one. like: the year whose details they share.
_mini, _plus = dict(w=64.2, h=131.5, r=11, eb=.5, ef=.5, screen=(57.7, 125, 8.8)), dict(w=77.9, h=158.2, r=11.5, screen=(68.5, 121.8, .4), home=True)
_tall = dict(w=77.8, h=160.9, d=7.8, r=13.4, eb=1.5, ef=1.2, screen=(71.2, 154.2, 11.4), island=(20.5, 6))
_pair = dict(bump=(30, 31.5, 8.4, -20.6, 61.3, 1.4), lenses=[(-27.7, 68.6, 6.4), (-13.4, 54, 6.4)], flash=(-13.4, 69, 1.9))
SIDE = {
    "se-2016": dict(like=2013, w=58.6, h=123.8, d=7.6, r=8.8, eb=.6, ef=.6, frame="#dca99f", metal=.8, back=None, screen=(49.9, 88.5, .4), home=True, lenses=[(-22, 55, 3)], flash=(-15, 55, 1.6), strips=(10.5, 9), strip_colour="#f3f1ec", face="#f3f1ec",
                    tiles=(4, "#f3cfc4", "#a77f9c", ["#ffffff", "#ff9d8f", "#8fc4e8", "#ffd58a"])),
    "se-2020": dict(like=2016, w=67.3, h=138.4, d=7.3, r=10.5, eb=2.4, ef=1.8, frame="#a5121f", metal=.6, back="#b3141f", screen=(58.5, 104, .4), home=True, lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6),
                    tiles=(5, "#3a0c18", "#c2413f", ["#f2f2f5", "#ff8a6a", "#ffc65a", "#7fb8f0"])),
    "se-2022": dict(like=2016, w=67.3, h=138.4, d=7.3, r=10.5, eb=2.4, ef=1.8, frame="#d9d2c4", metal=.6, back="#efe8da", screen=(58.5, 104, .4), home=True, lenses=[(-23.6, 60, 4.7)], flash=(-14.8, 60, 1.6),
                    tiles=(5, "#d9b98c", "#4f6f8f", ["#ffffff", "#f39b7a", "#6fc0b4", "#f5d07b"])),
    "e-2025": dict(like=2021, screen=(64.6, 139.8, 9.6), spots=("#141c33", [(.2, .15, .7, "#f0ece2"), (.85, .45, .6, "#7fa6e8"), (.3, .95, .6, "#f2b9a0")])),       # just their screens; their sizes are those of 2021
    "e-2026": dict(like=2021, screen=(64.6, 139.8, 9.6), spots=("#2b1024", [(.15, .2, .7, "#ffc4cf"), (.85, .5, .6, "#f0708f"), (.35, .95, .6, "#8f6ff0")])),
    "mini-2020": dict(_mini, like=2020, d=7.4, frame="#a79fd0", metal=.7, back="#b9b0e4", notch=(34, 5.4), bump=(27.5, 29, 7.8, -14.95, 47.9, 1.2), lenses=[(-21.35, 54.4, 5.6), (-21.35, 41.4, 5.6)], flash=(-8.95, 47.9, 2),
                      spots=("#1a1640", [(.2, .15, .7, "#b9a6ff"), (.85, .5, .6, "#ff9fc8"), (.3, .95, .6, "#5f7cf0")])),
    "mini-2021": dict(_mini, like=2021, d=7.65, frame="#2f5f80", metal=.7, back="#2c5878", notch=(26.8, 5.6), bump=(28.5, 30, 8, -14.55, 47.4, 1.4), lenses=[(-21.35, 54.4, 6), (-7.95, 40.6, 6)], flash=(-7.75, 54.8, 1.9),
                      spots=("#0b2236", [(.15, .2, .7, "#6fc0f0"), (.85, .45, .6, "#2f6fd0"), (.3, .95, .6, "#f0b88a")])),
    "plus-2014": dict(_plus, like=2014, w=77.8, h=158.1, d=7.1, eb=3.1, ef=1.6, frame="#8b8d92", metal=.8, back=None, lenses=[(-29.4, 70.4, 3.6)], flash=(-21.9, 70.4, 1.5), lines=True,
                      tiles=(5, "#2a3f66", "#7f9fc4", ["#ffffff", "#ff9a7a", "#7cd0c0", "#ffd06b"])),
    "plus-2015": dict(_plus, like=2015, d=7.3, eb=3.1, ef=1.6, frame="#d3d4d7", metal=.8, back=None, lenses=[(-29.4, 70.4, 3.8)], flash=(-21.7, 70.4, 1.5), lines=True, face="#f4f3f0",
                      tiles=(5, "#8fb0d8", "#e8c0c8", ["#ffffff", "#ff8fa0", "#5fb8e0", "#ffcf7a"])),
    "plus-2016": dict(_plus, like=2016, d=7.3, eb=3.1, ef=1.6, frame="#dcc6a0", metal=.8, back=None, bump=(25, 11.4, 5.5, -23.2, 69.2, 1.1), lenses=[(-30, 69.2, 4.3), (-16.6, 69.2, 4.3)], flash=(-6.6, 69.2, 1.6), face="#f4f1ea",
                      tiles=(5, "#f0d3a0", "#b0705f", ["#ffffff", "#ff8a6f", "#6fc4c0", "#ffe08a"])),
    "plus-2017": dict(_plus, like=2016, w=78.1, h=158.4, d=7.5, eb=2.4, ef=1.8, frame="#d5d6d8", metal=.8, back="#f0efec", bump=(25, 11.4, 5.5, -23.2, 69.2, 1.1), lenses=[(-30, 69.2, 4.3), (-16.6, 69.2, 4.3)], flash=(-6.6, 69.2, 1.6), face="#f4f3f0",
                      tiles=(5, "#1f2f6f", "#e0708f", ["#ffffff", "#ffb06b", "#7fd0e8", "#c79bf0"])),
    "plus-2022": dict(_pair, like=2021, w=78.1, h=160.8, d=7.8, r=13, eb=.5, ef=.5, frame="#e6cf6a", metal=.7, back="#f3dd78", screen=(71.2, 154, 10.6), notch=(26.8, 5.6),
                      spots=("#2a2208", [(.2, .15, .7, "#ffe27a"), (.85, .5, .6, "#ff9f5a"), (.3, .95, .6, "#6fb0a0")])),
    "plus-2023": dict(_tall, **_pair, like=2023, frame="#aebfc8", metal=.6, back="#c9dae2",
                      spots=("#10222c", [(.2, .15, .7, "#b8dcea"), (.85, .45, .6, "#5f9fd0"), (.3, .95, .6, "#f0c8c0")])),
    "plus-2024": dict(_tall, like=2024, frame="#e08fbc", metal=.6, back="#f2a6d0", bump=(15, 30, 7.4, -27.7, 61.2, 1.7), lenses=[(-27.7, 68.4, 5.9), (-27.7, 54, 5.9)], flash=(-15.3, 61.2, 1.9), camera=True,
                      spots=("#2c0f2a", [(.2, .15, .6, "#ff9fd8"), (.85, .4, .6, "#ff7f8f"), (.4, .95, .7, "#8f5ff0")])),
    "air-2025": dict(like=2025, w=74.7, h=156.2, d=5.64, r=13.2, eb=1.1, ef=.9, frame="#b9cedb", metal=.9, back="#c9dfec", screen=(69.6, 151.1, 11.6), island=(20.5, 6), bump=(66.5, 21, 10.2, 0, 64.2, 2.6), lenses=[(-22.6, 64.2, 7.4)], flash=(23.4, 64.2, 2.1), camera=True,
                     spots=("#0e2233", [(.2, .1, .7, "#cfe8f7"), (.85, .45, .6, "#6fb4e8"), (.3, .95, .7, "#e8d8f0")])),
}

def screen(year, p):
    """Our own picture for each screen: plain tiles for the home button years, soft colour after that."""
    k = 12
    w, h = round(p["screen"][0] * k), round(p["screen"][1] * k)
    if year == 2026:
        return WALLPAPERS / "iphone-burgundy.jpg"
    if "tiles" in p or year in range(2007, 2017):
        rows, top, bottom, tints = p.get("tiles") or {2008: (3, "#0a0a0d", "#1a1a20", ["#8aa8c6", "#9fbf8f", "#d3a36c", "#c5c9ce"]), 2009: (3, "#06070a", "#14161c", ["#5c8fc4", "#a7b9c9", "#cf8a63", "#8fb58a"]), 2011: (3, "#2b2342", "#0d0b18", ["#a58fd6", "#7fb0d8", "#dcb98a", "#cf8fae"]),
                                    2013: (4, "#e9cfa0", "#7fb3cf", ["#ffffff", "#5ac0f0", "#ffb04d", "#6fd58c"]), 2015: (5, "#f0b9b0", "#7a4b6a", ["#ffffff", "#ff8f8a", "#8ad0d8", "#ffd58a"]), 2016: (5, "#0f1826", "#5c2036", ["#f2f2f5", "#4fb3ff", "#ff6f6a", "#ffc65a"]),
                                    2007: (3, "#08090b", "#15171b", ["#6f8fae", "#8fa6b8", "#a9b3ba", "#5f7f9d"]), 2010: (3, "#1b2a3a", "#0a1018", ["#7fa3c4", "#d1b27a", "#9fb58c", "#c08a7b"]),
                                    2012: (4, "#1c3d5c", "#5d8fb0", ["#e6ecf0", "#f0c987", "#8fc0a4", "#e08d79"]), 2014: (5, "#e7d4c0", "#8fa9c4", ["#ffffff", "#f39b8a", "#7cc4b8", "#f5c96b"])}[year]
        im = Image.linear_gradient("L").resize((w, h))
        im = Image.merge("RGB", [im.point([round(int(top[i:i + 2], 16) * (1 - v / 255) + int(bottom[i:i + 2], 16) * v / 255) for v in range(256)]) for i in (1, 3, 5)])
        big = im.resize((w * 2, h * 2))
        pen, step, size = ImageDraw.Draw(big), w * 2 / 4.3, w * 2 / 4.3 * .72
        dock = h * 2 - step * 1.12
        pen.rectangle((0, dock, w * 2, h * 2), fill=tuple(round(c * .8 + 30) for c in big.getpixel((4, h * 2 - 4))))
        for row in range(rows + 1):
            y = h * .13 + row * step * 1.17 if row < rows else dock + step * .2
            for col in range(4):
                x = w * 2 / 2 + (col - 1.5) * step
                pen.rounded_rectangle((x - size / 2, y, x + size / 2, y + size), size * .22, fill=tints[(col * (1 if row % 2 else 3) + row * 2 + row // 2) % 4])
        im = big.resize((w, h), Image.LANCZOS)
    else:
        spots = p.get("spots") or {2018: ("#140d1c", [(.5, .3, .7, "#f0a35c"), (.8, .65, .6, "#c2507c"), (.2, .8, .7, "#3f55b8")]),
                 2019: ("#10242a", [(.2, .2, .7, "#8fe0c4"), (.85, .45, .6, "#f0b8d8"), (.4, .95, .6, "#4f8fd0")]),
                 2021: ("#1a1230", [(.15, .2, .7, "#ff9fb0"), (.85, .45, .6, "#5b7cf0"), (.3, .95, .6, "#f0c79a")]),
                 2024: ("#0f1034", [(.2, .15, .6, "#7f8cff"), (.85, .4, .6, "#ff8fc0"), (.4, .95, .7, "#4a5fe8")]),
                 2025: ("#0d2a2c", [(.2, .15, .7, "#a8d8b0"), (.85, .5, .6, "#4fb0c8"), (.3, .95, .6, "#e8e0a0")]),
                 2017: ("#101a3c", [(.2, .15, .55, "#ff7a59"), (.85, .4, .6, "#c23fa0"), (.3, .8, .7, "#2f6fe0")]),
                 2020: ("#0d2338", [(.1, .2, .7, "#1f6fa8"), (.9, .55, .55, "#e79a6a"), (.35, .95, .6, "#123f6b")]),
                 2023: ("#15161a", [(.15, .25, .6, "#8d8a86"), (.8, .5, .6, "#3f5870"), (.35, .95, .6, "#b3a48c")]),
                 2022: ("#09060f", [(.3, .1, .6, "#d58cf0"), (.75, .3, .45, "#5b2bc4"), (.6, .95, .6, "#9cc4dc")])}[year]
        base, small = [int(spots[0][i:i + 2], 16) for i in (1, 3, 5)], Image.new("RGB", (90, 195))
        for y in range(195):
            for x in range(90):
                c = base
                for sx, sy, reach, tint in spots[1]:
                    q = max(0, 1 - (((x / 90 - sx) ** 2 + ((y / 195 - sy) * 2.17) ** 2) ** .5 / (reach * 1.5))) ** 1.6
                    c = [a + (int(tint[i:i + 2], 16) - a) * q for a, i in zip(c, (1, 3, 5))]
                small.putpixel((x, y), tuple(round(v) for v in c))
        im = small.resize((w, h), Image.BICUBIC)
    path = WALLPAPERS / f"history-{year}.jpg"
    im.save(path, quality=92, subsampling=0)
    return path

if __name__ == "__main__":
    WALLPAPERS.mkdir(parents=True, exist_ok=True)
    phones = {**PHONES, **SIDE}
    names = [int(a) if a.isdigit() else a for a in sys.argv[1:]] or list(phones)
    for name in names:
        if name != 2026:                                    # its screen is one of the iPhone pictures of preview/add_wallpaper.py
            print("drawn", screen(name, phones[name]).name)

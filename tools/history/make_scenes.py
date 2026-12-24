"""Build the scroll preview of the phone history and the scene pictures for the design.

Usage: make_scenes.py [picture ...]   writes history-preview.html and stills/scene-*.jpg, pose-*.png, morph-*.jpg
Needs Pillow, Microsoft Edge, and the models in history, all in the folder of the originals (paths.py).

The 2023 stage shows two Resident Evil 4 wallpapers. They belong to Capcom and are for a private copy only.
Before sharing or publishing, run it with --own: 2023 then uses our own village. All other artwork is our own.
"""
import base64, io, json, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import EDGE, ORIGINALS, TOOLS, WALLPAPERS
sys.path.insert(0, str(TOOLS / "preview"))
from add_wallpaper import SCREENS, strokes
from screens import PHONES
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageChops, ImageFilter

STILLS, PAGE = ORIGINALS / "stills", ORIGINALS / "history-preview.html"
ERAS = [
    dict(year="2007", model="iPhone", event="9 January 2007. Steve Jobs at Macworld, San Francisco.", line="The first one. A screen you touch, and a single button below it.", note="No App Store yet. It opened a year later, with 500 apps."),
    dict(year="2008", model="iPhone 3G", event="9 June 2008. Steve Jobs at WWDC, San Francisco.", line="A curved plastic back, in black or white, and faster internet.", note="The surprise: $199 with a contract. The first iPhone had started at $499."),
    dict(year="2009", model="iPhone 3GS", event="8 June 2009. Phil Schiller at WWDC, San Francisco.", line="The same shape outside. The S stood for speed.", note="The first iPhone that could film video."),
    dict(year="2010", model="iPhone 4", event="7 June 2010. Steve Jobs at WWDC, San Francisco.", line="Glass on both sides, held by a flat steel band.", note="The surprise: a test phone was left in a bar and leaked before the show."),
    dict(year="2011", model="iPhone 4S", event="4 October 2011. Tim Cook in Cupertino.", line="The same glass and steel, with a much better camera.", note="Siri arrived: you could ask your phone a question."),
    dict(year="2012", model="iPhone 5", event="12 September 2012. Tim Cook and Phil Schiller, San Francisco.", line="Taller and thinner, with room for another row of apps.", note="The small Lightning plug replaced the wide 30-pin one."),
    dict(year="2013", model="iPhone 5s", event="10 September 2013. Tim Cook in Cupertino.", line="The first one in gold, with a fingerprint reader in the button.", note="Touch ID arrived. Next to it came the iPhone 5c, in five bright colours."),
    dict(year="2014", model="iPhone 6", event="9 September 2014. Tim Cook in Cupertino.", line="Rounded edges and a much bigger screen.", note="Apple Pay arrived. So did a surprise: a free U2 album for every iTunes user."),
    dict(year="2015", model="iPhone 6s", event="9 September 2015. Tim Cook in San Francisco.", line="Now in rose gold, with a screen that feels how hard you press.", note="Live Photos arrived: pictures that move when you press them."),
    dict(year="2016", model="iPhone 7", event="7 September 2016. Tim Cook in San Francisco.", line="The headphone jack is gone, and a splash of water does no harm.", note="The surprise: Nintendo’s Shigeru Miyamoto came on stage with a new Mario game."),
    dict(year="2017", model="iPhone X", event="12 September 2017. Tim Cook at the new Steve Jobs Theater, ten years on.", line="The button is gone. The screen fills the front, up to a notch.", note="Face ID arrived: your face unlocks the phone."),
    dict(year="2018", model="iPhone XS", event="12 September 2018. Tim Cook at the Steve Jobs Theater.", line="The shape of the iPhone\u00a0X, faster and now in gold.", note="Two phone numbers in one phone, the second without a plastic card."),
    dict(year="2019", model="iPhone 11", event="10 September 2019. Tim Cook at the Steve Jobs Theater.", line="Two cameras in a square, and six soft colours.", note="Night mode arrived. The surprise: it cost $50 less than the iPhone XR."),
    dict(year="2020", model="iPhone 12", event="13 October 2020. Tim Cook, on film, with no audience.", line="The flat sides come back, this time in aluminium.", note="The first iPhone with 5G. The surprise: no charger in the box."),
    dict(year="2021", model="iPhone 13", event="14 September 2021. Tim Cook, on film.", line="A narrower notch, and cameras set corner to corner.", note="Cinematic mode arrived: video that shifts its focus by itself."),
    dict(year="2022", model="iPhone 14 Pro", event="7 September 2022. Tim Cook at Apple Park.", line="The notch shrinks to a small island in the screen.", note="It can notice a car crash, and call for help by satellite."),
    dict(year="2023", model="iPhone 15 Pro", event="12 September 2023. Tim Cook at Apple Park.", line="Softer titanium edges, and USB-C at the bottom.", note="Big console games arrived. Resident\u00a0Evil\u00a04 followed in December.", glb="2023-game"),
    dict(year="2024", model="iPhone 16", event="9 September 2024. Tim Cook at Apple Park.", line="A button just for the camera, and two lenses in a tall pill.", note="The surprise: Apple Intelligence was the headline, but it came weeks later."),
    dict(year="2025", model="iPhone 17", event="9 September 2025. Tim Cook at Apple Park.", line="A bigger, smoother screen with a thinner edge around it.", note="Liquid Glass arrived: buttons and menus that bend the light like real glass."),
    dict(year="2026", model="iPhone 18 Pro", event="9 September 2026. John Ternus, Apple's new chief executive.", line="Today's phone. The cameras sit in a bar across the back.", note="The surprise: iPhone Duo, Apple's first to fold."),
]

# a quiet moment between two phones; "after" is the phone before it, counted from 0
PAUSE = dict(after=4, event="5 October 2011, the day after the iPhone 4S.", year="1955–2011", model="Steve Jobs", line="The iPhone 4 was the last iPhone he introduced on stage.", note="Tim Cook had become chief executive six weeks before.")

ART = WALLPAPERS / "scene-2023-art.jpg"          # the borrowed background; the phone's screen is in 2023-art.glb
SPIN = dict(event="9 September 2026. John Ternus, Apple's new chief executive.", year="2026", model="iPhone Duo", line="The first iPhone that folds. Open it for a screen like a small tablet.", note="The surprise: open, it is only 5.2\u00a0mm thin.")
FAMILY = [("SE", "A newer chip in an older body.", [("se-2016", "iPhone SE"), ("se-2020", "iPhone SE"), ("se-2022", "iPhone SE")]),
          ("e", "The simple one, for less.", [("e-2025", "iPhone 16e"), ("e-2026", "iPhone 17e")]),
          ("mini", "The same phone, made small.", [("mini-2020", "iPhone 12 mini"), ("mini-2021", "iPhone 13 mini")]),
          ("Air", "One camera, 5.6\u00a0mm thin.", [("air-2025", "iPhone Air")]),
          ("Plus", "Bigger screens, up to 6.7 inches.", [("plus-2014", "iPhone 6 Plus"), ("plus-2015", "iPhone 6s Plus"), ("plus-2016", "iPhone 7 Plus"), ("plus-2017", "iPhone 8 Plus"), ("plus-2022", "iPhone 14 Plus"), ("plus-2023", "iPhone 15 Plus"), ("plus-2024", "iPhone 16 Plus")]),
          ("Duo", "The first that folds.", [("duo-2026", "iPhone Duo")])]
OWN = "--own" in sys.argv or not ART.exists()
if not OWN:
    next(e for e in ERAS if e["year"] == "2023")["glb"] = "2023-art"

YEARS = [e["year"] for e in ERAS]
GLOW = {}                                                   # year: how much the brightest parts shine into their surroundings, 0 to 1

def finish(png):
    """the last touch on a rendered background, then a small file for the page"""
    small = png.with_suffix(".webp")
    if not small.exists() or small.stat().st_mtime < max(png.stat().st_mtime, pathlib.Path(__file__).stat().st_mtime):
        im = Image.open(png).convert("RGB")
        if glow := GLOW.get(png.stem[:4]):
            light = im.resize((im.width // 4, im.height // 4)).point([max(0, v - 110) * 255 // 145 for v in range(256)] * 3)
            for size in (6, 24):
                shine = light.filter(ImageFilter.GaussianBlur(size)).resize(im.size, Image.BICUBIC).point(lambda v: v * glow)
                im = ImageChops.screen(im, shine)
        im.save(small, quality=86, method=5)
    return small

def backgrounds():
    """the pictures made by backgrounds/render_backgrounds.py; years without one are still painted by scenes.html"""
    found = {}
    pngs = sorted(p for p in (ORIGINALS / "backgrounds").glob("*-*.png") if p.stem.split("-")[0] in ("duo", *YEARS))
    with ThreadPoolExecutor(4) as pool:
        for png, small in zip(pngs, pool.map(finish, pngs)):
            year, kind = png.stem.split("-")
            found.setdefault(year, {})[kind] = "data:image/webp;base64," + base64.b64encode(small.read_bytes()).decode()
    return found

def card(name, year, model):
    """one phone of a lineup, cut to its outline; all lineup pictures share one scale: 800 pixels are 132 on the page"""
    im = Image.open(STILLS / f"{name}-front.png").convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox())
    w, h = im.width * .165, im.height * .165
    out = io.BytesIO(); im.resize((round(w * 2), round(h * 2)), Image.LANCZOS).save(out, "WEBP", quality=84, method=5)
    return dict(year=year, model=model, w=round(w, 1), h=round(h, 1), src="data:image/webp;base64," + base64.b64encode(out.getvalue()).decode())

def lineups():
    return dict(years=dict(title="One iPhone for every year", text="The phone that changed the most each year, all at the same scale.", groups=[dict(name="", phones=[card(f"history-{e['year']}", e["year"], e["model"]) for e in ERAS])]),
                spin=dict(title="The spin-offs", text="Smaller, bigger, thinner or folding. Sixteen phones, all at the same scale.", groups=[dict(name=n, text=t, phones=[card("side-" + f, f[-4:], m) for f, m in ps]) for n, t, ps in FAMILY]))

def shoot(job):
    name, layout, query, scale = job
    clear = "only=phones" in query                          # just the phones, cut out
    size = "500,844" if layout == "phone" else "1692,900" if name == "game" else "1440,900"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        png = pathlib.Path(tmp) / "shot.png"
        subprocess.run([EDGE, "--headless=new", f"--user-data-dir={tmp}/profile", "--no-first-run", "--hide-scrollbars", f"--force-device-scale-factor={scale}", f"--window-size={size}", *(["--default-background-color=00000000"] if clear else []),
                        "--virtual-time-budget=9000", f"--screenshot={png}", f"{PAGE.as_uri()}#layout={layout}&{query}"], check=True, capture_output=True, timeout=50)
        # Edge will not open a window as narrow as a phone, so cut the picture to size
        w, h = (390, 844) if layout == "phone" else (1692, 781) if name == "game" else (1440, 900)
        im = Image.open(png).crop((0, 0, round(w * scale), round(h * scale)))
        if clear:
            im = im.convert("RGBA")
            box = im.getbbox()
            im.crop(box).save(STILLS / f"{name}.png", optimize=True)
            return f"{name} at {[round(v / scale, 2) for v in box]}"
        if name == "game":                                  # what is on the screen of the 2023 phone, turned to fit it
            im.convert("RGB").transpose(Image.ROTATE_270).save(WALLPAPERS / "history-2023-game.jpg", quality=90, subsampling=0)
            return name
        im.convert("RGB").save(STILLS / f"{name}.jpg", quality=90, subsampling=0)
    return name

def main(only):
    page = (pathlib.Path(__file__).parent / "scenes.html").read_text(encoding="utf-8")
    phones = [dict(glb=base64.b64encode((ORIGINALS / f"history/{e.get('glb', e['year'])}.glb").read_bytes()).decode()) for e in ERAS]
    for e in ERAS:                                          # half sizes in metres: width, height, corner, depth
        p = PHONES[int(e["year"])]
        (sw, sh, sr), d = p["screen"], p["d"] / 2000
        e["body"], e["screen"] = [p["w"] / 2000, p["h"] / 2000, p["r"] / 1000, d], [sw / 2000, sh / 2000, sr / 1000, d]
    ribbon = [[[round(v, 4) for v in point] for point in line] for _, line in strokes(SCREENS["macbook"])]
    for mark, value in (("/*PHONES*/[]", phones), ("/*RIBBON*/[]", ribbon), ("/*ERAS*/[]", ERAS), ("/*PAUSE*/null", PAUSE), ("/*SPIN*/null", dict(SPIN, glb=base64.b64encode((ORIGINALS / "duo.glb").read_bytes()).decode())), ("/*LINEUP*/null", lineups()), ("/*BACK*/{}", backgrounds()), ('/*ART*/""', "" if OWN else "data:image/jpeg;base64," + base64.b64encode(ART.read_bytes()).decode())):
        assert page.count(mark) == 1, mark
        page = page.replace(mark, json.dumps(value).replace("</", "<\\/"))
    if not PAGE.exists() or PAGE.read_text(encoding="utf-8") != page:      # so two runs can go side by side
        PAGE.write_text(page, encoding="utf-8", newline="\n")
    print(PAGE.name, f"{PAGE.stat().st_size:,} bytes")
    jobs = [(f"scene-{e['year']}", "desktop", f"still={i}&only=scene", 1.5) for i, e in enumerate(ERAS)]
    jobs += [(f"scene-{e['year']}-phone", "phone", f"still={i}&only=scene", 2) for i, e in enumerate(ERAS)]
    jobs += [(f"pose-{e['year']}", "desktop", f"still={i}&only=phones", 1.5) for i, e in enumerate(ERAS)]
    jobs += [(f"pose-{e['year']}-phone", "phone", f"still={i}&only=phones", 2) for i, e in enumerate(ERAS)]
    jobs += [(f"full-{e['year']}", "desktop", f"still={i}", 1) for i, e in enumerate(ERAS)]
    jobs += [(f"morph-{a['year']}-{k}", "desktop", f"still={i + t}", 1.5) for i, a in enumerate(ERAS[:-1]) for k, t in enumerate((0, .4, .5, .6), 1)]
    jobs += [(f"morph-{a['year']}-3-phone", "phone", f"still={i + .5}", 2) for i, a in enumerate(ERAS[:-1])]
    jobs += [("pause", "desktop", "still=pause", 1.5), ("pause-phone", "phone", "still=pause", 2)]
    jobs += [("game", "desktop", "still=0&only=game", 1)]
    jobs = [j for j in jobs if not only or j[0] in only]
    with ThreadPoolExecutor(6) as pool:
        print(*pool.map(shoot, jobs))

if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a != "--own"])

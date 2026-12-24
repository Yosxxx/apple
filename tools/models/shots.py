"""Every picture of the products: which model, from where, how big. Lengths are metres, angles radians.

box: output pixels. half: half the visible width at the target. dist: camera distance (small = more perspective).
yaw 0 looks at the back of a phone and the front of a laptop. fit: move and zoom the camera until the product fills the box.
"""
import math, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import TOOLS
PI = math.pi
def _glance(rig):
    """a big soft lamp close to the camera, up on the left: seen from straight above, flat metal would only mirror the plain room"""
    import studio
    studio.softbox(rig, (-.85, .75, 1.9), 1.9, 1.5, 1.5, fade=.5)

SHOTS = {
    "macbook-front": dict(model="macbook", box=(2080, 1096), pitch=.10, dist=1.0, target=(0, .105, 0), half=.27, fit="bottom"),
    # the first picture of the page: shut. Its numbers are the first frame of the live laptop (src/scripts/three/macbook.ts)
    "macbook-shut": dict(model="macbook", box=(2080, 1096), pitch=.5, dist=1.0, target=(0, .105, 0), half=.22555, lid=1.8326, slide=(0, -.13017)),
    "macbook-keyboard": dict(model="macbook", box=(2528, 1361), pitch=PI / 2, dist=2.4, target=(0, .011, -.0222), half=.149, hide="lid", lights=_glance),      # straight from above; the same numbers are in src/scripts/three/keyboard.ts
    "iphone-back": dict(model="iphone", box=(1582, 3224), dist=2.5, half=.04, fit="middle"),
    "iphone-front": dict(model="iphone", box=(1582, 3224), yaw=PI, dist=2.5, half=.04, fit="middle"),
    "iphone-camera": dict(model="iphone", box=(1600, 1600), dist=2.5, target=(-.0135, .053, 0), half=.0205),
    "airpods-pair": dict(model="airpods", box=(1144, 988), pitch=.10, dist=.6, target=(-.037, .0155, 0), half=.035, hide="case lid", turn={"bud_left": .4, "bud_right": -.4}, nudge={"bud_left": .003, "bud_right": -.003}, fit="middle"),
    "airpods-case": dict(model="airpods", box=(1280, 960), pitch=.10, dist=.6, target=(.034, .0226, 0), half=.036, hide="bud_left bud_right", fit="middle"),
}
for _i, _name in enumerate(["black", "silver", "glacier"], 1):       # the phone in its other finishes
    for _side in ("back", "front"):
        SHOTS[f"iphone-{_side}-{_name}"] = dict(SHOTS["iphone-" + _side], finish=_i)

# Steps of the scroll animations: one fixed frame per animation, so nothing jumps between steps. lid: how far it is closed.
_lid = dict(model="macbook", box=(1320, 900), pitch=.10, dist=1.0, target=(0, .1, 0), half=.21)
_turn = dict(model="iphone", box=(1320, 900), pitch=.04, dist=.9, half=.125)
_buds = {k: v for k, v in SHOTS["airpods-pair"].items() if k != "fit"} | dict(box=(1320, 900), half=.048)
SHOTS.update({
    "motion-lid-1": dict(_lid, lid=1.8326), "motion-lid-2": dict(_lid, lid=.9), "motion-lid-3": _lid,
    "motion-keys-2": dict(_lid, pitch=.6, target=(0, .05, -.01), half=.185),
    "motion-keys-3": dict(model="macbook", box=(1320, 900), pitch=1.12, dist=1.2, target=(0, .011, -.011), half=.149),
    "motion-turn-1": dict(_turn, yaw=0), "motion-turn-2": dict(_turn, yaw=2.1), "motion-turn-3": dict(_turn, yaw=PI),
    "motion-lens-2": dict(_turn, yaw=0, pitch=0, dist=2.5, target=(-.007, .03, 0), half=.062),
    "motion-lens-3": dict(SHOTS["iphone-camera"], box=(1320, 900), half=.029),
    "motion-buds-1": _buds,
    "motion-buds-2": dict(_buds, nudge={"bud_left": -.008, "bud_right": .008}, turn={"bud_left": .8, "bud_right": -.8}),
    "motion-buds-3": dict(_buds, nudge={}),
})

# the phone history: all at one scale, so the sizes compare, but each turned its own way
_turned = {"2007": -.5, "2010": .72, "2012": -.28, "2014": .5, "2017": -.36, "2020": .34, "2022": -.42, "2023": .38, "2026": .6,
           "2008": .55, "2009": -.4, "2011": .32, "2013": -.55, "2015": .42, "2016": -.34, "2018": .5, "2019": -.46, "2021": .36, "2024": -.5, "2025": .4}
for _year, _yaw in _turned.items():
    for _side, _turn_by in (("front", PI + _yaw), ("back", _yaw), ("side", PI * .56)):
        if _side != "side" or _year in ("2007", "2010"):
            SHOTS[f"history-{_year}-{_side}"] = dict(model=_year, box=(800, 1640), yaw=_turn_by, dist=2.5, half=.0385)
# the side models, at the same scale; the bigger box holds the Plus phones
_side_turned = {"se-2016": -.45, "se-2020": .42, "se-2022": -.36, "e-2025": .38, "e-2026": -.4, "mini-2020": .46, "mini-2021": -.42, "plus-2014": .4, "plus-2015": -.44, "plus-2016": .36, "plus-2017": -.4, "plus-2022": .44, "plus-2023": -.36, "plus-2024": .4, "air-2025": -.62}
for _name, _yaw in _side_turned.items():
    for _side, _turn_by in (("front", PI + _yaw), ("back", _yaw)):
        SHOTS[f"side-{_name}-{_side}"] = dict(model=_name, box=(880, 1760), yaw=_turn_by, dist=2.5, half=.04235)

# the folding phone, in both finishes: half open from the inside, and closed from both sides
_fold = 0.72
for _i, _name in enumerate(["", "-night"]):
    SHOTS["duo-open" + _name] = dict(model="duo", finish=_i, box=(1760, 1240), yaw=PI + _fold / 2 + .16, pitch=.1, dist=.75, half=.09, turn={"cover": _fold}, hide="spine", fit="middle")
    _shut = dict(model="duo", finish=_i, box=(1000, 1360), pitch=.04, dist=1.2, half=.05, turn={"cover": PI}, fit="middle")
    SHOTS["duo-back" + _name] = dict(_shut, yaw=.42)
    SHOTS["duo-front" + _name] = dict(_shut, yaw=PI + .42)
# the folding, step by step: closed, half way, open
for _k, (_f, _yaw, _x) in enumerate(((PI, PI + .42, -.0412), (1.75, PI + 1.12, -.022), (.3, PI + .3, 0)), 1):
    for _i, _name in enumerate(["", "-night"]):
        SHOTS[f"motion-duo-{_k}{_name}"] = dict(model="duo", finish=_i, box=(1320, 900), yaw=_yaw, pitch=.08, dist=.9, target=(_x, 0, 0 if _k == 3 else -.012 if _k == 2 else -.003), half=.108, turn={"cover": _f}, hide="spine" if _k > 1 else "",
                                             shift={"cover": (-.45 * math.sin(_f), .45 * (math.cos(_f) - 1), 0) if _k > 1 else (0, 0, 0)})   # half open it turns on the screen itself, so the fold stays shut
for _side, _yaw in (("front", PI + .3), ("back", .3)):      # in the lineup of the history
    SHOTS["side-duo-2026-" + _side] = dict(model="duo", box=(880, 1760), yaw=_yaw, dist=2.5, target=(-.0412, 0, -.00305), half=.04235, turn={"cover": PI})

# the poses of the scroll page, one picture per phone; make_poses.py puts them together. rim: the colour of the light from behind
_page = (TOOLS / "history/scenes.html").read_text(encoding="utf-8")
at3 = lambda x, y, size, turn, tip=0, roll=0, foot=0: dict(x=x, y=y, size=size, turn=turn, tip=tip, roll=roll, foot=foot)
_block = _page[_page.index("const POSES=[") + 12:_page.index("const RIM=")]
POSES = [[at3(*(eval(v, {"PI": PI}) for v in c.split(","))) for c in re.findall(r"at3\(([^)]*)\)", row)] for row in _block.splitlines() if "at3(" in row]
RIM = eval(re.search(r"const RIM=(\[.*?\]\]);", _page)[1])
YEARS = [str(y) for y in range(2007, 2027)]
assert len(POSES) == len(RIM) == len(YEARS)
POSE_HALF = .102                                           # metres shown either side of the middle of the phone
for _year, _set, _rim in zip(YEARS, POSES, RIM):
    for _k, _q in enumerate(_set):
        SHOTS[f"pose-{_year}-{_k}"] = dict(model=_year, box=(round(POSE_HALF * 2 * _q["size"] * 1.5),) * 2, pose=(_q["turn"] + PI, _q["tip"], _q["roll"]), dist=.62, half=POSE_HALF, rig="stage", rim=_rim)
# the folding phone on its own stage, the first of the spin-offs: closed with its back to you, and half open; make_poses.py duo puts them together
DUO = [at3(1262, 246, 2900, .42, .08, -.2), at3(1000, 520, 3850, PI - .55, 0, 0, 1)]
for _k, (_q, _f) in enumerate(zip(DUO, (PI, .78))):
    SHOTS[f"pose-duo-{_k}"] = dict(model="duo", box=(round(POSE_HALF * 2 * _q["size"] * 1.5),) * 2, pose=(_q["turn"], _q["tip"], _q["roll"]), dist=.62, half=POSE_HALF, rig="stage", rim=[1., .62, .5],
                                   turn={"cover": _f}, hide="spine" if _k else "", shift={"cover": (-.45 * math.sin(_f), .45 * (math.cos(_f) - 1), 0) if _k else (0, 0, 0)})

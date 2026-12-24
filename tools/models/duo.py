"""The folding phone: two thin halves on a hinge, like a book. Built open and flat; the group "cover" turns to close it.

Outside (-Y): the back with the cameras on the left half, the outer screen on the right half. Inside (+Y): one big screen.
Turn "cover" by 0 (flat) to pi (closed). "spine" is the hinge cover, only to be seen when it is closed.
Sizes are the published ones: 164.6 x 117.8 x 5.2 mm open, 84.1 x 117.8 x 11.3 closed.
"""
import studio
from studio import *
from lens import lens, flash

W, H, D, R = 164.6, 117.8, 5.2, 15.5
G, GAP = D / 2, fine(.45, 0)                                # half the thickness; the halves close with .9 mm between them
MEET = fine(-.3, 0)                                         # the cover reaches over the hinge a little, so no light shows through the fold

def half(ob, side, start=.12):
    """keep only the left (-1) or right (1) part of a shape that was made for the whole open phone"""
    return cut(ob, box("keep", (100, 60, 200), (side * (50 + start), 0, 0)), how="INTERSECT")

def plate(name, w, h, r, y0, y1, side, back=0, front=0, start=.12):
    return half(slab(name, w, h, r, y0, y1, back, front, flow=.7), side, start)

def build(model):
    group("body"); group("cover", (0, G + GAP, 0)); group("spine")
    metal = shader("frame", tone("frame", "#dcd6ca"), 1, .16, web=(.9, .2))
    black, glass = dark("openings"), face_glass("glass")
    pictures = WALLPAPERS
    inside = screen("display", pictures / studio.FINISH.get("screen", "duo-day.jpg"))
    for side, name in ((-1, "body"), (1, "cover")):
        ob = plate(f"frame_{name}", W, H, R, -G, G, side, (1.5, 1.3), (1.1, .9), start=.12 if side < 0 else MEET + .02)
        part(soften(ob, .22, angle=50), metal, name)
        part(plate(f"inner_glass_{name}", W - 2.6, H - 2.6, R - 1.3, G - .4, G + .03, side, 0, .12, start=.02 if side < 0 else MEET), glass, name)
        display = lay_picture(slab(f"display_{name}", 157.7, 110.9, R - 4.2, G, G + (.05 if not WEB else .08), flow=.7))
        part(half(display, side, 0 if side < 0 else MEET), inside, name)
    # the back, with a raised bar for the cameras
    back = satin_glass("back", tone("back", "#eeece7"), .3)
    part(plate("back", W - 2.8, H - 2.8, R - 1.4, -G - .03, -G + .5, -1, .14, start=1.3), back, "body")
    x0, x1, z0, up = -79.6, -3.6, 43.2, 2.1
    bar = slab("bar", x1 - x0, 25.5, 11.5, -G - up, -G + .3, .9, 0, .5, at=((x0 + x1) / 2, z0))
    part(bar, shader("bar", tone("bar", "#e4e0d8"), 0, .3, {"Coat Weight": .5, "Coat Roughness": .15}, web=(0, .3)), "body")
    ring = steel("lens_ring", tone("lens_ring", "#d8d3c8"), .13)
    for k, x in enumerate((-67.4, -49.6)):
        lens(f"lens_{k}", x, z0, 7.7, -G - up, ring, 1.2, group="body", tint=k)
    flash("flash", -35.2, z0 + 3.6, 2.2, -G - up, group="body")
    part(revolve("mic", [(0, .02), (.5, .02), (.5, -.2), (0, -.2)], at=(-35.2, -G - up, z0 - 4.4)), black, "body")
    # the outer screen: square corners at the hinge, round ones at the outer edge
    part(plate("outer_glass", W - 2.6, H - 2.6, R - 1.3, -G - .03, -G + .4, 1, .12, start=1.0), glass, "cover")
    outer = half(slab("outer_display", 160.6, 112.3, R - 3.3, -G - (.05 if not WEB else .08), -G, flow=.7), 1, 3.1)
    part(lay_picture(outer, mirror=False), screen("outer_display", pictures / studio.FINISH.get("cover", "duo-cover-day.jpg")), "cover")
    part(revolve("camera_hole", [(0, .09), (2.9, .09), (2.9, 0), (0, 0)], at=(73.4, -G - .02, 49.0)), glass, "cover")
    part(revolve("camera_glass", [(0, .13), (1.0, .12), (1.3, .09), (1.3, 0)], at=(73.4, -G - .02, 49.0)), coated("camera_glass", "#070b1c", 430), "cover")
    # buttons: one on the side, volume on the top edge; port and speakers below
    key = lambda n, w, h, at: soften(box(n, (w, 2.5, h), at), .35)
    part(key("side_button", 1.1, 17, (W / 2 + .02, 0, 12)), metal, "cover")
    for k, x in enumerate((38, 52)):
        part(key(f"volume_{k}", 10.5, 1.1, (x, 0, H / 2 + .02)), metal, "cover")
    part(box("port", (8.6, 2.5, .3), (41, 0, -H / 2 - .02)), black, "cover")
    if not WEB:
        for s, name in ((-1, "body"), (1, "cover")):
            for k in range(5):
                part(rod(f"hole_{name}_{k}", .6, .3, (s * (56 + k * 2.4), 0, -H / 2 - .02), "z"), black, name)
            for k, x in enumerate((22, 66)):                # antenna lines
                for z in (-1, 1):
                    part(box(f"line_{name}_{k}{z}", (.8, D - 1.9, .06), (s * x, 0, z * (H / 2 + .005))), shader("line", tone("line", "#b9b4aa"), 0, .5), name)
    # the hinge cover: a slim round bar along the closed edge
    bar = slab("hinge_cover", 3.6, H - 1.6, 1.2, G + GAP - 5.3, G + GAP + 5.3, (1.6, 2.4), (1.6, 2.4), at=(0, 0))
    part(bar, metal, "spine")

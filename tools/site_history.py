"""Write the numbers of the live history: src/assets/history.json, with the size, the poses and the light of every year, the same as in the scroll page.

Usage: site_history.py   (run it again after new phones or new poses in history/scenes.html)
The phones themselves are those of every other page: src/assets/models/iphone.
"""
import json, sys
sys.dont_write_bytecode = True

from paths import SITE, TOOLS
sys.path[:0] = [str(TOOLS / "history"), str(TOOLS / "models")]
import make_scenes, shots

phones = []
for year, poses, rim in zip(shots.YEARS, shots.POSES, shots.RIM):
    p = make_scenes.PHONES[int(year)]
    (sw, sh, sr), d = p["screen"], p["d"] / 2000
    phones.append(dict(year=year, body=[p["w"] / 2000, p["h"] / 2000, p["r"] / 1000, d], screen=[sw / 2000, sh / 2000, sr / 1000, d], rim=rim, poses=[[round(q[k], 4) for k in ("x", "y", "size", "turn", "tip", "roll", "foot")] for q in poses]))
(SITE / "src/assets/history.json").write_text(json.dumps(dict(phones=phones), separators=(",", ":")), encoding="utf-8")
print(len(phones), "phones")

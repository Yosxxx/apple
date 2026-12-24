"""Wrap a .glb in one self-contained HTML file for viewing.

Usage: make_preview.py path/to/iphone.glb "Title" [lid angle | fold]
Writes iphone-preview.html next to it, with a colour switcher if colours/iphone.colours.json exists.
The lid angle adds a slider that closes the node named "lid" by that many degrees; "fold" adds one that folds the node named "cover".
"""
import base64, html, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import COLOURS, WALLPAPERS

def fill(page, glb, title, lid=0, fold=0):
    """The template with the model, its finishes and their screen pictures inside."""
    file = COLOURS / f"{glb.stem}.colours.json"
    finishes = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    for f in finishes:
        if "screen" in f:
            f["screen"] = "data:image/jpeg;base64," + base64.b64encode((WALLPAPERS / f["screen"]).read_bytes()).decode()
    page = page.replace("__TITLE__", html.escape(title)).replace("__LID__", str(float(lid))).replace("__FOLD__", str(fold))
    page = page.replace("__COLOURS__", json.dumps(finishes).replace("<", "\\u003c"))
    return page.replace("__GLB__", base64.b64encode(glb.read_bytes()).decode())

if __name__ == "__main__":
    glb = pathlib.Path(sys.argv[1])
    page = (pathlib.Path(__file__).parent / "template.html").read_text(encoding="utf-8")
    extra = sys.argv[3] if len(sys.argv) > 3 else 0
    page = fill(page, glb, sys.argv[2], fold=40) if extra == "fold" else fill(page, glb, sys.argv[2], extra)
    glb.with_name(glb.stem + "-preview.html").write_text(page, encoding="utf-8", newline="\n")

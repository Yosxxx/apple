"""Draw the wallpapers of the phone and the laptop: wallpapers/<name>-<tone>.jpg.

Usage: add_wallpaper.py [iphone] [macbook]   (needs Pillow and Microsoft Edge)
The pictures are our own layout in the mood of the iPhone 18 Pro theme: ribbons edged with light that curl into each other.
The folding phone has its own screens: backgrounds/desert.py. "screen" in colours/<name>.colours.json says which finish shows which.
add() puts a picture on the part called "display" of a model; models/studio.py uses it.
"""
import json, math, pathlib, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from paths import EDGE, WALLPAPERS

# size in pixels, the rest in screen widths. bars and knots: heights from the top; step: from a knot to its neighbours;
# half: half a knot's width; gap: half its height; end: radius of the curl at the screen edge; sweep: width of the arcs.
# mirror: the screen faces -Z in the model
SCREENS = {
    "iphone": dict(size=(1000, 2167), bars=[.225, 1.085, 1.945], knots=[.655, 1.515], step=.43, half=.135, gap=.032, end=.17, sweep=.33,
                   rim=.0042, reach=.075, mirror=True, tones=["blue", "graphite", "silver", "copper", "burgundy"]),
    "macbook": dict(size=(1800, 1170), bars=[.075, .575], knots=[.325], step=.25, half=.08, gap=.019, end=.11, sweep=.2,
                    rim=.0024, reach=.045, mirror=False, tones=["blue"]),
}
TONES = {                                                       # darkest shade to glowing edge
    "blue": ["#0a1222", "#1b2d4d", "#35558a", "#6b95cb", "#b5d1f0", "#f8fbff"],
    "graphite": ["#0a0a0b", "#1d1d1f", "#38383b", "#6e6e73", "#b9b9be", "#fafafa"],
    "silver": ["#8f9297", "#b4b7bb", "#cdcfd2", "#e2e4e6", "#f3f4f5", "#ffffff"],
    "burgundy": ["#1a090d", "#43202a", "#6f3a45", "#b0707c", "#ecc0c7", "#fff6f7"],      # only the last phone in the history
    "copper": ["#241009", "#5a2c18", "#93502f", "#cc855f", "#f3c6aa", "#fff8f3"],
}

def strokes(o):
    """The lines of light: (how far they glow, [(x, y, brightness), ...])."""
    end, half, gap, sweep = o["end"], o["half"], o["gap"], o["sweep"]
    turn = [math.pi / 2 * i / 22 for i in range(23)]
    left = lambda y, way: [(end - end * math.cos(a), y + way * end * (1 - math.sin(a)), .22 + .2 * a) for a in turn]       # edge to bar
    right = lambda y, way: [(1 - end + end * math.sin(a), y + way * end * (1 - math.cos(a)), .53 - .2 * a) for a in turn]  # bar to edge
    bar = lambda y, a, b: [(a + (b - a) * i / 8, y, .53 + .47 * math.sin(math.pi * (a + (b - a) * i / 8 - end) / (1 - 2 * end))) for i in range(9)]
    out = [(1, left(y, -1) + bar(y, end, 1 - end) + right(y, 1)) for y in o["bars"]]
    for y in o["knots"]:
        a, b, rise = .5 - half, .5 + half, o["step"] - gap
        out.append((.8, bar(y - gap, a, 1 - end) + right(y - gap, 1)))              # upper line, curling down at the right
        out.append((.8, left(y + gap, -1) + bar(y + gap, end, b)))                  # lower line, curling up at the left
        out += [(0, [(x, y - gap, .55), (x, y + gap, .55)]) for x in (a, b)]       # the short sides of the knot
        out.append((.25, [(a + sweep * (1 - math.cos(t)), y - gap - rise * math.sin(t), .85 - .3 * t) for t in turn]))   # up into the next bar
        out.append((.25, [(b - sweep * (1 - math.cos(t)), y + gap + rise * math.sin(t), .85 - .3 * t) for t in turn]))   # and down
    return out

PAGE = """<!doctype html><style>html,body{margin:0;background:#000;overflow:hidden}canvas{display:block}</style><canvas width=W height=H></canvas><script>
const gl=document.querySelector('canvas').getContext('webgl2',{preserveDrawingBuffer:true}),p=gl.createProgram();
for(const[t,s]of[[gl.VERTEX_SHADER,`#version 300 es
void main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.,0,1);}`],[gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;precision highp int;out vec4 o;
const int N=COUNT;const vec4 S[N]=vec4[N](SEGMENTS);const vec3 L[N]=vec3[N](LIGHTS);const int KN=KNUM;const float KNOTS[KN]=float[KN](KLIST);
float hash(vec2 q){vec3 a=fract(vec3(q.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){vec2 q=vec2(gl_FragCoord.x,float(H)-gl_FragCoord.y)/float(W);float box=1.;for(int i=0;i<KN;i++){vec2 b=abs(q-vec2(.5,KNOTS[i]))-vec2(HALF,GAP);box*=smoothstep(-.002,.004,max(b.x,b.y))*.75+.25;}float line=0.,dark=1.,best=9.,lit=0.;
 for(int i=0;i<N;i++){vec2 a=S[i].xy,d=S[i].zw-a;float t=clamp(dot(q-a,d)/dot(d,d),0.,1.),r=length(q-a-d*t);if(r<best){best=r;lit=mix(L[i].x,L[i].y,t);}
  if(L[i].z>=0.){line=max(line,lit*exp(-pow(best/RIM,1.4)));dark*=1.-.46*L[i].z*lit*lit*exp(-best/REACH)*box;best=9.;}}
 float v=.21+.05*sin(q.y*2.9+q.x*1.7)+.60*(1.-dark);v=mix(v,1.,line*.9);
 o=vec4(vec3(v+(hash(gl_FragCoord.xy)-.5)*.02),1);}`]]){
 const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))document.body.textContent=gl.getShaderInfoLog(x);gl.attachShader(p,x)}
gl.linkProgram(p);gl.useProgram(p);gl.drawArrays(gl.TRIANGLES,0,3);
</script>"""

def draw(name):
    """Drawn once in grey, then coloured in each tone."""
    from PIL import Image
    o, segments, lights = SCREENS[name], [], []
    w, h = o["size"]
    for glow, line in strokes(o):
        for n, (a, b) in enumerate(zip(line, line[1:]), 2):
            segments.append("vec4(%.5f,%.5f,%.5f,%.5f)" % (a[0], a[1], b[0], b[1]))
            lights.append("vec3(%.3f,%.3f,%.2f)" % (a[2], b[2], glow if n == len(line) else -1))      # the last one closes the line
    page = PAGE
    for key, value in dict(KNUM=len(o["knots"]), KLIST=",".join(map(str, o["knots"])), HALF=o["half"], GAP=o["gap"], SEGMENTS=",".join(segments), LIGHTS=",".join(lights), COUNT=len(segments), REACH=o["reach"], RIM=o["rim"]).items():
        page = page.replace(key, str(value))
    page = page.replace("float(W)", f"{w}.").replace("float(H)", f"{h}.").replace("width=W height=H", f"width={w} height={h}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = pathlib.Path(tmp)
        (t / "p.html").write_text(page, encoding="utf-8")
        subprocess.run([EDGE, "--headless=new", "--user-data-dir=" + str(t / "profile"), "--no-first-run", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={w},{h}", "--virtual-time-budget=2000", "--screenshot=" + str(t / "s.png"), (t / "p.html").as_uri()],
                       check=True, capture_output=True, timeout=55)
        image = Image.open(t / "s.png").convert("L")
    assert image.size == (w, h) and len(set(image.resize((40, 40)).getdata())) > 20, f"{name}: the picture came out blank"
    WALLPAPERS.mkdir(parents=True, exist_ok=True)
    for tone in o["tones"]:
        stops = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in TONES[tone]]
        at = [(min(4, v // 51), v / 51 - min(4, v // 51)) for v in range(256)]
        bands = [image.point([round(stops[k][c] * (1 - f) + stops[k + 1][c] * f) for k, f in at]) for c in range(3)]
        Image.merge("RGB", bands).save(WALLPAPERS / f"{name}-{tone}.jpg", quality=92, subsampling=0)

def add(glb, picture, mirror):
    """Put a picture on the part called "display"."""
    raw = glb.read_bytes()
    n = struct.unpack("<I", raw[12:16])[0]
    g, data = json.loads(raw[20:20 + n]), bytearray(raw[28 + n:])
    mat = next(i for i, m in enumerate(g["materials"]) if m["name"] == "display")
    prim = next(p for m in g["meshes"] for p in m["primitives"] if p["material"] == mat)
    assert "TEXCOORD_0" not in prim["attributes"], "the wallpaper is already on it; export the model again first"

    def view(b, **extra):
        data.extend(b"\0" * (-len(data) % 4))
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(b), **extra))
        data.extend(b)
        return len(g["bufferViews"]) - 1

    a = g["accessors"][prim["attributes"]["POSITION"]]
    v = g["bufferViews"][a["bufferView"]]
    pos = struct.unpack_from("<%df" % (a["count"] * 3), data, v.get("byteOffset", 0) + a.get("byteOffset", 0))
    xs, ys = pos[0::3], pos[1::3]
    if mirror:                                                      # seen from the front, +X is on the left
        xs = [-x for x in xs]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    uv = b"".join(struct.pack("<2f", (x - x0) / (x1 - x0), (y1 - y) / (y1 - y0)) for x, y in zip(xs, ys))
    g["accessors"].append(dict(bufferView=view(uv, target=34962), componentType=5126, count=a["count"], type="VEC2"))
    prim["attributes"]["TEXCOORD_0"] = len(g["accessors"]) - 1

    jpg = picture.read_bytes()
    g["images"] = [dict(bufferView=view(jpg), mimeType="image/jpeg", name="wallpaper")]
    g["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    g["textures"] = [dict(source=0, sampler=0)]
    g["materials"][mat].update(emissiveFactor=[1, 1, 1], emissiveTexture=dict(index=0))
    data.extend(b"\0" * (-len(data) % 4))
    g["buffers"][0]["byteLength"] = len(data)
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    glb.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(j) + len(data), len(j), 0x4E4F534A) + j + struct.pack("<II", len(data), 0x004E4942) + data)
    print(f"{glb.stem}: wallpaper added, {glb.stat().st_size:,} bytes")

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in SCREENS] or ["iphone", "macbook"]
    with ThreadPoolExecutor() as pool:
        list(pool.map(draw, names))

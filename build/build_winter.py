"""Winter layer for the Zelene pleso 3D map.
usage: build_winter.py SCRATCHPAD SITE_DIR
Writes into SITE_DIR:
  winter.jpg  - snow-covered relief texture (same frame as relief.jpg)
  slope.png   - slope-angle classes 30-35 / 35-40 / 40-45 / >45 deg (palette PNG, transparent below 30)
  winter.json - avalanche terrain along every approach in routes.json:
                per approach, segments [cls, [[x,y],...]] with
                cls 0 = no slopes >=30 deg above or under foot
                cls 1 = runout zone: under start zones >=30 deg that drain toward the path (alpha >= 22 deg)
                cls 2 = on a slope >=30 deg
"""
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from pyproj import Transformer

S, SITE = sys.argv[1], sys.argv[2]
E0, N1, W, H = 440200.0, 5453000.0, 5800.0, 5500.0
TW, TH = 4096, 3884

dem = np.load(f"{S}/dem/dem1m.npy").astype(np.float32)
assert dem.shape == (5500, 5800)

def down(a, w=TW, h=TH):
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((w, h), Image.BOX))

# ---------- shading (same light as summer relief, softer) ----------
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 0.9))
dzdx, dzdy = gx, -gy
nl = np.sqrt(dzdx**2 + dzdy**2 + 1)
nxv, nyv, nzv = -dzdx / nl, -dzdy / nl, 1 / nl
def shade(az, alt):
    a, b = math.radians(az), math.radians(alt)
    return np.clip(nxv * math.sin(a) * math.cos(b) + nyv * math.cos(a) * math.cos(b) + nzv * math.sin(b), 0, 1)
hs = 0.45 * shade(315, 40) + 0.2 * shade(270, 50) + 0.2 * shade(0, 45) + 0.15 * shade(225, 60)
slope1 = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
del nxv, nyv, nzv, nl, gx, gy, dzdx, dzdy
hs_t, slope_t, dem_t = down(hs), down(slope1), down(dem)
del hs, slope1

# ---------- forest from ortho (spruce stays dark under snow) ----------
orth = Image.new("RGB", (4096, 3884))
for (e, n), pos in {(440200, 5450250): (0, 0), (443100, 5450250): (2048, 0), (440200, 5447500): (0, 1942), (443100, 5447500): (2048, 1942)}.items():
    orth.paste(Image.open(f"{S}/ortho/o_{e}_{n}.jpg").convert("RGB"), pos)
o = np.asarray(orth).astype(np.float32) / 255.0
exg = 2 * o[..., 1] - o[..., 0] - o[..., 2]
veg = ndimage.gaussian_filter(np.clip((exg - 0.02) / 0.10, 0, 1), 1.6)
forest = veg * np.clip((1650 - dem_t) / 150, 0, 1)          # spruce forest: dark
pine = veg * np.clip((1850 - dem_t) / 200, 0, 1) * (1 - np.clip((1650 - dem_t) / 150, 0, 1))  # dwarf pine poking out
del o, exg

# ---------- winter relief ----------
snow = np.array([0.975, 0.982, 0.995])
rock = np.array([0.50, 0.51, 0.55])
spruce = np.array([0.46, 0.52, 0.48])
pinec = np.array([0.80, 0.84, 0.82])
steep = np.clip((slope_t - 48) / 14, 0, 1)[..., None]       # snow doesn't stick above ~55-60 deg
base = snow * (1 - steep) + rock * steep
base = base * (1 - forest[..., None] * 0.7) + spruce * (forest[..., None] * 0.7)
base = base * (1 - pine[..., None] * 0.18) + pinec * (pine[..., None] * 0.18)
light = (0.42 + 0.72 * hs_t ** 1.15)[..., None]
shadow_tint = np.array([0.0, 0.03, 0.10])                     # blue shadows on snow
rel = np.clip(base * light + (1 - light) * shadow_tint * (1 - steep * 0.6), 0, 1)

dsm = ndimage.gaussian_filter(dem_t, 1.6)
def iso(step):
    k = np.floor(dsm / step)
    m = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1)); m[0, :] = m[:, 0] = False; return m
c20 = iso(20) & (slope_t < 50); c100 = iso(100) & (slope_t < 60)
rel[c20] = rel[c20] * 0.90 + np.array([0.40, 0.50, 0.66]) * 0.10
rel[c100] = rel[c100] * 0.70 + np.array([0.34, 0.44, 0.60]) * 0.30

# frozen lakes
tr = Transformer.from_crs(4326, 3046, always_xy=True)
osm = json.load(open(f"{S}/osm/area.json"))["elements"]
def topx(lon, lat):
    e, n = tr.transform(lon, lat); return (e - E0) / W * TW, (N1 - n) / H * TH
mask_w = Image.new("L", (TW, TH), 0); dw = ImageDraw.Draw(mask_w)
for e in osm:
    t = e.get("tags", {})
    if e["type"] == "way" and t.get("natural") == "water" and "geometry" in e and len(e["geometry"]) > 2:
        dw.polygon([topx(p["lon"], p["lat"]) for p in e["geometry"]], fill=255)
wm = np.asarray(mask_w.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] / 255
wedge = np.asarray(mask_w.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32)[..., None] / 255
rel = rel * (1 - wm) + np.array([0.90, 0.94, 0.98]) * wm
rel = rel * (1 - wedge * 0.55) + np.array([0.45, 0.58, 0.72]) * (wedge * 0.55)
Image.fromarray((rel * 255).astype(np.uint8)).save(f"{SITE}/winter.jpg", quality=84, optimize=True, progressive=True)
print("winter.jpg")
del rel, base, light

# ---------- slope classes (avalanche terrain) at 2 m ----------
# slope from a ~3 m smoothed surface: removes boulders, keeps gullies and steps
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 3.0))
sl = np.degrees(np.arctan(np.hypot(gx, gy)))
del gx, gy
SW_, SH_ = 2900, 2750
sl2 = down(sl, SW_, SH_)
cls = np.digitize(sl2, [30, 35, 40, 45]).astype(np.uint8)   # 0..4
cls = ndimage.median_filter(cls, 3)
pal = [0, 0, 0, 242, 214, 46, 240, 138, 36, 224, 50, 42, 142, 58, 184] + [0] * (256 * 3 - 15)
im = Image.fromarray(cls, mode="P"); im.putpalette(pal); im.info["transparency"] = 0
im.save(f"{SITE}/slope.png", optimize=True, transparency=0)
print("slope.png", SW_, SH_)

# ---------- avalanche exposure along approaches ----------
# 5 m grid, slope from ~10 m smoothing (scale of a release area)
G = 5
d5 = ndimage.gaussian_filter(dem, 4.0)[::G, ::G].astype(np.float64)   # rows = north->south
gy5, gx5 = np.gradient(ndimage.gaussian_filter(d5, 1.0), G)
ex, ey = gx5, -gy5                                                    # dz/deast, dz/dnorth
sl5 = np.degrees(np.arctan(np.hypot(ex, ey)))
nr, nc = d5.shape
def samp(a, x, y):  # bilinear on 5 m grid, local x east / y north
    c = np.clip(x / G, 0, nc - 1.001); r = np.clip((H - y) / G, 0, nr - 1.001)
    c0, r0 = c.astype(int), r.astype(int); fc, fr = c - c0, r - r0
    return (a[r0, c0] * (1 - fc) * (1 - fr) + a[r0, c0 + 1] * fc * (1 - fr) + a[r0 + 1, c0] * (1 - fc) * fr + a[r0 + 1, c0 + 1] * fc * fr)

AZ = np.radians(np.arange(0, 360, 4))
DS = np.arange(10, 1600, 10.0)
ALPHA = math.radians(22)

def exposure(x, y):
    zp = samp(d5, np.array([x]), np.array([y]))[0]
    # on-slope: steepest within ~12 m of the line
    oo = np.array([[0, 0], [8, 0], [-8, 0], [0, 8], [0, -8], [6, 6], [-6, 6], [6, -6], [-6, -6]], float)
    if samp(sl5, x + oo[:, 0], y + oo[:, 1]).max() >= 30: return 2
    dx, dy = np.sin(AZ)[:, None], np.cos(AZ)[:, None]
    X, Y = x + dx * DS, y + dy * DS
    inside = (X > 0) & (X < W) & (Y > 0) & (Y < H)
    Z = samp(d5, X, Y)
    # stop the ray past a crest: terrain dropping >12 m below the running max means it drains elsewhere
    run = np.maximum.accumulate(Z, axis=1)
    alive = np.cumprod((Z > run - 12) & inside, axis=1).astype(bool)
    S_ = samp(sl5, X, Y)
    gxs, gys = samp(ex, X, Y), samp(ey, X, Y)
    gl = np.hypot(gxs, gys) + 1e-9
    # downhill direction (-grad) must point back toward the path (within 55 deg)
    toward = ((-gxs / gl) * (-dx) + (-gys / gl) * (-dy)) > math.cos(math.radians(55))
    alpha_ok = (Z - zp) / DS >= math.tan(ALPHA)
    hit = alive & (S_ >= 30) & toward & alpha_ok
    return 1 if hit.sum() >= 3 else 0     # at least ~3 cells (a real release area, not one step)

R = json.load(open(f"{SITE}/routes.json"))
out = {"alpha": 22, "approaches": {}, "descents": {}}
for kind, a in [("approaches", a) for a in R["approaches"]] + [("descents", d) for d in R.get("descents", [])]:
    pts = a["pts"]; dens = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / 10))
        dens += [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n) for t in range(n)]
    dens.append(tuple(pts[-1]))
    c = np.array([exposure(x, y) for x, y in dens])
    # drop runs shorter than 30 m (3 samples): take the higher neighbour
    for _ in range(3):
        i = 0
        while i < len(c):
            j = i
            while j < len(c) and c[j] == c[i]: j += 1
            if j - i < 3 and (i > 0 or j < len(c)):
                nb = max(c[i - 1] if i > 0 else -1, c[j] if j < len(c) else -1); c[i:j] = nb
            i = j
    segs, lens = [], [0.0, 0.0, 0.0]
    i = 0
    while i < len(c):
        j = i
        while j + 1 < len(c) and c[j + 1] == c[i]: j += 1
        seg = dens[i:j + 2] if j + 1 < len(dens) else dens[i:j + 1]
        if len(seg) > 1:
            segs.append([int(c[i]), [[round(x, 1), round(y, 1)] for x, y in seg]])
            lens[int(c[i])] += sum(math.dist(p, q) for p, q in zip(seg, seg[1:]))
        i = j + 1
    out[kind][a["id"]] = {"segs": segs, "len": [round(v) for v in lens]}
    print(a["id"], [round(v) for v in lens])
json.dump(out, open(f"{SITE}/winter.json", "w"), separators=(",", ":"))

"""Build terrain assets for the Zelené pleso 3D map.
Inputs (scratchpad): dem/dem1m.npy (1 m DMR 5.0, EPSG:3046, origin E440200 N5451800),
ortho/o_*.jpg (ZBGIS ortho, 2x2 tiles), osm/area.json (Overpass).
Outputs into OUT dir: height.png, relief.jpg, ortho.jpg, osm.json
"""
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from pyproj import Transformer

S = sys.argv[1]  # scratchpad
OUT = sys.argv[2]
E0, N1, W, H = 440200.0, 5453000.0, 5800.0, 5500.0
TW, TH = 4096, 3884            # texture size
STEP = 5                       # mesh grid step (m)
HBASE = 1100.0

dem = np.load(f"{S}/dem/dem1m.npy").astype(np.float32)
assert dem.shape == (5500, 5800)

# ---------- heightmap for mesh: 5 m grid, vertices on edges ----------
nx, ny = int(W // STEP) + 1, int(H // STEP) + 1
sm = ndimage.uniform_filter(dem, size=3)
ys = np.clip((np.arange(ny) * STEP), 0, 5499).astype(int)
xs = np.clip((np.arange(nx) * STEP), 0, 5799).astype(int)
hm = sm[np.ix_(ys, xs)]
v = np.clip(np.round((hm - HBASE) * 10), 0, 65535).astype(np.uint32)
rgb = np.zeros((ny, nx, 3), np.uint8)
rgb[..., 0] = v >> 8
rgb[..., 1] = v & 255
Image.fromarray(rgb).save(f"{OUT}/height.png", optimize=True)
print("height", nx, ny, hm.min(), hm.max())

# ---------- hillshade at 1 m ----------
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 0.7))  # rows go south
dzdx, dzdy = gx, -gy                                     # east, north
slope = np.arctan(np.hypot(dzdx, dzdy))
aspect = np.arctan2(-dzdx, -dzdy)  # direction of downhill... used via normal
nxv, nyv, nzv = -dzdx, -dzdy, np.ones_like(dem)
nl = np.sqrt(nxv**2 + nyv**2 + 1)
nxv, nyv, nzv = nxv / nl, nyv / nl, nzv / nl

def shade(az, alt):
    a, b = math.radians(az), math.radians(alt)
    lx, ly, lz = math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)
    return np.clip(nxv * lx + nyv * ly + nzv * lz, 0, 1)

hs = (0.45 * shade(315, 40) + 0.2 * shade(270, 50) + 0.2 * shade(0, 45) + 0.15 * shade(225, 60))
del nxv, nyv, nzv, nl

def down(a):
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((TW, TH), Image.BOX))

hs_t = down(hs)
slope_t = down(np.degrees(slope))
dem_t = down(dem)
del hs, slope

# ---------- ortho mosaic ----------
tiles = {}
for e in (440200, 443100):
    for n in (5450250, 5447500):
        tiles[(e, n)] = Image.open(f"{S}/ortho/o_{e}_{n}.jpg").convert("RGB")
orth = Image.new("RGB", (4096, 3884))
orth.paste(tiles[(440200, 5450250)], (0, 0)); orth.paste(tiles[(443100, 5450250)], (2048, 0))
orth.paste(tiles[(440200, 5447500)], (0, 1942)); orth.paste(tiles[(443100, 5447500)], (2048, 1942))
o = np.asarray(orth).astype(np.float32) / 255.0
# gentle contrast lift
o = np.clip((o - 0.04) * 1.12, 0, 1) ** 0.95

# vegetation mask from ortho (excess green), smoothed
exg = 2 * o[..., 1] - o[..., 0] - o[..., 2]
veg = ndimage.gaussian_filter(np.clip((exg - 0.02) / 0.10, 0, 1), 2.0)
veg *= np.clip((2000 - dem_t) / 250, 0, 1) * 0.6 + 0.4 * (dem_t < 1900)

# ---------- relief (classic) ----------
paper = np.array([0.965, 0.957, 0.937])
sage = np.array([0.80, 0.84, 0.76])
rock = np.array([0.62, 0.62, 0.64])
steep = np.clip((slope_t - 35) / 25, 0, 1)[..., None]
base = paper * (1 - veg[..., None] * 0.9) + sage * (veg[..., None] * 0.9)
base = base * (1 - steep * 0.55) + rock * (steep * 0.55)
light = (0.30 + 0.85 * hs_t ** 1.25)[..., None]
rel = np.clip(base * light, 0, 1)

# contours
dsm = ndimage.gaussian_filter(dem_t, 1.6)
def iso(step):
    k = np.floor(dsm / step)
    m = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1))
    m[0, :] = m[:, 0] = False
    return m
c20 = iso(20) & (slope_t < 52)
c100 = iso(100) & (slope_t < 62)
rel[c20] = rel[c20] * 0.86 + np.array([0.45, 0.40, 0.33]) * 0.14
rel[c100] = rel[c100] * 0.62 + np.array([0.42, 0.36, 0.28]) * 0.38

# ---------- OSM ----------
tr = Transformer.from_crs(4326, 3046, always_xy=True)
osm = json.load(open(f"{S}/osm/area.json"))["elements"]

def toloc(lon, lat):
    e, n = tr.transform(lon, lat)
    return e - E0, n - (N1 - H)   # x east, y north from SW corner

def topx(x, y):
    return x / W * TW, (H - y) / H * TH

def elev(x, y):
    c, r = int(round(x)), int(round(H - y))
    if 0 <= r < 5500 and 0 <= c < 5800:
        return float(dem[r, c])
    return None

# water polygons + streams into both textures
mask_w = Image.new("L", (TW, TH), 0); dw = ImageDraw.Draw(mask_w)
mask_s = Image.new("L", (TW, TH), 0); ds = ImageDraw.Draw(mask_s)
lakes = []
for e in osm:
    t = e.get("tags", {})
    if e["type"] == "way" and t.get("natural") == "water" and "geometry" in e:
        pts = [topx(*toloc(p["lon"], p["lat"])) for p in e["geometry"]]
        if len(pts) > 2:
            dw.polygon(pts, fill=255)
        if t.get("name"):
            xy = [toloc(p["lon"], p["lat"]) for p in e["geometry"]]
            cx = sum(p[0] for p in xy) / len(xy); cy = sum(p[1] for p in xy) / len(xy)
            if 0 < cx < W and 0 < cy < H:
                lakes.append({"name": t["name"], "pl": t.get("name:pl"), "x": round(cx, 1), "y": round(cy, 1), "z": elev(cx, cy)})
    if e["type"] == "way" and t.get("waterway") in ("stream", "river") and "geometry" in e:
        pts = [topx(*toloc(p["lon"], p["lat"])) for p in e["geometry"]]
        ds.line(pts, fill=255, width=2 if t.get("waterway") == "stream" else 4)
wm = np.asarray(mask_w.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] / 255
wedge = np.asarray(mask_w.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] / 255
sm_ = np.asarray(mask_s.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)[..., None] / 255 * 0.55
lakecol = np.array([0.60, 0.76, 0.84])
rel = rel * (1 - wm) + lakecol * wm
rel = rel * (1 - wedge * 0.5) + np.array([0.30, 0.46, 0.56]) * (wedge * 0.5)
rel = rel * (1 - sm_) + np.array([0.45, 0.62, 0.72]) * sm_
Image.fromarray((rel * 255).astype(np.uint8)).save(f"{OUT}/relief.jpg", quality=86, optimize=True, progressive=True)

# ortho with a touch of lidar relief so walls read in 3D
ol = np.clip(o * (0.78 + 0.32 * hs_t[..., None]), 0, 1)
Image.fromarray((ol * 255).astype(np.uint8)).save(f"{OUT}/ortho.jpg", quality=84, optimize=True, progressive=True)

# ---------- vector data ----------
route_color = {}
for e in osm:
    t = e.get("tags", {})
    if e["type"] == "relation" and t.get("route") == "hiking":
        col = (t.get("osmc:symbol") or t.get("colour") or "").split(":")[0]
        if col:
            for m in e.get("members", []):
                if m["type"] == "way":
                    route_color.setdefault(m["ref"], col)

paths = []
for e in osm:
    t = e.get("tags", {})
    if e["type"] != "way" or "highway" not in t or "geometry" not in e:
        continue
    xy = [toloc(p["lon"], p["lat"]) for p in e["geometry"]]
    xy = [(round(x, 1), round(y, 1)) for x, y in xy]
    if not any(0 <= x <= W and 0 <= y <= H for x, y in xy):
        continue
    col = route_color.get(e["id"])
    kind = "marked" if col else ("closed" if t.get("access") in ("no", "permit") else "path")
    paths.append({"id": e["id"], "k": kind, "c": col, "sac": t.get("sac_scale"), "n": t.get("name"),
                  "vis": t.get("trail_visibility"), "pts": xy})

points = []
for e in osm:
    t = e.get("tags", {})
    if e["type"] == "node":
        kind = t.get("natural") or t.get("place")
        if kind not in ("peak", "saddle", "locality", "valley"):
            continue
        x, y = toloc(e["lon"], e["lat"])
    elif t.get("tourism") == "alpine_hut" and "bounds" in e:
        b = e["bounds"]; kind = "hut"
        x, y = toloc((b["minlon"] + b["maxlon"]) / 2, (b["minlat"] + b["maxlat"]) / 2)
    else:
        continue
    if not (0 < x < W and 0 < y < H):
        continue
    z = elev(x, y)
    ele = t.get("ele")
    points.append({"k": kind, "n": t.get("name"), "pl": t.get("name:pl"), "ele": int(float(ele)) if ele else (round(z) if z else None),
                   "x": round(x, 1), "y": round(y, 1), "z": round(z, 1) if z else None})

json.dump({"extent": {"E0": E0, "N0": N1 - H, "W": W, "H": H, "step": STEP, "nx": nx, "ny": ny, "hbase": HBASE},
           "points": points, "lakes": lakes, "paths": paths},
          open(f"{OUT}/osm.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("points", len(points), "paths", len(paths), "lakes", [l["name"] for l in lakes])

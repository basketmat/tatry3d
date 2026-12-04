"""Overview of the whole Tatras (PL + SK) from Copernicus GLO-30.
usage: build_overview.py SCRATCHPAD OUT_DIR
Inputs: cop/e019.tif, cop/e020.tif (Copernicus DSM COG 30 m), ov/tatry.json (Overpass: peaks, places, lakes, border)
Outputs (OUT_DIR): height.png, relief.jpg, data.json
Local frame: x east / y north (m) from the SW corner of the extent, EPSG:3046 (same CRS as the valley models)."""
import json, sys, math
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from pyproj import Transformer

S, OUT = sys.argv[1], sys.argv[2]
E0, N0, E1, N1 = 398000.0, 5436000.0, 458000.0, 5468000.0     # EPSG:3046
W, H = E1 - E0, N1 - N0
RES = 15.0                                                      # working grid (m)
STEP = 50                                                       # mesh grid (m)
HBASE = 400.0
TW = 4096; TH = int(round(TW * H / W))

srcs = [rasterio.open(f"{S}/cop/e019.tif"), rasterio.open(f"{S}/cop/e020.tif")]
mosaic, mtr = merge(srcs)
nx_, ny_ = int(W / RES), int(H / RES)
dem = np.zeros((ny_, nx_), np.float32)
reproject(mosaic[0], dem, src_transform=mtr, src_crs=srcs[0].crs, dst_transform=from_origin(E0, N1, RES, RES), dst_crs="EPSG:3046", resampling=Resampling.cubic)
print("dem", dem.shape, dem.min(), dem.max())

# ---------- mesh heightmap ----------
nx, ny = int(W // STEP) + 1, int(H // STEP) + 1
r = STEP / RES
ys = np.clip(np.round(np.arange(ny) * r).astype(int), 0, ny_ - 1)
xs = np.clip(np.round(np.arange(nx) * r).astype(int), 0, nx_ - 1)
hm = ndimage.uniform_filter(dem, 3)[np.ix_(ys, xs)]
v = np.clip(np.round((hm - HBASE) * 10), 0, 65535).astype(np.uint32)
rgb = np.zeros((ny, nx, 3), np.uint8); rgb[..., 0] = v >> 8; rgb[..., 1] = v & 255
Image.fromarray(rgb).save(f"{OUT}/height.png", optimize=True)

# ---------- relief ----------
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 0.6), RES)
dzdx, dzdy = gx, -gy
nl = np.sqrt(dzdx**2 + dzdy**2 + 1)
nxv, nyv, nzv = -dzdx / nl, -dzdy / nl, 1 / nl
def shade(az, alt):
    a, b = math.radians(az), math.radians(alt)
    return np.clip(nxv * math.sin(a) * math.cos(b) + nyv * math.cos(a) * math.cos(b) + nzv * math.sin(b), 0, 1)
hs = 0.45 * shade(315, 40) + 0.2 * shade(270, 50) + 0.2 * shade(0, 45) + 0.15 * shade(225, 60)
slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
def up(a): return np.asarray(Image.fromarray(a.astype(np.float32)).resize((TW, TH), Image.BICUBIC))
hs_t, sl_t, dem_t = up(hs), up(slope), up(dem)

paper = np.array([0.965, 0.957, 0.937]); sage = np.array([0.80, 0.84, 0.76]); low = np.array([0.86, 0.88, 0.80]); rock = np.array([0.62, 0.62, 0.64])
forest = np.clip((1650 - dem_t) / 250, 0, 1)[..., None]           # forest / dwarf-pine belt
lowland = np.clip((1000 - dem_t) / 200, 0, 1)[..., None]          # basins: fields and towns
base = paper * (1 - forest) + sage * forest
base = base * (1 - lowland) + low * lowland
steep = np.clip((sl_t - 32) / 22, 0, 1)[..., None]
base = base * (1 - steep * 0.55) + rock * (steep * 0.55)
rel = np.clip(base * (0.30 + 0.85 * hs_t ** 1.25)[..., None], 0, 1)
dsm = ndimage.gaussian_filter(dem_t, 2.0)
def iso(step):
    k = np.floor(dsm / step); m = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1)); m[0, :] = m[:, 0] = False; return m
c100 = iso(100) & (sl_t < 50); c500 = iso(500) & (sl_t < 60)
rel[c100] = rel[c100] * 0.88 + np.array([0.45, 0.40, 0.33]) * 0.12
rel[c500] = rel[c500] * 0.65 + np.array([0.42, 0.36, 0.28]) * 0.35

tr = Transformer.from_crs(4326, 3046, always_xy=True)
osm = json.load(open(f"{S}/ov/tatry.json"))["elements"]
def loc(lon, lat):
    e, n = tr.transform(lon, lat); return e - E0, n - N0
def px(lon, lat):
    x, y = loc(lon, lat); return x / W * TW, (H - y) / H * TH
mw = Image.new("L", (TW, TH), 0); dw = ImageDraw.Draw(mw)
mb = Image.new("L", (TW, TH), 0); db = ImageDraw.Draw(mb)
lakes = []
for e in osm:
    t = e.get("tags", {})
    if e["type"] == "way" and t.get("natural") == "water" and len(e.get("geometry", [])) > 2:
        pts = [px(p["lon"], p["lat"]) for p in e["geometry"]]; dw.polygon(pts, fill=255)
        xy = [loc(p["lon"], p["lat"]) for p in e["geometry"]]
        a = 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1])))
        if a > 60000:
            lakes.append({"n": t["name"], "pl": t.get("name:pl"), "x": round(sum(p[0] for p in xy) / len(xy)), "y": round(sum(p[1] for p in xy) / len(xy)), "a": round(a)})
    if e["type"] == "way" and t.get("boundary") == "administrative" and t.get("admin_level") == "2":
        pts = [px(p["lon"], p["lat"]) for p in e["geometry"]]
        # dashed border
        acc = 0; on = True
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / 2))
            for k in range(n):
                if on: db.line([(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n), (x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n)], fill=255, width=3)
                acc += L / n
                if acc > (14 if on else 8): acc = 0; on = not on
wm = np.asarray(mw.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)[..., None] / 255
bm = np.asarray(mb.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)[..., None] / 255
rel = rel * (1 - wm) + np.array([0.60, 0.76, 0.84]) * wm
rel = rel * (1 - bm * 0.75) + np.array([0.55, 0.30, 0.55]) * (bm * 0.75)
Image.fromarray((rel * 255).astype(np.uint8)).save(f"{OUT}/relief.jpg", quality=86, optimize=True, progressive=True)

def elev(x, y):
    c, r_ = int(x / RES), int((H - y) / RES)
    return float(dem[r_, c]) if 0 <= r_ < ny_ and 0 <= c < nx_ else None
peaks, places = [], []
for e in osm:
    t = e.get("tags", {})
    if e["type"] != "node": continue
    x, y = loc(e["lon"], e["lat"])
    if not (0 < x < W and 0 < y < H): continue
    if t.get("natural") == "peak":
        try: ele = float(t["ele"].replace(",", "."))
        except ValueError: continue
        peaks.append({"n": t["name"], "pl": t.get("name:pl"), "ele": round(ele), "x": round(x), "y": round(y)})
    elif t.get("place") in ("town", "village"):
        places.append({"n": t["name"], "k": t["place"], "x": round(x), "y": round(y)})
json.dump({"extent": {"E0": E0, "N0": N0, "W": W, "H": H, "step": STEP, "nx": nx, "ny": ny, "hbase": HBASE},
           "peaks": peaks, "places": places, "lakes": lakes},
          open(f"{OUT}/data.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("peaks", len(peaks), "places", len(places), "lakes", [l["n"] for l in lakes], "tex", TW, TH, "mesh", nx, ny)

"""Render a working crop of the lidar relief with a local 100 m grid, OSM paths and names.
usage: crop.py OUTDIR x0 y0 x1 y1 scale out.png [routes.json]
local coords: x east, y north (m) from SW corner of extent."""
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = '/private/tmp/claude-501/s/421066685196/scratchpad'
OUT = sys.argv[1]; x0, y0, x1, y1, sc = map(float, sys.argv[2:7]); out = sys.argv[7]
rj = json.load(open(sys.argv[8])) if len(sys.argv) > 8 else None
dem = np.load(f'{S}/dem/dem1m.npy'); H = 5500
sub = dem[int(H - y1):int(H - y0), int(x0):int(x1)]
gy, gx = np.gradient(ndimage.gaussian_filter(sub, .8))
nxv, nyv = -gx, gy; nl = np.sqrt(nxv**2 + nyv**2 + 1)
import math
def sh(az, alt):
    a, b = math.radians(az), math.radians(alt)
    return np.clip((nxv*math.sin(a)*math.cos(b) + nyv*math.cos(a)*math.cos(b) + math.sin(b))/nl, 0, 1)
hs = .5*sh(315, 35) + .25*sh(45, 35) + .25*sh(0, 60)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
rgb = np.stack([hs]*3, -1) * 230 + 20
rgb[..., 0] += np.clip((slope-50)/30, 0, 1)*0  # keep grey
img = Image.fromarray(rgb.astype(np.uint8)).resize((int((x1-x0)*sc), int((y1-y0)*sc)), Image.LANCZOS).convert('RGB')
d = ImageDraw.Draw(img)
try: f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 13); fs = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 10)
except Exception: f = fs = ImageFont.load_default()
P = lambda x, y: ((x - x0) * sc, (y1 - y) * sc)
# contours 50 m
cs = ndimage.gaussian_filter(sub, 2)
k = np.floor(cs / 50); m = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1)); m[0, :] = m[:, 0] = False
ys_, xs_ = np.nonzero(m)
for yy, xx in zip(ys_[::3], xs_[::3]):
    d.point(((xx) * sc, (yy) * sc), fill=(170, 120, 60))
for gxv in range(int(x0 // 100 * 100), int(x1) + 1, 100):
    if gxv < x0: continue
    d.line([P(gxv, y0), P(gxv, y1)], fill=(0, 150, 255) if gxv % 500 else (0, 60, 200), width=1)
    d.text((P(gxv, y1)[0] + 2, 2), str(gxv), fill=(0, 60, 200), font=fs)
for gyv in range(int(y0 // 100 * 100), int(y1) + 1, 100):
    if gyv < y0: continue
    d.line([P(x0, gyv), P(x1, gyv)], fill=(0, 150, 255) if gyv % 500 else (0, 60, 200), width=1)
    d.text((2, P(x0, gyv)[1] + 1), str(gyv), fill=(0, 60, 200), font=fs)
o = json.load(open(f'{OUT}/osm.json'))
col = {'red': (220, 30, 30), 'blue': (30, 90, 220), 'green': (20, 150, 50), 'yellow': (230, 180, 0)}
for p in o['paths']:
    c = col.get(p['c'], (120, 60, 20) if p['k'] == 'closed' else (60, 60, 60))
    d.line([P(*q) for q in p['pts']], fill=c, width=2)
for p in o['points']:
    if not p['n']: continue
    X, Y = P(p['x'], p['y'])
    if -10 < X < img.width + 10 and -10 < Y < img.height + 10:
        d.ellipse([X-3, Y-3, X+3, Y+3], fill=(0, 0, 0))
        d.text((X+5, Y-7), f"{p['n']} {p['ele'] or ''}", fill=(0, 0, 0), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
if rj:
    for a in rj['approaches']:
        d.line([P(*q) for q in a['pts']], fill=(240, 90, 10), width=3)
    for i, r in enumerate(rj['routes']):
        d.line([P(*q) for q in r['line']], fill=(20, 80, 230), width=3)
        X, Y = P(*r['line'][0]); d.text((X+4, Y), str(i+1), fill=(20, 80, 230), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
img.save(out)
print(img.size)

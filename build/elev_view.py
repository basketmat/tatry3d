"""Orthographic 'topo photo' of a wall from the 1 m lidar.
usage: elev_view.py SITE x0 y0 x1 y1 az out_prefix [routes.json]
az = compass direction the wall faces (the viewer stands there, looking back).
Writes out_prefix.png and out_prefix.npz (per-pixel local x,y,z) ; 1 px = 0.5 m."""
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
SP = '/private/tmp/claude-501/s/421066685196/scratchpad'
SITE = sys.argv[1]; x0, y0, x1, y1, az = map(float, sys.argv[2:7]); pre = sys.argv[7]
rj = json.load(open(sys.argv[8])) if len(sys.argv) > 8 else None
H = 5500; R = 0.5
dem = np.load(f'{SP}/dem/dem1m.npy')
sub = dem[int(H - y1):int(H - y0), int(x0):int(x1)].astype(np.float64)
z = ndimage.zoom(sub, 1 / R, order=1)
ny_, nx_ = z.shape
X = x0 + (np.arange(nx_) + .5) * R
Y = y1 - (np.arange(ny_) + .5) * R
XX, YY = np.meshgrid(X, Y)
gy, gx = np.gradient(z, R)          # gy along rows (south)
dzdx, dzdy = gx, -gy
nl = np.sqrt(dzdx**2 + dzdy**2 + 1)
nxv, nyv, nzv = -dzdx / nl, -dzdy / nl, 1 / nl
a = math.radians(az)
fwd = np.array([math.sin(a), math.cos(a)])        # toward viewer
right = np.array([-math.cos(a), math.sin(a)])     # screen right as seen by the viewer looking back
# light: from viewer side, upper-left
def L(az_, alt):
    b, c = math.radians(az_), math.radians(alt)
    return np.array([math.sin(b) * math.cos(c), math.cos(b) * math.cos(c), math.sin(c)])
l1, l2 = L(az - 50, 30), L(az + 30, 15)
sh = np.clip(nxv * l1[0] + nyv * l1[1] + nzv * l1[2], 0, 1) * .7 + np.clip(nxv * l2[0] + nyv * l2[1] + nzv * l2[2], 0, 1) * .45
slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
conc = ndimage.gaussian_filter(z, 6) - z
sh = sh * (1 - np.clip(conc / 6, 0, 0.75)) + np.clip(-conc / 10, 0, .15)
u = XX * right[0] + YY * right[1]
dep = XX * fwd[0] + YY * fwd[1]
span = np.clip(np.ceil(np.hypot(dzdx, dzdy) * R * 1.2 / R), 1, 40).astype(int)
umin, umax = u.min(), u.max(); zmin, zmax = z.min() - 5, z.max() + 15
W_ = int((umax - umin) / R) + 2; H_ = int((zmax - zmin) / R) + 2
uf, zf, df = u.ravel(), z.ravel(), dep.ravel()
col = (sh.ravel() * 225 + 20)
gx_, gy_ = XX.ravel(), YY.ravel()
sp = span.ravel()
rep = np.repeat(np.arange(uf.size), sp)
off = np.concatenate([np.arange(k) for k in range(1, 41)])  # placeholder
# offsets within each repeated block
starts = np.cumsum(sp) - sp
off = np.arange(rep.size) - np.repeat(starts, sp)
pu = ((uf[rep] - umin) / R).astype(int)
pv = ((zmax - zf[rep]) / R + off).astype(int)   # extend downward
d = df[rep]
order = np.argsort(d)          # far first, near last
pu, pv, rep = pu[order], pv[order], rep[order]
ok = (pv >= 0) & (pv < H_) & (pu >= 0) & (pu < W_)
pu, pv, rep = pu[ok], pv[ok], rep[ok]
img = np.full((H_, W_), 255.0); idx = np.full((H_, W_), -1, np.int64)
img[pv, pu] = col[rep]; idx[pv, pu] = rep
# tint steep rock slightly, flat grass/scree lighter
rgb = np.stack([img] * 3, -1)
st = np.where(idx >= 0, slope.ravel()[np.maximum(idx, 0)], 0)
rgb[..., 2] += np.clip((st - 50) / 30, 0, 1) * 18
rgb = np.clip(rgb, 0, 255).astype(np.uint8)
im = Image.fromarray(rgb).convert('RGB'); dr = ImageDraw.Draw(im)
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 14)
fs = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 11)
for zz in range(int(zmin // 50 * 50 + 50), int(zmax), 50):
    v = (zmax - zz) / R
    dr.line([(0, v), (W_, v)], fill=(120, 170, 255) if zz % 100 else (40, 110, 230), width=1)
    dr.text((3, v - 13), f'{zz}', fill=(30, 90, 210), font=fs)
for uu in range(int(umin // 50 * 50 + 50), int(umax), 50):
    p = (uu - umin) / R
    dr.line([(p, 0), (p, H_)], fill=(200, 220, 255), width=1)
    dr.text((p + 2, 2), f'u{uu}', fill=(30, 90, 210), font=fs)
osm = json.load(open(f'{SITE}/osm.json'))
def proj(x, y):
    zz = dem[int(H - y), int(x)]
    return ((x * right[0] + y * right[1] - umin) / R, (zmax - zz) / R)
for p in osm['points']:
    if not p['n'] or not (x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1): continue
    U, V = proj(p['x'], p['y'])
    dr.ellipse([U - 4, V - 4, U + 4, V + 4], fill=(220, 20, 20))
    dr.text((U + 6, V - 8), p['n'], fill=(150, 0, 0), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
for pth in osm['paths']:
    pts = [proj(x, y) for x, y in pth['pts'] if x0 <= x <= x1 and y0 <= y <= y1]
    if len(pts) > 1: dr.line(pts, fill=(160, 90, 30), width=2)
if rj:
    for i, r in enumerate(rj['routes']):
        pts = [proj(x, y) for x, y in r['line'] if x0 <= x <= x1 and y0 <= y <= y1]
        if len(pts) > 1:
            dr.line(pts, fill=(20, 70, 230), width=3)
            dr.text((pts[0][0] + 4, pts[0][1] + 2), str(i + 1), fill=(20, 70, 230), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
im.save(pre + '.png')
np.savez_compressed(pre + '.npz', idx=idx, X=gx_, Y=gy_, Z=zf)
print(im.size, 'umin', round(umin), 'zmax', round(zmax))

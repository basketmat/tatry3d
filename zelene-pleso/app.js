import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {Line2} from 'three/addons/lines/Line2.js';
import {LineSegments2} from 'three/addons/lines/LineSegments2.js';
import {LineMaterial} from 'three/addons/lines/LineMaterial.js';
import {LineGeometry} from 'three/addons/lines/LineGeometry.js';
import {LineSegmentsGeometry} from 'three/addons/lines/LineSegmentsGeometry.js';

{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const side = $('side'), stage = $('stage'), canvas = $('c'), labelsEl = $('labels');

/* ---------- loading with real progress ---------- */
let got = 0; const EXPECT = 5.9e6;
async function blob(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ': HTTP ' + r.status);
  const rd = r.body.getReader(), parts = [];
  for (;;) { const {done, value} = await rd.read(); if (done) break; parts.push(value); got += value.length;
    const lp = $('lp'); if (lp) { lp.textContent = (got / 1e6).toFixed(1) + ' MB'; $('lb').style.width = Math.min(100, got / EXPECT * 100) + '%'; } }
  return new Blob(parts);
}
const json = async u => JSON.parse(await (await blob(u)).text());
const bitmap = async u => createImageBitmap(await blob(u), {colorSpaceConversion: 'none', premultiplyAlpha: 'none'});

let OSM, R, EXT, HT, NX, NY, STEP, W, H, Z0 = 1100, WX = null;
const vis = {winter: false, ortho: false, slope: false};

/* ---------- terrain helpers: local x east / y north from SW corner (m) ---------- */
function hAt(x, y) {            // exact height of the rendered mesh (same triangle split)
  const gi = Math.min(Math.max(x / STEP, 0), NX - 1.001), gj = Math.min(Math.max((H - y) / STEP, 0), NY - 1.001);
  const i = gi | 0, j = gj | 0, fx = gi - i, fy = gj - j, k = j * NX + i;
  const a = HT[k], b = HT[k + 1], c = HT[k + NX], d = HT[k + NX + 1];
  return fx + fy <= 1 ? a + (b - a) * fx + (c - a) * fy : d + (c - d) * (1 - fx) + (b - d) * (1 - fy);
}
const nrm = new THREE.Vector3();
function S(x, y, lift = 0) {    // scene point, lifted along the surface normal
  const v = new THREE.Vector3(x - W / 2, hAt(x, y) - Z0, H / 2 - y);
  if (lift) {
    const e = 6, dx = (hAt(x + e, y) - hAt(x - e, y)) / (2 * e), dy = (hAt(x, y + e) - hAt(x, y - e)) / (2 * e);
    nrm.set(-dx, 1, dy).normalize(); v.addScaledVector(nrm, lift);
  }
  return v;
}
function drape(pts, step, lift) {
  const out = [];
  for (let s = 0; s < pts.length - 1; s++) {
    const [x0, y0] = pts[s], [x1, y1] = pts[s + 1], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / step));
    for (let t = 0; t < n; t++) out.push([x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n]);
  }
  out.push(pts[pts.length - 1]);
  return out.map(([x, y]) => S(x, y, lift));
}
function stats(pts) {           // 3D length, gain, loss on lidar
  const d = drape(pts, 3, 0); let len = 0, up = 0, dn = 0, ref = d[0].y;
  for (let i = 1; i < d.length; i++) {
    len += d[i].distanceTo(d[i - 1]); const dz = d[i].y - ref;   // 4 m hysteresis against lidar noise
    if (dz > 4) { up += dz; ref = d[i].y; } else if (dz < -4) { dn -= dz; ref = d[i].y; }
  }
  return {len, up, dn, z0: d[0].y + Z0, z1: d[d.length - 1].y + Z0};
}
function aspect(pts) {          // direction the face looks to (unit x,y)
  let gx = 0, gy = 0;
  for (const [x, y] of drape(pts, 10, 0).map(v => [v.x + W / 2, H / 2 - v.z])) {
    gx += hAt(x + 4, y) - hAt(x - 4, y); gy += hAt(x, y + 4) - hAt(x, y - 4);
  }
  const l = Math.hypot(gx, gy) || 1; return [-gx / l, -gy / l];
}
const dirName = ([x, y]) => ['N','NE','E','SE','S','SW','W','NW'][Math.round(((Math.atan2(x, y) * 180 / Math.PI) + 360) % 360 / 45) % 8];
const fmtT = h => { const m = Math.round(h * 60 / 5) * 5; return (m >= 60 ? Math.floor(m / 60) + ' h ' : '') + (m % 60 ? m % 60 + ' min' : ''); };
const din = s => { const th = s.len / 1000 / 4, tv = s.up / 300 + s.dn / 500; return Math.max(th, tv) + Math.min(th, tv) / 2; };

/* ---------- scene ---------- */
let renderer, scene, camera, controls, terrain, texRelief, texOrtho, texWinter, texSlope, slopeMesh, winterAppr, dirty = true;
const routeObj = new Map(), mats = [];
let trailsGroup, apprObjs = new Map(), descObjs = new Map(), sel = null, selD = null;

function init(reliefBmp) {
  renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(38, 1, 5, 60000);
  controls = new OrbitControls(camera, canvas);
  Object.assign(controls, {enableDamping: true, dampingFactor: .12, maxPolarAngle: 1.47, minDistance: 80, maxDistance: 14000, zoomToCursor: true, screenSpacePanning: false, rotateSpeed: .6});
  controls.addEventListener('change', () => dirty = true);

  // terrain mesh
  const pos = new Float32Array(NX * NY * 3), uv = new Float32Array(NX * NY * 2);
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const k = j * NX + i; pos[3 * k] = i * STEP - W / 2; pos[3 * k + 1] = HT[k] - Z0; pos[3 * k + 2] = j * STEP - H / 2;
    uv[2 * k] = i * STEP / W; uv[2 * k + 1] = j * STEP / H;
  }
  const idx = new Uint32Array((NX - 1) * (NY - 1) * 6); let q = 0;
  for (let j = 0; j < NY - 1; j++) for (let i = 0; i < NX - 1; i++) {
    const a = j * NX + i, b = a + 1, c = a + NX, d = c + 1; idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(new THREE.BufferAttribute(idx, 1));
  texRelief = tex(reliefBmp);
  terrain = new THREE.Mesh(g, new THREE.MeshBasicMaterial({map: texRelief, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 6}));
  scene.add(terrain);
  scene.add(skirt());

  buildTrails(); buildRoutes(); buildWinter(); buildLabels();
  resize(); new ResizeObserver(resize).observe(stage);
  home(false);
  $('load').remove();
  renderSide(); route();
  addEventListener('hashchange', route);
  wireUI();
  if (/debug/.test(location.search)) window.__dbg = {
    THREE, camera, controls, terrain, hAt, S, set: v => { dirty = true; return v; },
    view(cx, cy, cz, tx, ty, tz, fov) { camera.position.set(cx - W / 2, cz - Z0, H / 2 - cy); controls.target.set(tx - W / 2, tz - Z0, H / 2 - ty); if (fov) { camera.fov = fov; camera.updateProjectionMatrix(); } controls.update(); dirty = true; },
    pick(px, py) {
      const rc = canvas.getBoundingClientRect(), v = new THREE.Vector3((px / rc.width) * 2 - 1, -(py / rc.height) * 2 + 1, .5).unproject(camera).sub(camera.position).normalize();
      const p = camera.position.clone();
      for (let t = 0; t < 20000; t += 1) { p.addScaledVector(v, 1); const x = p.x + W / 2, y = H / 2 - p.z; if (x < 0 || y < 0 || x > W || y > H) continue; if (p.y < hAt(x, y) - Z0) return [Math.round(x), Math.round(y), Math.round(hAt(x, y))]; }
      return null;
    },
    lit() { const m = new THREE.MeshLambertMaterial({color: 0xdddddd}); terrain.geometry.computeVertexNormals(); terrain.material = m; const l = new THREE.DirectionalLight(0xffffff, 2.2); l.position.set(-1, 1.2, -1.5); scene.add(l, new THREE.AmbientLight(0xffffff, .9)); dirty = true; },
    mark(pts) { const g = new THREE.Group(); for (const [x, y] of pts) { const m = new THREE.Mesh(new THREE.SphereGeometry(4), new THREE.MeshBasicMaterial({color: 0xff0000})); m.position.copy(S(x, y, 3)); g.add(m); } scene.add(g); dirty = true; return g; },
    poly(pts, color = 0xff00ff) { const l = mkLine(drape(pts, 2, 3), lineMat({color, linewidth: 3})); scene.add(l); dirty = true; return l; },
  };
  requestAnimationFrame(loop);
}
function tex(bmp) {
  const t = new THREE.Texture(bmp); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy(); t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t;
}
function skirt() {
  const base = 980 - Z0, v = [], ring = [];
  for (let i = 0; i < NX; i++) ring.push([i, 0]);
  for (let j = 1; j < NY; j++) ring.push([NX - 1, j]);
  for (let i = NX - 2; i >= 0; i--) ring.push([i, NY - 1]);
  for (let j = NY - 2; j >= 0; j--) ring.push([0, j]);
  for (let n = 0; n < ring.length - 1; n++) {
    const p = ring[n].concat(), r = ring[n + 1];
    const A = [p[0] * STEP - W / 2, HT[p[1] * NX + p[0]] - Z0, p[1] * STEP - H / 2], B = [r[0] * STEP - W / 2, HT[r[1] * NX + r[0]] - Z0, r[1] * STEP - H / 2];
    v.push(...A, A[0], base, A[2], ...B, ...B, A[0], base, A[2], B[0], base, B[2]);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  const dark = matchMedia('(prefers-color-scheme: dark)').matches && document.documentElement.dataset.theme !== 'light';
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: dark ? 0x3a3b3d : 0xcfcbc2, side: THREE.DoubleSide}));
}
function lineMat(o) { const m = new LineMaterial(Object.assign({worldUnits: false, transparent: true}, o)); mats.push(m); return m; }
function mkLine(pts3, mat) {
  const g = new LineGeometry(); g.setPositions(pts3.flatMap(v => [v.x, v.y, v.z]));
  const l = new Line2(g, mat); l.computeLineDistances(); return l;
}
const TRAIL = {red: 0xd6211f, blue: 0x1f5fd6, green: 0x1d9a3a, yellow: 0xe9b500};
function buildTrails() {
  trailsGroup = new THREE.Group(); scene.add(trailsGroup);
  const buckets = {};
  for (const p of OSM.paths) {
    const key = p.k === 'marked' ? 'm_' + p.c : p.k;
    const pts = drape(p.pts, 4, 1.5);
    (buckets[key] ||= []);
    for (let i = 0; i < pts.length - 1; i++) buckets[key].push(pts[i].x, pts[i].y, pts[i].z, pts[i + 1].x, pts[i + 1].y, pts[i + 1].z);
  }
  for (const [k, arr] of Object.entries(buckets)) {
    const marked = k.startsWith('m_');
    const m = marked ? lineMat({color: TRAIL[k.slice(2)] ?? 0x555555, linewidth: 2.6})
      : k === 'path' ? lineMat({color: 0x4a4540, linewidth: 1.6, dashed: true, dashSize: 9, gapSize: 6, opacity: .85})
      : lineMat({color: 0x8a5a3c, linewidth: 1.5, dashed: true, dashSize: 4, gapSize: 6, opacity: .8});
    const g = new LineSegmentsGeometry(); g.setPositions(arr);
    const l = new LineSegments2(g, m); l.computeLineDistances(); l.renderOrder = 1; trailsGroup.add(l);
  }
}
function buildRoutes() {
  for (const a of R.approaches) {
    const pts = drape(a.pts, 3, 2);
    const casing = mkLine(pts, lineMat({color: 0xffffff, linewidth: 6, opacity: .9, depthWrite: false}));
    const l = mkLine(pts, lineMat({color: 0xe8590c, linewidth: 3.4, dashed: true, dashSize: 10, gapSize: 6}));
    casing.renderOrder = 2; l.renderOrder = 3; scene.add(casing, l);
    apprObjs.set(a.id, {casing, l, a, st: stats(a.pts)});
  }
  for (const d of R.descents || []) {
    const pts = drape(d.pts, 3, 2);
    const casing = mkLine(pts, lineMat({color: 0xffffff, linewidth: 6, opacity: .9, depthWrite: false}));
    const l = mkLine(pts, lineMat({color: 0x14866d, linewidth: 3.4, dashed: true, dashSize: 3, gapSize: 5}));
    casing.renderOrder = 2; l.renderOrder = 3; scene.add(casing, l);
    descObjs.set(d.id, {casing, l, a: d, pts, st: stats(d.pts)});
  }
  for (const r of R.routes) {
    const pts = drape(r.line, 2, 2.5);
    const casing = mkLine(pts, lineMat({color: 0xffffff, linewidth: 7, opacity: .95, depthWrite: false}));
    const l = mkLine(pts, lineMat({color: r.season?.includes('summer') ? 0x1f5bd8 : 0x5b7fd6, linewidth: 3.6}));
    casing.renderOrder = 4; l.renderOrder = 5; scene.add(casing, l);
    routeObj.set(r.id, {r, casing, l, pts, st: stats(r.line), asp: aspect(r.line)});
  }
}

/* ---------- winter: approaches coloured by avalanche terrain ---------- */
const WCOL = [0x343a46, 0xe8590c, 0xc1121f];
const isWinterRoute = r => r.season?.includes('winter');
function buildWinter() {
  winterAppr = new THREE.Group(); winterAppr.visible = false; scene.add(winterAppr);
  if (!WX) return;
  for (const [id, w] of [...Object.entries(WX.approaches), ...Object.entries(WX.descents || {})]) {
    const o = apprObjs.get(id) || descObjs.get(id); if (!o) continue; o.w = [];
    for (const [c, pts] of w.segs) {
      const p3 = drape(pts, 3, 2);
      const casing = mkLine(p3, lineMat({color: 0xffffff, linewidth: 6.5, opacity: .95, depthWrite: false}));
      const l = mkLine(p3, c ? lineMat({color: WCOL[c], linewidth: 4}) : lineMat({color: WCOL[0], linewidth: 3.2, dashed: true, dashSize: 10, gapSize: 6}));
      casing.renderOrder = 2; l.renderOrder = 3; winterAppr.add(casing, l); o.w.push({casing, l, c});
    }
  }
}
function applyMap() {
  terrain.material.map = vis.ortho && texOrtho ? texOrtho : vis.winter && texWinter ? texWinter : texRelief;
  terrain.material.needsUpdate = true; dirty = true;
}
async function setSlope(on) {
  const b = $('slope');
  if (on && !texSlope) {
    b.disabled = true;
    try {
      texSlope = tex(await bitmap('slope.png'));
      slopeMesh = new THREE.Mesh(terrain.geometry, new THREE.MeshBasicMaterial({map: texSlope, transparent: true, opacity: .5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 3}));
      slopeMesh.renderOrder = 1; scene.add(slopeMesh);
    } catch (e) { console.error(e); on = false; }
    b.disabled = false;
  }
  vis.slope = on; b.setAttribute('aria-pressed', on);
  if (slopeMesh) slopeMesh.visible = on;
  document.documentElement.classList.toggle('slopes', on);
  dirty = true;
}
async function setWinter(on) {
  const b = $('winter');
  if (on && !texWinter) {
    b.disabled = true;
    try { texWinter = tex(await bitmap('winter.jpg')); } catch (e) { console.error(e); on = false; }
    b.disabled = false;
  }
  vis.winter = on; b.setAttribute('aria-pressed', on);
  document.documentElement.classList.toggle('winter', on);
  if (on) st.season = 'winter'; else if (st.season === 'winter') st.season = 'all';
  if (on !== vis.slope) await setSlope(on);
  for (const o of [...apprObjs.values(), ...descObjs.values()]) o.l.visible = o.casing.visible = !on;
  winterAppr.visible = on;
  applyMap(); renderSide(true);
}
const wxLine = id => {
  const w = WX?.approaches[id] ?? WX?.descents?.[id]; if (!w || !vis.winter) return '';
  const [a, b, c] = w.len;
  return `<p class="note wx"><span class="sw" style="background:#c1121f"></span><b>${c} m</b> na stoku ≥30° · <span class="sw" style="background:#e8590c"></span><b>${b} m</b> pod stokami ≥30° · <span class="sw" style="background:#343a46"></span>${a} m poza nimi</p>`;
};

/* ---------- labels ---------- */
const MAJOR = new Set(['Kežmarský štít','Malý Kežmarský štít','Lomnický štít','Huncovský štít','Jastrabia veža','Kolový štít','Čierny štít','Baranie rohy','Spišský štít','Pyšný štít','Ľadový štít','Veľká Svišťovka','Malý Pyšný štít','Veľká Vidlová veža','Ušatá veža']);
let labels = [];
function addLabel(text, sub, x, y, kind, prio, near, extra) {
  const el = document.createElement('div'); el.className = 'lab ' + kind;
  el.innerHTML = '<span class="t">' + esc(text) + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</span>';
  if (extra?.title) el.title = extra.title;
  labelsEl.append(el);
  const L = {el, p: S(x, y, kind === 'lake' ? 2 : 6), prio, near, w: 0, h: 0, ...extra}; labels.push(L); return L;
}
function buildLabels() {
  for (const p of OSM.points) {
    if (!p.n) continue;
    const ele = p.ele ? p.ele + ' m' : '';
    const title = p.pl ? p.n + ' · ' + p.pl : p.n;
    if (p.k === 'hut') addLabel(p.n, ele, p.x, p.y, 'dot hut', 0, 0, {title});
    else if (p.k === 'peak' && MAJOR.has(p.n)) addLabel(p.n, ele, p.x, p.y, 'dot', 1, 0, {title});
    else if (p.k === 'peak') addLabel(p.n, ele, p.x, p.y, 'dot p2', 3, 1600, {title});
    else if (p.k === 'saddle') addLabel(p.n, ele, p.x, p.y, 'dot p2', 4, 1200, {title});
    else addLabel(p.n, '', p.x, p.y, 'p2', 5, 1000, {title});
  }
  const seenL = new Set();
  for (const l of OSM.lakes) if (!seenL.has(l.name) && seenL.add(l.name)) addLabel(l.name, '', l.x, l.y, 'lake', 2, l.name.length > 14 ? 2500 : 0, {title: l.pl || l.name});
  R.routes.forEach((r, i) => {
    const L = addLabel(String(i + 1), '', r.line[0][0], r.line[0][1], 'start', 1.5, 2600, {route: r.id, title: r.name + ' – start'});
    L.el.style.pointerEvents = 'auto'; L.el.style.cursor = 'pointer';
    L.el.addEventListener('click', () => location.hash = r.id);
  });
}
const tmp = new THREE.Vector3();
function occluded(p) {
  const c = camera.position, n = 40;
  for (let i = 1; i < n; i++) {
    const t = i / n * .985; tmp.lerpVectors(c, p, t);
    const x = tmp.x + W / 2, y = H / 2 - tmp.z;
    if (x < 0 || y < 0 || x > W || y > H) continue;
    if (tmp.y < hAt(x, y) - Z0 - 3) return true;
  }
  return false;
}
function placeLabels() {
  const w = stage.clientWidth, h = stage.clientHeight, placed = [], vis = [];
  for (const L of labels) {
    if (L.route && sel && L.route !== sel) { L.on = false; continue; }
    if (L.route && vis.winter && L.route !== sel && !isWinterRoute(routeObj.get(L.route).r)) { L.on = false; continue; }
    const d = camera.position.distanceTo(L.p);
    if (L.near && d > L.near && !(L.route && sel === L.route)) { L.on = false; continue; }
    tmp.copy(L.p).project(camera);
    if (tmp.z > 1 || tmp.x < -1.1 || tmp.x > 1.1 || tmp.y < -1.1 || tmp.y > 1.1) { L.on = false; continue; }
    L.sx = (tmp.x + 1) / 2 * w; L.sy = (1 - tmp.y) / 2 * h; L.d = d; vis.push(L);
  }
  vis.sort((a, b) => (a.route === sel ? -1 : 0) - (b.route === sel ? -1 : 0) || a.prio - b.prio || a.d - b.d);
  for (const L of vis) {
    if (!L.w) { const t = L.el.firstChild; L.w = t.offsetWidth || 60; L.h = t.offsetHeight || 18; }
    const lake = L.el.classList.contains('lake');
    const r = lake ? [L.sx - L.w / 2, L.sy - L.h / 2, L.sx + L.w / 2, L.sy + L.h / 2] : [L.sx - L.w / 2 - 2, L.sy - L.h - 9, L.sx + L.w / 2 + 2, L.sy + 3];
    if (placed.some(o => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1])) { L.on = false; continue; }
    if (occluded(L.p)) { L.on = false; continue; }
    placed.push(r); L.on = true;
  }
  for (const L of labels) {
    L.el.style.display = L.on ? '' : 'none';
    if (L.on) L.el.style.transform = `translate(${L.sx.toFixed(1)}px,${L.sy.toFixed(1)}px)`;
    if (L.route) L.el.classList.toggle('on', L.route === sel);
  }
}

/* ---------- loop / view ---------- */
let anim = null, lastLab = 0;
const northIcon = document.querySelector('#north svg');
function loop(t) {
  requestAnimationFrame(loop);
  if (anim) {
    const k = Math.min(1, (t - anim.t0) / anim.dur), e = k < .5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2;
    camera.position.lerpVectors(anim.p0, anim.p1, e); controls.target.lerpVectors(anim.q0, anim.q1, e);
    if (k >= 1) anim = null; dirty = true;
  }
  const moved = controls.update();
  if (moved || dirty) {
    renderer.render(scene, camera);
    const az = Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z);
    northIcon.style.transform = `rotate(${(az * 180 / Math.PI).toFixed(1)}deg)`;
    if (t - lastLab > 60 || !anim) { placeLabels(); lastLab = t; }
    dirty = false;
  }
}
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  for (const m of mats) m.resolution.set(w, h);
  dirty = true;
}
function fly(target, pos, animate = true) {
  if (!animate || reduce) { controls.target.copy(target); camera.position.copy(pos); dirty = true; return; }
  anim = {t0: performance.now(), dur: 1300, p0: camera.position.clone(), p1: pos, q0: controls.target.clone(), q1: target};
}
const hut = () => OSM.points.find(p => p.k === 'hut' && /Zelenom/.test(p.n));
function home(animate = true) {
  const a = hut(), b = OSM.points.find(p => p.n === 'Kežmarský štít');
  const tx = (a.x + b.x) / 2 - 150, ty = (a.y + b.y) / 2;
  const tgt = S(tx, ty, 0); tgt.y = 2000 - Z0;
  fly(tgt, new THREE.Vector3(tgt.x + 1900, tgt.y + 2300, tgt.z - 3900), animate);
}
function focusRoute(id, animate = true) {
  const o = routeObj.get(id); if (!o) return;
  const box = new THREE.Box3().setFromPoints(o.pts), c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y * 1.3, sz.z, 250), dist = r * 2.3 + 350, [ax, ay] = o.r.view ?? o.asp, el = .42;
  const pos = new THREE.Vector3(c.x + ax * Math.cos(el) * dist, c.y + Math.sin(el) * dist, c.z - ay * Math.cos(el) * dist);
  fly(c, pos, animate);
}

/* ---------- selection & styles ---------- */
function setSel(id) {
  sel = id;
  for (const [rid, o] of routeObj) {
    const on = rid === id, dim = (id && !on) || (!on && vis.winter && !isWinterRoute(o.r));
    o.l.material.color.set(on ? 0x0b3aa8 : (o.r.season?.includes('summer') ? 0x1f5bd8 : 0x5b7fd6));
    o.l.material.linewidth = on ? 5 : 3.6; o.casing.material.linewidth = on ? 9 : 7;
    o.l.material.opacity = dim ? .35 : 1; o.casing.material.opacity = dim ? .3 : .95;
  }
  const ap = id && routeObj.get(id)?.r.approach;
  for (const [aid, o] of apprObjs) {
    const on = aid === ap, dim = id && !on;
    o.l.material.opacity = dim ? .25 : 1; o.casing.material.opacity = dim ? .2 : .9;
    o.l.material.linewidth = on ? 4.4 : 3.4;
    for (const s of o.w || []) { s.l.material.opacity = dim ? .25 : 1; s.casing.material.opacity = dim ? .2 : .95; s.l.material.linewidth = (s.c ? 4 : 3.2) + (on ? 1 : 0); }
  }
  const rd = id && routeObj.get(id)?.r.descents;
  for (const [did, o] of descObjs) {
    const on = rd?.includes(did) || did === selD, dim = (id || selD) && !on, hot = did === selD;
    o.l.material.opacity = dim ? .25 : 1; o.casing.material.opacity = dim ? .2 : .9;
    o.l.material.linewidth = hot ? 5 : 3.4;
    for (const s of o.w || []) { s.l.material.opacity = dim ? .25 : 1; s.casing.material.opacity = dim ? .2 : .95; s.l.material.linewidth = (s.c ? 4 : 3.2) + (hot ? 1 : 0); }
  }
  dirty = true;
}
function showDescent(did) {
  const o = descObjs.get(did); if (!o) return;
  selD = did; setSel(sel);
  const box = new THREE.Box3().setFromPoints(o.pts), c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3());
  const v = camera.position.clone().sub(controls.target); v.y = 0; v.normalize();
  const dist = Math.max(sz.x, sz.z, sz.y * 1.5, 400) * 1.5 + 400;
  fly(c, c.clone().addScaledVector(v, dist * .75).add(new THREE.Vector3(0, dist * .8, 0)));
}
const descBox = (o, full) => `<div class="box"><h3><span class="sw" style="background:repeating-linear-gradient(90deg,#14866d 0 3px,transparent 3px 7px)"></span>${esc(o.a.pl ? o.a.name : o.a.name)}</h3>
  <p class="note" style="margin-top:0">${[o.a.grade, o.a.time, o.a.season?.includes('winter') ? 'lato i zima' : 'tylko latem'].filter(Boolean).map(esc).join(' · ')}</p>
  ${full ? `<p>${esc(o.a.desc)}</p>` : ''}
  <p class="note">${(o.st.len / 1000).toFixed(1)} km · ↓ ${Math.round(o.st.dn)} m · ↑ ${Math.round(o.st.up)} m · start ${Math.round(o.st.z0)} m</p>${wxLine(o.a.id)}
  <div class="btnrow" style="margin-top:6px"><button class="btn o" data-d="${esc(o.a.id)}">Pokaż zejście</button></div></div>`;

/* ---------- sidebar ---------- */
const st = {season: 'all', wall: 'all'};
const SEAS = {all: 'Wszystkie', summer: 'Lato', winter: 'Zima'};
function badges(r) {
  return (r.grade ? `<span class="b">${esc(r.grade)}</span>` : '') + (r.wgrade ? `<span class="b win">zima ${esc(r.wgrade)}</span>` : '');
}
function renderSide(still) {
  selD = null;
  const id = decodeURIComponent(location.hash.slice(1));
  if (id === 'o-danych') return renderAbout();
  const o = routeObj.get(id);
  setSel(o ? id : null);
  if (o) return renderRoute(o, still);
  const walls = [...new Set(R.routes.map(r => r.wall))];
  const list = R.routes.map((r, i) => [r, i]).filter(([r]) => (st.season === 'all' || r.season?.includes(st.season)) && (st.wall === 'all' || r.wall === st.wall));
  const a0 = [...apprObjs.values()];
  side.innerHTML = `
    <h1>Dolina Zeleného plesa</h1>
    <p class="lead">Tatry Wysokie, Słowacja · próbny model 3D z lidaru 1 m. Ściany Kežmarskiego i Małego Kežmarskiego, Jastrzębia Turnia, Kołowy i Czarny, z podejściami od schroniska (1548 m).</p>
    <h2>Pora roku</h2>
    <div class="chips">${Object.entries(SEAS).map(([k, v]) => `<button class="chip" data-s="${k}" aria-pressed="${st.season === k}">${v}</button>`).join('')}</div>
    <h2>Ściana</h2>
    <div class="chips"><button class="chip" data-w="all" aria-pressed="${st.wall === 'all'}">Wszystkie</button>${walls.map(w => `<button class="chip" data-w="${esc(w)}" aria-pressed="${st.wall === w}">${esc(w)}</button>`).join('')}</div>
    ${vis.winter ? `<div class="box wbox"><h3>Warstwa zimowa</h3><p>Teren pod śniegiem, nachylenie stoków w klasach lawinowych i podejścia pokolorowane według tego, czy prowadzą po stokach ≥30° albo pod nimi. Drogi bez zimowych przejść w źródłach są przygaszone.</p><p class="note">W TANAP-ie szlaki powyżej schronisk są zamknięte od 1 listopada do 15 czerwca. Zimą poza szlakami poruszają się wspinacze na zasadach regulaminu parku. Sprawdź komunikat lawinowy <a href="https://www.laviny.sk" target="_blank" rel="noopener">laviny.sk</a>.</p></div>` : ''}
    <p class="count"><b>${list.length}</b> dróg na mapie</p>
    <ul class="list">${list.map(([r, i]) => `<li class="${r.season?.includes('summer') ? '' : 'w'}"><button data-r="${esc(r.id)}"><span class="nm">${i + 1}. ${esc(r.name)}</span><span class="meta">${badges(r)}<span>${esc(r.wall)}</span></span></button></li>`).join('') || '<li>Brak dróg dla tego filtra.</li>'}</ul>
    <h2>Podejścia ze schroniska</h2>
    ${a0.map(o => `<div class="box"><h3><span class="sw" style="background:var(--appr)"></span>${esc(o.a.name)}</h3><p>${esc(o.a.desc)}</p><p class="note">${o.a.time ? 'Przewodnik: <b>' + esc(o.a.time) + '</b> · ' : ''}${(o.st.len / 1000).toFixed(1)} km · ↑ ${Math.round(o.st.up)} m · DIN ${fmtT(din(o.st))}</p>${wxLine(o.a.id)}</div>`).join('')}
    ${descObjs.size ? `<h2>Zejścia z Małego Kežmarskiego</h2>${[...descObjs.values()].map(o => descBox(o, true)).join('')}` : ''}
    <p class="note">Linie dróg są narysowane schematycznie na modelu lidar na podstawie opisów i topo ze źródeł podanych przy każdej drodze. To pomoc w orientacji, nie topo: przed wyjściem sprawdź przewodnik.</p>`;
  side.querySelectorAll('[data-s]').forEach(b => b.onclick = () => {
    const k = b.dataset.s;
    if (k === 'winter' && !vis.winter) return setWinter(true);
    if (k === 'summer' && vis.winter) { setWinter(false).then(() => { st.season = 'summer'; renderSide(true); }); return; }
    st.season = k; renderSide();
  });
  side.querySelectorAll('[data-w]').forEach(b => b.onclick = () => { st.wall = b.dataset.w; renderSide(); });
  side.querySelectorAll('[data-r]').forEach(b => b.onclick = () => location.hash = b.dataset.r);
  side.querySelectorAll('[data-d]').forEach(b => b.onclick = () => showDescent(b.dataset.d));
  dirty = true;
}
function renderRoute(o, still) {
  const r = o.r, a = apprObjs.get(r.approach), s = o.st;
  const rows = [
    ['Trudność (lato)', r.grade], ['Zima', r.wgrade], ['Długość drogi', r.len], ['Wysokość ściany (lidar)', Math.round(s.z1 - s.z0) + ' m'],
    ['Start (lidar)', Math.round(s.z0) + ' m n.p.m.'], ['Koniec', Math.round(s.z1) + ' m n.p.m.'], ['Wystawa ściany', dirName(o.asp)], ['Pierwsze przejście', r.fa],
  ].filter(x => x[1]);
  side.innerHTML = `
    <button class="back" id="bk">← wszystkie drogi</button>
    <h1>${esc(r.name)}</h1>
    ${r.pl ? `<p class="lead">${esc(r.pl)}</p>` : ''}
    <div class="chips">${badges(r)}<span class="b dark">${esc(r.wall)}</span></div>
    ${r.desc ? `<p>${esc(r.desc)}</p>` : ''}
    <div class="btnrow"><button class="btn" id="show">Pokaż w 3D</button><button class="btn o" id="gpx">Kopiuj GPX</button></div>
    <p class="note" id="gpxmsg"></p>
    <dl class="stats">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
    ${a ? `<div class="box"><h3><span class="sw" style="background:var(--appr)"></span>Podejście: ${esc(a.a.name)}</h3><p>${esc(a.a.desc)}</p><p class="note">Od schroniska: ${a.a.time ? 'przewodnik <b>' + esc(a.a.time) + '</b> · ' : ''}${(a.st.len / 1000).toFixed(1)} km · ↑ ${Math.round(a.st.up)} m · DIN ${fmtT(din(a.st))}</p>${wxLine(a.a.id)}</div>` : ''}
    ${vis.winter && !isWinterRoute(r) ? `<div class="box wbox"><h3>Zimą</h3><p>Źródła nie podają zimowych przejść tej drogi.</p></div>` : ''}
    ${r.startDesc ? `<div class="box"><h3><span class="sw" style="background:var(--route)"></span>Start drogi</h3><p>${esc(r.startDesc)}</p></div>` : ''}
    ${r.descent ? `<div class="box"><h3>Zejście</h3><p>${esc(r.descent)}</p></div>` : ''}
    ${r.descents?.length ? `<h2>Zejścia na mapie</h2>${r.descents.map(d => descObjs.get(d)).filter(Boolean).map(o => descBox(o, false)).join('')}` : ''}
    ${r.src?.length ? `<h2>Źródła</h2><div class="src">${r.src.map(u => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\/(www\.)?/, ''))}</a>`).join('')}</div>` : ''}
    <p class="note">Linia drogi to schemat narysowany na modelu lidar na podstawie opisów, nie ślad GPS. Sprawdź topo przed wyjściem.</p>`;
  $('bk').onclick = () => { history.pushState('', '', location.pathname + location.search); renderSide(); home(); };
  $('show').onclick = () => { selD = null; setSel(r.id); focusRoute(r.id); };
  side.querySelectorAll('[data-d]').forEach(b => b.onclick = () => showDescent(b.dataset.d));
  $('gpx').onclick = async () => {
    try { await navigator.clipboard.writeText(gpx(r, a?.a, (r.descents || []).map(d => descObjs.get(d)?.a).filter(Boolean))); $('gpxmsg').textContent = 'GPX skopiowany do schowka.'; }
    catch { $('gpxmsg').textContent = 'Przeglądarka nie pozwoliła skopiować.'; }
  };
  if (!still) focusRoute(r.id);
}
function renderAbout() {
  setSel(null);
  side.innerHTML = `<button class="back" id="bk">← wszystkie drogi</button><h1>O danych</h1>
  <p><b>Teren:</b> DMR 5.0, lotniczy skaning laserowy Słowacji, siatka 1 m (ÚGKK SR, usługa INSPIRE WCS). Obszar 5,8 × 5,5 km. Siatka 3D co 5 m, cieniowanie liczone z pełnego 1 m. Usługa podaje wysokości elipsoidalne (ETRS89), więc model obniżono o 42,4 m. Po tej poprawce 14 szczytów zgadza się z wysokościami oficjalnymi z dokładnością do kilku metrów.</p>
  <p><b>Ortofotomapa:</b> ZBGIS Ortofotomozaika SR (ÚGKK SR), ok. 1,4 m/piksel.</p>
  <p><b>Szlaki, szczyty, przełęcze, stawy:</b> OpenStreetMap (ODbL). Ścieżki poza szlakami pochodzą z OSM; w TANAP-ie poza szlakami mogą się poruszać tylko wspinacze zgodnie z regulaminem parku.</p>
  <p><b>Zejścia z Małego Kežmarskiego:</b> trzy warianty z tatry.nfo.sk, drytooling.pl, summitpost i pl.wikipedii. Narysowane po ścieżkach z OSM (część obrysowana przez maperów z lidaru), odcinek z Huncovského sedla do kotła odtworzony z modelu terenu. Linia Nemeckého rebríka zaczyna się na Ušatym sedle, nie na szczycie: to zejście dla zespołów kończących drogę na Drabinie.</p>
  <p><b>Drogi:</b> opisy z tatry.nfo.sk, miropeto.sk, drytooling.pl i innych źródeł podanych przy drodze. Linie i miejsca startu narysowane ręcznie na modelu lidar, więc są przybliżone.</p>
  <p><b>Warstwa zimowa:</b> tekstura śniegu liczona z lidaru (śnieg nie utrzymuje się powyżej ok. 55° nachylenia, więc tam widać skałę; las świerkowy z ortofotomapy). Nachylenie stoków liczone z lidaru wygładzonego do ok. 3 m, w klasach 30–35°, 35–40°, 40–45° i powyżej 45°.</p>
  <p><b>Ekspozycja lawinowa podejść:</b> co 10 m sprawdzam, czy ścieżka biegnie po stoku ≥30° (w promieniu ok. 10 m) albo leży w zasięgu stoków ≥30°, które spływają w jej stronę i są widoczne pod kątem α ≥ 22° (prosty model kąta alfa, bez grzbietów zasłaniających ścieżkę). To geometria terenu, nie ocena zagrożenia: nie zna śniegu, wiatru ani pogody. Decyzję podejmuj na podstawie komunikatu lawinowego i warunków na miejscu.</p>
  <p class="note">Czasy podejść liczone normą DIN 33466 z długości i przewyższenia na lidarze, bez śniegu. Zimą licz więcej.</p>`;
  $('bk').onclick = () => { history.pushState('', '', location.pathname + location.search); renderSide(); };
}
function route() { renderSide(); if (!location.hash) home(); }
function gpx(r, a, ds = []) {
  const pt = (x, y) => { const ll = toLL(x, y); return `<trkpt lat="${ll[1].toFixed(6)}" lon="${ll[0].toFixed(6)}"><ele>${hAt(x, y).toFixed(1)}</ele></trkpt>`; };
  const seg = (n, pts) => `<trk><name>${esc(n)}</name><trkseg>${pts.map(p => pt(...p)).join('')}</trkseg></trk>`;
  return `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="tatry3d" xmlns="http://www.topografix.com/GPX/1/1">${a ? seg('Podejście: ' + a.name, a.pts) : ''}${seg(r.name, r.line)}${ds.map(d => seg('Zejście: ' + d.name, d.pts)).join('')}</gpx>`;
}
// UTM 34N (EPSG:3046) -> WGS84, enough for GPX
function toLL(x, y) {
  const E = EXT.E0 + x - 500000, N = EXT.N0 + y, k0 = .9996, a = 6378137, f = 1 / 298.257222101, e2 = f * (2 - f), ep = e2 / (1 - e2);
  const M = N / k0, mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256)), e1 = (1 - Math.sqrt(1 - e2)) / (1 + Math.sqrt(1 - e2));
  const p = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * Math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * Math.sin(4 * mu) + (151 * e1 ** 3 / 96) * Math.sin(6 * mu);
  const C = ep * Math.cos(p) ** 2, T = Math.tan(p) ** 2, Nn = a / Math.sqrt(1 - e2 * Math.sin(p) ** 2), Rr = a * (1 - e2) / (1 - e2 * Math.sin(p) ** 2) ** 1.5, D = E / (Nn * k0);
  const lat = p - (Nn * Math.tan(p) / Rr) * (D * D / 2 - (5 + 3 * T + 10 * C - 4 * C * C - 9 * ep) * D ** 4 / 24 + (61 + 90 * T + 298 * C + 45 * T * T - 252 * ep - 3 * C * C) * D ** 6 / 720);
  const lon = (D - (1 + 2 * T + C) * D ** 3 / 6 + (5 - 2 * C + 28 * T - 3 * C * C + 8 * ep + 24 * T * T) * D ** 5 / 120) / Math.cos(p);
  return [21 + lon * 180 / Math.PI, lat * 180 / Math.PI];
}

/* ---------- controls UI ---------- */
function wireUI() {
  const dolly = k => { const v = camera.position.clone().sub(controls.target).multiplyScalar(k); fly(controls.target.clone(), controls.target.clone().add(v)); };
  $('zin').onclick = () => dolly(.6); $('zout').onclick = () => dolly(1.6);
  $('north').onclick = () => { const v = camera.position.clone().sub(controls.target), hz = Math.hypot(v.x, v.z); fly(controls.target.clone(), controls.target.clone().add(new THREE.Vector3(0, v.y, hz))); };
  $('reset').onclick = () => { if (location.hash) history.pushState('', '', location.pathname + location.search); renderSide(); home(); };
  $('look').onclick = async e => {
    const b = e.currentTarget; let on = !vis.ortho;
    if (on && !texOrtho) { b.disabled = true; try { texOrtho = tex(await bitmap('ortho.jpg')); } catch (err) { console.error(err); on = false; } b.disabled = false; }
    vis.ortho = on; b.setAttribute('aria-pressed', on); applyMap();
  };
  $('winter').onclick = () => setWinter(!vis.winter);
  $('slope').onclick = () => setSlope(!vis.slope);
  $('trails').onclick = e => { const b = e.currentTarget, on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); trailsGroup.visible = on; dirty = true; };
  $('aboutBtn').onclick = () => { location.hash = 'o-danych'; };
  // click on a route line in 3D
  let down = null;
  canvas.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
  canvas.addEventListener('pointerup', e => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
    const rc = canvas.getBoundingClientRect(), mx = e.clientX - rc.left, my = e.clientY - rc.top;
    let best = null, bd = 14;
    for (const [id, o] of routeObj) for (let i = 0; i < o.pts.length; i += 3) {
      tmp.copy(o.pts[i]).project(camera); if (tmp.z > 1) continue;
      const d = Math.hypot((tmp.x + 1) / 2 * rc.width - mx, (1 - tmp.y) / 2 * rc.height - my);
      if (d < bd) { bd = d; best = id; }
    }
    if (best) location.hash = best;
  });
}
async function start() {
try {
  [OSM, R, WX] = await Promise.all([json('osm.json'), json('routes.json?v=3'), json('winter.json?v=3').catch(e => (console.error(e), null))]);
  EXT = OSM.extent; W = EXT.W; H = EXT.H; STEP = EXT.step; NX = EXT.nx; NY = EXT.ny;
  const [hb, rb] = await Promise.all([bitmap('height.png'), bitmap('relief.jpg')]);
  const cv = document.createElement('canvas'); cv.width = NX; cv.height = NY;
  const cx = cv.getContext('2d', {willReadFrequently: true}); cx.drawImage(hb, 0, 0);
  const px = cx.getImageData(0, 0, NX, NY).data; HT = new Float32Array(NX * NY);
  for (let k = 0; k < NX * NY; k++) HT[k] = (px[4 * k] * 256 + px[4 * k + 1]) / 10 + EXT.hbase;
  init(rb);
  if (/[?&]zima\b/.test(location.search)) setWinter(true);
} catch (e) { $('load').innerHTML = '<div class="err">Nie udało się wczytać mapy: ' + esc(e.message) + '</div>'; throw e; }
}
start();
}

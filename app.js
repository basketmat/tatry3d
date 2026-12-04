import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const stage = $('stage'), canvas = $('c'), labelsEl = $('labels');

/* ---------- loading ---------- */
let got = 0; const EXPECT = 2.7e6;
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

let D, V, EXT, HT, NX, NY, STEP, W, H, Z0 = 600;
const VEX = 1.4;   // vertical exaggeration of the overview (the valley models are true scale)
function hAt(x, y) {
  const gi = Math.min(Math.max(x / STEP, 0), NX - 1.001), gj = Math.min(Math.max((H - y) / STEP, 0), NY - 1.001);
  const i = gi | 0, j = gj | 0, fx = gi - i, fy = gj - j, k = j * NX + i;
  const a = HT[k], b = HT[k + 1], c = HT[k + NX], d = HT[k + NX + 1];
  return fx + fy <= 1 ? a + (b - a) * fx + (c - a) * fy : d + (c - d) * (1 - fx) + (b - d) * (1 - fy);
}
const S = (x, y, lift = 0) => new THREE.Vector3(x - W / 2, (hAt(x, y) - Z0) * VEX + lift, H / 2 - y);

/* ---------- what to label (local names; Polish in the tooltip) ---------- */
const PEAKS = [
  ['Gerlachovský štít'], ['Lomnický štít'], ['Ľadový štít'], ['Kežmarský štít'], ['Vysoká'], ['Rysy'], ['Kriváň'], ['Slavkovský štít'],
  ['Mięguszowiecki Szczyt Wielki', 'Mięguszowiecki Szczyt'], ['Jahňací štít'], ['Havran'], ['Świnica', 'Świnica'], ['Kozi Wierch'],
  ['Kasprowy Wierch', 'Kasprowy Wierch'], ['Wielki Giewont', 'Giewont'], ['Starorobociański Wierch', 'Starorobociański Wierch'],
  ['Wołowiec', 'Wołowiec', 1800], ['Bystrá'], ['Baníkov'], ['Ostrý Roháč'], ['Sivý vrch'], ['Kominiarski Wierch'], ['Kopa Kondracka', 'Kopa Kondracka'],
];
const TOWNS = ['Zakopane', 'Kościelisko', 'Vysoké Tatry', 'Ždiar', 'Tatranská Javorina', 'Zuberec', 'Pribylina', 'Veľká Lomnica', 'Murzasichle', 'Witów'];
const LAKES = ['Morskie Oko', 'Štrbské pleso', 'Wielki Staw Polski', 'Popradské pleso', 'Veľké Hincovo pleso'];

/* ---------- scene ---------- */
let renderer, scene, camera, controls, terrain, dirty = true;
function init(relief) {
  renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(36, 1, 50, 400000);
  controls = new OrbitControls(camera, canvas);
  Object.assign(controls, {enableDamping: true, dampingFactor: .12, maxPolarAngle: 1.42, minDistance: 1500, maxDistance: 110000, zoomToCursor: true, screenSpacePanning: false, rotateSpeed: .6});
  controls.addEventListener('change', () => dirty = true);
  const pos = new Float32Array(NX * NY * 3), uv = new Float32Array(NX * NY * 2);
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const k = j * NX + i; pos[3 * k] = i * STEP - W / 2; pos[3 * k + 1] = (HT[k] - Z0) * VEX; pos[3 * k + 2] = j * STEP - H / 2;
    uv[2 * k] = i * STEP / W; uv[2 * k + 1] = j * STEP / H;
  }
  const idx = new Uint32Array((NX - 1) * (NY - 1) * 6); let q = 0;
  for (let j = 0; j < NY - 1; j++) for (let i = 0; i < NX - 1; i++) {
    const a = j * NX + i, b = a + 1, c = a + NX, d = c + 1; idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(new THREE.BufferAttribute(idx, 1));
  const t = new THREE.Texture(relief); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true;
  terrain = new THREE.Mesh(g, new THREE.MeshBasicMaterial({map: t}));
  scene.add(terrain, skirt());
  buildLabels(); renderSide();
  resize(); new ResizeObserver(resize).observe(stage);
  home(false);
  $('load').remove();
  wireUI();
  requestAnimationFrame(loop);
}
function skirt() {
  const base = (300 - Z0) * VEX, v = [], ring = [];
  for (let i = 0; i < NX; i++) ring.push([i, 0]);
  for (let j = 1; j < NY; j++) ring.push([NX - 1, j]);
  for (let i = NX - 2; i >= 0; i--) ring.push([i, NY - 1]);
  for (let j = NY - 2; j >= 0; j--) ring.push([0, j]);
  for (let n = 0; n < ring.length - 1; n++) {
    const p = ring[n], r = ring[n + 1];
    const A = [p[0] * STEP - W / 2, (HT[p[1] * NX + p[0]] - Z0) * VEX, p[1] * STEP - H / 2], B = [r[0] * STEP - W / 2, (HT[r[1] * NX + r[0]] - Z0) * VEX, r[1] * STEP - H / 2];
    v.push(...A, A[0], base, A[2], ...B, ...B, A[0], base, A[2], B[0], base, B[2]);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  const dark = matchMedia('(prefers-color-scheme: dark)').matches;
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: dark ? 0x3a3b3d : 0xcfcbc2, side: THREE.DoubleSide}));
}

/* ---------- labels ---------- */
let labels = [];
function addLabel(text, sub, x, y, kind, prio, near, extra = {}) {
  const el = document.createElement('div'); el.className = 'lab ' + kind;
  el.innerHTML = '<span class="t">' + esc(text) + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</span>';
  if (extra.title) el.title = extra.title;
  labelsEl.append(el);
  const L = {el, p: S(x, y, kind.includes('valley') ? 30 : 15), prio, near, w: 0, h: 0, ...extra}; labels.push(L); return L;
}
function buildLabels() {
  for (const v of V) {
    const L = addLabel(v.name, '', v.x, v.y, 'valley', -1, 0, {title: v.pl + ' – otwórz mapę 3D', valley: v.id});
    L.el.setAttribute('role', 'link'); L.el.tabIndex = 0;
    L.el.addEventListener('click', () => location.href = v.href);
    L.el.addEventListener('keydown', e => { if (e.key === 'Enter') location.href = v.href; });
  }
  for (const [m, label, minEle] of PEAKS) {
    const p = D.peaks.filter(p => p.n.includes(m) && (!minEle || p.ele >= minEle)).sort((a, b) => b.ele - a.ele)[0];
    if (!p) continue;
    const name = label || p.n.split(' / ')[0];
    addLabel(name, p.ele + ' m', p.x, p.y, p.ele >= 2400 ? 'dot' : 'dot p2', p.ele >= 2400 ? 1 + (2700 - p.ele) / 1000 : 3 + (2700 - p.ele) / 1000, p.ele >= 2400 ? 0 : 70000, {title: p.pl && p.pl !== name ? p.n + ' · ' + p.pl : p.n});
  }
  for (const t of TOWNS) { const p = D.places.find(p => p.n === t); if (p) addLabel(p.n === 'Vysoké Tatry' ? 'Smokovce' : p.n, '', p.x, p.y, 'town', 2, 0, {title: p.n}); }
  for (const n of LAKES) { const l = D.lakes.find(l => l.n === n); if (l) addLabel(l.n, '', l.x, l.y, 'lake', 4, 30000, {title: l.pl || l.n}); }
}
const tmp = new THREE.Vector3();
function occluded(p) {
  const c = camera.position, dist = c.distanceTo(p), end = Math.max(0, 1 - 400 / dist), n = 64;
  for (let i = 1; i <= n; i++) {
    tmp.lerpVectors(c, p, end * i / n);
    const x = tmp.x + W / 2, y = H / 2 - tmp.z;
    if (x < 0 || y < 0 || x > W || y > H) continue;
    if (tmp.y < (hAt(x, y) - Z0) * VEX - 15) return true;
  }
  return false;
}
function placeLabels() {
  const w = stage.clientWidth, h = stage.clientHeight, placed = [], vis = [];
  for (const L of labels) {
    const d = camera.position.distanceTo(L.p);
    if (L.near && d > L.near) { L.on = false; continue; }
    tmp.copy(L.p).project(camera);
    if (tmp.z > 1 || tmp.x < -1.1 || tmp.x > 1.1 || tmp.y < -1.1 || tmp.y > 1.1) { L.on = false; continue; }
    L.sx = (tmp.x + 1) / 2 * w; L.sy = (1 - tmp.y) / 2 * h; L.d = d; vis.push(L);
  }
  vis.sort((a, b) => a.prio - b.prio || a.d - b.d);
  for (const L of vis) {
    if (!L.w) { const t = L.el.firstChild; L.w = t.offsetWidth || 60; L.h = t.offsetHeight || 18; }
    const mid = L.el.classList.contains('lake') || L.el.classList.contains('town');
    const r = mid ? [L.sx - L.w / 2, L.sy - L.h / 2, L.sx + L.w / 2, L.sy + L.h / 2] : [L.sx - L.w / 2 - 2, L.sy - L.h - (L.valley ? 18 : 9), L.sx + L.w / 2 + 2, L.sy + (L.valley ? 10 : 3)];
    if (!L.valley && placed.some(o => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1])) { L.on = false; continue; }
    if (!L.valley && occluded(L.p)) { L.on = false; continue; }
    placed.push(r); L.on = true;
  }
  for (const L of labels) {
    L.el.style.display = L.on ? '' : 'none';
    if (L.on) L.el.style.transform = `translate(${L.sx.toFixed(1)}px,${L.sy.toFixed(1)}px)`;
  }
}

/* ---------- view ---------- */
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
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = true;
}
function fly(target, pos, animate = true) {
  if (!animate || reduce) { controls.target.copy(target); camera.position.copy(pos); dirty = true; return; }
  anim = {t0: performance.now(), dur: 1400, p0: camera.position.clone(), p1: pos, q0: controls.target.clone(), q1: target};
}
function home(animate = true) {
  // from the north (Podhale side), looking south across the range
  const narrow = stage.clientWidth < 700, tgt = new THREE.Vector3(narrow ? 11500 : -500, (1200 - Z0) * VEX, 800), k = narrow ? 1.05 : stage.clientWidth / stage.clientHeight < 1.2 ? 1.5 : 1.2;
  fly(tgt, new THREE.Vector3(tgt.x + 2500 * k, tgt.y + 36000 * k, tgt.z - 37000 * k), animate);
}
function showValley(v) {
  const c = S(v.x, v.y);
  fly(c, new THREE.Vector3(c.x + 2500, c.y + 6500, c.z - 9000));
}

/* ---------- sidebar ---------- */
function renderSide() {
  $('valleys').innerHTML = V.map(v => `<div class="card" data-v="${esc(v.id)}">
    <h3>${esc(v.name)}</h3><p class="pl">${esc(v.pl)} · ${esc(v.area)}</p>
    <p>${esc(v.desc)}</p>
    <div class="tags">${v.tags.map(t => `<span class="b">${esc(t)}</span>`).join('')}</div>
    <div class="btnrow"><a class="btn" href="${esc(v.href)}">Otwórz mapę 3D</a><button class="btn o" data-show="${esc(v.id)}">Pokaż na mapie</button></div>
  </div>`).join('');
  $('valleys').querySelectorAll('[data-show]').forEach(b => b.onclick = () => showValley(V.find(v => v.id === b.dataset.show)));
  $('valleys').querySelectorAll('.card').forEach(c => {
    const L = labels.find(l => l.valley === c.dataset.v);
    c.onmouseenter = () => L?.el.classList.add('hot'); c.onmouseleave = () => L?.el.classList.remove('hot');
  });
}
function wireUI() {
  const dolly = k => { const v = camera.position.clone().sub(controls.target).multiplyScalar(k); fly(controls.target.clone(), controls.target.clone().add(v)); };
  $('zin').onclick = () => dolly(.6); $('zout').onclick = () => dolly(1.6);
  $('north').onclick = () => { const v = camera.position.clone().sub(controls.target), hz = Math.hypot(v.x, v.z); fly(controls.target.clone(), controls.target.clone().add(new THREE.Vector3(0, v.y, hz))); };
  $('reset').onclick = () => home();
}
async function start() {
  try {
    [D, {valleys: V}] = await Promise.all([json('tatry/data.json'), json('tatry/valleys.json?v=3')]);
    EXT = D.extent; W = EXT.W; H = EXT.H; STEP = EXT.step; NX = EXT.nx; NY = EXT.ny;
    const [hb, rb] = await Promise.all([bitmap('tatry/height.png'), bitmap('tatry/relief.jpg')]);
    const cv = document.createElement('canvas'); cv.width = NX; cv.height = NY;
    const cx = cv.getContext('2d', {willReadFrequently: true}); cx.drawImage(hb, 0, 0);
    const px = cx.getImageData(0, 0, NX, NY).data; HT = new Float32Array(NX * NY);
    for (let k = 0; k < NX * NY; k++) HT[k] = (px[4 * k] * 256 + px[4 * k + 1]) / 10 + EXT.hbase;
    init(rb);
  } catch (e) { $('load').innerHTML = '<div class="err">Nie udało się wczytać mapy: ' + esc(e.message) + '</div>'; throw e; }
}
start();
}

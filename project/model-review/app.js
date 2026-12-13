// RTCW model review viewer. Data comes from tools/rtcw_models.py (inventory.json + data/models/*.json|.bin).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ------------------------------------------------------------------ three setup
const canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2a2e33);
const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 20000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x404048, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.position.set(1, 2, 1.5);
camera.add(key); // light follows the camera so every side is readable
scene.add(camera);
const grid = new THREE.GridHelper(256, 32, 0x55606b, 0x3a4047);
scene.add(grid);
// Quake space is Z-up; rotate the model root so Z maps to three's Y.
const root = new THREE.Group();
root.rotation.x = -Math.PI / 2;
scene.add(root);

const texLoader = new THREE.TextureLoader();
const texCache = new Map();
function getTex(url) {
  if (!texCache.has(url)) {
    const t = texLoader.load(url, () => requestRender());
    t.colorSpace = THREE.SRGBColorSpace;
    t.flipY = false; // MD3 st (0,0) is the image's top-left
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 4;
    texCache.set(url, t);
  }
  return texCache.get(url);
}
const missingTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d');
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { g.fillStyle = (x + y) % 2 ? '#ff00ff' : '#000'; g.fillRect(x * 8, y * 8, 8, 8); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter;
  return t;
})();

let needRender = true;
const requestRender = () => { needRender = true; };
controls.addEventListener('change', requestRender);
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.floor(w * renderer.getPixelRatio()) || canvas.height !== Math.floor(h * renderer.getPixelRatio())) {
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
    requestRender();
  }
}
new ResizeObserver(resize).observe(canvas);

// ------------------------------------------------------------------ state
const S = { inv: null, list: [], cur: null, mode: 'textured', overlay: false, doubleSided: false, skin: null,
  frame: 0, playing: false, lastTick: 0, loadToken: 0 };
window.viewer = S; // handy for debugging from devtools

// ------------------------------------------------------------------ inventory + list
const CAT_ORDER = ['characters', 'weapons', 'mapobjects', 'items', 'ui', 'furniture', 'flags', 'gibs-debris', 'other'];
async function init() {
  S.inv = await (await fetch('inventory.json')).json();
  const c = S.inv.counts;
  $('invMeta').textContent = `${c.models} models · ${Object.entries(c.byFormat).map(([k, v]) => `${v} ${k}`).join(' · ')} · ${c.texturesExported} textures`;
  const cats = Object.entries(c.byCategory).sort((a, b) => CAT_ORDER.indexOf(a[0]) - CAT_ORDER.indexOf(b[0]));
  $('fCategory').innerHTML = `<option value="">All categories (${c.models})</option>` + cats.map(([k, v]) => `<option value="${k}">${k} (${v})</option>`).join('');
  $('fFormat').innerHTML = `<option value="">All formats</option>` + Object.entries(c.byFormat).map(([k, v]) => `<option value="${k}">${k.toUpperCase()} (${v})</option>`).join('');
  for (const m of S.inv.models) {
    m._search = [m.path, m.category, m.subcategory, m.menuRef, ...(m.surfaces || []).flatMap((s) => [s.name, ...s.shaders.map((x) => x.name + ' ' + (x.image || ''))])].join(' ').toLowerCase();
    m._missing = !m.effectiveResolved;
  }
  ['search', 'fCategory', 'fFormat', 'fSort', 'fMissing'].forEach((id) => $(id).addEventListener('input', renderList));
  renderList();
  const h = decodeURIComponent(location.hash.slice(1));
  const start = S.inv.models.find((m) => m.path.toLowerCase() === h.toLowerCase()) || S.inv.models.find((m) => /bjui_b/i.test(m.path));
  if (start) select(start);
}

window.addEventListener('hashchange', () => {
  const h = decodeURIComponent(location.hash.slice(1)).toLowerCase();
  const m = S.inv?.models.find((x) => x.path.toLowerCase() === h);
  if (m && m !== S.cur?.entry) select(m);
});

function renderList() {
  const q = $('search').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const cat = $('fCategory').value, fmt = $('fFormat').value, miss = $('fMissing').checked, sort = $('fSort').value;
  let L = S.inv.models.filter((m) => (!cat || m.category === cat) && (!fmt || m.format === fmt) && (!miss || m._missing) && q.every((w) => m._search.includes(w)));
  const key = { tris: (m) => -(m.numTris || 0), frames: (m) => -(m.numFrames || 0), size: (m) => -m.size }[sort];
  L = key ? L.sort((a, b) => key(a) - key(b)) : L.sort((a, b) => a.path.localeCompare(b.path, undefined, { sensitivity: 'base' }));
  S.list = L;
  $('count').textContent = `${L.length} of ${S.inv.models.length} models`;
  const ul = $('list');
  ul.innerHTML = L.map((m, i) => {
    const dir = m.path.slice(0, m.path.lastIndexOf('/') + 1), file = m.path.slice(dir.length);
    return `<li data-i="${i}" class="${S.cur && S.cur.entry === m ? 'sel' : ''}" role="option">
      <div class="p">${esc(dir)}<b>${esc(file)}</b></div>
      <div class="m"><span class="badge ${m.format}">${m.format}</span>${m.category === 'ui' ? '<span class="badge ui">menu</span>' : ''}
      <span>${esc(m.category)}${m.subcategory ? '/' + esc(m.subcategory) : ''}</span>
      <span>${m.numFrames ?? '?'} fr</span><span>${m.numTris ?? '?'} tris</span>${m.error ? '<span class="badge bad">parse error</span>' : m._missing ? '<span class="badge bad">missing tex</span>' : ''}</div></li>`;
  }).join('');
}
$('list').addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) select(S.list[+li.dataset.i]); });
document.addEventListener('keydown', (e) => {
  if (e.target.matches('input[type=search], input[type=number]')) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    const i = S.list.indexOf(S.cur?.entry) + (e.key === 'ArrowDown' ? 1 : -1);
    if (S.list[i]) { select(S.list[i]); $('list').children[i]?.scrollIntoView({ block: 'nearest' }); }
    e.preventDefault();
  } else if (e.key === ' ') { togglePlay(); e.preventDefault(); }
  else if (e.key === 'f' || e.key === 'F') fit();
  else if ('1234'.includes(e.key) && e.key) fit(['front', 'side', 'back', 'top'][+e.key - 1]);
});

// ------------------------------------------------------------------ model loading
function typed(buf, d) {
  const C = { float32: Float32Array, uint16: Uint16Array, uint32: Uint32Array, uint8: Uint8Array, int16: Int16Array, int32: Int32Array }[d.type];
  return new C(buf, d.offset, d.count);
}

async function select(entry) {
  const token = ++S.loadToken;
  history.replaceState(null, '', '#' + entry.path);
  document.querySelectorAll('#list li.sel').forEach((li) => li.classList.remove('sel'));
  const li = $('list').children[S.list.indexOf(entry)]; if (li) li.classList.add('sel');
  renderStats(entry);
  $('overlayMsg').textContent = entry.error ? 'Could not parse: ' + entry.error : 'Loading…';
  if (entry.error || !entry.data) { clearModel(); return; }
  const meta = await (await fetch(entry.data)).json();
  const buf = await (await fetch(entry.data.replace(/[^/]+$/, meta.bin))).arrayBuffer();
  let head = null;
  const headEntry = meta.format === 'mds' && $('optHead').checked &&
    S.inv.models.find((m) => m.path.toLowerCase() === entry.path.toLowerCase().replace(/[^/]+$/, 'head.mdc'));
  if (headEntry) {
    const hm = await (await fetch(headEntry.data)).json();
    head = { entry: headEntry, meta: hm, buf: await (await fetch(headEntry.data.replace(/[^/]+$/, hm.bin))).arrayBuffer() };
  }
  if (token !== S.loadToken) return;
  clearModel();
  buildModel(entry, meta, buf, head);
  $('overlayMsg').textContent = entry.numTris ? '' : `No triangles: tag-only model${entry.tags?.length ? ' (' + entry.tags.join(', ') + ')' : ''}`;
}

function clearModel() {
  if (!S.cur) return;
  for (const s of S.cur.surfs) { s.geom.dispose(); s.mats.forEach((m) => m.dispose()); }
  if (S.cur.skel) { S.cur.skel.geometry.dispose(); }
  root.clear();
  S.cur = null;
  stop();
}

function makeSurfaces(cur, meta, buf, extra = {}) {
  const isMds = meta.format === 'mds';
  for (const sm of meta.surfaces) {
    const nv = sm.numVerts;
    const geom = new THREE.BufferGeometry();
    geom.setIndex(new THREE.BufferAttribute(typed(buf, sm.index), 1));
    geom.setAttribute('uv', new THREE.BufferAttribute(typed(buf, sm.uv), 2));
    geom.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nv * 3), 3));
    const s = { sm, geom, nv };
    if (isMds) {
      s.wcount = typed(buf, sm.wcount); s.wbone = typed(buf, sm.wbone); s.wweight = typed(buf, sm.wweight); s.woffset = typed(buf, sm.woffset);
    } else {
      s.pos = typed(buf, sm.pos);
    }
    const tex = new THREE.MeshLambertMaterial({ color: 0xffffff });
    const clay = new THREE.MeshStandardMaterial({ color: 0xb8b8b8, roughness: 0.85, metalness: 0, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
    const wire = new THREE.MeshBasicMaterial({ color: 0xd9a441, wireframe: true });
    const wireOver = new THREE.MeshBasicMaterial({ color: 0x111111, wireframe: true, transparent: true, opacity: 0.55, depthTest: true });
    s.mats = [tex, clay, wire, wireOver];
    s.mesh = new THREE.Mesh(geom, tex);
    s.over = new THREE.Mesh(geom, wireOver);
    s.over.renderOrder = 2;
    Object.assign(s, extra);
    s.defaultSkin = meta.defaultSkin || (sm.skins ? Object.keys(sm.skins)[0] : null);
    cur.group.add(s.mesh, s.over);
    cur.surfs.push(s);
  }
}

function buildModel(entry, meta, buf, head) {
  const cur = { entry, meta, surfs: [], group: new THREE.Group() };
  const isMds = meta.format === 'mds';
  makeSurfaces(cur, meta, buf);
  if (head) {
    cur.headTag = (meta.tagBones || []).find((t) => t.name === 'tag_head')?.bone;
    if (cur.headTag != null) makeSurfaces(cur, head.meta, head.buf, { attached: 'tag_head', part: head.entry.path });
  }
  if (isMds) {
    cur.fb = typed(buf, meta.frameBones);
    cur.po = typed(buf, meta.frameParentOffset);
    const nB = meta.bones.length;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nB * 6), 3));
    cur.skel = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0x55d0ff, depthTest: false }));
    cur.skel.renderOrder = 5;
    cur.group.add(cur.skel);
  }
  root.add(cur.group);
  S.cur = cur;
  // skins
  const skins = entry.skins ? Object.keys(entry.skins) : [];
  const sel = $('skinSel');
  sel.hidden = skins.length === 0;
  sel.innerHTML = skins.map((k) => `<option value="${esc(k)}">skin: ${esc(k)}</option>`).join('') + (skins.length ? '<option value="">(embedded shader names)</option>' : '');
  S.skin = skins.length ? (meta.defaultSkin || skins[0]) : null;
  sel.value = S.skin ?? '';
  $('optBonesWrap').hidden = !isMds;
  $('optHeadWrap').hidden = !isMds;
  // frames
  const nF = Math.max(1, meta.numFrames);
  $('frame').max = nF - 1; $('frame').disabled = nF < 2; $('btnPlay').disabled = nF < 2;
  setFrame(0);
  applyMaterials();
  renderSurfaces();
  fit();
}

// ------------------------------------------------------------------ frames
function setFrame(f) {
  const cur = S.cur; if (!cur) return;
  const nF = Math.max(1, cur.meta.numFrames);
  f = ((f % nF) + nF) % nF;
  S.frame = f;
  if (cur.meta.format === 'mds') skinMds(cur, f);
  else for (const s of cur.surfs) {
    if (!s.pos) continue;
    const a = s.geom.attributes.position;
    a.array.set(s.pos.subarray(f * s.nv * 3, (f + 1) * s.nv * 3));
    a.needsUpdate = true;
  }
  for (const s of cur.surfs) { s.geom.computeVertexNormals(); s.geom.computeBoundingSphere(); s.geom.computeBoundingBox(); }
  $('frame').value = f;
  $('frameLbl').textContent = `frame ${f} / ${nF - 1}`;
  requestRender();
}

// Port of R_CalcBone (torso frame == legs frame, identity torso axis) + RB_SurfaceAnim skinning.
const D2R = Math.PI / 180, S2A = 360 / 65536;
function skinMds(cur, f) {
  const bones = cur.meta.bones, nB = bones.length, fb = cur.fb;
  const M = new Float64Array(nB * 9), T = new Float64Array(nB * 3), done = new Uint8Array(nB);
  const calc = (b) => {
    if (done[b]) return;
    const par = bones[b].parent;
    if (par >= 0) calc(par);
    const o = (f * nB + b) * 5;
    const p = fb[o] * S2A * D2R, y = fb[o + 1] * S2A * D2R, r = fb[o + 2] * S2A * D2R;
    const sp = Math.sin(p), cp = Math.cos(p), sy = Math.sin(y), cy = Math.cos(y), sr = Math.sin(r), cr = Math.cos(r);
    const m = b * 9;
    // AnglesToAxis: rows = forward, -right (left), up
    M[m] = cp * cy; M[m + 1] = cp * sy; M[m + 2] = -sp;
    M[m + 3] = -(-sr * sp * cy + cr * sy); M[m + 4] = -(-sr * sp * sy - cr * cy); M[m + 5] = sr * cp;
    M[m + 6] = cr * sp * cy + sr * sy; M[m + 7] = cr * sp * sy - sr * cy; M[m + 8] = cr * cp;
    if (par >= 0) {
      const op = fb[o + 3] * S2A * D2R, oy = fb[o + 4] * S2A * D2R, d = bones[b].parentDist;
      T[b * 3] = T[par * 3] + d * Math.cos(op) * Math.cos(oy);
      T[b * 3 + 1] = T[par * 3 + 1] + d * Math.cos(op) * Math.sin(oy);
      T[b * 3 + 2] = T[par * 3 + 2] - d * Math.sin(op);
    } else {
      T[b * 3] = cur.po[f * 3]; T[b * 3 + 1] = cur.po[f * 3 + 1]; T[b * 3 + 2] = cur.po[f * 3 + 2];
    }
    done[b] = 1;
  };
  for (let b = 0; b < nB; b++) calc(b);
  for (const s of cur.surfs) {
    const out = s.geom.attributes.position.array;
    if (s.attached) { // rigid part on a tag: origin + axis rows (CG_PositionRotatedEntityOnTag), part frame 0
      const b = cur.headTag, m = b * 9;
      for (let v = 0; v < s.nv; v++) {
        const px = s.pos[v * 3], py = s.pos[v * 3 + 1], pz = s.pos[v * 3 + 2];
        out[v * 3] = T[b * 3] + px * M[m] + py * M[m + 3] + pz * M[m + 6];
        out[v * 3 + 1] = T[b * 3 + 1] + px * M[m + 1] + py * M[m + 4] + pz * M[m + 7];
        out[v * 3 + 2] = T[b * 3 + 2] + px * M[m + 2] + py * M[m + 5] + pz * M[m + 8];
      }
      s.geom.attributes.position.needsUpdate = true;
      continue;
    }
    let wi = 0;
    for (let v = 0; v < s.nv; v++) {
      let x = 0, yy = 0, z = 0;
      for (let k = 0; k < s.wcount[v]; k++, wi++) {
        const b = s.wbone[wi], w = s.wweight[wi], m = b * 9;
        const ox = s.woffset[wi * 3], oy = s.woffset[wi * 3 + 1], oz = s.woffset[wi * 3 + 2];
        x += w * (M[m] * ox + M[m + 1] * oy + M[m + 2] * oz + T[b * 3]);
        yy += w * (M[m + 3] * ox + M[m + 4] * oy + M[m + 5] * oz + T[b * 3 + 1]);
        z += w * (M[m + 6] * ox + M[m + 7] * oy + M[m + 8] * oz + T[b * 3 + 2]);
      }
      out[v * 3] = x; out[v * 3 + 1] = yy; out[v * 3 + 2] = z;
    }
    s.geom.attributes.position.needsUpdate = true;
  }
  const sp = cur.skel.geometry.attributes.position.array;
  for (let b = 0; b < nB; b++) {
    const par = Math.max(0, bones[b].parent);
    sp.set([T[b * 3], T[b * 3 + 1], T[b * 3 + 2], T[par * 3], T[par * 3 + 1], T[par * 3 + 2]], b * 6);
  }
  cur.skel.geometry.attributes.position.needsUpdate = true;
  cur.skel.geometry.computeBoundingSphere();
}

function togglePlay() { if (!S.cur || S.cur.meta.numFrames < 2) return; S.playing ? stop() : (S.playing = true, S.lastTick = performance.now(), $('btnPlay').textContent = '❚❚'); }
function stop() { S.playing = false; $('btnPlay').textContent = '▶'; }
$('btnPlay').addEventListener('click', togglePlay);
$('frame').addEventListener('input', (e) => { stop(); setFrame(+e.target.value); });

// ------------------------------------------------------------------ materials
function activeMaterial(s) {
  if (S.skin && s.sm.skins) {
    // attached parts (head) have their own skin files; use the same skin name when it exists, else theirs
    const k = s.sm.skins[S.skin] ? S.skin : s.attached ? s.defaultSkin : null;
    if (k) return { r: s.sm.skins[k], fromSkin: true, skinName: k };
  }
  return { r: s.sm.materials[0], fromSkin: false };
}
function applyMaterials() {
  if (!S.cur) return;
  for (const s of S.cur.surfs) {
    const [tex, clay, wire, wireOver] = s.mats;
    const { r } = activeMaterial(s);
    const url = r?.tex?.url;
    tex.map = url ? getTex(url) : missingTex;
    tex.transparent = false; tex.alphaTest = 0; tex.depthWrite = true; tex.blending = THREE.NormalBlending;
    const bm = r?.blendMode || 'opaque';
    if (url && bm === 'alphatest') tex.alphaTest = 0.5;
    else if (url && bm === 'blend') { tex.transparent = true; tex.depthWrite = false; }
    else if (url && bm === 'additive') { tex.transparent = true; tex.depthWrite = false; tex.blending = THREE.AdditiveBlending; }
    else if (url && r?.tex?.alpha && bm === 'opaque') tex.alphaTest = 0; // engine ignores alpha without blend/alphaFunc
    const side = S.doubleSided || r?.cull === 'none' ? THREE.DoubleSide : r?.cull === 'back' ? THREE.BackSide : THREE.FrontSide;
    for (const m of [tex, clay]) { m.side = side; m.needsUpdate = true; }
    clay.side = S.doubleSided ? THREE.DoubleSide : side;
    s.mesh.material = S.mode === 'textured' ? tex : S.mode === 'clay' ? clay : wire;
    s.over.visible = s.mesh.visible && S.overlay && S.mode !== 'wire';
    wireOver.color.set(S.mode === 'textured' ? 0x8fdcff : 0x1a1a1a);
    wireOver.opacity = S.mode === 'textured' ? 0.45 : 0.55;
  }
  requestRender();
}
$('modeSeg').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  S.mode = b.dataset.mode;
  document.querySelectorAll('#modeSeg button').forEach((x) => x.classList.toggle('on', x === b));
  applyMaterials();
});
$('optOverlay').addEventListener('change', (e) => { S.overlay = e.target.checked; applyMaterials(); });
$('optDouble').addEventListener('change', (e) => { S.doubleSided = e.target.checked; applyMaterials(); });
$('optGrid').addEventListener('change', (e) => { grid.visible = e.target.checked; requestRender(); });
$('optBones').addEventListener('change', requestRender);
$('optHead').addEventListener('change', () => { if (S.cur) { const e = S.cur.entry; S.cur = (clearModel(), null); select(e); } });
$('skinSel').addEventListener('change', (e) => { S.skin = e.target.value || null; applyMaterials(); renderSurfaces(); });

// ------------------------------------------------------------------ camera
// view directions in three space (Quake +X = three +X, Quake +Y = three -Z, Quake +Z = three +Y)
const VIEWS = { persp: [1, 0.45, -0.75], front: [1, 0.05, 0], side: [0, 0.05, -1], back: [-1, 0.05, 0], top: [0.001, 1, 0] };
let viewName = 'persp';
function fit(name) {
  if (typeof name === 'string') viewName = name;
  if (!S.cur) return;
  root.updateMatrixWorld(true);
  const box = new THREE.Box3();
  for (const s of S.cur.surfs) if (s.mesh.visible) box.expandByObject(s.mesh);
  if (box.isEmpty()) return;
  const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
  const r = Math.max(size.length() / 2, 0.5);
  const dist = r / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.05;
  // Quake +X (model front) stays +X after the root rotation; view from front-right, slightly above.
  const dir = new THREE.Vector3(...VIEWS[viewName]).normalize();
  camera.position.copy(c).addScaledVector(dir, dist);
  camera.near = dist / 200; camera.far = dist * 50; camera.updateProjectionMatrix();
  controls.target.copy(c);
  controls.update();
  grid.position.y = box.min.y;
  const g = Math.pow(2, Math.ceil(Math.log2(Math.max(size.x, size.z, 8) * 2)));
  grid.scale.setScalar(g / 256);
  requestRender();
}
$('btnFit').addEventListener('click', () => fit());
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => fit(b.dataset.view)));

// ------------------------------------------------------------------ helpers
$('btnCopy').addEventListener('click', async () => {
  if (!S.cur) return;
  const e = S.cur.entry, text = `${e.pack}:${e.path}`;
  try { await navigator.clipboard.writeText(text); flash($('btnCopy'), 'Copied'); }
  catch { prompt('Copy path', text); }
});
$('btnShot').addEventListener('click', () => {
  if (!S.cur) return;
  renderer.render(scene, camera);
  const a = document.createElement('a');
  a.href = canvas.toDataURL('image/png');
  a.download = S.cur.entry.path.replace(/[\/\\]/g, '_') + `_f${S.frame}_${S.mode}.png`;
  a.click();
});
function flash(btn, txt) { const o = btn.textContent; btn.textContent = txt; setTimeout(() => (btn.textContent = o), 900); }

// ------------------------------------------------------------------ panels
function renderStats(e) {
  const fmtB = (n) => n > 1e6 ? (n / 1e6).toFixed(2) + ' MB' : (n / 1e3).toFixed(1) + ' KB';
  const rows = [
    ['Format', `${e.format.toUpperCase()} v${e.version ?? '?'}`],
    ['Pack', e.pack + (e.overrides?.length ? ` (overrides ${e.overrides.join(', ')})` : '')],
    ['Category', e.category + (e.subcategory ? ' / ' + e.subcategory : '')],
    ['File size', fmtB(e.size)],
    ['Frames', e.numFrames], ['Surfaces', e.numSurfaces], ['Vertices', e.numVerts], ['Triangles', e.numTris],
  ];
  if (e.numBones) rows.push(['Bones', `${e.numBones} (torso parent ${e.torsoParent})`]);
  if (e.tags?.length) rows.push(['Tags', e.tags.join(', ')]);
  if (e.skins) rows.push(['Skins', Object.keys(e.skins).join(', ')]);
  if (e.skins) {
    const att = Object.values(e.skins).flatMap((s) => Object.entries(s.attachments || {}).map(([k, v]) => `${k} → ${v}`));
    if (att.length) rows.push(['Skin attachments', [...new Set(att)].join('; ')]);
  }
  if (e.menuRef) rows.push(['Menu reference', `${e.menuRef} in ${e.menus.join(', ')}`]);
  if (e.frameNames) rows.push(['Frame names', e.frameNames.join(', ')]);
  if (e.bounds) rows.push(['Frame 0 bounds', e.bounds.map((v) => '(' + v.map((x) => x.toFixed(1)).join(', ') + ')').join(' → ')]);
  rows.push(['Decode check', e.boundsError == null ? 'no usable stored bounds' : `${e.boundsError} units vs stored bounds`]);
  rows.push(['Textures', e.error ? '—' : e.effectiveResolved ? '<span class="flag ok">all resolve</span>' : '<span class="flag bad">missing texture(s)</span>']);
  if (e.error) rows.push(['Parse error', `<span class="flag bad">${esc(e.error)}</span>`]);
  $('stats').innerHTML = `<h3>${esc(e.path)}</h3><dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${typeof v === 'string' && v.startsWith('<span') ? v : esc(v)}</dd>`).join('')}</dl>`;
}

function matHtml(r, label) {
  if (!r) return `<div class="kv">${label}: <span class="flag bad">no shader</span></div>`;
  const how = r.via === 'shader' ? `shader in <code>${esc(r.shaderFile)}</code>` : 'direct image name';
  const img = r.image ? `<code>${esc(r.image)}</code> <span class="muted">(${esc(r.imagePack)}, ${esc(r.resolvedHow)}${r.tex?.w ? `, ${r.tex.w}×${r.tex.h}${r.tex.alpha ? ' RGBA' : ''}` : ''})</span>` : `<span class="flag bad">MISSING</span> ${esc(r.note || '')}`;
  const extra = [r.blendMode !== 'opaque' ? r.blendMode : '', r.cull === 'none' ? 'two-sided' : '', r.animated ? 'animated shader (not simulated)' : '', ...(r.deform || []).map((d) => 'deform ' + d)].filter(Boolean);
  return `<div class="kv">${label}: <code>${esc(r.name || '(empty)')}</code><br>${how}<br>→ ${img}${extra.length ? `<br><span class="flag warn">${esc(extra.join(' · '))}</span>` : ''}</div>`;
}

function renderSurfaces() {
  const cur = S.cur, box = $('surfaces');
  if (!cur) { box.innerHTML = ''; return; }
  box.innerHTML = cur.surfs.map((s, i) => {
    const { r, fromSkin, skinName } = activeMaterial(s);
    const ok = !!r?.resolved && (!!r?.tex?.url || !r?.image);
    const thumb = r?.tex?.url ? `<a href="${esc(r.tex.url)}" target="_blank"><img class="thumb" loading="lazy" src="${esc(r.tex.url)}" alt=""></a>` : `<div class="thumb none">no<br>texture</div>`;
    const emb = s.sm.materials[0];
    const embedded = fromSkin ? `<div class="alt muted">embedded name (replaced by skin): <code>${esc(emb?.name || '(empty)')}</code>${emb?.resolved ? '' : ' – would not resolve'}</div>` : '';
    return `<div class="surf ${ok ? '' : 'missing'}">
      <div class="hd"><input type="checkbox" data-vis="${i}" ${s.mesh.visible ? 'checked' : ''} title="Show surface"><span class="nm">${esc(s.sm.name)}${s.attached ? ` <span class="muted">(${esc(s.part.split('/').pop())} @ ${s.attached})</span>` : ''}</span>
      <span class="muted">${s.nv} v</span>${ok ? '' : '<span class="badge bad">missing</span>'}</div>
      <div class="body">${thumb}<div>${matHtml(r, fromSkin ? `skin “${esc(skinName)}”` : 'shader')}${embedded}</div></div></div>`;
  }).join('');
}
$('surfaces').addEventListener('change', (e) => {
  const i = e.target.dataset.vis; if (i == null) return;
  S.cur.surfs[+i].mesh.visible = e.target.checked;
  applyMaterials();
});

// ------------------------------------------------------------------ loop
function loop(t) {
  requestAnimationFrame(loop);
  resize();
  controls.update();
  if (S.playing && S.cur) {
    const fps = Math.max(1, +$('fps').value || 20);
    if (t - S.lastTick >= 1000 / fps) { S.lastTick = t; setFrame(S.frame + 1); }
  }
  if (S.cur?.skel) S.cur.skel.visible = $('optBones').checked;
  if (needRender) {
    needRender = false;
    renderer.render(scene, camera);
    if (S.cur) $('hud').textContent = `${S.cur.entry.format.toUpperCase()} · ${S.cur.entry.numTris} tris · ${S.mode}${S.overlay && S.mode !== 'wire' ? '+wire' : ''}${S.skin ? ' · skin ' + S.skin : ''}`;
  }
}
requestAnimationFrame(loop);
init();

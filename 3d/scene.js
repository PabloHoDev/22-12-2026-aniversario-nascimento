// Versão 3D do vídeo "22/12": mesmo roteiro, mesmos tempos e mesmo áudio da versão pixel art.
// Cada quadro é desenhado por render(t), chamado pelo render.js (Playwright), sem animação em tempo real.
import * as THREE from 'three';

const W = 1080, H = 1920, DUR = 67.0;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const P = (t, a, b) => cl((t - a) / (b - a));
const ease = k => 1 - Math.pow(1 - k, 3);
const eio = k => k * k * (3 - 2 * k);
const lerp = (a, b, k) => a + (b - a) * k;
const col = (a, b, k) => new THREE.Color(a).lerp(new THREE.Color(b), k);

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
document.getElementById('stage').appendChild(renderer.domElement);

// ------------------------------------------------------------ utilidades 3D
const M = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
function mesh(geo, mat, { p = [0, 0, 0], r = [0, 0, 0], s = 1, cast = true, recv = false } = {}) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...p); m.rotation.set(...r);
  if (Array.isArray(s)) m.scale.set(...s); else m.scale.setScalar(s);
  m.castShadow = cast; m.receiveShadow = recv;
  return m;
}
const sph = (r = 1, a = 64, b = 48) => new THREE.SphereGeometry(r, a, b);
const cap = (r, l) => new THREE.CapsuleGeometry(r, l, 12, 32);
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
const rbox = (x, y, z, r = 0.05) => {
  // caixa arredondada simples por extrusão
  const s = new THREE.Shape(); const w = x / 2 - r, h = y / 2 - r;
  s.moveTo(-w, -y / 2); s.lineTo(w, -y / 2); s.quadraticCurveTo(x / 2, -y / 2, x / 2, -h); s.lineTo(x / 2, h);
  s.quadraticCurveTo(x / 2, y / 2, w, y / 2); s.lineTo(-w, y / 2); s.quadraticCurveTo(-x / 2, y / 2, -x / 2, h);
  s.lineTo(-x / 2, -h); s.quadraticCurveTo(-x / 2, -y / 2, -w, -y / 2);
  const g = new THREE.ExtrudeGeometry(s, { depth: z, bevelEnabled: true, bevelSize: r * 0.5, bevelThickness: r * 0.5, bevelSegments: 4, curveSegments: 10 });
  g.translate(0, 0, -z / 2); return g;
};
function canvasTex(w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return { c, g: c.getContext('2d'), t };
}
function gradTex(stops, w = 4, h = 512) {
  const ct = canvasTex(w, h); paintGrad(ct, stops); return ct;
}
function paintGrad(ct, stops) {
  const gr = ct.g.createLinearGradient(0, 0, 0, ct.c.height);
  stops.forEach(([p, c]) => gr.addColorStop(p, typeof c === 'string' ? c : '#' + c.getHexString()));
  ct.g.fillStyle = gr; ct.g.fillRect(0, 0, ct.c.width, ct.c.height); ct.t.needsUpdate = true;
}
function rig(scene, { hemi = [0xbfd4ff, 0x302020, 0.6], key = [0xffffff, 2.2, [3, 6, 5]], fill = null, rim = null } = {}) {
  const h = new THREE.HemisphereLight(...hemi); scene.add(h);
  const k = new THREE.DirectionalLight(key[0], key[1]); k.position.set(...key[2]); k.castShadow = true;
  k.shadow.mapSize.set(2048, 2048); k.shadow.bias = -0.0004; k.shadow.normalBias = 0.02;
  Object.assign(k.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 0.5, far: 40 });
  scene.add(k);
  let f = null, r = null;
  if (fill) { f = new THREE.DirectionalLight(fill[0], fill[1]); f.position.set(...fill[2]); scene.add(f); }
  if (rim) { r = new THREE.DirectionalLight(rim[0], rim[1]); r.position.set(...rim[2]); scene.add(r); }
  return { h, k, f, r };
}
function cam(fov = 35) { return new THREE.PerspectiveCamera(fov, W / H, 0.05, 200); }

// --------------------------------------------------------------- personagens
const C = {
  skin: 0xc68a6a, momSkin: 0xcd936f, hair: 0x1d1512, beard: 0x231915,
  navy: 0x1d2a52, navyDk: 0x141d3c, black: 0x18181d,
};

function eye(skinMat, irisColor = 0x3a2416) {
  const g = new THREE.Group();
  g.add(mesh(sph(0.17), M(0xf4eee9, { roughness: 0.25 }), { s: [1, 1, 0.62], cast: false }));
  const iris = new THREE.Group();
  iris.add(mesh(sph(0.105, 32, 24), M(irisColor, { roughness: 0.3 }), { p: [0, 0, 0.07], s: [1, 1, 0.5], cast: false }));
  iris.add(mesh(sph(0.055, 24, 16), M(0x0b0605, { roughness: 0.2 }), { p: [0, 0, 0.115], s: [1, 1, 0.4], cast: false }));
  iris.add(mesh(sph(0.028, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }), { p: [-0.035, 0.04, 0.13], cast: false }));
  g.add(iris);
  // pálpebra superior (pele) que desce para piscar
  const lid = mesh(new THREE.SphereGeometry(0.185, 32, 24, 0, Math.PI * 2, 0, Math.PI / 2), skinMat, { s: [1, 1, 0.7], cast: false });
  g.add(lid);
  return { g, iris, lid };
}

function makePerson(o = {}) {
  const skinMat = new THREE.MeshPhysicalMaterial({ color: o.skin ?? C.skin, roughness: 0.48, sheen: 0.6, sheenColor: 0xffb090 });
  const hairMat = new THREE.MeshPhysicalMaterial({ color: o.hairColor ?? C.hair, roughness: 0.42, sheen: 1, sheenColor: 0x5a4030, clearcoat: 0.2 });
  const root = new THREE.Group();
  const head = new THREE.Group(); head.position.y = 0; root.add(head);
  const body = new THREE.Group(); root.add(body);
  const shirtMat = M(o.shirt ?? C.navy, { roughness: 0.85 });

  // corpo
  body.add(mesh(cap(1.25, 1.4), shirtMat, { p: [0, -2.95, -0.05], s: [1.32, 1, 0.72] }));
  body.add(mesh(new THREE.CylinderGeometry(0.36, 0.42, 1.0, 32), skinMat, { p: [0, -1.2, -0.05] }));
  if (o.collar !== false) {
    const colMat = M(new THREE.Color(o.shirt ?? C.navy).offsetHSL(0, 0, 0.05), { roughness: 0.8 });
    for (const sx of [-1, 1]) body.add(mesh(box(0.5, 0.12, 0.42), colMat, { p: [0.26 * sx, -1.62, 0.36], r: [0.55, 0, -0.75 * sx] }));
    for (let i = 0; i < 3; i++) body.add(mesh(sph(0.04, 12, 8), M(0x0d1226), { p: [0, -2.05 - i * 0.42, 0.86 - i * 0.03] }));
  }
  if (o.momTop) {
    body.children[0].material = M(C.black, { roughness: 0.75 });
    body.add(mesh(sph(0.6, 32, 24), skinMat, { p: [0, -1.75, 0.38], s: [0.8, 0.6, 0.5] }));
    const strap = M(C.black, { roughness: 0.7 });
    for (let i = 0; i < 3; i++) for (const sx of [-1, 1])
      body.add(mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.7, 8), strap, { p: [0, -1.68 - i * 0.16, 0.66], r: [0, 0, 1.05 * sx] }));
    body.add(mesh(new THREE.TorusGeometry(0.38, 0.008, 6, 48, Math.PI), M(0xe0c36a, { metalness: 1, roughness: 0.3 }), { p: [0, -1.45, 0.3], r: [0.3, 0, Math.PI] }));
  }

  // cabeça
  head.add(mesh(sph(1), skinMat, { s: o.headScale ?? [0.9, 1.06, 0.95] }));
  head.add(mesh(sph(0.78), skinMat, { p: [0, -0.42, 0.12], s: o.jawScale ?? [1.0, 0.86, 0.95] }));
  for (const sx of [-1, 1]) {
    head.add(mesh(sph(0.22, 24, 16), skinMat, { p: [0.88 * sx, -0.02, -0.02], s: [0.45, 1, 0.8] }));
  }
  head.add(mesh(sph(0.125, 32, 24), skinMat, { p: [0, -0.15, 0.92], s: [0.9, 1.0, 0.95] }));
  for (const sx of [-1, 1]) head.add(mesh(sph(0.07, 16, 12), skinMat, { p: [0.11 * sx, -0.24, 0.86] }));
  // bochechas (leve rubor)
  if (o.blush) for (const sx of [-1, 1]) head.add(mesh(sph(0.2, 24, 16), M(new THREE.Color(o.skin ?? C.skin).lerp(new THREE.Color(0xe98a80), o.blush), { roughness: 0.6 }), { p: [0.44 * sx, -0.2, 0.66], s: [1, 0.7, 0.42], cast: false }));

  const eyes = [-1, 1].map(sx => { const e = eye(skinMat, o.iris); e.g.position.set(0.32 * sx, 0.12, 0.8); head.add(e.g); return e; });
  const brows = [-1, 1].map(sx => {
    const b = mesh(cap(0.055, 0.26), hairMat, { p: [0.32 * sx, 0.38, 0.88], r: [0, 0, Math.PI / 2 + 0.1 * sx] });
    b.userData.sx = sx; head.add(b); return b;
  });

  // boca
  const mouth = new THREE.Group(); mouth.position.set(0, -0.52, o.mom ? 0.86 : 0.97); head.add(mouth);
  const lipMat = M(o.lips ?? 0x7a3a34, { roughness: 0.4 });
  const smileArc = mesh(new THREE.TorusGeometry(0.17, 0.022, 10, 32, Math.PI * 0.8), lipMat, { r: [0, 0, Math.PI * 1.1], cast: false });
  mouth.add(smileArc);
  const openM = mesh(new THREE.SphereGeometry(0.2, 40, 20, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), M(0x4a1a1c, { roughness: 0.5 }), { p: [0, 0.0, 0.0], cast: false });
  mouth.add(openM);
  const teeth = mesh(box(0.3, 0.055, 0.03), M(0xf6f2ee, { roughness: 0.3 }), { p: [0, -0.025, 0.02], cast: false });
  mouth.add(teeth);

  let beard = null, mustache = null;
  if (o.beard !== false && !o.mom) {
    const bm = new THREE.MeshPhysicalMaterial({ color: 0x2e221c, roughness: 0.9, sheen: 1, sheenColor: 0x6a5040 });
    beard = new THREE.Group(); head.add(beard);
    beard.add(mesh(new THREE.SphereGeometry(0.8, 64, 32, 0, Math.PI * 2, Math.PI * 0.42, Math.PI * 0.58), bm, { p: [0, -0.4, 0.1], r: [0.3, 0, 0], s: [1.06, 1.0, 1.03] }));
    for (const sx of [-1, 1]) beard.add(mesh(cap(0.07, 0.42), bm, { p: [0.82 * sx, -0.2, 0.12], r: [0, 0, 0.12 * sx] }));
    mustache = new THREE.Group(); head.add(mustache);
    for (const sx of [-1, 1]) mustache.add(mesh(cap(0.065, 0.22), bm, { p: [0.13 * sx, -0.39, 1.0], r: [0, 0, Math.PI / 2 - 0.3 * sx] }));
    // cavanhaque logo abaixo da boca
    
  }

  // cabelo
  const hair = new THREE.Group(); head.add(hair);
  if (o.mom) {
    hair.add(mesh(new THREE.SphereGeometry(1.0, 64, 48, 0, Math.PI * 2, 0, Math.PI * 0.5), hairMat, { p: [0, 0.08, -0.02], s: [0.98, 1.1, 1.02] }));
    hair.add(mesh(cap(0.98, 1.6), hairMat, { p: [0, -1.05, -0.45], s: [1.08, 1, 0.5] }));
    for (const sx of [-1, 1]) hair.add(mesh(cap(0.24, 1.9), hairMat, { p: [0.86 * sx, -1.0, 0.18], r: [0.05, 0, 0.06 * sx], s: [1, 1, 0.7] }));
    hair.add(mesh(sph(0.5, 32, 24), hairMat, { p: [-0.3, 0.78, 0.45], r: [0.3, 0, 0.45], s: [1.25, 0.3, 0.75] }));
  } else {
    hair.add(mesh(new THREE.SphereGeometry(1.0, 64, 48, 0, Math.PI * 2, 0, Math.PI * 0.46), hairMat, { p: [0, 0.12, -0.04], r: [-0.3, 0, 0], s: [0.96, 1.1, 1.04] }));
    hair.add(mesh(sph(0.5, 48, 32), hairMat, { p: [0, 0.9, 0.1], r: [-0.25, 0, 0], s: [1.25, 0.52, 1.25] }));
    hair.add(mesh(sph(1.0, 48, 32), hairMat, { p: [0, 0.2, -0.16], s: [0.95, 0.62, 0.92] }));
    // ondas penteadas para trás
    for (let i = 0; i < 4; i++) hair.add(mesh(cap(0.08, 0.6), hairMat, { p: [-0.36 + i * 0.24, 1.08 - Math.abs(i - 1.5) * 0.06, 0.02], r: [1.15, 0, (i - 1.5) * 0.12] }));
  }

  // óculos
  if (o.glasses === 'thin') {
    const fm = M(0xd9dde6, { metalness: 0.8, roughness: 0.25 });
    for (const sx of [-1, 1]) {
      const rim = mesh(new THREE.TorusGeometry(0.22, 0.012, 8, 48), fm, { p: [0.32 * sx, 0.1, 0.96], s: [1.15, 0.8, 1], cast: false }); head.add(rim);
    }
    head.add(mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.2, 8), fm, { p: [0, 0.14, 0.98], r: [0, 0, Math.PI / 2] }));
  }
  if (o.glasses === 'big') {
    const fm = M(0x8a8064, { metalness: 0.7, roughness: 0.35 });
    const lens = new THREE.MeshPhysicalMaterial({ color: 0xbcd2e6, transparent: true, opacity: 0.22, roughness: 0.05, metalness: 0 });
    for (const sx of [-1, 1]) {
      const gg = new THREE.Group(); gg.position.set(0.34 * sx, 0.06, 0.98); head.add(gg);
      const sh = new THREE.Shape(); const w = 0.27, h1 = 0.24, h2 = 0.3;
      sh.moveTo(-w, h1); sh.lineTo(w, h1); sh.lineTo(w, -h2 + 0.1); sh.quadraticCurveTo(w, -h2, w - 0.1, -h2); sh.lineTo(-w + 0.1, -h2); sh.quadraticCurveTo(-w, -h2, -w, -h2 + 0.1); sh.lineTo(-w, h1);
      const hole = new THREE.Path(); const iw = w - 0.035;
      hole.moveTo(-iw, h1 - 0.035); hole.lineTo(iw, h1 - 0.035); hole.lineTo(iw, -h2 + 0.11); hole.quadraticCurveTo(iw, -h2 + 0.035, iw - 0.08, -h2 + 0.035); hole.lineTo(-iw + 0.08, -h2 + 0.035); hole.quadraticCurveTo(-iw, -h2 + 0.035, -iw, -h2 + 0.11); hole.lineTo(-iw, h1 - 0.035);
      sh.holes.push(hole);
      gg.add(mesh(new THREE.ExtrudeGeometry(sh, { depth: 0.03, bevelEnabled: false }), fm, { cast: false }));
      gg.add(mesh(new THREE.ShapeGeometry(new THREE.Shape(hole.getPoints())), lens, { p: [0, 0, 0.01], cast: false }));
      gg.add(mesh(box(0.5, 0.03, 0.03), fm, { p: [0.4 * sx, 0.18, -0.25], r: [0, 1.2 * sx, 0], cast: false }));
    }
    head.add(mesh(box(0.16, 0.035, 0.03), fm, { p: [0, 0.27, 1.0], cast: false }));
  }

  // lágrima
  const tear = new THREE.Group(); head.add(tear);
  const drop = mesh(sph(0.06, 24, 16), new THREE.MeshPhysicalMaterial({ color: 0xbfe9ff, roughness: 0.02, transmission: 0.3, transparent: true, opacity: 0.9, emissive: 0x2a6080, emissiveIntensity: 0.4 }), { s: [0.85, 1.15, 0.7], cast: false });
  tear.add(drop);
  const trail = mesh(new THREE.CylinderGeometry(0.015, 0.015, 1, 8), new THREE.MeshPhysicalMaterial({ color: 0xcdeeff, roughness: 0.02, transparent: true, opacity: 0.6, emissive: 0x2a6080, emissiveIntensity: 0.25 }), { cast: false });
  trail.visible = false;
  tear.visible = false;
  const shine = [-1, 1].map(sx => { const m = mesh(sph(0.03, 12, 8), new THREE.MeshBasicMaterial({ color: 0xdff6ff, transparent: true, opacity: 0 }), { p: [0.32 * sx + 0.06, 0.02, 0.92], cast: false }); head.add(m); return m; });

  // braços e celular
  const arms = new THREE.Group(); root.add(arms);
  const phone = new THREE.Group(); root.add(phone);
  const phoneScreen = canvasTex(256, 512);
  phone.add(mesh(rbox(0.62, 1.2, 0.06, 0.08), M(0x15161c, { roughness: 0.35, metalness: 0.4 })));
  const scr = mesh(new THREE.PlaneGeometry(0.56, 1.12), new THREE.MeshBasicMaterial({ map: phoneScreen.t, toneMapped: false }), { p: [0, 0, -0.075], r: [0, Math.PI, 0], cast: false });
  phone.add(scr);
  { const g = phoneScreen.g; const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#9fe0ff'); gr.addColorStop(1, '#5a8cff'); g.fillStyle = gr; g.fillRect(0, 0, 256, 512); g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(30, 90, 196, 40); g.fillRect(30, 150, 150, 24); phoneScreen.t.needsUpdate = true; }
  const hands = [-1, 1].map(sx => { const h = mesh(sph(0.26, 32, 24), skinMat, { s: [1, 1.15, 0.8] }); arms.add(h); return h; });
  const fore = [-1, 1].map(sx => { const a = mesh(cap(0.27, 1.2), shirtMat); arms.add(a); return a; });
  arms.visible = false; phone.visible = false;

  const api = {
    root, head, body, eyes, brows, mouth, hair, beard, mustache, tear, drop, trail, phone, arms, hands, fore, shine,
    set({ smile = 0.3, blink = 0, brow = 0, look = [0, 0], open = 0, tearK = -1, glisten = 0, phoneUp = -1 } = {}) {
      // olhos
      for (const e of eyes) {
        e.iris.position.set(look[0] * 0.05, look[1] * 0.05, 0);
        const close = cl(blink + smile * 0.12);
        e.lid.rotation.x = lerp(-0.95, 1.2, close);
        e.lid.position.y = 0.02;
      }
      for (const b of brows) { b.position.y = 0.38 + brow * 0.08 - smile * 0.02; b.rotation.z = Math.PI / 2 + b.userData.sx * (0.1 - brow * 0.12); }
      // boca: sorriso fecha o arco, "open" abre (risada)
      smileArc.visible = smile <= 0.45 && open < 0.05; smileArc.scale.set(1, 0.3 + smile * 0.9, 1);
      openM.visible = !smileArc.visible; teeth.visible = openM.visible;
      openM.scale.set(0.95 + smile * 0.25, 0.35 + smile * 0.45 + open * 0.9, 0.3);
      teeth.scale.set(0.9 + smile * 0.25, 1, 1); teeth.position.set(0, -0.025, 0.02);
      // lágrima
      if (tearK >= 0) {
        tear.visible = true;
        const x0 = -0.38, y0 = -0.02, x1 = -0.5, y1 = -0.52;
        const x = lerp(x0, x1, tearK), y = lerp(y0, y1, tearK);
        drop.position.set(x, y, 0.82 - tearK * 0.08);
        trail.position.set((x0 + x) / 2, (y0 + y) / 2, 0.83 - tearK * 0.04);
        const len = Math.hypot(x - x0, y - y0);
        trail.visible = false;
        trail.rotation.z = Math.atan2(x - x0, -(y - y0)) * -1;
      } else tear.visible = false;
      for (const s of shine) s.material.opacity = 0;
      // celular nas mãos
      if (phoneUp >= 0) {
        arms.visible = phone.visible = true;
        const k = ease(phoneUp);
        const py = lerp(-4.6, -2.35, k), pz = 1.25;
        phone.position.set(0.05, py, pz); phone.rotation.set(-0.55, Math.PI, 0);
        hands[0].position.set(-0.36, py - 0.35, pz + 0.05); hands[1].position.set(0.42, py - 0.3, pz + 0.02);
        fore[0].position.set(-0.95, py - 0.75, pz - 0.35); fore[0].rotation.set(1.2, 0, -0.95);
        fore[1].position.set(1.0, py - 0.72, pz - 0.38); fore[1].rotation.set(1.2, 0, 0.95);
      } else { arms.visible = phone.visible = false; }
    },
    paintPhone(fn) { fn(phoneScreen.g, 256, 512); phoneScreen.t.needsUpdate = true; },
  };
  api.set({});
  return api;
}

// ------------------------------------------------------------ texturas de cena
const FONT = '"NU", sans-serif';
const CODE_COLORS = ['#c792ea', '#82aaff', '#c3e88d', '#f78c6c', '#89ddff', '#ffcb6b', '#a6accd'];
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const CODE = Array.from({ length: 300 }, () => {
  if (rnd() < 0.12) return [];
  const ind = Math.floor(rnd() * 4); let x = ind * 3; const toks = [];
  const n = 1 + Math.floor(rnd() * 5);
  for (let i = 0; i < n; i++) { const l = 2 + Math.floor(rnd() * 8); toks.push([x, l, CODE_COLORS[Math.floor(rnd() * CODE_COLORS.length)]]); x += l + 2; }
  return toks;
});

function drawCrow(g, x, y, s, a = 1) {
  g.save(); g.translate(x, y); g.scale(s, s); g.globalAlpha = a;
  const poly = (pts, c) => { g.fillStyle = c; g.beginPath(); pts.forEach(([px, py], i) => i ? g.lineTo(px, py) : g.moveTo(px, py)); g.closePath(); g.fill(); };
  poly([[30, 78], [44, 64], [52, 50], [66, 34], [76, 26], [86, 28], [104, 38], [88, 42], [84, 52], [78, 66], [66, 72], [56, 72], [44, 76]], '#F2F3F5');
  poly([[52, 50], [74, 48], [78, 66], [66, 72], [56, 72]], '#B8BCC4');
  g.fillStyle = '#F2F3F5'; g.fillRect(61, 72, 3, 12); g.fillRect(69, 70, 3, 14);
  g.fillStyle = '#7FFF9E'; g.beginPath(); g.arc(82, 33, 2.6, 0, 7); g.fill(); g.fillRect(40, 84, 56, 6);
  g.fillStyle = '#8A8F99'; g.fillRect(32, 94, 72, 6); g.fillStyle = '#5A5E66'; g.fillRect(24, 104, 88, 6);
  g.restore();
}

function paintMonitor(ct, t, mode = 'code', u = 0) {
  const { g, c } = ct; const w = c.width, h = c.height;
  g.fillStyle = '#0a0f1e'; g.fillRect(0, 0, w, h);
  const dim = mode === 'clock' ? 0.35 : 1;
  // barra lateral + título
  g.fillStyle = '#0d1326'; g.fillRect(0, 0, 150, h);
  g.fillStyle = '#111833'; g.fillRect(0, 0, w, 40);
  ['#ff5f57', '#febc2e', '#28c840'].forEach((cc, i) => { g.fillStyle = cc; g.beginPath(); g.arc(175 + i * 26, 20, 7, 0, 7); g.fill(); });
  drawCrow(g, 18, 46, 0.9, 0.8);
  g.fillStyle = '#2d3658'; for (let i = 0; i < 12; i++) g.fillRect(24, 190 + i * 34, 50 + (i * 37) % 70, 10);
  // código subindo
  const lh = 30, sc = t * 45; const first = Math.floor(sc / lh), off = sc % lh;
  g.globalAlpha = dim;
  for (let i = 0; i < Math.ceil((h - 80) / lh) + 2; i++) {
    const y = 60 + i * lh - off; if (y < 50 || y > h - 50) continue;
    const toks = CODE[(first + i) % CODE.length];
    g.fillStyle = '#3b4466'; g.fillRect(170, y, 22, 12);
    for (const [x, l, cc] of toks) { g.fillStyle = cc; roundRect(g, 215 + x * 11, y, l * 11 - 3, 12, 5); }
  }
  g.globalAlpha = 1;
  g.fillStyle = '#111833'; g.fillRect(0, h - 40, w, 40);
  if (mode === 'code') { g.fillStyle = '#8a93b8'; g.font = `800 22px ${FONT}`; g.textAlign = 'right'; g.fillText('02:58', w - 20, h - 12); }
  if (mode === 'clock') {
    const flip = 1.6, txt = u < flip ? '02:59' : '03:00', fl = 1 - P(u, flip, flip + 0.6);
    g.textAlign = 'center';
    if (u >= flip) { g.shadowColor = '#5fd0ff'; g.shadowBlur = 40 + 60 * fl; }
    g.fillStyle = u < flip ? '#e8ecff' : `rgb(${lerp(127, 255, fl)},${lerp(220, 255, fl)},255)`;
    g.font = `900 150px ${FONT}`; g.fillText(txt, w / 2, h / 2 + 40);
    g.shadowBlur = 0;
    g.fillStyle = '#a8b2d8'; g.font = `800 34px ${FONT}`; g.fillText('terça-feira, 22/12/2026', w / 2, h / 2 + 110);
  }
  ct.t.needsUpdate = true;
}
function roundRect(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }

// ---------------------------------------------------------------- cenas
const SC = {};

// 1) Exterior de madrugada
SC.ext = (() => {
  const scene = new THREE.Scene();
  const sky = gradTex([[0, '#03051a'], [0.6, '#151a46'], [1, '#2a2357']]);
  scene.background = sky.t;
  scene.fog = new THREE.Fog(0x151a46, 30, 90);
  rig(scene, { hemi: [0x6a7cff, 0x101020, 0.5], key: [0xbfcfff, 0.7, [-10, 20, 10]] });
  // estrelas
  const sg = new THREE.BufferGeometry(); const pts = [];
  for (let i = 0; i < 900; i++) { const a = rnd() * Math.PI - Math.PI / 2, e = 0.1 + rnd() * 1.2, r = 80; pts.push(Math.sin(a) * r * Math.cos(e) , 10 + Math.sin(e) * r, -Math.cos(a) * r * Math.cos(e)); }
  sg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  const stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 0.22, transparent: true, opacity: 0.9, fog: false }));
  scene.add(stars);
  const moon = mesh(sph(3.2), new THREE.MeshBasicMaterial({ color: 0xf6efd6, fog: false }), { p: [16, 40, -70] }); scene.add(moon);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex('#f6efd6'), transparent: true, opacity: 0.5, depthWrite: false, fog: false }));
  halo.position.copy(moon.position); halo.scale.set(22, 22, 1); scene.add(halo);
  // cidade
  const winTex = canvasTex(256, 512);
  { const g = winTex.g; g.fillStyle = '#10132e'; g.fillRect(0, 0, 256, 512); for (let y = 10; y < 512; y += 28) for (let x = 12; x < 256; x += 30) { const on = rnd() < 0.22; g.fillStyle = on ? (rnd() < 0.7 ? '#ffd27a' : '#8fd8ff') : '#1a1e44'; g.fillRect(x, y, 16, 16); } winTex.t.needsUpdate = true; }
  const bmat = new THREE.MeshStandardMaterial({ color: 0x1a1d44, roughness: 0.9, emissive: 0xffffff, emissiveMap: winTex.t, emissiveIntensity: 0.9, map: winTex.t });
  for (let i = 0; i < 60; i++) {
    const w = 3 + rnd() * 5, h = 8 + rnd() * 26, d = 3 + rnd() * 5;
    const x = (rnd() - 0.5) * 80, z = -20 - rnd() * 50;
    if (Math.abs(x) < 6 && z > -30) continue;
    scene.add(mesh(box(w, h, d), bmat, { p: [x, h / 2 - 2, z], recv: true }));
  }
  // meu prédio
  const mb = new THREE.Group(); scene.add(mb);
  mb.add(mesh(box(10, 40, 8), M(0x262b60, { roughness: 0.85, emissive: 0x0c0f2a, emissiveIntensity: 1 }), { p: [0, -2, -8], recv: true }));
  const winMat = new THREE.MeshStandardMaterial({ color: 0x141838, roughness: 0.3, metalness: 0.2, emissive: 0x0a0d26, emissiveIntensity: 0.5 });
  for (let r = 0; r < 7; r++) for (let c = 0; c < 4; c++) {
    const mine = r === 6 && c === 1;
    const m = mesh(box(1.4, 1.8, 0.1), mine ? new THREE.MeshStandardMaterial({ color: 0x3a8ab8, emissive: 0x4fb8ee, emissiveIntensity: 1.1 }) : (rnd() < 0.15 ? new THREE.MeshStandardMaterial({ color: 0x4a3a28, emissive: 0xffc070, emissiveIntensity: 0.5 }) : winMat), { p: [-3.3 + c * 2.2, -1 + r * 2.6, -3.95] });
    mb.add(m);
    if (mine) {
      const pl = new THREE.PointLight(0x5fd0ff, 12, 6); pl.position.set(m.position.x, m.position.y, -2.5); mb.add(pl);
      const silM = new THREE.MeshBasicMaterial({ color: 0x0b1230 });
      mb.add(mesh(sph(0.2), silM, { p: [m.position.x - 0.15, m.position.y - 0.05, -3.88], s: [1, 1.15, 0.2] }));
      mb.add(mesh(cap(0.3, 0.3), silM, { p: [m.position.x - 0.15, m.position.y - 0.62, -3.88], r: [0, 0, Math.PI / 2], s: [1, 1, 0.2] }));
      mb.add(mesh(box(0.7, 0.45, 0.02), new THREE.MeshBasicMaterial({ color: 0x9fe6ff }), { p: [m.position.x + 0.3, m.position.y - 0.45, -3.87] }));
      SC._myWin = m.position.clone();
    }
  }
  const camera = cam(40);
  return {
    scene, camera, update(u, t) {
      const k = eio(P(u, 0.3, 6.6));
      camera.position.set(lerp(2, -0.6, k), lerp(20, 15.2, k), lerp(14, 8.5, k));
      const look = new THREE.Vector3(lerp(10, SC._myWin.x, k), lerp(32, SC._myWin.y, k), lerp(-60, -4, k));
      camera.lookAt(look);
      stars.material.opacity = 0.7 + 0.3 * Math.sin(t * 3);
    },
  };
})();

function glowTex(c) {
  const ct = canvasTex(256, 256); const g = ct.g;
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, c); gr.addColorStop(0.25, c + 'aa'); gr.addColorStop(1, c + '00');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); ct.t.needsUpdate = true; return ct.t;
}

// 2-3) Quarto de madrugada (costas + relógio)
SC.room = (() => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0d22);
  scene.fog = new THREE.Fog(0x0b0d22, 12, 26);
  const L = rig(scene, { hemi: [0x5a6cc0, 0x120c10, 0.35], key: [0x8fa8ff, 0.5, [-4, 6, 3]] });
  // parede, chão
  scene.add(mesh(box(20, 12, 0.2), M(0x1a1d3e, { roughness: 0.95 }), { p: [0, 3, -3.2], recv: true, cast: false }));
  scene.add(mesh(box(20, 0.2, 14), M(0x14112a, { roughness: 0.9 }), { p: [0, -3.3, 2], recv: true, cast: false }));
  // janela com céu
  const night = canvasTex(256, 384);
  { const g = night.g; const gr = g.createLinearGradient(0, 0, 0, 384); gr.addColorStop(0, '#03051a'); gr.addColorStop(1, '#22205a'); g.fillStyle = gr; g.fillRect(0, 0, 256, 384);
    for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(255,255,255,${0.3 + rnd() * 0.7})`; g.fillRect(rnd() * 256, rnd() * 220, 2, 2); }
    g.fillStyle = '#f6efd6'; g.beginPath(); g.arc(180, 70, 22, 0, 7); g.fill(); g.fillStyle = '#05071e'; g.beginPath(); g.arc(192, 62, 20, 0, 7); g.fill();
    for (let x = 0; x < 256;) { const w = 20 + rnd() * 30, h = 60 + rnd() * 120; g.fillStyle = '#0e1030'; g.fillRect(x, 384 - h, w, h); g.fillStyle = '#ffd27a'; for (let y = 384 - h + 8; y < 380; y += 14) if (rnd() < 0.35) g.fillRect(x + 6, y, 4, 6); x += w + 2; }
    night.t.needsUpdate = true; }
  scene.add(mesh(new THREE.PlaneGeometry(3.2, 4.4), new THREE.MeshBasicMaterial({ map: night.t, toneMapped: false }), { p: [-3.6, 3.6, -3.05], cast: false }));
  const frameM = M(0x2c2f60, { roughness: 0.7 });
  [[-3.6, 5.85, 3.5, 0.18], [-3.6, 1.35, 3.6, 0.25], [-3.6, 3.6, 3.3, 0.1]].forEach(([x, y, w, h]) => scene.add(mesh(box(w, h, 0.25), frameM, { p: [x, y, -2.98] })));
  [[-5.25], [-1.95], [-3.6]].forEach(([x]) => scene.add(mesh(box(0.15, 4.6, 0.25), frameM, { p: [x, 3.6, -2.98] })));
  // prateleira com led, planta e globo
  scene.add(mesh(box(3.2, 0.14, 0.8), M(0x5a3c28, { roughness: 0.6 }), { p: [3.6, 4.2, -2.7] }));
  const led = mesh(box(3.0, 0.04, 0.05), new THREE.MeshBasicMaterial({ color: 0xffb35c }), { p: [3.6, 4.12, -2.35], cast: false }); scene.add(led);
  const ledLight = new THREE.PointLight(0xffa04a, 14, 6, 1.6); ledLight.position.set(3.6, 3.9, -2.2); scene.add(ledLight);
  scene.add(mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.5, 24), M(0x22232b), { p: [3.0, 4.52, -2.7] }));
  const leaf = M(0x3f8a48, { roughness: 0.7 }), leaf2 = M(0x2f6b3a, { roughness: 0.7 });
  for (let i = 0; i < 26; i++) { const a = i * 0.7; scene.add(mesh(sph(0.13, 16, 12), i % 2 ? leaf : leaf2, { p: [3.0 + Math.sin(a) * 0.35, 4.75 - i * 0.07 - (i > 10 ? (i - 10) * 0.05 : 0), -2.45 + Math.cos(a) * 0.2], s: [1.3, 0.7, 1] })); }
  scene.add(mesh(sph(0.42), M(0x1c2030, { metalness: 0.6, roughness: 0.3 }), { p: [4.4, 4.75, -2.7] }));
  scene.add(mesh(new THREE.TorusGeometry(0.48, 0.02, 8, 48, Math.PI * 1.2), M(0xc9a24a, { metalness: 1, roughness: 0.3 }), { p: [4.4, 4.75, -2.7], r: [0, 0, -0.4] }));
  // mesa e monitor
  scene.add(mesh(box(7.5, 0.22, 3), M(0x6a4630, { roughness: 0.45 }), { p: [0, -0.4, -1.2], recv: true }));
  scene.add(mesh(box(0.2, 3, 0.2), M(0x3a2618), { p: [-3.4, -1.9, -0.2] }));
  scene.add(mesh(box(0.2, 3, 0.2), M(0x3a2618), { p: [3.4, -1.9, -0.2] }));
  const mon = canvasTex(1024, 600);
  paintMonitor(mon, 0);
  const monitor = new THREE.Group(); monitor.position.set(0, 1.55, -2.0); scene.add(monitor);
  monitor.add(mesh(rbox(4.5, 2.7, 0.14, 0.08), M(0x0b0c12, { roughness: 0.4, metalness: 0.3 })));
  monitor.add(mesh(new THREE.PlaneGeometry(4.3, 2.52), new THREE.MeshBasicMaterial({ map: mon.t, toneMapped: false }), { p: [0, 0.02, 0.15], cast: false }));
  monitor.add(mesh(box(0.3, 1.2, 0.2), M(0x0b0c12), { p: [0, -1.75, -0.1] }));
  monitor.add(mesh(box(1.4, 0.06, 0.7), M(0x0b0c12), { p: [0, -2.3, 0] }));
  const monLight = new THREE.PointLight(0x5fc8ff, 28, 9, 1.4); monLight.position.set(0, 1.5, -0.6); scene.add(monLight);
  const monKey = new THREE.SpotLight(0x7fd4ff, 40, 12, 0.7, 0.6, 1.2); monKey.position.set(0, 1.6, -1.6); monKey.target.position.set(0, 0.8, 2.5); monKey.castShadow = true; scene.add(monKey, monKey.target);
  scene.add(mesh(rbox(2.6, 0.1, 0.8, 0.04), M(0x1a1b22), { p: [0, -0.24, -0.4] }));
  // caneca com vapor
  scene.add(mesh(new THREE.CylinderGeometry(0.22, 0.2, 0.45, 32), M(0xece8e0, { roughness: 0.35 }), { p: [2.6, -0.06, -0.6] }));
  scene.add(mesh(new THREE.TorusGeometry(0.13, 0.04, 12, 24), M(0xece8e0, { roughness: 0.35 }), { p: [2.84, -0.06, -0.6], r: [0, 0, 0] }));
  const steam = Array.from({ length: 6 }, () => { const s = mesh(sph(0.08, 12, 8), new THREE.MeshBasicMaterial({ color: 0xaab4d8, transparent: true, opacity: 0.2, depthWrite: false }), { cast: false }); scene.add(s); return s; });
  // cadeira e Pablo de costas
  const pablo = makePerson({}); pablo.root.scale.setScalar(0.62); pablo.root.position.set(0.1, 1.05, 1.5); pablo.root.rotation.y = Math.PI; scene.add(pablo.root);
  // braços em direção ao teclado
  const armM = M(C.navy, { roughness: 0.85 });
  const armL = mesh(cap(0.17, 0.9), armM, { p: [-0.75, -0.4, 0.75], r: [1.25, 0, 0.35] }); scene.add(armL);
  const armR = mesh(cap(0.17, 0.9), armM, { p: [0.95, -0.4, 0.75], r: [1.25, 0, -0.35] }); scene.add(armR);
  scene.add(mesh(rbox(2.2, 2.6, 0.35, 0.2), M(0x121216, { roughness: 0.4 }), { p: [0.1, -1.3, 2.15] }));
  const camera = cam(38);
  return {
    scene, camera, pablo, update(u, t, mode) {
      paintMonitor(mon, t, mode, u);
      for (let i = 0; i < steam.length; i++) { const k = ((t * 0.35 + i / steam.length) % 1); steam[i].position.set(2.6 + Math.sin(t * 2 + i) * 0.06, 0.25 + k * 0.9, -0.6); steam[i].material.opacity = 0.22 * (1 - k); steam[i].scale.setScalar(0.6 + k * 1.4); }
      monLight.intensity = 26 + 3 * Math.sin(t * 7);
      const tp = Math.sin(t * 17) > 0.2 ? 0.03 : 0;
      armL.position.y = -0.4 + tp; armR.position.y = -0.4 + (0.03 - tp);
      pablo.root.position.y = 1.05 + Math.sin(t * 1.3) * 0.015;
      pablo.root.visible = armL.visible = armR.visible = mode !== 'clock';
      if (mode === 'clock') {
        const k = eio(P(u, 0, 1.2));
        camera.position.set(lerp(1.2, 0.0, k), lerp(1.9, 1.5, k), lerp(5.0, 2.9, k));
        camera.lookAt(0, lerp(1.2, 1.3, k), -2.0);
      } else {
        const k = eio(P(u, 0, 7.5));
        camera.position.set(lerp(2.4, 1.6, k), lerp(2.2, 1.9, k), lerp(6.4, 4.6, k));
        camera.lookAt(0, 1.05, -1.6);
      }
    },
  };
})();

// 4) Close no rosto
SC.face = (() => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a0b1c);
  const L = rig(scene, { hemi: [0x4a5aa0, 0x100808, 0.35], key: [0x9fdcff, 2.6, [0.8, 0.6, 6]], fill: [0xffc8a0, 0.6, [-4, -1, 4]], rim: [0xffa04a, 2.8, [-5, 3, -4]] });
  L.k.shadow.camera.left = -3; L.k.shadow.camera.right = 3; L.k.shadow.camera.top = 3; L.k.shadow.camera.bottom = -3;
  const rim2 = new THREE.DirectionalLight(0xffb35c, 1.2); rim2.position.set(5, 2, -3); scene.add(rim2);
  // bokeh
  const bk = [];
  [['#ffb35c', -3.2, 2.6], ['#ffb35c', -2.2, 3.4], ['#5fd0ff', 3.0, 2.2], ['#ffd27a', 3.4, 0.4], ['#5fd0ff', -3.6, -0.6], ['#ffb35c', 2.4, 3.8]].forEach(([c, x, y], i) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex(c), transparent: true, opacity: 0.32, depthWrite: false })); s.position.set(x, y, -6); s.scale.setScalar(1.6 + (i % 3) * 0.6); scene.add(s); bk.push(s);
  });
  const p = makePerson({}); scene.add(p.root);
  const camera = cam(30);
  return {
    scene, camera, update(u, t) {
      const push = eio(P(u, 0, 10));
      camera.position.set(lerp(0.3, 0.1, push), lerp(0.1, 0.0, push), lerp(10.5, 8.8, push));
      camera.lookAt(0, -0.55, 0);
      L.k.intensity = 2.5 + 0.18 * Math.sin(t * 7) + 0.08 * Math.sin(t * 13);
      const brow = ease(P(u, 0.7, 1.1)) * (1 - P(u, 2.2, 3.0) * 0.6);
      const smile = eio(P(u, 1.9, 3.3));
      const blink = ((u > 1.75 && u < 1.9) || (u > 7.6 && u < 7.75)) ? 1 : 0;
      const tk = eio(P(u, 3.8, 7.6));
      p.set({ smile: 0.15 + smile * 0.85, blink, brow, look: u < 0.7 ? [0.4, -0.5] : [0, 0], tearK: u > 3.8 && u < 9.6 ? tk : -1, glisten: P(u, 2.8, 3.6) });
      p.head.rotation.set(-0.04 + (u < 0.7 ? 0.06 : 0) - smile * 0.03, Math.sin(t * 0.6) * 0.03, Math.sin(t * 0.4) * 0.015);
      bk.forEach((s, i) => { s.position.x += Math.sin(t * 0.3 + i) * 0.002; });
    },
  };
})();

// 5) Amanhecer pela janela
SC.dawn = (() => {
  const scene = new THREE.Scene();
  const sky = canvasTex(4, 512);
  scene.background = new THREE.Color(0x000000);
  const L = rig(scene, { hemi: [0x5a6cc0, 0x120c10, 0.4], key: [0xffd2a0, 0.2, [0, 3, -10]] });
  const skyPlane = mesh(new THREE.PlaneGeometry(60, 40), new THREE.MeshBasicMaterial({ map: sky.t, toneMapped: false, fog: false }), { p: [0, 6, -40], cast: false }); scene.add(skyPlane);
  const sun = mesh(sph(2.2), new THREE.MeshBasicMaterial({ color: 0xfff1c2, toneMapped: false }), { p: [7, -6, -36] }); scene.add(sun);
  const sunGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex('#ffd9a0'), transparent: true, depthWrite: false })); sunGlow.scale.set(18, 18, 1); scene.add(sunGlow);
  const cityM = M(0x0e1030, { roughness: 0.9 });
  for (let i = 0; i < 22; i++) { const w = 2 + rnd() * 3, h = 4 + rnd() * 12; scene.add(mesh(box(w, h, 2), cityM, { p: [-18 + i * 1.8 + rnd(), h / 2 - 8, -25 - rnd() * 6] })); }
  // parede com janela (abertura)
  const wallM = M(0x1a1d3e, { roughness: 0.95 });
  scene.add(mesh(box(30, 6, 0.3), wallM, { p: [0, 9.5, 0] }), mesh(box(30, 6, 0.3), wallM, { p: [0, -6.5, 0] }), mesh(box(10, 10, 0.3), wallM, { p: [-9.5, 1.5, 0] }), mesh(box(10, 10, 0.3), wallM, { p: [9.5, 1.5, 0] }));
  const frameM = M(0x2c2f60, { roughness: 0.6 });
  scene.add(mesh(box(9.4, 0.3, 0.5), frameM, { p: [0, 6.5, 0.1] }), mesh(box(9.6, 0.5, 1.0), frameM, { p: [0, -3.5, 0.3] }), mesh(box(0.3, 10, 0.5), frameM, { p: [-4.6, 1.5, 0.1] }), mesh(box(0.3, 10, 0.5), frameM, { p: [4.6, 1.5, 0.1] }), mesh(box(0.2, 10, 0.4), frameM, { p: [0, 1.5, 0.1] }));
  // planta no parapeito
  scene.add(mesh(new THREE.CylinderGeometry(0.5, 0.38, 0.8, 24), M(0x22232b), { p: [-2.8, -2.85, 0.4] }));
  for (let i = 0; i < 14; i++) scene.add(mesh(sph(0.3, 16, 12), M(i % 2 ? 0x3f8a48 : 0x2f6b3a), { p: [-2.8 + Math.sin(i) * 0.5, -2.2 + (i % 5) * 0.25, 0.4 + Math.cos(i) * 0.3], s: [1.3, 0.6, 1] }));
  const camera = cam(42);
  const K = [[0, ['#03051a', '#22205a']], [0.35, ['#1f1a4a', '#7a4a7a']], [0.62, ['#e8785a', '#ffcf8a']], [1, ['#6cb9ec', '#e0f4ff']]];
  const at = k => { for (let i = 0; i < K.length - 1; i++) { const [a, ca] = K[i], [b, cb] = K[i + 1]; if (k <= b) { const q = (k - a) / (b - a); return [col(ca[0], cb[0], q), col(ca[1], cb[1], q)]; } } return [new THREE.Color(K[3][1][0]), new THREE.Color(K[3][1][1])]; };
  return {
    scene, camera, update(u, t) {
      const k = eio(P(u, 0.2, 4.6));
      const [a, b] = at(k); paintGrad(sky, [[0, a], [1, b]]);
      sun.position.y = lerp(-8, 5, P(k, 0.4, 1));
      sunGlow.position.copy(sun.position); sunGlow.material.opacity = P(k, 0.4, 0.8);
      cityM.color = col('#0e1030', '#7d8aa8', k);
      wallM.color = col('#1a1d3e', '#e8d2b4', k); frameM.color = col('#2c2f60', '#ffffff', k);
      L.h.color = col('#5a6cc0', '#fff1dc', k); L.h.intensity = lerp(0.4, 1.4, k);
      L.k.intensity = lerp(0.2, 2.6, P(k, 0.4, 1)); L.k.position.set(6, lerp(-2, 8, k), -10);
      camera.position.set(0, 0.5, lerp(13.5, 12.0, k)); camera.lookAt(0, 1.2, 0);
    },
  };
})();

// manhã: sala clara (reaproveitada nas cenas com o celular)
function morningRoom(scene, opts = {}) {
  scene.background = new THREE.Color(opts.bg ?? 0xf0dcc0);
  const L = rig(scene, { hemi: [0xfff4e4, 0x8a6a50, 1.1], key: [0xffe8c8, 2.6, [4, 6, 6]], fill: [0xcfe4ff, 0.7, [-6, 2, 4]], rim: [0xfff0d0, 1.6, [-3, 4, -6]] });
  const wall = mesh(box(30, 30, 0.2), M(opts.wall ?? 0xf3e2c8, { roughness: 0.95 }), { p: [0, 0, -5], recv: true, cast: false }); scene.add(wall);
  if (opts.window !== false) {
    const win = canvasTex(4, 256); paintGrad(win, [[0, '#8cc9f0'], [1, '#e8f6ff']]);
    scene.add(mesh(new THREE.PlaneGeometry(3.2, 4.2), new THREE.MeshBasicMaterial({ map: win.t, toneMapped: false }), { p: [2.6, 2.2, -4.85], cast: false }));
    const fm = M(0xffffff, { roughness: 0.5 });
    scene.add(mesh(box(3.5, 0.18, 0.2), fm, { p: [2.6, 4.35, -4.8] }), mesh(box(3.5, 0.18, 0.2), fm, { p: [2.6, 0.05, -4.8] }), mesh(box(0.18, 4.4, 0.2), fm, { p: [0.95, 2.2, -4.8] }), mesh(box(0.18, 4.4, 0.2), fm, { p: [4.25, 2.2, -4.8] }), mesh(box(0.12, 4.4, 0.2), fm, { p: [2.6, 2.2, -4.8] }));
  }
  return L;
}

// 6) Celular com a notificação
SC.phone = (() => {
  const scene = new THREE.Scene();
  morningRoom(scene, { bg: 0xf0dcc0 });
  scene.add(mesh(box(30, 0.4, 10), M(0x9a6a48, { roughness: 0.5 }), { p: [0, -4.2, -1], recv: true }));
  const scr = canvasTex(540, 1100);
  const phone = new THREE.Group(); scene.add(phone);
  phone.add(mesh(rbox(2.5, 5.0, 0.22, 0.3), M(0x15161c, { roughness: 0.3, metalness: 0.5 })));
  phone.add(mesh(new THREE.PlaneGeometry(2.3, 4.75), new THREE.MeshBasicMaterial({ map: scr.t, toneMapped: false }), { p: [0, 0, 0.3], cast: false }));
  const skinM = M(C.skin, { roughness: 0.5 });
  const hand = new THREE.Group(); phone.add(hand);
  hand.add(mesh(sph(1), skinM, { p: [-1.25, -1.7, -0.1], s: [0.55, 1.1, 0.6] }));
  hand.add(mesh(cap(0.22, 0.7), skinM, { p: [-1.05, -0.6, 0.25], r: [0, 0, -0.5] }));
  for (let i = 0; i < 3; i++) hand.add(mesh(cap(0.19, 0.5), skinM, { p: [1.32, 0.4 - i * 0.62, 0.05], r: [0, 0, 0.2] }));
  hand.add(mesh(cap(0.75, 2.4), M(C.navy, { roughness: 0.85 }), { p: [-1.6, -3.6, -0.3], r: [0, 0, 0.25] }));
  const camera = cam(38);
  function paint(u) {
    const g = scr.g, w = 540, h = 1100;
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#3b4c8a'); gr.addColorStop(1, '#d98aa0'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = '#000'; roundRect(g, w / 2 - 70, 26, 140, 36, 18);
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = `900 150px ${FONT}`; g.fillText('07:41', w / 2, 290);
    g.font = `800 34px ${FONT}`; g.fillStyle = '#f0e8ff'; g.fillText('terça-feira, 22 de dezembro', w / 2, 345);
    const k = ease(P(u, 1.0, 1.4));
    if (k > 0) {
      const y = 430 - (1 - k) * 60;
      g.globalAlpha = k; g.fillStyle = 'rgba(248,249,252,.95)'; roundRect(g, 26, y, w - 52, 150, 30);
      g.fillStyle = '#2c3a6c'; g.beginPath(); g.arc(90, y + 75, 40, 0, 7); g.fill();
      g.font = `900 34px ${FONT}`; g.fillStyle = '#fff'; g.fillText('J', 90, y + 87);
      g.textAlign = 'left'; g.fillStyle = '#16171a'; g.font = `900 34px ${FONT}`; g.fillText('Jarde', 148, y + 60);
      g.fillStyle = '#2a2c36'; g.font = `800 36px ${FONT}`; g.fillText('Ele nasceu! 👶💙', 148, y + 108);
      g.textAlign = 'right'; g.fillStyle = '#7a7f8c'; g.font = `700 26px ${FONT}`; g.fillText('agora', w - 52, y + 58);
      g.globalAlpha = 1;
    }
    scr.t.needsUpdate = true;
  }
  return {
    scene, camera, update(u, t) {
      paint(u);
      const rise = 1 - ease(P(u, 0, 0.9));
      const shake = (u > 1.0 && u < 1.6) ? Math.sin(u * 70) * 0.05 : 0;
      phone.position.set(shake, -0.2 - rise * 5, 0); phone.rotation.set(-0.08, 0.12, 0.04 + shake * 0.3);
      camera.position.set(0.3, 2.0, 10.2); camera.lookAt(0, 1.6, 0);
    },
  };
})();

// 7/9) Pablo enviando
function sendScene() {
  const scene = new THREE.Scene();
  morningRoom(scene);
  const p = makePerson({}); scene.add(p.root);
  const camera = cam(30);
  return {
    scene, camera, update(u, t) {
      p.set({ smile: 0.55 + 0.4 * ease(P(u, 0.6, 1.6)), blink: (u > 2.3 && u < 2.45) ? 1 : 0, look: [0, -1.4], phoneUp: 1 });
      p.head.rotation.set(0.28, Math.sin(t * 0.7) * 0.03, 0);
      camera.position.set(0.0, 1.6, 17); camera.lookAt(0, 0.95, 0);
    },
  };
}
SC.sendMae = sendScene();
SC.sendJarde = sendScene();

// 8) Mãe recebendo
SC.mae = (() => {
  const scene = new THREE.Scene();
  morningRoom(scene, { bg: 0xf1ede6, wall: 0xf3efe8, window: false });
  // cozinha: azulejo, geladeira, pano vermelho (da foto)
  scene.add(mesh(box(2.4, 6.5, 1.6), M(0xf7f7f5, { roughness: 0.35 }), { p: [3.6, -0.6, -4.0] }));
  scene.add(mesh(box(0.08, 1.0, 0.1), M(0xc8c8c4), { p: [2.6, 0.9, -3.15] }));
  scene.add(mesh(box(1.8, 2.2, 0.1), M(0xc4503a, { roughness: 0.9 }), { p: [-3.8, 0.9, -4.85] }));
  scene.add(mesh(box(30, 0.2, 12), M(0xe8e4de, { roughness: 0.3 }), { p: [0, -4.6, 0], recv: true }));
  const mom = makePerson({ mom: true, skin: C.momSkin, glasses: 'thin', lips: 0xa92c3b, momTop: true, collar: false, headScale: [0.94, 1.0, 0.95], jawScale: [1.06, 0.84, 0.95], blush: 0.22 });
  scene.add(mom.root);
  const hearts = Array.from({ length: 5 }, () => { const h = heartMesh(); h.visible = false; scene.add(h); return h; });
  const camera = cam(30);
  return {
    scene, camera, update(u, t) {
      const pick = P(u, 0.3, 1.1);
      const smile = 0.5 + 0.5 * ease(P(u, 1.6, 2.4));
      mom.set({ smile, blink: (u > 3.2 && u < 3.34) ? 1 : 0, look: pick > 0.6 ? [0.2, -1.3] : [0, 0], phoneUp: pick });
      mom.head.rotation.set(pick > 0.6 ? 0.22 : 0.05, 0.05 + Math.sin(t * 0.7) * 0.03, smile * 0.05);
      if (u < 0.35) mom.root.position.x = Math.sin(u * 90) * 0.01; else mom.root.position.x = 0;
      hearts.forEach((h, i) => { const k = (u - 2.5 - i * 0.25); h.visible = k > 0; if (k > 0) { h.position.set(1.6 + i * 0.35, -0.6 + k * 1.1, 1.5); h.rotation.y = t * 2 + i; h.scale.setScalar(0.22 * ease(cl(k * 3))); } });
      camera.position.set(0.0, 1.6, 17); camera.lookAt(0, 0.95, 0);
    },
  };
})();

function heartMesh() {
  const s = new THREE.Shape();
  s.moveTo(0, -0.9); s.bezierCurveTo(-1.4, 0, -1.0, 1.1, 0, 0.45); s.bezierCurveTo(1.0, 1.1, 1.4, 0, 0, -0.9);
  return mesh(new THREE.ExtrudeGeometry(s, { depth: 0.35, bevelEnabled: true, bevelSize: 0.12, bevelThickness: 0.12, bevelSegments: 6, curveSegments: 24 }), M(0xff5a7a, { roughness: 0.35 }));
}

// 10) Jarde recebendo (óculos grandes)
SC.jarde = (() => {
  const scene = new THREE.Scene();
  morningRoom(scene, { bg: 0xd6e6f6, wall: 0xdbe9f7, window: false });
  const bal = mesh(sph(0.9), M(0x7fb4ff, { roughness: 0.2 }), { p: [3.3, 3.2, -3.5], s: [1, 1.15, 1] }); scene.add(bal);
  scene.add(mesh(new THREE.CylinderGeometry(0.015, 0.015, 3.5, 6), M(0x7a8aa0), { p: [3.3, 0.6, -3.5] }));
  scene.add(mesh(box(2.6, 2.6, 0.1), M(0xffffff), { p: [-3.4, 2.4, -4.85] }));
  scene.add(mesh(box(2.3, 2.3, 0.1), M(0xa9cdee), { p: [-3.4, 2.4, -4.78] }));
  const j = makePerson({ glasses: 'big', shirt: 0x5a7fae });
  scene.add(j.root);
  const camera = cam(30);
  return {
    scene, camera, update(u, t) {
      const pick = P(u, 0.3, 1.1);
      const laugh = u > 1.9 ? ease(P(u, 1.9, 2.3)) * (0.55 + 0.45 * Math.sin(u * 18)) : 0;
      j.set({ smile: 0.7 + laugh * 0.3, open: laugh, blink: laugh > 0.4 ? 0.8 : 0, look: [0.2, -1.3], phoneUp: pick });
      j.head.rotation.set(pick > 0.6 ? 0.2 - laugh * 0.12 : 0.05, Math.sin(t * 0.7) * 0.03, 0);
      j.root.position.y = laugh * 0.05 * Math.sin(u * 30);
      bal.position.y = 3.2 + Math.sin(t * 1.2) * 0.1;
      camera.position.set(0.0, 1.6, 17); camera.lookAt(0, 0.95, 0);
    },
  };
})();

// 11) Final
SC.final = (() => {
  const scene = new THREE.Scene();
  const sky = gradTex([[0, '#f6b96e'], [0.55, '#ffdca8'], [1, '#fff1dc']]);
  scene.background = sky.t;
  rig(scene, { hemi: [0xfff0d8, 0x8a5a50, 1.0], key: [0xffd2a0, 2.6, [5, 4, 5]], fill: [0xb8c8ff, 0.5, [-5, 1, 4]], rim: [0xfff0c0, 3.0, [-2, 5, -6]] });
  const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex('#fff6dc'), transparent: true, depthWrite: false })); sun.position.set(3.4, 4.2, -8); sun.scale.set(9, 9, 1); scene.add(sun);
  const p = makePerson({}); scene.add(p.root);
  const hearts = Array.from({ length: 16 }, (_, i) => { const h = heartMesh(); h.material = M(i % 3 ? 0xff7a95 : 0xffffff, { roughness: 0.35 }); scene.add(h); h.userData = { x: (rnd() - 0.5) * 9, z: -2 - rnd() * 3, sp: 0.4 + rnd() * 0.5, o: rnd() * 12, s: 0.1 + rnd() * 0.12 }; return h; });
  const camera = cam(32);
  return {
    scene, camera, update(u, t) {
      p.set({ smile: 0.95, blink: ((u > 2.9 && u < 3.04) || (u > 6.0 && u < 6.14)) ? 1 : 0 });
      p.head.rotation.set(-0.02, Math.sin(t * 0.5) * 0.06, 0.02);
      hearts.forEach(h => { const d = h.userData; h.position.set(d.x, ((u * d.sp + d.o) % 12) - 6, d.z); h.rotation.y = t + d.o; h.scale.setScalar(d.s); });
      const k = eio(P(u, 0, 7.6));
      camera.position.set(lerp(0.8, -0.3, k), lerp(1.2, 1.0, k), lerp(15.5, 13.8, k)); camera.lookAt(0, 0.1, 0);
    },
  };
})();

// --------------------------------------------------------------- roteiro
const MSG_MAE = 'Feliz aniversário, mãe! Tenho muito orgulho da senhora. Mais tarde estaremos juntos comemorando.';
const MSG_JARDE = 'Einar nasceu no meu aniversário de casamento, 22/12, e o José nasceu no meu aniversário de noivado com a Caroline. Difícil esquecer o aniversário dos dois prodígios kkk';

const SCENES = [
  [0.0, 7.0, (t, u) => SC.ext.update(u, t), SC.ext],
  [7.0, 14.5, (t, u) => SC.room.update(u, t, 'code'), SC.room],
  [14.5, 19.0, (t, u) => SC.room.update(u, t, 'clock'), SC.room],
  [19.0, 29.0, (t, u) => SC.face.update(u, t), SC.face],
  [29.0, 34.0, (t, u) => SC.dawn.update(u, t), SC.dawn],
  [34.0, 40.5, (t, u) => SC.phone.update(u, t), SC.phone],
  [40.5, 45.2, (t, u) => SC.sendMae.update(u, t), SC.sendMae],
  [45.2, 49.6, (t, u) => SC.mae.update(u, t), SC.mae],
  [49.6, 55.4, (t, u) => SC.sendJarde.update(u, t), SC.sendJarde],
  [55.4, 59.4, (t, u) => SC.jarde.update(u, t), SC.jarde],
  [59.4, DUR, (t, u) => SC.final.update(u, t), SC.final],
];
const CAPS = [
  [2.2, 6.6, 'Mais uma madrugada de código.', 'low'],
  [9.0, 14.2, 'Até que eu olhei o relógio...', 'low'],
  [16.3, 18.9, '03:00. Já era 22 de dezembro.', 'top'],
  [20.2, 23.6, 'Era aniversário da minha mãe.', 'low'],
  [24.3, 28.8, 'Tudo o que eu sou começou com ela.', 'low'],
  [30.0, 33.7, 'Horas depois...', 'top'],
  [36.0, 40.3, 'O filho do meu amigo de infância tinha acabado de nascer.', 'top'],
  [60.3, 63.2, 'Naquele dia, a gente ia comemorar em dobro.', 'low'],
];

const ov = document.getElementById('ov'), fade = document.getElementById('fade');
function el(cls, html, style) { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; Object.assign(d.style, style); ov.appendChild(d); return d; }
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

function overlay(t) {
  ov.innerHTML = '';
  for (const [a, b, txt, pos] of CAPS) {
    if (t < a || t >= b) continue;
    const al = Math.min(P(t, a, a + 0.25), 1 - P(t, b - 0.35, b));
    const n = Math.floor((t - a) * 34);
    const d = el('cap', esc(txt.slice(0, n)) + `<span style="opacity:0">${esc(txt.slice(n))}</span>`, { opacity: al });
    if (pos === 'top') d.style.top = '280px'; else d.style.top = '1360px';
  }
  if (t >= 0.6 && t < 5.8) el('small', '22 DE DEZEMBRO', { opacity: Math.min(P(t, 0.6, 1.1), 1 - P(t, 5.3, 5.8)) });
  // relógio do amanhecer
  if (t >= 29 && t < 34) {
    const k = eio(P(t - 29, 0.2, 4.6)); const m = Math.floor(180 + (461 - 180) * k);
    el('clock', `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, { top: '1480px', fontSize: '150px', opacity: Math.min(P(t, 29, 29.4), 1 - P(t, 33.6, 34)) });
  }
  // balões
  const send = (a, msg, to, dur) => {
    const u = t - a; const k = P(u, 0.3, 0.3 + dur); const s = 0.3 + dur + 0.5; const fly = ease(P(u, s, s + 0.5));
    if (u < 0 || fly >= 1) return;
    const n = Math.floor(msg.length * k); if (n <= 0) return;
    const b = el('bubble' + (u >= s ? ' sent' : ''), esc(msg.slice(0, n)) + `<span style="opacity:0">${esc(msg.slice(n))}</span>`, {});
    b.style.bottom = (1920 - 900 + fly * 900) + 'px'; b.style.opacity = 1 - fly;
    if (u < s + 0.2) el('tag', 'para: ' + to, { top: '960px' });
    if (u >= s) el('tag', 'enviada ✓✓', { top: (900 - fly * 900 - 0) + 'px', color: '#2b8a4a', opacity: 1 - fly });
  };
  const recv = (a, msg, reply) => {
    const u = t - a; const k = ease(P(u, 0.9, 1.3)); if (u < 0 || k <= 0) return;
    const b = el('bubble', `<span class="who">Pablo</span>${esc(msg)}`, { opacity: k });
    b.style.bottom = (1920 - 900 - (1 - k) * 40) + 'px';
    if (reply === 'kkk' && u > 2.6) { const r = el('bubble sent', 'kkkkkkk', { opacity: ease(P(u, 2.6, 2.9)) }); r.style.top = '940px'; r.style.left = '70%'; }
  };
  if (t >= 40.5 && t < 45.2) send(40.5, MSG_MAE, 'Mãe', 2.6);
  if (t >= 45.2 && t < 49.6) recv(45.2, MSG_MAE, 'heart');
  if (t >= 49.6 && t < 55.4) send(49.6, MSG_JARDE, 'Jarde', 3.4);
  if (t >= 55.4 && t < 59.4) recv(55.4, MSG_JARDE, 'kkk');
  // frase final
  if (t >= 63.4) {
    const k = ease(P(t, 63.4, 64.4));
    el('final', 'Quando minha família vence,<br>eu venço também.' + `<small style="opacity:${ease(P(t, 64.8, 65.6))}">22.12</small>`, { opacity: k, transform: `translateY(${(1 - k) * 30}px)` });
  }
}

window.render = t => {
  let i = SCENES.findIndex(([a, b]) => t >= a && t < b); if (i < 0) i = SCENES.length - 1;
  const [a, b, upd, sc] = SCENES[i];
  upd(t, t - a);
  renderer.render(sc.scene, sc.camera);
  overlay(t);
  // transição: mergulho rápido no preto entre cenas
  let f = Math.min(P(t, 0, 1.2), 1 - P(t, DUR - 1.6, DUR));
  const edge = Math.min(t - a, b - t);
  if (i > 0 && t - a < 0.3) f = Math.min(f, 0.25 + 0.75 * P(t - a, 0, 0.3));
  if (i < SCENES.length - 1 && b - t < 0.3) f = Math.min(f, 0.25 + 0.75 * P(b - t, 0, 0.3));
  fade.style.opacity = 1 - f;
};
window.ready = document.fonts.ready.then(() => true);

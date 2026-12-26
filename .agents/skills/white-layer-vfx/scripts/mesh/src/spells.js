// Mesh spells: white base meshes + choreography.
// Choreography here is the reference; WhiteMeshVFX.lua mirrors it.
import * as THREE from "three";
import * as BufferGeometryUtils from "three/addons/utils/BufferGeometryUtils.js";

// ---------- palettes [glow, rim, middle, core] ----------
export const ELEMENTS = {
  fire: ["#FF3A00", "#FF7A00", "#FFC23A", "#FFFFFF"],
  lightning: ["#2A4BFF", "#5FB4FF", "#BDE8FF", "#FFFFFF"],
  poison: ["#3D0A6B", "#7A2BD9", "#9CFF3A", "#F4FFE0"],
  ice: ["#1E5BFF", "#5FC8FF", "#CFF2FF", "#FFFFFF"],
  wind: ["#0E7A3A", "#3BD16F", "#B6FFB0", "#FFFFFF"],
};

// ---------- base meshes (unit size, centered) ----------
// Roblox MeshPart scales the mesh bounding box to Size,
// so every mesh is built to fit a 1x1x1 box, centered.

function finish(geo) {
  geo.computeBoundingBox();
  const bb = geo.boundingBox;
  const c = bb.getCenter(new THREE.Vector3());
  const s = bb.getSize(new THREE.Vector3());
  geo.translate(-c.x, -c.y, -c.z);
  geo.scale(1 / s.x, 1 / s.y, 1 / s.z);
  const flat = geo.index ? geo.toNonIndexed() : geo;
  flat.computeVertexNormals(); // faceted = toon friendly
  return flat;
}

// Hex prism with a pointed tip and a short bevel at the base.
export function crystalGeo() {
  const pts = [
    new THREE.Vector2(0.0, 0.0),
    new THREE.Vector2(0.8, 0.02),
    new THREE.Vector2(1.0, 0.1),
    new THREE.Vector2(1.0, 0.72),
    new THREE.Vector2(0.0, 1.0),
  ];
  const g = new THREE.LatheGeometry(pts, 6);
  // tilt the tip off-center so a cluster doesn't look stamped
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i);
    if (y > 0.72) p.setX(i, p.getX(i) + (y - 0.72) * 0.25);
  }
  return finish(g);
}

// Thick helical ribbon: 2.5 turns, widening toward the top.
export function ribbonGeo() {
  const turns = 2.5, seg = 120, thick = 0.035;
  const pos = [];
  const idx = [];
  for (let i = 0; i <= seg; i++) {
    const t = i / seg;
    const a = t * turns * Math.PI * 2;
    const r = 0.06 + 0.54 * Math.pow(t, 1.6);
    const y = t;
    const w = 0.05 + 0.1 * Math.sin(Math.PI * Math.min(t * 1.2, 1));
    for (const [dr, dy] of [[0, -w], [0, w], [-thick, w], [-thick, -w]]) {
      const rr = r + dr;
      pos.push(Math.cos(a) * rr, y + dy, Math.sin(a) * rr);
    }
  }
  for (let i = 0; i < seg; i++) {
    const b = i * 4, n = b + 4;
    for (let k = 0; k < 4; k++) {
      const k2 = (k + 1) % 4;
      idx.push(b + k, n + k2, n + k, b + k, b + k2, n + k2);
    }
  }
  // end caps
  const last = seg * 4;
  idx.push(0, 2, 1, 0, 3, 2, last, last + 1, last + 2, last, last + 2, last + 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return finish(g);
}

// Lumpy chunky cloud puff.
export function puffGeo() {
  const g = new THREE.IcosahedronGeometry(1, 2);
  const m = BufferGeometryUtils.mergeVertices(g);
  const p = m.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const n = 1 + 0.12 * Math.sin(v.x * 5.1 + 1.3) * Math.cos(v.y * 4.3)
      + 0.08 * Math.sin(v.z * 6.7 + v.y * 2.0);
    v.multiplyScalar(n);
    p.setXYZ(i, v.x, v.y, v.z);
  }
  return finish(m);
}

export const MESHES = { crystal: crystalGeo, ribbon: ribbonGeo, puff: puffGeo };

// ---------- helpers mirrored in Luau ----------
export const clamp01 = (x) => Math.max(0, Math.min(1, x));
export const easeOut = (x) => 1 - Math.pow(1 - clamp01(x), 3);
export function backOut(x) {
  x = clamp01(x);
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}
// deterministic per-index random, same formula in Luau
export const rnd = (i, k) => {
  const s = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
  return s - Math.floor(s);
};
export function darken(hex, k) {
  const c = new THREE.Color(hex);
  return "#" + c.multiplyScalar(k).getHexString();
}
export function mix(a, b, t) {
  const c = new THREE.Color(a).lerp(new THREE.Color(b), clamp01(t));
  return "#" + c.getHexString();
}

// A part state: mesh, role, size [x,y,z], pos [x,y,z],
// rot [x,y,z] applied as Ry*Rz*Rx (CFrame.Angles order YZX),
// color hex, transparency, neon (bool)

// ---------- spells (t in seconds) ----------
export const SPELLS = {
  crystals: { dur: 1.6, element: "ice", fn: crystals },
  tornado: { dur: 2.0, element: "wind", fn: tornado },
  explosion: { dur: 1.8, element: "fire", fn: explosion },
};

function crystals(t, pal) {
  const [glow, rim, middle, core] = pal;
  const out = [];
  const N = 11;
  const fade = clamp01((t - 1.1) / 0.35);
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2 + rnd(i, 1) * 0.5;
    const tilt = i === 0 ? 0 : 0.35 + rnd(i, 2) * 0.45;
    const h = i === 0 ? 5.2 : 2.4 + rnd(i, 3) * 2.4;
    const w = i === 0 ? 1.4 : 0.8 + rnd(i, 4) * 0.4;
    const grow = backOut((t - i * 0.03) / 0.2);
    const hh = h * grow;
    if (hh <= 0.01) continue;
    const dir = [Math.sin(tilt) * Math.cos(a), Math.cos(tilt), -Math.sin(tilt) * Math.sin(a)];
    const base = i === 0 ? [0, 0, 0] : [dir[0] * 0.6, 0, dir[2] * 0.6];
    const c = (k) => [base[0] + dir[0] * hh * k, base[1] + dir[1] * hh * k, base[2] + dir[2] * hh * k];
    out.push({ mesh: "crystal", size: [w, hh, w], pos: c(0.5), rot: [0, a, -tilt],
      color: middle, transparency: fade, neon: false, outline: true });
    const coreFade = clamp01((t - 0.15) / 0.3);
    if (coreFade < 1)
      out.push({ mesh: "crystal", size: [w * 0.45, hh * 0.85, w * 0.45], pos: c(0.45), rot: [0, a, -tilt],
        color: core, transparency: 0.1 + 0.9 * coreFade, neon: true });
  }
  // glow flash
  const g = clamp01(t / 0.35);
  if (g < 1)
    out.push({ mesh: "puff", size: [7 * easeOut(g), 0.3, 7 * easeOut(g)], pos: [0, 0.1, 0], rot: [0, 0, 0],
      color: glow, transparency: 0.55 + 0.45 * g, neon: true, additive: true });
  // shatter shards
  if (t > 1.0) {
    const k = (t - 1.0) / 0.6;
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const sp = 3 + rnd(i, 5) * 3;
      const y = 1 + rnd(i, 6) * 2.5 + sp * 0.6 * k - 9 * k * k * 0.5;
      out.push({ mesh: "crystal", size: [0.25, 0.6, 0.25],
        pos: [Math.cos(a) * sp * k, y, Math.sin(a) * sp * k], rot: [k * 6 + i, a, k * 4],
        color: rim, transparency: clamp01(k), neon: false, outline: true });
    }
  }
  return out;
}

function tornado(t, pal) {
  const [glow, rim, middle, core] = pal;
  const out = [];
  const rise = backOut(t / 0.35);
  const end = clamp01((t - 1.4) / 0.6);
  const H = 6 * rise, W = 5.5 * (1 + 0.3 * end);
  const spin = t * Math.PI * 4;
  if (H > 0.05) {
    out.push({ mesh: "ribbon", size: [W, H, W], pos: [0, H / 2, 0], rot: [0, -spin, 0],
      color: middle, transparency: end, neon: false, outline: true });
    out.push({ mesh: "ribbon", size: [W, H, W], pos: [0, H / 2, 0], rot: [0, -spin + 2.1, 0],
      color: middle, transparency: end, neon: false, outline: true });
    out.push({ mesh: "ribbon", size: [W * 0.75, H * 0.9, W * 0.75], pos: [0, H * 0.45, 0], rot: [0, spin * 1.3 + 1.5, 0],
      color: rim, transparency: 0.15 + 0.85 * end, neon: false, outline: true });
    const coreFade = clamp01((t - 0.9) / 0.5);
    out.push({ mesh: "ribbon", size: [W * 0.35, H * 0.8, W * 0.35], pos: [0, H * 0.4, 0], rot: [0, -spin * 1.8, 0],
      color: core, transparency: 0.2 + 0.8 * coreFade, neon: true });
  }
  // ground glow ring
  out.push({ mesh: "puff", size: [5 * rise, 0.25, 5 * rise], pos: [0, 0.1, 0], rot: [0, 0, 0],
    color: glow, transparency: 0.5 + 0.5 * end, neon: true, additive: true });
  // orbiting debris
  for (let i = 0; i < 8; i++) {
    const a = spin * 0.8 + (i / 8) * Math.PI * 2;
    const y = (0.15 + rnd(i, 7) * 0.8) * H;
    const r = (0.3 + 0.35 * (y / Math.max(H, 0.01))) * W;
    out.push({ mesh: "crystal", size: [0.2, 0.45, 0.2], pos: [Math.cos(a) * r, y, Math.sin(a) * r],
      rot: [t * 5 + i, a, t * 3], color: rim, transparency: end, neon: false, outline: true });
  }
  return out;
}

function explosion(t, pal) {
  const [glow, rim, middle, core] = pal;
  const smoke = darken(glow, 0.3);
  const out = [];
  // color over life: white-hot -> body -> dark smoke (dark twin)
  const col = t < 0.15 ? core : t < 0.45 ? mix(core, middle, (t - 0.15) / 0.3)
    : t < 0.9 ? mix(middle, rim, (t - 0.45) / 0.45) : mix(rim, smoke, (t - 0.9) / 0.4);
  const grow = backOut(t / 0.3);
  const lift = easeOut(t / 0.7);
  const end = clamp01((t - 1.2) / 0.6);
  const shrink = 1 - 0.5 * end;
  // stem
  for (let i = 0; i < 3; i++) {
    const s = (1.6 - i * 0.35) * grow * shrink;
    out.push({ mesh: "puff", size: [s, s * 1.2, s], pos: [0, 0.6 + i * 1.0 * lift, 0], rot: [0, i * 1.7, 0],
      color: col, transparency: end, neon: false, outline: true });
  }
  // cap
  const capY = 1.2 + 2.6 * lift;
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const r = i === 7 ? 0 : 1.3 * grow;
    const s = (i === 7 ? 2.4 : 1.7 + rnd(i, 8) * 0.5) * grow * shrink;
    out.push({ mesh: "puff", size: [s, s * 0.85, s],
      pos: [Math.cos(a) * r, capY + (i === 7 ? 0.7 : rnd(i, 9) * 0.4), Math.sin(a) * r],
      rot: [0, a, 0], color: col, transparency: end, neon: false, outline: true });
  }
  // core flash
  const f = clamp01(t / 0.3);
  if (f < 1) out.push({ mesh: "puff", size: [4.5 * easeOut(f), 4.5 * easeOut(f), 4.5 * easeOut(f)], pos: [0, 1.5, 0],
    rot: [0, 0, 0], color: core, transparency: 0.2 + 0.8 * f, neon: true, additive: true });
  // glow dome
  if (t < 1.0) out.push({ mesh: "puff", size: [7 * grow, 4 * grow, 7 * grow], pos: [0, 2, 0], rot: [0, 0, 0],
    color: glow, transparency: 0.7 + 0.3 * clamp01(t / 1.0), neon: true, additive: true });
  // rock debris with gravity
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2 + rnd(i, 10);
    const sp = 4 + rnd(i, 11) * 4, up = 5 + rnd(i, 12) * 4;
    const y = 0.5 + up * t - 9.8 * t * t * 0.5;
    if (y < 0) continue;
    const s = 0.3 + rnd(i, 13) * 0.3;
    out.push({ mesh: "puff", size: [s, s, s], pos: [Math.cos(a) * sp * t, y, Math.sin(a) * sp * t],
      rot: [t * 4, a, t * 2], color: smoke, transparency: 0, neon: false, outline: true });
  }
  return out;
}

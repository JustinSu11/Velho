// Headless preview + .glb export for the mesh spells.
import * as THREE from "three";
import * as BufferGeometryUtils from "three/addons/utils/BufferGeometryUtils.js";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";
import { MESHES, SPELLS, ELEMENTS } from "./spells.js";

const geos = {};
const hulls = {};
const PUSH = { crystal: 0.035, puff: 0.025, ribbon: 0.006 };
for (const [k, f] of Object.entries(MESHES)) {
  geos[k] = f();
  // outline hull: smooth normals, push out
  const m = BufferGeometryUtils.mergeVertices(geos[k].clone().deleteAttribute("normal"), 1e-4);
  m.computeVertexNormals();
  const p = m.attributes.position, n = m.attributes.normal;
  for (let i = 0; i < p.count; i++)
    p.setXYZ(i, p.getX(i) + n.getX(i) * PUSH[k], p.getY(i) + n.getY(i) * PUSH[k], p.getZ(i) + n.getZ(i) * PUSH[k]);
  hulls[k] = m;
}

const steps = new Uint8Array([90, 170, 255]);
const gradientMap = new THREE.DataTexture(steps, 3, 1, THREE.RedFormat);
gradientMap.minFilter = gradientMap.magFilter = THREE.NearestFilter;
gradientMap.needsUpdate = true;

function makeScene() {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#12121c");
  scene.add(new THREE.AmbientLight(0xffffff, 1.2));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2);
  sun.position.set(4, 8, 6);
  scene.add(sun);
  const ground = new THREE.Mesh(new THREE.CylinderGeometry(7, 7, 0.2, 48),
    new THREE.MeshToonMaterial({ color: "#3a3a46", gradientMap }));
  ground.position.y = -0.1;
  scene.add(ground);
  const group = new THREE.Group();
  scene.add(group);
  return { scene, group };
}

const euler = new THREE.Euler();
function drawParts(group, parts) {
  for (const c of group.children) { c.material.dispose(); }
  group.clear();
  for (const s of parts) {
    if (s.transparency >= 0.999) continue;
    const op = 1 - s.transparency;
    let mat;
    if (s.neon) {
      mat = new THREE.MeshBasicMaterial({ color: s.color, transparent: true, opacity: op,
        depthWrite: !s.additive, blending: s.additive ? THREE.AdditiveBlending : THREE.NormalBlending });
    } else {
      mat = new THREE.MeshToonMaterial({ color: s.color, gradientMap, transparent: op < 1, opacity: op });
    }
    const mesh = new THREE.Mesh(geos[s.mesh], mat);
    mesh.scale.set(...s.size);
    mesh.position.set(...s.pos);
    euler.set(s.rot[0], s.rot[1], s.rot[2], "YZX");
    mesh.quaternion.setFromEuler(euler);
    group.add(mesh);
    if (s.outline && op > 0.05) {
      const h = new THREE.Mesh(hulls[s.mesh], new THREE.MeshBasicMaterial({ color: "#000000",
        side: THREE.BackSide, transparent: op < 1, opacity: op }));
      h.scale.copy(mesh.scale);
      h.position.copy(mesh.position);
      h.quaternion.copy(mesh.quaternion);
      group.add(h);
    }
  }
}

// rows of [spell, element]; columns sweep time together
window.run = async function ({ rows, fps, w, h }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  const cols = rows[0].length;
  renderer.setSize(w * cols, h * rows.length);
  document.body.appendChild(renderer.domElement);
  renderer.setScissorTest(true);
  const cams = [];
  const scenes = rows.map((r) => r.map(() => makeScene()));
  const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 100);
  camera.position.set(7, 4.2, 9.5);
  camera.lookAt(0, 2.4, 0);
  const maxDur = Math.max(...Object.values(SPELLS).map((s) => s.dur));
  const n = Math.round((maxDur + 0.3) * fps);
  const frames = [];
  for (let f = 0; f < n; f++) {
    const t = f / fps;
    rows.forEach((row, ri) => row.forEach(([spell, el], ci) => {
      const S = SPELLS[spell];
      const tt = Math.min(t, S.dur);
      const { scene, group } = scenes[ri][ci];
      drawParts(group, t <= S.dur ? S.fn(tt, ELEMENTS[el]) : []);
      const x = ci * w, y = (rows.length - 1 - ri) * h;
      renderer.setViewport(x, y, w, h);
      renderer.setScissor(x, y, w, h);
      renderer.render(scene, camera);
    }));
    frames.push(renderer.domElement.toDataURL("image/jpeg", 0.85));
  }
  return frames;
};

window.exportGlb = async function () {
  const exporter = new GLTFExporter();
  const out = {};
  for (const k of Object.keys(geos)) {
    const mesh = new THREE.Mesh(geos[k], new THREE.MeshStandardMaterial({ color: 0xffffff }));
    mesh.name = k;
    const buf = await exporter.parseAsync(mesh, { binary: true });
    out[k] = btoa(String.fromCharCode(...new Uint8Array(buf)));
    out[k + "_tris"] = geos[k].attributes.position.count / 3;
  }
  return out;
};
window.ready = true;

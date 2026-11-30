import * as THREE from 'three';
import {createNoise3D} from 'simplex-noise';
import {interpolate} from 'remotion';
import {easeIO} from '../theme';

export const rand = (seed: number) => {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};
export const noise3 = (seed: number) => createNoise3D(rand(seed));
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const ramp = (f: number, a: number, b: number, from = 0, to = 1, ease = easeIO) => interpolate(f, [a, b], [from, to], {...clamp, easing: ease});
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// keyframed vector track with eased segments: [[frame, [x,y,z]], ...]
export const track = (keys: [number, number[]][], f: number, ease = easeIO) => {
  if (f <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [fa, a] = keys[i], [fb, b] = keys[i + 1];
    if (f <= fb) { const t = ease((f - fa) / (fb - fa)); return a.map((v, k) => v + (b[k] - v) * t); }
  }
  return keys[keys.length - 1][1];
};

// paint every triangle of a NON-indexed geometry with one colour → crisp low-poly facets
export const paintFaces = (geo: THREE.BufferGeometry, colorOf: (cx: number, cy: number, cz: number, i: number) => THREE.Color) => {
  const pos = geo.getAttribute('position');
  const cols = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i += 3) {
    const cx = (pos.getX(i) + pos.getX(i + 1) + pos.getX(i + 2)) / 3;
    const cy = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3;
    const cz = (pos.getZ(i) + pos.getZ(i + 1) + pos.getZ(i + 2)) / 3;
    const c = colorOf(cx, cy, cz, i / 3);
    for (let k = 0; k < 3; k++) { cols[(i + k) * 3] = c.r; cols[(i + k) * 3 + 1] = c.g; cols[(i + k) * 3 + 2] = c.b; }
  }
  geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  return geo;
};

// soft radial glow texture (for moon halos / atmosphere)
const glowCache: Record<string, THREE.Texture> = {};
export const glowTexture = (inner = 'rgba(255,255,255,1)', outer = 'rgba(255,255,255,0)') => {
  const key = inner + outer;
  if (glowCache[key]) return glowCache[key];
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, inner);
  gr.addColorStop(0.25, inner.replace(/[\d.]+\)$/, '0.35)'));
  gr.addColorStop(1, outer);
  g.fillStyle = gr;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  glowCache[key] = t;
  return t;
};

// project a world point to 1080x1920 screen px for a given camera pose (for HTML labels over 3D)
export const toScreen = (p: number[], camPos: number[], target: number[], fov: number) => {
  const cam = new THREE.PerspectiveCamera(fov, 1080 / 1920, 0.1, 2000);
  cam.position.set(camPos[0], camPos[1], camPos[2]);
  cam.up.set(0, 1, 0);
  if (Math.abs(camPos[0] - target[0]) < 1e-4 && Math.abs(camPos[2] - target[2]) < 1e-4) cam.up.set(0, 0, -1);
  cam.lookAt(target[0], target[1], target[2]);
  cam.updateMatrixWorld();
  const v = new THREE.Vector3(p[0], p[1], p[2]).project(cam);
  return [((v.x + 1) / 2) * 1080, ((1 - v.y) / 2) * 1920] as const;
};

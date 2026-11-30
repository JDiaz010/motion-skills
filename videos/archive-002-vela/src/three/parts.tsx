import React, {useMemo} from 'react';
import * as THREE from 'three';
import {useThree} from '@react-three/fiber';
import {C} from '../theme';
import {rand, noise3, paintFaces, glowTexture, smooth} from '../lib/util';

// ---------- camera rig: pose set synchronously every frame ----------
export const CameraRig: React.FC<{pos: number[]; look: number[]; fov?: number; up?: number[]}> = ({pos, look, fov = 40, up = [0, 1, 0]}) => {
  const {camera} = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.up.set(up[0], up[1], up[2]);
  cam.lookAt(look[0], look[1], look[2]);
  if (cam.fov !== fov) { cam.fov = fov; cam.updateProjectionMatrix(); }
  cam.near = 0.1; cam.far = 3000; cam.updateProjectionMatrix();
  return null;
};

// ---------- faceted moon (ivory Moon / blue-silver Moon II share one mesh recipe) ----------
const moonGeo = (seed: number, detail = 3) => {
  const g = new THREE.IcosahedronGeometry(1, detail);
  const n = noise3(seed), r = rand(seed);
  const craters = Array.from({length: 9}, () => {
    const v = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize();
    return {v, s: 0.18 + r() * 0.25, d: 0.05 + r() * 0.05};
  });
  const p = g.getAttribute('position'); const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).normalize();
    let h = 1 + n(v.x * 2.2, v.y * 2.2, v.z * 2.2) * 0.035;
    for (const c of craters) { const a = v.angleTo(c.v); if (a < c.s) h -= c.d * Math.cos((a / c.s) * Math.PI * 0.5); }
    v.multiplyScalar(h); p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  const base = new THREE.Color(), dark = new THREE.Color();
  return {g, n, base, dark};
};
export const Moon: React.FC<{which: 1 | 2; position: number[]; radius: number; glow?: number; emissive?: number; rotation?: number; lit?: boolean}> = ({which, position, radius, glow = 1, emissive = 0.55, rotation = 0, lit = true}) => {
  const geo = useMemo(() => {
    const {g, n} = moonGeo(which === 1 ? 7 : 19);
    const base = new THREE.Color(which === 1 ? C.moon1 : C.moon2);
    const maria = new THREE.Color(which === 1 ? '#b9ad94' : '#7f93b2');
    return paintFaces(g, (x, y, z) => {
      const m = n(x * 1.3 + 4, y * 1.3, z * 1.3);
      return m > 0.25 ? maria.clone() : base.clone().multiplyScalar(0.92 + (n(x * 6, y * 6, z * 6) * 0.08));
    });
  }, [which]);
  const tex = useMemo(() => glowTexture(which === 1 ? 'rgba(255,240,210,0.9)' : 'rgba(190,210,255,0.9)', 'rgba(0,0,0,0)'), [which]);
  const col = which === 1 ? C.moon1 : C.moon2;
  return (
    <group position={position as any}>
      {glow > 0 && <sprite scale={[radius * 7, radius * 7, 1]}><spriteMaterial map={tex} transparent opacity={0.55 * glow} depthWrite={false} blending={THREE.AdditiveBlending} fog={false} /></sprite>}
      <mesh geometry={geo} scale={radius} rotation={[0.3, rotation, 0.1]}>
        {lit ? <meshStandardMaterial vertexColors flatShading roughness={1} emissive={col} emissiveIntensity={emissive} fog={false} />
             : <meshBasicMaterial vertexColors fog={false} />}
      </mesh>
    </group>
  );
};

// ---------- faceted Earth ----------
export const useEarthGeo = () => useMemo(() => {
  const g = new THREE.IcosahedronGeometry(1, 5);
  const n = noise3(3);
  const ocean = new THREE.Color('#1c4374'), oceanDeep = new THREE.Color('#15345e'), green = new THREE.Color('#4f6e3e'), green2 = new THREE.Color('#5f7a45'), sand = new THREE.Color('#a08a58'), ice = new THREE.Color('#b9c8dc');
  return paintFaces(g, (x, y, z) => {
    const len = Math.hypot(x, y, z); x /= len; y /= len; z /= len;
    const e = n(x * 1.5, y * 1.5, z * 1.5) + 0.5 * n(x * 3.4, y * 3.4, z * 3.4) + 0.2 * n(x * 8, y * 8, z * 8);
    if (Math.abs(y) > 0.955 + n(x * 4, 0, z * 4) * 0.02) return ice;
    if (e > 0.18) {
      const dry = n(x * 2.5 + 9, y * 2.5, z * 2.5);
      if (Math.abs(y) < 0.4 && dry > 0.15) return sand;
      return e > 0.45 ? green2 : green;
    }
    return e > -0.05 ? ocean : oceanDeep;
  });
}, []);
export const useCloudShell = () => useMemo(() => {
  const src = new THREE.IcosahedronGeometry(1.035, 4);
  const n = noise3(41);
  const p = src.getAttribute('position');
  const keep: number[] = [];
  for (let i = 0; i < p.count; i += 3) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    if (n(x * 3.2, y * 3.2, z * 3.2) > 0.38) for (let k = 0; k < 3; k++) keep.push(p.getX(i + k), p.getY(i + k), p.getZ(i + k));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(keep, 3));
  g.computeVertexNormals();
  return g;
}, []);
export const Earth: React.FC<{position?: number[]; radius?: number; spin?: number; tilt?: number; atmosphere?: number; clouds?: boolean; cloudOpacity?: number}> = ({position = [0, 0, 0], radius = 1, spin = 0, tilt = 0.41, atmosphere = 1, clouds = true, cloudOpacity = 0.45}) => {
  const geo = useEarthGeo();
  const cl = useCloudShell();
  const tex = useMemo(() => glowTexture('rgba(110,170,255,0.75)', 'rgba(0,0,0,0)'), []);
  return (
    <group position={position as any} scale={radius}>
      {atmosphere > 0 && <sprite scale={[3.0, 3.0, 1]}><spriteMaterial map={tex} transparent opacity={0.5 * atmosphere} depthWrite={false} blending={THREE.AdditiveBlending} fog={false} /></sprite>}
      <group rotation={[0, 0, tilt]}>
        <mesh geometry={geo} rotation={[0, spin, 0]}><meshStandardMaterial vertexColors flatShading roughness={0.85} metalness={0} fog={false} /></mesh>
        {clouds && cloudOpacity > 0.01 && <mesh geometry={cl} rotation={[0, spin * 1.15 + 0.6, 0]}><meshStandardMaterial color="#f2f5fa" flatShading transparent opacity={cloudOpacity} roughness={1} depthWrite={false} fog={false} /></mesh>}
      </group>
    </group>
  );
};

// ---------- star field ----------
export const Stars: React.FC<{count?: number; radius?: number; seed?: number; size?: number; opacity?: number; band?: number}> = ({count = 1800, radius = 900, seed = 5, size = 2.2, opacity = 0.9, band = 0}) => {
  const geo = useMemo(() => {
    const r = rand(seed); const pts: number[] = []; const cols: number[] = [];
    for (let i = 0; i < count; i++) {
      let v = new THREE.Vector3(r() * 2 - 1, r() * 2 - 1, r() * 2 - 1).normalize();
      if (band > 0 && i < count * band) { // Milky Way band: squash onto a tilted great circle
        const a = r() * Math.PI * 2, spread = (r() - 0.5) * 0.25 * (r() + 0.2);
        v = new THREE.Vector3(Math.cos(a), spread, Math.sin(a)).applyEuler(new THREE.Euler(0.9, 0.3, 0.5)).normalize();
      }
      pts.push(v.x * radius, v.y * radius, v.z * radius);
      const b = 0.5 + r() * 0.5, warm = r();
      cols.push(b * (warm > 0.8 ? 1 : 0.85), b * 0.9, b);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    return g;
  }, [count, radius, seed, band]);
  return <points geometry={geo}><pointsMaterial vertexColors size={size} sizeAttenuation={false} transparent opacity={opacity} depthWrite={false} fog={false} /></points>;
};

// ---------- low-poly cloud bank ----------
export const CloudBank: React.FC<{position: number[]; scale?: number; seed?: number; color?: string; opacity?: number; puffs?: number}> = ({position, scale = 1, seed = 1, color = '#3d5482', opacity = 0.97, puffs = 7}) => {
  const items = useMemo(() => { const r = rand(seed); return Array.from({length: puffs}, (_, i) => ({p: [(i - puffs / 2) * 2.4 + (r() - 0.5) * 1.5, (r() - 0.5) * 1.2, (r() - 0.5) * 2], s: 1.6 + r() * 1.8, ry: r() * 6})); }, [seed, puffs]);
  return (
    <group position={position as any} scale={scale}>
      {items.map((it, i) => (
        <mesh key={i} position={it.p as any} scale={[it.s * 1.4, it.s * 0.6, it.s]} rotation={[0, it.ry, 0]}>
          <icosahedronGeometry args={[1, 1]} />
          <meshStandardMaterial color={color} emissive="#16224a" emissiveIntensity={0.55} flatShading roughness={1} transparent opacity={opacity} />
        </mesh>
      ))}
    </group>
  );
};

// ---------- standing human silhouette (low-poly) ----------
export const Figure: React.FC<{position: number[]; scale?: number; rotY?: number; pose?: 'stand' | 'point' | 'sit'}> = ({position, scale = 1, rotY = 0, pose = 'stand'}) => {
  const m = <meshBasicMaterial color="#020308" />;
  const sit = pose === 'sit';
  return (
    <group position={position as any} scale={scale} rotation={[0, rotY, 0]}>
      {!sit && <mesh position={[-0.11, 0.42, 0]}><boxGeometry args={[0.15, 0.84, 0.16]} />{m}</mesh>}
      {!sit && <mesh position={[0.11, 0.42, 0]}><boxGeometry args={[0.15, 0.84, 0.16]} />{m}</mesh>}
      {sit && <mesh position={[0, 0.12, 0.2]}><boxGeometry args={[0.4, 0.2, 0.55]} />{m}</mesh>}
      <mesh position={[0, sit ? 0.55 : 1.15, 0]}><cylinderGeometry args={[0.22, 0.17, 0.72, 6]} />{m}</mesh>
      <mesh position={[0, sit ? 1.05 : 1.65, 0]}><icosahedronGeometry args={[0.15, 0]} />{m}</mesh>
      <mesh position={[-0.28, sit ? 0.55 : 1.15, 0]} rotation={[0, 0, 0.12]}><boxGeometry args={[0.1, 0.62, 0.1]} />{m}</mesh>
      <mesh position={pose === 'point' ? [0.36, 1.48, -0.1] : [0.28, sit ? 0.55 : 1.15, 0]} rotation={pose === 'point' ? [0.4, 0, -1.9] : [0, 0, -0.12]}><boxGeometry args={[0.1, 0.62, 0.1]} />{m}</mesh>
    </group>
  );
};

// ---------- animated low-poly ocean (denser near camera) ----------
export const Ocean: React.FC<{t: number; y?: number; near?: number; far?: number; width?: number; color?: string; amp?: number; nx?: number; nz?: number; center?: number[]}> = ({t, y = 0, near = 2, far = 420, width = 1.15, color = C.ocean, amp = 1, nx = 70, nz = 70, center = [0, 0]}) => {
  const {geo, base} = useMemo(() => {
    const pts: number[] = [];
    const grid: number[][] = [];
    for (let j = 0; j <= nz; j++) {
      const v = j / nz, z = -(near + (far - near) * Math.pow(v, 2.1));
      const half = (-z) * width + 6;
      const row: number[] = [];
      for (let i = 0; i <= nx; i++) { const x = (i / nx - 0.5) * 2 * half + ((j % 2) * 0.5 / nx) * 2 * half; row.push(x, z); }
      grid.push(row);
    }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const a = [grid[j][i * 2], grid[j][i * 2 + 1]], b = [grid[j][i * 2 + 2], grid[j][i * 2 + 3]], c = [grid[j + 1][i * 2], grid[j + 1][i * 2 + 1]], d = [grid[j + 1][i * 2 + 2], grid[j + 1][i * 2 + 3]];
      pts.push(a[0], 0, a[1], c[0], 0, c[1], b[0], 0, b[1], b[0], 0, b[1], c[0], 0, c[1], d[0], 0, d[1]);
    }
    const g = new THREE.BufferGeometry();
    const arr = new Float32Array(pts);
    g.setAttribute('position', new THREE.BufferAttribute(arr, 3));
    return {geo: g, base: arr.slice()};
  }, [near, far, width, nx, nz]);
  const p = geo.getAttribute('position') as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = base[i * 3] + center[0], z = base[i * 3 + 2] + center[1];
    const h = (Math.sin(x * 0.35 + t * 1.3) * 0.28 + Math.sin(z * 0.42 - t * 1.1 + x * 0.12) * 0.32 + Math.sin((x + z) * 0.9 + t * 2.1) * 0.1) * amp;
    p.setY(i, h);
  }
  p.needsUpdate = true;
  geo.computeVertexNormals();
  return <mesh geometry={geo} position={[center[0], y, center[1]]}><meshStandardMaterial color={color} flatShading roughness={0.3} metalness={0.25} emissive="#0c1d3a" emissiveIntensity={0.6} /></mesh>;
};

// ---------- coastal terrain (cliff) ----------
export const coastZ = (x: number) => -11 - 0.22 * x + Math.sin(x * 0.21) * 1.6;
export const terrainH = (n: (a: number, b: number, c: number) => number, x: number, z: number) => {
  const d = z - coastZ(x); // >0 land
  const land = smooth(-0.6, 1.4, d);
  const top = 4.6 + n(x * 0.08, 0, z * 0.08) * 1.4 + Math.max(0, d - 8) * 0.12 + n(x * 0.3, 1, z * 0.3) * 0.35;
  return land * top + (1 - land) * (-2.5 + n(x * 0.2, 2, z * 0.2) * 0.8);
};
export const useTerrain = (seed = 11) => useMemo(() => {
  const n = noise3(seed);
  const nx = 120, nz = 80, x0 = -36, x1 = 36, z0 = -24, z1 = 22;
  const pts: number[] = [];
  const P = (i: number, j: number) => { const x = x0 + ((x1 - x0) * i) / nx + (j % 2 ? 0.3 : 0), z = z0 + ((z1 - z0) * j) / nz; return [x, terrainH(n, x, z), z]; };
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = P(i, j), b = P(i + 1, j), c = P(i, j + 1), d = P(i + 1, j + 1); pts.push(...a, ...c, ...b, ...b, ...c, ...d); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  g.computeVertexNormals();
  const rock = new THREE.Color('#47526e'), rock2 = new THREE.Color('#3b4560'), grass = new THREE.Color('#2f474c'), grass2 = new THREE.Color('#37514f');
  paintFaces(g, (x, y, z, i) => {
    const pos = g.getAttribute('position');
    const a = new THREE.Vector3().fromBufferAttribute(pos, i * 3), b = new THREE.Vector3().fromBufferAttribute(pos, i * 3 + 1), c = new THREE.Vector3().fromBufferAttribute(pos, i * 3 + 2);
    const nrm = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)).normalize();
    const steep = Math.abs(nrm.y) < 0.75;
    const v = n(x * 0.5, y, z * 0.5) > 0;
    return steep ? (v ? rock : rock2) : (v ? grass : grass2);
  });
  return {geo: g, n};
}, [seed]);

// ---------- moonlight path: flickering additive glints on the water below a moon ----------
export const MoonPath: React.FC<{t: number; moon: number[]; cam: number[]; count?: number; color?: string; intensity?: number; seed?: number; width?: number}> = ({t, moon, cam, count = 260, color = '#fff3d6', intensity = 1, seed = 3, width = 1}) => {
  const tex = useMemo(() => glowTexture('rgba(255,255,255,1)', 'rgba(0,0,0,0)'), []);
  const pts = useMemo(() => {
    const r = rand(seed);
    return Array.from({length: count}, () => ({u: Math.pow(r(), 0.7), s: (r() - 0.5), ph: r() * 100, sp: 2 + r() * 5, sz: 0.5 + r()}));
  }, [count, seed]);
  // point on the water under the moon, far away, and the near point under the camera
  const far = [moon[0] * 0.45, 0.15, moon[2] * 0.45], near = [cam[0], 0.15, cam[2] - 8];
  return (
    <group>
      {pts.map((p, i) => {
        const x = near[0] + (far[0] - near[0]) * p.u, z = near[2] + (far[2] - near[2]) * p.u;
        const dist = Math.hypot(x - cam[0], z - cam[2]);
        const spread = (0.8 + dist * 0.06) * width;
        const fl = Math.max(0, Math.sin(t * p.sp + p.ph)) ** 3;
        const sz = (0.25 + dist * 0.012) * p.sz * 2.2;
        return (
          <sprite key={i} position={[x + p.s * spread * 2, 0.2, z]} scale={[sz * 2.2, sz * 0.5, 1]}>
            <spriteMaterial map={tex} color={color} transparent opacity={fl * intensity * (0.35 + 0.65 * (1 - p.u))} depthWrite={false} blending={THREE.AdditiveBlending} fog={false} />
          </sprite>
        );
      })}
    </group>
  );
};

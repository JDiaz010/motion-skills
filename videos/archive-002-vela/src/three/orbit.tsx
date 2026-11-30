import React, {useMemo} from 'react';
import * as THREE from 'three';

// orbit ring drawn on progressively (0..1), as a thin tube so it has real thickness at 1080p
export const OrbitRing: React.FC<{radius: number; incl: number; progress?: number; start?: number; color: string; opacity?: number; thick?: number; wobble?: (a: number) => number}> = ({radius, incl, progress = 1, start = 0, color, opacity = 0.7, thick = 0.02, wobble}) => {
  const q = Math.round(progress * 200) / 200;
  const geo = useMemo(() => {
    if (q <= 0.002) return null;
    const pts: THREE.Vector3[] = [];
    const N = Math.max(8, Math.round(160 * q));
    for (let i = 0; i <= N; i++) {
      const a = start + (i / N) * q * Math.PI * 2;
      const r = radius * (wobble ? wobble(a) : 1);
      pts.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r * Math.sin(incl), -Math.sin(a) * r * Math.cos(incl)));
    }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), N, thick, 5, false);
  }, [q, radius, incl, start, thick, wobble]);
  if (!geo) return null;
  return <mesh geometry={geo}><meshBasicMaterial color={color} transparent opacity={opacity} depthWrite={false} fog={false} /></mesh>;
};

// tidal ocean shell: equilibrium-tide P2 deformation toward each moon (exaggerated for the diagram)
export const TideShell: React.FC<{radius: number; moons: {dir: number[]; amp: number}[]; opacity?: number; color?: string}> = ({radius, moons, opacity = 0.55, color = '#4a9be6'}) => {
  const {geo, base} = useMemo(() => {
    const g = new THREE.IcosahedronGeometry(1, 4);
    return {geo: g, base: (g.getAttribute('position').array as Float32Array).slice()};
  }, []);
  const p = geo.getAttribute('position') as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = base[i * 3], y = base[i * 3 + 1], z = base[i * 3 + 2];
    let k = 1;
    for (const m of moons) { const d = x * m.dir[0] + y * m.dir[1] + z * m.dir[2]; k += m.amp * (3 * d * d - 1) / 2; }
    p.setXYZ(i, x * radius * k, y * radius * k, z * radius * k);
  }
  p.needsUpdate = true;
  geo.computeVertexNormals();
  return <mesh geometry={geo}><meshStandardMaterial color={color} flatShading transparent opacity={opacity} roughness={0.25} metalness={0.1} emissive="#0d2a55" emissiveIntensity={0.6} depthWrite={false} /></mesh>;
};

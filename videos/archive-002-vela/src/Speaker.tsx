import React from 'react';
import {Delaunay} from 'd3-delaunay';
import {useCurrentFrame, interpolate, spring, useVideoConfig} from 'remotion';
import amp from './data/amp.json';
import {C} from './theme';
import {rand} from './lib/util';

// ---------- build the low-poly bust once (deterministic) ----------
type Pt = [number, number];
const ellipse = (cx: number, cy: number, rx: number, ry: number, n: number, a0 = 0, a1 = Math.PI * 2): Pt[] =>
  Array.from({length: n}, (_, i) => {
    const a = a0 + ((a1 - a0) * i) / n;
    return [cx + rx * Math.cos(a), cy + ry * Math.sin(a)];
  });
const inPoly = ([x, y]: Pt, poly: Pt[]) => {
  let ins = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) ins = !ins;
  }
  return ins;
};

const FACE = ellipse(150, 128, 47, 62, 28);
// narrow the chin: pull lower points inward
FACE.forEach((p) => { if (p[1] > 150) p[0] = 150 + (p[0] - 150) * (1 - (p[1] - 150) / 110); });
const HAIR_BACK: Pt[] = [[92, 120], [88, 80], [104, 50], [130, 36], [170, 36], [196, 50], [212, 80], [208, 120], [214, 170], [222, 215], [196, 232], [176, 210], [124, 210], [104, 232], [78, 215], [86, 170]];
const FRINGE: Pt[] = [[98, 112], [100, 82], [114, 58], [140, 46], [168, 48], [190, 60], [202, 84], [203, 112], [192, 92], [176, 80], [156, 86], [140, 78], [118, 88], [104, 104]];
const BUN: Pt[] = ellipse(150, 30, 34, 22, 14);
const DIADEM: Pt[] = [[104, 92], [126, 76], [150, 72], [174, 76], [196, 92], [192, 99], [172, 85], [150, 81], [128, 85], [108, 99]];
const NECK: Pt[] = [[130, 172], [170, 172], [176, 236], [124, 236]];
const ROBE: Pt[] = [[20, 300], [40, 254], [84, 228], [124, 224], [150, 252], [176, 224], [216, 228], [260, 254], [280, 300]];
const DRAPE: Pt[] = [[150, 252], [176, 224], [216, 228], [244, 246], [190, 300], [150, 300]];
const EAR_L = ellipse(103, 132, 7, 13, 8), EAR_R = ellipse(197, 132, 7, 13, 8);

const REGIONS: {poly: Pt[]; color: string}[] = [
  {poly: DIADEM, color: C.gold},
  {poly: FRINGE, color: '#2b1a10'},
  {poly: FACE, color: '#c98f68'},
  {poly: EAR_L, color: '#b97d58'},
  {poly: EAR_R, color: '#b97d58'},
  {poly: BUN, color: '#40281a'},
  {poly: NECK, color: '#b07450'},
  {poly: DRAPE, color: '#8c3a24'},
  {poly: ROBE, color: '#e6d6b4'},
  {poly: HAIR_BACK, color: '#3d2617'},
];
const regionOf = (p: Pt) => REGIONS.find((r) => inPoly(p, r.poly));

const r = rand(42);
const pts: Pt[] = [];
for (const reg of REGIONS) reg.poly.forEach((p) => pts.push([p[0], p[1]]));
for (let i = 0; i < 230; i++) pts.push([r() * 300, r() * 300]);
for (let i = 0; i < 70; i++) pts.push([150 + (r() - 0.5) * 90, 128 + (r() - 0.5) * 120]); // denser face
[0, 300].forEach((y) => [0, 75, 150, 225, 300].forEach((x) => pts.push([x, y])));
[0, 300].forEach((x) => [75, 150, 225].forEach((y) => pts.push([x, y])));

const del = Delaunay.from(pts);
const tris: {i: number[]; color: string; skin: boolean}[] = [];
for (let t = 0; t < del.triangles.length; t += 3) {
  const i = [del.triangles[t], del.triangles[t + 1], del.triangles[t + 2]];
  const cx = (pts[i[0]][0] + pts[i[1]][0] + pts[i[2]][0]) / 3;
  const cy = (pts[i[0]][1] + pts[i[1]][1] + pts[i[2]][1]) / 3;
  const reg = regionOf([cx, cy]);
  if (!reg) continue;
  // flat shading: light from upper-left + per-facet variation
  const light = 1.12 - ((cx - 60) / 300) * 0.35 - ((cy - 40) / 300) * 0.18 + (r() - 0.5) * 0.14;
  const hex = reg.color.slice(1);
  const ch = [0, 2, 4].map((o) => Math.max(0, Math.min(255, Math.round(parseInt(hex.slice(o, o + 2), 16) * light))));
  tris.push({i, color: `rgb(${ch.join(',')})`, skin: reg.color === '#c98f68'});
}
// jaw weight per vertex
const JAW: Pt = [150, 186];
const jawW = pts.map(([x, y]) => (y > 158 ? Math.max(0, 1 - Math.hypot(x - JAW[0], (y - JAW[1]) * 1.4) / 46) : 0));

const BLINKS = [40, 160, 330, 470, 610, 760, 900, 1050, 1190, 1330, 1480];

export const Speaker: React.FC<{size?: number}> = ({size = 300}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const a = (k: number) => (amp as number[])[Math.max(0, Math.min(amp.length - 1, k))] ?? 0;
  const open = Math.max(0, (a(f) * 0.6 + a(f - 1) * 0.25 + a(f + 1) * 0.15) - 0.12) / 0.88; // 0..1
  const talking = [-6, -3, 0, 3, 6].some((d) => a(f + d) > 0.2);
  const jaw = open * 9;
  const blink = BLINKS.some((b) => f >= b && f < b + 5) ? 0.1 : 1;
  const tilt = Math.sin(f / 37) * 1.6 + (talking ? Math.sin(f / 9) * 0.8 : 0);
  const nod = talking ? Math.sin(f / 7) * 1.2 * open : 0;
  const enter = 1; void spring; void fps;
  const ring = interpolate(talking ? 1 : 0, [0, 1], [0.35, 1]);
  const P = (k: number) => `${pts[k][0].toFixed(1)},${(pts[k][1] + jawW[k] * jaw).toFixed(1)}`;
  return (
    <div style={{width: size, height: size, transform: `scale(${enter})`}}>
      <svg width={size} height={size} viewBox="-20 -20 340 340">
        <defs>
          <clipPath id="medal"><circle cx={150} cy={150} r={150} /></clipPath>
          <radialGradient id="medalBg" cx="40%" cy="35%" r="75%">
            <stop offset="0%" stopColor="#3a2c1a" />
            <stop offset="100%" stopColor="#120d08" />
          </radialGradient>
        </defs>
        <circle cx={150} cy={150} r={166} fill="none" stroke={C.gold} strokeWidth={6} opacity={ring} />
        <circle cx={150} cy={150} r={158} fill={C.goldDeep} />
        <circle cx={150} cy={150} r={150} fill="url(#medalBg)" />
        <g clipPath="url(#medal)">
          <g transform={`translate(0 ${18 + nod}) rotate(${tilt} 150 230)`}>
            {tris.map((t, k) => (
              <polygon key={k} points={t.i.map(P).join(' ')} fill={t.color} stroke={t.color} strokeWidth={0.6} strokeLinejoin="round" />
            ))}
            {/* brows */}
            <polygon points="118,110 140,105 141,110 120,114" fill="#2b1a10" />
            <polygon points="182,110 160,105 159,110 180,114" fill="#2b1a10" />
            {/* eyes (low-poly almonds) with blink */}
            {[130, 170].map((x) => (
              <g key={x} transform={`translate(${x} 125) scale(1 ${blink})`}>
                <polygon points="-12,0 -5,-6 6,-6 12,0 5,4 -5,4" fill="#efe4d0" />
                <polygon points="-4,-5 4,-5 5,1 0,4 -5,1" fill="#3b2414" />
                <polygon points="-1,-3 2,-3 1,0" fill="#fff" opacity={0.8} />
                <polygon points="-13,0 -5,-7 6,-7 13,0 6,-5 -5,-5" fill="#1d120a" />
              </g>
            ))}
            {/* nose facets */}
            <polygon points="150,128 156,150 150,154" fill="#b0754f" />
            <polygon points="150,128 144,150 150,154" fill="#d39d77" />
            <polygon points="143,151 150,156 157,151 150,153" fill="#9a6343" />
            {/* mouth */}
            <g transform={`translate(150 ${170 + jaw * 0.35})`}>
              <polygon points={`-13,0 -5,-3 0,-2 5,-3 13,0 6,${1 + open * 8} -6,${1 + open * 8}`} fill="#4a1a14" />
              <polygon points="-13,0 -5,-4.5 0,-3 5,-4.5 13,0 5,-1.5 -5,-1.5" fill="#a5473c" />
              <polygon points={`-13,0 -6,${2 + open * 9} 6,${2 + open * 9} 13,0 6,${4 + open * 10} -6,${4 + open * 10}`} fill="#b65548" />
              {open > 0.25 && <polygon points={`-8,${0.5} 8,${0.5} 6,${1 + open * 3} -6,${1 + open * 3}`} fill="#f1ebe0" opacity={0.9} />}
            </g>
            {/* earrings */}
            <polygon points="101,146 105,146 103,156" fill={C.gold} />
            <polygon points="195,146 199,146 197,156" fill={C.gold} />
          </g>
        </g>
      </svg>
    </div>
  );
};

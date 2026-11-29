// Painted, animated environments (1080 x 1590 card coords). All motion is frame-driven.
import React from 'react';
import {interpolate, useCurrentFrame, Easing} from 'remotion';
import {C, rand} from '../theme';
import {Facade, Flame} from './art';

const W = 1080, H = 1590;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const Svg: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', left: 0, top: 0, ...style}}>{children}</svg>
);

// ---------- shared bits ----------
const Particles: React.FC<{f: number; n: number; seed: number; x0: number; x1: number; y0: number; y1: number; color: string; up?: number; size?: [number, number]; sway?: number; op?: number}> = ({f, n, seed, x0, x1, y0, y1, color, up = 1.4, size = [2, 5], sway = 14, op = 0.9}) => {
  const r = rand(seed);
  return (
    <g>
      {Array.from({length: n}, (_, i) => {
        const bx = x0 + r() * (x1 - x0), sp = (0.4 + r()) * up, ph = r() * 1000, s = size[0] + r() * (size[1] - size[0]);
        const span = y1 - y0;
        const y = y1 - ((((f * sp + ph) % span) + span) % span);
        const x = bx + Math.sin((f + ph) / 23) * sway;
        const life = (y1 - y) / span;
        const tw = 0.6 + 0.4 * Math.sin(f / 3 + ph);
        return <circle key={i} cx={x} cy={y} r={s} fill={color} opacity={op * tw * Math.sin(Math.PI * Math.min(1, Math.max(0, life)))} />;
      })}
    </g>
  );
};

const Smoke: React.FC<{f: number; x: number; base: number; seed: number; w?: number; color?: string; op?: number}> = ({f, x, base, seed, w = 1, color = '#2a1d18', op = 0.75}) => {
  const r = rand(seed);
  return (
    <g filter="url(#blur18)">
      {Array.from({length: 9}, (_, i) => {
        const ph = r() * 200;
        const t = ((f * 0.9 + ph + i * 40) % 360) / 360;
        return <circle key={i} cx={x + Math.sin(t * 5 + seed) * 40 * w + t * 160 * w} cy={base - t * 900} r={(40 + t * 170) * w} fill={color} opacity={op * (1 - t) * Math.min(1, t * 6)} />;
      })}
    </g>
  );
};

const Defs: React.FC = () => (
  <defs>
    <filter id="blur18" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="18" /></filter>
    <filter id="blur6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" /></filter>
    <filter id="blur40" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40" /></filter>
  </defs>
);

const skyline = (seed: number, y: number, minH: number, maxH: number) => {
  const r = rand(seed);
  let x = -20, d = `M -20 ${H} L -20 ${y}`;
  while (x < W + 20) {
    const w = 40 + r() * 90, h = minH + r() * (maxH - minH), kind = r();
    if (kind < 0.18) { // dome
      d += ` L ${x} ${y - h} A ${w / 2} ${w / 2.2} 0 0 1 ${x + w} ${y - h}`;
    } else if (kind < 0.28) { // obelisk
      d += ` L ${x + w * 0.4} ${y - h} L ${x + w * 0.45} ${y - h - 90} L ${x + w * 0.5} ${y - h} L ${x + w} ${y - h}`;
    } else if (kind < 0.45) { // pediment
      d += ` L ${x} ${y - h} L ${x + w / 2} ${y - h - 30} L ${x + w} ${y - h}`;
    } else d += ` L ${x} ${y - h} L ${x + w} ${y - h}`;
    d += ` L ${x + w} ${y}`;
    x += w;
  }
  return d + ` L ${W + 20} ${H} Z`;
};

const Ship: React.FC<{x: number; y: number; s?: number; sail?: string; hull?: string; burning?: number; f: number}> = ({x, y, s = 1, sail = '#d8c39a', hull = '#2a1a10', burning = 0, f}) => (
  <g transform={`translate(${x} ${y + Math.sin(f / 14 + x) * 3}) scale(${s}) rotate(${Math.sin(f / 18 + x) * 1.5})`}>
    <path d="M -110 0 Q -95 32 -60 38 L 70 38 Q 108 30 120 -6 L 90 4 L -96 4 Z" fill={hull} />
    <rect x={-4} y={-170} width={7} height={176} fill={hull} />
    <path d="M -70 -150 Q 0 -165 70 -150 Q 64 -80 70 -30 Q 0 -42 -70 -30 Q -64 -90 -70 -150 Z" fill={sail} opacity={burning > 0 ? 1 - burning * 0.6 : 1} />
    {burning > 0 && (
      <g transform="translate(-60 -190)"><Flame size={120 * burning} t={f + x} seed={x} /></g>
    )}
  </g>
);

// ============ A. The harbor burning at night ============
export const BurningCity: React.FC<{desat?: number}> = ({desat = 0}) => {
  const f = useCurrentFrame();
  const glow = 0.5 + Math.sin(f / 5) * 0.06 + Math.sin(f / 2.3) * 0.04;
  const r = rand(11);
  const stars = Array.from({length: 50}, () => [r() * W, r() * 520, r() * 1.6 + 0.6]);
  return (
    <Svg style={{filter: desat ? `grayscale(${desat}) brightness(${1 - desat * 0.35})` : undefined}}>
      <Defs />
      <linearGradient id="nsky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#07060c" /><stop offset="0.45" stopColor="#1f0f12" /><stop offset="0.62" stopColor="#6e2610" /><stop offset="0.66" stopColor="#3a160c" />
      </linearGradient>
      <rect width={W} height={H} fill="url(#nsky)" />
      {stars.map(([x, y, s], i) => <circle key={i} cx={x} cy={y} r={s} fill="#f3e7cc" opacity={0.25 + 0.25 * Math.sin(f / 7 + i)} />)}
      <circle cx={540} cy={980} r={640} fill={C.fire} opacity={glow * 0.55} filter="url(#blur40)" />
      {[150, 380, 620, 860].map((x, i) => <Smoke key={i} f={f} x={x} base={980} seed={i + 3} w={1.1} />)}
      <path d={skyline(5, 1000, 60, 220)} fill="#140b09" />
      {/* the library, lit by the fire */}
      <g transform="translate(250 690)"><Facade w={580} color="#d79a5a" stroke="#2b140a" /></g>
      <rect x={250} y={690} width={580} height={460} fill="url(#fireLight)" opacity={0.5} />
      <linearGradient id="fireLight" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stopColor={C.fireHot} /><stop offset="1" stopColor={C.fireHot} stopOpacity="0" /></linearGradient>
      {[300, 420, 560, 700, 780].map((x, i) => <g key={i} transform={`translate(${x - 70} ${900 - (i % 2) * 40})`}><Flame size={150 + (i % 3) * 40} t={f + i * 9} seed={i} /></g>)}
      {/* quay + sea */}
      <rect x={0} y={1140} width={W} height={26} fill="#0d0806" />
      <linearGradient id="nsea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a160c" /><stop offset="1" stopColor="#070405" /></linearGradient>
      <rect x={0} y={1166} width={W} height={H - 1166} fill="url(#nsea)" />
      {Array.from({length: 26}, (_, i) => {
        const y = 1180 + i * 16 + (i * i) % 7;
        const w = 120 + ((i * 53 + Math.floor(f / 3) * 17) % 200);
        return <rect key={i} x={540 - w / 2 + Math.sin(f / 6 + i) * 60} y={y} width={w} height={3 + i * 0.15} fill={C.fireHot} opacity={0.5 - i * 0.016} />;
      })}
      <Ship x={190} y={1250} s={0.9} f={f} burning={1} hull="#0d0806" sail="#5a2e1a" />
      <Ship x={880} y={1300} s={1.05} f={f} burning={0.8} hull="#0d0806" sail="#5a2e1a" />
      <Particles f={f} n={80} seed={9} x0={80} x1={1000} y0={200} y1={1150} color={C.fireHot} up={3.2} size={[1.5, 4.5]} sway={22} />
    </Svg>
  );
};

// ============ B. The great hall (decay 0 = golden age, 1 = abandoned) ============
const VPX = 540;
const wallX = 330, wallTop = 520, wallBot = 1030;
const leftPt = (d: number, v: number) => {
  const x = wallX * (1 - Math.pow(1 - d, 1.6));
  const yTop = (wallTop * x) / wallX, yBot = H - ((H - wallBot) * x) / wallX;
  return [x, yBot - v * (yBot - yTop), (yBot - yTop)] as const;
};
export const Hall: React.FC<{decay?: number; fill?: number; scholars?: boolean}> = ({decay = 0, fill = 1, scholars = true}) => {
  const f = useCurrentFrame();
  const light = 1 - decay * 0.75;
  const r = rand(21);
  const missing = Array.from({length: 400}, () => r());
  const niches: React.ReactNode[] = [];
  let idx = 0;
  for (const side of [-1, 1]) {
    for (let row = 0; row < 7; row++) {
      for (let k = 0; k < 9; k++) {
        const d0 = 0.12 + (k / 9) * 0.88 + 0.01, d1 = 0.12 + ((k + 1) / 9) * 0.88 - 0.01, v0 = 0.08 + row * 0.12, v1 = v0 + 0.09;
        const pts = [leftPt(d0, v0), leftPt(d1, v0), leftPt(d1, v1), leftPt(d0, v1)].map(([x, y]) => [side < 0 ? x : W - x, y]);
        const on = idx / 126 < fill && missing[idx] > decay * 0.85;
        const [cx, cy, hh] = leftPt((d0 + d1) / 2, (v0 + v1) / 2);
        const sx = side < 0 ? cx : W - cx;
        niches.push(
          <g key={`${side}-${row}-${k}`}>
            <polygon points={pts.map((p) => p.join(',')).join(' ')} fill="#1b130c" />
            {on && [-0.25, 0, 0.25].map((o, j) => <circle key={j} cx={sx + o * (hh * 0.09) * side} cy={cy + (j - 1) * hh * 0.022} r={hh * 0.016} fill={C.parch} stroke="#5a4428" strokeWidth={1} />)}
          </g>,
        );
        idx++;
      }
    }
  }
  const cols = [0.55, 0.82];
  return (
    <Svg>
      <Defs />
      <rect width={W} height={H} fill="#1c140d" />
      {/* ceiling + floor */}
      <polygon points={`0,0 ${W},0 ${W - wallX},${wallTop} ${wallX},${wallTop}`} fill="#241a11" />
      {Array.from({length: 7}, (_, i) => <line key={i} x1={(i / 6) * W} y1={0} x2={wallX + (i / 6) * (W - 2 * wallX)} y2={wallTop} stroke="#3a2a1a" strokeWidth={3} />)}
      <polygon points={`0,${H} ${W},${H} ${W - wallX},${wallBot} ${wallX},${wallBot}`} fill="#4a3624" />
      {Array.from({length: 11}, (_, i) => <line key={i} x1={(i / 10) * W * 1.6 - W * 0.3} y1={H} x2={wallX + (i / 10) * (W - 2 * wallX)} y2={wallBot} stroke="#3a2a1a" strokeWidth={2} />)}
      {Array.from({length: 8}, (_, i) => { const t = Math.pow(i / 8, 1.8); const y = wallBot + t * (H - wallBot); return <line key={i} x1={0} y1={y} x2={W} y2={y} stroke="#3a2a1a" strokeWidth={2} />; })}
      {/* side walls */}
      <polygon points={`0,0 ${wallX},${wallTop} ${wallX},${wallBot} 0,${H}`} fill="#33251a" />
      <polygon points={`${W},0 ${W - wallX},${wallTop} ${W - wallX},${wallBot} ${W},${H}`} fill="#2c2016" />
      {niches}
      {/* far wall + window */}
      <rect x={wallX} y={wallTop} width={W - 2 * wallX} height={wallBot - wallTop} fill="#5c4630" />
      <path d={`M ${VPX - 85} 920 L ${VPX - 85} 680 A 85 85 0 0 1 ${VPX + 85} 680 L ${VPX + 85} 920 Z`} fill="#f6dca4" opacity={0.35 + light * 0.65} />
      <circle cx={VPX} cy={760} r={260} fill="#f6dca4" opacity={0.25 * light} filter="url(#blur40)" />
      {/* god rays */}
      <g opacity={(0.22 + Math.sin(f / 20) * 0.03) * light} filter="url(#blur6)">
        <polygon points={`${VPX - 80},700 ${VPX + 80},700 ${VPX + 420},${H} ${VPX - 160},${H}`} fill="#f6dca4" />
        <polygon points={`${VPX - 40},700 ${VPX + 20},700 ${VPX - 120},${H} ${VPX - 420},${H}`} fill="#f6dca4" opacity={0.6} />
      </g>
      {/* columns */}
      {cols.map((d, i) => [-1, 1].map((side) => {
        const [x, , hh] = leftPt(d, 0);
        const cx = side < 0 ? x + hh * 0.06 : W - x - hh * 0.06;
        const cw = hh * 0.085;
        const yTop = (wallTop * x) / wallX, yBot = H - ((H - wallBot) * x) / wallX;
        const broken = decay > 0.5 && i === 0 && side > 0;
        const top = broken ? yTop + (yBot - yTop) * 0.55 : yTop;
        return (
          <g key={`${i}${side}`}>
            <rect x={cx - cw / 2} y={top} width={cw} height={yBot - top} fill={side < 0 ? '#c9ae7e' : '#a88e60'} />
            <rect x={cx - cw / 2} y={top} width={cw * 0.3} height={yBot - top} fill="#fff" opacity={0.12 * light} />
            {broken && <polygon points={`${cx - cw / 2},${top} ${cx},${top - 30} ${cx + cw / 2},${top + 10}`} fill="#a88e60" />}
            {!broken && <rect x={cx - cw * 0.7} y={top} width={cw * 1.4} height={hh * 0.025} fill="#d8c39a" />}
          </g>
        );
      }))}
      {/* oil lamps */}
      {decay < 0.5 && cols.map((d, i) => [-1, 1].map((side) => {
        const [x, y, hh] = leftPt(d, 0.45);
        const lx = side < 0 ? x + hh * 0.14 : W - x - hh * 0.14;
        return <circle key={`${i}${side}`} cx={lx} cy={y} r={hh * 0.05 * (1 + Math.sin(f / 3 + i) * 0.1)} fill={C.fireHot} opacity={0.5 * (1 - decay * 2)} filter="url(#blur6)" />;
      }))}
      {/* scholars */}
      {scholars && decay < 0.3 && [0, 1, 2].map((i) => {
        const t = ((f * 0.6 + i * 140) % 420) / 420;
        const depth = [0.55, 0.75, 0.4][i];
        const sc = 0.35 + depth * 0.8;
        const x = i % 2 ? 260 + t * 560 : 820 - t * 560;
        const y = wallBot + (H - wallBot) * (depth * 0.55);
        return (
          <g key={i} transform={`translate(${x} ${y}) scale(${(i % 2 ? 1 : -1) * sc} ${sc})`} opacity={1 - decay * 3}>
            <path d="M -32 0 L -22 -150 Q 0 -170 22 -150 L 34 0 Z" fill="#2a1c12" />
            <circle cx={0} cy={-175} r={20} fill="#2a1c12" />
            <rect x={14} y={-120} width={36} height={12} rx={6} fill={C.parch} transform={`rotate(${Math.sin(f / 9 + i) * 6})`} />
          </g>
        );
      })}
      <Particles f={f} n={70} seed={33} x0={300} x1={900} y0={600} y1={1500} color="#f6dca4" up={0.5} size={[1.2, 3]} sway={30} op={0.7 * (0.3 + light * 0.7)} />
      {/* decay: cobwebs + darkness */}
      {decay > 0 && (
        <g opacity={decay}>
          {[[0, 0, 1], [W, 0, -1]].map(([x, y, s], i) => (
            <g key={i} stroke="#cfc4b0" strokeWidth={1.5} fill="none" opacity={0.35}>
              {[60, 120, 180, 240].map((rr) => <path key={rr} d={`M ${x} ${y + rr} Q ${x + (s as number) * rr * 0.5} ${y + rr * 0.5} ${x + (s as number) * rr} ${y}`} />)}
              {[0.2, 0.5, 0.8].map((a) => <line key={a} x1={x} y1={y} x2={x + (s as number) * 260 * Math.cos(a)} y2={y + 260 * Math.sin(a)} />)}
            </g>
          ))}
          <rect width={W} height={H} fill="#000" opacity={decay * 0.5} />
        </g>
      )}
    </Svg>
  );
};

// ============ C. The Serapeum falls, 391 AD (night) ============
export const SerapeumNight: React.FC = () => {
  const f = useCurrentFrame();
  const shake = f > 18 && f < 44 ? Math.sin(f * 2.7) * 6 : 0;
  const r = rand(31);
  const stars = Array.from({length: 70}, () => [r() * W, r() * 700, r() * 1.6 + 0.5]);
  const order = [2, 0, 4, 1, 3];
  const fall = (i: number) => interpolate(f, [18 + order[i] * 5, 34 + order[i] * 5], [0, 1], {...clamp, easing: Easing.in(Easing.quad)});
  const dust = interpolate(f, [24, 70], [0, 1], clamp);
  return (
    <Svg>
      <Defs />
      <linearGradient id="msky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#05060d" /><stop offset="0.7" stopColor="#1c1b2c" /><stop offset="1" stopColor="#2a2030" /></linearGradient>
      <rect width={W} height={H} fill="url(#msky)" />
      {stars.map(([x, y, s], i) => <circle key={i} cx={x} cy={y} r={s} fill="#e8e4f4" opacity={0.3 + 0.3 * Math.sin(f / 9 + i)} />)}
      <circle cx={820} cy={330} r={150} fill="#dfe0f0" opacity={0.18} filter="url(#blur40)" />
      <circle cx={820} cy={330} r={70} fill="#e9e6f2" />
      <circle cx={845} cy={315} r={62} fill="#d6d2e4" opacity={0.5} />
      <g transform={`translate(${shake} 0)`}>
        <path d={`M 0 1200 Q 300 1010 540 1000 Q 790 1010 1080 1180 L 1080 ${H} L 0 ${H} Z`} fill="#141019" />
        <g transform="translate(220 590)"><Facade w={640} cols={5} color="#b9b3c6" stroke="#1a1622" fallen={fall} /></g>
      </g>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <circle key={i} cx={260 + i * 110 + dust * (i - 2.5) * 60} cy={1010 - dust * 160 - (i % 2) * 40} r={60 + dust * 140} fill="#5a5266" opacity={(1 - dust) * 0.55 * Math.min(1, dust * 5)} filter="url(#blur18)" />
      ))}
      {/* torch-bearing crowd */}
      {Array.from({length: 34}, (_, i) => {
        const x = 40 + ((i * 197) % 1000), y = 1180 + ((i * 89) % 260);
        const fl = 0.7 + 0.3 * Math.sin(f / 2.5 + i * 1.7);
        return (
          <g key={i}>
            <circle cx={x} cy={y - 40} r={22 * fl} fill={C.fireHot} opacity={0.35} filter="url(#blur6)" />
            <circle cx={x} cy={y - 40} r={5 * fl} fill="#ffd27a" />
            <path d={`M ${x - 14} ${y + 40} L ${x - 8} ${y - 10} Q ${x} ${y - 22} ${x + 8} ${y - 10} L ${x + 14} ${y + 40} Z`} fill="#0b0910" />
            <circle cx={x} cy={y - 24} r={8} fill="#0b0910" />
          </g>
        );
      })}
      <Particles f={f} n={40} seed={7} x0={40} x1={1040} y0={900} y1={1450} color={C.fireHot} up={2} size={[1, 3]} />
    </Svg>
  );
};

// ============ D. Golden-hour harbor with the Pharos ============
export const HarborGolden: React.FC = () => {
  const f = useCurrentFrame();
  const beamA = (f * 2.2) % 360;
  const bx = Math.cos((beamA * Math.PI) / 180);
  return (
    <Svg>
      <Defs />
      <linearGradient id="gsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#2e2340" /><stop offset="0.35" stopColor="#8a4a3c" /><stop offset="0.58" stopColor="#e39a52" /><stop offset="0.62" stopColor="#f6cf86" /></linearGradient>
      <rect width={W} height={H} fill="url(#gsky)" />
      <circle cx={430} cy={930} r={260} fill="#ffd890" opacity={0.45} filter="url(#blur40)" />
      <circle cx={430} cy={930} r={85} fill="#fff1c8" />
      {[0, 1, 2].map((i) => <path key={i} d={`M ${-100 + ((f * (0.4 + i * 0.2) + i * 400) % 1400)} ${300 + i * 120} q 120 -30 260 0 q -130 20 -260 0`} fill="#f3c28a" opacity={0.35} />)}
      {/* city */}
      <path d={skyline(14, 985, 50, 200)} fill="#6a3f2a" opacity={0.9} />
      <g transform="translate(60 760)"><Facade w={300} color="#e2b77a" stroke="#4a2a16" /></g>
      {/* Pharos */}
      <g transform="translate(820 0)">
        <path d="M -150 990 Q 0 950 150 990 Z" fill="#4a2c1c" />
        <rect x={-80} y={560} width={160} height={420} fill="#e9c993" />
        <rect x={-80} y={560} width={50} height={420} fill="#fff" opacity={0.15} />
        <polygon points="-60,560 60,560 48,370 -48,370" fill="#dcb880" />
        <rect x={-34} y={260} width={68} height={110} fill="#d2ad74" />
        <rect x={-46} y={250} width={92} height={14} fill="#b48c58" />
        <polygon points={`0,300 ${1200 * bx},${240 - 60} ${1200 * bx},${360 + 60}`} fill="#fff2c0" opacity={0.18 * Math.abs(bx)} />
        <circle cx={0} cy={300} r={60} fill="#ffcf6a" opacity={0.6} filter="url(#blur18)" />
        <g transform="translate(-40 200)"><Flame size={80} t={f} /></g>
        {[620, 700, 780, 860, 940].map((y) => <rect key={y} x={-10} y={y} width={20} height={34} fill="#3a2414" opacity={0.6} />)}
      </g>
      {/* sea */}
      <linearGradient id="gsea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#b8683a" /><stop offset="1" stopColor="#24140e" /></linearGradient>
      <rect x={0} y={985} width={W} height={H - 985} fill="url(#gsea)" />
      {Array.from({length: 30}, (_, i) => {
        const y = 995 + i * 18;
        const w = 60 + ((i * 37 + Math.floor(f / 4) * 23) % 140) + i * 4;
        return <rect key={i} x={430 - w / 2 + Math.sin(f / 8 + i) * 30} y={y} width={w} height={3} fill="#fff1c8" opacity={0.7 - i * 0.022} />;
      })}
      <Ship x={((f * 1.1) % 1500) - 200} y={1120} s={0.9} f={f} hull="#2e1a10" sail="#efd9a8" />
      <Ship x={980 - ((f * 0.7) % 1400)} y={1300} s={1.3} f={f} hull="#24140c" sail="#e7cfa0" />
      {Array.from({length: 7}, (_, i) => {
        const x = ((f * (2 + (i % 3)) + i * 170) % 1300) - 100, y = 420 + i * 45 + Math.sin(f / 10 + i) * 20;
        const wg = Math.sin(f / 4 + i) * 10;
        return <path key={i} d={`M ${x - 18} ${y - wg} Q ${x - 8} ${y - 6} ${x} ${y} Q ${x + 8} ${y - 6} ${x + 18} ${y - wg}`} stroke="#2a1a14" strokeWidth={3} fill="none" />;
      })}
    </Svg>
  );
};

// ============ E. Hero's workshop (background; the device is drawn on top) ============
export const Workshop: React.FC = () => {
  const f = useCurrentFrame();
  const fl = 1 + Math.sin(f / 3) * 0.08 + Math.sin(f / 1.7) * 0.05;
  return (
    <Svg>
      <Defs />
      <rect width={W} height={H} fill="#3a2a1b" />
      {Array.from({length: 22}, (_, row) => Array.from({length: 7}, (_, c) => (
        <rect key={`${row}-${c}`} x={c * 170 - (row % 2) * 85} y={row * 62} width={166} height={58} fill={(row * 7 + c * 3) % 5 ? '#45331f' : '#4e3a24'} stroke="#2a1d12" strokeWidth={4} />
      )))}
      {/* window with the Pharos at dusk */}
      <g>
        <path d="M 90 760 L 90 470 A 130 130 0 0 1 350 470 L 350 760 Z" fill="#c9774a" />
        <linearGradient id="wsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3b2a4a" /><stop offset="1" stopColor="#e2955a" /></linearGradient>
        <path d="M 100 750 L 100 470 A 120 120 0 0 1 340 470 L 340 750 Z" fill="url(#wsky)" />
        <rect x={100} y={690} width={240} height={60} fill="#6a3c28" />
        <rect x={250} y={560} width={26} height={130} fill="#2e1a12" />
        <circle cx={263} cy={556} r={14 * fl} fill="#ffcf6a" />
        <rect x={214} y={350} width={10} height={400} fill="#2a1d12" />
        <rect x={100} y={600} width={240} height={10} fill="#2a1d12" />
      </g>
      {/* shelves with scrolls & amphorae */}
      {[520, 700].map((y) => (
        <g key={y}>
          <rect x={700} y={y} width={360} height={18} fill="#2a1b10" />
          {[0, 1, 2, 3].map((i) => <ellipse key={i} cx={740 + i * 50} cy={y - 18} rx={20} ry={18} fill={C.parch} stroke="#5a4428" strokeWidth={2} />)}
          <path d={`M 960 ${y} Q 930 ${y - 50} 950 ${y - 110} L 990 ${y - 110} Q 1010 ${y - 50} 980 ${y} Z`} fill="#9a4a2a" />
        </g>
      ))}
      <circle cx={540} cy={1000} r={600} fill="#ffb25a" opacity={0.22 * fl} filter="url(#blur40)" />
      {/* table */}
      <polygon points={`-40,1150 1120,1150 1080,1260 0,1260`} fill="#5c3a20" />
      <rect x={0} y={1260} width={W} height={40} fill="#3a2414" />
      <rect x={0} y={1300} width={W} height={H - 1300} fill="#1e140c" />
      {/* oil lamp */}
      <g transform="translate(160 1150)">
        <ellipse cx={0} cy={-14} rx={60} ry={22} fill="#7a4a24" />
        <circle cx={46} cy={-40} r={40 * fl} fill={C.fireHot} opacity={0.45} filter="url(#blur18)" />
        <g transform={`translate(18 -112) scale(${fl})`}><Flame size={60} t={f} /></g>
      </g>
      {/* tools & scroll on the table */}
      <rect x={760} y={1110} width={220} height={40} rx={18} fill={C.parch} stroke="#5a4428" strokeWidth={3} transform="rotate(-6 870 1130)" />
      <rect x={860} y={1170} width={150} height={10} fill="#8a8a8a" transform="rotate(14 935 1175)" />
    </Svg>
  );
};

// ============ F. Alexandria that never fell ============
export const FutureCity: React.FC = () => {
  const f = useCurrentFrame();
  const r = rand(19);
  const towers = Array.from({length: 11}, (_, i) => ({x: 10 + i * 98, h: 240 + r() * 520, d: r() * 24, dome: r() > 0.55}));
  const train = ((f * 6) % 1700) - 400;
  return (
    <Svg>
      <Defs />
      <linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#140f24" /><stop offset="0.5" stopColor="#4a2a4a" /><stop offset="0.75" stopColor="#c46a3c" /></linearGradient>
      <rect width={W} height={H} fill="url(#fsky)" />
      <circle cx={540} cy={1060} r={420} fill="#f0a24a" opacity={0.35} filter="url(#blur40)" />
      {/* airship */}
      <g transform={`translate(${((f * 1.5) % 1500) - 250} ${360 + Math.sin(f / 30) * 10})`}>
        <ellipse cx={0} cy={0} rx={170} ry={52} fill="#c9a46a" stroke="#4a2e18" strokeWidth={4} />
        {[-100, -50, 0, 50, 100].map((x) => <line key={x} x1={x} y1={-48} x2={x} y2={48} stroke="#4a2e18" strokeWidth={2} opacity={0.5} />)}
        <rect x={-40} y={58} width={80} height={24} fill="#4a2e18" />
        <polygon points="160,0 210,-40 210,40" fill="#b08a52" />
      </g>
      {/* towers */}
      {towers.map((t, i) => {
        const g = interpolate(f, [t.d, t.d + 30], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
        const h = t.h * g, base = 1120;
        return (
          <g key={i}>
            <rect x={t.x} y={base - h} width={84} height={h} fill={i % 3 ? '#2c2232' : '#3a2c38'} stroke="#c48a4a" strokeWidth={2} />
            {Array.from({length: Math.floor(h / 46)}).map((_, j) => (
              <rect key={j} x={t.x + 12} y={base - h + 18 + j * 46} width={60} height={12} fill="#ffc96a" opacity={(i * 7 + j * 3) % 4 ? 0.7 : 0.12} />
            ))}
            {[0, 1, 2].map((c) => <rect key={c} x={t.x + 8 + c * 26} y={base - 70} width={14} height={70} fill="#e2c48a" opacity={g} />)}
            {t.dome ? <path d={`M ${t.x} ${base - h} A 42 40 0 0 1 ${t.x + 84} ${base - h}`} fill="#d4a45a" opacity={g} /> : <polygon points={`${t.x - 6},${base - h} ${t.x + 42},${base - h - 34} ${t.x + 90},${base - h}`} fill="#d4a45a" opacity={g} />}
          </g>
        );
      })}
      {/* aqueduct railway */}
      <rect x={0} y={1120} width={W} height={34} fill="#5a3a2a" />
      {Array.from({length: 12}, (_, i) => <path key={i} d={`M ${i * 96} 1154 L ${i * 96} 1300 L ${i * 96 + 18} 1300 A 30 40 0 0 1 ${i * 96 + 78} 1300 L ${i * 96 + 96} 1300 L ${i * 96 + 96} 1154 Z`} fill="#4a2e22" />)}
      <g transform={`translate(${train} 1078)`}>
        {[0, 1, 2].map((c) => <rect key={c} x={-c * 130} y={0} width={120} height={42} rx={6} fill={c ? '#6a4a30' : '#2a1a12'} stroke="#c48a4a" strokeWidth={2} />)}
        <rect x={80} y={-26} width={18} height={28} fill="#2a1a12" />
        {[0, 1, 2, 3].map((p) => { const t = ((f + p * 8) % 32) / 32; return <circle key={p} cx={90 - t * 160} cy={-40 - t * 70} r={12 + t * 30} fill="#e8dccb" opacity={(1 - t) * 0.6} />; })}
      </g>
      {/* water + reflections */}
      <rect x={0} y={1300} width={W} height={H - 1300} fill="#1a1220" />
      {Array.from({length: 16}, (_, i) => <rect key={i} x={((i * 151 + f * 2) % 1180) - 100} y={1320 + i * 16} width={90 + (i % 4) * 30} height={3} fill="#ffc96a" opacity={0.4 - i * 0.02} />)}
    </Svg>
  );
};

import React from 'react';
import {C} from '../theme';

// Classical library facade — pediment + columns, ink on parchment
export const Facade: React.FC<{w?: number; cols?: number; fallen?: (i: number) => number; color?: string; stroke?: string}> = ({w = 760, cols = 6, fallen = () => 0, color = C.parch, stroke = C.ink}) => {
  const h = w * 0.78;
  const colW = w / (cols * 2 + 1);
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{overflow: 'visible'}}>
      <polygon points={`${w * 0.02},${h * 0.26} ${w / 2},${h * 0.02} ${w * 0.98},${h * 0.26}`} fill={color} stroke={stroke} strokeWidth={6} />
      <polygon points={`${w * 0.2},${h * 0.22} ${w / 2},${h * 0.08} ${w * 0.8},${h * 0.22}`} fill="none" stroke={stroke} strokeWidth={3} />
      <rect x={w * 0.02} y={h * 0.26} width={w * 0.96} height={h * 0.07} fill={color} stroke={stroke} strokeWidth={6} />
      {Array.from({length: cols}).map((_, i) => {
        const x = colW * (1 + i * 2);
        const fa = fallen(i);
        return (
          <g key={i} transform={`translate(${x + colW / 2} ${h * 0.9}) rotate(${fa * (i % 2 ? 78 : -82)}) translate(${-colW / 2} ${-h * 0.57})`} opacity={1 - fa * 0.35}>
            <rect x={-colW * 0.12} y={0} width={colW * 1.24} height={h * 0.04} fill={color} stroke={stroke} strokeWidth={4} />
            <rect x={0} y={h * 0.04} width={colW} height={h * 0.49} fill={color} stroke={stroke} strokeWidth={4} />
            {[0.25, 0.5, 0.75].map((k) => (
              <line key={k} x1={colW * k} y1={h * 0.06} x2={colW * k} y2={h * 0.51} stroke={stroke} strokeWidth={2} opacity={0.55} />
            ))}
          </g>
        );
      })}
      <rect x={0} y={h * 0.9} width={w} height={h * 0.05} fill={color} stroke={stroke} strokeWidth={6} />
      <rect x={-w * 0.03} y={h * 0.95} width={w * 1.06} height={h * 0.05} fill={color} stroke={stroke} strokeWidth={6} />
    </svg>
  );
};

export const Scroll: React.FC<{w?: number; color?: string; burnt?: number}> = ({w = 120, color = C.parch, burnt = 0}) => {
  const h = w * 0.36;
  return (
    <svg width={w} height={h} viewBox="0 0 100 36" style={{overflow: 'visible'}}>
      <rect x={6} y={6} width={88} height={24} rx={3} fill={color} stroke={C.ink} strokeWidth={2.2} />
      <ellipse cx={6} cy={18} rx={5} ry={12} fill={C.parchLight} stroke={C.ink} strokeWidth={2.2} />
      <ellipse cx={6} cy={18} rx={1.6} ry={4} fill={C.ink} />
      <line x1={14} y1={12} x2={88} y2={12} stroke={C.ink} strokeWidth={1} opacity={0.4} />
      <line x1={14} y1={24} x2={88} y2={24} stroke={C.ink} strokeWidth={1} opacity={0.4} />
      <rect x={94 - 88 * burnt} y={5} width={88 * burnt + 1} height={26} fill="#1a120a" opacity={burnt > 0 ? 0.92 : 0} />
      <polygon points="40,4 46,1 50,4" fill={C.blood} />
    </svg>
  );
};

export const Flame: React.FC<{size?: number; t: number; seed?: number}> = ({size = 200, t, seed = 0}) => {
  const a = Math.sin(t * 0.55 + seed) * 0.12;
  const b = Math.cos(t * 0.7 + seed * 2) * 0.1;
  return (
    <svg width={size} height={size * 1.3} viewBox="-60 -110 120 156" style={{overflow: 'visible'}}>
      <path d="M0 -100 C 30 -55 52 -25 42 8 C 34 36 -34 36 -42 8 C -50 -16 -22 -36 -12 -66 C -6 -44 8 -46 0 -100Z" fill={C.blood} transform={`skewX(${a * 40}) scale(1 ${1 + b})`} />
      <path d="M2 -78 C 24 -44 36 -20 30 6 C 24 26 -24 26 -30 6 C -36 -12 -14 -28 -6 -50 C 0 -34 10 -36 2 -78Z" fill={C.fire} transform={`skewX(${-a * 30}) scale(1 ${1 - b})`} />
      <path d="M0 -40 C 14 -20 20 -6 16 8 C 12 20 -12 20 -16 8 C -18 -4 -8 -12 0 -40Z" fill={C.fireHot} transform={`skewX(${a * 20})`} />
    </svg>
  );
};

export const Coin: React.FC<{size?: number}> = ({size = 90}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    <circle cx={50} cy={50} r={46} fill={C.gold} stroke={C.goldDeep} strokeWidth={6} />
    <circle cx={50} cy={50} r={34} fill="none" stroke={C.goldDeep} strokeWidth={3} strokeDasharray="4 4" />
    <path d="M38 64 C 36 48 42 34 56 32 C 66 32 70 40 66 48 C 62 56 52 54 50 62 Z" fill={C.goldDeep} />
  </svg>
);

export const Swords: React.FC<{size?: number}> = ({size = 120}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    {[-1, 1].map((s) => (
      <g key={s} transform={`translate(50 50) rotate(${s * 42}) translate(-50 -50)`}>
        <polygon points="47,6 53,6 54,66 46,66" fill={C.cream} stroke={C.ink} strokeWidth={2} />
        <rect x={36} y={66} width={28} height={6} fill={C.gold} stroke={C.ink} strokeWidth={2} />
        <rect x={46.5} y={72} width={7} height={16} fill={C.ink} />
        <circle cx={50} cy={92} r={5} fill={C.gold} stroke={C.ink} strokeWidth={2} />
      </g>
    ))}
  </svg>
);

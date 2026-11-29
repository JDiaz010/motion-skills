import React from 'react';
import {interpolate, useCurrentFrame, Easing} from 'remotion';
import {C, STAGE, stutter, cinzel, garamond} from '../theme';
import {landPath, P, PLACES} from './geo';

export type Cam = {f: number; lng: number; lat: number; z: number};

const ease = Easing.bezier(0.45, 0, 0.2, 1);
const camAt = (keys: Cam[], f: number) => {
  if (f <= keys[0].f) return keys[0];
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i], b = keys[i + 1];
    if (f <= b.f) {
      const t = ease((f - a.f) / (b.f - a.f));
      // interpolate zoom in log space so it feels constant-speed
      const z = Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * t);
      return {f, lng: a.lng + (b.lng - a.lng) * t, lat: a.lat + (b.lat - a.lat) * t, z};
    }
  }
  return keys[keys.length - 1];
};

export type MapCtx = {f: number; s: number; z: number};

export const MapStage: React.FC<{
  cam: Cam[];
  children?: (ctx: MapCtx) => React.ReactNode;
  dimLand?: number;
}> = ({cam, children, dimLand = 0}) => {
  const f = useCurrentFrame();
  const c = camAt(cam, f);
  const [tx, ty] = P(c.lng, c.lat);
  const tr = `translate(${STAGE.w / 2 - tx * c.z} ${STAGE.h / 2 - ty * c.z}) scale(${c.z})`;
  const ctx = {f, s: stutter(f), z: c.z};
  return (
    <svg width={STAGE.w} height={STAGE.h} viewBox={`0 0 ${STAGE.w} ${STAGE.h}`} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
          <line x1="0" y1="0" x2="0" y2="10" stroke={C.seaLine} strokeWidth="1.2" />
        </pattern>
        <filter id="landShadow" x="-10%" y="-10%" width="120%" height="120%">
          <feDropShadow dx="0" dy="0" stdDeviation="6" floodColor="#000" floodOpacity="0.6" />
        </filter>
        <linearGradient id="topShade" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0b0805" stopOpacity="0.8" />
          <stop offset="1" stopColor="#0b0805" stopOpacity="0" />
        </linearGradient>
      </defs>
      <rect width={STAGE.w} height={STAGE.h} fill={C.sea} />
      <rect width={STAGE.w} height={STAGE.h} fill="url(#hatch)" opacity={0.5} />
      <g transform={tr}>
        {/* coastline echo lines — old-chart look */}
        <path d={landPath} fill="none" stroke={C.landDark} strokeOpacity={0.18} strokeWidth={14 / c.z} />
        <path d={landPath} fill="none" stroke={C.landDark} strokeOpacity={0.25} strokeWidth={6 / c.z} />
        <path d={landPath} fill={C.land} stroke={C.landEdge} strokeWidth={1.6 / c.z} />
        {dimLand > 0 && <path d={landPath} fill="#000" opacity={dimLand} />}
        {children?.(ctx)}
      </g>
      <rect width={STAGE.w} height={190} fill="url(#topShade)" />
    </svg>
  );
};

// ---------- overlay primitives (inside camera group; sizes divided by zoom) ----------
const pop = (s: number, start: number, dur = 8) =>
  interpolate(s, [start, start + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.back(2))});
const fade = (s: number, start: number, dur = 8) =>
  interpolate(s, [start, start + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

export const Pin: React.FC<{ctx: MapCtx; at: string | [number, number]; start: number; label?: string; color?: string; big?: boolean; side?: 'r' | 'l' | 't' | 'b'}> = ({ctx, at, start, label, color = C.blood, big, side = 'r'}) => {
  const ll = typeof at === 'string' ? PLACES[at] : at;
  const [x, y] = P(...ll);
  const p = pop(ctx.s, start);
  if (p <= 0) return null;
  const k = 1 / ctx.z;
  const r = (big ? 13 : 9) * k;
  const pulse = ((ctx.s - start) % 30) / 30;
  const fs = (big ? 40 : 30) * k;
  const lp = fade(ctx.s, start + 4);
  const off = 20 * k;
  const pos = side === 'r' ? {x: x + off, y: y + fs * 0.35, a: 'start'} : side === 'l' ? {x: x - off, y: y + fs * 0.35, a: 'end'} : side === 't' ? {x, y: y - off - 6 * k, a: 'middle'} : {x, y: y + off + fs * 0.8, a: 'middle'};
  return (
    <g>
      {big && <circle cx={x} cy={y} r={r * (1 + pulse * 2.4)} fill="none" stroke={color} strokeWidth={3 * k} opacity={1 - pulse} />}
      <circle cx={x} cy={y - 30 * k * (1 - p)} r={r * p} fill={color} stroke={C.cream} strokeWidth={3 * k} />
      {label && (
        <text x={pos.x} y={pos.y} textAnchor={pos.a as any} fontFamily={cinzel} fontWeight={900} fontSize={fs} fill={C.ink} opacity={lp}
          stroke={C.parchLight} strokeWidth={6 * k} paintOrder="stroke" letterSpacing={1.5 * k}>
          {label}
        </text>
      )}
    </g>
  );
};

export const Route: React.FC<{ctx: MapCtx; d: string; start: number; dur?: number; color?: string; width?: number; dashed?: boolean}> = ({ctx, d, start, dur = 18, color = C.gold, width = 5, dashed}) => {
  const t = interpolate(ctx.s, [start, start + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  if (t <= 0) return null;
  const k = 1 / ctx.z;
  return (
    <g>
      <path d={d} fill="none" stroke="#000" strokeOpacity={0.35} strokeWidth={(width + 4) * k} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t} strokeLinecap="round" />
      <path d={d} fill="none" stroke={color} strokeWidth={width * k} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t} strokeLinecap="round" />
      {dashed && <path d={d} fill="none" stroke={C.bg} strokeWidth={width * 0.5 * k} strokeDasharray={`${8 * k} ${10 * k}`} opacity={t} />}
    </g>
  );
};

export const Region: React.FC<{ctx: MapCtx; d: string; start: number; color?: string; opacity?: number}> = ({ctx, d, start, color = C.blood, opacity = 0.42}) => {
  const t = fade(ctx.s, start, 12);
  if (t <= 0) return null;
  const k = 1 / ctx.z;
  return (
    <g>
      <clipPath id={`clip-${start}`}><path d={landPath} /></clipPath>
      <path d={d} fill={color} opacity={opacity * t} clipPath={`url(#clip-${start})`} />
      <path d={d} fill="none" stroke={color} strokeWidth={3 * k} strokeDasharray={`${12 * k} ${8 * k}`} opacity={t * 0.9} clipPath={`url(#clip-${start})`} />
    </g>
  );
};

export const MapText: React.FC<{ctx: MapCtx; at: [number, number]; start: number; text: string; size?: number; color?: string; italic?: boolean; spacing?: number}> = ({ctx, at, start, text, size = 34, color = C.landEdge, italic, spacing = 8}) => {
  const t = fade(ctx.s, start, 10);
  if (t <= 0) return null;
  const k = 1 / ctx.z;
  const [x, y] = P(...at);
  return (
    <text x={x} y={y} textAnchor="middle" fontFamily={italic ? garamond : cinzel} fontStyle={italic ? 'italic' : 'normal'} fontWeight={700} fontSize={size * k} fill={color} opacity={t} letterSpacing={spacing * k}>
      {text}
    </text>
  );
};

export const FireMark: React.FC<{ctx: MapCtx; at: [number, number]; start: number; scale?: number}> = ({ctx, at, start, scale = 1}) => {
  const t = pop(ctx.s, start, 6);
  if (t <= 0) return null;
  const k = (scale * t) / ctx.z;
  const [x, y] = P(...at);
  const fl = Math.sin(ctx.s * 0.9) * 0.12;
  return (
    <g transform={`translate(${x} ${y}) scale(${k})`}>
      <circle r={70} fill={C.fire} opacity={0.25} />
      <path d={`M0 -60 C 22 -30 34 -10 26 12 C 20 30 -20 30 -26 12 C -32 -6 -14 -20 -8 -40 C -4 -26 4 -26 0 -60Z`} fill={C.fire} transform={`scale(${1 + fl} ${1 - fl})`} />
      <path d={`M0 -26 C 12 -10 16 2 10 14 C 4 22 -8 22 -12 12 C -14 2 -6 -6 0 -26Z`} fill={C.fireHot} transform={`scale(${1 - fl} ${1 + fl})`} />
    </g>
  );
};

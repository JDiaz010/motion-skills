// Scenes 2–3 as one continuous shot: Moon II close-up → pull back to Earth & both orbits → rise to a
// top-down tidal diagram. All times below are GLOBAL seconds (scene starts at START).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {C, mont, easeOut, easeIO} from '../theme';
import {CameraRig, Moon, Stars, Earth} from '../three/parts';
import {OrbitRing, TideShell} from '../three/orbit';
import {EARTH_R, M1, M2, orbitPos, SUN_DIR} from '../three/cosmos';
import {track, ramp, toScreen, clamp} from '../lib/util';

export const ORBITS_START = 5.0;  // copy of the original Orbits with mobile-readable labels (x1.35)
const S = (g: number) => Math.round((g - ORBITS_START) * 30); // global seconds → local frame

const a1At = (g: number) => 2.85 + 0.02 * (g - 5);
const a2At = (g: number) => {
  if (g < 14.41) return -0.5 + 0.12 * (g - 5);
  const from = a1At(14.41) - 2.3, to = a1At(18.17);
  if (g < 18.17) return from + (to - from) * easeIO(Math.min(1, (g - 14.41) / (18.17 - 14.41)));
  return a1At(g); // aligned
};

const camAt = (f: number) => {
  const m2 = orbitPos(M2.orbit, a2At(5), M2.incl);
  const pos = track([
    [0, [m2[0] + 0.35, m2[1] + 0.25, m2[2] + 1.15]],
    [S(5.45), [m2[0] + 0.6, m2[1] + 0.4, m2[2] + 1.7]],
    [S(6.9), [3.6, 2.4, 8.6]],
    [S(8.6), [0.6, 3.4, 13.8]],
    [S(9.84), [1.4, 3.6, 13.2]],
    [S(11.4), [0, 28.5, 1.6]],
    [S(20.9), [0, 26.8, 1.6]],
  ], f);
  const look = track([
    [0, m2], [S(5.45), m2], [S(6.9), [0.6, 0.3, -0.4]], [S(8.6), [0, 0.35, 0]], [S(9.84), [0, 0.35, 0]], [S(11.4), [0, 0, 1.6]], [S(20.9), [0, 0, 1.6]],
  ], f);
  const up = track([[S(9.84), [0, 1, 0]], [S(11.4), [0, 0.02, -1]]], f);
  return {pos, look, up};
};

const World: React.FC<{f: number}> = ({f}) => {
  const g = ORBITS_START + f / 30;
  const {pos, look, up} = camAt(f);
  const a1 = a1At(g), a2 = a2At(g);
  const p1 = orbitPos(M1.orbit, a1, M1.incl), p2 = orbitPos(M2.orbit, a2, M2.incl);
  const m2Vis = g < 10.2 ? 1 : g < 14.41 ? ramp(g, 10.0, 10.6, 1, 0) : ramp(g, 14.41, 15.0, 0, 1);
  const ring2 = g < 10.2 ? ramp(g, 6.4, 8.4) : g < 14.41 ? ramp(g, 10.0, 10.6, 1, 0) : ramp(g, 14.41, 15.6);
  const tide = ramp(g, 10.4, 12.0);
  const amp2 = ramp(g, 14.7, 16.2) * 0.17;
  const n1 = [Math.cos(a1), 0, -Math.sin(a1)], n2 = [Math.cos(a2), 0, -Math.sin(a2)];
  return (
    <>
      <CameraRig pos={pos} look={look} up={up} fov={40} />
      <ambientLight intensity={0.16} color="#5470a8" />
      <directionalLight position={SUN_DIR as any} intensity={3.0} color="#fff4e2" />
      <Stars count={2200} radius={900} opacity={0.9} />
      <Earth radius={EARTH_R} spin={g * 0.22} atmosphere={1 - tide * 0.6} cloudOpacity={0.45 * (1 - ramp(g, 9.9, 11.0))} />
      {tide > 0.01 && <TideShell radius={EARTH_R * 1.05} opacity={0.62 * tide} color="#5fb3ff" moons={[{dir: n1, amp: 0.22 * tide}, {dir: n2, amp: amp2}]} />}
      <OrbitRing radius={M1.orbit} incl={M1.incl} progress={ramp(g, 6.0, 8.0)} start={a1} color={C.moon1} opacity={0.55} thick={0.022} />
      <OrbitRing radius={M2.orbit} incl={M2.incl} progress={ring2} start={a2} color={C.moon2} opacity={0.6} thick={0.02} />
      <Moon which={1} position={p1} radius={M1.r} glow={0.5} emissive={0.12} rotation={g * 0.05} />
      {m2Vis > 0.01 && <Moon which={2} position={p2} radius={M2.r * m2Vis} glow={0.5 * m2Vis} emissive={0.12} rotation={g * 0.08} />}
    </>
  );
};

const Label: React.FC<{x: number; y: number; text: string; o: number; color?: string; size?: number; align?: 'left' | 'center' | 'right'}> = ({x: x0, y, text, o, color = C.cream, size = 30, align = 'center'}) => {
  const half = (text.length * size * 0.78) / 2 + 20;
  const x = align === 'center' ? Math.min(910 - half, Math.max(60 + half, x0)) : x0;   // TikTok/Shorts safe area
  return (
  <div style={{position: 'absolute', left: x, top: y, transform: `translate(${align === 'center' ? '-50%' : align === 'right' ? '-100%' : '0'}, -50%) translateY(${(1 - o) * 10}px)`, opacity: o,
    fontFamily: mont, fontWeight: 600, fontSize: size, letterSpacing: 4, color, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,0,0,.9)'}}>{text}</div>
  );
};

// HTML diagram layer: labels, gravity arrows, alignment axis — all anchored to projected 3D positions
const Diagram: React.FC<{f: number}> = ({f}) => {
  const g = ORBITS_START + f / 30;
  if (g < 11.0) return null;
  const {pos, look, up} = camAt(f);
  const proj = (p: number[]) => toScreen(p, pos, look, 40);
  const a1 = a1At(g), a2 = a2At(g);
  const p1 = proj(orbitPos(M1.orbit, a1, M1.incl)), p2 = proj(orbitPos(M2.orbit, a2, M2.incl));
  const e = proj([0, 0, 0]);
  const pxPerUnit = Math.hypot(proj([1, 0, 0])[0] - e[0], proj([1, 0, 0])[1] - e[1]);
  const show = ramp(g, 11.3, 11.9, 0, 1, easeOut);
  const bulgeR = EARTH_R * 1.05 * (1 + 0.22 + (g > 18.17 ? 0.17 : 0)) * pxPerUnit;
  const dir1 = [p1[0] - e[0], p1[1] - e[1]], l1 = Math.hypot(dir1[0], dir1[1]); const u1 = [dir1[0] / l1, dir1[1] / l1];
  const dir2 = [p2[0] - e[0], p2[1] - e[1]], l2 = Math.hypot(dir2[0], dir2[1]); const u2 = [dir2[0] / l2, dir2[1] / l2];
  const arrow1 = ramp(g, 11.6, 12.6, 0, 1, easeOut), arrow2 = ramp(g, 15.0, 16.0, 0, 1, easeOut);
  const align = ramp(g, 18.1, 18.9, 0, 1, easeOut);
  const m2o = ramp(g, 14.5, 15.2, 0, 1, easeOut);
  const arrow = (u: number[], from: number, to: number, prog: number, color: string, key: string) => {
    const x1 = e[0] + u[0] * from, y1 = e[1] + u[1] * from, x2 = e[0] + u[0] * (from + (to - from) * prog), y2 = e[1] + u[1] * (from + (to - from) * prog);
    const ang = Math.atan2(y1 - y2, x1 - x2);
    return (
      <g key={key} opacity={prog > 0 ? 1 : 0}>
        <line x1={x2} y1={y2} x2={x1} y2={y1} stroke={color} strokeWidth={7} strokeLinecap="round" />
        <polygon points={`${x1},${y1} ${x1 + Math.cos(ang - 2.7) * -22},${y1 + Math.sin(ang - 2.7) * -22} ${x1 + Math.cos(ang + 2.7) * -22},${y1 + Math.sin(ang + 2.7) * -22}`} fill={color} opacity={prog} />
      </g>
    );
  };
  return (
    <AbsoluteFill style={{opacity: show}}>
      <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
        {/* faint range rings, like a plotting table */}
        {[1, 2, 3].map((k) => <circle key={k} cx={e[0]} cy={e[1]} r={pxPerUnit * (1.4 + k * 1.15)} fill="none" stroke={C.gold} strokeOpacity={0.08} strokeWidth={1.5} />)}
        {/* gravity arrows: moon pulls the near-side ocean */}
        {arrow(u1, l1 - pxPerUnit * (M1.r + 0.25), bulgeR + 18, arrow1, C.gold, 'a1')}
        {g > 14.6 && arrow(u2, l2 - pxPerUnit * (M2.r + 0.25), bulgeR + 18, arrow2, C.moon2, 'a2')}
        {/* alignment axis */}
        {align > 0 && <line x1={e[0] - u1[0] * 520 * align} y1={e[1] - u1[1] * 520 * align} x2={e[0] + u1[0] * 520 * align} y2={e[1] + u1[1] * 520 * align} stroke={C.gold} strokeWidth={2.5} strokeDasharray="14 10" opacity={0.8} />}
      </svg>
      <Label x={p1[0] + u1[0] * 70} y={p1[1] + u1[1] * 70 - 46} text="THE MOON" o={ramp(g, 11.5, 12.1, 0, 1, easeOut)} size={38} />
      {g > 14.4 && <Label x={p2[0] - u2[1] * 110} y={p2[1] + u2[0] * 110} text="MOON II" o={m2o} size={38} color={C.moon2} />}
      <Label x={e[0] + u1[0] * (bulgeR + 70)} y={e[1] + u1[1] * (bulgeR + 70) + 52} text="TIDAL BULGE" o={ramp(g, 12.4, 13.0, 0, 1, easeOut) * (1 - align)} size={32} color={C.gold} />
      <Label x={e[0] - u1[0] * (bulgeR + 70)} y={e[1] - u1[1] * (bulgeR + 70) + 10} text="TIDAL BULGE" o={ramp(g, 12.7, 13.3, 0, 1, easeOut) * (1 - align)} size={32} color={C.gold} />
      <Label x={540} y={e[1] + 300} text="FORCES ALIGN" o={align} size={57} color={C.gold} />
      <Label x={540} y={e[1] + 352} text="→ HIGHER TIDES" o={ramp(g, 19.5, 20.1, 0, 1, easeOut)} size={40} color={C.cream} />
      <div style={{position: 'absolute', left: 0, right: 0, top: e[1] + 270, textAlign: 'center', opacity: 1 - ramp(g, 17.4, 17.9)}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 28, letterSpacing: 6, color: C.gold, opacity: 0.95}}>ILLUSTRATIVE DIAGRAM · NOT TO SCALE</div>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 28, letterSpacing: 2, color: C.cream, opacity: ramp(g, 12.6, 13.4, 0, 0.85, easeOut), marginTop: 12}}>The Sun's gravity also raises tides</div>
      </div>
    </AbsoluteFill>
  );
};

export const OrbitsVela: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 42%, #0f2347 0%, #081429 45%, #03060e 100%)'}} />
      <ThreeCanvas width={1080} height={1920} gl={{antialias: true, alpha: true}}>
        <World f={f} />
      </ThreeCanvas>
      <Diagram f={f} />
    </AbsoluteFill>
  );
};

// Diagram labels anchored to 3D positions exported from Blender (Archive 002 label style).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, mont, easeOut} from '../theme';
import {PLATES, P3} from './plates';

const Label: React.FC<{p: P3; dx?: number; dy?: number; text: string; o: number; color?: string; size?: number}> = ({p, dx = 0, dy = 0, text, o, color = C.cream, size = 28}) => {
  if (!p || p[2] <= 0 || o < 0.01) return null;
  const half = (text.length * size * 0.78) / 2 + 40;
  const x = Math.min(1080 - 66 - half, Math.max(66 + half, p[0] + dx));
  const y = Math.min(1500, Math.max(300, p[1] + dy));
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) translateY(${(1 - o) * 10}px)`, opacity: o,
      fontFamily: mont, fontWeight: 600, fontSize: size, letterSpacing: 4, color, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,0,0,.9)'}}>{text}</div>
  );
};
const Note: React.FC<{o: number; color?: string}> = ({o, color = C.gold}) => (
  <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center', opacity: o, fontFamily: mont, fontWeight: 600,
    fontSize: 22, letterSpacing: 6, color, textShadow: '0 2px 10px rgba(0,0,0,.9)'}}>ILLUSTRATIVE DIAGRAM · NOT TO SCALE</div>
);

export const TideLabels: React.FC = () => {
  const f = useCurrentFrame();
  const P = PLATES.s03_gravity, d = P.frames[Math.min(P.frames.length - 1, f)];
  const t = P.t0 + f / 30;
  const o = (a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  const vis = Math.min(1, (d.diagram || 0) * 1.2);
  return (
    <AbsoluteFill>
      <Note o={o(12.2, 12.8) * vis} />
      <Label p={d.moon} dy={-60} text="THE MOON" o={o(12.25, 12.8) * vis} />
      <Label p={d.bulge1} dy={-56} text="TIDAL BULGE" o={o(12.9, 13.4) * vis} size={24} color={C.gold} />
      <Label p={d.bulge2} dy={56} text="TIDAL BULGE" o={o(13.15, 13.65) * vis} size={24} color={C.gold} />
    </AbsoluteFill>
  );
};

export const SpaceLabels: React.FC<{shot: 's10a_escape' | 's10b_collide'; lead?: number}> = ({shot, lead = 0}) => {
  const f = Math.max(0, useCurrentFrame() - lead);
  const P = PLATES[shot], d = P.frames[Math.min(P.frames.length - 1, f)];
  const t = P.t0 + f / 30;
  const o = (a: number, b: number, c = 98, e = 99) => interpolate(t, [a, b, c, e], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill>
      <Note o={o(P.t0 + 0.2, P.t0 + 0.7)} color={C.cream} />
      {shot === 's10a_escape' ? (
        <>
          <div style={{position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', opacity: o(36.2, 36.8, 37.9, 38.3), fontFamily: mont, fontWeight: 600, fontSize: 40, letterSpacing: 8, color: C.crimsonHot, textShadow: '0 2px 12px rgba(0,0,0,.9)'}}>UNSTABLE ORBITS</div>
          <Label p={d.moon2} dy={-56} text="MOON II · ESCAPING" o={o(38.3, 38.8)} size={26} color={C.crimsonHot} />
        </>
      ) : (
        <div style={{position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', opacity: o(40.6, 41.1), fontFamily: mont, fontWeight: 600, fontSize: 40, letterSpacing: 8, color: C.crimsonHot, textShadow: '0 2px 12px rgba(0,0,0,.9)'}}>OR A COLLISION</div>
      )}
    </AbsoluteFill>
  );
};

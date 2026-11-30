// Diagram labels anchored to 3D positions exported from Blender (Archive 002 label style).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, mont, easeOut} from '../theme';
import {PLATES, P3} from './plates';

// TikTok ∩ YouTube Shorts UI-safe area (1080×1920): top 210, bottom 440, left 60, right 170
export const SAFE = {top: 210, bottom: 1480, left: 60, right: 910};
const Label: React.FC<{p: P3; dx?: number; dy?: number; text: string; o: number; color?: string; size?: number; minY?: number}> = ({p, dx = 0, dy = 0, text, o, color = C.cream, size = 38, minY = SAFE.top + 40}) => {
  if (!p || p[2] <= 0 || o < 0.01) return null;
  const half = (text.length * size * 0.74) / 2 + 26;
  const x = Math.min(SAFE.right - half, Math.max(SAFE.left + half, p[0] + dx));
  const y = Math.min(SAFE.bottom - 40, Math.max(minY, p[1] + dy));
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) translateY(${(1 - o) * 10}px)`, opacity: o,
      fontFamily: mont, fontWeight: 600, fontSize: size, letterSpacing: 4, color, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,0,0,.9)',
      background: 'rgba(3,6,14,.62)', padding: '6px 18px', borderRadius: 10}}>{text}</div>
  );
};
const Note: React.FC<{o: number; color?: string; top?: number}> = ({o, color = C.gold, top = 440}) => (
  <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top, textAlign: 'center', opacity: o, fontFamily: mont, fontWeight: 600,
    fontSize: 27, letterSpacing: 5, color, textShadow: '0 2px 10px rgba(0,0,0,.95)'}}>ILLUSTRATIVE DIAGRAM · NOT TO SCALE</div>
);

export const TideLabels: React.FC = () => {
  const f = useCurrentFrame();
  const P = PLATES.s03_gravity, d = P.frames[Math.min(P.frames.length - 1, f)];
  const t = P.t0 + f / 30;
  const o = (a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  // fade out before the dissolve into the original tide diagram (which carries its own labels)
  const vis = Math.min(1, (d.diagram || 0) * 1.2) * interpolate(t, [13.55, 13.75], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill>
      <Note o={o(12.2, 12.8) * vis} top={1240} />
      <Label p={d.moon} dy={-70} text="THE MOON" o={o(12.25, 12.8) * vis} />
      <Label p={d.bulge1} dy={70} text="TIDAL BULGE" o={o(12.9, 13.4) * vis} size={34} color={C.gold} />
      <Label p={d.bulge2} dy={64} text="TIDAL BULGE" o={o(13.15, 13.65) * vis} size={34} color={C.gold} />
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
          <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: 520, textAlign: 'center', opacity: o(36.2, 36.8, 37.9, 38.3), fontFamily: mont, fontWeight: 600, fontSize: 52, letterSpacing: 8, color: C.crimsonHot, textShadow: '0 2px 12px rgba(0,0,0,.9)'}}>UNSTABLE ORBITS</div>
          {/* below the moon, held under the note (y ≥ 560), and faded as the moon leaves, so it never crosses the note */}
          <Label p={d.moon2} dy={70} minY={560} text="MOON II · ESCAPING" o={o(38.3, 38.8, 39.0, 39.2)} size={36} color={C.crimsonHot} />
        </>
      ) : (
        <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: 520, textAlign: 'center', opacity: o(40.6, 41.1), fontFamily: mont, fontWeight: 600, fontSize: 52, letterSpacing: 8, color: C.crimsonHot, textShadow: '0 2px 12px rgba(0,0,0,.9)'}}>OR A COLLISION</div>
      )}
    </AbsoluteFill>
  );
};

// s05: the flood made legible — today's high-tide mark on the seawall, then the water passes it.
export const FloodLabels: React.FC<{lead?: number}> = ({lead = 0}) => {
  const f = Math.max(0, useCurrentFrame() - lead);
  const P = PLATES.s05_flood, d = P.frames[Math.min(P.frames.length - 1, f)];
  const t = P.t0 + f / 30;
  const o = interpolate(t, [21.25, 21.75, 24.6, 25.0], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill>
      <Label p={d.tideline} dy={-80} text="TODAY'S HIGH TIDE" o={o} size={34} color={C.gold} />
      <Note o={o * 0.95} color={C.cream} />
    </AbsoluteFill>
  );
};

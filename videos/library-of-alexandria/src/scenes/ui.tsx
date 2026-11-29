import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {C, cinzel, garamond, STAGE, stutter, CONTENT_TOP} from '../theme';

export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const useSpring = (delay = 0, damping = 14, mass = 0.7) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({frame: f - delay, fps, config: {damping, mass}});
};

// Stage: fills the whole card. Graphic scenes draw in a 1080x1000 content box (between title & caption boxes);
// `full` scenes (maps, environments) draw edge to edge in card coords (1080x1590).
export const Stage: React.FC<{children: React.ReactNode; bg?: string; punch?: number; full?: boolean}> = ({children, bg = C.bg2, punch = 0, full}) => {
  const f = useCurrentFrame();
  const push = interpolate(f, [0, 120], [1, 1.04], clamp);
  const pz = punch ? interpolate(f, [punch, punch + 5], [1, 1.08], {...clamp, easing: Easing.out(Easing.cubic)}) : 1;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: STAGE.w, height: STAGE.h, overflow: 'hidden', background: bg}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${push * pz})`, transformOrigin: '50% 52%'}}>
        {full ? children : <div style={{position: 'absolute', left: 0, top: CONTENT_TOP, width: 1080, height: 1000}}>{children}</div>}
      </div>
    </div>
  );
};

export const Kicker: React.FC<{text: string; delay?: number; y?: number; size?: number; color?: string}> = ({text, delay = 0, y = 70, size = 54, color = C.cream}) => {
  const f = stutter(useCurrentFrame());
  const t = interpolate(f, [delay, delay + 8], [0, 1], clamp);
  return (
    <div style={{position: 'absolute', top: y, left: 60, right: 60, textAlign: 'center', fontFamily: cinzel, fontWeight: 900, fontSize: size, color, letterSpacing: 6, opacity: t,
      transform: `translateY(${(1 - t) * 18}px)`, textShadow: '0 4px 18px rgba(0,0,0,.8)', lineHeight: 1.1}}>
      {text}
    </div>
  );
};

export const Sub: React.FC<{text: string; delay?: number; y?: number; size?: number}> = ({text, delay = 0, y = 150, size = 40}) => {
  const f = stutter(useCurrentFrame());
  const t = interpolate(f, [delay, delay + 8], [0, 1], clamp);
  return (
    <div style={{position: 'absolute', top: y, left: 60, right: 60, textAlign: 'center', fontFamily: garamond, fontStyle: 'italic', fontSize: size, color: C.parch, opacity: t, textShadow: '0 3px 12px rgba(0,0,0,.9)'}}>
      {text}
    </div>
  );
};

// parchment cartouche with a date / number
export const Badge: React.FC<{text: string; delay?: number; x?: number; y?: number; size?: number; rot?: number}> = ({text, delay = 0, x = 540, y = 860, size = 76, rot = -3}) => {
  const p = useSpring(delay, 11, 0.6);
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${p})`, padding: '14px 40px 10px',
      background: C.parchLight, color: C.ink, fontFamily: cinzel, fontWeight: 900, fontSize: size, letterSpacing: 4, border: `5px double ${C.ink}`,
      boxShadow: '0 14px 40px rgba(0,0,0,.6)', whiteSpace: 'nowrap', opacity: p > 0.01 ? 1 : 0}}>
      {text}
    </div>
  );
};

export const Stamp: React.FC<{text: string; delay?: number; size?: number; y?: number; color?: string}> = ({text, delay = 0, size = 190, y = 500, color = C.blood}) => {
  const f = useCurrentFrame();
  const t = interpolate(f, [delay, delay + 5], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  const sc = interpolate(t, [0, 1], [2.6, 1]);
  const shake = f > delay + 5 && f < delay + 11 ? Math.sin(f * 3.1) * 8 : 0;
  return (
    <div style={{position: 'absolute', left: 540 + shake, top: y, transform: `translate(-50%,-50%) rotate(-9deg) scale(${sc})`, opacity: t,
      border: `14px solid ${color}`, color, padding: '0 40px', fontFamily: cinzel, fontWeight: 900, fontSize: size, letterSpacing: 10, borderRadius: 18,
      background: 'rgba(18,14,9,.35)', mixBlendMode: 'normal', lineHeight: 1.15}}>
      {text}
    </div>
  );
};

// global vignette now lives in Video.tsx
export const Vignette: React.FC = () => null;

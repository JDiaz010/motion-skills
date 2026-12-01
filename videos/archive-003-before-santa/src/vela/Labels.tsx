// Mobile-readable diagram labels anchored to Blender-exported screen points, clamped to the safe area.
import React from 'react';
import {interpolate} from 'remotion';
import {C, mont, easeOut} from '../theme';
import {P3} from './plates';

// TikTok ∩ YouTube Shorts UI-safe area (1080×1920): top 210, bottom 440, left 60, right 170
export const SAFE = {top: 210, bottom: 1480, left: 60, right: 910};

export const Label: React.FC<{p: P3; dx?: number; dy?: number; text: string; o: number; color?: string; size?: number}> = ({p, dx = 0, dy = 0, text, o, color = C.cream, size = 38}) => {
  if (!p || p[2] <= 0 || o < 0.01) return null;
  const half = (text.length * size * 0.74) / 2 + 26;
  const x = Math.min(SAFE.right - half, Math.max(SAFE.left + half, p[0] + dx));
  const y = Math.min(SAFE.bottom - 40, Math.max(SAFE.top + 40, p[1] + dy));
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) translateY(${(1 - o) * 10}px)`, opacity: o,
      fontFamily: mont, fontWeight: 600, fontSize: size, letterSpacing: 4, color, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,0,0,.9)',
      background: 'rgba(3,6,14,.62)', padding: '6px 18px', borderRadius: 10}}>{text}</div>
  );
};

export const Note: React.FC<{o: number; color?: string; top?: number; text?: string}> = ({o, color = C.gold, top = 440, text = 'ILLUSTRATIVE DIAGRAM · NOT TO SCALE'}) => (
  <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top, textAlign: 'center', opacity: o, fontFamily: mont, fontWeight: 600,
    fontSize: 27, letterSpacing: 5, color, textShadow: '0 2px 10px rgba(0,0,0,.95)'}}>{text}</div>
);

export const Headline: React.FC<{o: number; text: string; color?: string; top?: number}> = ({o, text, color = C.crimsonHot, top = 520}) => (
  <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top, textAlign: 'center', opacity: o, fontFamily: mont,
    fontWeight: 600, fontSize: 52, letterSpacing: 8, color, textShadow: '0 2px 12px rgba(0,0,0,.9)'}}>{text}</div>
);

// fade helper in narration seconds: in over [a,b], out over [c,e]
export const fade = (t: number, a: number, b: number, c = 998, e = 999) =>
  interpolate(t, [a, b, c, e], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});

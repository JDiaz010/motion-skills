// Channel chrome (grain, vignette, gold hairline frame, title) with VELA as the narrator medallion.
// The medallion appears only while VELA narrates off-screen; its mouth follows the lip-sync cues.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {C, mont, easeOut, FPS} from '../theme';
import mouth from '../data/vela_mouth.json';
import {EDIT} from './edit';
import {EPISODE} from '../episode';

const CUES = mouth as [number, number, string][];
const shapeAt = (f: number) => {
  const c = CUES.find(([a, b]) => f >= a && f < b);
  const s = c ? c[2] : 'X';
  return ({A: 'X', G: 'B', H: 'C'} as Record<string, string>)[s] || s;
};
const BLINKS = Array.from({length: 40}, (_, i) => 1.2 + i * 3.6 + ((i * 7) % 5) * 0.15);   // irregular, ~every 3.6 s

const Medallion: React.FC<{f: number; o: number}> = ({f, o}) => {
  const t = f / FPS;
  const blink = BLINKS.some((b) => t >= b && t < b + 0.12);
  const src = blink ? 'blink' : shapeAt(f);
  return (
    <div style={{position: 'absolute', left: 60, top: 214, width: 190, height: 190, opacity: o}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: '50%', overflow: 'hidden', border: `5px solid ${C.gold}`, boxShadow: '0 0 0 3px rgba(4,7,15,.9), 0 8px 26px rgba(0,0,0,.6)'}}>
        <Img src={staticFile(`vela_medallion/${src}.png`)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(1.3) contrast(1.05)'}} />
      </div>
    </div>
  );
};

export const ChromeVela: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  // medallion visible when VELA is not on screen (0.3 s fades)
  const off = EDIT.filter((c) => !c.vela);
  const mo = Math.max(0, ...off.map((c) => Math.min(
    interpolate(t, [c.t0, c.t0 + 0.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}),
    interpolate(t, [c.t1 - 0.3, c.t1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}))));
  const endFade = !EPISODE.signOffAt ? 1 : interpolate(t, [EPISODE.signOffAt + 0.2, EPISODE.signOffAt + 0.8], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  const titleX = interpolate(mo, [0, 1], [70, 272]);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <Img src={staticFile('grain.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', mixBlendMode: 'overlay', opacity: 0.85}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 46%, transparent 58%, rgba(0,0,0,.45) 100%)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 400, background: 'linear-gradient(180deg, rgba(2,5,12,.5) 0%, rgba(2,5,12,0) 100%)'}} />
      <div style={{position: 'absolute', inset: 22, borderRadius: 28, border: '1.5px solid rgba(227,169,71,.30)'}} />
      <Medallion f={f} o={mo * endFade} />
      <div style={{position: 'absolute', left: titleX, top: 262, opacity: endFade}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 26, letterSpacing: 7, color: C.gold}}>THE UNKNOWN ARCHIVE</div>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 21, letterSpacing: 5, color: C.cream, opacity: 0.75, marginTop: 8}}>ARCHIVE {EPISODE.number} · {EPISODE.title}</div>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 18, letterSpacing: 5, color: C.gold, opacity: 0.7, marginTop: 6}}>HOST · VELA</div>
      </div>
    </AbsoluteFill>
  );
};

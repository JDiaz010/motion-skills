// VELA × Archive 002 proof-of-concept: Blender plate (VELA + environment) + Archive 002 motion graphics.
import React from 'react';
import {AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {Captions} from './Captions';
import {C, mont, easeOut, easeIO} from './theme';
import labels from './data/labels.json';

export const POC_FRAMES = 352;
type P = [number, number, number];
const L = (labels as any).frames as {f: number; diagram: number; moon: P; moon2: P; earth: P; bulge1: P; bulge2: P}[];

const Label: React.FC<{p: P; dx?: number; dy?: number; text: string; o: number; color?: string; size?: number}> = ({p, dx = 0, dy = 0, text, o, color = C.cream, size = 30}) => {
  const onScreen = p[2] > 0 && p[0] > -40 && p[0] < 1120 && p[1] > -40 && p[1] < 1960;
  if (!onScreen || o < 0.01) return null;
  const half = (text.length * size * 0.78) / 2 + 40;
  const x = Math.min(1080 - half, Math.max(half, p[0] + dx));
  return (
    <div style={{position: 'absolute', left: x, top: p[1] + dy, transform: `translate(-50%, -50%) translateY(${(1 - o) * 10}px)`, opacity: o,
      fontFamily: mont, fontWeight: 600, fontSize: size, letterSpacing: 4, color, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,0,0,.9)'}}>{text}</div>
  );
};

const Leader: React.FC<{a: P; b: P; o: number; color: string}> = ({a, b, o, color}) =>
  o < 0.01 ? null : <line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={color} strokeWidth={2} strokeOpacity={0.7 * o} />;

const Diagram: React.FC<{f: number}> = ({f}) => {
  const d = L[Math.min(L.length - 1, f)];
  const t = f / 24;
  const o = (a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  const vis = Math.min(1, d.diagram * 1.2);
  const moonO = o(12.3, 12.9) * vis, bulgeO = o(12.9, 13.5) * vis, noteO = o(12.5, 13.1) * vis;
  const lbl = (p: P, dx: number, dy: number): P => [p[0] + dx, p[1] + dy, p[2]];
  return (
    <AbsoluteFill>
      <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
        <Leader a={lbl(d.moon, 0, -36)} b={lbl(d.moon, 0, -78)} o={moonO} color={C.cream} />
        <Leader a={lbl(d.bulge1, 0, 0)} b={lbl(d.bulge1, -30, 96)} o={bulgeO} color={C.gold} />
      </svg>
      <Label p={d.moon} dy={-104} text="THE MOON" o={moonO} size={30} />
      <Label p={d.bulge1} dx={-30} dy={122} text="TIDAL BULGE" o={bulgeO} size={26} color={C.gold} />
      <Label p={d.moon2} dy={-70} text="MOON II" o={moonO * 0.9} size={24} color={C.moon2} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center', opacity: noteO}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 22, letterSpacing: 6, color: C.gold, opacity: 0.9, textShadow: '0 2px 10px rgba(0,0,0,.9)'}}>ILLUSTRATIVE DIAGRAM · NOT TO SCALE</div>
      </div>
    </AbsoluteFill>
  );
};

const Chrome: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f / 24, [0.4, 1.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <Img src={staticFile('grain.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', mixBlendMode: 'overlay', opacity: 0.75}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 46%, transparent 58%, rgba(0,0,0,.45) 100%)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 420, background: 'linear-gradient(180deg, rgba(2,5,12,.55) 0%, rgba(2,5,12,.35) 55%, rgba(2,5,12,0) 100%)'}} />
      <div style={{position: 'absolute', inset: 22, borderRadius: 28, border: '1.5px solid rgba(227,169,71,.30)'}} />
      <div style={{position: 'absolute', left: 70, top: 168, opacity: o, display: 'flex', alignItems: 'center', gap: 22}}>
        <svg width={34} height={46} viewBox="0 0 34 46"><polygon points="17,2 32,23 17,44 2,23" fill="none" stroke={C.gold} strokeWidth={3} /><polygon points="17,15 23,23 17,31 11,23" fill="#4fe3d6" /></svg>
        <div>
          <div style={{fontFamily: mont, fontWeight: 600, fontSize: 26, letterSpacing: 7, color: C.gold}}>THE UNKNOWN ARCHIVE</div>
          <div style={{fontFamily: mont, fontWeight: 600, fontSize: 21, letterSpacing: 5, color: C.cream, opacity: 0.75, marginTop: 8}}>ARCHIVE 002 · THE SECOND MOON</div>
        </div>
      </div>
      <div style={{position: 'absolute', right: 64, top: 176, opacity: o * 0.8, fontFamily: mont, fontWeight: 600, fontSize: 18, letterSpacing: 5, color: C.cream}}>HOST · VELA</div>
    </AbsoluteFill>
  );
};

export const VelaPoc: React.FC = () => {
  const f = useCurrentFrame();
  const fadeIn = interpolate(f, [0, 10], [1, 0], {extrapolateRight: 'clamp', easing: easeIO});
  const fadeOut = interpolate(f, [POC_FRAMES - 12, POC_FRAMES - 1], [0, 1], {extrapolateLeft: 'clamp', easing: easeIO});
  return (
    <AbsoluteFill style={{background: C.night0}}>
      <Img src={staticFile(`frames/f_${String(f).padStart(4, '0')}.png`)} style={{width: '100%', height: '100%'}} />
      <Diagram f={f} />
      <Captions />
      <Chrome />
      <AbsoluteFill style={{background: '#000', opacity: Math.max(fadeIn, fadeOut)}} />
      <Audio src={staticFile('narration_poc.mp3')} />
    </AbsoluteFill>
  );
};

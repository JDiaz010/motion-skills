// Channel chrome: narrator medallion (top-left, safe zone), channel name, gold hairline frame, grain.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {Speaker} from './Speaker';
import {C, mont, easeOut} from './theme';

export const Chrome: React.FC<{narratorOut?: number}> = ({narratorOut = 999}) => {
  const f = useCurrentFrame();
  const o = interpolate(f / 30, [narratorOut, narratorOut + 0.6], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <Img src={staticFile('grain.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', mixBlendMode: 'overlay', opacity: 0.9}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 46%, transparent 58%, rgba(0,0,0,.45) 100%)'}} />
      <div style={{position: 'absolute', inset: 22, borderRadius: 28, border: '1.5px solid rgba(227,169,71,.30)'}} />
      <div style={{position: 'absolute', left: 36, top: 140, opacity: o}}>
        <Speaker size={200} />
      </div>
      <div style={{position: 'absolute', left: 252, top: 196, opacity: o}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 26, letterSpacing: 7, color: C.gold}}>THE UNKNOWN ARCHIVE</div>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 21, letterSpacing: 5, color: C.cream, opacity: 0.75, marginTop: 8}}>ARCHIVE 002 · THE SECOND MOON</div>
      </div>
    </AbsoluteFill>
  );
};

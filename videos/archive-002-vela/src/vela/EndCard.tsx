// Archive end card (youtube-intro-outro): title lockup breathes over the original coast pull-back.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, cinzel, mont, easeOut} from '../theme';

export const EndCard: React.FC = () => {
  const t = useCurrentFrame() / 30 + 52.4;
  const o = (a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
      <div style={{marginTop: -260, textAlign: 'center'}}>
        <svg width={70} height={96} viewBox="0 0 34 46" style={{opacity: o(53.0, 53.6), marginBottom: 26}}>
          <polygon points="17,2 32,23 17,44 2,23" fill="none" stroke={C.gold} strokeWidth={2.4} />
          <polygon points="17,15 23,23 17,31 11,23" fill="#4fe3d6" />
        </svg>
        <div style={{fontFamily: cinzel, fontWeight: 900, fontSize: 84, letterSpacing: 6, color: C.cream, lineHeight: 1.05, opacity: o(53.2, 54.0), textShadow: '0 6px 24px rgba(0,0,0,.8)'}}>THE UNKNOWN<br />ARCHIVE</div>
        <div style={{width: 360 * o(53.8, 54.6), height: 2, background: C.gold, margin: '34px auto 28px'}} />
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 30, letterSpacing: 9, color: C.gold, opacity: o(54.2, 54.9)}}>ARCHIVE 002 · THE SECOND MOON</div>
      </div>
    </AbsoluteFill>
  );
};

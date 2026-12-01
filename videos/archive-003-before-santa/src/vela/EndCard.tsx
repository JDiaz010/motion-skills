// Archive end card (youtube-intro-outro): title lockup breathes over the original coast pull-back.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, cinzel, mont, easeOut, FPS} from '../theme';
import {EPISODE} from '../episode';

export const EndCard: React.FC = () => {
  const S = EPISODE.signOffAt;
  const t = useCurrentFrame() / FPS + S;
  const o = (a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
      <div style={{marginTop: -260, textAlign: 'center'}}>
        <svg width={70} height={96} viewBox="0 0 34 46" style={{opacity: o(S + 0.6, S + 1.2), marginBottom: 26}}>
          <polygon points="17,2 32,23 17,44 2,23" fill="none" stroke={C.gold} strokeWidth={2.4} />
          <polygon points="17,15 23,23 17,31 11,23" fill="#4fe3d6" />
        </svg>
        <div style={{fontFamily: cinzel, fontWeight: 900, fontSize: 84, letterSpacing: 6, color: C.cream, lineHeight: 1.05, opacity: o(S + 0.8, S + 1.6), textShadow: '0 6px 24px rgba(0,0,0,.8)'}}>THE UNKNOWN<br />ARCHIVE</div>
        <div style={{width: 360 * o(S + 1.4, S + 2.2), height: 2, background: C.gold, margin: '34px auto 28px'}} />
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 30, letterSpacing: 9, color: C.gold, opacity: o(S + 1.8, S + 2.5)}}>ARCHIVE {EPISODE.number} · {EPISODE.title}</div>
      </div>
    </AbsoluteFill>
  );
};

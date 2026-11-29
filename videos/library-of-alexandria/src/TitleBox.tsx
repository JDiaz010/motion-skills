import React from 'react';
import {useCurrentFrame, useVideoConfig, spring} from 'remotion';
import {C, mont, TITLE_BOX} from './theme';

export type Title = [string, string];
const fit = (text: string, max: number, width = 930) => Math.min(max, Math.floor(width / (text.length * 0.8)));

export const TitleBox: React.FC<{titles: {from: number; t: Title}[]}> = ({titles}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  let i = 0;
  for (let k = 0; k < titles.length; k++) if (f >= titles[k].from) i = k;
  const cur = titles[i];
  // pop only when the text actually changes (frame 0 is already on screen: the hook must read instantly)
  const p = cur.from === 0 ? 1 : spring({frame: f - cur.from, fps, config: {damping: 13, mass: 0.6}});
  const [l1, l2] = cur.t;
  return (
    <div style={{position: 'absolute', left: 38, right: 38, top: TITLE_BOX.top, height: TITLE_BOX.h, borderRadius: 18, background: 'rgba(14,11,8,.86)',
      boxShadow: '0 10px 30px rgba(0,0,0,.45)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6, padding: '0 30px'}}>
      <div style={{opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 14}px)`, textAlign: 'center'}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: fit(l1, 56), color: C.cream, letterSpacing: 1.5, lineHeight: 1.15, whiteSpace: "nowrap"}}>{l1}</div>
        <div style={{fontFamily: mont, fontWeight: 900, fontSize: fit(l2, 92), color: C.gold, letterSpacing: 1, lineHeight: 1.1, whiteSpace: "nowrap", transform: `scale(${0.9 + 0.1 * p})`}}>{l2}</div>
      </div>
    </div>
  );
};

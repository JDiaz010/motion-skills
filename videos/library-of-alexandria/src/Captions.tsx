import React from 'react';
import {useCurrentFrame, useVideoConfig, spring, interpolate} from 'remotion';
import words from './data/words.json';
import {C, mont} from './theme';

type Wd = {t: number; e: number; w: string};
const W = words as Wd[];
// pages of ≤3 words; break after punctuation or a pause > 0.35s; keep "300 BC"-style pairs readable
const pages: Wd[][] = [];
let cur: Wd[] = [];
W.forEach((w, i) => {
  cur.push(w);
  const next = W[i + 1];
  const punct = /[.,?!]$/.test(w.w);
  const pause = next ? next.t - w.e > 0.35 : true;
  const chars = cur.map((c) => c.w).join(' ').length;
  if (!next || punct || pause || cur.length >= 3 || chars > 16) { pages.push(cur); cur = []; }
});

export const Captions: React.FC<{y: number}> = ({y}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const idx = pages.findIndex((p, i) => t >= p[0].t - 0.05 && t < (pages[i + 1]?.[0].t ?? p[p.length - 1].e + 0.8) - 0.05);
  if (idx < 0) return null;
  const page = pages[idx];
  return (
    <div style={{position: 'absolute', top: y, left: 60, right: 60, height: 210, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', gap: 0}}>
      {page.map((w, i) => {
        const start = w.t * fps;
        const shown = f >= start - 1;
        const p = spring({frame: f - start + 1, fps, config: {damping: 12, mass: 0.5}});
        const active = t >= w.t && t < Math.max(w.e, w.t + 0.15) && (i === page.length - 1 || t < page[i + 1].t);
        return (
          <span key={i} style={{display: 'inline-block', margin: '0 24px', fontFamily: mont, fontWeight: 900, fontSize: 92, lineHeight: 1.1,
            color: active ? C.gold : C.cream, WebkitTextStroke: '14px #0b0805', paintOrder: 'stroke fill', textShadow: '0 8px 18px rgba(0,0,0,.75)',
            transform: `scale(${shown ? interpolate(p, [0, 1], [0.6, active ? 1.04 : 1]) : 0.6})`, opacity: shown ? Math.min(1, p * 1.8) : 0}}>
            {w.w.toUpperCase()}
          </span>
        );
      })}
    </div>
  );
};

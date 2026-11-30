// Archive 002 caption system (copied unchanged except the word list): word-synced, keywords in antique gold.
import React from 'react';
import {useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import words from './data/words_poc.json';
import {C, mont, easeOut} from './theme';

type Wd = {t: number; e: number; w: string; k: number};
const Wds = words as Wd[];
const pages: Wd[][] = [];
let cur: Wd[] = [];
Wds.forEach((w, i) => {
  cur.push(w);
  const next = Wds[i + 1];
  const punct = /[.,?!]$/.test(w.w);
  const pause = next ? next.t - w.e > 0.3 : true;
  const chars = cur.map((c) => c.w).join(' ').length;
  if (!next || punct || pause || cur.length >= 4 || chars > 20) { pages.push(cur); cur = []; }
});

export const CAPTION_Y = 1190; // centre band (~62–70% down), clear of bottom 320px & right rail

export const Captions: React.FC<{hideAfter?: number}> = ({hideAfter = 999}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  if (t >= hideAfter) return null;
  const idx = pages.findIndex((p, i) => t >= p[0].t - 0.05 && t < Math.min(pages[i + 1]?.[0].t ?? 99, p[p.length - 1].e + 0.7) - 0.05);
  const page = idx >= 0 ? pages[idx] : null;
  return (
    <>
      <div style={{position: 'absolute', left: 0, right: 0, top: CAPTION_Y - 70, height: 300, background: 'linear-gradient(180deg, rgba(2,5,12,0) 0%, rgba(2,5,12,.5) 35%, rgba(2,5,12,.5) 65%, rgba(2,5,12,0) 100%)', pointerEvents: 'none'}} />
      {page && (
        <div style={{position: 'absolute', top: CAPTION_Y, left: 90, right: 130, height: 170, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center'}}>
          {page.map((w, i) => {
            const p = interpolate(t, [w.t - 0.04, w.t + 0.16], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
            const active = t >= w.t && t < Math.max(w.e, w.t + 0.15) && (i === page.length - 1 || t < page[i + 1].t);
            return (
              <span key={i} style={{display: 'inline-block', margin: '0 13px', fontFamily: mont, fontWeight: 900, fontSize: 70, lineHeight: 1.12, letterSpacing: 0.5,
                color: w.k ? C.gold : C.cream, WebkitTextStroke: '9px #050913', paintOrder: 'stroke fill', textShadow: '0 6px 16px rgba(0,0,0,.7)',
                opacity: p, transform: `translateY(${(1 - p) * 14}px) scale(${active ? 1.04 : 1})`}}>
                {w.w.toUpperCase()}
              </span>
            );
          })}
        </div>
      )}
    </>
  );
};

// SRT for YouTube / accessibility, from the same pages
export const toSrt = () => {
  const ts = (s: number) => { const ms = Math.round(s * 1000); const h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, sec = Math.floor(ms / 1000) % 60, r = ms % 1000; return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')},${String(r).padStart(3, '0')}`; };
  return pages.map((p, i) => `${i + 1}\n${ts(p[0].t)} --> ${ts(p[p.length - 1].e + 0.2)}\n${p.map((w) => w.w).join(' ')}\n`).join('\n');
};

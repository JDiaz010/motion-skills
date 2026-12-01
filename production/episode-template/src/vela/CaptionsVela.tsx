// Archive 002 caption system (same pages, type and gold keywords) with face-aware placement:
// each caption page picks the centre band unless VELA's face (from Blender plate data) or a
// labelled diagram would be covered, then it moves to the low or high band. Bands follow 9:16 title-safe.
import React from 'react';
import {useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import words from '../data/words.json';
import {C, mont, easeOut} from '../theme';
import {PLATES} from './plates';
import {PLATE_AT} from './plates';
import {EPISODE} from '../episode';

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

const BANDS = {high: 560, mid: 1190, low: 1310};   // every band inside the TikTok/Shorts safe area (block ends ≤ 1480)
const BLOCK = 170;
// diagrams that own the centre of frame: keep captions low there
const FORCE = EPISODE.captionForce;

const faceAt = (t: number) => {
  const p = PLATE_AT.find((x) => t >= x.t0 && t < x.t1);
  if (!p) return null;
  const pl = PLATES[p.shot];
  const fr = pl.frames[Math.max(0, Math.min(pl.frames.length - 1, Math.round((t - p.t0) * (pl.fps || 30))))];
  return fr && fr.face && fr.face[2] > 0 ? fr.face : null;
};

const bandFor = (page: Wd[]): number => {
  const t0 = page[0].t, t1 = page[page.length - 1].e;
  const forced = FORCE.find(([a, b]) => t0 >= a && t0 < b);
  if (forced) return BANDS[forced[2]];
  const ys: number[] = [];
  for (let t = t0; t <= t1; t += 0.1) { const fa = faceAt(t); if (fa) ys.push(fa[1]); }
  if (!ys.length) return BANDS.mid;
  const hit = (top: number) => ys.some((y) => y > top - 230 && y < top + BLOCK + 150);
  if (!hit(BANDS.mid)) return BANDS.mid;
  if (!hit(BANDS.low)) return BANDS.low;
  return BANDS.high;
};
const PAGE_Y = pages.map(bandFor);

export const CaptionsVela: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  if (EPISODE.signOffAt && t >= EPISODE.signOffAt + 0.15) return null;   // the end card carries the sign-off
  const idx = pages.findIndex((p, i) => t >= p[0].t - 0.05 && t < Math.min(pages[i + 1]?.[0].t ?? 99, p[p.length - 1].e + 0.7) - 0.05);
  if (idx < 0) return null;
  const page = pages[idx], top = PAGE_Y[idx];
  return (
    <>
      <div style={{position: 'absolute', left: 0, right: 0, top: top - 70, height: 300, background: 'linear-gradient(180deg, rgba(2,5,12,0) 0%, rgba(2,5,12,.45) 35%, rgba(2,5,12,.45) 65%, rgba(2,5,12,0) 100%)', pointerEvents: 'none'}} />
      <div style={{position: 'absolute', top, left: 80, right: 170, height: BLOCK, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center'}}>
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
    </>
  );
};

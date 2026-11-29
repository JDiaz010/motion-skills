import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

loadFont({family: 'Cinzel', url: staticFile('fonts/cinzel-900.woff2'), weight: '400 900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-900.woff2'), weight: '900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-600.woff2'), weight: '600'});
loadFont({family: 'EB Garamond', url: staticFile('fonts/garamond-500i.woff2'), style: 'italic', weight: '500'});
export const cinzel = 'Cinzel';
export const mont = 'Montserrat';
export const garamond = 'EB Garamond';

export const C = {
  bg: '#120e09',
  bg2: '#1c160f',
  sea: '#181a19',
  seaLine: '#2a2a24',
  land: '#c2a878',
  landDark: '#9c8457',
  landEdge: '#5a4428',
  ink: '#2b1d0e',
  parch: '#d9c49b',
  parchLight: '#eadbb8',
  cream: '#f3e7cc',
  gold: '#e3a947',
  goldDeep: '#b07a26',
  fire: '#d2582c',
  fireHot: '#f4a23c',
  blood: '#9e2b1f',
  dim: 'rgba(243,231,204,0.55)',
};

export const FPS = 30;
export const W = 1080;
export const H = 1920;
// main visual stage (above captions)
// full-height card (mockup layout). Scenes draw in card coords 1080 x 1590.
export const CARD = {x: 12, y: 10, w: 1056, h: 1590};
export const STAGE = {x: 0, y: 0, w: 1080, h: 1590};
// where the 1080x1000 graphic "content box" sits inside the card (between title box and caption box)
export const CONTENT_TOP = 300;
export const TITLE_BOX = {top: 92, h: 262};
export const CAPTION_BOX = {top: 1300, h: 200};

// 12fps stutter for graphic overlays (map-animation skill)
export const stutter = (frame: number, fps = FPS) => {
  const step = Math.round(fps / 12);
  return Math.floor(frame / step) * step;
};

// deterministic PRNG
export const rand = (seed: number) => {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

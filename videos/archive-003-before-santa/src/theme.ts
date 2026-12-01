import {loadFont} from '@remotion/fonts';
import {staticFile, Easing} from 'remotion';

loadFont({family: 'Cinzel', url: staticFile('fonts/cinzel-900.woff2'), weight: '400 900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-900.woff2'), weight: '900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-600.woff2'), weight: '600'});
loadFont({family: 'EB Garamond', url: staticFile('fonts/garamond-500i.woff2'), weight: '500', style: 'italic'});
export const cinzel = 'Cinzel';
export const mont = 'Montserrat';
export const garamond = 'EB Garamond';   // historical labels, quotes, legend notes

export const FPS = 24;   // Archive 003 preview runs at 24 fps (must match EP_FPS in blender/shots.py)
export const W = 1080;
export const H = 1920;
export const DURATION = Math.round(60.5 * FPS);

// Archive palette: midnight blue + antique gold. Archive 003 adds the winter set (frost, snow, festive crimson).
export const C = {
  night0: '#04070f',
  night1: '#0a1428',
  night2: '#13274a',
  horizon: '#24406b',
  ocean: '#0c1d38',
  rock: '#1a2438',
  moon1: '#efe6cf', // warm ivory — the Moon
  moon2: '#a9bfdc', // cool blue-silver — Moon II
  gold: '#e3a947',
  goldDeep: '#b07a26',
  cream: '#f3e7cc',
  crimson: '#b8322a',
  crimsonHot: '#e0503c',
  ink: '#0b0d14',
  cyan: '#4fe3d6',          // Archive Cyan (the Index)
  // Archive 003 · winter
  frost: '#bfe3f2',
  snow: '#f4f1e8',
  hearth: '#ffb35c',
  festive: '#a3262c',      // muted crimson accent (Christmas), not the danger red
  myraSand: '#d9b98a',
  myraSea: '#1f5f7a',
};

// one motion language (motion-art-direction): calm / premium, no overshoot
export const easeIO = Easing.bezier(0.65, 0, 0.35, 1); // camera & repositioning
export const easeOut = Easing.bezier(0.22, 1, 0.36, 1); // enters
export const easeIn = Easing.bezier(0.7, 0, 0.84, 0); // exits
export const sec = (s: number) => Math.round(s * FPS);

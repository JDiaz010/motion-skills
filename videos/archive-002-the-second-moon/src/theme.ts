import {loadFont} from '@remotion/fonts';
import {staticFile, Easing} from 'remotion';

loadFont({family: 'Cinzel', url: staticFile('fonts/cinzel-900.woff2'), weight: '400 900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-900.woff2'), weight: '900'});
loadFont({family: 'Montserrat', url: staticFile('fonts/mont-600.woff2'), weight: '600'});
export const cinzel = 'Cinzel';
export const mont = 'Montserrat';

export const FPS = 30;
export const W = 1080;
export const H = 1920;
export const DURATION = Math.round(57.5 * FPS);

// Archive palette: midnight blue + antique gold; crimson reserved for danger (scene 6)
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
};

// one motion language (motion-art-direction): calm / premium, no overshoot
export const easeIO = Easing.bezier(0.65, 0, 0.35, 1); // camera & repositioning
export const easeOut = Easing.bezier(0.22, 1, 0.36, 1); // enters
export const easeIn = Easing.bezier(0.7, 0, 0.84, 0); // exits
export const sec = (s: number) => Math.round(s * FPS);

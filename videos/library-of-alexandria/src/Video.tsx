import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, interpolate, useCurrentFrame} from 'remotion';
import {C, STAGE, FPS} from './theme';
import * as B from './scenes/beats';
import {Captions} from './Captions';
import {Speaker} from './Speaker';
import assets from './data/assets.json';

// beat start times (seconds) — taken from the word timings of voiceover.mp3
export const BEATS: [number, React.FC][] = [
  [0.0, B.Hook],          // Everyone thinks one fire destroyed
  [2.0, B.MapIntro],      // the Library of Alexandria
  [4.04, B.Wrong],        // They're wrong.
  [5.17, B.Worse],        // And that's worse.
  [6.64, B.Founded],      // Founded around 300 BC
  [8.39, B.Shelves],      // it held hundreds of thousands of scrolls
  [11.78, B.Knowledge],   // the knowledge of the ancient world
  [13.94, B.Caesar],      // Caesar's fire in 48 BC
  [15.84, B.Damaged],     // damaged it
  [16.79, B.RealKiller],  // but the real killer was
  [18.44, B.Causes],      // centuries of neglect, lost funding, and war
  [22.06, B.Fell],        // until the last remnant fell in 391 AD
  [25.25, B.AlreadyHere], // Here's what was already happening there
  [27.71, B.Eratosthenes],
  [30.39, B.Hero],
  [34.77, B.Branch],      // Now imagine that knowledge survived
  [38.07, B.Early],       // Steam power 1,500 years early
  [41.8, B.Industrial],   // An industrial revolution in the Roman Empire
  [45.0, B.Ahead],        // Would we be 1,000 years ahead today?
  [47.68, B.Nothing],     // Or would it have changed nothing?
  [49.78, B.CTA],         // Tell me below
];
export const DURATION = Math.ceil(51.5 * FPS);
const MUSIC_DB = -18;

export const Video: React.FC = () => {
  const f = useCurrentFrame();
  const fr = BEATS.map(([t]) => Math.round(t * FPS));
  return (
    <AbsoluteFill style={{background: C.bg}}>
      {BEATS.map(([, Comp], i) => (
        <Sequence key={i} from={fr[i]} durationInFrames={(fr[i + 1] ?? DURATION) - fr[i]} layout="none">
          <Comp />
        </Sequence>
      ))}
      {/* stage frame */}
      <div style={{position: 'absolute', left: 0, top: STAGE.y, width: STAGE.w, height: STAGE.h, boxShadow: `inset 0 0 0 3px ${C.goldDeep}, inset 0 -60px 60px -30px rgba(0,0,0,.8)`, pointerEvents: 'none'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: STAGE.y + STAGE.h, height: 6, background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />
      <Img src={staticFile('grain.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.9, mixBlendMode: 'multiply'}} />
      <Img src={staticFile('vignette.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%'}} />
      <Captions y={STAGE.y + STAGE.h + 14} />
      <div style={{position: "absolute", left: 540 - 165, top: 1335}}>
        <Speaker size={330} />
      </div>
      <Audio src={staticFile('voiceover.mp3')} />
      {assets.music && (
        <Audio src={staticFile('music.mp3')} loop
          volume={(fr2) => Math.pow(10, MUSIC_DB / 20) * interpolate(fr2, [0, 20, DURATION - 45, DURATION], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
      )}
      {f < 0 && null}
    </AbsoluteFill>
  );
};

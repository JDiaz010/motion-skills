import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, interpolate} from 'remotion';
import {C, CARD, FPS, mont} from './theme';
import * as B from './scenes/beats';
import {Captions} from './Captions';
import {Speaker} from './Speaker';
import {TitleBox, Title} from './TitleBox';
import assets from './data/assets.json';

// [start (s), scene, title-box text] — start times from the word timings of voiceover.mp3
export const BEATS: [number, React.FC, Title][] = [
  [0.0, B.Hook, ['WHAT IF ONE FORGOTTEN LIBRARY', 'COST HUMANITY 1,000 YEARS?']],
  [2.0, B.MapIntro, ['WHAT IF ONE FORGOTTEN LIBRARY', 'COST HUMANITY 1,000 YEARS?']],
  [4.04, B.Wrong, ['THE MYTH', 'ONE GREAT FIRE']],
  [5.17, B.Worse, ['THE TRUTH', 'IS WORSE']],
  [6.64, B.Founded, ['FOUNDED', 'c. 300 BC']],
  [8.39, B.Shelves, ['HUNDREDS OF THOUSANDS', 'OF SCROLLS']],
  [11.78, B.Knowledge, ['THE KNOWLEDGE OF', 'THE ANCIENT WORLD']],
  [13.94, B.Caesar, ["CAESAR'S FIRE", '48 BC']],
  [15.84, B.Damaged, ['DAMAGED', 'NOT DESTROYED']],
  [16.79, B.RealKiller, ['BUT THE', 'REAL KILLER']],
  [18.44, B.Causes, ['A SLOW DEATH', 'OVER CENTURIES']],
  [22.06, B.Fell, ['THE LAST REMNANT FALLS', '391 AD']],
  [25.25, B.AlreadyHere, ['MEANWHILE, IN ALEXANDRIA', 'THE FUTURE WAS STARTING']],
  [27.71, B.Eratosthenes, ['ERATOSTHENES', 'MEASURED THE EARTH']],
  [30.39, B.Hero, ['HERO OF ALEXANDRIA', 'A WORKING STEAM DEVICE']],
  [34.77, B.Branch, ['NOW IMAGINE', 'IT SURVIVED']],
  [38.07, B.Early, ['STEAM POWER', '1,500 YEARS EARLY']],
  [41.8, B.Industrial, ['AN INDUSTRIAL REVOLUTION', 'IN THE ROMAN EMPIRE']],
  [45.0, B.Ahead, ['WOULD WE BE', '1,000 YEARS AHEAD?']],
  [47.68, B.Nothing, ['OR WOULD IT HAVE', 'CHANGED NOTHING?']],
  [49.78, B.CTA, ['WHAT DO YOU THINK?', 'TELL ME BELOW']],
];
export const DURATION = Math.ceil(51.5 * FPS);
const MUSIC_DB = -18;

const fr = BEATS.map(([t]) => Math.round(t * FPS));
const titles = BEATS.map(([, , t], i) => ({from: fr[i], t})).filter((x, i, a) => i === 0 || x.t.join('|') !== a[i - 1].t.join('|'));

export const Video: React.FC = () => (
  <AbsoluteFill style={{background: '#0e0c0a'}}>
    {/* the card: scenes draw in 1080-wide card coords, shifted so screen centre = card centre */}
    <div style={{position: 'absolute', left: CARD.x, top: CARD.y, width: CARD.w, height: CARD.h, borderRadius: 30, overflow: 'hidden', background: '#221b14', boxShadow: '0 0 0 2px rgba(227,169,71,.25)'}}>
      <div style={{position: 'absolute', left: -CARD.x, top: 0, width: 1080, height: CARD.h}}>
        {BEATS.map(([, Comp], i) => (
          <Sequence key={i} from={fr[i]} durationInFrames={(fr[i + 1] ?? DURATION) - fr[i]} layout="none">
            <Comp />
          </Sequence>
        ))}
        <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,.55) 100%)'}} />
        <Img src={staticFile('grain.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.7, mixBlendMode: 'multiply'}} />
      </div>
    </div>
    <TitleBox titles={titles} />
    <Captions />
    <div style={{position: 'absolute', left: 22, top: 1540}}><Speaker size={270} /></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1838, textAlign: 'center', fontFamily: mont, fontWeight: 600, fontSize: 34, letterSpacing: 9, color: '#bfa77a'}}>THE UNKNOWN ARCHIVE</div>
    <Audio src={staticFile('voiceover.mp3')} />
    {assets.music && (
      <Audio src={staticFile('music.mp3')} loop
        volume={(f) => Math.pow(10, MUSIC_DB / 20) * interpolate(f, [0, 20, DURATION - 45, DURATION], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
    )}
  </AbsoluteFill>
);

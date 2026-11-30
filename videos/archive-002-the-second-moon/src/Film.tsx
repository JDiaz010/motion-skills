import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {sec, DURATION} from './theme';
import {Coast} from './scenes/Coast';
import {Orbits, ORBITS_START} from './scenes/Orbits';
import {Captions} from './Captions';
import {Chrome} from './Chrome';
import {easeIO} from './theme';

// crossfade wrapper — transitions are motivated camera moves + short dissolves (no wipes/spins)
const Fade: React.FC<{dur: number; inS?: number; outS?: number; children: React.ReactNode}> = ({dur, inS = 0, outS = 0, children}) => {
  const f = useCurrentFrame();
  const a = inS ? interpolate(f, [0, sec(inS)], [0, 1], {extrapolateRight: 'clamp', easing: easeIO}) : 1;
  const b = outS ? interpolate(f, [dur - sec(outS), dur], [1, 0], {extrapolateLeft: 'clamp', easing: easeIO}) : 1;
  return <AbsoluteFill style={{opacity: Math.min(a, b)}}>{children}</AbsoluteFill>;
};

// [start s, end s, fade-in s, element]
const SCENES: [number, number, number, React.ReactNode][] = [
  [0, 5.6, 0, <Coast mode="open" />],
  [ORBITS_START, 21.0, 0.5, <Orbits />],
];

export const Film: React.FC = () => (
  <AbsoluteFill style={{background: '#03060e'}}>
    {SCENES.map(([a, b, fi, el], i) => (
      <Sequence key={i} from={sec(a)} durationInFrames={sec(b) - sec(a)}>
        <Fade dur={sec(b) - sec(a)} inS={fi}>{el}</Fade>
      </Sequence>
    ))}
    <Captions />
    <Chrome />
    <Audio src={staticFile('narration.mp3')} />
  </AbsoluteFill>
);

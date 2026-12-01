// Archive 002 with VELA: original Remotion scenes + Blender VELA/B-roll plates, original narration.
import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {sec, easeIO} from '../theme';
import {EDIT} from './edit';
import {CaptionsVela} from './CaptionsVela';
import {ChromeVela} from './ChromeVela';
import {EndCard} from './EndCard';
import {EPISODE, EP_FRAMES} from '../episode';

export const VELA_DURATION = EP_FRAMES;

const Fade: React.FC<{inS: number; children: React.ReactNode}> = ({inS, children}) => {
  const f = useCurrentFrame();
  const a = inS ? interpolate(f, [0, sec(inS)], [0, 1], {extrapolateRight: 'clamp', easing: easeIO}) : 1;
  return <AbsoluteFill style={{opacity: a}}>{children}</AbsoluteFill>;
};

// A shot with a dissolve starts `dissolve` seconds early and fades in over the previous shot.
export const FilmVela: React.FC = () => (
  <AbsoluteFill style={{background: '#03060e'}}>
    {EDIT.map((c, i) => {
      const d = c.dissolve || 0;
      const from = sec(c.t0 - d);
      return (
        <Sequence key={i} from={from} durationInFrames={sec(c.t1) - from}>
          <Fade inS={d}>{c.el}</Fade>
        </Sequence>
      );
    })}
    {EPISODE.signOffAt > 0 && <Sequence from={sec(EPISODE.signOffAt)}><EndCard /></Sequence>}
    <CaptionsVela />
    <ChromeVela />
    <Audio src={staticFile('narration.mp3')} />
    {EPISODE.bed && <Audio src={staticFile(EPISODE.bed)} />}
  </AbsoluteFill>
);

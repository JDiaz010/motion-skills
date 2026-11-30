import React from 'react';
import {Composition, Sequence} from 'remotion';
import {FPS, W, H, DURATION, sec} from './theme';
import {Film} from './Film';
import {FilmVela, VELA_DURATION} from './vela/FilmVela';
import {SafeCheck} from './vela/SafeCheck';
import {Coast} from './scenes/Coast';
import {Orbits} from './scenes/Orbits';

const Probe: React.FC<{mode: any}> = ({mode}) => <Coast mode={mode} />;

export const Root: React.FC = () => (
  <>
    <Composition id="Film" component={Film} durationInFrames={DURATION} fps={FPS} width={W} height={H} />
    <Composition id="FilmVela" component={FilmVela} durationInFrames={VELA_DURATION} fps={FPS} width={W} height={H} />
    <Composition id="FilmVelaSafeCheck" component={SafeCheck} durationInFrames={VELA_DURATION} fps={FPS} width={W} height={H} />
    <Composition id="PreviewOpening" component={Film} durationInFrames={sec(6.5)} fps={FPS} width={W} height={H} />
    <Composition id="PreviewTides" component={() => <Sequence from={-sec(9.4)}><Film /></Sequence>} durationInFrames={sec(11.6)} fps={FPS} width={W} height={H} />
    <Composition id="OrbitsProbe" component={Orbits} durationInFrames={sec(16)} fps={FPS} width={W} height={H} />
    <Composition id="CoastProbe" component={Probe} durationInFrames={sec(8)} fps={FPS} width={W} height={H} defaultProps={{mode: 'open'}} />
  </>
);

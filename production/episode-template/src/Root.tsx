import React from 'react';
import {Composition} from 'remotion';
import {FPS, W, H} from './theme';
import {FilmVela, VELA_DURATION} from './vela/FilmVela';
import {SafeCheck} from './vela/SafeCheck';

export const Root: React.FC = () => (
  <>
    <Composition id="FilmVela" component={FilmVela} durationInFrames={VELA_DURATION} fps={FPS} width={W} height={H} />
    <Composition id="FilmVelaSafeCheck" component={SafeCheck} durationInFrames={VELA_DURATION} fps={FPS} width={W} height={H} />
  </>
);

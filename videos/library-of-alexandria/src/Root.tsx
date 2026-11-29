import React from 'react';
import {Composition} from 'remotion';
import {Video, DURATION} from './Video';
import {FPS, W, H} from './theme';

export const Root: React.FC = () => (
  <Composition id="Alexandria" component={Video} durationInFrames={DURATION} fps={FPS} width={W} height={H} />
);

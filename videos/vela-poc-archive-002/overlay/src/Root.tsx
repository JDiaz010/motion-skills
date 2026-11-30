import React from 'react';
import {Composition} from 'remotion';
import {VelaPoc, POC_FRAMES} from './VelaPoc';

export const Root: React.FC = () => (
  <Composition id="VelaPoc" component={VelaPoc} durationInFrames={POC_FRAMES} fps={24} width={1080} height={1920} />
);

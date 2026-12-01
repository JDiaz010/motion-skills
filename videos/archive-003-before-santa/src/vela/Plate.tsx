import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {PLATES} from './plates';

// Plays a Blender plate frame-for-frame (local frame 0 = plate frame 0).
export const PlateSeq: React.FC<{shot: string; lead?: number}> = ({shot, lead = 0}) => {
  const f = useCurrentFrame() - lead;     // lead = dissolve frames before the cut (hold frame 0)
  const n = PLATES[shot].frames.length;
  const i = Math.max(0, Math.min(n - 1, f));
  return (
    <AbsoluteFill>
      <Img src={staticFile(`blender/${shot}/f_${String(i).padStart(4, '0')}.png`)} style={{width: '100%', height: '100%'}} />
    </AbsoluteFill>
  );
};

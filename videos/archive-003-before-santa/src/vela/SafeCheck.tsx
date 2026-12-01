// QA only (not in the final): FilmVela with the TikTok ∩ YouTube Shorts UI-safe area drawn on top.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {FilmVela} from './FilmVela';
import {SAFE} from './Labels';

export const SafeCheck: React.FC = () => (
  <AbsoluteFill>
    <FilmVela />
    <div style={{position: 'absolute', left: SAFE.left, top: SAFE.top, width: SAFE.right - SAFE.left, height: SAFE.bottom - SAFE.top,
      border: '4px dashed #ff3cf0', boxSizing: 'border-box'}} />
  </AbsoluteFill>
);

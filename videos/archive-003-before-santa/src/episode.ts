// One place for everything episode-specific in the Remotion layer.
import {sec} from './theme';

export const EPISODE = {
  number: '003',
  title: 'BEFORE HE WAS SANTA',
  durationS: 61.0,                     // narration 58.04 s + end-card hold
  signOffAt: 57.9,
  bed: 'bed.wav' as string | undefined,     // music + ambience + SFX, pre-ducked under the narration (audio/score.py)                     // end card (the narration has no spoken sign-off; the card carries it)
  // caption pages starting inside these windows are forced to a band (graphics own the frame centre)
  captionForce: [[0.0, 4.2, 'mid'], [25.4, 29.3, 'low'], [31.5, 33.5, 'low'], [40.2, 47.7, 'low'], [4.2, 9.3, 'low']] as [number, number, 'high' | 'mid' | 'low'][],
};
export const EP_FRAMES = sec(EPISODE.durationS);

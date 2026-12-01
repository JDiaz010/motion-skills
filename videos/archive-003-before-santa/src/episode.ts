// One place for everything episode-specific in the Remotion layer. Fill in per episode.
import {sec} from './theme';

export const EPISODE = {
  number: '00N',                       // e.g. '003'
  title: 'EPISODE TITLE',              // e.g. 'THE SECOND MOON'
  durationS: 60.0,                     // narration length + ~1.5 s for the end card
  signOffAt: 0,                        // narration second where "The Unknown Archive, archive 00N." starts
  // caption pages starting inside these windows are forced to a band (diagrams owning the frame centre)
  captionForce: [] as [number, number, 'high' | 'mid' | 'low'][],
};
export const EP_FRAMES = sec(EPISODE.durationS);

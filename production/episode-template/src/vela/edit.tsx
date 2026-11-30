// Edit decision list (narration seconds). One entry per cut; `vela` = VELA on screen (hides the medallion).
// Elements: Blender plates (<PlateSeq shot="..." lead={sec(d)} /> when dissolving), Remotion scenes, label overlays.
import React from 'react';
import {sec} from '../theme';
import {PlateSeq} from './Plate';

export type Cut = {t0: number; t1: number; dissolve?: number; vela: boolean; el: React.ReactNode};

export const EDIT: Cut[] = [
  // {t0: 0.0, t1: 5.0, vela: false, el: <SomeRemotionScene />},
  // {t0: 5.0, t1: 9.5, vela: true, el: <PlateSeq shot="s02_intro" />},
  // {t0: 9.5, t1: 14.0, dissolve: 0.4, vela: false, el: <PlateSeq shot="s03_broll" lead={sec(0.4)} />},
];

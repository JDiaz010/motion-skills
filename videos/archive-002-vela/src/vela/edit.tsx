// Archive 002 × VELA edit decision list (global seconds, from the original narration timing).
import React from 'react';
import {Coast} from '../scenes/Coast';
import {OrbitsVela as Orbits, ORBITS_START} from './OrbitsVela';
import {Sequence} from 'remotion';
import {sec} from '../theme';
import {PlateSeq} from './Plate';
import {TideLabels, SpaceLabels, FloodLabels} from './Labels';

export type Cut = {t0: number; t1: number; dissolve?: number; vela: boolean; el: React.ReactNode; band?: 'auto' | 'low' | 'mid' | 'high'};

export const EDIT: Cut[] = [
  {t0: 0.0, t1: 5.4, vela: false, el: <Coast mode="open" />},
  {t0: 5.4, t1: 9.84, vela: true, el: <PlateSeq shot="s02_beautiful" />},
  {t0: 9.84, t1: 14.16, vela: true, el: <><PlateSeq shot="s03_gravity" /><TideLabels /></>},
  {t0: 14.16, t1: 21.0, dissolve: 0.4, vela: false, el: <Sequence from={-sec(14.16 - 0.4 - ORBITS_START)}><Orbits /></Sequence>},
  {t0: 21.0, t1: 25.32, dissolve: 0.35, vela: true, el: <><PlateSeq shot="s05_flood" lead={sec(0.35)} /><FloodLabels lead={sec(0.35)} /></>},
  {t0: 25.32, t1: 26.96, vela: false, el: <Coast mode="bright" />},
  {t0: 26.96, t1: 29.33, vela: false, el: <PlateSeq shot="s07_eclipse" />},
  {t0: 29.33, t1: 32.28, vela: true, el: <PlateSeq shot="s08_turtles" />},
  {t0: 32.28, t1: 35.8, vela: true, el: <PlateSeq shot="s09_danger" />},
  {t0: 35.8, t1: 40.3, vela: false, el: <><PlateSeq shot="s10a_escape" /><SpaceLabels shot="s10a_escape" /></>},
  {t0: 40.3, t1: 42.52, dissolve: 0.25, vela: false, el: <><PlateSeq shot="s10b_collide" lead={sec(0.25)} /><SpaceLabels shot="s10b_collide" lead={sec(0.25)} /></>},
  {t0: 42.52, t1: 46.92, dissolve: 0.4, vela: true, el: <PlateSeq shot="s11_stable" lead={sec(0.4)} />},
  {t0: 46.92, t1: 50.08, vela: true, el: <PlateSeq shot="s12_disaster" />},
  {t0: 50.08, t1: 52.4, vela: true, el: <PlateSeq shot="s13_question" />},
  {t0: 52.4, t1: 57.5, dissolve: 0.5, vela: false, el: <Coast mode="end" />},
];

export const PLATE_AT: {t0: number; t1: number; shot: string}[] = [
  ['s02_beautiful', 5.4, 9.84], ['s03_gravity', 9.84, 14.16], ['s05_flood', 21.0, 25.32], ['s07_eclipse', 26.96, 29.33],
  ['s08_turtles', 29.33, 32.28], ['s09_danger', 32.28, 35.8], ['s10a_escape', 35.8, 40.3], ['s10b_collide', 40.3, 42.52],
  ['s11_stable', 42.52, 46.92], ['s12_disaster', 46.92, 50.08], ['s13_question', 50.08, 52.4],
].map(([shot, t0, t1]) => ({shot: shot as string, t0: t0 as number, t1: t1 as number}));

// Archive 003 edit decision list (narration seconds). `vela` = VELA on screen (hides the medallion).
// Blender plates (PlateSeq) + Archive 003 overlays (src/a003). Dissolves start `dissolve` s before t0.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {sec} from '../theme';
import {PlateSeq} from './Plate';
import {PLATES} from './plates';
import {Snow, SleighCross, Unmask, IrisIn, MapScene, TimelineScene, InkLift, InkPage, PlaceLabel, LegendTag} from '../a003/overlays';

export type Cut = {t0: number; t1: number; dissolve?: number; vela: boolean; el: React.ReactNode};

const lastIndex = (): [number, number] => {
  const f = PLATES.s02_unmask?.frames;
  const p = f && f[f.length - 1].index;
  return p ? [p[0], p[1]] : [540, 900];
};
const P = (shot: string, d = 0) => <PlateSeq shot={shot} lead={sec(d)} />;

export const EDIT: Cut[] = [
  {t0: 0.0, t1: 4.2, vela: true, el: (<AbsoluteFill>{P('s01_village')}<SleighCross start={0} /><Snow start={0} density={1} /></AbsoluteFill>)},
  {t0: 4.2, t1: 9.25, vela: true, el: (<AbsoluteFill>{P('s02_unmask')}<Snow start={4.2} density={0.6} /><Unmask start={4.2} /></AbsoluteFill>)},
  {t0: 9.25, t1: 13.2, dissolve: 0.3, vela: false, el: (
    <IrisIn start={8.95} at={lastIndex()} dur={0.55}>
      {P('s03_myra_wide', 0.3)}
      <PlaceLabel start={8.95} a={9.9} b={13.1} kicker="MYRA · LYCIA" line="4th century AD" sub="ILLUSTRATIVE RECONSTRUCTION" />
    </IrisIn>)},
  {t0: 13.2, t1: 17.25, vela: true, el: (<AbsoluteFill>{P('s04_myra_walk')}
    <PlaceLabel start={13.2} a={13.35} b={16.8} kicker="MYRA" line="today Demre, Türkiye" /></AbsoluteFill>)},
  {t0: 17.25, t1: 23.15, dissolve: 0.5, vela: false, el: (<AbsoluteFill>{P('s05_legend', 0.5)}<LegendTag start={16.75} a={17.3} b={30} /></AbsoluteFill>)},
  {t0: 23.15, t1: 25.45, vela: false, el: (<AbsoluteFill>{P('s06_sill')}<LegendTag start={23.15} a={20} b={25.3} /></AbsoluteFill>)},
  {t0: 25.45, t1: 29.3, dissolve: 0.4, vela: false, el: <MapScene start={25.05} part={1} />},
  {t0: 29.3, t1: 31.5, dissolve: 0.35, vela: true, el: (<AbsoluteFill>{P('s08_canal', 0.35)}<Snow start={28.95} density={0.45} />
    <PlaceLabel start={28.95} a={29.4} b={31.4} kicker="NETHERLANDS · 1600s" line="Sinterklaas" /></AbsoluteFill>)},
  {t0: 31.5, t1: 33.5, dissolve: 0.35, vela: false, el: <MapScene start={31.15} part={2} />},
  {t0: 33.5, t1: 36.4, dissolve: 0.4, vela: true, el: (<AbsoluteFill>{P('s10_book', 0.4)}<InkLift start={33.1} /></AbsoluteFill>)},
  {t0: 36.4, t1: 40.2, vela: false, el: (<AbsoluteFill>{P('s11_page')}<InkPage start={36.4} /></AbsoluteFill>)},
  {t0: 40.2, t1: 47.68, dissolve: 0.4, vela: false, el: <TimelineScene start={39.8} />},
  {t0: 47.68, t1: 50.9, dissolve: 0.6, vela: false, el: P('s12_pouch', 0.6)},
  {t0: 50.9, t1: 54.1, dissolve: 0.8, vela: false, el: P('s13_gift', 0.8)},
  {t0: 54.1, t1: 61.0, dissolve: 0.5, vela: true, el: (<AbsoluteFill>{P('s14_finale', 0.5)}<Snow start={53.6} density={0.5} warm /></AbsoluteFill>)},
];

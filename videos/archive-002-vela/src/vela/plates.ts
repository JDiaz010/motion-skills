// Blender plates (rendered at 30 fps, cut on narration seconds) + their per-frame screen data.
import s02 from '../data/plates/s02_beautiful.json';
import s03 from '../data/plates/s03_gravity.json';
import s05 from '../data/plates/s05_flood.json';
import s07 from '../data/plates/s07_eclipse.json';
import s08 from '../data/plates/s08_turtles.json';
import s09 from '../data/plates/s09_danger.json';
import s10a from '../data/plates/s10a_escape.json';
import s10b from '../data/plates/s10b_collide.json';
import s11 from '../data/plates/s11_stable.json';
import s12 from '../data/plates/s12_disaster.json';
import s13 from '../data/plates/s13_question.json';

export type P3 = [number, number, number];
export type PlateFrame = {f: number; face?: P3; diagram?: number; [k: string]: any};
export type Plate = {shot: string; t0: number; t1: number; fps: number; frames: PlateFrame[]};
export const PLATES: Record<string, Plate> = Object.fromEntries(
  [s02, s03, s05, s07, s08, s09, s10a, s10b, s11, s12, s13].map((p: any) => [p.shot, p as Plate]),
);

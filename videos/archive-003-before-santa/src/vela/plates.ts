// Loads every Blender plate's per-frame screen data written by epkit.finish() (src/data/plates/*.json).
export type P3 = [number, number, number];
export type PlateFrame = {f: number; face?: P3; diagram?: number; [k: string]: any};
export type Plate = {shot: string; t0: number; t1: number; fps: number; frames: PlateFrame[]};
declare const require: any;
const ctx = require.context('../data/plates', false, /\.json$/);
export const PLATES: Record<string, Plate> = Object.fromEntries(
  ctx.keys().map((k: string) => { const p = ctx(k) as Plate; return [p.shot, p]; }),
);
export const PLATE_AT = Object.values(PLATES).map((p) => ({shot: p.shot, t0: p.t0, t1: p.t1}));

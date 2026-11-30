// One source of truth for planet sizes / orbits (illustrative, not to scale) — reused by scenes 2, 3 and 6.
export const EARTH_R = 1.4;
export const M1 = {r: 0.38, orbit: 4.6, incl: 0.12};  // the Moon (ivory)
export const M2 = {r: 0.24, orbit: 3.0, incl: -0.08}; // Moon II (blue-silver)
export const orbitPos = (radius: number, angle: number, incl: number) => [Math.cos(angle) * radius, Math.sin(angle) * radius * Math.sin(incl), -Math.sin(angle) * radius * Math.cos(incl)];
export const SUN_DIR = [-30, 6, 12];

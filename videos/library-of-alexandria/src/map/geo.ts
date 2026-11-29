import {geoMercator, geoPath, geoInterpolate} from 'd3-geo';
import {feature} from 'topojson-client';
// @ts-ignore
import land50 from 'world-atlas/land-50m.json';
import {STAGE} from '../theme';

export const land: any = feature(land50 as any, (land50 as any).objects.land);

// Mediterranean framing for the 1080x1000 stage
export const projection = geoMercator()
  .center([20, 37])
  .scale(1300)
  .translate([STAGE.w / 2, STAGE.h / 2])
  .clipExtent([[-1500, -1500], [STAGE.w + 1500, STAGE.h + 1500]]);

export const pathGen = geoPath(projection);
export const landPath = pathGen(land) as string;
export const P = (lng: number, lat: number) => projection([lng, lat]) as [number, number];

export const arc = (a: [number, number], b: [number, number], n = 40, bend = 0.18) => {
  // projected great-circle-ish line with a slight perpendicular bend for editorial arcs
  const interp = geoInterpolate(a, b);
  const pts: [number, number][] = [];
  const pa = P(...a), pb = P(...b);
  const dx = pb[0] - pa[0], dy = pb[1] - pa[1];
  const len = Math.hypot(dx, dy);
  const nx = -dy / len, ny = dx / len;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const [x, y] = P(...(interp(t) as [number, number]));
    const k = Math.sin(Math.PI * t) * len * bend;
    pts.push([x + nx * k, y + ny * k]);
  }
  return 'M' + pts.map((p) => p.map((v) => v.toFixed(1)).join(' ')).join(' L');
};

export const polyPath = (coords: [number, number][]) =>
  'M' + coords.map((c) => P(...c).map((v) => v.toFixed(1)).join(' ')).join(' L') + ' Z';

export const PLACES: Record<string, [number, number]> = {
  Alexandria: [29.92, 31.2],
  Rome: [12.5, 41.9],
  Athens: [23.73, 37.98],
  Pergamon: [27.18, 39.13],
  Rhodes: [28.22, 36.43],
  Carthage: [10.32, 36.85],
  Antioch: [36.16, 36.2],
  Babylon: [44.42, 32.54],
  Syracuse: [15.29, 37.07],
  Syene: [32.9, 24.09],
  Byzantium: [28.98, 41.01],
  Jerusalem: [35.23, 31.78],
  Massilia: [5.37, 43.3],
  Memphis: [31.25, 29.85],
};

// rough historic extents (lng,lat)
export const PTOLEMAIC: [number, number][] = [
  [25.2, 31.6], [27.5, 31.3], [29.9, 31.3], [32.3, 31.3], [34.2, 31.4], [35.2, 32.8], [36.0, 33.6],
  [36.6, 33.2], [35.6, 31.0], [35.0, 29.5], [34.3, 27.6], [33.6, 26.0], [33.2, 24.0], [32.6, 22.5],
  [31.0, 22.5], [30.0, 24.5], [29.0, 27.0], [27.5, 29.4], [25.2, 29.6],
];
export const ROMAN: [number, number][] = [
  [-9.5, 43.8], [-1.5, 48.5], [-4.8, 48.5], [-5, 50.2], [-3, 55.5], [1.8, 53], [4.5, 51.8], [6.5, 51.5],
  [7, 50.5], [8.2, 49.3], [9.6, 48.6], [12.5, 48.4], [16.5, 48.1], [19, 47.5], [22, 45], [25, 47],
  [28.5, 45.5], [29.8, 45.2], [30.5, 43.5], [32, 42], [35, 42.2], [41.5, 41.5], [42.5, 40], [40.5, 37.5],
  [38.5, 36.2], [39, 33.5], [36.5, 31], [35, 29.5], [34, 26.5], [33.2, 24], [32.3, 22.8], [31, 23],
  [30.5, 26], [29, 29.5], [25, 29.5], [20, 30.2], [15, 30.4], [10, 31.5], [8, 33.5], [3, 34.5],
  [-2, 34.2], [-6.5, 33.6], [-9.8, 35.5], [-9.5, 39],
];

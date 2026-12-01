// Archive 003 overlays: snow, sleigh crossing, Index hologram unmasking, iris transition, archive map,
// myth-correction timeline, ink book drawings, place labels and the legend tag.
// Every component takes `start` = the narration second at which its Sequence begins, so `t` is narration time.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, mont, cinzel, garamond, FPS, easeOut, easeIO} from '../theme';
import {PLATES, P3} from '../vela/plates';
import {SAFE} from '../vela/Labels';
import {SantaBody, Bishop, Reindeer, Sleigh, NorthPole} from './shapes';
import {LAND, SEAS, PLACES, LL} from './mapdata';

const W = 1080, H = 1920;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const useT = (start: number) => start + useCurrentFrame() / FPS;
const ramp = (t: number, a: number, b: number, e = easeOut) => interpolate(t, [a, b], [0, 1], {...clamp, easing: e});
const window4 = (t: number, a: number, b: number, c: number, d: number) =>
  interpolate(t, [a, b, c, d], [0, 1, 1, 0], {...clamp, easing: easeOut});
export const plateAt = (shot: string, t: number) => {
  const P = PLATES[shot];
  if (!P) return null;
  const i = Math.max(0, Math.min(P.frames.length - 1, Math.round((t - P.t0) * (P.fps || FPS))));
  return P.frames[i];
};
const rnd = (i: number, k = 1) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };

// ------------------------------------------------------------------------------- snow --
export const Snow: React.FC<{start: number; density?: number; warm?: boolean; wind?: number}> = ({start, density = 1, warm = false, wind = 0.4}) => {
  const t = useT(start);
  const n = Math.round(110 * density);
  const col = warm ? '255,240,220' : '235,243,255';
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: n}, (_, i) => {
        const layer = i % 3;                                   // 0 far, 1 mid, 2 near
        const size = [3, 5.5, 10][layer] * (0.7 + 0.6 * rnd(i, 2));
        const speed = [55, 95, 170][layer] * (0.8 + 0.4 * rnd(i, 3));
        const x0 = rnd(i, 4) * (W + 200) - 100;
        const y0 = rnd(i, 5) * (H + 80);
        const y = ((y0 + speed * t) % (H + 80)) - 40;
        const x = x0 + wind * speed * t * 0.35 + Math.sin(t * (0.6 + rnd(i, 6)) + i) * 14 * (layer + 1);
        const xx = ((x % (W + 200)) + W + 200) % (W + 200) - 100;
        const o = [0.45, 0.65, 0.55][layer] * (0.6 + 0.4 * rnd(i, 7));
        return <div key={i} style={{position: 'absolute', left: xx, top: y, width: size, height: size, borderRadius: '50%',
          background: `rgba(${col},${o})`, filter: layer === 2 ? 'blur(2.5px)' : layer === 1 ? 'blur(0.6px)' : 'none'}} />;
      })}
    </AbsoluteFill>
  );
};

// --------------------------------------------------------------- sleigh across the moon --
export const SleighCross: React.FC<{start: number; a?: number; b?: number}> = ({start, a = 0.7, b = 3.6}) => {
  const t = useT(start);
  const fr = plateAt('s01_village', t);
  if (!fr || !fr.moon) return null;
  const [mx, my] = fr.moon as P3;
  const u = interpolate(t, [a, b], [0, 1], clamp);
  if (u <= 0 || u >= 1) return null;
  const x = interpolate(u, [0, 1], [mx - 520, mx + 560]);
  const y = my + 40 - 70 * u - 20 * Math.sin(u * Math.PI);      // straight across the moon's disc
  const s = 0.62;
  const fade = window4(t, a, a + 0.25, b - 0.3, b);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0, opacity: fade}}>
        <g transform={`translate(${x},${y}) rotate(-8) scale(${s})`}>
          {[0, 1, 2, 3].map((p) => [0, 1].map((q) => (
            <g key={`${p}${q}`} transform={`translate(${160 + p * 105 + q * 14},${-14 + q * 12 - p * 6})`}>
              <Reindeer fill={q ? '#0a0e18' : '#070a12'} phase={t * 11 + p + q * 1.7} />
            </g>
          )))}
          <path d={`M140,40 ${[0, 1, 2, 3].map((p) => `L${170 + p * 105},${30 - p * 6}`).join(' ')}`} fill="none" stroke="#070a12" strokeWidth={2} />
          <Sleigh fill="#070a12" />
        </g>
      </svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------- Index hologram: Santa → Nicholas --
const holoGlow = (c: string, k = 1) => `drop-shadow(0 0 ${6 * k}px ${c}) drop-shadow(0 0 ${18 * k}px ${c}88)`;

export const Unmask: React.FC<{start: number}> = ({start}) => {
  const t = useT(start);
  const fr = plateAt('s02_unmask', t);
  if (!fr || !fr.index) return null;
  const [ix, iy] = fr.index as P3;
  const cx = Math.max(SAFE.left + 170, Math.min(SAFE.right - 170, ix + 40));
  const cy = Math.max(SAFE.top + 330, iy - 330);
  const build = ramp(t, 4.45, 5.0);
  const santaO = 1 - ramp(t, 7.7, 8.35);
  const bishopO = ramp(t, 8.2, 8.9);
  const red = 1 - ramp(t, 6.1, 6.75);                      // "the red suit" drains away
  const deerOut = ramp(t, 4.95, 5.75);                     // "flying reindeer" flies off
  const poleOut = ramp(t, 6.95, 7.55);                     // "the North Pole" dissolves
  const scan = interpolate(t, [7.6, 8.6], [0, 1], clamp);
  const out = 1 - ramp(t, 9.0, 9.25);
  const S = 2.6;
  const cyan = C.cyan || '#4fe3d6';
  return (
    <AbsoluteFill style={{pointerEvents: 'none', opacity: out}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        <defs>
          <linearGradient id="cone" x1="0" y1="1" x2="0" y2="0">
            <stop offset="0" stopColor={cyan} stopOpacity={0.35} />
            <stop offset="1" stopColor={cyan} stopOpacity={0} />
          </linearGradient>
        </defs>
        <polygon points={`${ix},${iy} ${cx - 150},${cy + 20} ${cx + 150},${cy + 20}`} fill="url(#cone)" opacity={build * 0.9} />
        <ellipse cx={cx} cy={cy + 182} rx={150 * build} ry={20 * build} fill="none" stroke={cyan} strokeWidth={2} opacity={0.6 * build} />
        <g transform={`translate(${cx - 50 * S},${cy - 155}) scale(${S})`} style={{filter: holoGlow(cyan, 0.6)}}
           opacity={build}>
          <g opacity={santaO} clipPath={undefined}>
            <SantaBody fill={`rgba(79,227,214,${0.16})`} stroke={cyan} sw={1.1}
                       suit={red > 0.02 ? `rgba(163,38,44,${0.85 * red + 0.12})` : undefined} />
          </g>
          <g opacity={bishopO}>
            <Bishop fill="rgba(79,227,214,0.16)" stroke={cyan} sw={1.1} gold={C.gold} />
          </g>
          {scan > 0 && scan < 1 && <rect x={-4} y={140 * scan - 2} width={108} height={3} fill={cyan} opacity={0.9} />}
        </g>
        <g transform={`translate(${cx + 150 + deerOut * 260},${cy - 230 - deerOut * 240}) scale(${1.3 - deerOut * 0.5})`}
           opacity={build * (1 - deerOut)} style={{filter: holoGlow(cyan, 0.5)}}>
          <Reindeer fill="rgba(79,227,214,0.25)" stroke={cyan} sw={1.2} phase={t * 9} />
        </g>
        <g transform={`translate(${cx - 250},${cy - 70}) scale(2.3)`} opacity={build * (1 - poleOut)}
           style={{filter: holoGlow(cyan, 0.5)}}>
          <NorthPole stroke={cyan} sw={1.2} />
        </g>
        {[0, 1, 2, 3, 4, 5].map((k) => (
          <line key={k} x1={cx - 140} x2={cx + 140} y1={cy - 150 + k * 66 + ((t * 120) % 66)} y2={cy - 150 + k * 66 + ((t * 120) % 66)}
                stroke={cyan} strokeOpacity={0.07 * build} strokeWidth={2} />
        ))}
      </svg>
      <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: cy + 214, textAlign: 'center',
        opacity: ramp(t, 8.45, 8.95)}}>
        <div style={{fontFamily: mont, fontWeight: 600, fontSize: 34, letterSpacing: 6, color: C.gold, textShadow: '0 2px 12px rgba(0,0,0,.95)'}}>SAINT NICHOLAS OF MYRA</div>
        <div style={{fontFamily: garamond, fontStyle: 'italic', fontSize: 38, color: C.cream, marginTop: 6, textShadow: '0 2px 12px rgba(0,0,0,.95)'}}>bishop · 4th century AD</div>
      </div>
    </AbsoluteFill>
  );
};

// circular reveal from a screen point (the Index) with a cyan ring: the Archive's jump between worlds
export const IrisIn: React.FC<{start: number; at: [number, number]; dur?: number; children: React.ReactNode}> = ({start, at, dur = 0.55, children}) => {
  const f = useCurrentFrame();
  const u = interpolate(f / FPS, [0, dur], [0, 1], {...clamp, easing: easeIO});
  const r = 30 + u * 2300;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{clipPath: `circle(${r}px at ${at[0]}px ${at[1]}px)`}}>{children}</AbsoluteFill>
      {u < 1 && (
        <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
          <circle cx={at[0]} cy={at[1]} r={r} fill="none" stroke="#4fe3d6" strokeWidth={6 * (1 - u) + 1}
                  opacity={1 - u * 0.8} style={{filter: holoGlow('#4fe3d6', 1)}} />
        </svg>
      )}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------- the map --
type View = {lat: number; lon: number; k: number};
const proj = (v: View, [lat, lon]: LL): [number, number] =>
  [W / 2 + (lon - v.lon) * Math.cos((45 * Math.PI) / 180) * v.k, H * 0.47 - (lat - v.lat) * v.k];
const pathOf = (v: View, pts: LL[]) => 'M' + pts.map((p) => proj(v, p).map((n) => n.toFixed(1)).join(',')).join(' L') + ' Z';
const lerpV = (a: View, b: View, u: number): View => ({lat: a.lat + (b.lat - a.lat) * u, lon: a.lon + (b.lon - a.lon) * u, k: a.k * Math.pow(b.k / a.k, u)});

const Arc: React.FC<{v: View; a: LL; b: LL; u: number; lift?: number; color?: string; dash?: boolean}> = ({v, a, b, u, lift = 0.25, color = C.gold, dash}) => {
  if (u <= 0) return null;
  const [x0, y0] = proj(v, a), [x1, y1] = proj(v, b);
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2 - Math.hypot(x1 - x0, y1 - y0) * lift;
  const L = Math.hypot(x1 - x0, y1 - y0) * 1.25;
  return <path d={`M${x0},${y0} Q${mx},${my} ${x1},${y1}`} fill="none" stroke={color} strokeWidth={4} strokeLinecap="round"
               strokeDasharray={dash ? '14 12' : `${L}`} strokeDashoffset={dash ? -u * 400 : L * (1 - u)}
               style={{filter: `drop-shadow(0 0 8px ${color})`}} opacity={dash ? Math.min(1, u * 3) : 1} />;
};

const Node: React.FC<{v: View; p: LL; o: number; label?: string; sub?: string; side?: 'l' | 'r' | 'b'; t: number}> = ({v, p, o, label, sub, side = 'r', t}) => {
  if (o <= 0.01) return null;
  const [x, y] = proj(v, p);
  const pulse = 1 + 0.25 * Math.sin(t * 5);
  const lx = side === 'r' ? x + 28 : side === 'l' ? x - 28 : x;
  const ly = side === 'b' ? y + 62 : y;
  const anchor = side === 'r' ? 'start' : side === 'l' ? 'end' : 'middle';
  return (
    <g opacity={o}>
      <circle cx={x} cy={y} r={22 * pulse} fill="#e3a94722" />
      <circle cx={x} cy={y} r={9} fill={C.gold} style={{filter: `drop-shadow(0 0 10px ${C.gold})`}} />
      {label && <text x={lx} y={ly - 6} textAnchor={anchor} fontFamily={mont} fontWeight={600} fontSize={34}
                      letterSpacing={4} fill={C.cream} style={{paintOrder: 'stroke'}} stroke="#03060e" strokeWidth={8}>{label}</text>}
      {sub && <text x={lx} y={ly + 34} textAnchor={anchor} fontFamily={garamond} fontStyle="italic" fontSize={32}
                    fill={C.gold} style={{paintOrder: 'stroke'}} stroke="#03060e" strokeWidth={8}>{sub}</text>}
    </g>
  );
};

export const MapScene: React.FC<{start: number; part: 1 | 2}> = ({start, part}) => {
  const t = useT(start);
  const V1a: View = {lat: 43.5, lon: 17, k: 21}, V1b: View = {lat: 47, lon: 12, k: 23}, V1z: View = {lat: 52.2, lon: 5, k: 70};
  const V2a: View = {lat: 47, lon: -12, k: 13}, V2b: View = {lat: 44, lon: -38, k: 11.5}, V2z: View = {lat: 41.5, lon: -71, k: 28};
  let v: View;
  if (part === 1) v = t < 28.55 ? lerpV(V1a, V1b, ramp(t, 25.45, 28.5, easeIO)) : lerpV(V1b, V1z, ramp(t, 28.55, 29.5, easeIO));
  else v = t < 33.0 ? lerpV(V2a, V2b, ramp(t, 31.3, 33.0, easeIO)) : lerpV(V2b, V2z, ramp(t, 33.0, 33.8, easeIO));
  const P = PLACES;
  const spread = ramp(t, 26.7, 28.3);
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 45%, #10213f 0%, #070e1e 60%, #03060e 100%)`}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        {Array.from({length: 19}, (_, i) => -90 + i * 10).map((lat) => (
          <path key={`la${lat}`} d={`M${proj(v, [lat, -180])[0]},${proj(v, [lat, 0])[1]} L${proj(v, [lat, 180])[0]},${proj(v, [lat, 0])[1]}`}
                stroke="#4fe3d6" strokeOpacity={0.07} strokeWidth={1.5} />
        ))}
        {Array.from({length: 37}, (_, i) => -180 + i * 10).map((lon) => (
          <path key={`lo${lon}`} d={`M${proj(v, [0, lon])[0]},${proj(v, [-80, lon])[1]} L${proj(v, [0, lon])[0]},${proj(v, [85, lon])[1]}`}
                stroke="#4fe3d6" strokeOpacity={0.07} strokeWidth={1.5} />
        ))}
        {LAND.map((pts, i) => <path key={i} d={pathOf(v, pts)} fill="#1b2a44" stroke={C.gold} strokeOpacity={0.55} strokeWidth={2} strokeLinejoin="round" />)}
        {SEAS.map((pts, i) => <path key={i} d={pathOf(v, pts)} fill="#0b1830" stroke={C.gold} strokeOpacity={0.4} strokeWidth={1.5} />)}
        {part === 1 && (
          <>
            <circle cx={proj(v, P.bari)[0]} cy={proj(v, P.bari)[1]} r={600 * spread} fill="url(#spread)" opacity={0.5 * (1 - ramp(t, 28.6, 29.3))} />
            <defs>
              <radialGradient id="spread"><stop offset="0" stopColor={C.gold} stopOpacity={0.35} /><stop offset="1" stopColor={C.gold} stopOpacity={0} /></radialGradient>
            </defs>
            <Arc v={v} a={P.myra} b={P.bari} u={ramp(t, 25.9, 26.7, easeIO)} />
            {[P.paris, P.rhine, P.england, P.lowCountries].map((q, i) => (
              <Arc key={i} v={v} a={P.bari} b={q} u={ramp(t, 26.9 + i * 0.25, 27.8 + i * 0.25, easeIO)} lift={0.18} />
            ))}
            <Node v={v} p={P.myra} o={ramp(t, 25.5, 25.9)} label="MYRA" sub="4th century" t={t} />
            <Node v={v} p={P.bari} o={ramp(t, 26.5, 26.9)} label="BARI" sub="relics, 1087" side="l" t={t} />
            {[P.paris, P.rhine, P.england].map((q, i) => <Node key={i} v={v} p={q} o={ramp(t, 27.6 + i * 0.25, 27.9 + i * 0.25)} t={t} />)}
            <Node v={v} p={P.lowCountries} o={ramp(t, 28.3, 28.6)} label="LOW COUNTRIES" side="r" t={t} />
          </>
        )}
        {part === 2 && (
          <>
            <Node v={v} p={P.lowCountries} o={1} label="NETHERLANDS" side="l" t={t} />
            <Arc v={v} a={P.lowCountries} b={P.newYork} u={ramp(t, 31.7, 32.9, easeIO)} lift={0.3} />
            <Node v={v} p={P.newYork} o={ramp(t, 32.6, 33.0)} label="NEW YORK" sub="early 1800s" side="b" t={t} />
          </>
        )}
      </svg>
      {part === 1 && (
        <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: 470, textAlign: 'center',
          opacity: window4(t, 27.2, 27.7, 28.6, 29.0)}}>
          <div style={{fontFamily: mont, fontWeight: 600, fontSize: 34, letterSpacing: 6, color: C.gold, textShadow: '0 2px 12px #000'}}>HIS FEAST SPREADS</div>
          <div style={{fontFamily: garamond, fontStyle: 'italic', fontSize: 38, color: C.cream, textShadow: '0 2px 12px #000'}}>Saint Nicholas’ Day · 6 December</div>
        </div>
      )}
      <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: 408, textAlign: 'center', fontFamily: mont,
        fontWeight: 600, fontSize: 24, letterSpacing: 5, color: C.cream, opacity: 0.6}}>ILLUSTRATIVE MAP · NOT TO SCALE</div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------ timeline (myth correction) --
const ENTRIES: [string, string, string?][] = [
  ['c. 300s', 'NICHOLAS, BISHOP OF MYRA'],
  ['1087', 'RELICS CARRIED TO BARI'],
  ['1600s', 'SINTERKLAAS IN THE NETHERLANDS'],
  ['1821–23', 'NEW YORK POEMS: SLEIGH, REINDEER'],
  ['1863', 'THOMAS NAST’S SANTA'],
  ['c. 1900', 'THE RED SUIT IS ALREADY COMMON'],
  ['1931', 'COCA-COLA ADS POPULARIZE THE IMAGE', 'key'],
];

export const TimelineScene: React.FC<{start: number}> = ({start}) => {
  const t = useT(start);
  const card = window4(t, 40.35, 40.7, 43.55, 43.95);
  const stamp = ramp(t, 41.95, 42.15);
  const y0 = 500, dy = 112, x0 = 150;
  const line = ramp(t, 43.7, 45.2, easeIO);
  return (
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 40%, #0f1e3a 0%, #060c1a 65%, #03060e 100%)'}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        {Array.from({length: 26}, (_, i) => (
          <line key={i} x1={0} x2={W} y1={i * 80 + ((t * 8) % 80)} y2={i * 80 + ((t * 8) % 80)} stroke="#4fe3d6" strokeOpacity={0.04} />
        ))}
        <line x1={x0} x2={x0} y1={y0 - 20} y2={y0 - 20 + (ENTRIES.length * dy) * line} stroke={C.gold} strokeWidth={3} strokeOpacity={0.7} />
      </svg>
      {ENTRIES.map(([d, txt, key], i) => {
        const o = ramp(t, 43.8 + i * 0.22, 44.2 + i * 0.22);
        const hi = key ? ramp(t, 45.5, 45.95) : 0;
        return (
          <div key={i} style={{position: 'absolute', left: x0 - 14, top: y0 + i * dy - 14, opacity: o, transform: `translateX(${(1 - o) * 30}px)`}}>
            <div style={{position: 'absolute', left: 0, top: 6, width: 28, height: 28, borderRadius: '50%', background: key ? C.gold : '#0b1830',
              border: `3px solid ${C.gold}`, boxShadow: hi ? `0 0 ${24 * hi}px ${C.gold}` : 'none'}} />
            <div style={{position: 'absolute', left: 56, top: -8, whiteSpace: 'nowrap'}}>
              <div style={{fontFamily: cinzel, fontWeight: 900, fontSize: 40, color: key ? C.gold : C.cream, letterSpacing: 2}}>{d}</div>
              <div style={{fontFamily: mont, fontWeight: 600, fontSize: 25, letterSpacing: 3, color: C.cream, opacity: 0.85, marginTop: 2}}>{txt}</div>
            </div>
          </div>
        );
      })}
      <div style={{position: 'absolute', left: x0 + 42, top: y0 + 6 * dy + 92, opacity: ramp(t, 45.6, 46.1), fontFamily: garamond,
        fontStyle: 'italic', fontSize: 36, color: C.gold}}>popularized — not invented</div>
      {card > 0.01 && (
        <div style={{position: 'absolute', left: 150, right: 230, top: 640, height: 400, opacity: card, transform: `scale(${0.96 + 0.04 * card})`,
          background: 'rgba(8,14,28,.94)', border: `2px solid ${C.gold}66`, borderRadius: 18, boxShadow: '0 20px 60px rgba(0,0,0,.6)',
          display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
          <div style={{fontFamily: mont, fontWeight: 600, fontSize: 30, letterSpacing: 10, color: C.gold}}>THE MYTH</div>
          <div style={{fontFamily: garamond, fontStyle: 'italic', fontSize: 50, color: C.cream, textAlign: 'center', padding: '18px 40px 0', lineHeight: 1.15}}>
            “Coca-Cola invented Santa Claus.”</div>
          <div style={{position: 'absolute', right: 30, bottom: 34, transform: `rotate(-9deg) scale(${2 - stamp})`, opacity: stamp,
            border: `5px solid ${C.crimsonHot}`, borderRadius: 10, padding: '6px 22px', fontFamily: mont, fontWeight: 900, fontSize: 52,
            letterSpacing: 8, color: C.crimsonHot}}>FALSE</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

// -------------------------------------------------------------------- ink on the book --
const pageBox = (shot: string, t: number) => {
  const fr = plateAt(shot, t);
  if (!fr || !fr.page0) return null;
  const ps = [fr.page0, fr.page1, fr.page2, fr.page3] as P3[];
  const xs = ps.map((p) => p[0]), ys = ps.map((p) => p[1]);
  return {x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), ps};
};

// s10: a team of ink reindeer and the sleigh lift off the page and fly up out of frame
export const InkLift: React.FC<{start: number}> = ({start}) => {
  const t = useT(start);
  const b = pageBox('s10_book', t);
  if (!b) return null;
  const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2;
  const u = interpolate(t, [34.3, 36.5], [0, 1], {...clamp, easing: Easing_inOut});
  const appear = ramp(t, 33.75, 34.3);
  const x = cx - 80 - u * 420, y = cy - 30 - u * 820;
  const s = 0.35 + u * 0.65;
  const ink = '#f3e7cc';
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        <g transform={`translate(${x},${y}) rotate(-14) scale(${s})`} opacity={appear} style={{filter: `drop-shadow(0 0 10px ${C.gold})`}}>
          {[0, 1, 2, 3].map((p) => [0, 1].map((q) => (
            <g key={`${p}${q}`} transform={`translate(${160 + p * 105 + q * 14},${-14 + q * 12 - p * 6})`}>
              <Reindeer fill="none" stroke={ink} sw={2.2} phase={t * 10 + p + q * 1.7} />
            </g>
          )))}
          <Sleigh fill="none" stroke={ink} sw={2.2} />
        </g>
      </svg>
      <PlaceLabel start={start} a={33.7} b={36.2} kicker="NEW YORK · 1820s" line="poems give him a sleigh and reindeer" />
    </AbsoluteFill>
  );
};
const Easing_inOut = easeIO;

// s11: on the page, the 1823 sleigh is drawn, then a Nast-style figure appears and takes on colour
export const InkPage: React.FC<{start: number}> = ({start}) => {
  const t = useT(start);
  const b = pageBox('s11_page', t);
  if (!b) return null;
  // draw inside the part of the page that is on screen and inside the safe area
  const vx0 = Math.max(b.x0, SAFE.left + 20), vx1 = Math.min(b.x1, SAFE.right - 20);
  const vy0 = Math.max(b.y0, SAFE.top + 330), vy1 = Math.min(b.y1, SAFE.bottom - 330);
  const w = vx1 - vx0, h = vy1 - vy0;
  const ink = '#2a1a10';
  const draw1 = ramp(t, 36.55, 37.6, easeIO);
  const draw2 = ramp(t, 37.9, 38.9, easeIO);
  const colour = ramp(t, 38.9, 39.6);
  const L = 1400;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        <g transform={`translate(${vx0},${vy0 + h * 0.18}) scale(${(w * 0.46) / 140})`}>
          <g strokeDasharray={L} strokeDashoffset={L * (1 - draw1)}>
            <Sleigh fill="none" stroke={ink} sw={1.8} />
            <g transform="translate(-10,-38) scale(0.55)">
              {[0, 1, 2, 3].map((p) => <g key={p} transform={`translate(${240 + p * 30},${-p * 10})`}><Reindeer fill="none" stroke={ink} sw={3} phase={p} /></g>)}
            </g>
          </g>
        </g>
        <g transform={`translate(${vx0 + w * 0.56},${vy0}) scale(${Math.min(h * 0.95 / 140, w * 0.42 / 100)})`}>
          <g strokeDasharray={L} strokeDashoffset={L * (1 - draw2)}>
            <SantaBody fill="none" stroke={ink} sw={1.6} />
          </g>
          <g opacity={colour}>
            <SantaBody fill="rgba(239,229,207,0.9)" stroke={ink} sw={1.6} suit="#a3262c" />
          </g>
        </g>
      </svg>
      <PlaceLabel start={start} a={36.5} b={38.3} kicker="1823" line="“A Visit from St. Nicholas”" />
      <PlaceLabel start={start} a={38.5} b={40.15} kicker="1863 · THOMAS NAST" line="Harper’s Weekly illustrations" />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------------ labels --
export const PlaceLabel: React.FC<{start: number; a: number; b: number; kicker: string; line?: string; sub?: string; top?: number}> = ({start, a, b, kicker, line, sub, top = 440}) => {
  const t = useT(start);
  const o = window4(t, a, a + 0.45, b - 0.35, b);
  if (o < 0.01) return null;
  return (
    <div style={{position: 'absolute', left: SAFE.left + 16, top, opacity: o, transform: `translateY(${(1 - o) * 12}px)`}}>
      <div style={{width: 64 * o, height: 2, background: C.gold, marginBottom: 12}} />
      <div style={{fontFamily: mont, fontWeight: 600, fontSize: 30, letterSpacing: 7, color: C.gold, textShadow: '0 2px 12px rgba(0,0,0,.95)'}}>{kicker}</div>
      {line && <div style={{fontFamily: garamond, fontStyle: 'italic', fontSize: 42, color: C.cream, marginTop: 4, textShadow: '0 2px 12px rgba(0,0,0,.95)'}}>{line}</div>}
      {sub && <div style={{fontFamily: mont, fontWeight: 600, fontSize: 22, letterSpacing: 4, color: C.cream, opacity: 0.7, marginTop: 6}}>{sub}</div>}
    </div>
  );
};

export const LegendTag: React.FC<{start: number; a: number; b: number}> = ({start, a, b}) => {
  const t = useT(start);
  const o = window4(t, a, a + 0.5, b - 0.4, b);
  return (
    <div style={{position: 'absolute', left: SAFE.left, width: SAFE.right - SAFE.left, top: 430, textAlign: 'center', opacity: o}}>
      <div style={{display: 'inline-block', padding: '8px 22px', border: `1.5px solid ${C.gold}88`, borderRadius: 8, background: 'rgba(3,6,14,.55)',
        fontFamily: mont, fontWeight: 600, fontSize: 24, letterSpacing: 6, color: C.gold}}>LEGEND · STYLIZED RECONSTRUCTION</div>
    </div>
  );
};

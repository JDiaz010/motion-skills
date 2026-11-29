import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, Easing} from 'remotion';
import {C, cinzel, garamond, mont, stutter, rand, CONTENT_TOP} from '../theme';
import {Stage, Kicker, Sub, Badge, Stamp, Vignette, clamp, useSpring} from './ui';
import {BurningCity, Hall, SerapeumNight, HarborGolden, Workshop, FutureCity} from './env';
import {Facade, Scroll, Flame, Coin, Swords} from './art';
import {MapStage, Pin, Route, Region, MapText, FireMark} from '../map/MapStage';
import {arc, polyPath, P, PLACES, PTOLEMAIC, ROMAN} from '../map/geo';

const Center: React.FC<{children: React.ReactNode; y?: number}> = ({children, y = 560}) => (
  <div style={{position: 'absolute', left: 540, top: y, transform: 'translate(-50%,-50%)'}}>{children}</div>
);
const glow = (c: string, a = 0.35) => `radial-gradient(ellipse at 50% 62%, ${c}${Math.round(a * 255).toString(16).padStart(2, '0')} 0%, transparent 60%)`;

// 1 — HOOK: the harbor burning at night (hook text is in the title box from frame 0)
export const Hook: React.FC = () => (
  <Stage full bg="#07060c"><BurningCity /></Stage>
);

// 2 — MAP: wide Mediterranean → zoom on Alexandria
export const MapIntro: React.FC = () => (
  <Stage full bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 18, lat: 36.5, z: 0.95}, {f: 55, lng: 29.4, lat: 31.4, z: 2.3}]}>
      {(c) => (
        <>
          <MapText ctx={c} at={[18, 34.2]} start={0} text="MARE NOSTRUM" size={38} italic spacing={10} color="#8a7a5c" />
          <Pin ctx={c} at="Rome" start={4} label="Rome" />
          <Pin ctx={c} at="Athens" start={8} label="Athens" />
          <Pin ctx={c} at="Alexandria" start={14} label="Alexandria" big side="b" />
        </>
      )}
    </MapStage>
  </Stage>
);

// 3 — "They're wrong." the fire scene freezes, drains of colour, stamped
export const Wrong: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Stage full bg="#07060c">
      <BurningCity desat={interpolate(f, [0, 6], [0.2, 0.85], clamp)} />
      <div style={{position: 'absolute', left: 0, top: CONTENT_TOP, width: 1080, height: 1000}}><Stamp text="WRONG" delay={1} y={420} /></div>
    </Stage>
  );
};

// 4 — "And that's worse." facade crumbles to dust
export const Worse: React.FC = () => {
  const f = useCurrentFrame();
  const r = rand(4);
  const dust = Array.from({length: 46}, () => [r() * 900 + 90, r() * 300 + 520, r() * 6 + 3, r()]);
  return (
    <Stage bg="#0d0a07">
      <Center y={560}>
        <Facade w={820} color="#8a7650" stroke="#2a1c0e" fallen={(i) => interpolate(f, [6 + i * 4, 22 + i * 4], [0, 1], {...clamp, easing: Easing.in(Easing.quad)})} />
      </Center>
      {dust.map(([x, y, s, k], i) => (
        <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 9 + i) * 10, top: y - f * (0.6 + k), width: s, height: s, borderRadius: s, background: C.parch, opacity: interpolate(f, [8, 20, 44], [0, 0.5, 0], clamp) * k}} />
      ))}
    </Stage>
  );
};

// 5 — Founded c. 300 BC: Ptolemaic Egypt
export const Founded: React.FC = () => (
  <Stage full bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 31, lat: 29.2, z: 1.9}, {f: 60, lng: 31, lat: 29.6, z: 2.1}]}>
      {(c) => (
        <>
          <Region ctx={c} d={polyPath(PTOLEMAIC)} start={0} color={C.goldDeep} opacity={0.55} />
          <MapText ctx={c} at={[30.6, 27.3]} start={6} text="PTOLEMAIC EGYPT" size={38} color={C.ink} spacing={6} />
          <Pin ctx={c} at="Alexandria" start={2} label="Alexandria" big side="t" />
          <Pin ctx={c} at="Memphis" start={10} label="Memphis" side="r" />
        </>
      )}
    </MapStage>
  </Stage>
);

// 6 — Hundreds of thousands of scrolls: the great hall fills
export const Shelves: React.FC = () => {
  const f = useCurrentFrame();
  return <Stage full bg="#1c140d"><Hall fill={interpolate(f, [0, 70], [0.15, 1], clamp)} /></Stage>;
};

// 7 — knowledge of the ancient world flowing into Alexandria
export const Knowledge: React.FC = () => {
  const src = ['Rome', 'Athens', 'Pergamon', 'Rhodes', 'Carthage', 'Antioch', 'Babylon', 'Massilia'];
  return (
    <Stage full bg={C.sea}>
      <MapStage cam={[{f: 0, lng: 24, lat: 35.8, z: 0.9}, {f: 64, lng: 24, lat: 35.3, z: 0.98}]}>
        {(c) => (
          <>
            {src.map((s, i) => (
              <React.Fragment key={s}>
                <Route ctx={c} d={arc(PLACES[s], PLACES.Alexandria, 40, i % 2 ? 0.14 : -0.14)} start={i * 3} dur={22} width={4} />
                <Pin ctx={c} at={s} start={i * 3} label={s} side={['Carthage', 'Massilia', 'Rome'].includes(s) ? 't' : s === 'Babylon' ? 'b' : 'r'} />
              </React.Fragment>
            ))}
            <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" big side="b" color={C.goldDeep} />
          </>
        )}
      </MapStage>
    </Stage>
  );
};

// 8 — Caesar's fire, 48 BC
export const Caesar: React.FC = () => (
  <Stage full bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 21, lat: 36, z: 1.05}, {f: 50, lng: 26.5, lat: 33, z: 1.5}]}>
      {(c) => (
        <>
          <Pin ctx={c} at="Rome" start={0} label="Rome" side="t" />
          <Route ctx={c} d={arc(PLACES.Rome, PLACES.Alexandria, 50, 0.1)} start={2} dur={26} color={C.blood} width={6} dashed />
          <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" side="b" />
          <FireMark ctx={c} at={PLACES.Alexandria} start={28} scale={1.1} />
        </>
      )}
    </MapStage>
  </Stage>
);

// 9 — damaged, not destroyed
export const Damaged: React.FC = () => {
  const f = useCurrentFrame();
  const burn = interpolate(f, [0, 22], [0, 0.42], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.fire, 0.22)}} />
      <Center y={480}><div style={{transform: 'rotate(-6deg)'}}><Scroll w={900} burnt={burn} /></div></Center>
      <div style={{position: 'absolute', left: 680, top: 290, opacity: interpolate(f, [0, 6, 22, 30], [0, 1, 1, 0], clamp)}}><Flame size={170} t={f} /></div>
    </Stage>
  );
};

// 10 — the real killer: the hall, emptied and dark
export const RealKiller: React.FC = () => <Stage full bg="#0a0806"><Hall decay={0.7} /></Stage>;

// 11 — centuries of neglect / lost funding / war, over the decaying hall
export const Causes: React.FC = () => {
  const f = useCurrentFrame();
  const s = stutter(f);
  const prog = interpolate(f, [0, 100], [0, 1], clamp);
  const items: [number, string, React.ReactNode][] = [
    [0, 'CENTURIES OF NEGLECT', <Scroll key="s" w={150} color="#7d6a49" />],
    [49, 'LOST FUNDING', <Coin key="c" size={100} />],
    [86, 'WAR', <Swords key="w" size={120} />],
  ];
  return (
    <Stage full bg={C.bg}>
      <Hall decay={interpolate(f, [0, 100], [0.4, 1], clamp)} scholars={false} />
      <div style={{position: 'absolute', left: 0, top: CONTENT_TOP, width: 1080, height: 1000}}>
        <div style={{position: 'absolute', left: 90, right: 90, top: 150, height: 8, background: '#3a2c1a'}} />
        <div style={{position: 'absolute', left: 90, width: 900 * prog, top: 150, height: 8, background: C.gold}} />
        <div style={{position: 'absolute', left: 60, top: 182, fontFamily: cinzel, fontWeight: 900, fontSize: 40, color: C.parch, textShadow: '0 3px 10px #000'}}>300 BC</div>
        <div style={{position: 'absolute', right: 60, top: 182, fontFamily: cinzel, fontWeight: 900, fontSize: 40, color: C.parch, textShadow: '0 3px 10px #000'}}>391 AD</div>
        <div style={{position: 'absolute', left: 90 + 900 * 0.37 - 4, top: 132, width: 8, height: 44, background: C.blood}} />
        <div style={{position: 'absolute', left: 90 + 900 * 0.37 - 80, top: 90, width: 160, textAlign: 'center', fontFamily: cinzel, fontWeight: 700, fontSize: 30, color: C.fireHot, textShadow: '0 3px 10px #000'}}>48 BC</div>
        {items.map(([at, label, icon], i) => {
          const p = interpolate(s, [at, at + 8], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.8))});
          const active = f >= at && (i === items.length - 1 || f < items[i + 1][0]);
          return (
            <div key={label} style={{position: 'absolute', left: 90, right: 90, top: 290 + i * 200, height: 170, display: 'flex', alignItems: 'center', gap: 34, padding: '0 34px',
              background: active ? 'rgba(234,219,184,.96)' : 'rgba(30,22,14,.85)', border: `4px solid ${active ? C.ink : '#4a3a24'}`, borderRadius: 14, transform: `translateX(${(1 - p) * -120}px) scale(${active ? 1.03 : 0.97})`, opacity: p,
              boxShadow: active ? '0 16px 40px rgba(0,0,0,.6)' : 'none'}}>
              <div style={{width: 160, display: 'flex', justifyContent: 'center', filter: active ? 'none' : 'grayscale(1) brightness(.6)'}}>{icon}</div>
              <div style={{fontFamily: cinzel, fontWeight: 900, fontSize: label.length > 12 ? 48 : 66, color: active ? C.ink : C.dim, letterSpacing: 2}}>{label}</div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

// 12 — the Serapeum falls by night, 391 AD
export const Fell: React.FC = () => <Stage full bg="#05060d"><SerapeumNight /></Stage>;

// 13 — golden-hour harbor with the Pharos: what was already happening
export const AlreadyHere: React.FC = () => <Stage full bg="#2e2340"><HarborGolden /></Stage>;

// 14 — Eratosthenes measures the Earth
export const Eratosthenes: React.FC = () => {
  const f = useCurrentFrame();
  const s = stutter(f);
  const R = 290, cx = 540, cy = 620;
  const aA = -90 + 7.2 / 2 - 4, aS = -90 - 7.2 / 2 - 4; // degrees on circle (exaggerated spacing below)
  const k = 4; // exaggerate the angle for readability
  const posA = [cx + R * Math.cos(((-90 + 7.2 * k / 2) * Math.PI) / 180), cy + R * Math.sin(((-90 + 7.2 * k / 2) * Math.PI) / 180)];
  const posS = [cx + R * Math.cos(((-90 - 7.2 * k / 2) * Math.PI) / 180), cy + R * Math.sin(((-90 - 7.2 * k / 2) * Math.PI) / 180)];
  const rays = interpolate(s, [0, 14], [0, 1], clamp);
  const ang = interpolate(s, [22, 34], [0, 1], clamp);
  const ring = interpolate(s, [40, 70], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  void aA; void aS;
  return (
    <Stage bg={C.bg}>
      <svg width={1080} height={1000} style={{position: 'absolute', inset: 0}}>
        {/* sun rays (parallel) */}
        {Array.from({length: 7}).map((_, i) => (
          <line key={i} x1={posS[0] - 150 + i * 60} y1={0} x2={posS[0] - 150 + i * 60} y2={260 * rays} stroke={C.gold} strokeWidth={4} strokeDasharray="12 10" opacity={0.85} />
        ))}
        <circle cx={cx} cy={cy} r={R} fill="#2a2115" stroke={C.parch} strokeWidth={5} />
        <circle cx={cx} cy={cy} r={R} fill="none" stroke={C.gold} strokeWidth={10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - ring} transform={`rotate(-90 ${cx} ${cy})`} />
        {/* radii to centre */}
        <line x1={cx} y1={cy} x2={posA[0]} y2={posA[1]} stroke={C.parch} strokeWidth={3} opacity={ang} />
        <line x1={cx} y1={cy} x2={posS[0]} y2={posS[1]} stroke={C.parch} strokeWidth={3} opacity={ang} />
        <path d={`M ${cx + 70 * Math.cos(((-90 - 7.2 * k / 2) * Math.PI) / 180)} ${cy + 70 * Math.sin(((-90 - 7.2 * k / 2) * Math.PI) / 180)} A 70 70 0 0 1 ${cx + 70 * Math.cos(((-90 + 7.2 * k / 2) * Math.PI) / 180)} ${cy + 70 * Math.sin(((-90 + 7.2 * k / 2) * Math.PI) / 180)}`} fill="none" stroke={C.gold} strokeWidth={5} opacity={ang} />
        <text x={cx} y={cy - 90} textAnchor="middle" fontFamily={cinzel} fontWeight={900} fontSize={44} fill={C.gold} opacity={ang}>7.2°</text>
        {/* stick + shadow at Alexandria */}
        <g transform={`translate(${posA[0]} ${posA[1]}) rotate(${7.2 * k / 2})`}>
          <rect x={-4} y={-60} width={8} height={60} fill={C.cream} />
          <polygon points={`4,-60 4,0 ${4 + 26 * rays},0`} fill="#000" opacity={0.55} />
        </g>
        <circle cx={posA[0]} cy={posA[1]} r={10} fill={C.blood} stroke={C.cream} strokeWidth={3} />
        <circle cx={posS[0]} cy={posS[1]} r={10} fill={C.blood} stroke={C.cream} strokeWidth={3} />
        <text x={posA[0] + 24} y={posA[1] - 4} fontFamily={cinzel} fontWeight={900} fontSize={32} fill={C.cream}>Alexandria</text>
        <text x={posS[0] - 24} y={posS[1] - 4} textAnchor="end" fontFamily={cinzel} fontWeight={900} fontSize={32} fill={C.cream}>Syene</text>
      </svg>
      <Badge text="≈ 40,000 KM" delay={44} y={900} size={70} />
      <Vignette />
    </Stage>
  );
};

// 15 — Hero's aeolipile, spinning on his workbench
export const Hero: React.FC = () => {
  const f = useCurrentFrame();
  const spin = interpolate(f, [0, 131], [0, 1], clamp);
  const ang = f * 14 * Math.min(1, 0.2 + spin * 2);
  const zoom = interpolate(f, [57, 63], [1, 1.12], {...clamp, easing: Easing.out(Easing.cubic)});
  const cosA = Math.cos((ang * Math.PI) / 180);
  return (
    <Stage full bg="#3a2a1b">
      <Workshop />
      <div style={{position: 'absolute', left: 540, top: 820, transform: `translate(-50%,-50%) scale(${zoom * 0.95})`}}>
        <svg width={700} height={700} viewBox="-350 -350 700 700" style={{overflow: 'visible'}}>
          {Array.from({length: 10}, (_, i) => {
            const t = ((f * 1.4 + i * 9) % 60) / 60;
            const side = i % 2 ? 1 : -1;
            return <circle key={i} cx={side * (150 + t * 170) * (cosA > 0 ? 1 : 0.6)} cy={-60 + (side * 40 - t * 120) * 0.5} r={16 + t * 40} fill={C.cream} opacity={(1 - t) * 0.45 * spin} />;
          })}
          <rect x={-150} y={-60} width={14} height={260} fill={C.goldDeep} stroke={C.ink} strokeWidth={3} />
          <rect x={136} y={-60} width={14} height={260} fill={C.goldDeep} stroke={C.ink} strokeWidth={3} />
          <g transform="translate(0 -60)">
            <circle r={120} fill={C.gold} stroke={C.ink} strokeWidth={5} />
            <ellipse rx={120 * Math.abs(cosA)} ry={120} fill="none" stroke={C.goldDeep} strokeWidth={4} />
            <ellipse rx={120} ry={30} fill="none" stroke={C.goldDeep} strokeWidth={3} opacity={0.6} />
            <g transform={`scale(${cosA} 1)`}>
              <path d="M 118 0 L 170 0 L 170 -40" fill="none" stroke={C.ink} strokeWidth={20} strokeLinecap="round" />
              <path d="M 118 0 L 170 0 L 170 -40" fill="none" stroke={C.gold} strokeWidth={12} strokeLinecap="round" />
              <path d="M -118 0 L -170 0 L -170 40" fill="none" stroke={C.ink} strokeWidth={20} strokeLinecap="round" />
              <path d="M -118 0 L -170 0 L -170 40" fill="none" stroke={C.gold} strokeWidth={12} strokeLinecap="round" />
            </g>
            <ellipse cx={-40} cy={-50} rx={30} ry={18} fill="#fff" opacity={0.35} />
          </g>
          <path d="M -210 200 L 210 200 L 180 320 L -180 320 Z" fill="#5a4428" stroke={C.ink} strokeWidth={5} />
          <rect x={-230} y={186} width={460} height={24} fill={C.landDark} stroke={C.ink} strokeWidth={4} />
        </svg>
        {[-120, 0, 120].map((x, i) => (
          <div key={i} style={{position: 'absolute', left: 350 + x - 60, top: 630}}><Flame size={120} t={f + i * 5} seed={i} /></div>
        ))}
      </div>
    </Stage>
  );
};

// 16 — imagine it survived: history branches
export const Branch: React.FC = () => {
  const f = useCurrentFrame();
  const a = interpolate(f, [0, 40], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const b = interpolate(f, [46, 90], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  return (
    <Stage bg={C.bg}>
      <svg width={1080} height={1000} style={{position: 'absolute', inset: 0}}>
        <path d="M 90 760 L 400 760" stroke={C.parch} strokeWidth={10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - a} fill="none" />
        <path d="M 400 760 C 560 760 700 770 990 780" stroke="#5a4a34" strokeWidth={10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - a} fill="none" />
        <path d="M 400 760 C 520 760 600 400 990 330" stroke={C.gold} strokeWidth={14} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - b} fill="none" />
        <circle cx={400} cy={760} r={18} fill={C.blood} stroke={C.cream} strokeWidth={4} opacity={a} />
        <text x={400} y={830} textAnchor="middle" fontFamily={cinzel} fontWeight={900} fontSize={36} fill={C.parch} opacity={a}>ALEXANDRIA</text>
        <text x={990} y={830} textAnchor="end" fontFamily={garamond} fontStyle="italic" fontSize={40} fill="#8a7a60" opacity={a}>what happened</text>
        <text x={990} y={300} textAnchor="end" fontFamily={cinzel} fontWeight={900} fontSize={44} fill={C.gold} opacity={b}>WHAT IF IT SURVIVED?</text>
      </svg>
      <Vignette />
    </Stage>
  );
};

// 17 — steam power 1,500 years early
export const Early: React.FC = () => {
  const f = useCurrentFrame();
  const s = stutter(f);
  const bar = interpolate(s, [10, 48], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const n = Math.round(interpolate(f, [44, 80], [0, 1500], {...clamp, easing: Easing.out(Easing.cubic)}));
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.gold, 0.14)}} />
      <div style={{position: 'absolute', left: 120, top: 520, width: 840 * bar, height: 16, background: C.gold}} />
      <div style={{position: 'absolute', left: 104, top: 480, width: 32, height: 96, background: C.cream}} />
      <div style={{position: 'absolute', left: 944, top: 480, width: 32, height: 96, background: C.cream, opacity: bar > 0.98 ? 1 : 0}} />
      <div style={{position: 'absolute', left: 40, top: 610, width: 180, textAlign: 'center', fontFamily: cinzel, fontWeight: 900, fontSize: 34, color: C.parch}}>HERO<br />1st c. AD</div>
      <div style={{position: 'absolute', left: 860, top: 610, width: 200, textAlign: 'center', fontFamily: cinzel, fontWeight: 900, fontSize: 34, color: C.parch, opacity: bar > 0.98 ? 1 : 0}}>STEAM ENGINES<br />1700s</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center', fontFamily: mont, fontWeight: 900, fontSize: 170, color: C.gold, opacity: f > 44 ? 1 : 0, textShadow: '0 10px 30px #000'}}>
        {n.toLocaleString('en-US')}
      </div>
      <Vignette />
    </Stage>
  );
};

// 18 — industrial revolution in the Roman Empire
export const Industrial: React.FC = () => {
  const cities = ['Rome', 'Alexandria', 'Athens', 'Carthage', 'Antioch', 'Byzantium', 'Massilia', 'Syracuse'];
  const links: [string, string][] = [['Massilia', 'Rome'], ['Rome', 'Syracuse'], ['Syracuse', 'Carthage'], ['Rome', 'Athens'], ['Athens', 'Byzantium'], ['Byzantium', 'Antioch'], ['Antioch', 'Alexandria'], ['Athens', 'Alexandria']];
  return (
    <Stage full bg={C.sea}>
      <MapStage cam={[{f: 0, lng: 17, lat: 39, z: 0.8}, {f: 90, lng: 19, lat: 38, z: 0.92}]}>
        {(c) => (
          <>
            <Region ctx={c} d={polyPath(ROMAN)} start={0} color={C.blood} opacity={0.45} />
            <MapText ctx={c} at={[12, 46.5]} start={8} text="IMPERIUM ROMANUM" size={44} color={C.cream} spacing={8} />
            {links.map(([a, b], i) => <Route key={i} ctx={c} d={arc(PLACES[a], PLACES[b], 24, 0.05)} start={14 + i * 4} dur={14} color={C.ink} width={5} dashed />)}
            {cities.map((s, i) => <Factory key={s} c={c} at={PLACES[s]} start={8 + i * 4} />)}
          </>
        )}
      </MapStage>
    </Stage>
  );
};

const Factory: React.FC<{c: any; at: [number, number]; start: number}> = ({c, at, start}) => {
  const [x, y] = P(...at);
  const t = interpolate(c.s, [start, start + 6], [0, 1], {...clamp, easing: Easing.out(Easing.back(2))});
  if (t <= 0) return null;
  const k = (1.1 * t) / c.z;
  return (
    <g transform={`translate(${x} ${y}) scale(${k})`}>
      {[0, 1, 2].map((i) => {
        const tt = ((c.f + i * 12) % 36) / 36;
        return <circle key={i} cx={14 + tt * 18} cy={-52 - tt * 50} r={8 + tt * 14} fill="#5d5548" opacity={(1 - tt) * 0.8} />;
      })}
      <path d="M -26 0 L -26 -22 L -12 -32 L -12 -22 L 2 -32 L 2 -22 L 10 -22 L 10 -50 L 20 -50 L 20 0 Z" fill={C.ink} stroke={C.cream} strokeWidth={2.5} />
    </g>
  );
};

// 19 — 1,000 years ahead? Alexandria that never fell
export const Ahead: React.FC = () => <Stage full bg="#140f24"><FutureCity /></Stage>;

// 20 — or changed nothing?
export const Nothing: React.FC = () => (
  <Stage full bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 22, lat: 35.5, z: 1.1}, {f: 63, lng: 20, lat: 36.5, z: 0.92}]} dimLand={0.3}>
      {(c) => <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" big side="b" />}
    </MapStage>
  </Stage>
);

// 21 — CTA: comment bubble + arrow
export const CTA: React.FC = () => {
  const f = useCurrentFrame();
  const bob = Math.abs(Math.sin(f / 6)) * 30;
  const p = useSpring(0, 11);
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.gold, 0.2)}} />
      <div style={{position: 'absolute', left: 540, top: 330, transform: `translate(-50%,-50%) scale(${p})`}}>
        <svg width={520} height={400} viewBox="0 0 260 200">
          <path d="M 20 20 H 240 Q 250 20 250 30 V 140 Q 250 150 240 150 H 110 L 70 190 L 76 150 H 20 Q 10 150 10 140 V 30 Q 10 20 20 20 Z" fill={C.parchLight} stroke={C.ink} strokeWidth={5} />
          {[0, 1, 2].map((i) => <circle key={i} cx={90 + i * 40} cy={85} r={14} fill={C.ink} opacity={0.35 + 0.65 * (Math.floor(f / 6) % 3 === i ? 1 : 0)} />)}
        </svg>
      </div>
      <svg width={180} height={220} viewBox="0 0 100 120" style={{position: 'absolute', left: 450, top: 620 + bob}}>
        <path d="M 35 0 L 65 0 L 65 60 L 92 60 L 50 115 L 8 60 L 35 60 Z" fill={C.gold} stroke={C.ink} strokeWidth={4} />
      </svg>
    </Stage>
  );
};


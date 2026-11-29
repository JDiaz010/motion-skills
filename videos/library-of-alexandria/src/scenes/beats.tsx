import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, Easing} from 'remotion';
import {C, cinzel, garamond, mont, stutter, rand} from '../theme';
import {Stage, Kicker, Sub, Badge, Stamp, Vignette, clamp, useSpring} from './ui';
import {Facade, Scroll, Flame, Coin, Swords} from './art';
import {MapStage, Pin, Route, Region, MapText, FireMark} from '../map/MapStage';
import {arc, polyPath, P, PLACES, PTOLEMAIC, ROMAN} from '../map/geo';

const Center: React.FC<{children: React.ReactNode; y?: number}> = ({children, y = 560}) => (
  <div style={{position: 'absolute', left: 540, top: y, transform: 'translate(-50%,-50%)'}}>{children}</div>
);
const glow = (c: string, a = 0.35) => `radial-gradient(ellipse at 50% 62%, ${c}${Math.round(a * 255).toString(16).padStart(2, '0')} 0%, transparent 60%)`;

// 1 — HOOK: library + flames, "ONE FIRE?" up on frame 1
export const Hook: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.fire, 0.45)}} />
      <Center y={600}><Facade w={780} /></Center>
      {[-300, -150, 0, 150, 300].map((x, i) => (
        <div key={i} style={{position: 'absolute', left: 540 + x - 90, top: 690 - (i % 2) * 40}}><Flame size={180 + (i % 3) * 30} t={f + i * 7} seed={i} /></div>
      ))}
      <Kicker text="THE LIBRARY OF" y={60} size={46} color={C.parch} />
      <Kicker text="ALEXANDRIA" y={112} size={92} color={C.cream} />
      <Vignette />
    </Stage>
  );
};

// 2 — MAP: wide Mediterranean → zoom on Alexandria
export const MapIntro: React.FC = () => (
  <Stage bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 18, lat: 37, z: 0.95}, {f: 55, lng: 29.2, lat: 31.6, z: 2.4}]}>
      {(c) => (
        <>
          <MapText ctx={c} at={[18, 34.2]} start={0} text="MARE NOSTRUM" size={38} italic spacing={10} color="#6f6a5c" />
          <Pin ctx={c} at="Rome" start={4} label="Rome" />
          <Pin ctx={c} at="Athens" start={8} label="Athens" />
          <Pin ctx={c} at="Alexandria" start={14} label="Alexandria" big side="b" />
        </>
      )}
    </MapStage>
    <Vignette />
  </Stage>
);

// 3 — "They're wrong."
export const Wrong: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.fire, 0.25)}} />
      <Center y={600}><div style={{filter: 'grayscale(.6) brightness(.7)'}}><Facade w={720} /></div></Center>
      <div style={{position: 'absolute', left: 450, top: 640, opacity: 0.7}}><Flame size={180} t={f} /></div>
      <Kicker text="ONE FIRE?" y={70} size={88} color={C.parch} />
      <Stamp text="WRONG" delay={1} y={560} />
      <Vignette />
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
      <Center y={600}>
        <Facade w={720} color="#8a7650" stroke="#2a1c0e" fallen={(i) => interpolate(f, [6 + i * 4, 22 + i * 4], [0, 1], {...clamp, easing: Easing.in(Easing.quad)})} />
      </Center>
      {dust.map(([x, y, s, k], i) => (
        <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 9 + i) * 10, top: y - f * (0.6 + k), width: s, height: s, borderRadius: s, background: C.parch, opacity: interpolate(f, [8, 20, 44], [0, 0.5, 0], clamp) * k}} />
      ))}
      <Kicker text="IT'S WORSE." y={110} size={104} color={C.cream} delay={2} />
      <Vignette />
    </Stage>
  );
};

// 5 — Founded c. 300 BC: Ptolemaic Egypt
export const Founded: React.FC = () => (
  <Stage bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 31, lat: 29.5, z: 1.9}, {f: 60, lng: 31, lat: 30, z: 2.15}]}>
      {(c) => (
        <>
          <Region ctx={c} d={polyPath(PTOLEMAIC)} start={0} color={C.goldDeep} opacity={0.55} />
          <MapText ctx={c} at={[30.5, 27.3]} start={6} text="PTOLEMAIC EGYPT" size={36} color={C.ink} spacing={6} />
          <Pin ctx={c} at="Alexandria" start={2} label="Alexandria" big side="t" />
          <Pin ctx={c} at="Memphis" start={10} label="Memphis" side="r" />
        </>
      )}
    </MapStage>
    <Kicker text="FOUNDED" y={60} size={56} />
    <Badge text="c. 300 BC" delay={10} y={860} size={84} />
    <Vignette />
  </Stage>
);

// 6 — Hundreds of thousands of scrolls: shelves fill up
export const Shelves: React.FC = () => {
  const f = useCurrentFrame();
  const rows = 7, cols = 6;
  const n = Math.floor(interpolate(f, [0, 80], [0, rows * cols], clamp));
  const zoomOut = interpolate(f, [70, 100], [1, 0.82], {...clamp, easing: Easing.inOut(Easing.cubic)});
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.gold, 0.16)}} />
      <div style={{position: 'absolute', left: 540, top: 590, transform: `translate(-50%,-50%) scale(${zoomOut})`}}>
        <div style={{display: 'grid', gridTemplateColumns: `repeat(${cols}, 140px)`, gap: '30px 14px', padding: 30, background: '#2a1d10', border: `8px solid #4a3218`, boxShadow: 'inset 0 0 40px #000'}}>
          {Array.from({length: rows * cols}).map((_, i) => {
            const on = i < n;
            return (
              <div key={i} style={{height: 50, borderBottom: `6px solid #4a3218`, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: on ? 1 : 0, transform: on ? 'none' : 'translateY(-14px)'}}>
                <Scroll w={130} />
              </div>
            );
          })}
        </div>
      </div>
      <Kicker text="HUNDREDS OF" y={34} size={58} delay={10} />
      <Kicker text="THOUSANDS" y={98} size={92} delay={34} color={C.gold} />
      <Sub text="of scrolls" y={196} delay={58} size={46} />
      <Vignette />
    </Stage>
  );
};

// 7 — knowledge of the ancient world flowing into Alexandria
export const Knowledge: React.FC = () => {
  const src = ['Rome', 'Athens', 'Pergamon', 'Rhodes', 'Carthage', 'Antioch', 'Babylon', 'Massilia'];
  return (
    <Stage bg={C.sea}>
      <MapStage cam={[{f: 0, lng: 25, lat: 36, z: 0.9}, {f: 64, lng: 25, lat: 35.5, z: 0.98}]}>
        {(c) => (
          <>
            {src.map((s, i) => (
              <React.Fragment key={s}>
                <Route ctx={c} d={arc(PLACES[s], PLACES.Alexandria, 40, i % 2 ? 0.14 : -0.14)} start={i * 3} dur={22} width={4} />
                <Pin ctx={c} at={s} start={i * 3} label={s} side={['Carthage', 'Massilia', 'Rome', 'Syracuse'].includes(s) ? 't' : s === 'Babylon' ? 'b' : 'r'} />
              </React.Fragment>
            ))}
            <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" big side="b" color={C.goldDeep} />
          </>
        )}
      </MapStage>
      <Kicker text="THE KNOWLEDGE OF" y={50} size={50} />
      <Kicker text="THE ANCIENT WORLD" y={110} size={66} color={C.gold} delay={6} />
      <Vignette />
    </Stage>
  );
};

// 8 — Caesar's fire, 48 BC
export const Caesar: React.FC = () => (
  <Stage bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 21, lat: 36.5, z: 1.05}, {f: 50, lng: 26.5, lat: 33, z: 1.5}]}>
      {(c) => (
        <>
          <Pin ctx={c} at="Rome" start={0} label="Rome" side="t" />
          <Route ctx={c} d={arc(PLACES.Rome, PLACES.Alexandria, 50, 0.1)} start={2} dur={26} color={C.blood} width={6} dashed />
          <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" side="b" />
          <FireMark ctx={c} at={PLACES.Alexandria} start={28} scale={1.1} />
        </>
      )}
    </MapStage>
    <Kicker text="CAESAR'S FIRE" y={60} size={74} />
    <Badge text="48 BC" delay={18} y={860} size={96} rot={3} />
    <Vignette />
  </Stage>
);

// 9 — damaged, not destroyed
export const Damaged: React.FC = () => {
  const f = useCurrentFrame();
  const burn = interpolate(f, [0, 22], [0, 0.42], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.fire, 0.22)}} />
      <Center y={540}><div style={{transform: 'rotate(-6deg)'}}><Scroll w={820} burnt={burn} /></div></Center>
      <div style={{position: 'absolute', left: 650, top: 360, opacity: interpolate(f, [0, 6, 22, 30], [0, 1, 1, 0], clamp)}}><Flame size={160} t={f} /></div>
      <Kicker text="DAMAGED" y={100} size={110} color={C.fireHot} />
      <Kicker text="NOT DESTROYED" y={790} size={60} delay={8} color={C.parch} />
      <Vignette />
    </Stage>
  );
};

// 10 — the real killer
export const RealKiller: React.FC = () => {
  const f = useCurrentFrame();
  const line = interpolate(f, [14, 30], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <Stage bg="#0a0806">
      <AbsoluteFill style={{background: glow(C.blood, 0.3)}} />
      <Kicker text="BUT THE" y={300} size={60} color={C.parch} />
      <Kicker text="REAL KILLER" y={380} size={128} color={C.cream} delay={4} />
      <div style={{position: 'absolute', left: 540 - 380 * line, width: 760 * line, top: 680, height: 10, background: C.blood}} />
      <Sub text="was slower — and quieter." y={720} delay={20} size={50} />
      <Vignette />
    </Stage>
  );
};

// 11 — centuries of neglect / lost funding / war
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
    <Stage bg={C.bg}>
      {/* timeline 300 BC → 391 AD */}
      <div style={{position: 'absolute', left: 90, right: 90, top: 150, height: 8, background: '#3a2c1a'}} />
      <div style={{position: 'absolute', left: 90, width: 900 * prog, top: 150, height: 8, background: C.gold}} />
      <div style={{position: 'absolute', left: 60, top: 182, fontFamily: cinzel, fontWeight: 900, fontSize: 40, color: C.parch}}>300 BC</div>
      <div style={{position: 'absolute', right: 60, top: 182, fontFamily: cinzel, fontWeight: 900, fontSize: 40, color: C.parch}}>391 AD</div>
      <div style={{position: 'absolute', left: 90 + 900 * 0.37 - 4, top: 132, width: 8, height: 44, background: C.blood}} />
      <div style={{position: 'absolute', left: 90 + 900 * 0.37 - 80, top: 90, width: 160, textAlign: 'center', fontFamily: cinzel, fontWeight: 700, fontSize: 28, color: C.blood}}>48 BC</div>
      {items.map(([at, label, icon], i) => {
        const p = interpolate(s, [at, at + 8], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.8))});
        const active = f >= at && (i === items.length - 1 || f < items[i + 1][0]);
        return (
          <div key={label} style={{position: 'absolute', left: 90, right: 90, top: 300 + i * 200, height: 170, display: 'flex', alignItems: 'center', gap: 34, padding: '0 34px',
            background: active ? C.parchLight : '#2a2115', border: `4px solid ${active ? C.ink : '#4a3a24'}`, transform: `translateX(${(1 - p) * -120}px) scale(${active ? 1.03 : 0.97})`, opacity: p,
            boxShadow: active ? '0 16px 40px rgba(0,0,0,.6)' : 'none'}}>
            <div style={{width: 160, display: 'flex', justifyContent: 'center', filter: active ? 'none' : 'grayscale(1) brightness(.6)'}}>{icon}</div>
            <div style={{fontFamily: cinzel, fontWeight: 900, fontSize: label.length > 12 ? 48 : 66, color: active ? C.ink : C.dim, letterSpacing: 2}}>{label}</div>
          </div>
        );
      })}
      <Vignette />
    </Stage>
  );
};

// 12 — last remnant (the Serapeum) falls, 391 AD
export const Fell: React.FC = () => {
  const f = useCurrentFrame();
  const shake = f > 18 && f < 40 ? Math.sin(f * 2.7) * 6 : 0;
  return (
    <Stage bg="#0d0a07">
      <AbsoluteFill style={{background: glow(C.blood, 0.22)}} />
      <div style={{position: 'absolute', left: 540 + shake, top: 600, transform: 'translate(-50%,-50%)'}}>
        <Facade w={760} cols={5} fallen={(i) => interpolate(f, [18 + [2, 0, 4, 1, 3][i] * 5, 34 + [2, 0, 4, 1, 3][i] * 5], [0, 1], {...clamp, easing: Easing.in(Easing.quad)})} />
      </div>
      <Kicker text="THE LAST REMNANT" y={60} size={58} />
      <Sub text="the Serapeum, Alexandria" y={136} size={42} delay={4} />
      <Badge text="391 AD" delay={62} y={870} size={110} />
      <Vignette />
    </Stage>
  );
};

// 13 — close on Alexandria: what was already happening
export const AlreadyHere: React.FC = () => (
  <Stage bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 29, lat: 32, z: 2.6}, {f: 70, lng: 29.9, lat: 31.1, z: 9}]}>
      {(c) => (
        <>
          <Pin ctx={c} at={[29.885, 31.214]} start={10} label="Pharos" side="t" color={C.goldDeep} />
          <Pin ctx={c} at={[29.91, 31.195]} start={20} label="Museum & Library" side="b" big />
          <MapText ctx={c} at={[29.9, 31.45]} start={0} text="MARE AEGYPTIUM" size={26} italic color="#6f6a5c" />
        </>
      )}
    </MapStage>
    <Kicker text="ALREADY HAPPENING" y={60} size={66} />
    <Kicker text="RIGHT HERE" y={130} size={50} color={C.gold} delay={8} />
    <Vignette />
  </Stage>
);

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
      <Kicker text="ERATOSTHENES" y={40} size={70} />
      <Sub text="measured the size of the Earth" y={118} size={44} delay={4} />
      <Badge text="≈ 40,000 KM" delay={44} y={900} size={70} />
      <Vignette />
    </Stage>
  );
};

// 15 — Hero's aeolipile, spinning
export const Hero: React.FC = () => {
  const f = useCurrentFrame();
  const spin = interpolate(f, [0, 131], [0, 1], clamp);
  const ang = f * 14 * Math.min(1, 0.2 + spin * 2);
  const zoom = interpolate(f, [57, 63], [1, 1.22], {...clamp, easing: Easing.out(Easing.cubic)});
  const puffs = Array.from({length: 10}, (_, i) => i);
  const cosA = Math.cos((ang * Math.PI) / 180);
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.fireHot, 0.18)}} />
      <div style={{position: 'absolute', left: 540, top: 560, transform: `translate(-50%,-50%) scale(${zoom})`}}>
        <svg width={700} height={700} viewBox="-350 -350 700 700" style={{overflow: 'visible'}}>
          {/* steam puffs from nozzles */}
          {puffs.map((i) => {
            const t = ((f * 1.4 + i * 9) % 60) / 60;
            const side = i % 2 ? 1 : -1;
            return <circle key={i} cx={side * (150 + t * 170) * (cosA > 0 ? 1 : 0.6)} cy={-60 + (side * 40 - t * 120) * 0.5} r={16 + t * 40} fill={C.cream} opacity={(1 - t) * 0.45 * spin} />;
          })}
          {/* supports */}
          <rect x={-150} y={-60} width={14} height={260} fill={C.goldDeep} stroke={C.ink} strokeWidth={3} />
          <rect x={136} y={-60} width={14} height={260} fill={C.goldDeep} stroke={C.ink} strokeWidth={3} />
          {/* sphere */}
          <g transform="translate(0 -60)">
            <circle r={120} fill={C.gold} stroke={C.ink} strokeWidth={5} />
            <ellipse rx={120 * Math.abs(cosA)} ry={120} fill="none" stroke={C.goldDeep} strokeWidth={4} />
            <ellipse rx={120} ry={30} fill="none" stroke={C.goldDeep} strokeWidth={3} opacity={0.6} />
            {/* bent nozzles rotate with the sphere (projected) */}
            <g transform={`scale(${cosA} 1)`}>
              <path d="M 118 0 L 170 0 L 170 -40" fill="none" stroke={C.ink} strokeWidth={20} strokeLinecap="round" />
              <path d="M 118 0 L 170 0 L 170 -40" fill="none" stroke={C.gold} strokeWidth={12} strokeLinecap="round" />
              <path d="M -118 0 L -170 0 L -170 40" fill="none" stroke={C.ink} strokeWidth={20} strokeLinecap="round" />
              <path d="M -118 0 L -170 0 L -170 40" fill="none" stroke={C.gold} strokeWidth={12} strokeLinecap="round" />
            </g>
            <ellipse cx={-40} cy={-50} rx={30} ry={18} fill="#fff" opacity={0.35} />
          </g>
          {/* cauldron */}
          <path d="M -210 200 L 210 200 L 180 320 L -180 320 Z" fill="#5a4428" stroke={C.ink} strokeWidth={5} />
          <rect x={-230} y={186} width={460} height={24} fill={C.landDark} stroke={C.ink} strokeWidth={4} />
        </svg>
        {[-120, 0, 120].map((x, i) => (
          <div key={i} style={{position: 'absolute', left: 350 + x - 60, top: 630}}><Flame size={120} t={f + i * 5} seed={i} /></div>
        ))}
      </div>
      <Kicker text="HERO OF ALEXANDRIA" y={40} size={62} />
      <Sub text="a working steam device" y={116} size={46} delay={56} />
      <Badge text="1ST CENTURY AD" delay={100} y={905} size={64} rot={2} />
      <Vignette />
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
      <Kicker text="NOW IMAGINE" y={70} size={86} />
      <Sub text="that knowledge kept building" y={170} size={46} delay={20} />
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
      <Kicker text="STEAM POWER" y={70} size={96} />
      <div style={{position: 'absolute', left: 120, top: 520, width: 840 * bar, height: 16, background: C.gold}} />
      <div style={{position: 'absolute', left: 104, top: 480, width: 32, height: 96, background: C.cream}} />
      <div style={{position: 'absolute', left: 944, top: 480, width: 32, height: 96, background: C.cream, opacity: bar > 0.98 ? 1 : 0}} />
      <div style={{position: 'absolute', left: 40, top: 610, width: 180, textAlign: 'center', fontFamily: cinzel, fontWeight: 900, fontSize: 34, color: C.parch}}>HERO<br />1st c. AD</div>
      <div style={{position: 'absolute', left: 860, top: 610, width: 200, textAlign: 'center', fontFamily: cinzel, fontWeight: 900, fontSize: 34, color: C.parch, opacity: bar > 0.98 ? 1 : 0}}>STEAM ENGINES<br />1700s</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center', fontFamily: mont, fontWeight: 900, fontSize: 170, color: C.gold, opacity: f > 44 ? 1 : 0, textShadow: '0 10px 30px #000'}}>
        {n.toLocaleString('en-US')}
      </div>
      <Kicker text="YEARS EARLY" y={760} size={80} delay={56} color={C.cream} />
      <Vignette />
    </Stage>
  );
};

// 18 — industrial revolution in the Roman Empire
export const Industrial: React.FC = () => {
  const cities = ['Rome', 'Alexandria', 'Athens', 'Carthage', 'Antioch', 'Byzantium', 'Massilia', 'Syracuse'];
  const links: [string, string][] = [['Massilia', 'Rome'], ['Rome', 'Syracuse'], ['Syracuse', 'Carthage'], ['Rome', 'Athens'], ['Athens', 'Byzantium'], ['Byzantium', 'Antioch'], ['Antioch', 'Alexandria'], ['Athens', 'Alexandria']];
  return (
    <Stage bg={C.sea}>
      <MapStage cam={[{f: 0, lng: 17, lat: 39, z: 0.72}, {f: 90, lng: 19, lat: 38, z: 0.86}]}>
        {(c) => (
          <>
            <Region ctx={c} d={polyPath(ROMAN)} start={0} color={C.blood} opacity={0.45} />
            <MapText ctx={c} at={[12, 46.5]} start={8} text="IMPERIUM ROMANUM" size={44} color={C.cream} spacing={8} />
            {links.map(([a, b], i) => <Route key={i} ctx={c} d={arc(PLACES[a], PLACES[b], 24, 0.05)} start={14 + i * 4} dur={14} color={C.ink} width={5} dashed />)}
            {cities.map((s, i) => <Factory key={s} c={c} at={PLACES[s]} start={8 + i * 4} />)}
          </>
        )}
      </MapStage>
      <Kicker text="AN INDUSTRIAL REVOLUTION" y={44} size={42} />
      <Kicker text="IN THE ROMAN EMPIRE" y={100} size={58} color={C.gold} delay={20} />
      <Vignette />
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

// 19 — 1,000 years ahead?
export const Ahead: React.FC = () => {
  const f = useCurrentFrame();
  const r = rand(19);
  const towers = Array.from({length: 13}, (_, i) => ({x: 40 + i * 78, h: 120 + r() * 380, d: r() * 30}));
  return (
    <Stage bg="#0c0b0e">
      <AbsoluteFill style={{background: glow(C.gold, 0.2)}} />
      <svg width={1080} height={1000} style={{position: 'absolute', inset: 0}}>
        {towers.map((t, i) => {
          const g = interpolate(f, [t.d, t.d + 30], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
          const h = t.h * g;
          return (
            <g key={i}>
              <rect x={t.x} y={900 - h} width={62} height={h} fill={i % 3 ? '#2a2318' : '#3a2f1e'} stroke={C.goldDeep} strokeWidth={2} />
              {Array.from({length: Math.floor(h / 40)}).map((_, j) => (
                <rect key={j} x={t.x + 12} y={900 - h + 16 + j * 40} width={38} height={10} fill={C.gold} opacity={(i * 7 + j * 3) % 5 ? 0.55 : 0.12} />
              ))}
              {/* classical capital on top */}
              <rect x={t.x - 6} y={900 - h - 10} width={74} height={12} fill={C.parch} opacity={g} />
            </g>
          );
        })}
        <rect x={0} y={900} width={1080} height={100} fill="#15110b" />
      </svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: 120, textAlign: 'center', fontFamily: mont, fontWeight: 900, fontSize: 200, color: C.gold, textShadow: '0 10px 30px #000', transform: `scale(${useSpring(4, 10)})`}}>+1,000</div>
      <Kicker text="YEARS AHEAD?" y={360} size={84} delay={30} />
      <Vignette />
    </Stage>
  );
};

// 20 — or changed nothing?
export const Nothing: React.FC = () => (
  <Stage bg={C.sea}>
    <MapStage cam={[{f: 0, lng: 22, lat: 36, z: 1.1}, {f: 63, lng: 20, lat: 37, z: 0.92}]} dimLand={0.3}>
      {(c) => <Pin ctx={c} at="Alexandria" start={0} label="Alexandria" big side="b" />}
    </MapStage>
    <Kicker text="OR WOULD IT HAVE" y={60} size={52} />
    <Kicker text="CHANGED NOTHING?" y={124} size={72} color={C.gold} delay={10} />
    <Vignette />
  </Stage>
);

// 21 — CTA
export const CTA: React.FC = () => {
  const f = useCurrentFrame();
  const bob = Math.abs(Math.sin(f / 6)) * 30;
  return (
    <Stage bg={C.bg}>
      <AbsoluteFill style={{background: glow(C.gold, 0.2)}} />
      <Kicker text="TELL ME" y={250} size={130} />
      <Kicker text="BELOW" y={400} size={130} color={C.gold} delay={4} />
      <svg width={180} height={220} viewBox="0 0 100 120" style={{position: 'absolute', left: 450, top: 620 + bob}}>
        <path d="M 35 0 L 65 0 L 65 60 L 92 60 L 50 115 L 8 60 L 35 60 Z" fill={C.cream} stroke={C.ink} strokeWidth={4} />
      </svg>
      <Vignette />
    </Stage>
  );
};

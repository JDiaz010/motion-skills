// Original faceted silhouettes (SVG), drawn for Archive 003. Each sits in its own unit box.
import React from 'react';

type P = {fill?: string; stroke?: string; sw?: number; opacity?: number};

// Familiar Santa, front view, box 100 x 140. Parts are separate so they can dissolve on their words.
export const SantaBody: React.FC<P & {suit?: string}> = ({fill = '#4fe3d6', stroke = '#4fe3d6', sw = 1.6, suit, opacity = 1}) => (
  <g opacity={opacity} strokeLinejoin="round">
    <polygon points="34,30 66,30 72,18 80,9 70,14 58,16" fill={suit || fill} stroke={stroke} strokeWidth={sw} />
    <circle cx="80" cy="9" r="4.5" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="30,28 70,28 70,36 30,36" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="40,37 60,37 63,46 37,46" fill={fill} stroke={stroke} strokeWidth={sw} opacity={0.75} />
    <polygon points="35,44 65,44 61,64 50,74 39,64" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="26,60 74,60 84,96 80,118 20,118 16,96" fill={suit || fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="18,96 82,96 82,104 18,104" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="45,95 55,95 55,105 45,105" fill="none" stroke={stroke} strokeWidth={sw * 1.2} />
    <polygon points="16,64 26,62 22,98 10,96" fill={suit || fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="30,118 46,118 46,134 26,136" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="54,118 70,118 74,136 54,134" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="74,52 96,48 102,66 94,84 76,80" fill={fill} stroke={stroke} strokeWidth={sw} opacity={0.85} />
  </g>
);

// A faceless late-antique bishop: cloak, pale stole, simple staff (no medieval mitre). Box 100 x 140.
export const Bishop: React.FC<P & {gold?: string}> = ({fill = '#4fe3d6', stroke = '#4fe3d6', sw = 1.6, gold = '#e3a947', opacity = 1}) => (
  <g opacity={opacity} strokeLinejoin="round">
    <polygon points="43,8 57,8 61,18 57,30 43,30 39,18" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="44,30 56,30 54,38 46,38" fill={fill} stroke={stroke} strokeWidth={sw} opacity={0.7} />
    <polygon points="28,38 72,38 80,64 84,136 16,136 20,64" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="40,38 60,38 57,124 50,130 43,124" fill="none" stroke={gold} strokeWidth={sw * 1.4} />
    <polygon points="45,62 55,62 55,66 45,66" fill={gold} />
    <polygon points="45,92 55,92 55,96 45,96" fill={gold} />
    <line x1="86" y1="14" x2="86" y2="138" stroke={stroke} strokeWidth={sw * 1.8} />
    <polygon points="80,14 92,14 86,6" fill={gold} />
    <polygon points="78,64 90,60 90,70 80,72" fill={fill} stroke={stroke} strokeWidth={sw} />
  </g>
);

// Flying reindeer, side view, box 120 x 70 (faces +x).
export const Reindeer: React.FC<P & {phase?: number}> = ({fill = '#0b0d14', stroke = 'none', sw = 1.2, phase = 0, opacity = 1}) => {
  const k = Math.sin(phase);
  return (
    <g opacity={opacity} strokeLinecap="round" strokeLinejoin="round">
      <polygon points="28,30 70,25 88,29 92,39 84,46 40,48 25,41" fill={fill} stroke={stroke} strokeWidth={sw} />
      <polygon points="84,31 96,17 108,15 111,21 100,26 92,39" fill={fill} stroke={stroke} strokeWidth={sw} />
      <polyline points="99,16 96,6 90,2 M96,6 100,1" fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={2.2} />
      <polyline points={`99,16 103,5 108,1 M103,5 99,1`} fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={2.2} />
      <polyline points={`86,44 ${100 + 4 * k},${54 - 2 * k} ${106 + 5 * k},${58}`} fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={3.2} />
      <polyline points={`82,46 ${92 + 3 * k},${58} ${96 + 4 * k},${64}`} fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={3.2} />
      <polyline points={`36,46 ${20 - 4 * k},${54 + 2 * k} ${12 - 5 * k},${58}`} fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={3.2} />
      <polyline points={`42,47 ${28 - 3 * k},${60} ${22 - 4 * k},${66}`} fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={3.2} />
      <polygon points="26,32 18,28 24,36" fill={fill} stroke={stroke} strokeWidth={sw} />
    </g>
  );
};

// Sleigh with a rider, side view, box 140 x 70 (faces +x).
export const Sleigh: React.FC<P> = ({fill = '#0b0d14', stroke = 'none', sw = 1.2, opacity = 1}) => (
  <g opacity={opacity} strokeLinejoin="round">
    <path d="M6,58 L112,58 Q130,58 128,44" fill="none" stroke={fill === 'none' ? stroke : fill} strokeWidth={3.5} strokeLinecap="round" />
    <line x1="30" y1="46" x2="30" y2="58" stroke={fill === 'none' ? stroke : fill} strokeWidth={3} />
    <line x1="92" y1="46" x2="92" y2="58" stroke={fill === 'none' ? stroke : fill} strokeWidth={3} />
    <polygon points="14,26 22,24 26,44 104,44 112,30 118,32 110,48 22,50 12,40" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="48,26 70,26 74,44 44,44" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="52,10 66,10 70,26 48,26" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="54,10 64,10 70,2 74,4" fill={fill} stroke={stroke} strokeWidth={sw} />
    <polygon points="22,20 44,14 48,30 24,32" fill={fill} stroke={stroke} strokeWidth={sw} />
  </g>
);

// Striped pole with a sign (the "North Pole" element), box 30 x 100.
export const NorthPole: React.FC<P> = ({stroke = '#4fe3d6', sw = 1.6, opacity = 1}) => (
  <g opacity={opacity}>
    <rect x="12" y="10" width="6" height="88" fill="none" stroke={stroke} strokeWidth={sw} />
    {[0, 1, 2, 3, 4, 5].map((i) => <line key={i} x1="12" y1={18 + i * 14} x2="18" y2={24 + i * 14} stroke={stroke} strokeWidth={sw} />)}
    <circle cx="15" cy="7" r="4" fill="none" stroke={stroke} strokeWidth={sw} />
    <polygon points="18,30 30,30 30,40 18,40" fill="none" stroke={stroke} strokeWidth={sw} />
  </g>
);

// Scene 1 (and 7): a watcher on a sea cliff at night; the second moon emerges from parting clouds.
import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {C, sec, easeOut} from '../theme';
import {CameraRig, Moon, Stars, CloudBank, Figure, Ocean, MoonPath, useTerrain, terrainH, coastZ} from '../three/parts';
import {track, ramp} from '../lib/util';
import {placeAt, unitsFor} from '../lib/place';

const BASE_CAM = [-2, 9.2, 17], BASE_LOOK = [1.5, 5.8, -20];
const M1 = placeAt(770, 430, 600, BASE_CAM, BASE_LOOK), M2 = placeAt(330, 560, 600, BASE_CAM, BASE_LOOK);
const R1 = unitsFor(88, 600), R2 = unitsFor(64, 600);
const CL = placeAt(330, 560, 140, BASE_CAM, BASE_LOOK);
const ON_CAM = [-1.4, 8.9, 13.5], ON_LOOK = [1.5, 6.1, -20];

export type CoastMode = 'open' | 'end' | 'bright';

export const CoastWorld: React.FC<{f: number; mode: CoastMode}> = ({f, mode}) => {
  const {geo, n} = useTerrain();
  const fx = 1.2, fz = coastZ(fx) + 1.25, fy = terrainH(n, fx, fz);
  // moon II reveal (opening only): clouds part on "two" (4.07s)
  const reveal = mode === 'open' ? ramp(f, sec(3.2), sec(4.3), 0, 1) : 1;
  let pos: number[], look: number[];
  if (mode === 'open') {
    pos = track([[0, BASE_CAM], [sec(4.2), ON_CAM], [sec(5.6), [-1.2, 11, 11.5]]], f);
    look = track([[0, BASE_LOOK], [sec(3.8), ON_LOOK], [sec(4.4), [1.5, 7.4, -20]], [sec(5.6), [1.0, 70, -20]]], f);
  } else if (mode === 'end') {
    // return to the opening frame, then a long slow pull-back revealing the whole coast
    pos = track([[0, ON_CAM], [sec(7.4), [-4, 14, 34]]], f);
    look = track([[0, [1.5, 7.0, -20]], [sec(7.4), [1.5, 9.5, -20]]], f);
  } else {
    pos = track([[0, [-8, 8.5, 6]], [sec(7), [6, 8.5, 6]]], f);
    look = track([[0, [-4, 5, -20]], [sec(7), [9, 5, -20]]], f);
  }
  const t = f / 30;
  return (
    <>
      <CameraRig pos={pos} look={look} fov={40} />
      <fog attach="fog" args={['#1b335c', 45, 420]} />
      <hemisphereLight args={["#5d7bb5", "#0a1222", 0.75]} />
      <directionalLight position={M1 as any} intensity={2.6} color="#e8ecff" />
      <directionalLight position={M2 as any} intensity={0.95 * reveal} color="#b6c9ef" />
      <Stars count={1600} radius={1500} opacity={0.85} />
      <Moon which={1} position={M1} radius={R1} rotation={t * 0.02} />
      <Moon which={2} position={M2} radius={R2} rotation={t * 0.03} glow={0.4 + reveal * 0.6} emissive={0.25 + 0.35 * reveal} />
      {/* parting cloud banks in front of Moon II */}
      <CloudBank position={[CL[0] - 3 - reveal * 30, CL[1] + 1.5 - reveal * 3, CL[2]]} scale={1.7} seed={2} />
      <CloudBank position={[CL[0] + 7 + reveal * 26, CL[1] - 3 - reveal * 5, CL[2] + 4]} scale={1.5} seed={3} />
      <CloudBank position={[CL[0] + 40 + t * 1.2, CL[1] + 16, CL[2] - 30]} scale={1.4} seed={4} opacity={0.8} />
      <CloudBank position={[CL[0] - 30 + t * 0.8, CL[1] - 12, CL[2] - 60]} scale={1.8} seed={6} opacity={0.75} />
      <directionalLight position={[-10, 14, 40]} intensity={0.55} color="#7f97c8" />
      <Ocean t={t} y={0} near={2} far={460} color="#1d4170" />
      <MoonPath t={t} moon={M1} cam={pos} seed={3} />
      <MoonPath t={t} moon={M2} cam={pos} seed={8} color="#cfe0ff" intensity={reveal * 0.85} count={180} width={0.8} />
      <mesh geometry={geo}><meshStandardMaterial vertexColors flatShading roughness={1} /></mesh>
      <Figure position={[fx, fy, fz]} scale={1.15} rotY={Math.PI * 0.08} pose={mode === 'end' && f > sec(2) ? 'stand' : 'stand'} />
    </>
  );
};

export const CoastSky: React.FC = () => (
  <AbsoluteFill style={{background: 'linear-gradient(180deg, #03060f 0%, #08132a 26%, #12264a 40%, #1d3660 46%, #0b1527 70%, #050a14 100%)'}} />
);

export const Coast: React.FC<{mode: CoastMode}> = ({mode}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <CoastSky />
      <ThreeCanvas width={1080} height={1920} gl={{antialias: true, alpha: true}}>
        <CoastWorld f={f} mode={mode} />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};

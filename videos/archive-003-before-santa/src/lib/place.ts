import * as THREE from 'three';
// world point that appears at screen px (sx,sy) at distance `dist` from a camera pose
export const placeAt = (sx: number, sy: number, dist: number, camPos: number[], look: number[], fov = 40) => {
  const cam = new THREE.PerspectiveCamera(fov, 1080 / 1920, 0.1, 5000);
  cam.position.set(camPos[0], camPos[1], camPos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateMatrixWorld();
  const v = new THREE.Vector3((sx / 1080) * 2 - 1, 1 - (sy / 1920) * 2, 0.5).unproject(cam);
  const dir = v.sub(cam.position).normalize();
  return cam.position.clone().add(dir.multiplyScalar(dist)).toArray();
};
// world units for a given on-screen radius (px) at a distance
export const unitsFor = (px: number, dist: number, fov = 40) => (px / 1920) * 2 * dist * Math.tan(((fov / 2) * Math.PI) / 180);

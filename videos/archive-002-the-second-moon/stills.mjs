import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
const [id, ...rest] = process.argv.slice(2);
const frames = rest.map(Number);
const browserExecutable = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const composition = await selectComposition({serveUrl, id, browserExecutable, chromiumOptions: {gl: 'angle'}});
for (const frame of frames) {
  await renderStill({composition, serveUrl, frame, output: `out/s/${id}-${frame}.png`, browserExecutable, scale: Number(process.env.SCALE || 0.5), chromiumOptions: {gl: 'angle'}});
  console.log('still', id, frame);
}

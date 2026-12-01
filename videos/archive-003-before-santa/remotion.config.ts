import {Config} from '@remotion/cli/config';
import fs from 'fs';

// Portable: in the Linux cloud container use the preinstalled headless Chromium with software GL;
// elsewhere (the Windows render PC) Remotion uses its own Chrome Headless Shell and the GPU ("angle").
const CLOUD_CHROME = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
if (process.platform === 'linux' && fs.existsSync(CLOUD_CHROME)) {
  Config.setBrowserExecutable(CLOUD_CHROME);
  Config.setChromiumOpenGlRenderer('swangle');
} else {
  Config.setChromiumOpenGlRenderer('angle');
}

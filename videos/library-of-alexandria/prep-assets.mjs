// writes src/data/assets.json from what is present in public/
import {existsSync, readdirSync, writeFileSync} from 'node:fs';
const images = existsSync('public/images') ? readdirSync('public/images').filter((f) => /\.(jpe?g|png|webp)$/i.test(f)) : [];
writeFileSync('src/data/assets.json', JSON.stringify({music: existsSync('public/music.mp3'), images}, null, 1));
console.log('assets:', {music: existsSync('public/music.mp3'), images: images.length});

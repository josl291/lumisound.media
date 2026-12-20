// Renders scene.js in headless Chromium.
//   node render.mjs info  <out.json>
//   node render.mjs stills <outdir> <frame,frame,...>
//   node render.mjs video <out.mp4> [startFrame] [endFrame]
import { createRequire } from 'module';
const pw = createRequire(import.meta.url)('playwright');
import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const [mode, out, a3, a4] = process.argv.slice(2);

const browser = await pw.chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('console', m => console.log('[page]', m.text()));
page.on('pageerror', e => { console.error('[page error]', e.message); process.exitCode = 1; });
const scene = fs.readFileSync(path.join(here, 'scene.js'), 'utf8');
await page.setContent(`<!doctype html><html><body style="margin:0;background:#000"><canvas id="c" width="1080" height="1920"></canvas></body></html>`);
await page.evaluate(async () => {
  await document.fonts.load('900 100px "Inter Display"');
  await document.fonts.load('italic 900 100px "Inter Display"');
  await document.fonts.load('800 100px "Inter Display"');
  await document.fonts.load('700 100px "Inter Display"');
});
await page.addScriptTag({ content: scene });

const info = await page.evaluate(() => window.getInfo());

if (mode === 'info') {
  fs.writeFileSync(out, JSON.stringify(info, null, 1));
  console.log(`total ${info.total.toFixed(2)}s, ${info.frames} frames, ${info.events.length} events`);
} else if (mode === 'stills') {
  fs.mkdirSync(out, { recursive: true });
  for (const f of a3.split(',').map(Number)) {
    const url = await page.evaluate(f => window.renderFrame(f, 'png'), f);
    fs.writeFileSync(path.join(out, `f${String(f).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
  }
  console.log('stills done');
} else if (mode === 'video') {
  const start = Number(a3 || 0), end = Number(a4 || info.frames);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(info.fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = start; f < end; f++) {
    const url = await page.evaluate(f => window.renderFrame(f), f);
    const buf = Buffer.from(url.split(',')[1], 'base64');
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log(`frame ${f}/${end} ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  console.log('video done', out);
}
await browser.close();

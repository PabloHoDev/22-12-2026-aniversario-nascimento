// Versão experimental em 3D, parada no roteiro antigo (67 s). A versão oficial é a pixel art (src/).
// Renderiza a versão 3D quadro a quadro no Edge (headless) e codifica com ffmpeg.
// Uso: node render.js test 10 26 47.5   -> ../out/frames3d/
//      node render.js render            -> ../out/video3d-sem-audio.mp4
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright-core');

const ROOT = __dirname;
const OUT = path.join(ROOT, '..', 'out');
const FPS = 30, DUR = 67.0;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2', '.json': 'application/json' };

const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (path.relative(ROOT, p).startsWith('..') || path.isAbsolute(path.relative(ROOT, p)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  const browser = await chromium.launch({ channel: 'msedge', args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=d3d11'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => console.error('pageerror', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/index.html`);
  await page.waitForFunction(() => window.render && window.ready);
  await page.evaluate(async () => { await window.ready; await Promise.all(['700', '800', '900'].map(w => document.fonts.load(`${w} 40px NU`))); });

  const mode = process.argv[2];
  if (mode === 'test') {
    const dir = path.join(OUT, 'frames3d'); fs.mkdirSync(dir, { recursive: true });
    for (const ts of process.argv.slice(3)) {
      await page.evaluate(t => window.render(t), +ts);
      await page.screenshot({ path: path.join(dir, `f_${(+ts).toFixed(2).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 85 });
    }
  } else {
    const ffmpeg = execFileSync('python', ['-c', 'import imageio_ffmpeg as i;print(i.get_ffmpeg_exe())']).toString().trim();
    const dst = path.join(OUT, 'video3d-sem-audio.mp4');
    const ff = spawn(ffmpeg, ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', dst], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(DUR * FPS);
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => window.render(t), i / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`${i}/${n}`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('ok', dst);
  }
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });

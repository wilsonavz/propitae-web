// Rueda los vídeos de las casas: node rodar.mjs rodajes.json video.html
// Cada rodaje: {salida, fotos, paso, total, cierre, textos, fin}. Pinta video.html cuadro a cuadro (30 por segundo)
// y se los pasa a ffmpeg por la tubería: sin archivos intermedios.
import { readFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const FPS = 30;
const [rodajes, plantilla] = process.argv.slice(2);
const lista = JSON.parse(readFileSync(rodajes, 'utf8'));
const musica = n => { const u = new URL('./' + n, import.meta.url); return n && existsSync(u) ? fileURLToPath(u) : null; };
const navegador = await chromium.launch();
const pagina = await navegador.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await pagina.goto(pathToFileURL(resolve(plantilla)).href);
for (const r of lista) {
  for (const f of r.fotos) f.src = pathToFileURL(f.src).href; r.fin.foto = pathToFileURL(r.fin.foto).href;
  await pagina.evaluate(d => window.cargar(d), r);
  if (r.portada !== undefined) {   // la portada: un cuadro elegido, no el que caiga
    await pagina.evaluate(t => window.cuadro(t), r.portada);
    await pagina.screenshot({ path: r.salida.replace(/\.mp4$/, '-portada.jpg'), type: 'jpeg', quality: 92, clip: { x: 0, y: 0, width: 1080, height: 1920 } });
  }
  // con música de fondo propia (tools/redes/musica*.m4a, hechas con musica.py; sin derechos de nadie), una distinta cada vez. Si falta, silencio.
  const MUSICA = musica(r.musica || 'musica.m4a');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    ...(MUSICA ? ['-stream_loop', '-1', '-i', MUSICA, '-af', `volume=0.6,afade=t=in:d=0.4,afade=t=out:st=${Math.max(0, r.total - 1.6).toFixed(2)}:d=1.6`]
               : ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']), '-shortest',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', r.salida],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const fin = new Promise((ok, mal) => ff.on('close', c => c ? mal(new Error('ffmpeg ' + c)) : ok()));
  const n = Math.round(r.total * FPS);
  for (let k = 0; k < n; k++) {
    await pagina.evaluate(t => window.cuadro(t), k / FPS);
    const img = await pagina.screenshot({ type: 'jpeg', quality: 96, clip: { x: 0, y: 0, width: 1080, height: 1920 } });
    if (!ff.stdin.write(img)) await new Promise(s => ff.stdin.once('drain', s));
  }
  ff.stdin.end(); await fin;
}
await navegador.close();
console.log(`${lista.length} vídeos rodados`);

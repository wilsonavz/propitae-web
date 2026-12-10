// Pinta las diapositivas de redes: node pintar.mjs trabajos.json plantilla.html
// Abre la plantilla una sola vez y la reutiliza para todas las piezas (mínimo gasto).
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const [trabajos, plantilla] = process.argv.slice(2);
const lista = JSON.parse(readFileSync(trabajos, 'utf8'));

const navegador = await chromium.launch();
const pagina = await navegador.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await pagina.goto(pathToFileURL(resolve(plantilla)).href);
await pagina.evaluate(() => document.fonts.ready);
for (const t of lista) {
  t.foto = pathToFileURL(t.foto).href;
  await pagina.evaluate(d => window.pintar(d), t);
  await pagina.locator('#lienzo').screenshot({ path: t.salida, type: 'jpeg', quality: 88 });
}
await navegador.close();
console.log(`${lista.length} piezas pintadas`);

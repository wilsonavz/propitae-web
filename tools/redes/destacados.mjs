// Portadas de los destacados de Instagram: fondo azul de marca, un icono blanco grande y centrado, sin texto dentro
// (el nombre ya lo pone Instagram debajo). Deja los .jpg y vista-perfil.png (cómo se ven en el círculo) donde se lance:
//   cd assets/redes/destacados && node ../../../tools/redes/destacados.mjs
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const I = {
 inmuebles: '<path d="M3 11.2 12 4l9 7.2"/><path d="M5.5 9.8V20h13V9.8"/><path d="M10 20v-5.5h4V20"/>',
 vender: '<circle cx="7.5" cy="12" r="4"/><path d="M11.5 12H21"/><path d="M17 12v3.2"/><path d="M20.2 12v2.4"/>',
 comprar: '<path d="M5 8h14l-1 12H6L5 8z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/>',
 financiar: '<path d="M18 6.2A7 7 0 1 0 18 17.8"/><path d="M4 10.3h9.5"/><path d="M4 13.7h8.5"/>',
 nosotros: '<circle cx="9" cy="8.5" r="3.3"/><path d="M2.8 19.5c.6-3.4 3-5.2 6.2-5.2s5.6 1.8 6.2 5.2"/><circle cx="17" cy="9.3" r="2.6"/><path d="M17.3 14.4c2.3.2 3.7 1.7 4.1 4.3"/>',
 opiniones: '<path d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>',
};
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
for (const [k, d] of Object.entries(I)) {
  await p.setContent(`<body style="margin:0;background:#0071e3;display:grid;place-items:center;height:1920px"><svg width="460" height="460" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${d}</svg></body>`);
  await p.screenshot({ path: `${k}.jpg`, type: 'jpeg', quality: 92 });
}
// así se ven en el perfil: círculo de 77 px con el recorte de Instagram (cuadrado central)
const nombres = { inmuebles: 'Inmuebles', vender: 'Vender', comprar: 'Comprar', financiar: 'Financiar', nosotros: 'Nosotros', opiniones: 'Opiniones' };
const fs = require('fs');
const html = Object.keys(I).map(k => `<div style="text-align:center;font:500 12px Inter;width:96px"><div style="width:77px;height:77px;border-radius:50%;margin:0 auto 6px;padding:3px;border:1.5px solid #d2d2d7"><div style="width:77px;height:77px;border-radius:50%;background:url(data:image/jpeg;base64,${fs.readFileSync(k + '.jpg').toString('base64')}) center/auto 137px"></div></div>${nombres[k]}</div>`).join('');
await p.setViewportSize({ width: 620, height: 130 });
await p.setContent(`<body style="margin:0;background:#fff;display:flex;gap:4px;padding:12px">${html}</body>`);
await p.screenshot({ path: 'vista-perfil.png', scale: 'device' });
await b.close();

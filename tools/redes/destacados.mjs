// Portadas de los destacados de Instagram. Wilson eligió la A el 16/12/2026: blanco, icono en tinta de trazo fino,
// sin texto dentro (el nombre lo pone Instagram debajo). Saca las tres opciones (A-, B-, C-) y tres-opciones.png,
// que las enseña al tamaño del perfil; las de assets/redes/destacados/ son las A.
//   cd CARPETA && node RUTA/tools/redes/destacados.mjs
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const I = {
 Inmuebles: '<path d="M3.5 10.8 12 4l8.5 6.8"/><path d="M5.6 9.3V19a1 1 0 0 0 1 1h10.8a1 1 0 0 0 1-1V9.3"/><path d="M10 20v-4.6a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1V20"/>',
 Vender: '<circle cx="8" cy="12" r="3.6"/><path d="M11.6 12H20.5"/><path d="M17.2 12v2.6"/><path d="M20 12v1.8"/>',
 Comprar: '<path d="M6.2 8.5h11.6a1 1 0 0 1 1 1.1l-.8 9a1.5 1.5 0 0 1-1.5 1.4h-9a1.5 1.5 0 0 1-1.5-1.4l-.8-9a1 1 0 0 1 1-1.1z"/><path d="M9.2 8.5V7a2.8 2.8 0 0 1 5.6 0v1.5"/>',
 Financiar: '<circle cx="12" cy="12" r="8.4"/><path d="M14.9 8.9a3.9 3.9 0 1 0 0 6.2"/><path d="M7.6 11h5"/><path d="M7.6 13h4.4"/>',
 Nosotros: '<circle cx="9.2" cy="8.6" r="3"/><path d="M3.4 19c.5-3 2.7-4.7 5.8-4.7S14.500 16 15 19"/><circle cx="16.8" cy="9.4" r="2.3"/><path d="M17.2 14.5c2 .2 3.2 1.6 3.5 3.8"/>',
 Opiniones: '<path d="M12 4.2l2.35 4.9 5.35.7-3.9 3.75.95 5.3L12 16.3l-4.75 2.55.95-5.3-3.9-3.75 5.35-.7z"/>',
};
const V = {
 A: { n: 'A · Blanco, trazo fino', bg: '#ffffff', fg: '#1d1d1f', sw: 1.15, aro: '#d2d2d7' },
 B: { n: 'B · Gris claro, trazo fino', bg: '#f5f5f7', fg: '#1d1d1f', sw: 1.15, aro: '#d2d2d7' },
 C: { n: 'C · Azul con luz, trazo fino', bg: 'linear-gradient(160deg,#2997ff 0%,#0071e3 55%,#0058b9 100%)', fg: '#ffffff', sw: 1.2, aro: '#d2d2d7' },
};
const svg = (d, v, px) => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" fill="none" stroke="${v.fg}" stroke-width="${v.sw}" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 640, height: 470 }, deviceScaleFactor: 2 });
const fila = v => `<div style="font:600 13px Inter;color:#6e6e73;margin:14px 0 8px 10px">${v.n}</div><div style="display:flex;gap:4px">` + Object.entries(I).map(([k, d]) => `<div style="text-align:center;font:500 12px Inter;color:#1d1d1f;width:100px"><div style="width:77px;height:77px;border-radius:50%;margin:0 auto 6px;padding:3px;border:1px solid ${v.aro}"><div style="width:77px;height:77px;border-radius:50%;background:${v.bg};display:grid;place-items:center">${svg(d, v, 34)}</div></div>${k}</div>`).join('') + '</div>';
await p.setContent(`<body style="margin:0;background:#fff;padding:6px 14px">${Object.values(V).map(fila).join('')}</body>`);
await p.screenshot({ path: 'tres-opciones.png' });
// portadas completas de cada opción (1080 × 1920, icono al tamaño que da 34/77 del círculo)
await p.close();
const q = await b.newPage({ viewport: { width: 1080, height: 1920 } });
for (const [vk, v] of Object.entries(V)) for (const [k, d] of Object.entries(I)) {
  await q.setContent(`<body style="margin:0;background:${v.bg};display:grid;place-items:center;height:1920px">${svg(d, v, 477)}</body>`);
  await q.screenshot({ path: `${vk}-${k.toLowerCase()}.jpg`, type: 'jpeg', quality: 93 });
}
await b.close();

// Pruebas del Worker que elige idioma (src/idioma.js). Uso: node --test test/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { decidir, enIngles } from '../src/idioma.js';

const pide = (ruta, { pais = 'US', idioma = 'en-US,en;q=0.9', cookie = '', ua = 'Mozilla/5.0 Safari', metodo = 'GET' } = {}) => {
  const r = new Request('https://propitae.es' + ruta, { method: metodo, headers: { 'accept-language': idioma, cookie, 'user-agent': ua } });
  Object.defineProperty(r, 'cf', { value: { country: pais } });
  return r;
};

test('parejas', () => {
  assert.equal(enIngles('/'), '/en/');
  assert.equal(enIngles('/financiacion/'), '/en/mortgage/');
  assert.equal(enIngles('/inmuebles/'), '/en/properties/');
  assert.equal(enIngles('/inmuebles/casa-en-venta-pioz-los-charquillos/'), '/en/properties/casa-en-venta-pioz-los-charquillos/');
  assert.equal(enIngles('/inmuebles/x/fotos/01.webp'), null);
  assert.equal(enIngles('/blog/'), null);
});

test('desde EE. UU. va al inglés, con la consulta', () => {
  assert.equal(decidir(pide('/')), '/en/');
  assert.equal(decidir(pide('/inmuebles/abc/?utm_source=wa')), '/en/properties/abc/?utm_source=wa');
});

test('desde España o un país hispano se queda en español', () => {
  assert.equal(decidir(pide('/', { pais: 'ES' })), null);
  assert.equal(decidir(pide('/', { pais: 'MX' })), null);
});

test('navegador en español, aunque sea desde fuera, se queda', () => {
  assert.equal(decidir(pide('/', { idioma: 'es-US,es;q=0.9,en;q=0.8' })), null);
});

test('la bandera manda sobre el país', () => {
  assert.equal(decidir(pide('/', { cookie: 'idioma=es' })), null);
  assert.equal(decidir(pide('/cita/', { pais: 'ES', idioma: 'es-ES', cookie: 'a=1; idioma=en' })), '/en/contact/');
});

test('buscadores y vistas previas no se tocan', () => {
  assert.equal(decidir(pide('/', { ua: 'Mozilla/5.0 (compatible; Googlebot/2.1)' })), null);
  assert.equal(decidir(pide('/', { ua: 'WhatsApp/2.23' })), null);
  assert.equal(decidir(pide('/', { metodo: 'HEAD' })), null);
});

test('páginas sin pareja no se tocan', () => {
  assert.equal(decidir(pide('/blog/')), null);
  assert.equal(decidir(pide('/vender/')), null);
});

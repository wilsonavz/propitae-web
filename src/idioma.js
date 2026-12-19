// Propitae · elige el idioma de propitae.es antes de servir la página.
//
// Solo corre en las páginas en español que tienen pareja en inglés (ver run_worker_first en wrangler.jsonc);
// todo lo demás (fotos, estilos, blog…) lo sirve Cloudflare directo, sin pasar por aquí.
//
// 1. Si el visitante ya eligió idioma con la bandera (cookie «idioma»), manda eso.
// 2. Si no, se mira el país desde el que entra (Cloudflare lo da en request.cf.country):
//    desde un país que no habla español, y si su navegador tampoco prefiere el español,
//    se le lleva a la misma página en inglés (/en/…).
// 3. A los buscadores y a las vistas previas de enlaces (WhatsApp, Facebook…) nunca se les cambia:
//    ven la página que piden, para que Google indexe las dos versiones (hreflang).
//
// Las parejas salen de tools/idiomas.py → src/pares.json (no se editan aquí).
import datos from './pares.json' with { type: 'json' };

const HISPANOS = new Set(['ES', 'MX', 'AR', 'CO', 'CL', 'PE', 'VE', 'EC', 'GT', 'CU', 'BO', 'DO', 'HN', 'PY',
  'SV', 'NI', 'CR', 'PA', 'UY', 'PR', 'GQ', 'AD']);
const ROBOTS = /bot|crawl|spider|slurp|facebookexternalhit|whatsapp|telegram|preview|lighthouse|headless/i;

export function enIngles(ruta) {
  if (datos.pares[ruta]) return datos.pares[ruta];
  const [es, en] = datos.fichas;
  const resto = ruta.startsWith(es) ? ruta.slice(es.length) : '';
  return /^[a-z0-9-]+\/$/.test(resto) ? en + resto : null;
}

function cookie(peticion, nombre) {
  const m = (peticion.headers.get('cookie') || '').match(new RegExp('(?:^|;\\s*)' + nombre + '=([a-z]+)'));
  return m ? m[1] : '';
}

export function prefiereEspanol(acepta) {
  const primero = (acepta || '').split(',')[0].trim().toLowerCase();
  return primero.startsWith('es');
}

export function decidir(peticion) {
  if (peticion.method !== 'GET') return null;
  const url = new URL(peticion.url);
  const destino = enIngles(url.pathname);
  if (!destino) return null;
  if (ROBOTS.test(peticion.headers.get('user-agent') || '')) return null;
  const elegido = cookie(peticion, 'idioma');
  if (elegido === 'es') return null;
  if (elegido !== 'en') {
    const pais = (peticion.cf && peticion.cf.country) || '';
    if (!pais || pais === 'XX' || pais === 'T1' || HISPANOS.has(pais)) return null;
    if (prefiereEspanol(peticion.headers.get('accept-language'))) return null;
  }
  return destino + url.search;
}

export default {
  async fetch(peticion, env) {
    const destino = decidir(peticion);
    if (destino) {
      return new Response(null, {
        status: 302,
        headers: { location: destino, 'cache-control': 'private, no-store', vary: 'Cookie, Accept-Language' },
      });
    }
    return env.ASSETS.fetch(peticion);
  },
};

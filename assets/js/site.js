// Propitae · común a todas las páginas

// Android: muestra la ayuda para abrir la tarjeta de contacto descargada
if (/Android/i.test(navigator.userAgent)) document.documentElement.classList.add('es-android');

// Aviso de cookies
(function () {
  var aviso = document.querySelector('.aviso-cookies');
  if (!aviso) return;
  var visto = false;
  try { visto = localStorage.getItem('avisoCookies') === '1'; } catch (e) {}
  if (!visto) aviso.hidden = false;
  var ok = aviso.querySelector('.aviso-cookies-ok');
  if (ok) ok.addEventListener('click', function () {
    aviso.hidden = true;
    try { localStorage.setItem('avisoCookies', '1'); } catch (e) {}
  });
})();

// Idioma: la bandera de la cabecera guarda la elección (cookie técnica «idioma», 1 año).
// Si el visitante no ha elegido y está fuera de España y Latinoamérica (por la zona horaria de su dispositivo,
// sin preguntar a nadie de fuera) y su navegador no está en español, se le lleva a la misma página en inglés.
// La bandera siempre manda. A los buscadores no se les cambia nada.
(function () {
  var enlace = document.querySelector('.b-idioma[data-idioma]');
  if (!enlace) return;
  enlace.addEventListener('click', function () {
    document.cookie = 'idioma=' + enlace.getAttribute('data-idioma') + '; Max-Age=31536000; Path=/; SameSite=Lax; Secure';
  });
  if (enlace.getAttribute('data-idioma') !== 'en' || !enlace.hasAttribute('data-pareja')) return;
  if (/bot|crawl|spider|slurp|preview|lighthouse|headless/i.test(navigator.userAgent)) return;
  var elegido = (document.cookie.match(/(?:^|;\s*)idioma=([a-z]+)/) || [])[1];
  if (elegido === 'es') return;
  function deFuera() {
    var idioma = String((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
    if (!idioma || idioma.indexOf('es') === 0) return false;
    var zona = '';
    try { zona = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    if (!zona) return false;
    return !/^(Europe\/(Madrid|Andorra)|Atlantic\/Canary|Africa\/(Ceuta|Malabo)|Pacific\/(Galapagos|Easter)|America\/(Argentina\/.*|Buenos_Aires|Cordoba|Mexico_City|Cancun|Merida|Monterrey|Matamoros|Chihuahua|Ciudad_Juarez|Ojinaga|Mazatlan|Bahia_Banderas|Hermosillo|Tijuana|Bogota|Lima|Caracas|Santiago|Punta_Arenas|Montevideo|Asuncion|La_Paz|Guayaquil|Guatemala|Tegucigalpa|El_Salvador|Managua|Costa_Rica|Panama|Havana|Santo_Domingo|Puerto_Rico))$/.test(zona);
  }
  if (elegido === 'en' || deFuera()) location.replace(enlace.getAttribute('href') + location.search + location.hash);
})();

// De qué red viene la visita: el mensaje de WhatsApp lo dice («propitae.es (Instagram)») y el CRM lo cuenta.
// Sale del propio enlace o del navegador de la app; no se guarda nada en el dispositivo.
(function () {
  var REDES = { instagram: 'Instagram', facebook: 'Facebook', tiktok: 'TikTok', youtube: 'YouTube', pinterest: 'Pinterest' };
  function red() {
    var ua = navigator.userAgent, q = new URLSearchParams(location.search), de = '';
    if (/Instagram/i.test(ua)) return 'instagram';
    if (/FBAN|FBAV/.test(ua)) return 'facebook';
    if (/musical_ly|BytedanceWebview|TikTok/i.test(ua)) return 'tiktok';
    de = (q.get('utm_source') || '').toLowerCase();
    if (REDES[de]) return de;
    try { de = new URL(document.referrer).hostname; } catch (e) { de = ''; }
    de = (de.match(/(?:^|\.)(instagram|facebook|tiktok|youtube|pinterest)\.[a-z.]+$/) || [])[1];
    return de || (q.get('fbclid') ? 'facebook' : '');
  }
  var de = red();
  if (!de) return;
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var u; try { u = new URL(a.href); } catch (x) { return; }
    if (u.hostname === 'wa.me' && u.pathname === '/34665288919') {
      var t = u.searchParams.get('text') || '';
      var m = '(' + REDES[de] + ')';
      if (!t || t.indexOf(m) > 0) return;
      a.href = 'https://wa.me/34665288919?text=' + encodeURIComponent(t.indexOf('propitae.es') < 0 ? t + '\n\n' + m : t.replace('propitae.es', 'propitae.es ' + m));
    } else if (u.origin === location.origin && a.getAttribute('href').charAt(0) !== '#' && !a.hasAttribute('download') && !/\.[a-z0-9]{2,5}$/i.test(u.pathname) && !u.searchParams.has('utm_source')) {
      u.searchParams.set('utm_source', de); a.href = u.href;  // sigue sabiéndose en la página siguiente
    }
  }, true);
})();

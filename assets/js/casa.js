/* Busco casa · propitae.es/casa · una pregunta por pantalla, como las landings de Clickia (15/12/2026).
   Envía a alta.propitae.es/l/casa (CRM + estudio de financiación). ?de=iglesia|colmena|amigo|redes marca el origen. */
(function () {
  'use strict';
  var URL_ALTA = 'https://alta.propitae.es/l/casa';
  var f = document.getElementById('f'); if (!f) return;
  var P = [].slice.call(f.querySelectorAll('.p'));
  var N = P.length - 2;                  // la última pregunta es el móvil; después, «hecho»
  var top = document.getElementById('top'), bar = f.querySelector('.barra'), env = document.getElementById('env'), err = document.getElementById('err');
  var i = 0, t0 = Date.now();
  var val = function (n) { var x = f.querySelector('input[name="' + n + '"]:checked'); return x ? x.value : ''; };
  // Sin ingresos no se pregunta de dónde vienen
  var salta = function (j) { return P[j] && P[j].getAttribute('data-n') === 'tipo' && val('ingresos') === '0'; };
  function pinta() {
    P.forEach(function (p, j) { p.classList.toggle('on', j === i); });
    var q = i > 0 && i <= N; top.classList.toggle('on', q);
    var pc = Math.round(100 * i / N); document.getElementById('b').style.width = pc + '%'; bar.setAttribute('aria-valuenow', pc);
    document.getElementById('n').textContent = q ? i + '/' + N : '';
    var nm = (f.nombre.value.trim().split(/\s+/)[0] || '').slice(0, 30);
    document.getElementById('sal').textContent = nm || 'Perfecto'; document.getElementById('sal2').textContent = nm || 'gracias';
    err.textContent = ''; window.scrollTo(0, 0);
    var x = P[i].querySelector('input.tx'); if (x && matchMedia('(hover:hover)').matches) setTimeout(function () { x.focus(); }, 320);
  }
  function sig() { if (i < N) { i++; if (salta(i)) i++; pinta(); } }
  function atras() { if (i > 0) { i--; if (salta(i)) i--; pinta(); } }
  function valida() {
    var ok = f.tel.value.replace(/\D/g, '').length >= 9 && f.c_priv.checked;
    env.disabled = !ok; return ok;
  }
  f.addEventListener('click', function (e) { var b = e.target.closest('.sg'); if (b && !b.disabled) sig(); });
  document.getElementById('at').addEventListener('click', atras);
  f.addEventListener('input', function (e) {
    var t = e.target;
    if (t.classList.contains('tx')) { var b = t.closest('.p').querySelector('.sg[data-req]'); if (b) b.disabled = t.value.trim().length < 2; }
    valida();
  });
  f.addEventListener('change', function (e) {
    if (e.target.type === 'radio') { var b = e.target.closest('.p').querySelector('.sg[data-req]'); if (b) b.disabled = false; }
    valida();
  });
  f.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.classList.contains('tx') && i < N) { e.preventDefault(); var b = P[i].querySelector('.sg'); if (b && !b.disabled) sig(); }
  });
  function datos() {
    var ing = Number(val('ingresos')) || 0, adultos = Number(val('adultos')) || 1;
    var q = new URLSearchParams(location.search), de = (q.get('de') || q.get('utm_source') || '').toLowerCase();
    return {
      quiere: val('quiere') || 'nose', zona: f.zona.value.trim(),
      adultos: adultos, ninos: Number(val('ninos')) || 0,
      cuota_max: Number(val('cuota')) || 0,
      personas: ing ? [{ relacion: 'Entre todos', tipo: val('tipo'), neto: ing }] : [],
      ahorros: val('ahorros') || 'nada', fecha_entrada: val('fecha_entrada') || 'flexible',
      nombre: f.nombre.value.trim(), tel: f.tel.value.trim(), como: de || 'web', hora: 'cualquiera',
      consent: { privacidad: f.c_priv.checked, financiera: f.c_fin.checked, publicar: f.c_pub.checked, whatsapp: f.c_priv.checked },
      web: f.web.value, segundos: Math.round((Date.now() - t0) / 1000), landing: 1,
    };
  }
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    if (i !== N || !valida()) { err.textContent = f.c_priv.checked ? 'Revisa el número de móvil.' : 'Marca la primera casilla para poder llamarte.'; return; }
    env.disabled = true; env.textContent = 'Enviando…';
    fetch(URL_ALTA, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(datos()) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (r) {
        if (!r.ok || !r.j.ok) throw (r.j && r.j.error) || 0;
        if (r.j.frase) document.getElementById('frase').textContent = r.j.frase;
        if (r.j.reserva) { var a = document.getElementById('reserva'); a.href = r.j.reserva; a.hidden = false; }
        i = N + 1; pinta();
      })
      .catch(function (x) {
        err.textContent = typeof x === 'string' ? x : 'No se ha podido enviar. Inténtalo de nuevo.';
        env.disabled = false; env.textContent = 'Enviar';
      });
  });
  pinta();
})();

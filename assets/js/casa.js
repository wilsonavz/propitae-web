// Propitae · formulario «Busco casa» (/casa/) · 14/12/2026
// Una pregunta por pantalla, 8 pasos. Los datos van al CRM por su puerta pública:
//   POST alta.propitae.es/l/casa → ficha, demanda, estudio de financiación, guion de la llamada y enlace de reserva
//   (código en propitae-crm/src/captacion/casa.js). Si la puerta no responde, se manda por email para no perder a nadie.
(function () {
  'use strict';
  var ALTA = document.body.getAttribute('data-alta') || 'https://alta.propitae.es';
  var EMAIL = 'https://formsubmit.co/ajax/hola@propitae.es';
  var form = document.getElementById('form-casa');
  if (!form) return;
  var pasos = Array.prototype.slice.call(form.querySelectorAll('.casa-paso'));
  var estado = document.getElementById('casa-estado');
  var bAtras = form.querySelector('.casa-atras'), bSig = form.querySelector('.casa-siguiente'), bEnviar = form.querySelector('.casa-enviar');
  var barra = form.querySelector('.casa-barra span'), num = form.querySelector('.casa-paso-num');
  var lista = form.querySelector('.casa-personas');
  var actual = 0, inicio = Date.now();

  function $$(sel, raiz) { return Array.prototype.slice.call((raiz || form).querySelectorAll(sel)); }
  function valor(nombre) {
    var el = form.elements[nombre];
    if (!el) return '';
    if (el.length && !el.tagName) { for (var i = 0; i < el.length; i++) if (el[i].checked) return el[i].value; return ''; }
    if (el.type === 'checkbox') return el.checked;
    return String(el.value || '').trim();
  }
  function normTel(t) {
    var d = String(t || '').replace(/\D/g, '');
    if (d.indexOf('00') === 0) d = d.slice(2);
    if (d.length === 11 && d.indexOf('34') === 0) d = d.slice(2);
    return d;
  }
  function aviso(texto) { estado.textContent = texto; estado.className = 'cap-estado error'; }

  // ---------- personas que aportan ----------
  var TIPOS = [['', 'Elige'], ['fijo', 'Contrato fijo'], ['temporal', 'Contrato temporal'], ['autonomo', 'Autónomo'], ['pension', 'Pensión'], ['ayudas', 'Ayudas o prestación'], ['sin_contrato', 'Trabaja sin contrato']];
  var RELACION = ['Yo', 'Mi pareja', 'Hijo o hija', 'Otro familiar', 'Otra persona'];
  var ANTIG = ['', 'Menos de 6 meses', 'De 6 meses a 1 año', 'De 1 a 3 años', 'Más de 3 años'];
  function select(nombre, opciones, valores) {
    var s = document.createElement('select'); s.setAttribute('data-k', nombre);
    opciones.forEach(function (o, i) { var op = document.createElement('option'); op.value = valores ? valores[i] : o; op.textContent = o || 'Elige'; s.appendChild(op); });
    return s;
  }
  function campo(texto, el, pista) {
    var l = document.createElement('label'); l.className = 'cap-campo'; l.appendChild(document.createTextNode(texto));
    if (pista) { var sm = document.createElement('small'); sm.textContent = ' ' + pista; l.appendChild(sm); }
    l.appendChild(el); return l;
  }
  function persona(primera) {
    var n = lista.children.length;
    var caja = document.createElement('div'); caja.className = 'casa-persona';
    var cab = document.createElement('div'); cab.className = 'casa-persona-cab';
    var t = document.createElement('span'); t.textContent = 'Persona ' + (n + 1); cab.appendChild(t);
    if (!primera) { var q = document.createElement('button'); q.type = 'button'; q.className = 'casa-quitar'; q.textContent = 'Quitar'; q.addEventListener('click', function () { caja.remove(); renumerar(); }); cab.appendChild(q); }
    caja.appendChild(cab);
    var rel = select('relacion', RELACION); if (!primera) rel.selectedIndex = 1;
    var fila1 = document.createElement('div'); fila1.className = 'cap-fila';
    fila1.appendChild(campo('Quién es', rel));
    var edad = document.createElement('input'); edad.type = 'number'; edad.min = '16'; edad.max = '99'; edad.inputMode = 'numeric'; edad.setAttribute('data-k', 'edad'); edad.placeholder = '30';
    fila1.appendChild(campo('Edad', edad));
    caja.appendChild(fila1);
    caja.appendChild(campo('Tipo de ingreso', select('tipo', TIPOS.map(function (x) { return x[1]; }), TIPOS.map(function (x) { return x[0]; }))));
    var fila2 = document.createElement('div'); fila2.className = 'cap-fila';
    var neto = document.createElement('input'); neto.type = 'number'; neto.min = '0'; neto.max = '50000'; neto.step = '10'; neto.inputMode = 'numeric'; neto.setAttribute('data-k', 'neto'); neto.placeholder = '1.400';
    fila2.appendChild(campo('Neto al mes', neto, '(€)'));
    fila2.appendChild(campo('Desde cuándo', select('antiguedad', ANTIG)));
    caja.appendChild(fila2);
    lista.appendChild(caja);
  }
  function renumerar() { $$('.casa-persona', lista).forEach(function (c, i) { c.querySelector('.casa-persona-cab span').textContent = 'Persona ' + (i + 1); }); }
  function personas() {
    return $$('.casa-persona', lista).map(function (c) {
      var o = {}; $$('[data-k]', c).forEach(function (el) { o[el.getAttribute('data-k')] = el.value; }); return o;
    });
  }
  persona(true);
  form.querySelector('.casa-mas').addEventListener('click', function () { if (lista.children.length < 6) persona(false); });

  // ---------- campos que aparecen según la respuesta ----------
  function mostrarSi(nombre, val, sel) {
    $$('input[name="' + nombre + '"]').forEach(function (r) { r.addEventListener('change', function () { form.querySelector(sel).hidden = valor(nombre) !== val; }); });
  }
  mostrarSi('alquila_ahora', '1', '.casa-si-alquila');
  mostrarSi('deudas', 'si', '.casa-si-deudas');

  // ---------- pasos ----------
  function ver(i) {
    actual = i;
    pasos.forEach(function (p, k) { p.hidden = k !== i; });
    bAtras.hidden = i === 0;
    bSig.hidden = i === pasos.length - 1;
    bEnviar.hidden = i !== pasos.length - 1;
    barra.style.width = ((i + 1) / pasos.length * 100) + '%';
    num.textContent = 'Paso ' + (i + 1) + ' de ' + pasos.length;
    estado.textContent = '';
    var t = pasos[i].querySelector('.casa-titulo'); if (t && i > 0) { t.setAttribute('tabindex', '-1'); t.focus({ preventScroll: true }); }
    if (i > 0) form.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function pasoValido(i) {
    if (i === 0 && !valor('quiere')) { aviso('Elige una opción para seguir.'); return false; }
    return true;
  }
  bSig.addEventListener('click', function () { if (pasoValido(actual)) ver(actual + 1); });
  bAtras.addEventListener('click', function () { ver(actual - 1); });
  $$('input[name="quiere"]').forEach(function (r) { r.addEventListener('change', function () { setTimeout(function () { if (actual === 0) ver(1); }, 250); }); });
  ver(0);

  // ---------- envío ----------
  function datos() {
    var marcadas = $$('input[name="zonas_extra"]:checked').map(function (x) { return x.value; });
    return {
      quiere: valor('quiere'), trabajo: valor('trabajo'), colegio: valor('colegio'), viaje_min: valor('viaje_min'), zona: valor('zona'), zonas_extra: marcadas,
      adultos: valor('adultos'), ninos: valor('ninos'), mascotas: !!valor('mascotas'), hab_min: valor('hab_min'), fecha_entrada: valor('fecha_entrada'),
      cuota_comoda: valor('cuota_comoda'), cuota_max: valor('cuota_max'), personas: personas(), avalista: valor('avalista'), ahorros: valor('ahorros'),
      residencia: valor('residencia'), anos_madrid: valor('anos_madrid'), alquila_ahora: !!valor('alquila_ahora'), alquiler_actual: valor('alquiler_actual'),
      motivo: valor('motivo'), deudas: valor('deudas'), deudas_mes: valor('deudas_mes'), cuentanos: valor('cuentanos'),
      nombre: valor('nombre'), tel: valor('tel'), email: valor('email'), como: valor('como'), hora: valor('hora'), web: valor('web'),
      consent: { privacidad: !!valor('privacidad'), financiera: !!valor('financiera'), publicar: !!valor('publicar'), whatsapp: !!valor('whatsapp') },
      segundos: Math.round((Date.now() - inicio) / 1000), url: location.href,
    };
  }
  function hecho(r) {
    var caja = document.getElementById('casa-hecho');
    caja.querySelector('.casa-hecho-titulo').textContent = r.titulo || 'Gracias. Te llamamos.';
    caja.querySelector('.casa-hecho-frase').textContent = r.frase || 'Hemos recibido tus datos. Te llamamos en cuanto podamos.';
    var b = caja.querySelector('.casa-reserva');
    if (r.reserva) { b.href = r.reserva; b.hidden = false; }
    form.hidden = true; caja.hidden = false; caja.focus();
  }
  function porEmail(d) {
    var f = new FormData();
    f.append('_subject', 'Busco casa · ' + d.nombre); f.append('_template', 'table'); f.append('_captcha', 'false');
    f.append('datos', JSON.stringify(d, null, 1));
    return fetch(EMAIL, { method: 'POST', headers: { Accept: 'application/json' }, body: f }).then(function (r) { return r.ok; }).catch(function () { return false; });
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    estado.textContent = '';
    if (!valor('nombre')) { aviso('Escribe tu nombre.'); form.elements.nombre.focus(); return; }
    if (!/^[6789]\d{8}$/.test(normTel(valor('tel')))) { aviso('Revisa el teléfono: tiene que ser un número español de 9 cifras.'); form.elements.tel.focus(); return; }
    if (!valor('privacidad')) { aviso('Para continuar tienes que aceptar que tratemos tus datos.'); form.elements.privacidad.focus(); return; }
    var d = datos();
    bEnviar.disabled = true; bEnviar.textContent = 'Enviando…';
    fetch(ALTA + '/l/casa', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(d) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, j: j }; }); })
      .then(function (res) {
        if (res.status === 200 && res.j.ok) return hecho(res.j);
        if (res.status === 400 || res.status === 429) { aviso(res.j.error || 'Revisa los datos.'); bEnviar.disabled = false; bEnviar.textContent = 'Enviar'; return; }
        throw new Error('puerta');
      })
      .catch(function () { return porEmail(d).then(function () { hecho({}); }); });
  });
})();

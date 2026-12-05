// Propitae · portada: «Casas en venta» se rellena desde inmuebles/inmuebles.json
// Muestra hasta 3 inmuebles «En venta» (los más recientes primero). Si falla, se queda el HTML de la página.
(function () {
  var lista = document.getElementById('casas-lista');
  if (!lista || !window.fetch) return;

  function txt(v) {
    return String(v == null ? '' : v).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function euros(n) {
    return Number(n).toLocaleString('es-ES', { maximumFractionDigits: 0 }) + ' €';
  }
  function remate(t) {
    if (!t) return '';
    return t.charAt(0).toUpperCase() + t.slice(1);
  }

  fetch('inmuebles/inmuebles.json', { cache: 'no-cache' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      if (!d || !d.inmuebles) return;
      var casas = d.inmuebles.filter(function (i) { return i.estado === 'En venta'; });
      casas.sort(function (a, b) { return String(b.fecha || '').localeCompare(String(a.fecha || '')); });
      casas = casas.slice(0, 3);
      if (!casas.length) { var s = document.getElementById('casas'); if (s) s.hidden = true; return; }
      lista.className = 'casas-lista' + (casas.length === 3 ? ' tres' : '');
      lista.innerHTML = casas.map(function (i) {
        var foto = i.fotos && i.fotos[0] ? i.fotos[0][0] : '01';
        var url = 'inmuebles/' + i.slug + '/';
        var pills = [];
        if (i.habitaciones) pills.push(i.habitaciones + ' hab.');
        if (i.banos) pills.push(i.banos + (i.banos === 1 ? ' baño' : ' baños'));
        if (i.superficie) pills.push(i.superficie + ' m²');
        return '<a class="casa lift zoom" href="' + url + '">' +
          '<span class="casa-foto"><img src="' + url + 'fotos/' + txt(foto) + '-m.webp" alt="' + txt(i.titulo) + '" width="800" height="533" loading="lazy">' +
          (i.titulo_remate ? '<span class="casa-etq">' + txt(remate(i.titulo_remate)) + '</span>' : '') + '</span>' +
          '<span class="casa-tx"><strong class="casa-precio">' + euros(i.precio) + '</strong>' +
          '<span class="casa-tit">' + txt(i.titulo) + '</span>' +
          '<span class="casa-pills">' + pills.map(function (p) { return '<span>' + txt(p) + '</span>'; }).join('') + '</span></span></a>';
      }).join('');
    })
    .catch(function () {});
})();

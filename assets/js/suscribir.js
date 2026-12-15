// Propitae · blog: suscripción por temas (Escritos, en Clickia). Sin JavaScript, el formulario se envía igual
// y Clickia responde con la página «Revisa tu correo».
(function () {
  document.querySelectorAll('[data-suscribir]').forEach(function (f) {
    var estado = f.querySelector('.estado');
    var boton = f.querySelector('button[type="submit"]');
    function decir(t, error) { estado.hidden = false; estado.textContent = t; estado.classList.toggle('estado--error', !!error); }
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!f.querySelector('input[name="temas"]:checked')) return decir('Elige al menos un tema.', true);
      boton.disabled = true;
      fetch(f.action, { method: 'POST', headers: { accept: 'application/json' }, body: new URLSearchParams(new FormData(f)) })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (x) {
          if (!x.ok) throw new Error(x.j.mensaje || 'No se ha podido enviar.');
          f.querySelector('input[type="email"]').value = '';
          decir('Listo. Revisa tu correo y pulsa el enlace para confirmar.');
        })
        .catch(function (err) { decir(err.message || 'No se ha podido enviar. Inténtalo de nuevo.', true); })
        .then(function () { boton.disabled = false; });
    });
  });
})();

# Dosieres de inmuebles

Desde el 10/12/2026 los dosieres salen solos: `tools/dosier.py` hace uno por inmueble (propios de `inmuebles/inmuebles.json` y de la red de `inmuebles/red.json`) con la plantilla de la marca actual (Biblioteca: blanco y gris claro, Inter, un solo azul, fotos redondeadas). La acción «Generar páginas» lo ejecuta en cada cambio y solo rehace los que cambian (`dossier/huellas.json`).

- PDF en la ruta del campo `dossier` del inmueble o, si no tiene, en `/dossier/<slug>-PROPITAE.pdf`. Portada de 720 × 405 en `dossier/portadas/`.
- La ficha web enseña «Descargar el dosier» cuando el PDF existe.
- Páginas: portada, cifras, la casa, lo que la hace única, fotos (hasta 12), ficha técnica, potencial (si lo tiene) y cierre con Wilson y Alexandra.
- A mano: `python3 tools/dosier.py` (los que falten), `--todos` (todos) o `--html SLUG` (HTML para revisar). Si cambias la plantilla, cambia `VERSION` y se rehacen todos.
- Solo datos del anuncio y lo que se ve en las fotos; nunca datos del propietario ni dirección exacta.

`ejemplo-san-fernando.html` es la plantilla antigua hecha a mano; se guarda solo como referencia.

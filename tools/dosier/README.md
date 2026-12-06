# Plantilla de dosieres de inmuebles

Dosier en PDF apaisado (1440 × 810 px), con el mismo diseño que los de Pioz y San Fernando de Henares.

## Cómo se hace uno nuevo
1. Copia `ejemplo-san-fernando.html` a una carpeta de trabajo, una carpeta `img/` con las fotos (`f1.jpg`, `f3.jpg`…), la marca sale de la Biblioteca (`https://biblioteca.clickia.io/v1/marca/propitae-tinta.svg`) y `equipo.jpg` (se sacan de la última página de cualquier dosier publicado con `pdfimages`).
2. Cambia textos, cifras, fotos y la referencia. Solo lo que diga el anuncio o se vea en las fotos; nada de datos del propietario ni dirección exacta.
3. Genera el PDF:
   `google-chrome --headless=new --no-sandbox --no-pdf-header-footer --print-to-pdf=salida.pdf --virtual-time-budget=5000 file://$PWD/dossier.html`
4. Súbelo a `dossier/` con el nombre `<Tipo>-en-venta-en-<Municipio>-PROPITAE.pdf`, su portada en `dossier/portadas/` (720 × 405) y la entrada en `dossier/lista.json`.
5. Ficha web: bloque nuevo en `inmuebles/inmuebles.json`, fotos en `inmuebles/<slug>/fotos/` (`NN.webp` grande y `NN-m.webp` de 800 px) y `compartir.jpg` (1200 × 630). La acción de GitHub genera la página.

Páginas del ejemplo: portada, cifras, la propiedad, lo que la hace única, fotos por estancias, potencial, ficha técnica y cierre con Wilson y Alexandra.

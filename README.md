# propitae.es

Web estática de Propitae. Desde el 13/12/2026 la publica Cloudflare (Worker `propitae-web`, solo archivos estáticos, plan gratis): cada push a `main` sale solo (Workers Builds). No necesita instalar nada ni compilar. El repositorio es privado.

- `wrangler.jsonc`: configuración de Cloudflare (404 propio y barras finales como antes).
- `.assetsignore`: lo que no se publica (`tools/`, `.github/`, este README…).

## Estructura

```
/                          Portada (index.html)
/equipo/                   Equipo
/equipo/wilson-vasquez/    Tarjeta digital: index.html, .vcf (guardar contacto), qr.png y qr.svg
/equipo/alexandra-pilapanta/
/blog/                     Blog con suscripción por temas (las altas van a Escritos, l.clickia.io/e/propitae)
/blog/plantilla-articulo/  Plantilla del artículo (no se indexa)
/vender/  /cita/           Captación de vendedores y reserva de cita
/casa/                     «Busco casa»: una pregunta por pantalla (entra en la Planta del CRM)
/personal-shopper/  /financiacion/  /gestiones/  /ayuda/   Servicios (/ayuda no se indexa)
/dossier/                  Dosieres PDF de inmuebles (no se indexa; solo dosieres comerciales, NUNCA datos personales)
/inmuebles/                Catálogo de inmuebles, nuestros y de la red Huspy (tools/red.py)
/herramientas/             Accesos internos del equipo (no se indexa; NO poner datos de clientes)
/aviso-legal/  /privacidad/  /cookies/   Páginas legales (borrador)
/gracias/                  Página tras enviar el formulario (no se indexa)
/404.html                  Página de error
/.well-known/security.txt  Contacto para avisar de fallos de seguridad
/assets/css/               Estilos (copia propia de la Biblioteca, propitae.css y marca.css)
/tools/                    Generadores: generar.py (catálogo, blog, sitemap, llms), red.py (inmuebles de la red), portales.py (ficheros para portales y Pinterest), red_al_dia.py (altas, bajas y precios diarios de la red; la acción «Red al día» las publica solas), dosier.py, blog/ (un .md por artículo), blog-como-escribir.md (ficha corta para escribir un artículo), cabecera.html y pie.html
/assets/js/main.js         Formulario de contacto
/assets/img/               Imágenes, logos e iconos
/assets/fonts/             Tipografías Inter Tight e Instrument Serif (licencia OFL)
/robots.txt  /sitemap.xml  /llms.txt  /site.webmanifest
/.nojekyll                 Evita que GitHub procese la web con Jekyll
/CNAME                     Restos de GitHub Pages (no se publica)
```

Cada página vive en su carpeta como `index.html`, así las direcciones quedan limpias:
`propitae.es/equipo/wilson-vasquez/`.

## Inglés (desde el 19/12/2026)

- **Versión en inglés en `/en/`**: portada (`en/index.html`), comprar (`en/buy/`), hipoteca (`en/mortgage/`) y contacto (`en/contact/`) se editan a mano; el catálogo y las fichas (`en/properties/`) los hace `tools/ingles.py` desde los mismos datos (red.json se traduce solo; los inmuebles propios llevan su bloque `"en"` en `inmuebles.json`). Las fotos son las de `/inmuebles/`.
- **Bandera ES/EN** en la cabecera de todas las páginas: lleva a la misma página en el otro idioma si existe (`tools/idiomas.py`, que también pone las etiquetas `hreflang`). Al pulsarla se guarda la cookie técnica `idioma` (1 año).
- **Por país**: hoy la web la sirve GitHub Pages, así que lo hace `assets/js/site.js` en el navegador: quien no ha elegido idioma, tiene el navegador en otro idioma y está fuera de España y Latinoamérica (zona horaria del dispositivo) va a la misma página en inglés. La bandera siempre manda; buscadores y vistas previas no se tocan. Si la web pasa a Cloudflare, el Worker `src/idioma.js` hace lo mismo en el servidor, por país (pruebas: `node --test test/*.test.mjs`).
- Para añadir una página en inglés: créala en `/en/…`, añade la pareja en `PARES` de `tools/idiomas.py` y su ruta en `run_worker_first` de `wrangler.jsonc`.

## Portales y Pinterest (desde el 30/12/2026)

`tools/portales.py` deja dos ficheros que se rehacen solos cada vez que cambia el catálogo:

- **`https://propitae.es/portales/inmuebles.xml`**: formato Kyero 3, para los portales que cargan inmuebles por enlace. Solo casas con letra del certificado energético (obligatoria en un anuncio), con 5 fotos o más y terminadas. Sin validar todavía con ningún portal: el primero que se conecte confirma el formato.
- **`https://propitae.es/portales/pinterest.xml`**: RSS con una imagen vertical por casa. Sin precio, porque un pin no se actualiza. Las de `tools/redes/fotos-flojas.json` no entran.

Prueba: `python3 test/portales_test.py`.

## Que nos encuentren (desde el 30/12/2026)

- `sitemap.xml` lleva la fecha real del último cambio de cada ficha (la huella vive en `tools/mapa.json`, no se edita) y todas sus fotos, para Google Imágenes.
- `tools/avisar.py` avisa a Bing y a los buscadores que comparten IndexNow de lo que cambia, sin cuenta. Google lee el mapa por su cuenta. Prueba: `python3 test/buscadores_test.py`.

## YouTube (preparado el 30/12/2026, apagado)

`tools/redes/youtube.py` sube al canal de Propitae el vídeo del día, el mismo de Instagram y Facebook, uno al día. Si un día hay dos, sube el recorrido. El precio va en la descripción con su fecha, nunca en el título. Lo subido se apunta en `tools/redes/publicado-youtube.json`.

Para encenderlo:

1. Canal de YouTube de Propitae.
2. Proyecto en Google Cloud con «YouTube Data API v3», aplicación **en producción** (en pruebas la llave caduca a los 7 días) y permisos `youtube.upload` y `youtube.readonly`.
3. Secretos `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN` en este repositorio.
4. Acción «Vídeos del día» con la opción `youtube`: dice a qué canal llega la llave, sin subir nada.
5. En `tools/redes/youtube.json`, el identificador en `canal` y `"encendido": true`. Si la llave es de otro canal, no sube.

Prueba: `python3 test/youtube_test.py`.

## Publicar un artículo

**Desde el 15/12/2026 los artículos se escriben y aprueban en Escritos** (app.clickia.io/escritos, repositorio `clickia-app`): al publicar, Escritos deja `tools/blog/<slug>.md` aquí y `tools/generar.py` rehace el blog. Voz: `propitae-empresa/marca/voz-articulos.md`. Los pasos a mano de abajo quedan como respaldo.

1. Copia `blog/plantilla-articulo/` y renombra la carpeta con la URL (minúsculas, guiones, sin tildes).
2. Edita título, descripción, URL canónica, fechas y el bloque `application/ld+json`.
3. Cambia `robots` a `index, follow`.
4. Añade la tarjeta en `blog/index.html` y la URL en `sitemap.xml`.

## Añadir una persona al equipo

Copia una carpeta de `equipo/`, cambia los datos, el `.vcf` y genera su QR con la URL nueva.

## Pendiente

- Revisión de los textos legales por un profesional (recomendable).

## Añadir un dosier

1. Sube el PDF a `dossier/` con un nombre claro, sin espacios ni tildes: `Casa-en-venta-en-Pioz-PROPITAE.pdf`.
2. (Opcional) Sube una portada de 16:9 a `dossier/portadas/` con el mismo nombre en `.jpg`.
3. Añade su bloque en `dossier/lista.json` (título, zona, precio, archivo, portada, estado, fecha).
   La página `propitae.es/dossier/` lo muestra sola, ordenada de más reciente a más antigua.
4. Cuando el inmueble se venda, cambia `estado` a «Vendido» o quita el bloque y el PDF.

## Formulario de contacto

Envía a hola@propitae.es mediante FormSubmit (formsubmit.co), sin servidor propio.
- La primera vez que alguien lo use, FormSubmit enviará un email de activación a hola@propitae.es: hay que pulsar el enlace.
- Antirrobots: suma sencilla + campo trampa oculto.
- Tras activarlo, FormSubmit ofrece un alias aleatorio para no mostrar el email en el código: se puede cambiar en `index.html` y `assets/js/main.js`.

## Seguridad

- Política de seguridad de contenidos (CSP) en cada página: solo se cargan recursos de la propia web y el envío a formsubmit.co.
- Sin cookies, sin scripts de terceros, tipografías en local.
- En GitHub: activa la verificación en dos pasos, marca "Enforce HTTPS" en Settings › Pages y verifica el dominio en Settings › Pages (o en la configuración de tu cuenta) para evitar que otro lo use.
- No subas nunca contraseñas, claves ni datos de clientes al repositorio: todo lo que hay aquí es público.

## Mapas al día
Una sección nueva de la web se apunta, en el mismo PR, en «Estructura» de este README, en `propitae-empresa/sistemas/web.md` y en el mapa de webs (`matriz/referencia/mapa-de-webs.md`). Lo comprueba `python3 matriz/eficiencia/mapas.py`.

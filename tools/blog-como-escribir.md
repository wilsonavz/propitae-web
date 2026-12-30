# Cómo se publica un artículo del blog (ficha corta para el agente)

Esta ficha sustituye a leer el README, el blog en HTML y varios artículos enteros (17/12/2026, ahorro de consumo). Lo demás solo si algo no cuadra.

## Qué se toca

Un solo archivo nuevo: `tools/blog/<slug>.md` (en esa carpeta solo van artículos: cada `.md` se publica) (slug en minúsculas, con guiones y sin tildes) y su foto en `assets/img/blog/`. **No se edita a mano** `blog/index.html`, `sitemap.xml` ni `llms.txt`: los rehace `tools/generar.py` solo (la Action «Generar páginas» lo lanza al fusionar en `main`). Para verlo antes: `pip install markdown Pillow && python3 tools/generar.py`.

## Formato del archivo

Arriba, un JSON; después una línea `---` y el texto en Markdown (empieza por `## `, sin título `#`: el título sale del JSON).

```json
{
  "orden": 31,
  "titulo": "Título humano, como lo diría Wilson",
  "titulo_seo": "Palabra clave al principio: lo que buscaría la gente (≤ 60 caracteres)",
  "descripcion": "Para Google, 140-160 caracteres: qué resuelve el artículo.",
  "entradilla": "Dos o tres frases cortas que enganchan.",
  "categoria": "Vender | Comprar | Hipotecas | Inversión",
  "autor": "wilson",
  "fecha": "AAAA-MM-DD",
  "modificado": "AAAA-MM-DD",
  "claves": ["4 o 5 búsquedas reales"],
  "respuesta": "La respuesta corta en 2-3 frases, con <strong> en los datos clave (sale arriba y la leen los asistentes de IA).",
  "faq": [["Pregunta", "Respuesta"], ["…", "…"]],
  "fuentes": [["Organismo · Título", "https://fuente-oficial"]],
  "cta": ["Pregunta corta", "Qué hacemos por ti, en una frase.", "Texto del botón", "vender/ | casa/ | inmuebles/ | financiacion/"],
  "imagen": "/assets/img/blog/<slug>.jpg",
  "imagen_alt": "Qué se ve, en una frase"
}
```

- `orden`: el mayor de `grep -h '"orden"' tools/blog/*.md` más uno.
- `faq`: 3 o 4 preguntas. `fuentes`: solo oficiales (BOE, Banco de España, Comunidad de Madrid, Agencia Tributaria, Catastro, Registradores, ayuntamientos), con datos del año en curso.
- Un ejemplo completo y bueno: `tools/blog/hipoteca-denegada-que-hacer.md`. Si dudas, mira ese y nada más.

## Texto

- Voz: `propitae-empresa/marca/voz-articulos.md`. Lee su índice y las secciones «Lo que siempre hace», «Lo que nunca», «Fijo de marca» y «Antes de entregar»; el resto solo si hace falta.
- 900-1.400 palabras. Empieza hablando con una persona (una pregunta o algo que le pasó a Wilson, sin inventar clientes ni anécdotas). Secciones `##` y `###`, frases cortas, datos en vez de adjetivos, una tarea para esta semana.
- Zona: «Madrid». Nunca «Torrejón y el Corredor del Henares» ni «toda España». Al comprador no se le cobra nada. Sin prometer plazos.
- No repitas tema: `ls tools/blog/`.
- Antes de publicar: `python3 ../propitae-empresa/marca/filtro-frases-ia.py tools/blog/<slug>.md` y deja a cero la lista «Fuera».

## Foto

Ningún artículo sin foto. Apaisada, ≥ 1.600 px, real y del tema (Unsplash o propia; nunca de portales ni de un cliente), sin texto ni caras en primer plano, no repetida. `python3 tools/foto_blog.py <slug> <foto.jpg>` deja las tres copias en `assets/img/blog/`.

## Publicar

Rama nueva, commit de `tools/blog/<slug>.md` y `assets/img/blog/<slug>*`, pull request en `wilsonavz/propitae-web` y, con las comprobaciones en verde y sin conflictos, fusionar a `main` (aprobación automática de Wilson). La Action rehace blog, sitemap y llms.

**Los que prepara el programa** (30/12/2026): el CRM los deja en «Para aprobar» y, al pulsar Publicar, lanza la acción «Artículo del blog» (`tools/articulo.py`), que escribe aquí el `.md`. Sin pull request. Si ya existe `assets/img/blog/<slug>.jpg`, usa esa foto; si no, la de su categoría.

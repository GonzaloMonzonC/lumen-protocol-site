# lumen-protocol-site

**Web de documentación de [`lumen-protocol`](https://github.com/GonzaloMonzonC/lumen-protocol).**
147 documentos en 9 carpetas, con árbol de navegación, buscador estático, parejas
EN/ES (`X.md` / `X_ES.md`), conmutador de idioma y páginas bilingües.

- **Web:** [lumen-protocol.cadences.app](https://lumen-protocol.cadences.app)
- **Motor y nodo:** [lumen-protocol](https://github.com/GonzaloMonzonC/lumen-protocol) · [lumen-mvm.cadences.app](https://lumen-mvm.cadences.app)
- **Motor en el navegador:** [lumen-wasm.cadences.app](https://lumen-wasm.cadences.app)

## Cómo funciona

El sitio **no se escribe**: se genera recorriendo `lumen-protocol/docs`.

```bash
python tools/site_gen.py --docs ../lumen-protocol/docs --out site
```

Decisiones que no son de estilo:

| | |
|---|---|
| **El árbol sale del sistema de ficheros** | una lista hecha a mano se queda vieja en silencio (ya pasó con los índices de los otros dos sitios) |
| **La portada es `docs/INDEX.md`** | el mapa canónico ya existe; la web no inventa otro |
| **Buscador estático** (`search.json`) | 147 documentos sin buscar no se navegan; sin dependencias ni servidor |
| **Enlaces que salen de `docs/` van a GitHub** | `../QUICKSTART.md` no puede ser un enlace muerto en la web |
| **Parejas de idioma desde `docs/TRANSLATIONS.md`** | `X.md` = inglés, `X_ES.md` = español; se lee la tabla `TRANSLATIONS.md` (cubre también nombres distintos) → enlace `idioma` en la cabecera + aviso en cada página si no hay traducción |
| **Interfaz EN/ES** (`tools/i18n.js` → `site/i18n.js`) | botón EN/ES en la cabecera (data-en/data-es, localStorage) |
| **`_redirects`** | URLs viejas `*_en` y `casos_uso_agentes` hacen 301 al slug nuevo (generado por `site_gen.py`) |
| **`lang` por página** | `<html lang=en>` para los docs EN, `es` para los ES |
| **`history/` y `archive/` se publican con aviso** | se conservan por trazabilidad, pero la página dice que no son guía actual |
| **Sitemap sin `.html`** | Cloudflare Pages: `/x.html` → 308 → `/x`; los canónicos no llevan extensión |

## Publicar

```bash
python tools/site_gen.py
wrangler pages deploy site --project-name lumen-protocol-site --branch main
```

`--branch main` es obligatorio: sin él wrangler despliega una *preview* y
producción se queda vieja.

El proyecto de Cloudflare Pages no está conectado a git: un `push` no despliega.
`site/` **se versiona**: es lo que se publica, y si se deja fuera, repo y web
divergen sin que nadie lo note.

## Licencia

MIT, igual que `lumen-protocol`. Los documentos son del repositorio de origen.

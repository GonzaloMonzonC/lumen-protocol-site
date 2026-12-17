# lumen-protocol-site

**Web de documentación de [`lumen-protocol`](https://github.com/GonzaloMonzonC/lumen-protocol).**
136 documentos en 9 carpetas, con árbol de navegación, buscador estático y parejas
EN/ES.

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
| **Buscador estático** (`search.json`) | 136 documentos sin buscar no se navegan; sin dependencias ni servidor |
| **Enlaces que salen de `docs/` van a GitHub** | `../QUICKSTART.md` no puede ser un enlace muerto en la web |
| **Parejas `X.md` / `X_EN.md`** | se detectan y se ofrece el cambio de idioma |
| **`history/` y `archive/` se publican con aviso** | se conservan por trazabilidad, pero la página dice que no son guía actual |

## Publicar

```bash
python tools/site_gen.py
wrangler pages deploy site --project-name lumen-protocol-site
```

El proyecto de Cloudflare Pages no está conectado a git: un `push` no despliega.
`site/` **se versiona**: es lo que se publica, y si se deja fuera, repo y web
divergen sin que nadie lo note.

## Licencia

MIT, igual que `lumen-protocol`. Los documentos son del repositorio de origen.

#!/usr/bin/env python3
"""Genera /motor/ — el buscador del MOTOR dentro del propio sitio.

Antes el botón mandaba a lumen-wasm: otra pestaña, otro dominio y la consulta se
perdía. Aquí el corpus se construye desde docs/ (URLs de ESTE sitio) y el wasm se
copia al proyecto, así que la búsqueda ocurre en la misma pestaña y los enlaces
llevan a las páginas del sitio, no fuera.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil

MOTOR_CSS = """
.mwrap{max-width:900px;margin:0 auto;padding:26px 18px 80px}
.mwrap h1{font-size:1.6rem;margin:0 0 6px}
.mwrap p.sub{color:var(--dim);font-size:.92rem;margin:0 0 18px}
.mfila{display:flex;gap:9px}
.mfila input{flex:1;background:#0d0d14;border:1px solid var(--line);border-radius:9px;padding:11px 13px;
 color:var(--tx);font:14px system-ui;outline:none}
.mfila input:focus{border-color:var(--cyan)}
.mfila button{background:#22d3ee1a;border:1px solid #22d3ee55;color:var(--cyan);border-radius:9px;
 padding:11px 16px;font:600 13px system-ui;cursor:pointer}
.mres{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 15px;margin:10px 0}
.mres .s{float:right;color:#6b7280;font:11px ui-monospace,monospace}
.mres .t{font-weight:600;color:var(--tx)}
.mres .x{color:var(--dim);font-size:13px;margin-top:6px}
mark{background:#22d3ee33;color:#e5e7eb;border-radius:3px}
"""

MOTOR_JS = """
const $ = (id) => document.getElementById(id);
const INP = $('mq'), OUT = $('mout'), META = $('mmeta');
let wasm, globalsJSON, porId = new Map(), listo = false;

async function cargar() {
  if (listo) return;
  META.textContent = 'cargando el motor y el corpus...';
  const t0 = performance.now();
  wasm = await import('./pkg/lumen_mlight.js');
  await wasm.default();
  const datos = await (await fetch('./corpus.json')).json();
  for (const d of datos.docs) porId.set(d.id, d);
  globalsJSON = JSON.stringify(datos.docs.map((d) => ({ ns: 'RAG', subs: ['doc', d.id, 'texto'], value: d.x })));
  listo = true;
  META.textContent = datos.docs.length + ' trozos de ' + new Set(datos.docs.map((d) => d.url)).size + ' documentos · motor y corpus cargados en ' +
    (performance.now() - t0).toFixed(0) + ' ms';
}

function palabrasClave(t) {
  return [...new Set(String(t).toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 3))];
}
function resaltar(texto, q) {
  let out = texto.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  for (const w of palabrasClave(q)) {
    const esc = w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
    out = out.replace(new RegExp('(' + esc + ')', 'gi'), '<mark>$1</mark>');
  }
  return out;
}

async function buscar(q) {
  if (!q) return;
  await cargar();
  const preg = q.replace(/"/g, '""');
  const t = performance.now();
  const prog = 'W $DEVICE("rag:query","' + preg + '",,8,,0),!';
  const salida = wasm.m_execute(wasm.m_compile(prog), globalsJSON).toString();
  const ms = performance.now() - t;
  const filas = [];
  for (const linea of salida.split(String.fromCharCode(10))) {
    const mm = linea.match(/^\\u2014\\s+\\[([^\\]]+)\\]\\s+\\(s=([\\d.]+)\\)\\s*(.*)$/);
    if (mm) filas.push({ id: mm[1], score: parseFloat(mm[2]), texto: mm[3] });
  }
  if (!filas.length) {
    OUT.innerHTML = '<p style="color:#fbbf24">El motor no encuentra nada para «' + q + '». Prueba otras palabras.</p>';
    META.textContent = 'sin resultados · ' + ms.toFixed(0) + ' ms';
    return;
  }
  OUT.innerHTML = filas.map((f) => {
    const d = porId.get(f.id) || { t: f.id, url: '#' };
    const trozo = f.texto.length > 340 ? f.texto.slice(0, 340) + '…' : f.texto;
    return '<div class="mres"><span class="s">' + f.score.toFixed(2) + '</span>' +
      '<a class="t" href="' + d.url + '">' + d.t + '</a>' +
      '<div class="x">' + resaltar(trozo, q) + '</div></div>';
  }).join('');
  META.textContent = filas.length + ' trozos · ' + ms.toFixed(0) + ' ms · BM25 del motor en tu navegador';
}

$('mgo').onclick = () => buscar(INP.value.trim());
INP.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); $('mgo').click(); } });
document.addEventListener('keydown', (e) => { if (e.key === '/' && document.activeElement !== INP) { e.preventDefault(); INP.focus(); } });
const ini = new URLSearchParams(location.search).get('q');
if (ini) { INP.value = ini; buscar(ini); }
"""


def _trocear(texto: str, tope: int = 1100) -> list[str]:
    parrafos = [x.strip() for x in re.split(r"\n\s*\n", texto) if x.strip()]
    salida: list[str] = []
    buf = ""
    for x in parrafos:
        if len(buf) + len(x) + 2 <= tope:
            buf = (buf + "\n\n" + x).strip()
        else:
            if buf:
                salida.append(buf)
            buf = x[:tope]
    if buf:
        salida.append(buf)
    return salida


def _limpiar(texto: str) -> str:
    t = re.sub(r"```.*?```", " ", texto, flags=re.S)
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"[*_`>|]", " ", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def generar_motor(docs: pathlib.Path, textos: dict, mapa: dict, out: pathlib.Path,
                  pkg: pathlib.Path, css: str) -> int:
    destino = out / "motor"
    destino.mkdir(parents=True, exist_ok=True)

    trozos = []
    for rel, texto in textos.items():
        if rel.startswith(("history/", "archive/")):
            continue
        limpio = _limpiar(texto)
        if len(limpio) < 200:
            continue
        m = re.search(r"^#\s+(.+)$", texto, re.M)
        titulo = re.sub(r"[*_`◆]", "", m.group(1)).strip()[:90] if m else rel
        base = mapa[rel].strip("/").replace(".html", "")
        for i, t in enumerate(_trocear(limpio)):
            if t.count(".md") >= 5 or t.count("]( ") >= 5:
                continue   # lista de enlaces: no es contenido
            trozos.append({"id": base + "#" + str(i), "url": mapa[rel], "t": titulo, "x": t})

    (destino / "corpus.json").write_text(json.dumps({"docs": trozos}, ensure_ascii=False), encoding="utf-8")

    pd = destino / "pkg"
    pd.mkdir(exist_ok=True)
    copiados = []
    for f in ("lumen_mlight.js", "lumen_mlight_bg.wasm"):
        origen = pathlib.Path(pkg) / f
        if origen.exists():
            shutil.copy2(origen, pd / f)
            copiados.append(f)

    pagina = (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Buscar con el motor · LUMEN Protocol</title>'
        "<style>" + css + MOTOR_CSS + "</style></head><body>"
        '<header class="top"><a class="brand" href="/">LUMEN <span>PROTOCOL</span></a>'
        '<span style="color:var(--faint);font-size:12.5px">buscar con el motor · BM25 en tu navegador</span>'
        '<a href="https://lumen-wasm.cadences.app/demo/voz/" target="_blank" rel="noopener" '
        'style="font-size:12.5px;border:1px solid var(--line);border-radius:8px;padding:7px 11px;color:var(--dim)">'
        'preguntar hablando ↗</a></header>'
        '<div class="mwrap"><h1>Buscar con el motor</h1>'
        '<p class="sub">La consulta la resuelve <code>rag:query</code> del motor, con el corpus de esta '
        'documentación cargado en tu pestaña. Nada sale de aquí. Para filtrar por título mientras escribes, '
        'usa la caja de cualquier página.</p>'
        '<div class="mfila"><input id="mq" placeholder="¿cómo se detecta una réplica divergente?" autofocus>'
        '<button id="mgo">Buscar</button></div>'
        '<p id="mmeta" style="color:var(--dim);font-size:12.5px;margin:14px 0 4px;'
        'font-family:ui-monospace,monospace"></p><div id="mout"></div></div>'
        '<script type="module">' + MOTOR_JS + "</script></body></html>"
    )
    (destino / "index.html").write_text(pagina, encoding="utf-8", newline="\n")
    print("motor: %d trozos de %d documentos · pkg copiado: %d fichero(s)"
          % (len(trozos), len({t["url"] for t in trozos}), len(copiados)))
    return len(trozos)

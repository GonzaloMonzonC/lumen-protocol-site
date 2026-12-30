#!/usr/bin/env python3
"""Genera el sitio de documentación de lumen-protocol.

A diferencia de los sitios de lumen-mvm y lumen-wasm (seis documentos y una lista
plana), aquí hay ~190 documentos en siete carpetas. Por eso:

  * la navegación es un ÁRBOL construido recorriendo el sistema de ficheros,
    no una lista escrita a mano (una lista se queda vieja en silencio);
  * hay buscador estático (search.json, sin dependencias ni servidor);
  * se detectan parejas de idioma (X.md / X_EN.md) y se ofrece el cambio;
  * los enlaces que salen de docs/ apuntan a GitHub, no se rompen.

Uso:
    python tools/site_gen.py --docs ../lumen-protocol/docs --out site
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import posixpath
import re
import shutil
import unicodedata

import markdown

import sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from motor_gen import generar_motor  # noqa: E402

BASE = "https://lumen-protocol.cadences.app"
REPO = "https://github.com/GonzaloMonzonC/lumen-protocol"
BLOB = REPO + "/blob/main/"

# Carpetas que se publican con aviso (no son guía vigente).
# 30-dic-2026: los avisos estaban solo en castellano y salian tal cual en las
# paginas en ingles. Ahora son un par (en, es) y el HTML lleva data-en/data-es,
# asi que sale el que toca segun el idioma activo.
AVISO = {
    "history": ("Session notes and superseded plans. Kept for traceability: NOT current guidance.",
                "Notas de sesión y planes superados. Se conserva por trazabilidad: NO es guía actual."),
    "archive": ("Archived material. Kept for traceability: NOT current guidance.",
                "Material archivado. Se conserva por trazabilidad: NO es guía actual."),
}

SKIP_DIRS = {".git", "node_modules", "target"}

CSS = """
:root{--bg:#0a0a0f;--panel:#0e0e15;--card:#111118;--line:#1e1e2a;--tx:#f3f4f6;
--tx2:#d1d5db;--dim:#9ca3af;--faint:#6b7280;--cyan:#22d3ee;--amber:#fbbf24}
*{box-sizing:border-box}
html{scrollbar-color:#2b2b3b var(--bg);scrollbar-width:thin}
body{margin:0;background:var(--bg);color:var(--tx2);min-height:100vh;
 font:15px/1.65 Inter,system-ui,-apple-system,sans-serif;
 background-image:radial-gradient(ellipse 80% 50% at 50% -20%,rgba(34,211,238,.05),transparent 70%),
  linear-gradient(to right,rgba(26,26,36,.55) 1px,transparent 1px),
  linear-gradient(to bottom,rgba(26,26,36,.55) 1px,transparent 1px);
 background-size:100% 100%,64px 64px,64px 64px;background-attachment:fixed}
a{color:var(--cyan);text-decoration:none}
a:hover{text-decoration:underline}
code{font:13px ui-monospace,Consolas,monospace;background:#16161f;padding:1px 5px;
 border-radius:4px;color:#e5e7eb}
pre{background:#08080c;border:1px solid var(--line);border-radius:10px;padding:14px;
 overflow-x:auto;font:13px/1.5 ui-monospace,Consolas,monospace}
pre code{background:none;padding:0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{color:var(--dim);font-size:12px;text-transform:uppercase;letter-spacing:.06em}
.top{position:sticky;top:0;z-index:20;background:#0a0a0fee;backdrop-filter:blur(8px);
 border-bottom:1px solid var(--line);padding:10px 18px;display:flex;gap:16px;
 align-items:center;flex-wrap:wrap}
.brand{font-weight:600;color:var(--tx);letter-spacing:-.01em}
.brand span{color:var(--cyan)}
.buscar{flex:1;min-width:220px;max-width:420px;position:relative}
.buscar input{width:100%;background:#12121a;border:1px solid var(--line);border-radius:8px;
 padding:8px 11px;color:var(--tx);font:13px inherit;outline:none}
.buscar input:focus{border-color:var(--cyan)}
#res{position:absolute;margin-top:4px;background:#12121a;border:1px solid var(--line);
 border-radius:8px;max-height:60vh;overflow:auto;width:min(520px,90vw);display:none;z-index:30}
#res a{display:block;padding:8px 11px;border-bottom:1px solid #1a1a24;color:var(--tx2);font-size:13px}
#res a:hover{background:#1a1a26;text-decoration:none}
#res .sec{color:var(--faint);font-size:11px}
.wrap{display:grid;grid-template-columns:280px minmax(0,1fr);gap:0;align-items:start}
nav.arbol{position:sticky;top:52px;max-height:calc(100vh - 52px);overflow-y:auto;
 padding:16px 12px 40px;border-right:1px solid var(--line);font-size:13.5px}
nav.arbol details{margin:2px 0}
nav.arbol summary{cursor:pointer;padding:5px 8px;border-radius:6px;color:var(--tx);
 font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.07em;list-style:none}
nav.arbol summary::-webkit-details-marker{display:none}
nav.arbol summary:hover{background:#14141d}
nav.arbol a{display:block;padding:4px 8px 4px 14px;border-radius:6px;color:var(--dim);
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
nav.arbol a:hover{background:#14141d;color:var(--tx);text-decoration:none}
nav.arbol a.act{background:#22d3ee14;color:var(--cyan)}
nav.arbol details.lg{margin:1px 0 1px 6px;border-left:1px solid #1a1a26;padding-left:4px}
/* 30-dic-2026: subtitulo de subcategoria en el nav (no desplegable) */
nav.arbol .subcat{font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;color:#4b5563;padding:7px 8px 2px 14px;font-weight:600}
nav.arbol details.lg summary{font-size:11px;color:#6b7280;padding:3px 6px}
nav.arbol details.lg summary b{color:#9ca3af;letter-spacing:.5px}
nav.arbol details.lg a{padding-left:10px;font-size:12.5px}
/* 30-dic-2026: cada idioma ve SU indice, no una pagina hibrida.
   El idioma activo sale de <html data-lang> que pone i18n.js (y del <html lang>). */
html[data-lang="en"] nav.arbol details.lg[data-lg="es"]{display:none}
html[data-lang="en"] nav.arbol .lgb[data-lg="es"]{display:none}
html[data-lang="es"] nav.arbol .lgb[data-lg="en"]{display:none}
html[data-lang="es"] nav.arbol details.lg[data-lg="en"]{display:none}
main{padding:26px 30px 80px;max-width:900px;min-width:0}
h1{font-size:1.85rem;line-height:1.2;margin:.2em 0 .7em;color:var(--tx);letter-spacing:-.02em}
h2{font-size:1.28rem;margin:1.7em 0 .5em;color:var(--tx);border-top:1px solid var(--line);
 padding-top:1.1em}
h3{font-size:1.05rem;margin:1.3em 0 .4em;color:var(--tx)}
h4{font-size:.95rem;margin:1.1em 0 .3em;color:var(--dim);text-transform:uppercase;
 letter-spacing:.06em}
blockquote{margin:1em 0;padding:.6em 1em;border-left:3px solid var(--cyan);color:var(--dim);
 background:#0e0e16}
hr{border:none;border-top:1px solid var(--line);margin:2em 0}
.migas{font-size:12.5px;color:var(--faint);margin-bottom:6px}
.migas a{color:var(--dim)}
.aviso{background:#fbbf2410;border:1px solid #fbbf2440;color:var(--amber);
 border-radius:8px;padding:10px 13px;font-size:13.5px;margin:0 0 20px}
.pie{margin-top:60px;padding-top:16px;border-top:1px solid var(--line);color:var(--faint);
 font-size:12.5px;display:flex;gap:14px;flex-wrap:wrap}
.idioma{font-size:12px;color:var(--dim);border:1px solid var(--line);border-radius:6px;
 padding:3px 8px}
.lang{display:inline-flex;gap:2px;border:1px solid var(--line);border-radius:8px;padding:3px}
.lang button{background:transparent;border:none;color:var(--dim);font:600 11.5px inherit;
 padding:5px 9px;cursor:pointer;border-radius:6px}
.lang button.on{background:var(--cyan);color:#06121a}
@media(max-width:900px){.wrap{grid-template-columns:1fr}
 nav.arbol{position:static;max-height:none;border-right:none;border-bottom:1px solid var(--line)}
 main{padding:20px 16px 60px}}
"""

JS_BUSCAR = """
const inp=document.getElementById('q'),res=document.getElementById('res');
// sin acentos ni mayusculas: 'indexacion' encuentra 'indexación'
// sin acentos por puntos de codigo: nada de escapes que Python se coma
const norm=s=>Array.from(String(s).normalize('NFD'))
  .filter(c=>{const n=c.codePointAt(0);return n<0x300||n>0x36f})
  .join('').toLowerCase();
let idx=[];
fetch('/search.json').then(r=>r.json()).then(d=>{idx=d.map(x=>({...x,
  nt:norm(x.t), ns:norm(x.s), nh:norm(x.h||''), nx:norm(x.x||'')}))});
inp.addEventListener('input',()=>{
  const q=norm(inp.value.trim());
  if(q.length<2){res.style.display='none';return}
  const hits=[];
  const idioma=document.documentElement.dataset.lang||'en';
  for(const x of idx){
    if(x.l && x.l!==idioma) continue;   // 30-dic: el buscador ensena solo el idioma activo
    let p=0;
    if(x.nt.includes(q))p+=100;          // el titulo manda
    else if(x.nh.includes(q))p+=30;      // luego los encabezados
    else if(x.nx.includes(q))p+=8;       // y por ultimo el cuerpo
    else if(x.ns.includes(q))p+=3;
    if(p)hits.push({x,p});
  }
  hits.sort((a,b)=>b.p-a.p);
  res.innerHTML=hits.length?hits.slice(0,15).map(({x,p})=>{
    // resaltado sin literales de barra invertida: Python se comia los escapes
    const BS=String.fromCharCode(92), ESP='.+*?^$()[]{}|'+BS;
    const esc=s=>Array.from(s).map(c=>ESP.indexOf(c)>=0?BS+c:c).join('');
    const t=x.t.replace(new RegExp('('+esc(q)+')','ig'),'<mark style="background:#22d3ee33;color:#e5e7eb">$1</mark>');
    return `<a href="${x.u}"><span class="sec">${x.s}</span><br>${t}</a>`;
  }).join(''):'<a>nada para «'+inp.value+'»</a>';
  res.style.display='block';
});
document.addEventListener('click',e=>{if(!e.target.closest('.buscar'))res.style.display='none'});
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==inp){e.preventDefault();inp.focus()}
  if(e.key==='Escape'){res.style.display='none';inp.blur()}
  // Enter: la pregunta va al motor de ESTE sitio
  if(e.key==='Enter'){e.preventDefault();
    location.href='/motor/'+(inp.value.trim()?'?q='+encodeURIComponent(inp.value.trim()):'')}});
const rag=document.getElementById('rag');
if(rag)rag.addEventListener('click',()=>{if(inp.value.trim())
  rag.href='/motor/'+(inp.value.trim()?'?q='+encodeURIComponent(inp.value.trim()):'')});
"""


def slug_de(rel: str) -> str:
    """Ruta relativa (docs/protocol/X.md) -> url (/protocol/x.html)."""
    rel = rel.replace("\\", "/")
    sin_ext = rel[:-3] if rel.lower().endswith(".md") else rel
    partes = sin_ext.split("/")
    if partes[-1] in ("README", "INDEX"):
        partes = partes[:-1] + ["index"]
    limpio = []
    for p in partes:
        p = unicodedata.normalize("NFKD", p).encode("ascii", "ignore").decode()
        p = re.sub(r"[^A-Za-z0-9._-]+", "-", p).strip("-").lower()
        limpio.append(p or "doc")
    return "/" + "/".join(limpio) + ".html"


def titulo_de(texto: str, rel: str) -> str:
    m = re.search(r"^#\s+(.+)$", texto, re.M)
    if m:
        t = re.sub(r"[*_`◆]", "", m.group(1)).strip()
        return t[:110]
    return rel.replace("\\", "/").split("/")[-1].replace(".md", "")


def encabezados(texto: str) -> str:
    return " ".join(re.findall(r"^#{1,3}\s+(.+)$", texto, re.M))[:400]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default="../lumen-protocol/docs")
    ap.add_argument("--out", default="site")
    ap.add_argument("--pkg", default="../lumen-wasm/demo/pkg")
    a = ap.parse_args()
    docs = pathlib.Path(a.docs).resolve()
    out = pathlib.Path(a.out)
    if not docs.is_dir():
        raise SystemExit(f"no encuentro {docs}")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # 1) inventario del árbol
    ficheros = []
    for f in sorted(docs.rglob("*.md")):
        rel = f.relative_to(docs).as_posix()
        # 19-dic-2026: la nota de sesion nov23 y el libro de retiradas no salen en el sitio
        # 30-dic-2026: SUBCATEGORIAS.md es la config del nav, no un documento:
        # no se publica como pagina (se lee antes de esto, en cargar_...).
        if rel in ("history/ESTADO-sesion-nov23.md", "history/HISTORIAL.md",
                   "SUBCATEGORIAS.md"):
            continue
        if any(part in SKIP_DIRS for part in rel.split("/")):
            continue
        ficheros.append((rel, f))
    mapa = {rel: slug_de(rel) for rel, _ in ficheros}
    textos = {rel: f.read_text(encoding="utf-8", errors="replace") for rel, f in ficheros}

    # 29-dic-2026: parejas de idioma desde docs/TRANSLATIONS.md (fuente de verdad).
    # Cubre los 3 casos: X/X_EN, X/X_ES y nombres distintos (AGENT_USE_CASES/
    # CASOS_USO_AGENTES). Solo se usan parejas cuyos DOS ficheros estan en el sitio.
    PARES = {}
    EN_DOCS = set()   # relativos a docs/ que estan EN INGLES (1a columna de TRANSLATIONS)
    # 30-dic-2026: los README de carpeta NO estan en TRANSLATIONS.md, asi que
    # no entraban en EN_DOCS y se clasificaban como espanol: el README_ES
    # pisaba el README y solo aparecia una copia. Convencion general: un X.md
    # que tenga su X_ES.md al lado ES el ingles.
    for _r in list(mapa):
        if _r.endswith(".md") and not _r.endswith("_ES.md") and not _r.endswith("_EN.md"):
            if (_r[:-3] + "_ES.md") in mapa:
                EN_DOCS.add(_r)
    _tr = docs / "TRANSLATIONS.md"
    if _tr.exists():
        import re as _re
        for _lin in _tr.read_text(encoding="utf-8", errors="replace").splitlines():
            if not _lin.startswith("|") or "Pair" not in _lin:
                continue
            _links = _re.findall(r"\(([^)]+\.md)\)", _lin)
            if len(_links) != 2:
                continue
            _en0 = posixpath.normpath(posixpath.join("docs", _re.sub(r"^\./", "", _links[0])))
            _es0 = posixpath.normpath(posixpath.join("docs", _re.sub(r"^\./", "", _links[1])))
            _en = _en0[5:] if _en0.startswith("docs/") else _en0
            _es = _es0[5:] if _es0.startswith("docs/") else _es0
            if _en in mapa and _es in mapa:
                PARES[_en] = _es
                PARES[_es] = _en
                EN_DOCS.add(_en)

    # 2) árbol de navegación: carpeta -> [docs]
    arbol: dict[str, list[tuple[str, str]]] = {}
    for rel, _ in ficheros:
        carpeta = posixpath.dirname(rel) or "."
        arbol.setdefault(carpeta, []).append((rel, titulo_de(textos[rel], rel)))

    # 30-dic-2026: subcategorias del nav (docs/SUBCATEGORIAS.md -> fnmatch sobre
    # el nombre sin .md). Si el fichero no esta, _SUBCAT = {} y el nav queda
    # plano, igual que ayer.
    _SUBCAT = {}
    _suf = docs / "SUBCATEGORIAS.md"
    if _suf.exists():
        _act = None
        for _l in _suf.read_text(encoding="utf-8").splitlines():
            _s = _l.strip()
            if not _s or _s.startswith(("#", ">")):
                continue
            if _s.startswith("[") and _s.endswith("]"):
                _act = _s[1:-1].strip()
                _SUBCAT.setdefault(_act, [])
                continue
            if _act and "=" in _s:
                _e, _ps = _s.split("=", 1)
                _pp = [x.strip().lower() for x in _ps.split(",") if x.strip()]
                if _pp:
                    _SUBCAT[_act].append((_e.strip(), _pp))

    def _subcat_de(rel: str, reglas: list) -> str:
        import fnmatch as _fn
        _b = posixpath.basename(rel).lower()
        if _b.endswith(".md"):
            _b = _b[:-3]
        # 30-dic-2026: la pareja ES lleva el sufijo _es; las reglas se escriben
        # sobre el nombre base, asi que se quita antes de comparar (si no, el
        # doc espanol caia en "Other" aunque su ingles estuviera clasificado).
        if _b.endswith("_es"):
            _b = _b[:-3]
        for _e, _ps in reglas:
            for _p in _ps:
                if _fn.fnmatch(_b, _p):
                    return _e
        return "Other"

    def nav_html(actual: str) -> str:
        bloques = []
        for carpeta in sorted(arbol):
            items = arbol[carpeta]
            if carpeta == ".":
                etiqueta = "General"
            else:
                ultimo = carpeta.split("/")[-1]
                etiqueta = {"adr": "ADR", "papers": "Papers"}.get(ultimo, ultimo.capitalize())
            abierto = " open" if posixpath.dirname(actual) == carpeta else ""
            # 29-dic-2026: separar los enlaces por IDIOMA (EN / ES). Antes salian
            # los pares mezclados (ingles y espanol seguidos) y el indice parecia
            # un pupurri. Los docs sin pareja van al grupo de su idioma.
            grupos = {"en": [], "es": []}
            for rel, titulo in items:
                lang_doc = "en" if (rel.endswith("_EN.md") or rel in EN_DOCS) else "es"
                grupos[lang_doc].append((rel, titulo))
            def _enlaces(ls):
                return "".join(
                    '<a class="%s" href="%s">%s</a>'
                    % ("act" if rel == actual else "", mapa[rel], html.escape(t))
                    for rel, t in ls)
            def _grupo(lang, ls):
                if not ls:
                    return ""
                # 30-dic-2026: fuera la etiqueta EN/ES del summary. Con el
                # nav filtrado por idioma activo el grupo que se ve ES el tuyo:
                # poner "ES (13)" debajo de "ADR" sobraba (era el resto del
                # indice hibrido de antes). El bloque sigue en el DOM, oculto.
                puede = " open" if any(rel == actual for rel, _ in ls) else ""
                # 30-dic-2026: si esta carpeta tiene subcategorias en
                # SUBCATEGORIAS.md, se pintan como subtitulo gris (no
                # desplegable) con sus enlaces debajo. Lo que no case cae en
                # "Other": es la senal de que el fichero se quedo viejo.
                _reglas = _SUBCAT.get(carpeta, [])
                if _reglas:
                    # 30-dic-2026: el README de la carpeta es el indice, no un
                    # documento: va ARRIBA del grupo (no dentro de una
                    # subcategoria ni en "Other").
                    _idx = [(r, ti) for r, ti in ls if posixpath.basename(r).lower() in ("readme.md", "readme_es.md")]
                    _resto = [(r, ti) for r, ti in ls if (r, ti) not in _idx]
                    _h = {}
                    for _r, _tit in _resto:
                        _h.setdefault(_subcat_de(_r, _reglas), []).append((_r, _tit))
                    _cuerpo = _enlaces(_idx)
                    for _etq in [e for e, _ in _reglas] + ["Other"]:
                        _items = _h.get(_etq)
                        if _items:
                            _cuerpo += "<div class=\"subcat\">%s</div>%s" % (html.escape(_etq), _enlaces(_items))
                else:
                    # 30-dic-2026: sin subcategorias NO lleva summary con (N):
                    # en History se veia un "(2)" suelto debajo de "History (7)"
                    # que no significaba nada. Un <div> con el filtro de idioma
                    # (el CSS oculta el del otro idioma igual que un details).
                    return "<div class=\"lgb\" data-lg=\"%s\">%s</div>" % (lang, _enlaces(ls))
                # 30-dic-2026: fuera el <details> tambien. Sin <summary> el
                # navegador INYECTA uno que dice "Details" (se veia en la
                # captura). Con subcategorias no hace falta desplegar nada:
                # un <div> con el filtro de idioma, igual que las carpetas
                # planas (clase lgb = bloque de idioma).
                return "<div class=\"lgb\" data-lg=\"%s\">%s</div>" % (lang, _cuerpo)
            cuerpo_grupos = _grupo("en", grupos["en"]) + _grupo("es", grupos["es"])
            bloques.append("<details%s><summary>%s <span style='color:#4b5563'>(%d)</span></summary>%s</details>"
                           % (abierto, html.escape(etiqueta), len(items), cuerpo_grupos))
        return "".join(bloques)

    def resolver_enlaces(texto: str, rel: str) -> str:
        carpeta = posixpath.dirname(rel)

        def _r(m):
            destino, ancla = m.group(1), m.group(2) or ""
            if destino.startswith(("http://", "https://", "#", "mailto:")):
                return m.group(0)
            objetivo = posixpath.normpath(posixpath.join(carpeta, destino))
            if objetivo in mapa:
                return "](%s%s)" % (mapa[objetivo], ancla)
            # fuera de docs/ -> GitHub, resolviendo los "../" contra la raíz del repo
            destino_repo = re.sub(r"^(\.\./)+", "", objetivo)
            if not re.match(r"^(\.\./)+", objetivo):
                destino_repo = "docs/" + objetivo
            return "](%s%s%s)" % (BLOB, destino_repo, ancla)
        return re.sub(r"\]\(([^)#\s]+\.md)(#[^)]*)?\)", _r, texto)

    # 3) páginas
    indice_busqueda = []
    for rel, origen in ficheros:
        carpeta = posixpath.dirname(rel)
        cuerpo_md = textos[rel]
        # pareja de idioma (29-dic-2026): NO basta con la convencion _EN.
        # Hay 3: X.md/X_EN.md, README.md/README_ES.md y nombres distintos
        # (AGENT_USE_CASES/CASOS_USO_AGENTES). La fuente de verdad es
        # docs/TRANSLATIONS.md -> ahi estan todas las parejas y su idioma.
        pareja = PARES.get(rel)
        if pareja is None:
            if rel.endswith("_EN.md"):
                pareja = mapa.get(rel[:-6] + ".md")
            elif rel.endswith("_ES.md"):
                pareja = mapa.get(rel[:-6] + ".md")
            elif "_EN.md" not in rel and "_ES.md" not in rel:
                pareja = mapa.get(rel[:-3] + "_EN.md")

        migas = '<div class="migas"><a href="/">Documentación</a>'
        if carpeta:
            migas += " / " + html.escape(carpeta)
        migas += "</div>"
        # 19-dic-2026: INDEX_ES es la portada en español, no una pagina hija:
        # sin migas y sin h1 (igual que se hace con INDEX.md en la portada inglesa)
        if rel == "INDEX_ES.md":
            migas = ""

        aviso = ""
        for clave, _par in AVISO.items():
            if rel.startswith(clave + "/"):
                aviso = ('<div class="aviso"><span data-en="%s" data-es="%s"></span></div>'
                         % (html.escape(_par[0]), html.escape(_par[1])))
        # 30-dic-2026: el aviso decia "tambien esta en espanol" SIEMPRE y el
        # enlace ponia EN en la pagina EN. Ahora: idioma del DOCUMENTO y de su
        # PAREJA; el aviso nombra el otro idioma y la etiqueta es ese otro.
        _lang_doc = "en" if (rel.endswith("_EN.md") or rel in EN_DOCS) else "es"
        _lang_par = None
        if pareja:
            _lang_par = "es" if _lang_doc == "en" else "en"
            _txt_en = "This document is also available in Spanish." if _lang_par == "es" else "This document is also available in English."
            _txt_es = "Este documento también está disponible en español." if _lang_par == "es" else "Este documento también está disponible en inglés."
            _etiq = "ES" if _lang_par == "es" else "EN"
            aviso += ('<div class="aviso"><span data-en="%s" data-es="%s"></span> '
                      '<a class="idioma" href="%s">%s</a></div>' % (_txt_en, _txt_es, mapa.get(pareja, pareja), _etiq))
        else:
            aviso += ('<div class="aviso"><span data-en="This document is written in Spanish (no English translation yet)." '
                      'data-es="Este documento está en español (sin traducción al inglés todavía)."></span></div>'
                      if _lang_doc == "es" else "")

        idioma = ('<a class="idioma" href="%s">%s</a>'
                  % (mapa.get(pareja, pareja), "ES" if _lang_par == "es" else "EN")) if (pareja and _lang_par) else ""

        # 30-dic-2026: 97 docs llevan un `[Español](X_ES.md)` / `[English](X.md)`
        # en el cuerpo. En el sitio sobra: el aviso de cabecera ya enlaza a la
        # pareja con su etiqueta, y en una pagina EN se leia "Español" ahi en
        # medio (en un <p> suelto). Se quita del cuerpo solo en el SITIO; el
        # .md del repo lo conserva (es util al leerlo en GitHub).
        _b_md = re.sub(r"^\s*\[(Español|English|Spanish)\]\([^)]*\.md\)\s*$", "", cuerpo_md, flags=re.M)
        md = resolver_enlaces(_b_md, rel)
        cuerpo = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"])
        cuerpo = cuerpo.replace("<table>", '<div class="tabla"><table>').replace("</table>", "</table></div>")
        titulo = titulo_de(cuerpo_md, rel)
        url = mapa[rel]
        pagina = PLANTILLA.format(
            lang=("en" if (rel.endswith("_EN.md") or rel in EN_DOCS) else "es"),
            par=(mapa.get(pareja, "") if pareja else ""),
            ndocs=len(ficheros), titulo=html.escape(titulo), css=CSS, js=JS_BUSCAR,
            nav=nav_html(rel), migas=migas, aviso=aviso, idioma=idioma,
            cuerpo=cuerpo,
            pie=('<a href="%s" data-en="Repository" data-es="Repositorio">Repository</a>'
                 ' · <a href="https://lumen-mvm.cadences.app">lumen-mvm</a>'
                 ' · <a href="https://lumen-wasm.cadences.app">lumen-wasm</a>'
                 ' · <a href="%s" data-en="Edit this page" data-es="Editar esta página">Edit this page</a>' % (REPO, BLOB + rel)))
        destino = out / url.lstrip("/")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(pagina, encoding="utf-8", newline="\n")

        extracto = re.sub(r"```.*?```", " ", cuerpo_md, flags=re.S)
        extracto = re.sub(r"^\s*(#{1,6}|>|\|).*$", " ", extracto, flags=re.M)
        extracto = re.sub(r"[*_`\[\]()]", " ", extracto)
        extracto = re.sub(r"\s+", " ", extracto).strip()[:700]
        indice_busqueda.append({
            "t": titulo,
            "u": url,
            "s": carpeta or "General",
            "h": encabezados(cuerpo_md),
            "x": extracto,
            "l": _lang_doc,
        })

    # 4) portada: docs/INDEX.md si existe; si no, lista de carpetas
    if "INDEX.md" in mapa:
        home_rel = "INDEX.md"
        md = resolver_enlaces(textos[home_rel], home_rel)
        cuerpo = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    else:
        cuerpo = "<h1>Documentación de LUMEN Protocol</h1>" + "".join(
            '<p><a href="%s">%s</a></p>' % (mapa[items[0][0]], html.escape(c))
            for c, items in sorted(arbol.items()) if c != ".")
    (out / "index.html").write_text(PLANTILLA.format(
        lang="en",
        par="",
        ndocs=len(ficheros), titulo="LUMEN Protocol — documentación", css=CSS, js=JS_BUSCAR,
        nav=nav_html(home_rel if "INDEX.md" in mapa else ficheros[0][0]),
        migas="", aviso="", idioma="", cuerpo=cuerpo,
        pie='<a href="%s">Repositorio</a> · <a href="https://lumen-mvm.cadences.app">lumen-mvm</a>'
            ' · <a href="https://lumen-wasm.cadences.app">lumen-wasm</a>' % REPO),
        encoding="utf-8", newline="\n")

    # 5) buscador, sitemap, robots
    (out / "search.json").write_text(json.dumps(indice_busqueda, ensure_ascii=False),
                                     encoding="utf-8")
    rutas = [i["u"] for i in indice_busqueda]
    # 29-dic-2026: URLs SIN .html A PROPOSITO. Cloudflare Pages hace 308 de
    # /x.html -> /x, asi que el canonico no lleva extension; un sitemap con
    # .html apunta a URLs que redirigen. NO añadir .html "para arreglarlo".
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join("  <url><loc>%s%s</loc></url>\n" % (BASE, r[:-5] if r.endswith(".html") else r)
                  for r in rutas)
        + "</urlset>\n", encoding="utf-8", newline="\n")
    (out / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8", newline="\n")
    (out / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n", encoding="utf-8")
    # 29-dic-2026: _redirects para las URLs que cambiaron al normalizar la
    # convencion de idioma (X_EN.md -> X.md, CASOS_USO_AGENTES -> AGENT_USE_CASES_ES).
    _red = [
        ("/architecture/COGNITIVE_OS_EN", "/architecture/cognitive_os"),
        ("/architecture/PLAN_EVOLUCION_EN", "/architecture/plan_evolucion"),
        ("/architecture/RAG-EMBEDDINGS_EN", "/architecture/rag-embeddings"),
        ("/architecture/RAG-MVM-NATIVA_EN", "/architecture/rag-mvm-nativa"),
        ("/architecture/ROADMAP_MLIGHT_EN", "/architecture/roadmap_mlight"),
        ("/operations/GUIA_VM_API_EN", "/operations/guia_vm_api"),
        ("/protocol/DDP-INDICE_EN", "/protocol/ddp-indice"),
        ("/research/ESTADO-REAL-POR-AFIRMACION_EN", "/research/estado-real-por-afirmacion"),
        ("/security/tls-ml-dsa_EN", "/security/tls-ml-dsa"),
        ("/architecture/casos_uso_agentes", "/architecture/agent_use_cases_es"),
        ("/architecture/CASOS_USO_AGENTES", "/architecture/agent_use_cases_es"),
        ("/architecture/cognitive_os_en", "/architecture/cognitive_os"),
        ("/architecture/plan_evolucion_en", "/architecture/plan_evolucion"),
        ("/architecture/rag-embeddings_en", "/architecture/rag-embeddings"),
        ("/architecture/rag-mvm-nativa_en", "/architecture/rag-mvm-nativa"),
        ("/architecture/roadmap_mlight_en", "/architecture/roadmap_mlight"),
        ("/operations/guia_vm_api_en", "/operations/guia_vm_api"),
        ("/protocol/ddp-indice_en", "/protocol/ddp-indice"),
        ("/research/estado-real-por-afirmacion_en", "/research/estado-real-por-afirmacion"),
        ("/security/tls-ml-dsa_en", "/security/tls-ml-dsa"),
    ]
    (out / "_redirects").write_text(
        "".join("%s %s 301\n" % (a, b) for a, b in _red), encoding="utf-8", newline="\n")

    # 29-dic-2026: i18n.js (boton EN/ES de la interfaz) - vive en tools/ y se copia
    _i = pathlib.Path(__file__).resolve().parent / "i18n.js"
    if _i.exists():
        (out / "i18n.js").write_text(_i.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")

    generar_motor(docs, textos, mapa, out, pathlib.Path(a.pkg), CSS)
    print("sitio: %d documentos en %d carpetas -> %s" % (len(ficheros), len(arbol), out))
    return 0


PLANTILLA = """<!doctype html>
<html lang="{lang}" data-lang="{lang}" data-par="{par}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo} · LUMEN Protocol</title>
<style>{css}</style></head><body>
<header class="top">
  <a class="brand" href="/">LUMEN <span>PROTOCOL</span></a>
  <div class="buscar"><input id="q" placeholder="Search {ndocs} documents… ( / )" data-ph-en="Search {ndocs} documents… ( / )" data-ph-es="Buscar en {ndocs} documentos… ( / )" autocomplete="off"><div id="res"></div></div>
  <a id="rag" href="/motor/"
     title="Search with the engine (RAG), in your browser" data-en="search with the engine ↗" data-es="buscar con el motor ↗"
     style="font-size:12.5px;border:1px solid var(--line);border-radius:8px;padding:7px 11px;color:var(--dim)">search with the engine ↗</a>
  <a href="https://lumen-wasm.cadences.app/demo/voz/" target="_blank" rel="noopener"
     title="Ask the docs by voice (voice demo)" data-en="ask by voice ↗" data-es="preguntar hablando ↗"
     style="font-size:12.5px;border:1px solid var(--line);border-radius:8px;padding:7px 11px;color:var(--dim)">ask by voice ↗</a>
  <span class="lang"><button id="len" class="on">EN</button><button id="les">ES</button></span>
  {idioma}
</header>
<div class="wrap">
  <nav class="arbol">{nav}</nav>
  <main>
    {migas}
    {aviso}
    {cuerpo}
    <div class="pie">{pie}</div>
  </main>
</div>
<script>{js}</script>
<script src="/i18n.js"></script>
</body></html>
"""

if __name__ == "__main__":
    raise SystemExit(main())

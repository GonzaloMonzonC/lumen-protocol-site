// ── LUMEN Protocol · conmutador de idioma (interfaz) ──────────────────────────
// El esqueleto de la pagina (barra, nav, etiquetas) esta en dos idiomas con
// data-en / data-es. El CONTENIDO de cada documento es lo que es: hay docs en
// ingles y docs en espanol (cada uno marca su <html lang>). Este script NO
// cambia el documento; cambia la interfaz (botones, buscador, menu).
//
// El idioma se guarda en localStorage y vale para todas las paginas.
(function () {
  var KEY = 'lumen-protocol-lang';
  var DEFAULT = 'en';

  function aplicar(lang) {
    if (lang !== 'en' && lang !== 'es') lang = DEFAULT;
    document.documentElement.dataset.lang = lang;

    document.querySelectorAll('[data-' + lang + ']').forEach(function (el) {
      var v = el.getAttribute('data-' + lang);
      if (v !== null && v !== '') el.textContent = v;
    });
    document.querySelectorAll('[data-' + lang + '-html]').forEach(function (el) {
      var v = el.getAttribute('data-' + lang + '-html');
      if (v !== null && v !== '') el.innerHTML = v;
    });

    var len = document.getElementById('len');
    var les = document.getElementById('les');
    if (len) len.className = lang === 'en' ? 'on' : '';
    if (les) les.className = lang === 'es' ? 'on' : '';

    // placeholder del buscador (no es textContent)
    var q = document.getElementById('q');
    if (q) {
      var ph = q.getAttribute('data-ph-' + lang);
      if (ph) q.setAttribute('placeholder', ph);
    }
  }

  function guardar(lang) {
    try { localStorage.setItem(KEY, lang); } catch (e) {}
    aplicar(lang);
    // 30-dic-2026: al cambiar de idioma, si ESTA pagina existe en el otro,
    // ir a ella (no dejar al lector en la version espanola pidiendo ingles).
    var otra = document.documentElement.dataset.par;
    if (otra && lang !== document.documentElement.lang) {
      location.href = otra;
    }
  }

  function init() {
    var guardado = null;
    try { guardado = localStorage.getItem(KEY); } catch (e) {}
    // 30-dic-2026: sin preferencia guardada, manda el idioma de LA PAGINA
    // (un doc en espanol se lee con el menu en espanol, no con el en ingles).
    var delDoc = (document.documentElement.lang || '').slice(0, 2);
    var inicial = guardado || (delDoc === 'es' ? 'es' : DEFAULT);
    aplicar(inicial);

    var len = document.getElementById('len');
    var les = document.getElementById('les');
    if (len) len.addEventListener('click', function () { guardar('en'); });
    if (les) les.addEventListener('click', function () { guardar('es'); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

/* Accueil d'eperformance.pro : menus qui se referment, et démonstrations d'ePerformance Ads. */
(function () {
  'use strict'
  var tous = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)) }
  var menus = tous('.haut details')
  var fermer = function (sauf) { menus.forEach(function (m) { if (m !== sauf) m.open = false }) }
  menus.forEach(function (m) { m.addEventListener('toggle', function () { if (m.open) fermer(m) }) })
  document.addEventListener('click', function (e) { if (!e.target.closest('.haut details') || e.target.closest('.volet a')) fermer() })
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return
    var ouvert = menus.filter(function (m) { return m.open })[0]
    if (ouvert) { ouvert.open = false; ouvert.querySelector('summary').focus() }
  })

  var ecran = document.querySelector('.ecran'), pause = document.querySelector('.pause'), choix = tous('.choix button')
  if (!ecran) return // la page Contact partage cet en-tête, sans les démonstrations
  var petit = matchMedia('(max-width:760px)'), calme = matchMedia('(prefers-reduced-motion:reduce)').matches
  var film = null, nom = 'marge', vu = false, arretVoulu = calme
  var adresse = function (type) { return 'assets/accueil/' + nom + (petit.matches ? '-t.' : '-o.') + type }
  var dire = function (joue) { pause.textContent = joue ? 'Mettre en pause' : 'Voir la démonstration' }
  function jouer() {
    if (!film) {
      film = document.createElement('video')
      film.muted = true; film.loop = true; film.playsInline = true
      film.setAttribute('aria-hidden', 'true')
      film.onplaying = function () { dire(true) }
      film.onpause = function () { dire(false) }
      film.src = adresse('mp4')
      ecran.insertBefore(film, pause)
    }
    film.play().catch(function () { dire(false) })
  }
  function montrer(b) {
    nom = b.dataset.outil
    choix.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)) })
    if (film) { film.onpause = null; film.remove(); film = null }
    ecran.querySelector('img').src = adresse('webp')
    ecran.querySelector('source').srcset = 'assets/accueil/' + nom + '-t.webp'
    ecran.querySelector('img').alt = b.dataset.dit
    if (arretVoulu) dire(false); else jouer()
  }
  choix.forEach(function (b) { b.addEventListener('click', function () { if (!calme) arretVoulu = false; montrer(b) }) })
  pause.addEventListener('click', function () {
    if (film && !film.paused) { arretVoulu = true; film.pause() } else { arretVoulu = false; jouer() }
  })
  new IntersectionObserver(function (l) {
    vu = l[0].isIntersecting
    if (vu && !arretVoulu) jouer(); else if (!vu && film) film.pause()
  }, { threshold: 0.35 }).observe(ecran)
})()

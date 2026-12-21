/* Blog ePerformance : mesure des articles (v5.1).
   Umami (sans cookie, injecte par /assets/js/eperf-v5.js) : blog_cta, blog_scroll_75,
   blog_sommaire_click, blog_lien_interne.
   Pixel Meta, seulement si le visiteur a accepte Meta Pixel (epCookieConsent.read().meta) :
   ViewContent, BlogCTA (personnalise). Aucune donnee personnelle n'est envoyee. */
(function () {
  'use strict';

  var racine = document.querySelector('[data-blog-article]');
  if (!racine) return;
  var article = racine.getAttribute('data-blog-article');
  var intention = racine.getAttribute('data-blog-intention') || '';

  function umami(nom, donnees) {
    if (window.umami && typeof window.umami.track === 'function') {
      window.umami.track(nom, donnees || {});
    }
  }

  function publiciteAutorisee() {
    var c = window.epCookieConsent && typeof window.epCookieConsent.read === 'function' && window.epCookieConsent.read();
    return !!(c && c.meta && typeof window.fbq === 'function');
  }

  /* Le pixel ne se charge qu'apres l'accord : on attend au plus 60 secondes. */
  var essais = 0;
  var attente = window.setInterval(function () {
    essais += 1;
    if (publiciteAutorisee()) {
      window.fbq('track', 'ViewContent', { content_category: intention, content_name: article });
      window.clearInterval(attente);
    } else if (essais >= 60) {
      window.clearInterval(attente);
    }
  }, 1000);

  document.addEventListener('click', function (e) {
    var lien = e.target.closest && e.target.closest('a');
    if (!lien) return;
    var position = lien.getAttribute('data-blog-cta');
    if (position) {
      umami('blog_cta', { article: article, position: position, cible: lien.getAttribute('href') });
      if (publiciteAutorisee()) {
        window.fbq('trackCustom', 'BlogCTA', { content_name: article, position: position });
      }
      return;
    }
    if (lien.closest('.sommaire')) {
      umami('blog_sommaire_click', { article: article, cible: lien.getAttribute('href') });
      return;
    }
    var href = lien.getAttribute('href') || '';
    if (href.indexOf('/blog/') === 0 && lien.closest('.article-body')) {
      umami('blog_lien_interne', { article: article, cible: href });
    }
  });

  var scrollEnvoye = false;
  window.addEventListener('scroll', function () {
    if (scrollEnvoye) return;
    var bas = window.scrollY + window.innerHeight;
    if (bas >= document.documentElement.scrollHeight * 0.75) {
      scrollEnvoye = true;
      umami('blog_scroll_75', { article: article });
    }
  }, { passive: true });
})();

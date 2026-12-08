/* Blog ePerformance : mesure des articles (consigne du 7 déc. 2026, §5).
   Umami (sans cookie) : blog_cta {article, position, cible} (consigne blog 4, §4), blog_scroll_75,
   blog_sommaire_click, blog_lien_interne {article, cible}.
   Pixel Meta, seulement si le visiteur a accepté la publicité (consent.js) :
   ViewContent {content_category = intention, content_name = slug}, BlogCTA (personnalisé).
   Aucune donnée personnelle n'est envoyée. */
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
    var c = window.eperfConsent && window.eperfConsent.get && window.eperfConsent.get();
    return !!(c && c.ads && typeof window.fbq === 'function');
  }

  /* Le pixel ne se charge qu'après l'accord : on attend au plus 60 secondes. */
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

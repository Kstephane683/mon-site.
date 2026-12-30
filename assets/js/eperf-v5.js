(function () {
  'use strict';

  var THEME_KEY = 'eperf-mode'; // nouvelle clé : l'ancienne enregistrait « sombre » à chaque visite, sans choix
  var COOKIE_KEY = 'eperf_v5_cookie_prefs';
  var UMAMI_ID = 'bd5f2ffe-76a6-4684-ba41-2f0126648cd6';
  var UMAMI_SRC = 'https://analytics.eperformance.pro/script.js';
  var CLARITY_ID = 'w2e89n0biv';
  var META_PIXEL_ID = '4558744451042843';

  var clarityLoaded = false;
  var metaLoaded = false;
  var adsSeen50 = false;
  var viewContentSent = false;

  function genEventId(prefix) {
    if (window.crypto && typeof window.crypto.randomUUID === 'function') {
      return prefix + '_' + window.crypto.randomUUID();
    }
    return prefix + '_' + Date.now() + '_' + Math.random().toString(36).slice(2, 10);
  }

  /* 1. Theme : clair par defaut, sombre au choix du visiteur (garde seulement apres un clic) */
  function getTheme() {
    var current = document.documentElement.getAttribute('data-theme');
    return current === 'dark' ? 'dark' : 'light';
  }

  function applyTheme(theme, choisi) {
    var t = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', t);
    if (choisi) { try { localStorage.setItem(THEME_KEY, t); } catch (e) {} }
    var metaColor = document.querySelector('meta[name="theme-color"]');
    if (metaColor && !metaColor.hasAttribute('data-fixe')) metaColor.setAttribute('content', t === 'light' ? '#f7f5f0' : '#08080c');
    var nextLabel = t === 'light' ? 'Mode sombre' : 'Mode clair';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.textContent = nextLabel;
      btn.setAttribute('aria-label', 'Passer en ' + nextLabel.toLowerCase());
    });
  }

  applyTheme(getTheme());
  document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      applyTheme(getTheme() === 'dark' ? 'light' : 'dark', true);
    });
  });

  /* 2. Menu mobile */
  var btnMenu = document.getElementById('btnMenu');
  var drawer = document.getElementById('mobileDrawer');
  function closeDrawer() {
    if (!drawer || !btnMenu) return;
    drawer.classList.remove('open');
    btnMenu.setAttribute('aria-expanded', 'false');
  }
  if (btnMenu && drawer) {
    btnMenu.addEventListener('click', function () {
      var isOpen = drawer.classList.toggle('open');
      btnMenu.setAttribute('aria-expanded', String(isOpen));
    });
    drawer.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', closeDrawer);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeDrawer();
    });
  }

  /* 3. Tracking : Umami (sans cookie par defaut), Clarity & Meta Pixel apres consentement */
  /* Appareil de l'equipe (cookie pose depuis l'administration de l'Academy) : aucune mesure */
  /* Un aperçu (ordinateur de travail, branche en test) ne compte jamais : seul le vrai site est mesuré. */
  var sansMesure = !/^(www\.)?eperformance\.pro$/.test(location.hostname) || /(?:^|; )ep_sans_mesure=1/.test(document.cookie);

  function loadUmami() {
    if (sansMesure) return;
    if (document.documentElement.hasAttribute('data-no-analytics')) return;
    if (document.querySelector('script[data-website-id="' + UMAMI_ID + '"]')) return;
    var s = document.createElement('script');
    s.defer = true;
    s.src = UMAMI_SRC;
    s.setAttribute('data-website-id', UMAMI_ID);
    s.setAttribute('data-domains', 'eperformance.pro');
    s.setAttribute('data-do-not-track', 'true');
    document.head.appendChild(s);
  }
  loadUmami();

  function loadClarity() {
    if (sansMesure || clarityLoaded) return;
    clarityLoaded = true;
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r);
      t.async = 1;
      t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0];
      y.parentNode.insertBefore(t, y);
    })(window, document, 'clarity', 'script', CLARITY_ID);
  }

  function fireViewContentIfReady() {
    if (!metaLoaded || !adsSeen50 || viewContentSent || typeof window.fbq !== 'function') return;
    viewContentSent = true;
    window.fbq('track', 'ViewContent', {
      content_name: 'ePerformance Ads',
      content_category: 'Accueil'
    }, { eventID: genEventId('vc') });
  }

  function loadMetaPixel() {
    if (sansMesure || metaLoaded) return;
    metaLoaded = true;
    if (!window.fbq) {
      var n = window.fbq = function () {
        n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments);
      };
      if (!window._fbq) window._fbq = n;
      n.push = n;
      n.loaded = true;
      n.version = '2.0';
      n.queue = [];
      var s = document.createElement('script');
      s.async = true;
      s.src = 'https://connect.facebook.net/en_US/fbevents.js';
      document.head.appendChild(s);
    }
    window.fbq('init', META_PIXEL_ID);
    window.fbq('track', 'PageView', {}, { eventID: genEventId('pv') });
    fireViewContentIfReady();
  }

  function readCookiePrefs() {
    try {
      var raw = localStorage.getItem(COOKIE_KEY);
      if (!raw) return null;
      var parsed = JSON.parse(raw);
      return { clarity: Boolean(parsed.clarity), meta: Boolean(parsed.meta) };
    } catch (e) {
      return null;
    }
  }

  function saveCookiePrefs(prefs) {
    var payload = {
      clarity: Boolean(prefs.clarity),
      meta: Boolean(prefs.meta),
      updatedAt: new Date().toISOString()
    };
    try { localStorage.setItem(COOKIE_KEY, JSON.stringify(payload)); } catch (e) {}
    if (payload.clarity) loadClarity();
    if (payload.meta) loadMetaPixel();
    var banner = document.getElementById('cookieBanner');
    if (banner) banner.classList.add('hidden');
  }

  window.epCookieConsent = {
    read: readCookiePrefs,
    save: saveCookiePrefs,
    genEventId: genEventId
  };

  var existingPrefs = readCookiePrefs();
  var banner = document.getElementById('cookieBanner');
  if (existingPrefs) {
    if (existingPrefs.clarity) loadClarity();
    if (existingPrefs.meta) loadMetaPixel();
    if (banner) banner.classList.add('hidden');
  } else if (banner) {
    banner.classList.remove('hidden');
  }

  var ckAccept = document.getElementById('ckAccept');
  var ckRefuse = document.getElementById('ckRefuse');
  if (ckAccept) {
    ckAccept.addEventListener('click', function () {
      saveCookiePrefs({ clarity: true, meta: true });
    });
  }
  if (ckRefuse) {
    ckRefuse.addEventListener('click', function () {
      saveCookiePrefs({ clarity: false, meta: false });
    });
  }

  /* 4. Observation 50% de la section ePerformance Ads (ViewContent) */
  var adsSection = document.getElementById('eperformance-ads');
  if (adsSection && 'IntersectionObserver' in window) {
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting && entry.intersectionRatio >= 0.5) {
          adsSeen50 = true;
          fireViewContentIfReady();
          obs.disconnect();
        }
      });
    }, { threshold: 0.5 });
    obs.observe(adsSection);
  }

  /* 5. Verificateur de certificat en ligne (index.html) */
  var certForm = document.getElementById('certForm');
  var certInput = document.getElementById('certInput');
  var certResult = document.getElementById('certResult');
  var btnTestCert = document.getElementById('btnTestCert');

  function esc(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function renderCertCheck(rawCode) {
    if (!certResult) return;
    var code = String(rawCode || '').trim().toUpperCase();
    if (certInput) certInput.value = code;

    if (code === 'EP-2026-EXEMPE') {
      certResult.innerHTML =
        '<div class="card card-accent cert-box-ok">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">' +
            '<span class="pill pill-ok">Statut : Valide · Certificat authentifie</span>' +
            '<code style="font-size:12px;color:var(--gold);font-weight:700;">EP-2026-EXEMPE</code>' +
          '</div>' +
          '<div class="grid-3" style="font-size:13px;">' +
            '<div><span style="color:var(--text-muted);display:block;">Titulaire exemple</span><strong>Demonstration Publique</strong></div>' +
            '<div><span style="color:var(--text-muted);display:block;">Grade obtenu</span><strong>Architecte Performance Meta</strong></div>' +
            '<div><span style="color:var(--text-muted);display:block;">Seuil valide</span><strong>&gt;= 80 % (Controle de connaissance)</strong></div>' +
          '</div>' +
          '<div>' +
            '<a href="https://ads.eperformance.pro/verifier/EP-2026-EXEMPE" target="_blank" rel="noopener" class="btn btn-secondary btn-sm">' +
              'Consulter la fiche officielle sur ads.eperformance.pro' +
            '</a>' +
          '</div>' +
        '</div>';
    } else if (/^EP-\d{4}-[A-Z0-9]{6}$/.test(code)) {
      certResult.innerHTML =
        '<div class="cert-box-valid">' +
          '<span>Format reconnu. La verification en direct s\'effectue sur le registre public :</span>' +
          '<a href="https://ads.eperformance.pro/verifier/' + esc(code) + '" target="_blank" rel="noopener" class="btn btn-primary btn-sm">' +
            'Ouvrir ads.eperformance.pro/verifier/' + esc(code) +
          '</a>' +
        '</div>';
    } else {
      certResult.innerHTML =
        '<div class="cert-box-err">' +
          'Format invalide. Veuillez saisir un identifiant au format EP-AAAA-XXXXXX (exemple : EP-2026-EXEMPE).' +
        '</div>';
    }
  }

  if (certForm && certInput) {
    certForm.addEventListener('submit', function (e) {
      e.preventDefault();
      renderCertCheck(certInput.value);
    });
  }
  if (btnTestCert) {
    btnTestCert.addEventListener('click', function () {
      renderCertCheck('EP-2026-EXEMPE');
    });
  }
})();

(function () {
  'use strict';
  var consent = window.epCookieConsent || {};
  function esc(s) {
    return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* Panneau interactif cookies.html */
  var swClarity = document.getElementById('swClarity');
  var swMeta = document.getElementById('swMeta');
  var btnSave = document.getElementById('btnSaveCookies');
  var savedMsg = document.getElementById('cookiesSavedMsg');
  if (swClarity && swMeta && btnSave) {
    var cur = (typeof consent.read === 'function' && consent.read()) || { clarity: false, meta: false };
    var draft = { clarity: Boolean(cur.clarity), meta: Boolean(cur.meta) };
    function paint() {
      swClarity.classList.toggle('on', draft.clarity);
      swClarity.setAttribute('aria-checked', String(draft.clarity));
      swMeta.classList.toggle('on', draft.meta);
      swMeta.setAttribute('aria-checked', String(draft.meta));
    }
    paint();
    swClarity.addEventListener('click', function () { draft.clarity = !draft.clarity; paint(); if (savedMsg) savedMsg.style.display = 'none'; });
    swMeta.addEventListener('click', function () { draft.meta = !draft.meta; paint(); if (savedMsg) savedMsg.style.display = 'none'; });
    btnSave.addEventListener('click', function () {
      if (typeof consent.save === 'function') consent.save(draft);
      if (savedMsg) savedMsg.style.display = 'inline';
    });
  }

  /* Formulaire /contact + Cloudflare Turnstile + Meta Pixel Lead */
  var form = document.getElementById('contactForm');
  if (!form) return;

  var cfg = window.EP_CONTACT_CONFIG || {};
  var fSubject = document.getElementById('fSubject');
  var fName = document.getElementById('fName');
  var fEmail = document.getElementById('fEmail');
  var fOrg = document.getElementById('fOrg');
  var fMsg = document.getElementById('fMsg');
  var errBox = document.getElementById('contactErr');
  var okBox = document.getElementById('contactSuccess');
  var btnSubmit = document.getElementById('btnContactSubmit');
  var tsMount = document.getElementById('turnstileMount');
  var tsFallback = document.getElementById('turnstileFallback');
  var btnTs = document.getElementById('btnTurnstile');
  var tsBox = document.getElementById('tsCheckBox');
  var tsLabel = document.getElementById('tsLabel');

  var sujet = (new URLSearchParams(window.location.search).get('sujet') || '').toLowerCase();
  var FORMATION = 'Formation en publicité Meta Ads';
  if (fSubject && (sujet === 'entreprise' || sujet === 'devis' || sujet === 'formation')) fSubject.value = FORMATION + ', en présentiel';
  if (fSubject && sujet === 'conference') fSubject.value = 'Participation à une conférence';

  var tsState = 'idle', tsProof = '';
  if (cfg.turnstileSiteKey && tsMount) {
    if (tsFallback) tsFallback.style.display = 'none';
    window.epOnTurnstileSuccess = function (tok) { tsProof = tok; tsState = 'ok'; };
    window.epOnTurnstileExpired = function () { tsProof = ''; tsState = 'idle'; };
    var theme = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
    tsMount.innerHTML = '<div class="cf-turnstile" data-sitekey="' + esc(cfg.turnstileSiteKey) + '" data-callback="epOnTurnstileSuccess" data-expired-callback="epOnTurnstileExpired" data-theme="' + theme + '"></div>';
    var sc = document.createElement('script');
    sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js';
    sc.async = true; sc.defer = true;
    // Le controle anti-robot n'est charge qu'a l'approche du formulaire : l'accueil reste leger.
    if ('IntersectionObserver' in window) {
      var guet = new IntersectionObserver(function (l) {
        if (!l.some(function (x) { return x.isIntersecting; })) return;
        guet.disconnect(); document.head.appendChild(sc);
      }, { rootMargin: '600px' });
      guet.observe(form);
    } else document.head.appendChild(sc);
  } else if (btnTs && tsBox && tsLabel) {
    btnTs.addEventListener('click', function () {
      if (tsState !== 'idle') return;
      tsState = 'loading';
      tsBox.innerHTML = '<span class="spinner"></span>';
      tsLabel.textContent = 'Vérification en cours...';
      setTimeout(function () {
        tsState = 'ok'; tsProof = 'ok-preview';
        tsBox.classList.add('ok'); tsBox.textContent = 'OK';
        tsLabel.textContent = 'Vérification validée (Cloudflare Turnstile)';
      }, 350);
    });
  }

  function showErr(msg) { if (errBox) { errBox.textContent = msg; errBox.style.display = 'block'; } }
  function trackLead(subject) {
    if (window.umami && typeof window.umami.track === 'function') window.umami.track('site-contact-submit', { sujet: subject });
    if (subject.indexOf(FORMATION) === 0 && typeof window.fbq === 'function') {
      var eid = typeof consent.genEventId === 'function' ? consent.genEventId('lead') : 'lead_' + Date.now();
      window.fbq('track', 'Lead', { content_name: 'Demande de formation', content_category: 'ePerformance' }, { eventID: eid });
    }
  }
  function showSuccess(d, sent) {
    form.style.display = 'none';
    var mailto = 'mailto:bonjour@eperformance.pro?subject=' + encodeURIComponent('[ePerformance] ' + d.subject) +
      '&body=' + encodeURIComponent('Nom : ' + d.name + '\nE-mail : ' + d.email + (d.org ? '\nOrganisation : ' + d.org : '') + '\n\nMessage :\n' + d.message);
    okBox.innerHTML = '<div class="alert-ok"><span class="pill pill-ok" style="align-self:flex-start;">' + (sent ? 'Demande enregistrée' : 'Demande prête à l\'envoi') + '</span>' +
      '<h2 class="h3">' + (sent ? 'Votre message a bien été transmis.' : 'Finalisez votre envoi vers bonjour@eperformance.pro') + '</h2>' +
      '<p style="font-size:13.5px;color:var(--text);">Merci <strong>' + esc(d.name) + '</strong>. ' + (sent ? 'Réponse sous 24 à 48 h ouvrées à <strong>' + esc(d.email) + '</strong>.' : 'Cliquez ci-dessous pour ouvrir votre message pré-rempli vers <strong>bonjour@eperformance.pro</strong>.') + '</p>' +
      '<div style="display:flex;gap:10px;flex-wrap:wrap;">' + (!sent ? '<a href="' + mailto + '" class="btn btn-primary btn-sm">Ouvrir le message pré-rempli</a>' : '') +
      '<button type="button" class="btn btn-secondary btn-sm" id="btnNewMsg">Envoyer un autre message</button></div></div>';
    okBox.style.display = 'block';
    okBox.scrollIntoView({ block: 'center' });
    document.getElementById('btnNewMsg').addEventListener('click', function () {
      form.reset(); form.style.display = '';
      if (cfg.turnstileSiteKey && window.turnstile) { tsState = 'idle'; tsProof = ''; window.turnstile.reset(); } okBox.style.display = 'none';
      if (errBox) errBox.style.display = 'none';
      if (!cfg.turnstileSiteKey && tsBox && tsLabel) {
        tsState = 'idle'; tsProof = ''; tsBox.classList.remove('ok'); tsBox.textContent = '';
        tsLabel.textContent = 'Confirmer que vous êtes humain';
      }
    });
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (errBox) errBox.style.display = 'none';
    var d = { subject: fSubject.value, name: fName.value.trim(), email: fEmail.value.trim(), org: fOrg.value.trim(), message: fMsg.value.trim(), turnstileToken: tsProof };
    if (!d.name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email) || d.message.length < 10) return showErr('Veuillez renseigner votre nom, un e-mail valide et votre message (10 caractères minimum).');
    if (tsState !== 'ok') return showErr('Veuillez confirmer que vous êtes humain avant l\'envoi.');
    if (cfg.endpoint) {
      btnSubmit.disabled = true; btnSubmit.textContent = 'Envoi en cours...';
      fetch(cfg.endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(d) })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); trackLead(d.subject); showSuccess(d, true); })
        .catch(function () { showErr('L\'envoi automatique a échoué. Vous pouvez écrire directement à bonjour@eperformance.pro.'); })
        .finally(function () { btnSubmit.disabled = false; btnSubmit.textContent = 'Envoyer votre demande'; });
    } else {
      trackLead(d.subject); showSuccess(d, false);
    }
  });
})();

/* Chat des visiteurs et compteur de visites : les memes fichiers qu'ePerformance Ads, sans cookie. Ici, le chat vouvoie. */
(function () {
  'use strict';
  if (!/(^|\.)eperformance\.pro$/.test(location.hostname)) return;
  ['ep-visite.js', 'ep-chat.js'].forEach(function (nom) {
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://ads.eperformance.pro/' + nom;
    s.setAttribute('data-vous', '');
    document.head.appendChild(s);
  });
})();

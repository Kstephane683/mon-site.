(function () {
  'use strict';

  var THEME_KEY = 'eperf-theme';
  var COOKIE_KEY = 'eperf_v5_cookie_prefs';
  var UMAMI_ID = 'bd5f2ffe-76a6-4684-ba41-2f0126648cd6';
  var UMAMI_SRC = 'https://analytics.eperformance.pro/script.js';
  var CLARITY_ID = 'w2e89n0biv';
  var META_PIXEL_ID = '1592627695615531';

  var clarityLoaded = false;
  var metaLoaded = false;
  var academySeen50 = false;
  var viewContentSent = false;

  function genEventId(prefix) {
    if (window.crypto && typeof window.crypto.randomUUID === 'function') {
      return prefix + '_' + window.crypto.randomUUID();
    }
    return prefix + '_' + Date.now() + '_' + Math.random().toString(36).slice(2, 10);
  }

  /* 1. Theme Sombre Luxe (defaut) / Clair Editorial */
  function getTheme() {
    var current = document.documentElement.getAttribute('data-theme');
    return current === 'light' ? 'light' : 'dark';
  }

  function applyTheme(theme) {
    var t = theme === 'light' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', t);
    try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
    var metaColor = document.querySelector('meta[name="theme-color"]');
    if (metaColor) metaColor.setAttribute('content', t === 'light' ? '#f7f5f0' : '#08080c');
    var nextLabel = t === 'light' ? 'Mode sombre' : 'Mode clair';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.textContent = nextLabel;
      btn.setAttribute('aria-label', 'Passer en ' + nextLabel.toLowerCase());
    });
  }

  applyTheme(getTheme());
  document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      applyTheme(getTheme() === 'dark' ? 'light' : 'dark');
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
  function loadUmami() {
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
    if (clarityLoaded) return;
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
    if (!metaLoaded || !academySeen50 || viewContentSent || typeof window.fbq !== 'function') return;
    viewContentSent = true;
    window.fbq('track', 'ViewContent', {
      content_name: 'META ADS 360',
      content_category: 'ePerformance Academy'
    }, { eventID: genEventId('vc') });
  }

  function loadMetaPixel() {
    if (metaLoaded) return;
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

  /* 4. Observation 50% de la section Academy (ViewContent) */
  var academySection = document.getElementById('academy-vedette');
  if (academySection && 'IntersectionObserver' in window) {
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting && entry.intersectionRatio >= 0.5) {
          academySeen50 = true;
          fireViewContentIfReady();
          obs.disconnect();
        }
      });
    }, { threshold: 0.5 });
    obs.observe(academySection);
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
            '<a href="https://academy.eperformance.pro/verifier/EP-2026-EXEMPE" target="_blank" rel="noopener" class="btn btn-secondary btn-sm">' +
              'Consulter la fiche officielle sur academy.eperformance.pro' +
            '</a>' +
          '</div>' +
        '</div>';
    } else if (/^EP-\d{4}-[A-Z0-9]{6}$/.test(code)) {
      certResult.innerHTML =
        '<div class="cert-box-valid">' +
          '<span>Format reconnu. La verification en direct s\'effectue sur le registre public :</span>' +
          '<a href="https://academy.eperformance.pro/verifier/' + esc(code) + '" target="_blank" rel="noopener" class="btn btn-primary btn-sm">' +
            'Ouvrir academy.eperformance.pro/verifier/' + esc(code) +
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

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
}

function esc(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

async function sendBrevoEmail(apiKey, payload) {
  return fetch('https://api.brevo.com/v3/smtp/email', {
    method: 'POST',
    headers: {
      'api-key': apiKey,
      'content-type': 'application/json',
      'accept': 'application/json',
    },
    body: JSON.stringify(payload),
  });
}

export async function onRequestPost({ request, env }) {
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, error: 'Payload JSON invalide.' }, 400);
  }

  const subject = String(body.subject || 'Demande de contact').trim().slice(0, 150);
  const name = String(body.name || '').trim().slice(0, 120);
  const email = String(body.email || '').trim().slice(0, 180);
  const org = String(body.org || '').trim().slice(0, 150);
  const message = String(body.message || '').trim().slice(0, 4000);
  const cfProof = String(body.turnstileToken || '').trim();

  if (!name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || message.length < 10) {
    return json({ ok: false, error: 'Champs obligatoires incomplets ou invalides.' }, 400);
  }

  // Vérification Cloudflare Turnstile (active dès que TURNSTILE_SECRET_KEY est définie)
  if (env.TURNSTILE_SECRET_KEY) {
    if (!cfProof) {
      return json({ ok: false, error: 'Vérification Turnstile manquante.' }, 400);
    }
    const formData = new FormData();
    formData.append('secret', env.TURNSTILE_SECRET_KEY);
    formData.append('response', cfProof);
    const ip = request.headers.get('CF-Connecting-IP');
    if (ip) formData.append('remoteip', ip);

    const tsRes = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      body: formData,
    });
    const tsJson = await tsRes.json();
    if (!tsJson.success) {
      return json({ ok: false, error: 'Échec de la vérification anti-spam.' }, 403);
    }
  }

  if (!env.BREVO_API_KEY) {
    return json({ ok: false, error: 'Configuration Brevo absente côté serveur.' }, 500);
  }

  const senderEmail = env.BREVO_SENDER_EMAIL || 'bonjour@eperformance.pro';
  const toEmail = env.CONTACT_TO_EMAIL || 'bonjour@eperformance.pro';

  // 1. Notification interne vers ePerformance
  const adminHtml = `
    <div style="font-family:Arial,sans-serif;line-height:1.6;color:#111;">
      <h2 style="margin:0 0 12px;">Nouvelle demande via eperformance.pro/contact</h2>
      <p><strong>Objet :</strong> ${esc(subject)}<br>
      <strong>Nom :</strong> ${esc(name)}<br>
      <strong>E-mail :</strong> <a href="mailto:${esc(email)}">${esc(email)}</a><br>
      ${org ? `<strong>Organisation :</strong> ${esc(org)}<br>` : ''}</p>
      <hr style="border:none;border-top:1px solid #ddd;margin:16px 0;">
      <p style="white-space:pre-wrap;">${esc(message)}</p>
    </div>
  `;

  const adminText = [
    `Objet : ${subject}`,
    `Nom : ${name}`,
    `E-mail : ${email}`,
    org ? `Organisation : ${org}` : null,
    '',
    'Message :',
    message,
  ].filter(Boolean).join('\n');

  const adminRes = await sendBrevoEmail(env.BREVO_API_KEY, {
    sender: { name: 'ePerformance (Contact)', email: senderEmail },
    to: [{ email: toEmail, name: 'ePerformance' }],
    replyTo: { email, name },
    subject: `[ePerformance] ${subject} — ${name}`,
    htmlContent: adminHtml,
    textContent: adminText,
  });

  if (!adminRes.ok) {
    return json({ ok: false, error: 'Erreur lors de l’envoi via Brevo.' }, 502);
  }

  // 2. Accusé de réception automatique envoyé au prospect (non bloquant)
  const ackHtml = `
    <div style="font-family:Arial,sans-serif;line-height:1.6;color:#111;max-width:600px;">
      <p style="margin:0 0 14px;">Bonjour ${esc(name)},</p>
      <p style="margin:0 0 14px;">Nous avons bien reçu votre demande concernant <strong>${esc(subject)}</strong>.</p>
      <p style="margin:0 0 14px;">Nous vous répondrons sous <strong>24 à 48 heures ouvrées</strong> à cette adresse. Si vous souhaitez apporter une précision, vous pouvez simplement répondre à cet e-mail.</p>
      <div style="border-left:3px solid #c9a96e;padding:10px 14px;margin:18px 0;background:#f8f7f4;color:#333;">
        <div style="font-size:12px;text-transform:uppercase;letter-spacing:0.5px;color:#666;margin-bottom:6px;">Récapitulatif de votre message</div>
        <div style="white-space:pre-wrap;font-size:14px;">${esc(message)}</div>
      </div>
      <p style="margin:20px 0 0;color:#444;font-size:14px;">Cordialement,<br><strong>L’équipe ePerformance</strong><br><a href="https://eperformance.pro" style="color:#8a6d3b;text-decoration:none;">eperformance.pro</a></p>
    </div>
  `;

  const ackText = [
    `Bonjour ${name},`,
    '',
    `Nous avons bien reçu votre demande concernant : ${subject}.`,
    'Nous vous répondrons sous 24 à 48 heures ouvrées à cette adresse. Si vous souhaitez apporter une précision, répondez simplement à cet e-mail.',
    '',
    'Récapitulatif de votre message :',
    message,
    '',
    'Cordialement,',
    'L’équipe ePerformance',
    'https://eperformance.pro',
  ].join('\n');

  try {
    await sendBrevoEmail(env.BREVO_API_KEY, {
      sender: { name: 'ePerformance', email: senderEmail },
      to: [{ email, name }],
      replyTo: { email: toEmail, name: 'ePerformance' },
      subject: 'Nous avons bien reçu votre message — ePerformance',
      htmlContent: ackHtml,
      textContent: ackText,
    });
  } catch {
    // On ne bloque pas la confirmation si seul l'accusé de réception échoue
  }

  return json({ ok: true });
}

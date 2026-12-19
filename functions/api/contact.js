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

  const htmlContent = `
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

  const textContent = [
    `Objet : ${subject}`,
    `Nom : ${name}`,
    `E-mail : ${email}`,
    org ? `Organisation : ${org}` : null,
    '',
    'Message :',
    message,
  ].filter(Boolean).join('\n');

  const brevoRes = await fetch('https://api.brevo.com/v3/smtp/email', {
    method: 'POST',
    headers: {
      'api-key': env.BREVO_API_KEY,
      'content-type': 'application/json',
      'accept': 'application/json',
    },
    body: JSON.stringify({
      sender: { name: 'ePerformance (Contact)', email: senderEmail },
      to: [{ email: toEmail, name: 'ePerformance' }],
      replyTo: { email, name },
      subject: `[ePerformance] ${subject} — ${name}`,
      htmlContent,
      textContent,
    }),
  });

  if (!brevoRes.ok) {
    return json({ ok: false, error: 'Erreur lors de l’envoi via Brevo.' }, 502);
  }

  return json({ ok: true });
}

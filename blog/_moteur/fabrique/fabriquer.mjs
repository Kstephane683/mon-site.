// Fabrique le pack réseaux d'un article. node fabriquer.mjs <slug> <dossier de sortie> [verifier|images|video|tout]
// Lit contenus/<slug>.mjs, écrit video.mp4, facebook.jpg, li-XX.jpg, fiche-google.jpg, les textes et manifest.json.
import { mkdirSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { images, navigateur, page, video } from './rendu.mjs'
import { STYLES, creerSon } from './son.mjs'
import { fautes, lire } from './regles.mjs'
import { caler, melanger } from './voix.mjs'
const SITE = 'https://eperformance.pro/blog/'
const lien = (slug, r) => `${SITE}${slug}?utm_source=${r}&utm_medium=social&utm_campaign=${slug}`
/** La vidéo verticale, avec sa musique calée sur les changements de scène. */
export async function faireVideo(b, q, sortie, voix = null) {
  const lire = async (v) => { const { p, info } = await page(b, v); await p.close(); return info }
  const base = { format: 'video', ...q.video }, brute = await lire(base)
  const v = voix ? { ...base, scenes: caler(base.scenes, voix, brute) } : base, info = voix ? await lire(v) : brute
  const musique = sortie.replace(/\.mp4$/, '.wav'), son = voix ? sortie.replace(/\.mp4$/, '.mix.wav') : musique
  creerSon({ duree: info.duree, coupes: info.scenes.map(([a]) => a), style: q.son ?? 'afro', graine: q.titre.length }, musique)
  if (voix) melanger(musique, voix, info, son)
  await video(b, v, sortie, { son }); for (const f of new Set([musique, son])) unlinkSync(f); return info
}
export async function fabriquer(slug, d, quoi = 'tout', b = null) {
  const q = await lire(slug), f = fautes(q); if (!STYLES.includes(q.son)) f.push(`son inconnu : ${q.son}`)
  if (f.length) throw new Error(`${slug} : ${f.join(' ; ')}`)
  if (quoi === 'verifier') return q
  mkdirSync(d, { recursive: true }); const mien = !b; b ??= await navigateur()
  const pages = q.pdf.scenes.map((_, i) => `li-${String(i + 1).padStart(2, '0')}.jpg`)
  if (quoi !== 'video') {
    for (const x of readdirSync(d)) if (/^li-\d+\.jpg$/.test(x)) unlinkSync(join(d, x))
    await images(b, { nom: slug, format: 'image', theme: q.image.theme, scenes: [q.image] }, [join(d, 'facebook.jpg')], 90)
    await images(b, { nom: slug, format: 'google', theme: q.google?.theme ?? q.image.theme, scenes: [q.google ?? q.image] }, [join(d, 'fiche-google.jpg')])
    await images(b, { nom: slug, format: 'page', ...q.pdf }, pages.map((x) => join(d, x)), 84)
    const T = { 'instagram.txt': q.ig, 'facebook-reel.txt': (q.fbr ?? q.ig).replace(/\n+Le guide complet est sur mon blog, lien dans ma bio\./, ''), 'facebook-image.txt': q.fb, 'facebook-commentaire.txt': `L’article complet : ${lien(slug, 'facebook')}`, 'linkedin.txt': q.li, 'linkedin-commentaire.txt': `L’article complet : ${lien(slug, 'linkedin')}`, 'snapchat.txt': q.snap, 'whatsapp.txt': `${q.wa}\n${lien(slug, 'whatsapp')}`, 'fiche-google.txt': q.gg }
    for (const [n, t] of Object.entries(T)) writeFileSync(join(d, n), t.trim() + '\n')
    writeFileSync(join(d, 'manifest.json'), JSON.stringify({ version: 2, slug, title: q.titre, article_url: SITE + slug, envois: [
      { titre: 'VIDÉO VERTICALE · Instagram, réel Facebook, Snapchat, statut WhatsApp', type: 'video', fichiers: ['video.mp4'], textes: [['INSTAGRAM · légende', 'instagram.txt'], ['RÉEL FACEBOOK · légende', 'facebook-reel.txt'], ['SNAPCHAT · titre', 'snapchat.txt'], ['STATUT WHATSAPP · texte', 'whatsapp.txt']] },
      { titre: 'FACEBOOK · image', type: 'photo', fichiers: ['facebook.jpg'], textes: [['FACEBOOK · texte du post', 'facebook-image.txt'], ['FACEBOOK · à mettre en premier commentaire', 'facebook-commentaire.txt']] },
      { titre: `LINKEDIN · document PDF, ${pages.length} pages`, type: 'pdf', nom: `${slug}.pdf`, titre_pdf: q.pdf.titre, fichiers: pages, textes: [['LINKEDIN · titre du document', null, q.pdf.titre], ['LINKEDIN · texte du post', 'linkedin.txt'], ['LINKEDIN · à mettre en premier commentaire', 'linkedin-commentaire.txt']] },
      { titre: 'FICHE GOOGLE · image', type: 'photo', fichiers: ['fiche-google.jpg'], textes: [['FICHE GOOGLE · texte', 'fiche-google.txt'], ['FICHE GOOGLE · bouton « En savoir plus »', null, `${SITE}${slug}?utm_source=gbp&utm_medium=post&utm_campaign=${slug}`]] },
    ] }, null, 1) + '\n')
  }
  if (quoi !== 'images') { const i = await faireVideo(b, q, join(d, 'video.mp4')); console.log(`${slug} vidéo ${i.duree.toFixed(1)} s`) }
  if (mien) await b.close(); return q
}
/** Une promo de l'application : une vidéo et ses textes, rien d'autre. Le lien mène à l'essai gratuit. */
export async function promo(nom, d, quoi = 'tout', b = null) {
  const q = await lire(nom), f = fautes(q, false); for (const k of ['ig', 'li', 'snap', 'wa']) if (!q[k]) f.push(`texte manquant : ${k}`)
  if (f.length) throw new Error(`${nom} : ${f.join(' ; ')}`)
  if (quoi === 'verifier') return q
  mkdirSync(d, { recursive: true }); const l = (r) => `https://academy.eperformance.pro/essai?utm_source=${r}&utm_medium=social&utm_campaign=${nom.slice(11)}`
  const T = { 'instagram.txt': q.ig, 'facebook-reel.txt': (q.fb ?? q.ig).replaceAll('Lien dans ma bio', 'Lien en commentaire').replaceAll('lien dans ma bio', 'lien en commentaire').replaceAll('est dans ma bio', 'est en commentaire'), 'facebook-commentaire.txt': `Essaie gratuitement : ${l('facebook')}`, 'linkedin.txt': q.li, 'linkedin-commentaire.txt': `L’essai gratuit : ${l('linkedin')}`, 'snapchat.txt': q.snap, 'whatsapp.txt': `${q.wa}\n${l('whatsapp')}` }
  if (quoi !== 'video') for (const [n, t] of Object.entries(T)) writeFileSync(join(d, n), t.trim() + '\n')
  if (quoi !== 'video') writeFileSync(join(d, 'manifest.json'), JSON.stringify({ version: 2, slug: nom, title: q.titre, envois: [{ titre: 'VIDÉO VERTICALE · Instagram, réel Facebook, LinkedIn, Snapchat, statut WhatsApp', type: 'video', fichiers: ['video.mp4'], textes: [
    ['LINKEDIN · texte de la vidéo', 'linkedin.txt'], ['LINKEDIN · à mettre en premier commentaire', 'linkedin-commentaire.txt'], ['INSTAGRAM · légende', 'instagram.txt'], ['RÉEL FACEBOOK · légende', 'facebook-reel.txt'], ['FACEBOOK · à mettre en premier commentaire', 'facebook-commentaire.txt'], ['SNAPCHAT · titre', 'snapchat.txt'], ['STATUT WHATSAPP · texte', 'whatsapp.txt']] }] }, null, 1) + '\n')
  if (quoi !== 'textes') { const mien = !b; b ??= await navigateur(); const i = await faireVideo(b, q, join(d, 'video.mp4')); if (mien) await b.close(); console.log(`${nom} vidéo ${i.duree.toFixed(1)} s`) }
  return q
}
if (process.argv[1] === import.meta.filename && /^\d{4}-/.test(process.argv[2])) await promo(...process.argv.slice(2))
else if (process.argv[1] === import.meta.filename) { const [, , s, d, quoi] = process.argv; await fabriquer(s, d, quoi) }

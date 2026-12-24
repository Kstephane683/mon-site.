// Fabrique le pack réseaux d'un article. node fabriquer.mjs <slug> <dossier de sortie> [verifier|images|video|tout]
// Lit contenus/<slug>.mjs, écrit video.mp4, facebook.jpg, li-XX.jpg, fiche-google.jpg, les textes et manifest.json.
import { mkdirSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { images, navigateur, page, video } from './rendu.mjs'
import { STYLES, creerSon } from './son.mjs'
const SITE = 'https://eperformance.pro/blog/', MIN_PAGES = 10
export const THEMES = ['or', 'nuit', 'papier', 'alerte', 'foret', 'wax', 'brut', 'console', 'ciel']
/** Apostrophes courbes partout. */
export const propre = (x) => typeof x === 'string' ? x.replace(/(\p{L})'/gu, '$1’') : Array.isArray(x) ? x.map(propre) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, propre(v)])) : x
export async function lire(slug) { return propre((await import(pathToFileURL(join(import.meta.dirname, 'contenus', `${slug}.mjs`)).href)).default) }
const INTERDITS = [[/[—–]/, 'tiret long'], [/\p{Extended_Pictographic}/u, 'emoji'], [/wa\.me/i, 'lien wa.me'], [/\b(ventes? garanties?|résultats? garantis?|clients? garantis?|100 ?% s[uû]r|sans risque|résultats? assurés?)\b/i, 'promesse'], [/chariow/i, 'prestataire nommé'], [/\*\*/, 'gras Markdown']]
/** Les règles que chaque contenu doit respecter ; renvoie la liste des fautes. */
export function fautes(q, article = true) {
  const f = [], tout = JSON.stringify(q)
  for (const [r, n] of INTERDITS) if (r.test(tout)) f.push(`${n} : ${tout.match(r)[0]}`)
  if (q.video) { if (q.video.scenes.length < 5) f.push('vidéo : moins de 5 scènes'); if (/https?:|\.pro\b|\.com\b/.test(JSON.stringify(q.video))) f.push('vidéo : adresse affichée (Snapchat la limite)') }
  if (article) { if (!q.pdf || q.pdf.scenes.length < MIN_PAGES) f.push(`PDF : ${q.pdf?.scenes.length ?? 0} pages, minimum ${MIN_PAGES}`); for (const k of ['ig', 'fb', 'li', 'snap', 'wa', 'gg']) if (!q[k]) f.push(`texte manquant : ${k}`) }
  if ((q.ig?.length ?? 0) > 2200) f.push('Instagram : plus de 2 200 caractères'); if ((q.li?.length ?? 0) > 3000) f.push('LinkedIn : plus de 3 000 caractères')
  for (const p of [q.video, q.pdf, q.image].filter(Boolean)) if (!THEMES.includes(p.theme)) f.push(`univers inconnu : ${p.theme}`)
  return f
}
const lien = (slug, r) => `${SITE}${slug}?utm_source=${r}&utm_medium=social&utm_campaign=${slug}`
/** La vidéo verticale, avec sa musique calée sur les changements de scène. */
export async function faireVideo(b, q, sortie) {
  const v = { format: 'video', ...q.video }, { p, info } = await page(b, v); await p.close()
  const son = sortie.replace(/\.mp4$/, '.wav'); creerSon({ duree: info.duree, coupes: info.scenes.map(([a]) => a), style: q.son ?? 'afro', graine: q.titre.length }, son)
  await video(b, v, sortie, { son }); unlinkSync(son); return info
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
if (process.argv[1] === import.meta.filename) { const [, , s, d, quoi] = process.argv; await fabriquer(s, d, quoi) }

// TikTok : textes des vidéos et des carrousels de photos (plein écran, 1080×1920, tirés des pages du PDF).
// node tiktok.mjs <slug> <dossier du paquet> [textes] : ajoute tiktok*.txt, tt-XX.jpg et l'envoi TikTok du manifeste.
// Un nouveau contenu porte son propre champ tt: { v: texte vidéo, t: titre du carrousel (90 car. max), c: texte du carrousel }.
import { existsSync, readFileSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { images, navigateur } from './rendu.mjs'
import { lire } from './regles.mjs'
import { TEXTES, fautesTiktok } from './tiktok-textes.mjs'
const MAX = 10
export async function tiktok(slug, d, quoi = 'tout', b = null) {
  const q = await lire(slug), tt = q.tt ?? TEXTES[slug], article = !/^\d{4}-/.test(slug), f = fautesTiktok(tt, article)
  if (f.length) throw new Error(`${slug} : ${f.join(' ; ')}`)
  writeFileSync(join(d, 'tiktok.txt'), tt.v + '\n')
  const j = join(d, 'manifest.json'), m = existsSync(j) && JSON.parse(readFileSync(j, 'utf8')), ecrire = (envois) => writeFileSync(j, JSON.stringify({ ...m, envois }, null, 1) + '\n')
  // TikTok passe en premier dans les textes de la vidéo, juste après LinkedIn.
  const avecTiktok = (v) => { const T = v.textes.filter(([t]) => !t.startsWith('TIKTOK')), n = T.filter(([t]) => t.startsWith('LINKEDIN')).length; return { ...v, titre: v.titre.includes('TikTok') ? v.titre : v.titre.replace('· Instagram', '· TikTok, Instagram'), textes: T.toSpliced(n, 0, ['TIKTOK · texte de la vidéo', 'tiktok.txt']) } }
  if (!article) { if (m) ecrire([avecTiktok(m.envois[0]), ...m.envois.slice(1)]); return }
  writeFileSync(join(d, 'tiktok-carrousel.txt'), tt.c + '\n')
  // Dix vues au plus : au-delà, on retire la page 2, qui pose le contexte (jamais un point d'une liste numérotée).
  const vues = q.pdf.scenes.length > MAX ? q.pdf.scenes.toSpliced(1, q.pdf.scenes.length - MAX) : q.pdf.scenes
  const s = JSON.parse(JSON.stringify(vues).replace(/Guide en \d+ pages/g, 'Guide complet').replace(/ce document/g, 'ce carrousel')), noms = s.map((_, i) => `tt-${String(i + 1).padStart(2, '0')}.jpg`)
  if (quoi !== 'textes') { const mien = !b; b ??= await navigateur(); for (const x of readdirSync(d)) if (/^tt-\d+\.jpg$/.test(x)) unlinkSync(join(d, x)); await images(b, { nom: slug, format: 'video', theme: q.pdf.theme, tr: q.pdf.tr, scenes: s, nu: true }, noms.map((x) => join(d, x)), 76); if (mien) await b.close() }
  if (!m) return
  const [v, ...autres] = m.envois.filter((e) => !e.titre.startsWith('TIKTOK'))
  ecrire([avecTiktok(v), { titre: `TIKTOK · carrousel de ${noms.length} photos`, type: 'album', fichiers: noms, textes: [['TIKTOK · titre du carrousel', null, tt.t], ['TIKTOK · texte du carrousel', 'tiktok-carrousel.txt']] }, ...autres])
}
if (process.argv[1] === import.meta.filename) await tiktok(...process.argv.slice(2))

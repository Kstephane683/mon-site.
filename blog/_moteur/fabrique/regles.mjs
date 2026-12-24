// Les règles d'un contenu réseaux : lecture du fichier et liste des fautes. Partagé par fabriquer.mjs et controler.mjs.
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
const MIN_PAGES = 10
export const THEMES = ['or', 'nuit', 'papier', 'alerte', 'foret', 'wax', 'brut', 'console', 'ciel']
/** Apostrophes courbes partout. */
export const propre = (x) => typeof x === 'string' ? x.replace(/(\p{L})'/gu, '$1’') : Array.isArray(x) ? x.map(propre) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, propre(v)])) : x
/** Un contenu : promos/ si le nom commence par une date, sinon contenus/ (.json écrit par l'agent, ou .mjs). */
export async function lire(slug) {
  const base = join(import.meta.dirname, /^\d{4}-/.test(slug) ? 'promos' : 'contenus', slug)
  if (existsSync(`${base}.json`)) return propre(JSON.parse(readFileSync(`${base}.json`, 'utf8')))
  return propre((await import(pathToFileURL(`${base}.mjs`).href)).default)
}
/** Les formes de scène et ce que chacune exige. */
const FORMES = { mots: ['t'], nombre: ['v'], part: ['v', 't'], barres: ['i', 't'], liste: ['i', 't'], duel: ['g', 'd'], etapes: ['i'], courbe: ['p', 'x'], jours: ['q', 'i'], tampon: ['h'], dialogue: ['i'], feu: ['c'], ticket: ['i', 'r'], partage: ['v', 'q', 'l'], telephone: ['e'], portrait: ['t'], fin: ['t', 'a'], app: [] }
export function fautesScenes(scenes, ou) {
  return scenes.flatMap((s, i) => !FORMES[s.f] ? [`${ou}, scène ${i + 1} : forme inconnue « ${s.f} »`]
    : [...FORMES[s.f].filter((k) => s[k] === undefined).map((k) => `${ou}, scène ${i + 1} (${s.f}) : « ${k} » manque`), ...(s.th && !THEMES.includes(s.th) ? [`${ou}, scène ${i + 1} : univers inconnu « ${s.th} »`] : [])])
}
const INTERDITS = [[/[—–]/, 'tiret long'], [/\p{Extended_Pictographic}/u, 'emoji'], [/wa\.me/i, 'lien wa.me'], [/\b(ventes? garanties?|résultats? garantis?|clients? garantis?|100 ?% s[uû]r|sans risque|résultats? assurés?)\b/i, 'promesse'], [/chariow/i, 'prestataire nommé'], [/\*\*/, 'gras Markdown']]
/** Les règles que chaque contenu doit respecter ; renvoie la liste des fautes. */
export function fautes(q, article = true) {
  const f = [], tout = JSON.stringify(q)
  for (const [r, n] of INTERDITS) if (r.test(tout)) f.push(`${n} : ${tout.match(r)[0]}`)
  if (q.video) { if (q.video.scenes.length < 5) f.push('vidéo : moins de 5 scènes'); if (/https?:|\.pro\b|\.com\b/.test(JSON.stringify(q.video))) f.push('vidéo : adresse affichée (Snapchat la limite)') }
  if (article) { if (!q.pdf || q.pdf.scenes.length < MIN_PAGES) f.push(`PDF : ${q.pdf?.scenes.length ?? 0} pages, minimum ${MIN_PAGES}`); for (const k of ['ig', 'fb', 'li', 'snap', 'wa', 'gg']) if (!q[k]) f.push(`texte manquant : ${k}`) }
  if ((q.ig?.length ?? 0) > 2200) f.push('Instagram : plus de 2 200 caractères'); if ((q.li?.length ?? 0) > 3000) f.push('LinkedIn : plus de 3 000 caractères')
  for (const [p, ou] of [[q.video?.scenes, 'vidéo'], [q.pdf?.scenes, 'PDF'], [q.image && [q.image], 'image'], [q.google && [q.google], 'fiche Google']]) if (p) f.push(...fautesScenes(p, ou))
  for (const p of [q.video, q.pdf, q.image].filter(Boolean)) if (!THEMES.includes(p.theme)) f.push(`univers inconnu : ${p.theme}`)
  return f
}

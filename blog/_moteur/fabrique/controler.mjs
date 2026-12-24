// Contrôle un contenu avant de le livrer. node controler.mjs <slug> ; n'ouvre aucun navigateur, aucune dépendance.
import { fautes, lire } from './regles.mjs'
import { TEXTES, fautesTiktok } from './tiktok-textes.mjs'
const CLE_LONGUEUR = { snap: 90, gg: 1500 }
const MOTS = /\b(leçons?|quiz|élèves?|étudiants?|écoles?|hub)\b/i
const slug = process.argv[2]
if (!slug) { console.error('Usage : node controler.mjs <slug>'); process.exit(2) }
const q = await lire(slug), f = fautes(q), mot = JSON.stringify(q).match(MOTS)
if (mot) f.push(`mot interdit : ${mot[0]}`)
for (const [k, n] of Object.entries(CLE_LONGUEUR)) if ((q[k]?.length ?? 0) > n) f.push(`${k} : plus de ${n} caractères`)
if (!['afro', 'marche', 'tension', 'leger', 'nuit'].includes(q.son)) f.push(`son inconnu : ${q.son}`)
if (q.video.scenes.at(-1).f !== 'fin') f.push('vidéo : la dernière scène doit être « fin »')
f.push(...fautesTiktok(q.tt ?? TEXTES[slug]).map((x) => `TikTok : ${x}`))
console.log(f.length ? f.map((x) => `- ${x}`).join('\n') : 'Bon.')
process.exit(f.length ? 1 : 0)

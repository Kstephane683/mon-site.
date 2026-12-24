// Pose la voix de K. Stéphane sur une vidéo : une phrase par scène (01.wav, 02.wav…), la musique passe derrière.
import { spawnSync } from 'node:child_process'
import { existsSync, statSync } from 'node:fs'
import { join } from 'node:path'
const HZ = 24000, ENTETE = 44, AVANT = .22, APRES = .38, FOND = .2
const fichier = (d, i) => join(d, `${String(i + 1).padStart(2, '0')}.wav`)
const duree = (f) => (statSync(f).size - ENTETE) / 2 / HZ
/** Chaque scène dure au moins le temps de sa phrase. */
export const caler = (scenes, d, info) => scenes.map((s, i) => { const f = fichier(d, i), naturelle = info.scenes[i][1] - info.scenes[i][0]; return existsSync(f) ? { ...s, dur: Math.max(duree(f) + AVANT + APRES, Math.min(naturelle, duree(f) + 1.4)) } : s })
/** Mélange la musique baissée et les phrases placées au début de chaque scène. */
export function melanger(musique, d, info, sortie) {
  const P = info.scenes.map(([a], i) => [fichier(d, i), Math.round((a + AVANT) * 1000)]).filter(([f]) => existsSync(f))
  const filtre = [`[0:a]volume=${FOND}[m]`, ...P.map(([, ms], i) => `[${i + 1}:a]aresample=44100,adelay=${ms}|${ms},volume=1.6[v${i}]`), `[m]${P.map((_, i) => `[v${i}]`).join('')}amix=inputs=${P.length + 1}:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=9[s]`].join(';')
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', musique, ...P.flatMap(([f]) => ['-i', f]), '-filter_complex', filtre, '-map', '[s]', '-ar', '44100', '-ac', '2', sortie], { encoding: 'utf8' })
  if (r.status) throw new Error(`voix : ${r.stderr}`)
}

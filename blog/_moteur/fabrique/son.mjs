// Musique et bruitages entièrement calculés ici (aucun droit à payer). creerSon({duree, coupes, style, graine}, fichier)
import { writeFileSync } from 'node:fs'
const F = 44100, P = 2 * Math.PI, hz = (m) => 440 * 2 ** ((m - 69) / 12)
export const STYLES = ['afro', 'marche', 'tension', 'leger', 'nuit']
const ACC = { afro: [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 67]], marche: [[52, 59, 64, 67], [48, 55, 60, 64], [55, 59, 62, 66], [50, 57, 62, 66]], tension: [[50, 57, 62, 65], [50, 57, 62, 65], [46, 53, 58, 65], [45, 52, 57, 61]], leger: [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]], nuit: [[53, 60, 64, 67], [52, 59, 62, 67], [50, 57, 60, 65], [55, 58, 62, 65]] }
const TEMPO = { afro: 112, marche: 118, tension: 92, leger: 124, nuit: 84 }
export function creerSon({ duree: D, coupes = [], style = 'afro', graine = 1 }, sortie) {
  const N = Math.round(F * D), L = new Float32Array(N), R = new Float32Array(N), DL = new Float32Array(N), DR = new Float32Array(N), B = 60 / TEMPO[style], M = 4 * B
  let g = 7 + graine * 101; const bruit = () => ((g = (g * 1103515245 + 12345) & 0x7fffffff) / 0x3fffffff) - 1
  const note = (t, d, f, pan = 0, envoi = 0) => { const a = Math.max(0, Math.round(t * F)), n = Math.round(d * F), gl = Math.cos((pan + 1) * Math.PI / 4), gr = Math.sin((pan + 1) * Math.PI / 4); for (let i = 0; i < n && a + i < N; i++) { const v = f(i / F); L[a + i] += v * gl; R[a + i] += v * gr; if (envoi) { DL[a + i] += v * gl * envoi; DR[a + i] += v * gr * envoi } } }
  const lame = (t, m, v = .18, pan = 0) => { const f = hz(m); note(t, 1.3, (x) => v * Math.min(1, x / .002) * (Math.sin(P * f * x) * Math.exp(-4.4 * x) + .3 * Math.sin(P * f * 2.98 * x) * Math.exp(-13 * x) + .12 * Math.sin(P * f * 5.4 * x) * Math.exp(-28 * x)), pan, .4) }
  const corde = (t, m, v = .15, pan = 0) => { const f = hz(m); note(t, .5, (x) => { let s = 0; for (let h = 1; h < 7; h++) s += Math.sin(P * f * h * x) / h * Math.exp(-h * 3.2 * x); return v * s * Math.min(1, x / .003) * Math.exp(-5 * x) }, pan, .3) }
  const nappe = (t, d, ms, v) => ms.forEach((m, k) => [-.05, .05].forEach((ec, q) => { const f = hz(m + ec); note(t, d + .4, (x) => { const e = Math.min(1, x / .3) * Math.min(1, Math.max(0, (d + .4 - x) / .4)); let s = 0; for (let h = 1; h < 5; h++) s += Math.sin(P * f * h * x + k) / (h * h); return v * e * s }, q ? .7 : -.7, .12) }))
  const basse = (t, d, m, v = .26) => { const f = hz(m); note(t, d, (x) => v * Math.min(1, x / .008) * Math.min(1, Math.max(0, (d - x) / .04)) * Math.exp(-1.3 * x) * (Math.sin(P * f * x) + .3 * Math.sin(P * f * 2 * x) + .1 * Math.sin(P * f * 3 * x))) }
  const tambour = (t, m, v = .34) => { const f = hz(m); note(t, .42, (x) => v * Math.tanh(2.4 * Math.sin(P * (f * x + f * .06 * (1 - Math.exp(-30 * x))))) * Math.exp(-7 * x) * Math.min(1, x / .002)) }
  const caisse = (t, v = .5) => note(t, .32, (x) => v * Math.sin(P * (48 * x + 5.5 * (1 - Math.exp(-24 * x)))) * Math.exp(-10 * x))
  const shaker = (t, v, pan) => { let z = 0; note(t, .07, (x) => { const b = bruit(), h = b - z; z = b; return v * h * Math.min(1, x / .01) * Math.exp(-55 * x) }, pan) }
  const clap = (t, v = .13) => { let z = 0; note(t, .2, (x) => { const b = bruit(); z += .35 * (b - z); return v * (b - z) * (Math.exp(-28 * x) + (x < .03 ? .7 * Math.exp(-160 * (x % .011)) : 0)) }, 0, .22) }
  const souffle = (t, v = .08) => { let z = 0; note(t - .3, .6, (x) => { const e = Math.sin(Math.PI * Math.min(1, x / .6)) ** 2, k = .03 + .4 * e; z += k * (bruit() - z); return v * z * e * 3 }, 0, .15) }
  const choc = (t, v = .5) => { note(t, .7, (x) => v * Math.sin(P * (38 * x + 7 * (1 - Math.exp(-18 * x)))) * Math.exp(-5.5 * x)); clap(t, v * .2) }
  const A = ACC[style], ton = [0, 2, -2, 3, -3][graine % 5], a = (c, i) => A[c][i % 4] + ton
  const MEL = [[0, 2, 3, 1, 2], [3, 1, 2, 0, 3], [2, 3, 1, 2, 0], [1, 0, 3, 2, 3]][graine % 4]
  nappe(0, .5, [a(0, 0)], .03)
  for (let k = 0; k * M < D - .3; k++) {
    const t = k * M, c = k % 4, plein = k > 0 && t + M < D - 1.2, sou = a(c, 0) - 12 - (a(c, 0) > 56 ? 12 : 0) + (a(c, 0) - 12 < 38 ? 12 : 0)
    nappe(t, M, A[c].map((x) => x + ton), style === 'nuit' || style === 'tension' ? .05 : .032)
    if (style === 'afro') { [0, .75, 1.5, 2.5, 3].forEach((b, i) => lame(t + b * B, a(c, MEL[i]) + 12, i ? .11 : .17, [-.4, .3, -.1, .4, 0][i])); [[.5, 0], [1.25, 0], [1.75, 7], [2.75, 0], [3.5, -2]].forEach(([b, d]) => plein && tambour(t + b * B, sou + d, .27)); for (const b of [0, 1, 2, 3]) caisse(t + b * B, plein ? .4 : .25); if (plein) [1.5, 3.25].forEach((b) => clap(t + b * B, .1)); for (let s = 0; s < 16; s++) shaker(t + s * B / 4, s % 4 === 2 ? .13 : .05, s % 2 ? .4 : -.3) }
    if (style === 'marche') { for (const b of [0, 1, 2, 3]) { caisse(t + b * B, .48); if (plein) shaker(t + (b + .5) * B, .18, .2) } if (plein) [1, 3].forEach((b) => clap(t + b * B, .16)); [0, .5, .75, 1.5, 2, 2.5, 2.75, 3.5].forEach((b, i) => { basse(t + b * B, .3 * B, sou, .24); if (i % 2) corde(t + b * B, a(c, MEL[i % 5]) + 12, .1, i % 4 === 1 ? -.4 : .4) }) }
    if (style === 'tension') { for (let s = 0; s < 8; s++) basse(t + s * B / 2, .4 * B, sou, s % 4 ? .14 : .26); caisse(t, .55); if (plein) { caisse(t + 2.5 * B, .4); clap(t + 2 * B, .16) } for (let s = 0; s < 16; s++) shaker(t + s * B / 4, s % 2 ? .035 : .09, .3); [0, 1.5, 3].forEach((b, i) => corde(t + b * B, a(c, MEL[i]) + 12, .13, [-.3, .3, 0][i])) }
    if (style === 'leger') { [0, .5, 1, 1.5, 2, 2.5, 3, 3.5].forEach((b, i) => lame(t + b * B, a(c, i * (graine % 2 ? 1 : 3)) + (i % 3 ? 0 : 12), i % 2 ? .08 : .13, i % 2 ? .4 : -.4)); caisse(t, .38); if (plein) { caisse(t + 2 * B, .38); [1, 3].forEach((b) => clap(t + b * B, .1)) } [0, 1.5, 2.5].forEach((b) => basse(t + b * B, .9 * B, sou, .2)); for (let s = 0; s < 8; s++) shaker(t + s * B / 2, .07, .3) }
    if (style === 'nuit') { [0, 1.5, 2.25, 3].forEach((b, i) => lame(t + b * B + .012 * i, a(c, MEL[i]) + 12, .13, [-.3, .35, 0, -.2][i])); caisse(t, .5); if (plein) { caisse(t + 1.75 * B, .32); caisse(t + 2.5 * B, .42); [1, 3].forEach((b) => clap(t + b * B + .012, .13)) } basse(t, 1.6 * B, sou, .27); basse(t + 2.5 * B, 1.2 * B, sou, .2); for (let s = 0; s < 8; s++) shaker(t + s * B / 2 + (s % 2 ? .03 : 0), .08, -.3) }
  }
  coupes.forEach((t, i) => { if (t > .1) { souffle(t, .1); if (i % 3 === 0) choc(t + .05, .3) } else choc(.05, .55) })
  const e = Math.round(B * .75 * F); for (let i = e; i < N; i++) { DL[i] += .33 * DR[i - e]; DR[i] += .33 * DL[i - e] }
  let mx = 0; for (let i = 0; i < N; i++) { const s = i / F, f = Math.min(1, s / .01, (D - s) / .7); L[i] = Math.tanh(1.15 * (L[i] + .45 * DL[i])) * f; R[i] = Math.tanh(1.15 * (R[i] + .45 * DR[i])) * f; mx = Math.max(mx, Math.abs(L[i]), Math.abs(R[i])) }
  const w = Buffer.alloc(44 + N * 4); w.write('RIFF', 0); w.writeUInt32LE(36 + N * 4, 4); w.write('WAVEfmt ', 8); w.writeUInt32LE(16, 16); w.writeUInt16LE(1, 20); w.writeUInt16LE(2, 22); w.writeUInt32LE(F, 24); w.writeUInt32LE(F * 4, 28); w.writeUInt16LE(4, 32); w.writeUInt16LE(16, 34); w.write('data', 36); w.writeUInt32LE(N * 4, 40)
  for (let i = 0; i < N; i++) { w.writeInt16LE(Math.round(L[i] / mx * 25000), 44 + i * 4); w.writeInt16LE(Math.round(R[i] / mx * 25000), 46 + i * 4) }
  writeFileSync(sortie, w)
}
if (process.argv[1] === import.meta.filename) STYLES.forEach((s, i) => creerSon({ duree: 12, coupes: [0, 3, 6, 9], style: s, graine: i }, `${process.argv[2]}/${s}.wav`))

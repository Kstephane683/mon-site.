// Rend un contenu. node rendu.mjs <contenu.json> <dossier> <vues|images|video> [secondes…]
import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
const { chromium } = await import(process.env.PLAYWRIGHT ? pathToFileURL(process.env.PLAYWRIGHT).href : 'playwright')
const TAILLES = { video: [1080, 1920], page: [1080, 1350], image: [1080, 1350], google: [1200, 900], carre: [1080, 1080] }
export async function navigateur() { return chromium.launch({ args: ['--allow-file-access-from-files'] }) }
export async function page(b, q) {
  const [width, height] = TAILLES[q.format], p = await b.newPage({ viewport: { width, height } })
  p.on('pageerror', (e) => { console.error('ERREUR', e.message); process.exitCode = 1 })
  p.on('requestfailed', (r) => { console.error('FICHIER ABSENT', r.url().split('/').pop()); process.exitCode = 1 })
  await p.goto(pathToFileURL(import.meta.dirname + '/fabrique.html').href)
  const info = await p.evaluate((q) => preparer(q), q)
  if (info.trop.length) console.error('DEBORDE', q.nom ?? '', q.format, info.trop.join(' ; '))
  return { p, info }
}
export async function images(b, q, noms, qualite = 88) {
  const { p } = await page(b, q)
  for (const [i, f] of noms.entries()) { await p.evaluate((i) => fixe(i), i); await p.screenshot({ path: f, type: 'jpeg', quality: qualite }) }
  await p.close()
}
export async function video(b, q, sortie, { images: ips = 30, son = null, crf = 23 } = {}) {
  const { p, info } = await page(b, q), n = Math.round(info.duree * ips), c = await p.context().newCDPSession(p)
  const f = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(ips), '-c:v', 'mjpeg', '-i', '-', ...(son ? ['-i', son] : []), '-map', '0:v', ...(son ? ['-map', '1:a', '-c:a', 'aac', '-b:a', '160k'] : []), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', String(crf), '-pix_fmt', 'yuv420p', '-t', String(info.duree), '-movflags', '+faststart', sortie], { stdio: ['pipe', 'inherit', 'inherit'] })
  for (let i = 0; i < n; i++) {
    await p.evaluate((t) => rendre(t), i / ips)
    const im = Buffer.from((await c.send('Page.captureScreenshot', { format: 'jpeg', quality: 92, optimizeForSpeed: true })).data, 'base64')
    if (!f.stdin.write(im)) await new Promise((o) => f.stdin.once('drain', o))
  }
  f.stdin.end(); await new Promise((o) => f.on('close', o)); await p.close(); return info
}
if (process.argv[1] === import.meta.filename) {
  const [, , j, d, quoi, ...x] = process.argv, q = JSON.parse(readFileSync(j, 'utf8')); if (!existsSync(d)) mkdirSync(d, { recursive: true })
  const b = await navigateur()
  if (quoi === 'vues') { const { p, info } = await page(b, { format: 'video', ...q }); console.log(info.duree.toFixed(1), 's'); const T = x.length ? x.map(Number) : info.scenes.map(([, z]) => z - .05); for (const [i, t] of T.entries()) { await p.evaluate((t) => rendre(t), t); await p.screenshot({ path: `${d}/v${String(i + 1).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 80 }) } }
  else if (quoi === 'images') await images(b, { format: 'page', ...q }, q.scenes.map((_, i) => `${d}/p${String(i + 1).padStart(2, '0')}.jpg`))
  else await video(b, { format: 'video', ...q }, `${d}/video.mp4`)
  await b.close()
}

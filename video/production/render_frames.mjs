/**
 * Deterministic HTML/SVG animation renderer for PyroGate videos.
 * Renders a self-contained HTML scene that exposes `window.renderAt(timeSec, durationSec)`
 * frame-by-frame at exact FPS via Microsoft Edge (Playwright) and pipes PNGs to FFmpeg.
 *
 * Usage:
 *   node render_frames.mjs --html <path> --out <mp4_path> --duration <sec> [--width 1920] [--height 1080] [--fps 30]
 *   node render_frames.mjs --html <path> --still <png_path> --time <sec> [--width 1280] [--height 720]
 */
import { createRequire } from 'node:module'
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const require = createRequire(import.meta.url)
const playwrightPath = path.resolve(import.meta.dirname, '../../frontend/node_modules/playwright/index.js')
const { chromium } = require(playwrightPath)

function parseArgs(argv) {
  const args = {}
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i]
    if (k.startsWith('--')) {
      args[k.slice(2)] = argv[i + 1]
      i++
    }
  }
  return args
}

const args = parseArgs(process.argv)
const [rawHtmlPath, rawQuery] = args.html.split('?')
const htmlPath = path.resolve(rawHtmlPath)
const pageUrl = new URL(pathToFileURL(htmlPath).href)
if (rawQuery) pageUrl.search = rawQuery
if (args.query) pageUrl.search = args.query
const width = Number(args.width || 1920)
const height = Number(args.height || 1080)
const fps = Number(args.fps || 30)

const browser = await chromium.launch({
  channel: 'msedge',
  headless: true,
  args: ['--disable-gpu-vsync', '--run-all-compositor-stages-before-draw'],
})

try {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 1,
    reducedMotion: 'no-preference',
  })
  const page = await context.newPage()
  await page.goto(pageUrl.href, { waitUntil: 'load' })
  await page.evaluate(() => document.fonts.ready)

  if (args.still) {
    const t = Number(args.time || 0)
    await page.evaluate((sec) => {
      if (typeof window.renderAt === 'function') window.renderAt(sec)
    }, t)
    await page.waitForTimeout(60)
    fs.mkdirSync(path.dirname(path.resolve(args.still)), { recursive: true })
    await page.screenshot({ path: path.resolve(args.still), type: 'png' })
    console.log(`Rendered still: ${args.still} (${width}x${height} @ t=${t}s)`)
  } else {
    const outPath = path.resolve(args.out)
    const duration = Number(args.duration)
    const totalFrames = Math.max(1, Math.round(duration * fps))
    fs.mkdirSync(path.dirname(outPath), { recursive: true })

    const ff = spawn(
      'ffmpeg',
      [
        '-y',
        '-f', 'image2pipe',
        '-vcodec', 'png',
        '-r', String(fps),
        '-i', '-',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-crf', '16',
        '-preset', 'medium',
        '-movflags', '+faststart',
        outPath,
      ],
      { stdio: ['pipe', 'ignore', 'pipe'] },
    )

    let stderr = ''
    ff.stderr.on('data', (d) => { stderr += d.toString() })

    const ffDone = new Promise((resolve, reject) => {
      ff.on('close', (code) => {
        if (code === 0) resolve()
        else reject(new Error(`ffmpeg exited ${code}: ${stderr.slice(-800)}`))
      })
    })

    for (let f = 0; f < totalFrames; f++) {
      const t = f / fps
      await page.evaluate(({ sec, dur, frame, total }) => {
        if (typeof window.renderAt === 'function') window.renderAt(sec, dur, frame, total)
      }, { sec: t, dur: duration, frame: f, total: totalFrames })
      const buf = await page.screenshot({ type: 'png' })
      if (!ff.stdin.write(buf)) {
        await new Promise((r) => ff.stdin.once('drain', r))
      }
    }
    ff.stdin.end()
    await ffDone
    console.log(`Rendered video: ${outPath} (${width}x${height}, ${fps}fps, ${totalFrames} frames, ${duration.toFixed(2)}s)`)
  }
} finally {
  await browser.close()
}

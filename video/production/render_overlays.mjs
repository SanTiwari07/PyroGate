/**
 * Render clean documentary overlays (Wokwi minimal hardware legend sidebars and Reel backdrop frames)
 * without decorative dashboard pills, chapter badges, or boxy banners.
 */
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const require = createRequire(import.meta.url)
const playwrightPath = path.resolve(import.meta.dirname, '../../frontend/node_modules/playwright/index.js')
const { chromium } = require(playwrightPath)

const ROOT = path.resolve(import.meta.dirname, '../..')
const OUT_DIR = path.join(ROOT, 'video/production/cache/overlays')
const THEME_URI = pathToFileURL(path.join(ROOT, 'video/production/lib/theme.css')).href
fs.mkdirSync(OUT_DIR, { recursive: true })

function wokwiLegendHtml({ title, subtitle, activeFocus, rows }) {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${THEME_URI}">
  <style>
    html,body{margin:0;padding:0;width:955px;height:1080px;background:#191e1b;color:#f7f5ef;overflow:hidden;}
    .panel {
      width: 955px;
      height: 1080px;
      padding: 68px 64px 56px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      border-right: 1px solid #2e372f;
      box-sizing: border-box;
    }
    h1 {
      font-size: 46px;
      font-weight: 800;
      letter-spacing: -0.03em;
      line-height: 1.08;
      margin: 0 0 16px;
      color: #f7f5ef;
    }
    .sub {
      font-size: 21px;
      line-height: 1.48;
      color: #c9cec7;
      margin: 0 0 40px;
      max-width: 780px;
    }
    .focus-note {
      font-size: 20px;
      line-height: 1.45;
      color: #f7f5ef;
      padding: 20px 0;
      border-top: 1px solid #2e372f;
      border-bottom: 1px solid #2e372f;
      margin-bottom: 32px;
    }
    .focus-note strong {
      color: ${activeFocus.accent};
      display: block;
      font-size: 16px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      margin-bottom: 8px;
    }
    .legend-list {
      display: flex;
      flex-direction: column;
    }
    .row {
      padding: 18px 0;
      border-bottom: 1px solid #252d26;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 24px;
      opacity: 0.62;
    }
    .row.active {
      opacity: 1;
    }
    .row-name {
      font-size: 20px;
      font-weight: 700;
      color: #f7f5ef;
    }
    .row-desc {
      font-size: 15px;
      color: #b7beb6;
      margin-top: 4px;
    }
    .pin {
      font-family: 'JetBrains Mono', Consolas, monospace;
      font-size: 14px;
      font-weight: 600;
      color: ${activeFocus.accent};
      white-space: nowrap;
    }
    .footer {
      font-size: 15px;
      color: #8f988f;
      letter-spacing: 0.01em;
    }
  </style></head><body>
    <div class="panel">
      <div>
        <h1>${title}</h1>
        <p class="sub">${subtitle}</p>
        <div class="focus-note">
          <strong>${activeFocus.heading}</strong>
          ${activeFocus.text}
        </div>
        <div class="legend-list">
          ${rows.map(r => `
            <div class="row ${r.active ? 'active' : ''}">
              <div>
                <div class="row-name">${r.name}</div>
                <div class="row-desc">${r.desc}</div>
              </div>
              <div class="pin">${r.pin}</div>
            </div>
          `).join('')}
        </div>
      </div>
      <div class="footer mono">wokwi.com/projects/481904698586963969</div>
    </div>
  </body></html>`
}

function reelFrameHeaderHtml({ title, subtitle, dark }) {
  const bg = dark ? '#191e1b' : '#f7f5ef'
  const fg = dark ? '#f7f5ef' : '#1b211e'
  const sub = dark ? '#b8bfb7' : '#5b645c'
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${THEME_URI}">
  <style>
    html,body{margin:0;padding:0;width:1080px;height:1920px;background:${bg};color:${fg};overflow:hidden;}
    .top {
      position: fixed;
      top: 124px;
      left: 60px;
      right: 160px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .title {
      font-size: 40px;
      font-weight: 800;
      letter-spacing: -0.03em;
      line-height: 1.08;
      margin: 0;
    }
    .sub {
      font-size: 21px;
      font-weight: 500;
      color: ${sub};
      margin: 0;
    }
    .caption-backdrop {
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      height: 580px;
      background: ${dark
        ? 'linear-gradient(to top, rgba(25,30,27,0.98) 65%, rgba(25,30,27,0))'
        : 'linear-gradient(to top, rgba(25,30,27,0.92) 60%, rgba(25,30,27,0))'};
    }
  </style></head><body>
    <div class="top">
      <h1 class="title">${title}</h1>
      ${subtitle ? `<p class="sub">${subtitle}</p>` : ''}
    </div>
    <div class="caption-backdrop"></div>
  </body></html>`
}

const FONT_URI = pathToFileURL(path.join(ROOT, 'video/assets/branding/fonts/Inter-Bold.ttf')).href
const THEME_CSS = fs.readFileSync(path.join(ROOT, 'video/production/lib/theme.css'), 'utf8')
  .replace('../../assets/branding/fonts/Inter-Bold.ttf', FONT_URI)

async function renderHtml(page, html, outPng) {
  const tmpHtml = path.join(OUT_DIR, '_tmp_render.html')
  fs.writeFileSync(tmpHtml, html.replace(`<link rel="stylesheet" href="${THEME_URI}">`, `<style>${THEME_CSS}</style>`), 'utf8')
  await page.goto(pathToFileURL(tmpHtml).href, { waitUntil: 'load' })
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({ path: outPng, type: 'png' })
}

const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const ctxLegend = await browser.newContext({ viewport: { width: 955, height: 1080 } })
  const pLegend = await ctxLegend.newPage()

  await renderHtml(pLegend, wokwiLegendHtml({
    title: 'ESP32 Firmware in Wokwi',
    subtitle: 'Compiled C++ firmware running live with ultrasonic object gating and deterministic JSON serial receipts.',
    activeFocus: {
      heading: 'Ultrasonic Gate · 10.1 cm Detected',
      accent: '#9ed999',
      text: 'Echo distance below 15 cm confirms object presence. Serial Q, R, and H drive 0°, 180°, and 90° safely.',
    },
    rows: [
      { name: 'SSD1306 OLED Display', desc: 'Live route state, flap angle, and echo distance', pin: 'I2C 21 / 22', active: true },
      { name: 'HC-SR04 Ultrasonic Sensor', desc: 'Confirms object presence below 15 cm for 180° routing', pin: 'GPIO 4 / 5', active: true },
      { name: 'SG90 Diverter Servo', desc: '0° Quarantine · 90° Hold · 180° Recycle', pin: 'GPIO 18 PWM', active: true },
      { name: 'Status LEDs & Alarm', desc: 'Visual and audible state indicators', pin: 'GPIO 25–27 · 14', active: false },
      { name: 'Hardware Emergency Stop', desc: 'Interrupt latch and serial X explicit reset', pin: 'GPIO 33 · 115200', active: false },
    ],
  }), path.join(OUT_DIR, 'wokwi_legend_14.png'))

  await renderHtml(pLegend, wokwiLegendHtml({
    title: 'Latching Emergency Stop',
    subtitle: 'Pressing the physical stop immediately returns the chute to 90° safe hold and rejects incoming motion commands.',
    activeFocus: {
      heading: 'Manual Reset Required',
      accent: '#ff8b7f',
      text: 'Releasing the button leaves the safety latch engaged until an explicit serial "X" reset clears the lock.',
    },
    rows: [
      { name: 'Hardware Stop Pushbutton', desc: 'Interrupt triggers EMERGENCY_STOP and blocks motion', pin: 'GPIO 33 ISR', active: true },
      { name: 'Explicit Reset Command', desc: 'Serial "X" or UI Reset Latch required after release', pin: 'Serial "X"', active: true },
      { name: 'SSD1306 OLED & Alarm', desc: 'Displays locked 90° hold with red warning light', pin: 'I2C · GPIO 25 / 14', active: true },
      { name: 'SG90 Diverter Servo', desc: 'Held fail-closed at center position', pin: 'GPIO 18 PWM', active: false },
      { name: 'Serial Event Stream', desc: 'Emits matched ESTOP_TRIGGERED and ESTOP_RESET records', pin: '115200 Baud', active: false },
    ],
  }), path.join(OUT_DIR, 'wokwi_legend_15.png'))
  await ctxLegend.close()

  const ctxReel = await browser.newContext({ viewport: { width: 1080, height: 1920 } })
  const pReel = await ctxReel.newPage()
  const reelCards = [
    {
      name: 'reel_bg_landing.png',
      title: 'PyroGate Intake Console',
      subtitle: 'Spot hazards before waste enters compaction',
      dark: true,
    },
    {
      name: 'reel_bg_detect.png',
      title: '95.6% Li-Ion Detection',
      subtitle: 'Deterministic safety rules quarantine at 0°',
      dark: true,
    },
    {
      name: 'reel_bg_blur.png',
      title: 'Blurry Frames Fail Closed',
      subtitle: 'Image quality check holds gate at 90°',
      dark: false,
    },
    {
      name: 'reel_bg_vlab_estop.png',
      title: 'Virtual Hardware Lab',
      subtitle: '0° quarantine and latching emergency stop',
      dark: true,
    },
    {
      name: 'reel_bg_fixture.png',
      title: '180° Diagnostic Fixture',
      subtitle: 'Preset clean PET bottle test scenario',
      dark: false,
    },
    {
      name: 'reel_bg_wokwi.png',
      title: 'Simulated ESP32 Firmware',
      subtitle: 'Ultrasonic gating and live serial telemetry',
      dark: true,
    },
  ]
  for (const rc of reelCards) {
    await renderHtml(pReel, reelFrameHeaderHtml(rc), path.join(OUT_DIR, rc.name))
  }
  await ctxReel.close()

  fs.rmSync(path.join(OUT_DIR, '_tmp_render.html'), { force: true })
  console.log('ALL_OVERLAYS_RENDERED')
} finally {
  await browser.close()
}

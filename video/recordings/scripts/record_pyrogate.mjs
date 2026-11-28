import { chromium } from '../../../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';

const BASE_URL = 'http://127.0.0.1:5283';
const ROOT = path.resolve('.');
const OUT_APP = path.join(ROOT, 'video/recordings/application');
const OUT_LAB = path.join(ROOT, 'video/recordings/virtual-lab');
const TMP_VIDEO = path.join(ROOT, 'video/recordings/scripts/tmp_raw');

const IMG_BATTERY = path.join(ROOT, '.tools/datasets/seven-class-train-mix/val2017/0000001.jpg');
const IMG_UNCERTAIN = path.join(ROOT, '.tools/datasets/seven-class-train-mix/val2017/0000113.jpg');
const IMG_BLUR = path.join(ROOT, '.tools/seven-class-demo-blur.png');

fs.mkdirSync(OUT_APP, { recursive: true });
fs.mkdirSync(OUT_LAB, { recursive: true });
fs.mkdirSync(TMP_VIDEO, { recursive: true });

const CURSOR_SCRIPT = `
(() => {
  if (window.__pgCursorInit) return;
  window.__pgCursorInit = true;
  const setup = () => {
    if (!document.body || document.getElementById('pg-demo-cursor')) return;
    const style = document.createElement('style');
    style.textContent = \`
      #pg-demo-cursor {
        position: fixed;
        top: 0;
        left: 0;
        width: 22px;
        height: 22px;
        margin-left: -11px;
        margin-top: -11px;
        border-radius: 50%;
        border: 2px solid rgba(255, 107, 53, 0.95);
        background: rgba(255, 107, 53, 0.18);
        box-shadow: 0 0 0 2px rgba(17, 24, 39, 0.25);
        pointer-events: none;
        z-index: 2147483647;
        opacity: 0;
        transform: translate3d(-100px, -100px, 0) scale(1);
        transition: transform 90ms ease-out, opacity 120ms ease-out;
      }
      #pg-demo-cursor.clicking {
        transform: translate3d(var(--cx, -100px), var(--cy, -100px), 0) scale(0.76);
        background: rgba(255, 107, 53, 0.42);
      }
    \`;
    document.head.appendChild(style);
    const dot = document.createElement('div');
    dot.id = 'pg-demo-cursor';
    document.body.appendChild(dot);
    window.addEventListener('mousemove', (e) => {
      dot.style.opacity = '1';
      dot.style.setProperty('--cx', e.clientX + 'px');
      dot.style.setProperty('--cy', e.clientY + 'px');
      dot.style.transform = \`translate3d(\${e.clientX}px, \${e.clientY}px, 0) scale(1)\`;
    }, { passive: true });
    window.addEventListener('mousedown', (e) => {
      dot.style.setProperty('--cx', e.clientX + 'px');
      dot.style.setProperty('--cy', e.clientY + 'px');
      dot.classList.add('clicking');
    }, { passive: true });
    window.addEventListener('mouseup', (e) => {
      dot.classList.remove('clicking');
      dot.style.transform = \`translate3d(\${e.clientX}px, \${e.clientY}px, 0) scale(1)\`;
    }, { passive: true });
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setup, { once: true });
  } else {
    setup();
  }
})();
`;

async function smoothMoveAndClick(page, locator, { pauseBefore = 350, pauseAfter = 250, steps = 20 } = {}) {
  await locator.scrollIntoViewIfNeeded();
  await page.waitForTimeout(200);
  const box = await locator.boundingBox();
  if (!box) throw new Error('Element has no boundingBox for smoothMoveAndClick');
  const x = box.x + box.width / 2;
  const y = box.y + box.height / 2;
  await page.mouse.move(x, y, { steps });
  if (pauseBefore > 0) await page.waitForTimeout(pauseBefore);
  await page.mouse.down();
  await page.waitForTimeout(80);
  await page.mouse.up();
  if (pauseAfter > 0) await page.waitForTimeout(pauseAfter);
}

async function smoothHover(page, locator, { steps = 22, pause = 1200 } = {}) {
  await locator.scrollIntoViewIfNeeded();
  await page.waitForTimeout(150);
  const box = await locator.boundingBox();
  if (!box) return;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps });
  await page.waitForTimeout(pause);
}

async function smoothScrollToY(page, targetY, durationMs = 900) {
  await page.evaluate(async ({ y, ms }) => {
    const startY = window.scrollY;
    const diff = y - startY;
    const start = performance.now();
    await new Promise((resolve) => {
      function step(now) {
        const t = Math.min(1, (now - start) / ms);
        const ease = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
        window.scrollTo(0, startY + diff * ease);
        if (t < 1) requestAnimationFrame(step);
        else resolve();
      }
      requestAnimationFrame(step);
    });
  }, { y: targetY, ms: durationMs });
}

async function smoothScrollToLocator(page, locator, offset = -100, durationMs = 900) {
  const targetY = await locator.evaluate((el, off) => {
    const rect = el.getBoundingClientRect();
    return Math.max(0, window.scrollY + rect.top + off);
  }, offset);
  await smoothScrollToY(page, targetY, durationMs);
}

async function closeVirtualSessionIfAny(page) {
  const boot = await page.evaluate(() => sessionStorage.getItem('pyrogate-virtual-boot'));
  if (boot) {
    await page.request.delete(`${BASE_URL}/api/v1/virtual/session/${boot}`).catch(() => null);
  }
}

async function openContext(browser, { width, height, scaleFactor = 1 }) {
  const dir = fs.mkdtempSync(path.join(TMP_VIDEO, 'clip-'));
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: scaleFactor,
    recordVideo: {
      dir,
      size: { width: width * scaleFactor, height: height * scaleFactor },
    },
  });
  await context.addInitScript(CURSOR_SCRIPT);
  const page = await context.newPage();
  return { context, page, dir };
}

async function saveClip(context, page, destPath, tmpDir) {
  const video = page.video();
  await closeVirtualSessionIfAny(page);
  await context.close();
  const srcPath = await video.path();
  fs.mkdirSync(path.dirname(destPath), { recursive: true });
  if (fs.existsSync(destPath)) fs.unlinkSync(destPath);
  fs.copyFileSync(srcPath, destPath);
  fs.rmSync(tmpDir, { recursive: true, force: true });
}

const manifest = { clips: [] };

// Landscape browser (1920x1080)
const browserLandscape = await chromium.launch({ channel: 'msedge', headless: true });

try {
  // =========================================================================
  // CLIP 1: app_01_landing.webm
  // =========================================================================
  {
    console.log('Recording app_01_landing.webm...');
    const { context, page, dir } = await openContext(browserLandscape, { width: 1920, height: 1080 });
    await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2200);

    await smoothMoveAndClick(page, page.getByRole('button', { name: /Quarantine/i }), { pauseBefore: 450, pauseAfter: 2000 });
    await smoothMoveAndClick(page, page.getByRole('button', { name: /Recycle/i }), { pauseBefore: 450, pauseAfter: 2000 });
    await smoothMoveAndClick(page, page.getByRole('button', { name: /Hold/i }), { pauseBefore: 450, pauseAfter: 1400 });

    await smoothScrollToLocator(page, page.locator('#how-it-works'), -60, 1100);
    await page.waitForTimeout(2800);

    const bottomCta = page.locator('.story-end').getByRole('link', { name: 'Get Started' });
    await smoothScrollToLocator(page, bottomCta, -320, 800);
    await smoothMoveAndClick(page, bottomCta, { pauseBefore: 500, pauseAfter: 2400 });

    const dest = path.join(OUT_APP, 'app_01_landing.webm');
    await saveClip(context, page, dest, dir);
    manifest.clips.push({ name: 'app_01_landing.webm', path: dest, resolution: '1920x1080' });
  }

  // =========================================================================
  // CLIP 2: app_02_live_battery_upload.webm
  // =========================================================================
  {
    console.log('Recording app_02_live_battery_upload.webm...');
    const { context, page, dir } = await openContext(browserLandscape, { width: 1920, height: 1080 });
    await page.goto(`${BASE_URL}/get-started`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1400);

    await smoothMoveAndClick(page, page.getByRole('link', { name: /^Upload an image/ }), { pauseBefore: 400, pauseAfter: 1500 });
    await page.getByRole('status').waitFor();
    await page.getByLabel('Image file').setInputFiles(IMG_BATTERY);
    await page.getByAltText('Selected inspection image').waitFor();
    await page.waitForTimeout(2000);

    const inspectPromise = page.waitForResponse((res) => res.url().endsWith('/api/v1/inspect'));
    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Inspect image' }), { pauseBefore: 400, pauseAfter: 300 });
    const inspectResp = await inspectPromise;
    const batteryEvent = await inspectResp.json();
    await page.getByRole('heading', { name: 'Inspection analysis' }).waitFor();
    await page.locator('.detection-overlay rect').first().waitFor();
    await page.waitForTimeout(3500);

    await smoothMoveAndClick(page, page.getByRole('link', { name: 'See safety decision' }), { pauseBefore: 450, pauseAfter: 3000 });
    await smoothMoveAndClick(page, page.getByRole('link', { name: 'View sorting process' }), { pauseBefore: 450, pauseAfter: 1200 });

    const modeSelect = page.getByLabel('Hardware mode');
    await smoothHover(page, modeSelect, { pause: 400 });
    await modeSelect.selectOption('virtual');
    await page.waitForTimeout(1000);

    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Run sorting process' }), { pauseBefore: 400, pauseAfter: 250 });
    const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' });
    await lab.getByTestId('virtual-servo').waitFor();
    await smoothScrollToLocator(page, lab, -30, 600);
    // Capture 0° Quarantine + red LED + buzzer + OLED DIVERT QUARANTINE
    await page.waitForTimeout(2000);

    // Expand Virtual serial log so viewers can inspect log entries
    const serialSummary = lab.locator('details.virtual-log summary');
    await smoothMoveAndClick(page, serialSummary, { pauseBefore: 350, pauseAfter: 2800 });

    const reportLink = page.getByRole('link', { name: 'View inspection report' });
    await smoothMoveAndClick(page, reportLink, { pauseBefore: 400, pauseAfter: 2000 });

    // Expand Command details and Ledger SHA-256
    const cmdDetailsSummary = page.locator('.hardware-evidence details summary, .panel details summary').filter({ hasText: 'Command details' }).first();
    await smoothMoveAndClick(page, cmdDetailsSummary, { pauseBefore: 350, pauseAfter: 1200 });
    const ledgerSummary = page.locator('details.record-id summary');
    await smoothMoveAndClick(page, ledgerSummary, { pauseBefore: 350, pauseAfter: 3200 });

    const dest = path.join(OUT_APP, 'app_02_live_battery_upload.webm');
    await saveClip(context, page, dest, dir);
    manifest.clips.push({
      name: 'app_02_live_battery_upload.webm',
      path: dest,
      resolution: '1920x1080',
      event_id: batteryEvent.event_id,
      model_version: batteryEvent.model_version,
      inference_ms: batteryEvent.inference_ms,
      detections: batteryEvent.detections,
      decision: batteryEvent.decision,
      reason: batteryEvent.reason,
      servo_deg: batteryEvent.servo_deg,
      sha256_hash: batteryEvent.sha256_hash,
    });
  }

  // =========================================================================
  // CLIP 3: app_03_uncertain_and_blur.webm
  // =========================================================================
  {
    console.log('Recording app_03_uncertain_and_blur.webm...');
    const { context, page, dir } = await openContext(browserLandscape, { width: 1920, height: 1080 });
    await page.goto(`${BASE_URL}/inspect/upload`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1200);

    await page.getByLabel('Image file').setInputFiles(IMG_UNCERTAIN);
    await page.getByAltText('Selected inspection image').waitFor();
    await page.waitForTimeout(1800);

    const p1 = page.waitForResponse((res) => res.url().endsWith('/api/v1/inspect'));
    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Inspect image' }), { pauseBefore: 350, pauseAfter: 300 });
    const uncertainEvent = await (await p1).json();
    await page.getByRole('heading', { name: 'Inspection analysis' }).waitFor();
    await page.waitForTimeout(3500);

    await smoothMoveAndClick(page, page.getByRole('link', { name: 'See safety decision' }), { pauseBefore: 400, pauseAfter: 3200 });

    // Navigate to /inspect/upload for blur test
    await smoothMoveAndClick(page, page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Inspect' }), { pauseBefore: 350, pauseAfter: 1000 });
    await smoothMoveAndClick(page, page.getByRole('link', { name: /^Upload an image/ }), { pauseBefore: 350, pauseAfter: 1200 });

    await page.getByLabel('Image file').setInputFiles(IMG_BLUR);
    await page.getByAltText('Selected inspection image').waitFor();
    await page.waitForTimeout(1800);

    const p2 = page.waitForResponse((res) => res.url().endsWith('/api/v1/inspect'));
    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Inspect image' }), { pauseBefore: 350, pauseAfter: 300 });
    const blurEvent = await (await p2).json();
    await page.getByRole('heading', { name: 'Inspection analysis' }).waitFor();
    await page.waitForTimeout(2600);

    await smoothMoveAndClick(page, page.getByRole('link', { name: 'See safety decision' }), { pauseBefore: 400, pauseAfter: 3200 });

    const dest = path.join(OUT_APP, 'app_03_uncertain_and_blur.webm');
    await saveClip(context, page, dest, dir);
    manifest.clips.push({
      name: 'app_03_uncertain_and_blur.webm',
      path: dest,
      resolution: '1920x1080',
      uncertain_event: {
        event_id: uncertainEvent.event_id,
        inference_ms: uncertainEvent.inference_ms,
        detections: uncertainEvent.detections,
        decision: uncertainEvent.decision,
        reason: uncertainEvent.reason,
        servo_deg: uncertainEvent.servo_deg,
      },
      blur_event: {
        event_id: blurEvent.event_id,
        inference_ms: blurEvent.inference_ms,
        detections: blurEvent.detections,
        decision: blurEvent.decision,
        reason: blurEvent.reason,
        servo_deg: blurEvent.servo_deg,
      },
    });
  }

  // =========================================================================
  // CLIP 4: app_04_diagnostic_recycle_and_lab.webm
  // =========================================================================
  {
    console.log('Recording app_04_diagnostic_recycle_and_lab.webm...');
    const { context, page, dir } = await openContext(browserLandscape, { width: 1920, height: 1080 });
    await page.goto(`${BASE_URL}/get-started`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1200);

    await smoothMoveAndClick(page, page.getByRole('link', { name: /^Run a test scenario/ }), { pauseBefore: 350, pauseAfter: 1200 });
    await smoothMoveAndClick(page, page.locator('label.scenario').filter({ hasText: 'Clean PET bottle' }), { pauseBefore: 350, pauseAfter: 1000 });
    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Run test scenario' }), { pauseBefore: 350, pauseAfter: 2400 });

    await smoothMoveAndClick(page, page.getByRole('link', { name: 'See safety decision' }), { pauseBefore: 400, pauseAfter: 2600 });
    await smoothMoveAndClick(page, page.getByRole('link', { name: 'View sorting process' }), { pauseBefore: 400, pauseAfter: 1000 });

    const modeSelect = page.getByLabel('Hardware mode');
    await modeSelect.selectOption('virtual');
    await page.waitForTimeout(800);

    await smoothMoveAndClick(page, page.getByRole('button', { name: 'Run sorting process' }), { pauseBefore: 350, pauseAfter: 200 });
    const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' });
    await lab.getByTestId('virtual-servo').waitFor();
    await smoothScrollToLocator(page, lab, -30, 500);
    // Hold for ~1.8s while ALLOW_RECYCLE (180°, green LED) is active
    await page.waitForTimeout(1900);

    // Expand Controller details and controls + Virtual serial log
    const detailsSummary = lab.locator('details').filter({ hasText: 'Controller details and controls' }).locator('summary');
    await smoothMoveAndClick(page, detailsSummary, { pauseBefore: 300, pauseAfter: 600 });
    const serialSummary = lab.locator('details.virtual-log summary');
    await smoothMoveAndClick(page, serialSummary, { pauseBefore: 300, pauseAfter: 600 });
    await smoothScrollToLocator(page, lab, -20, 600);

    // Demonstrate ultrasonic distance slider < 15 cm (e.g. set 10 cm)
    const slider = lab.getByRole('slider');
    await smoothHover(page, slider, { pause: 400 });
    await slider.fill('10');
    await page.waitForTimeout(500);
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Set distance' }), { pauseBefore: 350, pauseAfter: 1500 });

    // Demonstrate E-stop latch -> release -> reset
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Press E-stop' }), { pauseBefore: 400, pauseAfter: 2200 });
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Release E-stop' }), { pauseBefore: 400, pauseAfter: 1200 });
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Reset latch' }), { pauseBefore: 400, pauseAfter: 1500 });

    // Disconnect virtual link and wait > 2.5s for WATCHDOG_TIMEOUT -> COMM_FAULT_SAFE
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Disconnect virtual link' }), { pauseBefore: 400, pauseAfter: 3500 });

    // Reconnect virtual link
    await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Reconnect virtual link' }), { pauseBefore: 400, pauseAfter: 2200 });

    const dest = path.join(OUT_LAB, 'app_04_diagnostic_recycle_and_lab.webm');
    await saveClip(context, page, dest, dir);
    manifest.clips.push({ name: 'app_04_diagnostic_recycle_and_lab.webm', path: dest, resolution: '1920x1080' });
  }

  // =========================================================================
  // CLIP 5: app_05_history_and_technology.webm
  // =========================================================================
  {
    console.log('Recording app_05_history_and_technology.webm...');
    const { context, page, dir } = await openContext(browserLandscape, { width: 1920, height: 1080 });
    await page.goto(`${BASE_URL}/history`, { waitUntil: 'networkidle' });
    await page.getByRole('table').waitFor();
    await page.waitForTimeout(2600);

    await smoothHover(page, page.getByRole('link', { name: 'Export CSV' }), { pause: 1600 });

    // Open the battery upload saved record (0000001.jpg -> Lithium-ion cell)
    const batteryRowLink = page.locator('tbody tr').filter({ hasText: 'Lithium-ion cell' }).first().getByRole('link');
    await smoothMoveAndClick(page, batteryRowLink, { pauseBefore: 400, pauseAfter: 2500 });

    await smoothMoveAndClick(page, page.locator('details').filter({ hasText: 'Command details' }).locator('summary').first(), { pauseBefore: 350, pauseAfter: 1500 });
    await smoothMoveAndClick(page, page.locator('details.record-id summary'), { pauseBefore: 350, pauseAfter: 2000 });

    // Visit /technology -> /technology/models -> /technology/hardware -> /technology/architecture
    await smoothMoveAndClick(page, page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Technology' }), { pauseBefore: 400, pauseAfter: 2400 });

    await smoothMoveAndClick(page, page.getByRole('link', { name: /Model performance/ }), { pauseBefore: 400, pauseAfter: 2800 });

    await smoothMoveAndClick(page, page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Technology' }), { pauseBefore: 300, pauseAfter: 800 });
    await smoothMoveAndClick(page, page.getByRole('link', { name: /Hardware lab/ }), { pauseBefore: 400, pauseAfter: 2500 });

    await smoothMoveAndClick(page, page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Technology' }), { pauseBefore: 300, pauseAfter: 800 });
    await smoothMoveAndClick(page, page.getByRole('link', { name: /System architecture/ }), { pauseBefore: 400, pauseAfter: 2800 });

    const dest = path.join(OUT_APP, 'app_05_history_and_technology.webm');
    await saveClip(context, page, dest, dir);
    manifest.clips.push({ name: 'app_05_history_and_technology.webm', path: dest, resolution: '1920x1080' });
  }
} finally {
  await browserLandscape.close();
}

// ===========================================================================
// CLIP 6: reel_app_battery.webm (1080x1920 vertical via 540x960 @ 2x)
// ===========================================================================
const browserVertical = await chromium.launch({
  channel: 'msedge',
  headless: true,
  args: ['--force-device-scale-factor=2'],
});

try {
  console.log('Recording reel_app_battery.webm...');
  const { context, page, dir } = await openContext(browserVertical, { width: 540, height: 960, scaleFactor: 2 });
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1800);

  await smoothMoveAndClick(page, page.getByRole('button', { name: /Quarantine/i }), { pauseBefore: 350, pauseAfter: 1200 });
  await smoothMoveAndClick(page, page.getByRole('button', { name: /Recycle/i }), { pauseBefore: 350, pauseAfter: 1200 });
  await smoothMoveAndClick(page, page.locator('.hero').getByRole('link', { name: 'Get Started' }), { pauseBefore: 350, pauseAfter: 1200 });

  await smoothMoveAndClick(page, page.getByRole('link', { name: /^Upload an image/ }), { pauseBefore: 350, pauseAfter: 1200 });
  await page.getByLabel('Image file').setInputFiles(IMG_BATTERY);
  await page.getByAltText('Selected inspection image').waitFor();
  await page.waitForTimeout(1400);

  const pReel = page.waitForResponse((res) => res.url().endsWith('/api/v1/inspect'));
  await smoothMoveAndClick(page, page.getByRole('button', { name: 'Inspect image' }), { pauseBefore: 350, pauseAfter: 300 });
  const reelEvent = await (await pReel).json();
  await page.getByRole('heading', { name: 'Inspection analysis' }).waitFor();
  await page.locator('.detection-overlay rect').first().waitFor();
  await smoothScrollToLocator(page, page.locator('.analysis-grid'), -40, 600);
  await page.waitForTimeout(3000);

  await smoothMoveAndClick(page, page.getByRole('link', { name: 'See safety decision' }), { pauseBefore: 350, pauseAfter: 2500 });
  await smoothMoveAndClick(page, page.getByRole('link', { name: 'View sorting process' }), { pauseBefore: 350, pauseAfter: 900 });

  await page.getByLabel('Hardware mode').selectOption('virtual');
  await page.waitForTimeout(700);
  await smoothMoveAndClick(page, page.getByRole('button', { name: 'Run sorting process' }), { pauseBefore: 350, pauseAfter: 200 });
  const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' });
  await lab.getByTestId('virtual-servo').waitFor();
  await smoothScrollToLocator(page, lab, -15, 500);
  await page.waitForTimeout(2200);

  await smoothMoveAndClick(page, lab.getByRole('button', { name: 'Press E-stop' }), { pauseBefore: 350, pauseAfter: 2400 });

  const dest = path.join(OUT_APP, 'reel_app_battery.webm');
  await saveClip(context, page, dest, dir);
  manifest.clips.push({
    name: 'reel_app_battery.webm',
    path: dest,
    resolution: '1080x1920',
    event_id: reelEvent.event_id,
    inference_ms: reelEvent.inference_ms,
    detections: reelEvent.detections,
    decision: reelEvent.decision,
    servo_deg: reelEvent.servo_deg,
  });
} finally {
  await browserVertical.close();
  fs.rmSync(TMP_VIDEO, { recursive: true, force: true });
}

fs.writeFileSync(path.join(ROOT, 'video/recordings/app_recordings_manifest.json'), JSON.stringify(manifest, null, 2));
console.log('ALL_APP_RECORDINGS_DONE');
console.log(JSON.stringify(manifest, null, 2));

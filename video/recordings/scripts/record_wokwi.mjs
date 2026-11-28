import { chromium } from '../../../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';

const OUT_DIR = path.resolve('video/recordings/wokwi');
const TMP_DIR = path.resolve('video/recordings/scripts/tmp_wokwi');
fs.mkdirSync(OUT_DIR, { recursive: true });
fs.mkdirSync(TMP_DIR, { recursive: true });

const browser = await chromium.launch({ channel: 'msedge', headless: true });
const context = await browser.newContext({
  viewport: { width: 1920, height: 1080 },
  recordVideo: { dir: TMP_DIR, size: { width: 1920, height: 1080 } },
});
const page = await context.newPage();

const logs = [];
page.on('console', (msg) => {
  if (msg.type() === 'error' || msg.text().toLowerCase().includes('wokwi') || msg.text().toLowerCase().includes('compile')) {
    logs.push(`[console.${msg.type()}] ${msg.text()}`);
  }
});

let status = 'UNKNOWN';
let details = {};

try {
  await page.goto('https://wokwi.com/projects/481904698586963969', { waitUntil: 'networkidle', timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(2500);

  const startBtn = page.locator('button[aria-label="Start the simulation"]');
  await startBtn.waitFor({ state: 'visible', timeout: 20000 });
  const box = await startBtn.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 18 });
  await page.waitForTimeout(300);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);

  // Wait up to 90s for simulation to actually transition to running state
  // (in Wokwi, while compiling/running, either Stop button becomes visible or serial text appears)
  const startedAt = Date.now();
  let running = false;
  while (Date.now() - startedAt < 90000) {
    const state = await page.evaluate(() => {
      const stopBtn = document.querySelector('button[aria-label="Stop the simulation"], button[aria-label*="Stop"]');
      const startStill = document.querySelector('button[aria-label="Start the simulation"]');
      const visibleStop = stopBtn && stopBtn.offsetParent !== null;
      const visibleStart = startStill && startStill.offsetParent !== null;
      const serialArea = document.querySelector('[class*="serial-monitor"], [class*="SerialMonitor"], [class*="terminal"], [class*="xterm"]');
      const text = document.body.innerText;
      const hasBoot = /"event"\s*:\s*"BOOT"|READY|IDLE|PyroGate/i.test(text);
      const dialogs = Array.from(document.querySelectorAll('[role="dialog"], [role="alert"]')).map(d => d.innerText.trim()).filter(Boolean);
      return { visibleStop, visibleStart, hasBoot, serialFound: Boolean(serialArea), dialogs, bodyTail: text.slice(-400) };
    });
    details = state;
    if (state.dialogs.length > 0 && state.dialogs.some(d => /sign in|captcha|limit|error|failed/i.test(d))) {
      status = 'BLOCKED_DIALOG';
      break;
    }
    if (state.visibleStop && !state.visibleStart) {
      running = true;
      break;
    }
    await page.waitForTimeout(1500);
  }

  if (running) {
    status = 'RUNNING';
    // Wait for ESP32 boot & OLED/Serial output
    await page.waitForTimeout(8000);

    // Click HC-SR04 sensor to open its distance popup slider and set to 10 cm
    const sonar = page.locator('wokwi-hc-sr04').first();
    const sBox = await sonar.boundingBox();
    if (sBox) {
      await page.mouse.move(sBox.x + sBox.width / 2, sBox.y + sBox.height / 2, { steps: 16 });
      await page.mouse.click(sBox.x + sBox.width / 2, sBox.y + sBox.height / 2);
      await page.waitForTimeout(1200);
      const rangeInput = page.locator('input[type="range"]').first();
      if (await rangeInput.isVisible().catch(() => false)) {
        await rangeInput.fill('10');
        await page.waitForTimeout(1800);
      }
    }

    // Serial Monitor input at bottom right
    const serialInput = page.locator('input').filter({ visible: true }).last();
    if (await serialInput.isVisible().catch(() => false)) {
      const iBox = await serialInput.boundingBox();
      await page.mouse.move(iBox.x + 80, iBox.y + iBox.height / 2, { steps: 14 });
      await page.mouse.click(iBox.x + 80, iBox.y + iBox.height / 2);
      for (const cmd of ['Q', 'R', 'H']) {
        await serialInput.fill(cmd);
        await page.keyboard.press('Enter');
        await page.waitForTimeout(2200);
      }
    }

    // Press E-stop button
    const estop = page.locator('wokwi-pushbutton').first();
    const eBox = await estop.boundingBox();
    if (eBox) {
      await page.mouse.move(eBox.x + eBox.width / 2, eBox.y + eBox.height / 2, { steps: 16 });
      await page.mouse.down();
      await page.waitForTimeout(300);
      await page.mouse.up();
      await page.waitForTimeout(2200);
    }

    // Send X to reset E-stop latch
    if (await serialInput.isVisible().catch(() => false)) {
      await serialInput.click();
      await serialInput.fill('X');
      await page.keyboard.press('Enter');
      await page.waitForTimeout(2200);
    }
  } else if (status === 'UNKNOWN') {
    status = 'DID_NOT_START';
  }

  await page.screenshot({ path: path.join(OUT_DIR, 'wokwi_final_state.png') });
} finally {
  const video = page.video();
  await context.close();
  const vPath = await video.path();
  const dest = path.join(OUT_DIR, 'wokwi_standalone.webm');
  if (status === 'RUNNING') {
    fs.copyFileSync(vPath, dest);
  }
  await browser.close();
  fs.rmSync(TMP_DIR, { recursive: true, force: true });
}

console.log(JSON.stringify({ status, details, logs }, null, 2));

import { expect, test } from '@playwright/test'
import { scenario, start } from './journey'

test('presents the landing page and links to the standalone Wokwi circuit', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Spot batteries before compaction' })).toBeVisible()
  await expect(page.getByRole('banner').getByRole('link', { name: 'GitHub' })).toHaveCount(0)
  await expect(page.getByRole('contentinfo')).not.toContainText('Educational prototype')
  await expect(page.getByRole('button', { name: /Hold 90/ })).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: /Recycle 180/ }).click()
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '180')
  await page.getByRole('link', { name: 'How It Works' }).click()
  await expect(page.getByRole('heading', { name: 'Why batteries are a sorting risk' })).toBeInViewport()
  await page.getByRole('link', { name: 'Technology', exact: true }).click()
  await expect(page.getByRole('navigation', { name: 'Technology', exact: true })).toHaveCount(0)
  await page.getByRole('link', { name: /Hardware lab Explore/ }).click()
  await expect(page.getByRole('navigation', { name: 'Technology', exact: true })).toHaveCount(0)
  const launch = page.getByRole('link', { name: 'Open standalone Wokwi' })
  await expect(launch).toHaveAttribute('href', 'https://wokwi.com/projects/481904698586963969')
  await expect(launch).toHaveAttribute('target', '_blank')
})

test('routes named fixtures through FastAPI and retrieves every saved decision', async ({ page, request }) => {
  const runtimeErrors: string[] = []
  page.on('pageerror', error => runtimeErrors.push(error.message))
  for (const [name, angle, decision, reason] of [
    ['Clean PET bottle', '180', 'Recycle permitted', 'VERIFIED_CLEAN'],
    ['Lithium-ion cell', '0', 'Quarantine', 'HAZARD:li_ion_cell'],
    ['Ambiguous power bank', '0', 'Quarantine', 'UNCERTAIN_FAIL_SAFE'],
    ['Blurry frame', '90', 'Safe hold', 'BLUR_QUALITY_FAIL'],
  ]) {
    await scenario(page, new RegExp(name))
    await expect(page.getByText('Diagnostic fixture', { exact: true })).toBeVisible()
    await page.getByRole('link', { name: 'See safety decision' }).click()
    await expect(page.getByTestId('decision')).toContainText(decision)
    await expect(page.getByTestId('decision')).toContainText(angle + '°')
    const eventId = page.url().split('/').at(-2)
    const saved = await (await request.get('/api/v1/events/' + eventId)).json()
    expect(saved.inspection.reason).toBe(reason)
    expect(saved.executions).toEqual([])
  }
  expect(runtimeErrors).toEqual([])
})

test('handles a missing model, invalid payload, and narrow layouts', async ({ page, request }) => {
  const health = await (await request.get('/livez')).json()
  test.skip(health.onnx_ready, 'Use the fixture-only backend for the missing-model case.')
  await page.setViewportSize({ width: 375, height: 812 })
  await start(page, 'image')
  await expect(page.getByRole('status')).toContainText('restart with an authorized model')
  await expect(page.getByRole('link', { name: 'Run a diagnostic scenario' })).toBeVisible()
  const png = await page.evaluate(() => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 64
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = 'white'; ctx.fillRect(0, 0, 64, 64)
    ctx.fillStyle = 'black'; ctx.fillRect(20, 20, 24, 24)
    return canvas.toDataURL().split(',')[1]
  })
  const input = page.getByLabel('Image file')
  await input.setInputFiles({ name: 'sharp.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') })
  await expect(page.getByAltText('Selected inspection image')).toBeVisible()
  await page.getByRole('button', { name: 'Inspect image' }).click()
  await page.getByRole('link', { name: 'See safety decision' }).click()
  await expect(page.getByTestId('decision')).toContainText('The detector is unavailable')
  await page.getByRole('link', { name: 'Input' }).click()
  await input.setInputFiles({ name: 'invalid.png', mimeType: 'image/png', buffer: Buffer.from('invalid') })
  await page.getByRole('button', { name: 'Inspect image' }).click()
  await expect(page.getByRole('alert')).toContainText('Use a valid single')
  await input.setInputFiles({ name: 'sharp.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') })
  await expect(page.getByRole('alert')).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  expect((await request.post('/api/v1/scenarios', { data: { scenario: 'unknown' } })).status()).toBe(422)
})

test('blocks new actions during connection loss and restores input after recovery', async ({ page }) => {
  await start(page, 'scenario')
  const run = page.getByRole('button', { name: 'Run test scenario' })
  await expect(run).toBeEnabled()
  await page.route('**/livez', route => route.abort('connectionrefused'))
  await expect(page.getByText('Local backend disconnected.', { exact: false })).toBeVisible()
  await expect(run).toBeDisabled()
  await page.unroute('**/livez')
  await expect(run).toBeEnabled()
  await run.click()
  await expect(page.getByRole('heading', { name: 'Inspection analysis' })).toBeVisible()
})

test('shows pending state and rejects an inconsistent actuator response', async ({ page }) => {
  await start(page, 'scenario')
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/v1/scenarios', async route => {
    await gate
    await route.fulfill({ json: { event_id: 'test', decision: 'ALLOW_RECYCLE', servo_deg: 180, cmd: 'Q' } })
  })
  try {
    await page.getByRole('button', { name: 'Run test scenario' }).click()
    await expect(page.getByRole('button', { name: 'Running scenario…' })).toBeDisabled()
    await expect(page.getByTestId('virtual-chute')).toHaveCount(0)
  } finally { release() }
  await expect(page.getByRole('alert')).toContainText('invalid actuator response')
  await expect(page).toHaveURL(/\/inspect\/scenario$/)
})

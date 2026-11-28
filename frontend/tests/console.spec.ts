import { expect, test } from '@playwright/test'

test('links directly to the public Wokwi simulator', async ({ page }) => {
  await page.goto('/')
  const launch = page.getByRole('link', { name: 'Launch Interactive Wokwi Simulation' })
  await expect(launch).toHaveAttribute('href', 'https://wokwi.com/projects/481904698586963969')
  await expect(launch).toHaveAttribute('target', '_blank')
})

test('routes fixtures through FastAPI and updates the ledger', async ({ page }) => {
  const runtimeErrors: string[] = []
  page.on('pageerror', error => runtimeErrors.push(error.message))
  await page.goto('/')
  await expect(page.getByText('Backend online')).toBeVisible()
  await expect(page.getByText('Model unavailable')).toBeVisible()
  const run = page.getByRole('button', { name: 'Run test scenario' })
  const chute = page.getByTestId('chute')
  for (const [name, angle, decision] of [
    ['Clean PET bottle', '180', 'Recycle permitted'],
    ['Lithium-ion cell', '0', 'Quarantine'],
    ['Ambiguous power bank', '0', 'Quarantine'],
    ['Blurry frame', '90', 'Safe hold'],
  ]) {
    await page.getByRole('radio', { name: new RegExp(name) }).check()
    await run.click()
    await expect(chute).toHaveAttribute('data-angle', angle)
    await expect(page.getByTestId('decision').getByText(decision, { exact: true })).toBeVisible()
  }
  await expect(page.getByRole('row').nth(1)).toContainText('Frame sharpness')
  await expect(page.getByRole('row').nth(2)).toContainText('An uncertain detection')
  await expect(page.getByRole('row').nth(3)).toContainText('Battery hazard')
  expect(runtimeErrors).toEqual([])
})

test('handles upload, invalid payload, and narrow viewport', async ({ page, request }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Operator console' })).toBeVisible()
  await page.getByRole('button', { name: 'Upload image' }).click()
  const png = await page.evaluate(() => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 64
    const context = canvas.getContext('2d')!
    context.fillStyle = 'white'
    context.fillRect(0, 0, 64, 64)
    context.fillStyle = 'black'
    context.fillRect(20, 20, 24, 24)
    return canvas.toDataURL().split(',')[1]
  })
  const input = page.getByLabel('Image file')
  await input.setInputFiles({ name: 'sharp.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') })
  await expect(page.getByAltText('Selected inspection image')).toBeVisible()
  await page.getByRole('button', { name: 'Inspect image' }).click()
  await expect(page.getByTestId('decision')).toContainText('The detector is unavailable')
  await expect(page.getByRole('row').nth(1)).toContainText('Image upload')
  await input.setInputFiles({ name: 'invalid.png', mimeType: 'image/png', buffer: Buffer.from('invalid') })
  await page.getByRole('button', { name: 'Inspect image' }).click()
  await expect(page.getByRole('alert')).toContainText('Use a valid single')
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '90')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  expect((await request.post('/api/v1/scenarios', { data: { scenario: 'unknown' } })).status()).toBe(422)
})

test('a lost connection clears recycle and recovery holds until a new decision', async ({ page }) => {
  await page.goto('/')
  const run = page.getByRole('button', { name: 'Run test scenario' })
  await run.click()
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '180')
  await page.route('**/livez', route => route.abort('connectionrefused'))
  await expect(page.getByText('Backend disconnected.', { exact: false })).toBeVisible()
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '90')
  await expect(run).toBeDisabled()
  await page.unroute('**/livez')
  await expect(run).toBeEnabled()
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '90')
  await run.click()
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '180')
})

test('shows pending state and fails closed on inconsistent command', async ({ page }) => {
  await page.goto('/')
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/v1/scenarios', async route => {
    await gate
    await route.fulfill({ json: { event_id: 'test', decision: 'ALLOW_RECYCLE', servo_deg: 180, cmd: 'Q' } })
  })
  try {
    await page.getByRole('button', { name: 'Run test scenario' }).click()
    await expect(page.getByRole('button', { name: 'Inspecting…' })).toBeDisabled()
    await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '90')
  } finally {
    release()
  }
  await expect(page.getByRole('alert')).toContainText('invalid actuator response')
  await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', '90')
})

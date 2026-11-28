import { expect, test } from '@playwright/test'

test('keeps hardware mode locked while the virtual controller opens', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Virtual Hardware Lab', exact: true }).click()
  const connected = page.getByRole('button', { name: 'Connected Wokwi', exact: true })
  let release!: () => void
  const opening = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/v1/virtual/session', async route => {
    await opening
    await route.continue()
  })
  try {
    await page.getByRole('button', { name: 'Start Virtual Lab' }).click()
    await expect(connected).toBeDisabled()
  } finally {
    release()
  }
  await expect(page.getByText('Virtual link active')).toBeVisible()
  await connected.click()
  await expect(page.getByRole('region', { name: 'Connected Wokwi' })).toBeVisible()
})

test('runs the Virtual Hardware Lab with only loopback network access', async ({ page }, testInfo) => {
  const origin = new URL(testInfo.project.use.baseURL!).origin
  await page.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort())
  await page.goto('/')
  await page.getByRole('button', { name: 'Virtual Hardware Lab', exact: true }).click()
  const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' })
  await lab.getByRole('button', { name: 'Start Virtual Lab' }).click()
  await expect(lab.getByText('Virtual link active')).toBeVisible()
  const fixture = page.getByRole('button', { name: 'Run fixture in Virtual Lab' })
  const servo = lab.getByTestId('virtual-servo')
  try {
    await fixture.click()
    await expect(lab.getByTestId('virtual-ack')).toHaveText('NO OBJECT REJECTED')
    await expect(servo).toHaveText('90°')
    await lab.getByRole('slider').fill('10')
    await lab.getByRole('button', { name: 'Set distance' }).click()
    await expect(lab.getByText(/10 CM · OBJECT PRESENT/)).toBeVisible()
    await fixture.click()
    await expect(servo).toHaveText('180°')
    await expect(lab.getByTestId('virtual-ack')).toHaveText('ACCEPTED')

    await lab.getByRole('button', { name: 'Press E-stop' }).click()
    await expect(servo).toHaveText('90°')
    await expect(lab.getByText('Latched', { exact: true })).toBeVisible()
    await lab.getByRole('button', { name: 'Release E-stop' }).click()
    await expect(lab.getByText('Latched', { exact: true })).toBeVisible()
    await lab.getByRole('button', { name: 'Reset latch' }).click()
    await expect(lab.getByText('Clear', { exact: true })).toBeVisible()

    await page.getByRole('radio', { name: /Lithium-ion cell/ }).check()
    await fixture.click()
    await expect(servo).toHaveText('0°')
    await lab.getByRole('button', { name: 'Disconnect virtual link' }).click()
    await expect(lab.getByTestId('virtual-watchdog')).toHaveText('Timed out')
    await expect(servo).toHaveText('90°')
    await expect(lab.getByText(/WATCHDOG_TIMEOUT/)).toBeVisible()
    await lab.getByRole('button', { name: 'Reconnect virtual link' }).click()
    await expect(lab.getByTestId('virtual-watchdog')).toHaveText('Ready')
    await expect(servo).toHaveText('90°')
    await expect(page.getByRole('cell', { name: 'Test fixture · Virtual Lab' }).first()).toBeVisible()
    const downloaded = page.waitForEvent('download')
    await page.getByRole('link', { name: 'Export CSV' }).click()
    expect((await downloaded).suggestedFilename()).toBe('pyrogate_audit.csv')

    await page.setViewportSize({ width: 375, height: 850 })
    await expect(lab.getByRole('slider')).toBeVisible()
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  } finally {
    await page.getByRole('button', { name: 'Connected Wokwi', exact: true }).click()
  }
  await expect(page.getByRole('region', { name: 'Connected Wokwi' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Launch ESP32 Hardware Simulation' })).toBeVisible()
})

test('dispatches a seven-class ONNX upload through the local controller', async ({ page, request }) => {
  const image = process.env.PYROGATE_E2E_SEVEN_CLASS_IMAGE
  test.skip(!image, 'Provide a rights-cleared hazard image and a compatible seven-class ONNX export.')
  await page.goto('/')
  await page.getByRole('button', { name: 'Virtual Hardware Lab', exact: true }).click()
  const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' })
  await lab.getByRole('button', { name: 'Start Virtual Lab' }).click()
  try {
    await expect(lab.getByText('Virtual link active')).toBeVisible()
    await lab.getByRole('slider').fill('10')
    await lab.getByRole('button', { name: 'Set distance' }).click()
    await expect(lab.getByText(/10 CM · OBJECT PRESENT/)).toBeVisible()
    await page.getByRole('button', { name: 'Upload image', exact: true }).click()
    await expect(page.getByText('Experimental seven-class detector')).toBeVisible()
    await expect(page.getByText(/Focused MVP classes.*Metal can/i)).toBeVisible()
    await expect(page.getByText(/Experimental outputs.*Vape device.*Powerbank/i)).toBeVisible()
    await page.getByText('Evaluation and limitations', { exact: true }).click()
    await expect(page.getByText(/Vape recall was 15.79%/)).toBeVisible()
    await page.getByLabel('Image file').setInputFiles(image!)
    const submitted = page.waitForResponse(response => response.url().endsWith('/api/v1/inspect'))
    await page.getByRole('button', { name: 'Inspect and send to Virtual Lab' }).click()
    const response = await submitted
    expect(response.ok()).toBe(true)
    const event = await response.json()
    expect(event.model_mode).toBe('seven_class')
    expect(event.inference_ms).toEqual(expect.any(Number))
    expect(event.detections.length).toBeGreaterThan(0)
    expect(event.source_mode).toBe('LIVE_AI_UPLOAD')
    expect(event.hardware_mode).toBe('LOCAL_VIRTUAL_LAB')
    expect(event.controller_result).toBe('ACCEPTED')
    expect(event.cmd).toBe('Q')
    await expect(page.locator('.detection-overlay rect')).toHaveCount(event.detections.length)
    await expect(lab.getByTestId('virtual-servo')).toHaveText('0°')
    await expect(lab.getByTestId('virtual-ack')).toHaveText('ACCEPTED')
    const history = await (await request.get('/api/v1/events?limit=1')).json()
    expect(history.items[0].command_id).toBe(event.command_id)
  } finally {
    await page.getByRole('button', { name: 'Connected Wokwi', exact: true }).click()
  }
})

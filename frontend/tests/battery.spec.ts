import { expect, test } from '@playwright/test'
import { start } from './journey'

for (const { command, image, angle } of [
  { command: 'Q', image: process.env.PYROGATE_E2E_BATTERY_IMAGE, angle: '0' },
  { command: 'H', image: process.env.PYROGATE_E2E_HOLD_IMAGE, angle: '90' },
]) {
  test('reports experimental route ' + command + ' for a genuine battery-profile upload', async ({ page }) => {
    test.skip(!image, 'Start with the verified battery ONNX export and supply the matching local image.')
    await start(page, 'image')
    await page.getByLabel('Image file').setInputFiles(image!)
    const submitted = page.waitForResponse(response => response.url().endsWith('/api/v1/inspect'))
    await page.getByRole('button', { name: 'Inspect image' }).click()
    const response = await submitted
    expect(response.ok()).toBe(true)
    const result = await response.json()
    expect(result.model_mode).toBe('experimental_battery')
    expect(result.source_mode).toBe('LIVE_AI_UPLOAD')
    expect(result.inference_ms).toEqual(expect.any(Number))
    expect(result.cmd).toBe(command)
    await expect(page.getByText('Measured inference · ' + result.inference_ms + ' ms')).toBeVisible()
    await expect(page.locator('.detection-overlay rect')).toHaveCount(result.detections.length)
    if (command === 'Q') {
      expect(result.detections.length).toBeGreaterThan(0)
      await expect(page.getByRole('list', { name: 'Model detections' }).getByRole('listitem')).toHaveCount(result.detections.length)
    }
    await page.getByRole('link', { name: 'See safety decision' }).click()
    await expect(page.getByTestId('decision')).toContainText(angle + '°')
  })
}

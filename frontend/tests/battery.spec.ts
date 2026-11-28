import { expect, test } from '@playwright/test'

for (const { command, image, angle } of [
  { command: 'Q', image: process.env.PYROGATE_E2E_BATTERY_IMAGE, angle: '0' },
  { command: 'H', image: process.env.PYROGATE_E2E_HOLD_IMAGE, angle: '90' },
]) {
  test('mirrors experimental route ' + command + ' for a real upload', async ({ page }) => {
    test.skip(!image, 'Start with a verified ONNX export and provide a real local image.')
    await page.goto('/')
    await expect(page.getByText('Model ready')).toBeVisible()
    await page.getByRole('button', { name: 'Upload image' }).click()
    await expect(page.getByText('Experimental battery detector')).toBeVisible()
    await expect(page.getByText('Recycling is disabled for uploads.', { exact: false })).toBeVisible()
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
    await expect(page.getByTestId('chute')).toHaveAttribute('data-angle', angle)
    await expect(page.getByTestId('decision')).toContainText(result.inference_ms + ' ms')
    await expect(page.locator('.detection-overlay rect')).toHaveCount(result.detections.length)
    if (command === 'Q') {
      expect(result.detections.length).toBeGreaterThan(0)
      await expect(page.getByRole('list', { name: 'Model detections' }).getByRole('listitem')).toHaveCount(result.detections.length)
    }
  })
}

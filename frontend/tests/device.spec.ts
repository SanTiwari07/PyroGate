import { expect, test } from '@playwright/test'

test('renders device snapshots independently of fixture decisions and the digital twin', async ({ page }) => {
  const time = '2026-11-28T08:00:00.000Z'
  const device = 'wokwi-esp32-01'
  let connection = 'disconnected'
  let telemetry: object | null = null
  let issued: object | null = null
  let acknowledgement: object | null = null
  await page.route('**/api/v1/device/status', route => route.fulfill({ json: {
    device_id: device, connection, command: issued, acknowledgement, telemetry,
    last_heartbeat_at_utc: telemetry ? time : null, last_telemetry_at_utc: telemetry ? time : null,
  } }))
  await page.route('**/api/v1/device/command', async route => {
    expect(route.request().headers()['x-operator-token']).toBe('t'.repeat(32))
    expect(route.request().postDataJSON()).toEqual({ device_id: device, scenario: 'hazard' })
    issued = { seq: 17, safety_state: 'DIVERT_QUARANTINE', delivery: 'pending' }
    await route.fulfill({ json: {
      event_id: 'fixture-event', decision: 'DIVERT_QUARANTINE', safety_state: 'DIVERT_QUARANTINE',
      servo_deg: 0, cmd: 'Q', reason: 'HAZARD:li_ion_cell',
    } })
  })
  await page.goto('/technology/hardware')
  const panel = page.getByRole('region', { name: 'Connected Wokwi' })
  const send = panel.getByRole('button', { name: 'Send fixture to Wokwi' })
  await expect(panel.getByText('Disconnected', { exact: true })).toBeVisible()
  await expect(panel.getByTestId('reported-servo')).toHaveText('Unavailable')
  await expect(send).toBeDisabled()
  connection = 'connected'
  telemetry = { servo_deg: 90, distance_cm: 10, safety_state: 'IDLE', watchdog_ok: true, estop_active: false }
  await panel.getByLabel('Test fixture').selectOption('hazard')
  await panel.getByLabel('Operator token').fill('t'.repeat(32))
  await send.click()
  await expect(panel.getByText('Queued fixture · Quarantine')).toBeVisible()
  await expect(panel.getByTestId('reported-servo')).toHaveText('90°')
  await expect(panel.getByTestId('device-ack')).toHaveText('Unavailable')
  telemetry = { ...telemetry, servo_deg: 0, safety_state: 'DIVERT_QUARANTINE' }
  acknowledgement = { seq: 17, result: 'ACCEPTED', received_at_utc: time }
  await expect(panel.getByTestId('reported-servo')).toHaveText('0°')
  await expect(panel.getByTestId('device-ack')).toContainText('accepted')
  await expect(page.getByTestId('virtual-chute')).toHaveCount(0)
  connection = 'disconnected'
  await expect(panel.getByText('Last received values. The simulator is disconnected.')).toBeVisible()
  await expect(send).toBeDisabled()
})

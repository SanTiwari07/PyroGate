import type { Execution, Inspection } from './api'

export const decisions = {
  DIVERT_QUARANTINE: ['Quarantine', 'quarantine'],
  ALLOW_RECYCLE: ['Recycle permitted', 'recycle'],
  RESCAN_HOLD: ['Safe hold', 'hold'],
}
const reasons: Record<string, string> = {
  VERIFIED_CLEAN: 'The diagnostic recyclable met the confidence threshold.',
  UNCERTAIN_FAIL_SAFE: 'An uncertain detection requires quarantine.',
  BLUR_QUALITY_FAIL: 'The image is too blurry to decide safely. Rescan the object.',
  MODEL_NOT_READY: 'The detector is unavailable. The chute stays closed.',
  DETECTOR_FAILURE: 'The detector could not complete the analysis. The chute stays closed.',
  EXPERIMENTAL_HOLD: 'The experimental detector holds this image for review.',
  NO_OBJECT_DETECTED: 'No qualifying object was detected. The chute stays on hold.',
  SUBTHRESHOLD_RECYCLE: 'Confidence is below the recycling threshold.',
  THERMAL_ANOMALY: 'Thermal input reached the quarantine threshold.',
}
const names: Record<string, string> = { li_ion_cell: 'Lithium-ion cell', pet_bottle: 'PET bottle', powerbank: 'Power bank' }
export const label = (value?: string | null) => value ? names[value] ?? value.replaceAll('_', ' ') : 'Unavailable'
export const reason = (code: string) => code.startsWith('HAZARD:')
  ? 'A potential hazard takes priority over other detections. ' + label(code.split(':')[1]) + ' triggered quarantine.' : reasons[code] || code
export const percent = (conf?: number | null) => conf == null ? 'Unavailable' : (conf * 100).toFixed(1) + '%'
export const source = (event: Inspection) => event.source_mode === 'SAMPLE_PRESET' ? 'Diagnostic fixture' : 'Image upload'
export function hardwareName(mode: Execution['hardware_mode'] | undefined) {
  return mode === 'LOCAL_VIRTUAL_LAB' ? 'Virtual Hardware Lab' : mode === 'WOKWI_SIMULATION' ? 'Connected ESP32 Simulation' : 'No controller selected'
}

export function executionStatus(execution: Execution, now = Date.now()) {
  const receipt = execution.receipt
  if (receipt) {
    if (receipt.result !== 'ACCEPTED') return 'Rejected · ' + label(receipt.result).toLowerCase()
    return receipt.servo_deg === execution.target_servo_deg ? 'Acknowledged · target reported' : 'Acknowledged · target unconfirmed'
  }
  return execution.expires_at_utc && now >= Date.parse(execution.expires_at_utc)
    ? 'Lease expired · execution unconfirmed' : 'Command issued · awaiting acknowledgement'
}

export type Decision = 'DIVERT_QUARANTINE' | 'ALLOW_RECYCLE' | 'RESCAN_HOLD'

export interface ModelStatus {
  onnx_ready: boolean
  db_ready: boolean
  model_version?: string | null
  model_status_reason?: string | null
  model_mode?: string | null
  supported_classes?: string[]
  mvp_classes?: string[]
  deferred_classes?: string[]
}

export interface Inspection {
  event_id: string
  created_at_utc: string
  source_mode: 'SAMPLE_PRESET' | 'LIVE_AI_UPLOAD' | 'LIVE_AI_WEBCAM'
  decision: Decision
  safety_state: Decision
  servo_deg: 0 | 90 | 180
  cmd: 'Q' | 'H' | 'R'
  reason: string
  top_class: string | null
  top_conf: number | null
  scenario?: string | null
  model_version?: string | null
  model_mode?: string | null
  inference_ms?: number | null
  hardware_mode?: 'LOCAL_VIRTUAL_LAB' | 'WOKWI_SIMULATION'
  command_id?: string | null
  controller_result?: string | null
  sha256_hash?: string
  executions?: Execution[]
  detections?: { label: string; conf: number; bbox?: [number, number, number, number] }[]
}

export interface Receipt {
  command_id: string
  seq: number
  result: string
  servo_deg: number
  safety_state: string
  distance_cm: number | null
  estop_active: boolean
  watchdog_ok: boolean
  received_at_utc: string
}

export interface Execution {
  event_id: string
  hardware_mode: 'LOCAL_VIRTUAL_LAB' | 'WOKWI_SIMULATION'
  command_id: string
  command_seq: number
  controller_boot_id: string
  target_servo_deg: number
  created_at_utc: string
  expires_at_utc?: string
  receipt: Receipt | null
}

export interface InspectionDetail { inspection: Inspection; executions: Execution[] }

export interface Metrics {
  total_scanned: number
  recycled_count: number
  quarantined_count: number
  rescan_hold_count: number
  test_events: number
  upload_events: number
}

export class APIError extends Error {
  constructor(message: string, readonly connectionFailure = false, readonly status?: number) { super(message) }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, { ...init, cache: 'no-store', signal: AbortSignal.timeout(2500) })
  } catch {
    throw new APIError('Backend connection interrupted.', true)
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new APIError(body?.error?.message || 'Backend unavailable. Start or reconnect the local API.', response.status >= 500, response.status)
  }
  try {
    return await response.json()
  } catch {
    throw new APIError('The backend returned an unreadable response.', true)
  }
}

export function validateActuation(event: Inspection) {
  const mapping = { DIVERT_QUARANTINE: [0, 'Q'], RESCAN_HOLD: [90, 'H'], ALLOW_RECYCLE: [180, 'R'] }
  const expected = mapping[event?.decision]
  if (!Array.isArray(expected) || event.safety_state !== event.decision || !event.event_id ||
      (['experimental_battery', 'seven_class'].includes(event.model_mode ?? '') && event.decision === 'ALLOW_RECYCLE') ||
      event.servo_deg !== expected[0] || event.cmd !== expected[1] || typeof event.reason !== 'string') {
    throw new APIError('The API returned an invalid actuator response. The flap remains closed.')
  }
  return event
}

import { useCallback, useEffect, useRef, useState } from 'react'
import { APIError, request, validateActuation, type Inspection, type Metrics, type ModelStatus } from './api'

export const decisions = {
  DIVERT_QUARANTINE: ['Quarantine', 'quarantine'],
  ALLOW_RECYCLE: ['Recycle permitted', 'recycle'],
  RESCAN_HOLD: ['Safe hold', 'hold'],
}
const reasons: Record<string, string> = {
  VERIFIED_CLEAN: 'An allowed recyclable met the confidence threshold.',
  UNCERTAIN_FAIL_SAFE: 'An uncertain detection requires quarantine.',
  BLUR_QUALITY_FAIL: 'Frame sharpness is below the threshold. Rescan the object.',
  MODEL_NOT_READY: 'The detector is unavailable. The chute stays closed.',
  DETECTOR_FAILURE: 'Detector failure. The chute stays closed.',
  EXPERIMENTAL_HOLD: 'The experimental detector holds this image for review.',
  NO_OBJECT_DETECTED: 'No object was detected. The chute stays on hold.',
  SUBTHRESHOLD_RECYCLE: 'Confidence is below the recycling threshold.',
  THERMAL_ANOMALY: 'Thermal input reached the quarantine threshold.',
}
export const label = (value?: string | null) => value?.replaceAll('_', ' ') ?? '—'
export const reason = (code: string) => code.startsWith('HAZARD:')
  ? 'Battery hazard identified: ' + label(code.split(':')[1]) + '.' : reasons[code] || code
export const percent = (conf?: number | null) => conf == null ? '—' : (conf * 100).toFixed(1) + '%'
export const source = (event: Inspection) => {
  const input = event.source_mode === 'SAMPLE_PRESET' ? 'Test fixture' : 'Image upload'
  return event.hardware_mode === 'LOCAL_VIRTUAL_LAB' ? input + ' · Virtual Lab' :
    event.hardware_mode === 'WOKWI_SIMULATION' ? input + ' · Wokwi' : input
}

export function useInspection() {
  const [connection, setConnection] = useState<'checking' | 'online' | 'offline'>('checking')
  const [model, setModel] = useState<ModelStatus | null>(null)
  const [event, setEvent] = useState<Inspection | null>(null)
  const [events, setEvents] = useState<Inspection[]>([])
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [historyError, setHistoryError] = useState(false)
  const version = useRef(0)
  const snapshot = useRef(0)
  const inFlight = useRef(false)

  const refresh = useCallback(async () => {
    const current = ++snapshot.current
    try {
      const [recent, totals] = await Promise.all([
        request<{ items: Inspection[] }>('/api/v1/events?limit=10'), request<Metrics>('/api/v1/metrics'),
      ])
      if (current === snapshot.current) {
        setEvents(recent.items)
        setMetrics(totals)
        setHistoryError(false)
      }
    } catch {
      if (current === snapshot.current) setHistoryError(true)
    }
  }, [])

  useEffect(() => {
    let active = true
    let timer: ReturnType<typeof setTimeout>
    let wasOnline = false
    async function probe() {
      try {
        const health = await request<ModelStatus>('/livez')
        if (!health.db_ready) throw new Error('Ledger unavailable')
        if (active) {
          setModel(health)
          setConnection('online')
          if (!wasOnline) void refresh()
          wasOnline = true
        }
      } catch {
        if (active) {
          wasOnline = false
          ++version.current
          setEvent(null)
          setModel(null)
          setConnection('offline')
        }
      }
      if (active) timer = setTimeout(probe, 1000)
    }
    void probe()
    return () => { active = false; clearTimeout(timer) }
  }, [refresh])

  async function inspect(input: string | File, target?: { wokwiToken?: string; virtualBoot?: string }) {
    if (connection !== 'online' || inFlight.current) return
    inFlight.current = true
    const current = ++version.current
    setEvent(null)
    setError('')
    setBusy(true)
    try {
      let result: Inspection
      if (typeof input === 'string') {
        const path = target?.virtualBoot ? '/api/v1/virtual/session/' + target.virtualBoot + '/scenarios' : '/api/v1/scenarios'
        result = await request<Inspection>(path, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ scenario: input }),
        })
      } else {
        const data = new FormData()
        data.append('image', input)
        if (target?.wokwiToken) data.append('send_to_wokwi', 'true')
        if (target?.virtualBoot) data.append('virtual_session', target.virtualBoot)
        result = await request<Inspection>('/api/v1/inspect', {
          method: 'POST', body: data, headers: target?.wokwiToken ? { 'X-Operator-Token': target.wokwiToken } : undefined,
        })
      }
      const decision = validateActuation(result)
      if (current === version.current) setEvent(decision)
      void refresh()
    } catch (failure) {
      if (current === version.current) {
        if (failure instanceof APIError && failure.connectionFailure) {
          setError(failure.message + ' Check the event log after reconnecting before submitting again.')
          setConnection('offline')
          setModel(null)
          void refresh()
        } else {
          setError(failure instanceof Error ? failure.message : 'Inspection failed. Try again.')
        }
      }
    } finally {
      setBusy(false)
      inFlight.current = false
    }
  }

  return { connection, model, event: connection === 'online' ? event : null, events, metrics, busy, error, historyError, inspect, refresh }
}

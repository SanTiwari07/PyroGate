import { useEffect, useState, type FormEvent } from 'react'
import { Cpu } from 'lucide-react'
import { request, validateActuation, type Decision, type Inspection } from './api'
import { decisions, label } from './inspection'

export interface DeviceStatus {
  device_id: string
  connection: 'connected' | 'disconnected' | 'unavailable'
  last_heartbeat_at_utc: string | null
  last_telemetry_at_utc: string | null
  command: {
    seq: number; safety_state: Decision; delivery: 'pending' | 'delivered' | 'expired';
    event_id?: string; command_id?: string; servo_deg?: number; decision_source?: 'SAMPLE_PRESET' | 'LIVE_AI_UPLOAD'
  } | null
  acknowledgement: { seq: number; result: string; received_at_utc: string } | null
  telemetry: {
    boot_id: string
    safety_state: string
    servo_deg: number
    distance_cm: number | null
    estop_active: boolean
    watchdog_ok: boolean
  } | null
}

function DeviceTime({ value }: { value?: string | null }) {
  return value ? <time dateTime={value} title={value}>{new Date(value).toLocaleTimeString()}</time> : 'Unavailable'
}

export function useDeviceStatus() {
  const [status, setStatus] = useState<DeviceStatus | null>(null)
  useEffect(() => {
    let mounted = true
    let timer: ReturnType<typeof setTimeout>
    async function poll() {
      const next = await request<DeviceStatus>('/api/v1/device/status').catch(() => null)
      if (!mounted) return
      setStatus(next)
      timer = setTimeout(poll, 500)
    }
    void poll()
    return () => { mounted = false; clearTimeout(timer) }
  }, [])
  return status
}

export function ConnectedWokwi({ token, setToken }: {
  token: string; setToken: (value: string) => void
}) {
  const status = useDeviceStatus()
  const [scenario, setScenario] = useState('clean')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const connected = status?.connection === 'connected'

  async function sendFixture(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!connected || !status || busy) return
    setMessage('')
    setError('')
    setBusy(true)
    try {
      const result = await request<Inspection>('/api/v1/device/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Operator-Token': token },
        body: JSON.stringify({ device_id: status.device_id, scenario }),
      })
      const decision = validateActuation(result)
      setMessage('Queued fixture · ' + decisions[decision.decision][0])
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Fixture could not be queued.')
    } finally {
      setBusy(false)
    }
  }

  const telemetry = status?.telemetry
  const command = status?.command
  const ack = status?.acknowledgement
  return <section className="panel device-panel" aria-labelledby="device-title">
    <div className="panel-head">
      <div><span className="eyebrow"><Cpu size={15}/> ESP32 telemetry</span><h2 id="device-title">Connected Wokwi</h2></div>
      <span className={'pill ' + (connected ? 'recycle' : 'hold')} role="status">
        {connected ? 'Connected' : status?.connection === 'disconnected' ? 'Disconnected' : 'Unavailable'}
      </span>
    </div>
    <div className="device-workspace">
      <div>
        {!connected && telemetry && <p className="muted">Last received values. The simulator is disconnected.</p>}
        <dl className="device-data">
          <div><dt>Device</dt><dd className="mono">{status?.device_id ?? 'Unavailable'}</dd></div>
          <div><dt>Operating mode</dt><dd>{telemetry ? 'Wokwi simulation' : 'Unavailable'}</dd></div>
          <div><dt>Safety state</dt><dd>{label(telemetry?.safety_state).toLowerCase()}</dd></div>
          <div><dt>Reported servo position</dt><dd data-testid="reported-servo">{telemetry ? telemetry.servo_deg + '°' : 'Unavailable'}</dd></div>
          <div><dt>Reported distance</dt><dd>{telemetry?.distance_cm == null ? 'Unavailable' : telemetry.distance_cm.toFixed(1) + ' cm'}</dd></div>
          <div><dt>Emergency stop</dt><dd>{telemetry ? telemetry.estop_active ? 'Latched' : 'Clear' : 'Unavailable'}</dd></div>
          <div><dt>Watchdog</dt><dd>{telemetry ? telemetry.watchdog_ok ? 'Ready' : 'Timed out' : 'Unavailable'}</dd></div>
          <div><dt>Last heartbeat</dt><dd><DeviceTime value={status?.last_heartbeat_at_utc}/></dd></div>
          <div><dt>Last telemetry</dt><dd><DeviceTime value={status?.last_telemetry_at_utc}/></dd></div>
          <div><dt>Current command</dt><dd>{command ? decisions[command.safety_state][0] + ' · ' + command.delivery : 'Unavailable'}</dd></div>
          {command?.decision_source && <div><dt>Decision source</dt><dd>{command.decision_source === 'LIVE_AI_UPLOAD' ? 'Live image upload' : 'Diagnostic fixture'}</dd></div>}
          {command?.servo_deg != null && <div><dt>Backend commanded angle</dt><dd>{command.servo_deg}°</dd></div>}
          {command?.event_id && <div><dt>Inspection</dt><dd className="mono">{command.event_id}</dd></div>}
          {command?.command_id && <div><dt>Command identifier</dt><dd className="mono">{command.command_id}</dd></div>}
          <div><dt>Command acknowledgement</dt><dd data-testid="device-ack">
            {ack ? <>{label(ack.result).toLowerCase()} · <DeviceTime value={ack.received_at_utc}/></> : 'Unavailable'}
          </dd></div>
        </dl>
      </div>
      <form className="device-form" onSubmit={sendFixture}>
        <h3>Deterministic integration test</h3>
        <label>Test fixture<select value={scenario} onChange={event => setScenario(event.target.value)}>
          <option value="clean">Clean PET bottle · recycle</option>
          <option value="hazard">Lithium-ion cell · quarantine</option>
          <option value="blur">Blurry frame · safe hold</option>
        </select></label>
        <label>Operator token<input type="password" autoComplete="off" value={token}
          onChange={event => setToken(event.target.value)} maxLength={128}/></label>
        <button className="primary" disabled={!connected || token.length < 32 || busy}>
          {busy ? 'Sending…' : 'Send fixture to Wokwi'}
        </button>
        {message && <small role="status">{message}</small>}
        {error && <small className="error" role="alert">{error}</small>}
      </form>
    </div>
  </section>
}

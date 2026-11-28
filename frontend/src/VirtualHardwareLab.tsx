import { useEffect, useRef, useState } from 'react'
import { Cpu, Radio, Volume2 } from 'lucide-react'
import { APIError, request } from './api'
import { ChuteSchematic, chuteRoute } from './DigitalTwin'
import { label } from './inspection'

interface Snapshot {
  boot_id: string
  source_mode: 'LOCAL_VIRTUAL_LAB'
  connected: boolean
  distance_cm: number | null
  object_present: boolean
  servo_deg: number
  safety_state: string
  estop_pressed: boolean
  estop_active: boolean
  watchdog_ok: boolean
  red: boolean
  green: boolean
  yellow: boolean
  buzzer: boolean
  command: { command_id: string; event_id: string; servo_deg: number; decision_source: string } | null
  acknowledgement: { result: string } | null
  log: { ms: number; event: string }[]
}

function control(bootId: string, action: string, distance?: number | null) {
  return request<Snapshot>('/api/v1/virtual/session/' + bootId + '/control', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, distance_cm: distance }),
  })
}

export function VirtualHardwareLab({ bootId, onOpen, onClose, onMissing, onBusyChange, compact = false, inspectionId }: {
  bootId: string | null; onOpen: (id: string) => void; onClose: () => Promise<void>; onMissing: (id: string) => void;
  onBusyChange: (busy: boolean) => void; compact?: boolean; inspectionId?: string
}) {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [distance, setDistance] = useState(30)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const version = useRef(0)
  const sending = useRef(false)

  useEffect(() => {
    if (!bootId) return
    const currentBoot = bootId
    let active = true
    let snapshotReady = false
    let timer: ReturnType<typeof setTimeout>
    async function tick() {
      if (!sending.current) {
        const id = ++version.current
        try {
          const next = await control(currentBoot, 'heartbeat')
          if (active && id === version.current) {
            setSnapshot(next)
            if (!snapshotReady && next.distance_cm != null) { setDistance(next.distance_cm); snapshotReady = true }
          }
        } catch (failure) {
          if (active && id === version.current) {
            setSnapshot(null)
            if (failure instanceof APIError && failure.status === 409) onMissing(currentBoot)
          }
        }
      }
      if (active) timer = setTimeout(tick, 350)
    }
    void tick()
    return () => { active = false; clearTimeout(timer) }
  }, [bootId, onMissing])

  async function send(action: string, value?: number | null) {
    if (sending.current) return
    sending.current = true
    ++version.current
    setBusy(true)
    onBusyChange(true)
    setError('')
    try {
      if (action === 'close') {
        await onClose()
        setSnapshot(null)
      } else if (bootId) {
        setSnapshot(await control(bootId, action, value))
      } else {
        const next = await request<Snapshot>('/api/v1/virtual/session', { method: 'POST' })
        setSnapshot(next)
        setDistance(30)
        onOpen(next.boot_id)
      }
    } catch (failure) {
      if (failure instanceof APIError && failure.status === 409 && bootId && failure.message.includes('Open a current')) {
        setSnapshot(null)
        onMissing(bootId)
      }
      setError(failure instanceof Error ? failure.message : 'Virtual controller unavailable.')
    } finally {
      sending.current = false
      setBusy(false)
      onBusyChange(false)
    }
  }

  const angle = snapshot?.servo_deg ?? 90
  const { tone, route } = chuteRoute(angle)
  const command = snapshot?.command
  return <section className="panel device-panel" aria-labelledby="virtual-title">
    <div className="panel-head">
      <div><span className="eyebrow"><Cpu size={15}/> Local controller simulation</span><h2 id="virtual-title">Virtual Hardware Lab</h2></div>
      <span className={'pill ' + (snapshot?.connected ? 'recycle' : 'hold')} role="status">
        {snapshot?.connected ? 'Virtual link active' : bootId ? 'Virtual link disconnected' : 'Lab stopped'}
      </span>
    </div>
    {!bootId ? <div className="device-form">
      <p>Use the local ESP32 behavior model to test the ultrasonic sensor, chute, emergency stop and watchdog.</p>
      <button className="primary" disabled={busy} onClick={() => void send('start')}>Start Virtual Lab</button>
    </div> : <div className="virtual-workspace">
      <div>
        {inspectionId && command && command.event_id !== inspectionId && <p className="muted">Live lab state from a different inspection.</p>}
        <ChuteSchematic angle={angle} virtual objectId={snapshot?.object_present && (!inspectionId || command?.event_id === inspectionId)
          ? command?.command_id ?? bootId : undefined}/>
        <div className="twin-readout">
          <span className={'pill ' + tone}><i/>{route} compartment</span>
          <div><span className="eyebrow">Virtual servo</span><strong className="mono" data-testid="virtual-servo">{angle}°</strong></div>
        </div>
        <div className="virtual-oled" aria-label="Simulated OLED">
          <span><Cpu size={15}/> VIRTUAL ESP32</span>
          <strong>{snapshot ? label(snapshot.safety_state).toUpperCase() : 'TELEMETRY UNAVAILABLE'}</strong>
          <span>{snapshot?.distance_cm == null ? 'NO ECHO' : snapshot.distance_cm + ' CM'} · {snapshot?.object_present ? 'OBJECT PRESENT' : 'INTAKE CLEAR'}</span>
        </div>
        <div className="virtual-indicators" aria-label="Simulated hardware indicators">
          {(['red', 'yellow', 'green'] as const).map(color => <span key={color} className="pill neutral">
            <i className={'virtual-led ' + color} data-active={snapshot?.[color] ?? false}/>{color} LED {snapshot?.[color] ? 'on' : 'off'}
          </span>)}
          <span className="pill neutral"><Volume2 size={14}/> Buzzer {snapshot?.buzzer ? 'on' : 'off'}</span>
        </div>
      </div>
      <div className="virtual-controls">
        {compact && <div className="virtual-buttons">
          <button className="stop-button" disabled={busy} onClick={() => void send(snapshot?.estop_pressed ? 'release' : 'press')}>
            {snapshot?.estop_pressed ? 'Release E-stop' : 'Press E-stop'}</button>
          <button disabled={busy || !snapshot?.estop_active || snapshot.estop_pressed} onClick={() => void send('reset')}>Reset latch</button>
        </div>}
        <details open={!compact}><summary>Controller details and controls</summary>
        <dl className="device-data">
          <div><dt>Telemetry source</dt><dd>Local simulation</dd></div>
          <div><dt>Emergency stop</dt><dd>{snapshot ? snapshot.estop_active ? 'Latched' : 'Clear' : 'Unavailable'}</dd></div>
          <div><dt>Watchdog</dt><dd data-testid="virtual-watchdog">{snapshot ? snapshot.watchdog_ok ? 'Ready' : 'Timed out' : 'Unavailable'}</dd></div>
          <div><dt>Backend commanded angle</dt><dd>{command ? command.servo_deg + '°' : 'Unavailable'}</dd></div>
          <div><dt>Simulated acknowledgement</dt><dd data-testid="virtual-ack">{label(snapshot?.acknowledgement?.result)}</dd></div>
          <div><dt>Decision source</dt><dd>{command ? command.decision_source === 'SAMPLE_PRESET' ? 'Diagnostic fixture' : 'Live image upload' : 'Unavailable'}</dd></div>
          {command && <div><dt>Inspection</dt><dd className="mono">{command.event_id}</dd></div>}
        </dl>
        <form className="device-form" onSubmit={event => { event.preventDefault(); void send('distance', distance) }}>
          <label><Radio size={15}/> Ultrasonic distance <output>{distance} cm</output>
            <input type="range" min={2} max={400} step={1} value={distance}
              onChange={event => setDistance(Number(event.target.value))} disabled={busy}/>
          </label>
          <div className="virtual-buttons">
            <button disabled={busy}>Set distance</button>
            <button type="button" disabled={busy} onClick={() => void send('distance', null)}>Simulate no echo</button>
          </div>
          <small>Object presence requires a valid echo below 15 cm.</small>
        </form>
        <div className="virtual-buttons">
          {!compact && <button className="stop-button" disabled={busy} onClick={() => void send(snapshot?.estop_pressed ? 'release' : 'press')}>
            {snapshot?.estop_pressed ? 'Release E-stop' : 'Press E-stop'}
          </button>}
          {!compact && <button disabled={busy || !snapshot?.estop_active || snapshot.estop_pressed} onClick={() => void send('reset')}>Reset latch</button>}
          <button disabled={busy} onClick={() => void send(snapshot?.connected ? 'disconnect' : 'connect')}>
            {snapshot?.connected ? 'Disconnect virtual link' : 'Reconnect virtual link'}
          </button>
          <button disabled={busy} onClick={() => void send('close')}>End lab session</button>
        </div>
        </details>
        <details className="virtual-log" aria-label="Virtual serial log" open={!compact}>
          <summary>Virtual serial log</summary>
          <ol>{snapshot?.log.map(({ ms, event }, index) =>
            <li key={ms + '-' + index}><time>{(ms / 1000).toFixed(2)} s</time> {event}</li>)}</ol>
        </details>
      </div>
    </div>}
    {error && <p className="error" role="alert">{error}</p>}
  </section>
}

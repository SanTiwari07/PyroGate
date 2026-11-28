import { useEffect, useState } from 'react'
import { ArrowRight, Radio } from 'lucide-react'
import type { InspectionDetail } from './api'
import { useDeviceStatus } from './ConnectedWokwi'
import { ChuteSchematic } from './DigitalTwin'
import { ExecutionEvidence } from './InspectionPages'
import { decisions, label } from './inspection'
import { Link } from './navigation'

export const wokwi = import.meta.env.VITE_WOKWI_URL || 'https://wokwi.com/projects/481904698586963969'
export type Mode = 'automatic' | 'connected' | 'virtual'

export function Sorting({ detail, mode, onMode, token, onToken, boot, busy, error, onDispatch }: {
  detail: InspectionDetail; mode: Mode; onMode: (mode: Mode) => void; token: string; onToken: (token: string) => void
  boot: string | null; busy: boolean; error: string; onDispatch: (separate: boolean) => void
}) {
  const { inspection, executions } = detail
  const status = useDeviceStatus()
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 400)
    return () => window.clearInterval(timer)
  }, [])
  const connected = executions.find(execution => execution.hardware_mode === 'WOKWI_SIMULATION')
  const telemetry = status?.connection === 'connected' ? status.telemetry : null
  const live = connected && telemetry?.boot_id === connected.controller_boot_id ? telemetry : null
  const matching = live && status?.command?.command_id === connected?.command_id ? live : null
  const controllerReady = telemetry && telemetry.watchdog_ok && !telemetry.estop_active && telemetry.distance_cm != null
    && (inspection.cmd !== 'R' || telemetry.distance_cm < 15) && (!status?.command || status.command.delivery === 'expired')
  const ready = Boolean(controllerReady && token.length >= 32 && !boot)
  const fallbackReady = connected?.expires_at_utc && !connected.receipt && executions.length === 1
    && now >= Date.parse(connected.expires_at_utc) + 2500
  const dispatched = executions.length > 0 || Boolean(inspection.command_id)
  return <>
    <div className={dispatched ? "page-heading" : "page-heading narrow-heading"}><p className="eyebrow">{inspection.source_mode === 'SAMPLE_PRESET' ? 'Diagnostic simulation' : 'Image upload'}</p>
      <h1>Sorting process</h1><p>Permitted route · {decisions[inspection.decision][0]} at {inspection.servo_deg}°</p>
    </div>
    {!dispatched && <section className="panel mode-panel">
      <h2>Choose a controller</h2>
      <label>Hardware mode<select value={mode} onChange={event => onMode(event.target.value as Mode)} disabled={busy}>
        <option value="automatic">Automatic</option><option value="connected">Connected Wokwi</option><option value="virtual">Virtual Hardware Lab</option>
      </select></label>
      <p role="status">{mode === 'virtual' ? 'Virtual Hardware Lab (local simulation)' : ready ? 'Connected ESP32 Simulation ready'
        : mode === 'automatic' ? 'Automatic uses the Virtual Hardware Lab when Connected Wokwi is unavailable.'
          : status?.connection === 'unavailable' ? 'Connected Wokwi is unavailable. Configure device and operator tokens on the backend.'
            : boot ? 'End the local lab session before using Connected Wokwi.'
              : controllerReady ? 'Enter the local operator token to use the connected ESP32.'
                : telemetry && inspection.cmd === 'R' && (telemetry.distance_cm ?? 400) >= 15
                  ? 'Set the Wokwi sensor below 15 cm before issuing a recycling command.'
                  : 'Waiting for fresh Wokwi telemetry and a ready controller.'}</p>
      {mode !== 'virtual' && <details open={mode === 'connected'}><summary>Connected Wokwi setup</summary>
        <label>Operator token<input type="password" autoComplete="off" maxLength={128} value={token} onChange={event => onToken(event.target.value)}/></label>
        <Link className="text-link" href="/technology/hardware">Open hardware setup</Link>
      </details>}
      <button className="primary" disabled={busy || mode === 'connected' && !ready} onClick={() => onDispatch(false)}>
        {busy ? 'Preparing controller…' : 'Run sorting process'}<ArrowRight size={16}/>
      </button>
      <p className="muted">The local lab starts with a simulated object in the hopper. Connected Wokwi uses its reported sensor state.</p>
    </section>}
    {connected && <section className="panel connected-stage">
      <div className="actions"><span className="pill neutral"><Radio size={15}/> ESP32 firmware in Wokwi</span>
        <a className="secondary" href={wokwi} target="_blank" rel="noreferrer">Open standalone Wokwi project</a></div>
      <p>Use the E-stop switch in the running connected simulator. The public standalone project runs independently.</p>
      {matching ? <>
        <ChuteSchematic angle={matching.servo_deg} objectId={connected.receipt?.result === 'ACCEPTED'
          && matching.servo_deg === connected.target_servo_deg && matching.distance_cm != null && matching.distance_cm < 15 ? connected.command_id : undefined}/>
        <p role="status">ESP32 reports {matching.servo_deg}° · {label(matching.safety_state)} · {matching.estop_active ? 'E-stop latched' : 'E-stop clear'}</p>
      </> : <p role="status">{status?.connection === 'connected' ? 'Current telemetry is outside this command session.' : 'Connected simulator is disconnected.'}</p>}
      {!connected.receipt && <p>Connected execution remains unconfirmed. A separate local simulation can be started after the lease and dwell end.</p>}
      {fallbackReady && <button className="secondary" disabled={busy} onClick={() => onDispatch(true)}>Run a separate local simulation</button>}
    </section>}
    {dispatched && <section className="panel hardware-evidence" aria-label="Inspection command outcomes">
      <h2>Command outcome</h2>
      {executions.length ? executions.map(execution => <ExecutionEvidence execution={execution} key={execution.command_id}/>)
        : <p>This inspection already has a historical command. See the saved report for its recorded details.</p>}
    </section>}
    {error && <p className="error" role="alert">{error}</p>}
  </>
}

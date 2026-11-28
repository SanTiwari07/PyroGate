import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, ArrowRight, CircleAlert, ClipboardList, Cpu, FlaskConical, PackageCheck, Shield, Wifi, WifiOff } from 'lucide-react'
import { DigitalTwin } from './DigitalTwin'
import { ConnectedWokwi } from './ConnectedWokwi'
import { Intake } from './Intake'
import { decisions, label, percent, reason, source, useInspection } from './inspection'
import './style.css'

function App() {
  const state = useInspection()
  const { connection, model, event, events, metrics, historyError } = state
  const online = connection === 'online'
  const offline = connection === 'offline'
  const wokwi = import.meta.env.VITE_WOKWI_URL || 'https://wokwi.com/projects/481904698586963969'
  const tiles = [
    ['Inspections', metrics?.total_scanned, Activity, 'neutral'],
    ['Recycle', metrics?.recycled_count, PackageCheck, 'recycle'],
    ['Quarantine', metrics?.quarantined_count, Shield, 'quarantine'],
    ['Safe hold', metrics?.rescan_hold_count, CircleAlert, 'hold'],
    ['Test fixtures', metrics?.test_events, FlaskConical, 'neutral'],
  ] as const

  return <>
    <header className="top"><div className="wrap top-content">
      <a className="wordmark" href="#"><span className="mark"><Shield size={21}/></span>PyroGate</a>
      <nav aria-label="Console sections"><a href="#inspection">Inspection</a><a href="#events">Event log</a><a href="#hardware">Hardware</a></nav>
      <span className={'pill ' + (online ? 'recycle' : 'hold')}>
        {online ? <Wifi size={14}/> : <WifiOff size={14}/>}
        {online ? 'Backend online' : offline ? 'Backend offline' : 'Connecting'}
      </span>
    </div></header>
    <main className="wrap">
      <section className="intro" id="inspection">
        <div><div className="eyebrow">Recycling intake control</div><h1>Operator console</h1></div>
        <div className="intro-status">
          <span className="pill neutral"><FlaskConical size={14}/> Prototype mode</span>
          <span className="pill neutral"><Cpu size={14}/> {model?.onnx_ready ? 'Model ready' : model ? 'Model unavailable' : 'Model status unknown'}</span>
        </div>
      </section>
      {offline && <div className="notice" role="alert"><WifiOff size={17}/> Backend disconnected. Chute held at 90°. The console reconnects automatically.</div>}
      <div className="workspace"><Intake {...state}/><DigitalTwin event={event} offline={offline}/></div>

      <section className="metrics" aria-label="Recorded inspection metrics">
        {tiles.map(([title, value, Icon, color]) => <div className="metric" key={title}>
          <span className={'metric-icon ' + color}><Icon size={17}/></span>
          <div><span>{title}</span><strong className="mono">{value ?? '—'}</strong></div>
        </div>)}
      </section>

      <section className="panel history" id="events" aria-labelledby="history-title">
        <div className="panel-head"><div><span className="eyebrow"><ClipboardList size={15}/> Audit ledger</span><h2 id="history-title">Recent inspections</h2></div>
          <span className="mono muted" data-testid="upload-count">{metrics ? metrics.upload_events + (metrics.upload_events === 1 ? ' upload' : ' uploads') : '— uploads'}</span></div>
        {(historyError || offline) && <p className="muted" role="status">Records may be stale while the ledger is unavailable.</p>}
        {events.length === 0 ? <div className="empty"><ClipboardList size={24}/><p>{metrics ? 'No inspections recorded yet.' : 'Waiting for ledger records.'}</p></div> :
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Recent inspection records">
            <table role="table"><thead role="rowgroup"><tr role="row">{['Time', 'Source', 'Object', 'Decision', 'Confidence', 'Reason'].map(x => <th key={x} scope="col" role="columnheader">{x}</th>)}</tr></thead>
              <tbody role="rowgroup">{events.map(row => <tr role="row" key={row.event_id}>
                <td role="cell" data-label="Time" className="mono"><time dateTime={row.created_at_utc} title={row.created_at_utc}>{new Date(row.created_at_utc).toLocaleString()}</time></td>
                <td role="cell" data-label="Source">{source(row)}</td><td role="cell" data-label="Object">{label(row.top_class)}</td>
                <td role="cell" data-label="Decision"><span className={'pill ' + decisions[row.decision][1]}><i/>{decisions[row.decision][0]}</span></td>
                <td role="cell" data-label="Confidence" className="mono">{percent(row.top_conf)}</td><td role="cell" data-label="Reason">{reason(row.reason)}</td>
              </tr>)}</tbody>
            </table>
          </div>}
      </section>

      <section className="hardware" id="hardware">
        <div><span className="eyebrow"><Cpu size={16}/> ESP32 hardware</span><h2>Standalone Wokwi</h2>
          <p>Run the ESP32 circuit independently with serial commands and a virtual distance sensor.</p>
          <a className="primary" href={wokwi} target="_blank" rel="noreferrer">
            Launch Interactive Wokwi Simulation <ArrowRight size={17}/></a>
        </div>
        <div className="hardware-steps"><span className="pill">Standalone · Serial</span>
          <p>Firmware and circuit files are in <code>wokwi/PyroGate/</code>.</p>
          <p>Start the simulation, set the sensor to 10 cm, and send <code>R</code>, <code>Q</code>, or <code>H</code> in Serial Monitor. Release E-stop before sending <code>X</code>.</p>
        </div>
      </section>
      <ConnectedWokwi onRecorded={state.refresh}/>
    </main>
    <footer className="wrap footer">
      <div><span>PyroGate · Educational prototype</span>
        <p>Team · Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil</p></div>
      <a href="/docs" target="_blank" rel="noreferrer">API documentation <ArrowRight size={14}/></a>
    </footer>
  </>
}

createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)

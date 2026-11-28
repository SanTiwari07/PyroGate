import { useEffect, useState } from 'react'
import { ArrowRight, BatteryCharging, FlaskConical, Focus, ImageUp, PackageCheck, ScanLine, Shield } from 'lucide-react'
import { decisions, label, percent, reason, source, type useInspection } from './inspection'

const scenarios = [
  { id: 'clean', name: 'Clean PET bottle', detail: 'Known recyclable', Icon: PackageCheck },
  { id: 'hazard', name: 'Lithium-ion cell', detail: 'Known battery hazard', Icon: BatteryCharging },
  { id: 'uncertain', name: 'Ambiguous power bank', detail: 'Uncertain detection', Icon: ScanLine },
  { id: 'blur', name: 'Blurry frame', detail: 'Image quality failure', Icon: Focus },
]

export function Intake({ connection, model, event, busy, error, inspect }: ReturnType<typeof useInspection>) {
  const [selection, setSelection] = useState('clean')
  const [tab, setTab] = useState<'fixture' | 'upload'>('fixture')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  useEffect(() => {
    if (!file) { setPreview(''); return }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])
  const [decisionText, tone] = event ? decisions[event.decision] : ['Safe hold', 'hold']

  return <section className="panel intake" aria-labelledby="intake-title">
    <div className="panel-head"><div><span className="eyebrow"><ScanLine size={15} /> Intake</span>
      <h2 id="intake-title">Object inspection</h2></div></div>
    <div className="switch" role="group" aria-label="Inspection input">
      <button type="button" aria-pressed={tab === 'fixture'} disabled={busy} onClick={() => setTab('fixture')}><FlaskConical size={15} /> Test scenarios</button>
      <button type="button" aria-pressed={tab === 'upload'} disabled={busy} onClick={() => setTab('upload')}><ImageUp size={15} /> Upload image</button>
    </div>
    {tab === 'fixture' ? <fieldset disabled={busy} className="scenarios">
      <legend className="sr-only">Select a test scenario</legend>
      {scenarios.map(({ id, name, detail, Icon }) => <label key={id} className="scenario">
        <input type="radio" name="scenario" value={id} checked={selection === id} onChange={() => setSelection(id)} />
        <Icon size={19}/><span><strong>{name}</strong><small>{detail}</small></span>
      </label>)}
    </fieldset> : <div className="upload">
      {preview && <img className="preview" src={preview} alt="Selected inspection image" />}
      <label className="file-label">Image file<input type="file" accept=".jpg,.jpeg,.png,.webp" disabled={busy}
        onChange={e => setFile(e.target.files?.[0] ?? null)} /></label>
      <small>JPEG, PNG, or WebP · 5 MiB max. {model ? 'Detector ready.' : 'Image checks are available. Inference requires a model.'}</small>
    </div>}
    <button className="primary submit" onClick={() => {
      const input = tab === 'fixture' ? selection : file
      if (input) void inspect(input)
    }} disabled={connection !== 'online' || busy || (tab === 'upload' && !file)}>
      {busy ? 'Inspecting…' : tab === 'fixture' ? 'Run test scenario' : 'Inspect image'} <ArrowRight size={17}/>
    </button>
    {error && <p className="error" role="alert">{error}</p>}
    <div className={'decision ' + tone} aria-live="polite" data-testid="decision">
      <div className="decision-top"><span className="eyebrow"><Shield size={14}/> Safety decision</span>
        <span className="mono">{event?.cmd ?? 'H'} · {event?.servo_deg ?? 90}°</span></div>
      <strong>{decisionText}</strong>
      <p>{event ? reason(event.reason) : busy ? 'Waiting for the backend decision.' : 'Awaiting an inspection.'}</p>
      {event && <div className="decision-data">
        <span><small>Object</small>{label(event.top_class)}</span><span><small>Confidence</small>{percent(event.top_conf)}</span>
        <span><small>Source</small>{source(event)}</span></div>}
    </div>
  </section>
}

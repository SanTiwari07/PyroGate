import { useEffect, useState } from 'react'
import { ArrowRight, BatteryCharging, FlaskConical, Focus, ImageUp, PackageCheck, ScanLine, Shield } from 'lucide-react'
import { decisions, label, percent, reason, source, type useInspection } from './inspection'

const scenarios = [
  { id: 'clean', name: 'Clean PET bottle', detail: 'Known recyclable', Icon: PackageCheck },
  { id: 'hazard', name: 'Lithium-ion cell', detail: 'Known battery hazard', Icon: BatteryCharging },
  { id: 'uncertain', name: 'Ambiguous power bank', detail: 'Uncertain detection', Icon: ScanLine },
  { id: 'blur', name: 'Blurry frame', detail: 'Image quality failure', Icon: Focus },
]

export function Intake({ connection, model, event, busy, error, inspect, wokwiToken, virtualBoot }: (
  ReturnType<typeof useInspection> & { wokwiToken?: string; virtualBoot?: string }
)) {
  const [selection, setSelection] = useState('clean')
  const [tab, setTab] = useState<'fixture' | 'upload'>('fixture')
  const [file, setFile] = useState<File | null>(null)
  const [submittedFile, setSubmittedFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  useEffect(() => {
    if (!file) { setPreview(''); return }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])
  const boxes = file && file === submittedFile && event?.source_mode === 'LIVE_AI_UPLOAD' ? event.detections ?? [] : []
  const [decisionText, tone] = event ? decisions[event.decision] : ['Safe hold', 'hold']
  const modelClasses = model?.supported_classes ?? []
  const activeExperimentalClasses = (model?.deferred_classes ?? []).filter(name => modelClasses.includes(name))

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
      {preview && <div className="preview-frame">
        <img className="preview" src={preview} alt="Selected inspection image" />
        {boxes.length > 0 && <svg className="detection-overlay" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {boxes.map(({ bbox }, index) => bbox && <rect key={index} x={bbox[0] * 100} y={bbox[1] * 100}
            width={(bbox[2] - bbox[0]) * 100} height={(bbox[3] - bbox[1]) * 100} vectorEffect="non-scaling-stroke" />)}
        </svg>}
      </div>}
      {boxes.length > 0 && <ol className="detection-labels" aria-label="Model detections">
        {boxes.map((box, index) => <li key={index}>{label(box.label)} · {percent(box.conf)}</li>)}
      </ol>}
      <label className="file-label">Image file<input type="file" accept=".jpg,.jpeg,.png,.webp" disabled={busy}
        onChange={e => setFile(e.target.files?.[0] ?? null)} /></label>
      <small>JPEG, PNG, or WebP · 5 MiB max. {model?.onnx_ready ? 'Local inference available.' :
        connection === 'online' ? 'Image checks are available. Use Test scenarios to demonstrate routing without a model.' :
        'Detector status will appear when the backend connects.'}</small>
      {model && <div className="model-scope">
        <strong>{model.onnx_ready
          ? model.model_mode === 'seven_class' ? 'Experimental seven-class detector' : 'Experimental battery detector'
          : 'No local detector loaded'}</strong>
        {model.model_version && <p className="mono">{model.model_version}</p>}
        {model.mvp_classes?.length ? <p>Focused MVP classes · {model.mvp_classes.map(label).join(', ')}</p> : null}
        {modelClasses.length > 0 && <p>Active model outputs · {modelClasses.map(label).join(', ')}</p>}
        {activeExperimentalClasses.length > 0
          ? <p>Experimental outputs · {activeExperimentalClasses.map(label).join(', ')}</p>
          : model.deferred_classes?.length ? <p>Deferred classes · {model.deferred_classes.map(label).join(', ')}</p> : null}
        <p>Recycling is disabled for uploads. Use a diagnostic fixture to demonstrate recycling. Unsupported hazards can be missed or mistaken for cans.</p>
        {model.model_version === 'pyrogate-seven-e3-7445578a' && <details>
          <summary>Evaluation and limitations</summary>
          <p>On the 796-image historical internal holdout, hazard recall was 87.78% and CPU P95 was 22.80 ms.
            Vape recall was 15.79% and powerbank recall was 20.00%.</p>
          <p>Some specimens and capture sessions could only be inferred. PET material identity and performance on real mixed hazard and recycling scenes remain unverified.</p>
        </details>}
      </div>}
    </div>}
    <button className="primary submit" onClick={() => {
      const input = tab === 'fixture' ? selection : file
      if (input) {
        setSubmittedFile(typeof input === 'string' ? null : input)
        void inspect(input)
      }
    }} disabled={connection !== 'online' || busy || (tab === 'upload' && !file)}>
      {busy ? 'Inspecting…' : tab === 'fixture' ? 'Run test scenario' : 'Inspect image'} <ArrowRight size={17}/>
    </button>
    {(tab === 'upload' && wokwiToken || virtualBoot) && <button className="primary submit"
      disabled={connection !== 'online' || busy || (tab === 'upload' && !file)}
      onClick={() => {
        const input = tab === 'fixture' ? selection : file
        if (!input) return
        setSubmittedFile(typeof input === 'string' ? null : input)
        void inspect(input, { wokwiToken, virtualBoot })
      }}>
      {virtualBoot ? (tab === 'fixture' ? 'Run fixture in Virtual Lab' : 'Inspect and send to Virtual Lab') :
        'Inspect and send to Wokwi'} <ArrowRight size={17}/>
    </button>}
    {error && <p className="error" role="alert">{error}</p>}
    <div className={'decision ' + tone} aria-live="polite" data-testid="decision">
      <div className="decision-top"><span className="eyebrow"><Shield size={14}/> Safety decision</span>
        <span className="mono">{event?.cmd ?? 'H'} · {event?.servo_deg ?? 90}°</span></div>
      <strong>{decisionText}</strong>
      <p>{event ? reason(event.reason) : busy ? 'Waiting for the backend decision.' : 'Awaiting an inspection.'}</p>
      {event && <div className="decision-data">
        <span><small>Object</small>{label(event.top_class)}</span><span><small>Confidence</small>{percent(event.top_conf)}</span>
        <span><small>Source</small>{source(event)}</span>
        {event.inference_ms != null && <span><small>Inference</small>{event.inference_ms} ms</span>}
      </div>}
    </div>
  </section>
}

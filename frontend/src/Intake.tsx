import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowRight, BatteryCharging, FlaskConical, Focus, ImageUp, PackageCheck, ScanLine } from 'lucide-react'
import type { Inspection, ModelStatus } from './api'
import { Link } from './navigation'

export const scenarios = [
  { id: 'hazard', name: 'Lithium-ion cell', detail: 'See how a known battery hazard is diverted.', Icon: BatteryCharging },
  { id: 'clean', name: 'Clean PET bottle', detail: 'See the recycling route with a clean diagnostic fixture.', Icon: PackageCheck },
  { id: 'uncertain', name: 'Ambiguous power bank', detail: 'See how the policy treats uncertain detections.', Icon: ScanLine },
  { id: 'blur', name: 'Blurry frame', detail: 'See how poor image quality keeps the chute on hold.', Icon: Focus },
]

export function useImageURL(file: File | null) {
  const [url, setUrl] = useState('')
  useEffect(() => {
    if (!file) { setUrl(''); return }
    const next = URL.createObjectURL(file)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [file])
  return url
}

export function InspectionImage({ file, event }: { file: File | null; event?: Inspection }) {
  const url = useImageURL(file)
  if (!url) return null
  return <div className="preview-frame">
    <img className="preview" src={url} alt={event ? 'Inspected image with detected regions' : 'Selected inspection image'}/>
    {event?.detections?.some(item => item.bbox) && <svg className="detection-overlay" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      {event.detections.map(({ bbox }, index) => bbox && <rect key={index} x={bbox[0] * 100} y={bbox[1] * 100}
        width={(bbox[2] - bbox[0]) * 100} height={(bbox[3] - bbox[1]) * 100} vectorEffect="non-scaling-stroke"/>)}
    </svg>}
  </div>
}

export function GetStarted({ model }: { model: ModelStatus | null }) {
  return <section className="page-body">
    <div className="page-heading"><p className="eyebrow">Guided inspection</p><h1>Choose how to inspect</h1>
      <p>Follow one item from image analysis to a sorting decision and a final report.</p></div>
    <div className="choice-grid">
      <Link href="/inspect/upload" className="choice"><ImageUp size={26}/><h2>Upload an image</h2>
        <p>Look for visible hazards in your own waste image using the local experimental detector.</p>
        <span>{model?.onnx_ready ? 'Local detector ready' : model ? model.model_status_reason ?? 'Local detector unavailable' : 'Checking local detector'}</span><ArrowRight size={19}/></Link>
      <Link href="/inspect/scenario" className="choice"><FlaskConical size={26}/><h2>Run a test scenario</h2>
        <p>Use a preset example to see how PyroGate routes a potential hazard, a recyclable, or an unclear input.</p>
        <span>Diagnostic fixtures</span><ArrowRight size={19}/></Link>
    </div>
  </section>
}

export function Intake({ upload, model, online, file, setFile, selection, setSelection, busy, error, inspect }: {
  upload: boolean; model: ModelStatus | null; online: boolean; file: File | null; setFile: (file: File | null) => void
  selection: string; setSelection: (value: string) => void; busy: boolean; error: string; inspect: (input: File | string) => void
}) {
  const picker = useRef<HTMLInputElement>(null)
  const [validation, setValidation] = useState('')
  const [dragging, setDragging] = useState(false)
  function choose(next?: File) {
    if (!next || busy) return
    const problem = !/\.(jpe?g|png|webp)$/i.test(next.name) ? 'Choose a JPEG, PNG, or WebP image.'
      : next.size > 5 * 1024 * 1024 ? 'The image exceeds 5 MiB.' : !next.size ? 'Select a non-empty image.' : ''
    setValidation(problem)
    if (problem) { setFile(null); if (picker.current) picker.current.value = ''; return }
    setFile(next)
  }
  function submit(event: FormEvent) {
    event.preventDefault()
    const input = upload ? file : selection
    if (input && !busy && online) inspect(input)
  }
  return <>
    <div className="page-heading"><p className="eyebrow">{upload ? 'Live image inspection' : 'Diagnostic simulation'}</p>
      <h1>{upload ? 'Upload an image' : 'Run a test scenario'}</h1>
      <p>{upload ? 'Choose a clear photo of the object you want to inspect.' : 'Choose a preset input to see how the safety policy responds.'}</p>
    </div>
    <form className="panel input-panel" onSubmit={submit}>
      {upload ? <>
        {model && !model.onnx_ready && <p className="notice" role="status">{model.model_status_reason ?? 'The local detector is unavailable.'} Valid images can demonstrate safe hold. <Link href="/inspect/scenario">Run a diagnostic scenario</Link></p>}
        <div className={'dropzone' + (dragging ? ' dragging' : '')} onDragOver={event => { event.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)} onDrop={event => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files[0]) }}>
          {file ? <InspectionImage file={file}/> : <ImageUp size={32}/>}
          <strong>{file?.name ?? 'Drop an image here'}</strong>
          <label className="secondary file-picker">{file ? 'Replace image' : 'Choose image'}
            <input ref={picker} className="sr-only" type="file" aria-label="Image file" accept=".jpg,.jpeg,.png,.webp" disabled={busy}
              onChange={event => choose(event.target.files?.[0])}/>
          </label>
          <small>JPEG, PNG, or WebP · up to 5 MiB and 4096 px per edge</small>
        </div>
        {file && <button type="button" className="text-link clear" disabled={busy} onClick={() => {
          setFile(null); setValidation(''); if (picker.current) picker.current.value = ''
        }}>Clear image</button>}
        {validation && <p className="error" role="alert">{validation}</p>}
      </> : <fieldset disabled={busy} className="scenarios">
        <legend className="sr-only">Select a test scenario</legend>
        {scenarios.map(({ id, name, detail, Icon }) => <label key={id} className="scenario">
          <input type="radio" name="scenario" value={id} checked={selection === id} onChange={() => setSelection(id)}/>
          <Icon size={23}/><span><strong>{name}</strong><small>{detail}</small></span>
        </label>)}
      </fieldset>}
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions input-actions"><Link href="/get-started" className="secondary">Change method</Link>
        <button className="primary" disabled={!online || busy || (upload && !file)}>
          {busy ? (upload ? 'Analyzing image…' : 'Running scenario…') : upload ? 'Inspect image' : 'Run test scenario'} <ArrowRight size={17}/>
        </button>
      </div>
      {busy && <p role="status" className="muted">Waiting for the local inspection service.</p>}
    </form>
  </>
}

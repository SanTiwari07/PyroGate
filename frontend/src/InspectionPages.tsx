import { useEffect, useState } from 'react'
import { ArrowRight, Check, ShieldCheck } from 'lucide-react'
import { APIError, request, validateActuation, type Execution, type Inspection, type InspectionDetail } from './api'
import { InspectionImage, scenarios } from './Intake'
import { decisions, executionStatus, hardwareName, label, percent, reason, source } from './inspection'
import { Link, Next } from './navigation'
import { loadPreview } from './previewStore'

export const stages = ['input', 'analysis', 'decision', 'sorting', 'report'] as const
export type Stage = typeof stages[number]
export const eventRoute = (id: string, stage: Stage) => '/inspect/' + id + '/' + stage
const isFixture = (event: Inspection) => event.source_mode === 'SAMPLE_PRESET'
const scenarioName = (event: Inspection) => scenarios.find(item => item.id === event.scenario)?.name ?? label(event.scenario)

export function Progress({ active, event }: { active: Stage; event?: Inspection }) {
  const current = stages.indexOf(active)
  const input = event?.source_mode === 'SAMPLE_PRESET' ? '/inspect/scenario' : '/inspect/upload'
  return <nav className="progress" aria-label="Inspection progress"><ol>
    {stages.map((stage, index) => <li key={stage} data-complete={index < current}>
      {index < current && event ? <Link href={index === 0 ? input : eventRoute(event.event_id, stage)}><Check size={14}/>{stage}</Link>
        : <span aria-current={index === current ? 'step' : undefined}><i>{index + 1}</i>{stage}</span>}
    </li>)}
  </ol></nav>
}

export function useInspectionDetail(id: string, poll: boolean) {
  const [detail, setDetail] = useState<InspectionDetail | null>(null)
  const [failure, setFailure] = useState<{ id: string; message: string } | null>(null)
  useEffect(() => {
    if (!id) return
    let stopped = false
    let timer: ReturnType<typeof setTimeout>
    async function read() {
      try {
        const next = await request<InspectionDetail>('/api/v1/events/' + encodeURIComponent(id))
        validateActuation(next.inspection)
        if (!stopped) {
          setDetail(previous => previous?.inspection.event_id === id && (previous.executions.length > next.executions.length ||
            previous.executions.some((execution, index) => execution.receipt && !next.executions[index]?.receipt)) ? previous : next)
          setFailure(null)
        }
      } catch (error) {
        if (!stopped) setFailure({ id, message: error instanceof Error ? error.message : 'Inspection is unavailable.' })
        if (error instanceof APIError && error.status === 404) return
      }
      if (!stopped && poll) timer = setTimeout(read, 400)
    }
    void read()
    return () => { stopped = true; clearTimeout(timer) }
  }, [id, poll])
  return {
    detail: detail?.inspection.event_id === id ? detail : null,
    error: failure?.id === id ? failure.message : '',
    setDetail,
  }
}

function useSavedPreview(event: Inspection) {
  const [saved, setSaved] = useState<{ id: string; file: File | null }>()
  useEffect(() => {
    let active = true
    if (!isFixture(event)) void loadPreview(event.event_id).then(file => {
      if (active) setSaved({ id: event.event_id, file })
    }).catch(() => { if (active) setSaved({ id: event.event_id, file: null }) })
    return () => { active = false }
  }, [event.event_id, event.source_mode])
  return saved?.id === event.event_id ? saved.file : null
}

function Findings({ event }: { event: Inspection }) {
  return event.detections?.length ? <ul className="findings" aria-label={isFixture(event) ? 'Fixture observations' : 'Model detections'}>
    {event.detections.map((item, index) => <li key={index}><span>{label(item.label)}</span>
      <strong className="mono">{percent(item.conf)}</strong></li>)}
  </ul> : <p>{isFixture(event) ? 'This fixture contains no detections.' : 'No qualifying detections were returned.'}</p>
}

export function Analysis({ event, localFile }: { event: Inspection; localFile?: File }) {
  const preview = useSavedPreview(event)
  return <>
    <div className="page-heading"><p className="eyebrow">{source(event)}</p><h1>Inspection analysis</h1>
      <p>{isFixture(event) ? 'This scenario uses preset observations.' : event.inference_ms == null
        ? 'The model did not analyze this image.' : 'Here’s what the local model found.'}</p>
    </div>
    <div className="analysis-grid">
      <div className="panel image-panel">
        {isFixture(event) ? <><p className="eyebrow">Selected scenario</p><h2>{scenarioName(event)}</h2><p>Confidence values are part of the diagnostic fixture.</p></>
          : localFile || preview ? <InspectionImage file={localFile ?? preview} event={event}/>
          : <p>Image preview unavailable in this browser. The inspection observations are saved in the ledger.</p>}
      </div>
      <section className="panel findings-panel"><h2>Observed objects</h2><Findings event={event}/>
        {!isFixture(event) && <details open><summary>Model details</summary>
          <p>{event.model_version ?? 'Model unavailable'}</p>
          {event.inference_ms != null && <p>Measured inference · {event.inference_ms} ms</p>}
          <p>Experimental detection can miss visible hazards. Images can only route to quarantine or safe hold.</p></details>}
      </section>
    </div>
    <div className="actions stage-actions"><Next href={eventRoute(event.event_id, 'decision')}>See safety decision</Next></div>
  </>
}

export function DecisionPage({ event }: { event: Inspection }) {
  const [title, tone] = decisions[event.decision]
  return <>
    <div className="page-heading"><p className="eyebrow">{source(event)}</p><h1>Safety decision</h1>
      <p>The safety rules determine where the item can go.</p></div>
    <div className={'route-result ' + tone} data-testid="decision">
      <ShieldCheck size={29}/><div><p className="eyebrow">Permitted route</p><h2>{title}</h2><p>{reason(event.reason)}</p></div>
      <strong className="mono">{event.servo_deg}°</strong>
    </div>
    <div className="panel decision-evidence"><h2>Observations considered</h2><Findings event={event}/>
      {!isFixture(event) && <p className="muted">The experimental upload profile permits quarantine and hold only.</p>}</div>
    <div className="actions stage-actions"><Next href={eventRoute(event.event_id, 'sorting')}>View sorting process</Next></div>
  </>
}

export function ExecutionEvidence({ execution }: { execution: Execution }) {
  const { receipt } = execution
  return <article className="execution">
    <h3>{hardwareName(execution.hardware_mode)}</h3>
    <p role="status">{executionStatus(execution)}</p>
    <dl className="device-data">
      <div><dt>Target</dt><dd>{execution.target_servo_deg}°</dd></div>
      <div><dt>{execution.hardware_mode === 'LOCAL_VIRTUAL_LAB' ? 'Simulated angle at receipt' : 'ESP32 angle at receipt'}</dt>
        <dd>{receipt ? receipt.servo_deg + '°' : 'Unconfirmed'}</dd></div>
    </dl>
    {receipt?.result === 'ACCEPTED' && receipt.servo_deg !== execution.target_servo_deg &&
      <p className="muted">The controller reported a different angle when it acknowledged the command.</p>}
    <details><summary>Command details</summary>
      <dl className="device-data">
        <div><dt>Command ID</dt><dd className="mono">{execution.command_id}</dd></div>
        <div><dt>Sequence</dt><dd>{execution.command_seq}</dd></div>
        <div><dt>Boot session</dt><dd className="mono">{execution.controller_boot_id}</dd></div>
        <div><dt>Issued</dt><dd>{new Date(execution.created_at_utc).toLocaleString()}</dd></div>
        <div><dt>Lease expiry</dt><dd>{execution.expires_at_utc ? new Date(execution.expires_at_utc).toLocaleString() : 'Local execution'}</dd></div>
        {receipt && <>
          <div><dt>Acknowledged</dt><dd>{new Date(receipt.received_at_utc).toLocaleString()}</dd></div>
          <div><dt>Controller state</dt><dd>{label(receipt.safety_state)}</dd></div>
          <div><dt>Intake sensor</dt><dd>{receipt.distance_cm == null ? 'No echo' : receipt.distance_cm + ' cm'}</dd></div>
          <div><dt>Emergency stop</dt><dd>{receipt.estop_active ? 'Latched' : 'Clear'}</dd></div>
          <div><dt>Watchdog</dt><dd>{receipt.watchdog_ok ? 'Ready' : 'Timed out'}</dd></div>
        </>}
      </dl>
    </details>
  </article>
}

export function Report({ detail, historical, localFile }: { detail: InspectionDetail; historical: boolean; localFile?: File }) {
  const { inspection: event, executions } = detail
  const preview = useSavedPreview(event)
  const [title, tone] = decisions[event.decision]
  return <>
    <div className="page-heading"><p className="eyebrow">{source(event)}</p><h1>{historical ? 'Inspection record' : 'Inspection report'}</h1>
      <p><time dateTime={event.created_at_utc}>{new Date(event.created_at_utc).toLocaleString()}</time></p></div>
    <div className={'route-result ' + tone}><ShieldCheck size={29}/><div><p className="eyebrow">Safety decision</p><h2>{title}</h2><p>{reason(event.reason)}</p></div>
      <strong className="mono">{event.servo_deg}°</strong></div>
    <div className="analysis-grid report-grid">
      <section className="panel"><h2>{isFixture(event) ? scenarioName(event) : 'Image observations'}</h2>
        {!isFixture(event) && (localFile || preview) && <InspectionImage file={localFile ?? preview} event={event}/>}
        <Findings event={event}/>
        {!isFixture(event) && <p className="muted">{event.model_version ?? 'Model unavailable'}{event.inference_ms != null ? ' · ' + event.inference_ms + ' ms' : ''}</p>}
      </section>
      <section className="panel"><h2>Controller outcome</h2>
        {executions.length ? executions.map(execution => <ExecutionEvidence key={execution.command_id} execution={execution}/>)
          : <p>{event.hardware_mode ? hardwareName(event.hardware_mode) + ' · ' + (event.controller_result
            ? 'Recorded reply: ' + label(event.controller_result).toLowerCase() : 'Historical execution unconfirmed.') : 'No controller command was issued for this inspection.'}</p>}
      </section>
    </div>
    <details className="panel record-id"><summary>Saved in inspection history</summary>
      <dl className="device-data"><div><dt>Inspection ID</dt><dd className="mono" data-testid="inspection-id">{event.event_id}</dd></div>
        <div><dt>Ledger SHA-256</dt><dd className="mono">{event.sha256_hash ?? 'Unavailable'}</dd></div></dl>
    </details>
    <div className="actions stage-actions"><Next href="/get-started">Start new inspection</Next><Link className="secondary" href="/history">View history</Link>
      {historical ? <Link className="secondary" href="/technology">Explore technology</Link>
        : <Link className="secondary" href={'/history/' + event.event_id}>View detailed record <ArrowRight size={16}/></Link>}</div>
  </>
}

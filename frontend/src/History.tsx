import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'
import { request, type Decision, type Inspection } from './api'
import { decisions, executionStatus, hardwareName, label, source } from './inspection'
import { Link } from './navigation'

const pageSize = 20

export function History() {
  const [decision, setDecision] = useState<Decision | ''>('')
  const [offset, setOffset] = useState(0)
  const [page, setPage] = useState<{ items: Inspection[]; total: number }>()
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    const params = new URLSearchParams({ limit: String(pageSize), offset: String(offset), include_executions: 'true' })
    if (decision) params.set('decision', decision)
    void request<{ items: Inspection[]; total: number }>('/api/v1/events?' + params).then(next => {
      if (active) { setPage(next); setError('') }
    }).catch(failure => { if (active) setError(failure.message) })
    return () => { active = false }
  }, [offset, decision])
  const changePage = (next: number) => { setPage(undefined); setOffset(next) }
  return <>
    <div className="page-heading"><p className="eyebrow">Local audit ledger</p><h1>Inspection history</h1>
      <p>Browse saved decisions and controller outcomes.</p></div>
    <section className="panel">
      <div className="history-bar">
        <label>Decision<select value={decision} onChange={event => {
          if (event.target.value === decision) return
          setPage(undefined); setOffset(0); setDecision(event.target.value as Decision | '')
        }}><option value="">All decisions</option>
          {Object.entries(decisions).map(([key, [title]]) => <option key={key} value={key}>{title}</option>)}</select></label>
        <a className="secondary" href="/api/v1/export/csv" download title="Download up to 1,000 recent inspections"><Download size={16}/> Export CSV</a>
      </div>
      {error ? <p className="error" role="alert">{error}</p> : !page ? <p role="status">Loading inspection records…</p>
        : !page.items.length ? <p>No inspections match this view.</p> : <>
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Inspection records">
          <table role="table"><thead role="rowgroup"><tr role="row">{['Time', 'Source', 'Objects', 'Decision', 'Hardware', 'Model'].map(title =>
            <th scope="col" role="columnheader" key={title}>{title}</th>)}</tr></thead>
            <tbody role="rowgroup">{page.items.map(event => <tr role="row" key={event.event_id}>
              <td role="cell" data-label="Time"><Link className="text-link" href={'/history/' + event.event_id}>
                <time dateTime={event.created_at_utc}>{new Date(event.created_at_utc).toLocaleString()}</time></Link></td>
              <td role="cell" data-label="Source">{source(event)}</td>
              <td role="cell" data-label="Objects">{[...new Set(event.detections?.map(item => label(item.label)))].join(', ') || '—'}</td>
              <td role="cell" data-label="Decision"><span className={'pill ' + decisions[event.decision][1]}>{decisions[event.decision][0]}</span></td>
              <td role="cell" data-label="Hardware">{event.executions?.length ? event.executions.map(execution =>
                <div key={execution.command_id}>{hardwareName(execution.hardware_mode)}<small>{executionStatus(execution)}</small></div>)
                : event.hardware_mode ? <>{hardwareName(event.hardware_mode)}<small>{event.controller_result
                  ? label(event.controller_result).toLowerCase() : 'Unconfirmed'}</small></> : '—'}</td>
              <td role="cell" data-label="Model">{event.model_version ?? '—'}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <div className="history-bar pagination"><span>{offset + 1}–{offset + page.items.length} of {page.total}</span><div className="actions">
          <button className="secondary" disabled={offset === 0} onClick={() => changePage(offset - pageSize)}>Previous</button>
          <button className="secondary" disabled={offset + pageSize >= page.total} onClick={() => changePage(offset + pageSize)}>Next</button>
        </div></div>
      </>}
    </section>
  </>
}

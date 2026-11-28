import { StrictMode, useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowUpRight, Shield, WifiOff } from 'lucide-react'
import { APIError, request, validateActuation, type Execution, type Inspection, type ModelStatus } from './api'
import { GetStarted, Intake } from './Intake'
import { Analysis, DecisionPage, Progress, Report, eventRoute, useInspectionDetail } from './InspectionPages'
import { History } from './History'
import { Landing } from './Landing'
import { Link, Navigation, Next } from './navigation'
import { savePreview } from './previewStore'
import { Sorting, type Mode } from './Sorting'
import { Technology } from './Technology'
import { VirtualHardwareLab } from './VirtualHardwareLab'
import './style.css'
import './journey.css'

const resultPath = /^\/inspect\/([0-9a-f-]{36})\/(analysis|decision|sorting|report)$/
const recordPath = /^\/history\/([0-9a-f-]{36})$/
const techPaths = ['/technology', '/technology/hardware', '/technology/models', '/technology/architecture', '/documentation']

function useHealth() {
  const [health, setHealth] = useState<ModelStatus | null | undefined>(undefined)
  useEffect(() => {
    let mounted = true
    let timer: ReturnType<typeof setTimeout>
    async function poll() {
      const next = await request<ModelStatus>('/livez').catch(() => null)
      if (!mounted) return
      setHealth(next?.db_ready ? next : null)
      timer = setTimeout(poll, 1000)
    }
    void poll()
    return () => { mounted = false; clearTimeout(timer) }
  }, [])
  return health
}

function App() {
  const [path, setPath] = useState(window.location.pathname)
  const main = useRef<HTMLElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [selection, setSelection] = useState('hazard')
  const [preview, setPreview] = useState<{ id: string; file: File }>()
  const [inputBusy, setInputBusy] = useState(false)
  const inputPending = useRef(false)
  const [inputError, setInputError] = useState('')
  const [sortError, setSortError] = useState<{ id: string; message: string }>()
  const [sortingBusy, setSortingBusy] = useState(false)
  const sortPending = useRef(false)
  const [labBusy, setLabBusy] = useState(false)
  const [mode, setMode] = useState<Mode>(() => {
    const saved = sessionStorage.getItem('pyrogate-hardware-mode')
    return saved === 'connected' || saved === 'virtual' ? saved : 'automatic'
  })
  const [token, setToken] = useState('')
  const [boot, setBoot] = useState<string | null>(() => sessionStorage.getItem('pyrogate-virtual-boot'))
  const health = useHealth()
  const result = path.match(resultPath)
  const record = path.match(recordPath)
  const id = result?.[1] ?? record?.[1] ?? ''
  const stage = result?.[2] as 'analysis' | 'decision' | 'sorting' | 'report' | undefined
  const { detail, error, setDetail } = useInspectionDetail(id, stage === 'sorting' || stage === 'report' || Boolean(record))
  const input = path === '/inspect/upload' || path === '/inspect/scenario'
  const hardwarePage = path === '/technology/hardware'
  const landing = path === '/'
  const showLab = hardwarePage || stage === 'sorting' && Boolean(boot)
  const localFile = preview?.id === id ? preview?.file : undefined

  const setVirtualBoot = useCallback((next: string | null) => {
    if (next) sessionStorage.setItem('pyrogate-virtual-boot', next)
    else sessionStorage.removeItem('pyrogate-virtual-boot')
    setBoot(next)
  }, [])
  const clearMissingBoot = useCallback((missing: string) => {
    if (sessionStorage.getItem('pyrogate-virtual-boot') === missing) setVirtualBoot(null)
  }, [setVirtualBoot])

  useEffect(() => {
    const pop = () => { setPath(location.pathname); setInputError('') }
    window.addEventListener('popstate', pop)
    return () => window.removeEventListener('popstate', pop)
  }, [])
  useEffect(() => {
    main.current?.focus({ preventScroll: true })
    document.title = path === '/' ? 'PyroGate | Recycling intake safety' :
      (path.split('/').at(-1)?.replaceAll('-', ' ') || 'Inspection') + ' | PyroGate'
  }, [path])

  function navigate(next: string) {
    if (location.pathname === next && !location.hash) return
    history.pushState(null, '', next)
    setInputError('')
    setPath(next)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  async function inspect(value: string | File) {
    if (!health || inputPending.current) return
    inputPending.current = true
    setInputBusy(true)
    setInputError('')
    try {
      const data = new FormData()
      if (value instanceof File) data.append('image', value)
      const event = validateActuation(await request<Inspection>(
        typeof value === 'string' ? '/api/v1/scenarios' : '/api/v1/inspect', typeof value === 'string'
          ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ scenario: value }) }
          : { method: 'POST', body: data }
      ))
      if (value instanceof File) {
        setPreview({ id: event.event_id, file: value })
        await savePreview(event.event_id, value).catch(() => undefined)
      }
      if (location.pathname === path) navigate(eventRoute(event.event_id, 'analysis'))
    } catch (failure) {
      const message = failure instanceof Error ? failure.message : 'Inspection failed.'
      setInputError(message + (message.includes('connection') ? ' Check History before submitting again.' : ''))
    } finally { inputPending.current = false; setInputBusy(false) }
  }

  async function dispatch(separate: boolean) {
    if (!detail || !health || sortPending.current || labBusy) return
    sortPending.current = true
    setSortingBusy(true)
    setSortError(undefined)
    try {
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (token) headers['X-Operator-Token'] = token
      const executions = await request<Execution[]>('/api/v1/events/' + id + '/sorting', {
        method: 'POST', headers, body: JSON.stringify({
          mode: separate ? 'virtual' : mode, virtual_boot: boot, separate_simulation: separate,
        }),
      })
      const lab = executions.find(execution => execution.hardware_mode === 'LOCAL_VIRTUAL_LAB')
      setDetail(previous => previous?.inspection.event_id === id && previous.executions.length <= executions.length &&
        !previous.executions.some((execution, index) => execution.receipt && !executions[index]?.receipt)
        ? { ...previous, executions } : previous)
      if (lab) setVirtualBoot(lab.controller_boot_id)
    } catch (failure) {
      if (failure instanceof APIError && failure.status === 409 && boot && failure.message.includes('Open a current')) {
        setVirtualBoot(null)
      }
      setSortError({ id, message: failure instanceof Error ? failure.message : 'The command outcome is unconfirmed.' })
    } finally { sortPending.current = false; setSortingBusy(false) }
  }

  async function closeLab() {
    if (!boot) return
    await request('/api/v1/virtual/session/' + boot, { method: 'DELETE' })
    setVirtualBoot(null)
  }

  return <Navigation.Provider value={navigate}>
    <a className="skip-link" href="#main">Skip to content</a>
    <header className={'top ' + (landing ? 'top-dark' : '')}><div className="wrap top-content">
      <Link href="/" className="wordmark" aria-label="PyroGate home"><span className="mark"><Shield size={19}/></span>PyroGate</Link>
      <nav aria-label="Main navigation">
        <Link href="/get-started" aria-current={input || stage || path === '/get-started' ? 'page' : undefined}>Inspect</Link>
        <Link href="/history" aria-current={path.startsWith('/history') ? 'page' : undefined}>History</Link>
        <Link href="/technology" aria-current={techPaths.includes(path) ? 'page' : undefined}>Technology</Link>
      </nav>
    </div></header>
    <main id="main" tabIndex={-1} ref={main} className={landing ? undefined : 'wrap journey'}>
      {!landing && health === null && <div role="alert" className="notice offline"><WifiOff size={17}/> Local backend disconnected. Controller readings may be unavailable.</div>}
      {landing ? <Landing/> : path === '/get-started' ? <GetStarted model={health}/>
        : input ? <><Progress active="input"/><Intake key={path} upload={path === '/inspect/upload'} model={health ?? null}
          online={Boolean(health)} file={file} setFile={next => { setFile(next); setInputError('') }}
          selection={selection} setSelection={next => { setSelection(next); setInputError('') }}
          busy={inputBusy} error={inputError} inspect={value => void inspect(value)}/></>
        : result || record ? detail ? <>
          {stage && <Progress active={stage} event={detail.inspection}/>}
          {error && <p className="notice" role="status">Showing the last saved information. {error}</p>}
          {stage === 'analysis' ? <Analysis event={detail.inspection} localFile={localFile}/>
            : stage === 'decision' ? <DecisionPage event={detail.inspection}/>
            : stage === 'sorting' ? <Sorting detail={detail} mode={mode} onMode={next => {
              sessionStorage.setItem('pyrogate-hardware-mode', next); setMode(next)
            }} token={token} onToken={setToken}
              boot={boot} busy={sortingBusy || labBusy || !health} error={sortError?.id === id ? sortError?.message ?? '' : ''}
              onDispatch={separate => void dispatch(separate)}/>
            : <Report detail={detail} historical={Boolean(record)} localFile={localFile}/>}
        </> : <div className="page-heading"><h1>{error ? 'Inspection unavailable' : 'Loading inspection'}</h1>
          {error && <><p role="alert">{error}</p><Next href="/history">Open history</Next></>}</div>
        : path === '/history' ? <History/>
        : techPaths.includes(path) ? <Technology path={path} model={health ?? null} token={token} onToken={setToken}/>
        : <div className="page-heading"><h1>Page not found</h1><Next href="/">Back to PyroGate</Next></div>}
      {(showLab || boot) && <div hidden={!showLab}><VirtualHardwareLab bootId={boot} onOpen={setVirtualBoot} onClose={closeLab}
        onMissing={clearMissingBoot} onBusyChange={setLabBusy} compact={!hardwarePage} inspectionId={stage === 'sorting' ? id : undefined}/></div>}
      {stage === 'sorting' && detail && <div className="actions stage-actions">
        <Next href={eventRoute(id, 'report')}>{detail.executions.length ? 'View inspection report' : 'View report without sorting'}</Next>
        <Link className="secondary" href="/technology/hardware">Explore hardware</Link>
      </div>}
    </main>
    <footer className="footer wrap"><Link href="/documentation">Documentation <ArrowUpRight size={14}/></Link></footer>
  </Navigation.Provider>
}

createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)

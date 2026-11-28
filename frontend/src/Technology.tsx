import { ArrowRight, CircuitBoard, Database, Radio, ScanLine, ShieldCheck } from 'lucide-react'
import { ConnectedWokwi } from './ConnectedWokwi'
import { Link } from './navigation'
import { wokwi } from './Sorting'
import { label } from './inspection'
import type { ModelStatus } from './api'

const repo = 'https://github.com/SanTiwari07/PyroGate'
const areas = [
  { icon: ScanLine, name: 'Model performance', body: 'YOLOX-Nano runs locally with ONNX Runtime. Explore the active model, evaluated classes, and known misses.', href: '/technology/models' },
  { icon: CircuitBoard, name: 'Hardware lab', body: 'Explore the virtual ultrasonic sensor, ESP32 chute controls, E-stop, and independent Wokwi circuit.', href: '/technology/hardware' },
  { icon: Radio, name: 'System architecture', body: 'Follow the decision from FastAPI to the command broker, controller, and saved acknowledgement.', href: '/technology/architecture' },
]

export function Technology({ path, model, token, onToken }: {
  path: string; model: ModelStatus | null; token: string; onToken: (value: string) => void
}) {
  return <>
    <nav className="tech-nav" aria-label="Technology">
      {[[ '/technology', 'Overview'], ['/technology/models', 'Models'], ['/technology/hardware', 'Hardware'],
        ['/technology/architecture', 'Architecture'], ['/documentation', 'Documentation']].map(([url, label]) =>
        <Link key={url} href={url} aria-current={path === url ? 'page' : undefined}>{label}</Link>)}
    </nav>
    {path === '/technology' && <>
      <div className="page-heading"><p className="eyebrow">Engineering</p><h1>How PyroGate works</h1>
        <p>Explore the detection model, the safety rules, and the controller behind the demonstration.</p></div>
      <div className="tech-grid">{areas.map(({ icon: Icon, name, body, href }) =>
        <Link href={href} className="choice" key={href}><Icon size={24}/><h2>{name}</h2><p>{body}</p><ArrowRight size={18}/></Link>)}</div>
      <section className="panel prose"><h2><ShieldCheck size={23}/> Safety engine</h2>
        <p>Image quality is checked first. An eligible hazard takes priority over a clean detection. Uncertain predictions can trigger quarantine. Experimental uploads can only request quarantine or hold.</p>
        <h2><Database size={23}/> Auditability</h2><p>SQLite stores the inspection, deterministic decision, and its hash-linked record. Saved command receipts document the controller response. History exports up to 1,000 inspections as CSV.</p></section>
    </>}
    {path === '/technology/models' && <>
      <div className="page-heading"><p className="eyebrow">Model research</p><h1>Detector performance</h1>
        <p>The frozen seven-class YOLOX-Nano graph is experimental. The focused demonstration covers three classes.</p></div>
      <section className="panel prose">
        <h2>Local detector</h2><p>{model?.onnx_ready ? model.model_version : 'No local detector loaded'}</p>
        <p>Focused MVP classes · {(model?.mvp_classes ?? ['li_ion_cell', 'pouch_battery', 'metal_can']).map(label).join(', ')}</p>
        {model?.supported_classes?.length ? <p>Active model outputs · {model.supported_classes.map(label).join(', ')}</p> : null}
        {model?.deferred_classes?.length ? <p>Experimental or deferred classes · {model.deferred_classes.map(label).join(', ')}</p> : null}
        <p>A dedicated three-class model has yet to be trained. All actual detections remain visible. Unsupported hazards can be missed or mistaken for cans.</p>
        <h2>Historical validation and holdout</h2><p>Run 2 epoch 3 was frozen after validation. Its historical internal holdout measured 87.78% hazard localization recall and 22.80 ms CPU P95 on 796 images. Vape recall was 15.79% and powerbank recall was 20.00%.</p>
        <h2>External diagnostics and candidate benchmarks</h2><p>The earlier battery-only E2 model localized zero batteries in the 42-specimen CERBEA cylindrical terminal-view cohort. Subsequent seven-class focused diagnostics include terminal imagery and packaging challenges. In a separate pretrained comparison, the best measured candidate pair reached 2,674.75 ms CPU P95 against a 150 ms budget.</p>
        <h2>Qualification</h2><p>Fresh independent evaluation, representative mixed scenes, provenance and redistribution clearance remain open. The measured results describe the evaluated cohorts.</p>
        <div className="actions"><a className="secondary" href={repo + '/blob/main/ml/INDEPENDENT_EVALUATION.md'}>Evaluation evidence</a>
          <a className="secondary" href={repo + '/blob/main/ml/PRETRAINED_BENCHMARK.md'}>Candidate benchmarks</a></div>
      </section>
    </>}
    {path === '/technology/hardware' && <>
      <div className="page-heading"><p className="eyebrow">Hardware engineering</p><h1>Hardware lab</h1>
        <p>Use the backend-owned simulation locally or connect an ESP32 running the project firmware inside Wokwi.</p></div>
      <ConnectedWokwi token={token} setToken={onToken}/>
      <section className="panel prose"><h2>Standalone Wokwi</h2>
        <p>The public circuit runs independently using Serial Monitor. For live application commands, use the authenticated firmware and HTTPS relay setup.</p>
        <div className="actions"><a className="secondary" href={wokwi} target="_blank" rel="noreferrer">Open standalone Wokwi</a>
          <a className="secondary" href={repo + '/tree/main/wokwi/PyroGate#connected-wokwi-development'}>Connected setup</a></div></section>
    </>}
    {path === '/technology/architecture' && <>
      <div className="page-heading"><h1>System architecture</h1><p>Trace an inspection from input to persisted controller evidence.</p></div>
      <section className="panel prose">
        <ol className="architecture-flow">
          <li><h2>Intake</h2><p>FastAPI validates the image and checks sharpness. The local detector returns normalized bounding boxes, labels, scores, and measured latency.</p></li>
          <li><h2>Policy</h2><p>Deterministic rules select 0° quarantine, 90° hold, or 180° diagnostic recycling. The decision is recorded in SQLite before guided sorting.</p></li>
          <li><h2>Controller</h2><p>Connected firmware polls the authenticated HTTPS broker with its boot ID. The local lab uses a distinct backend controller. Both enforce command freshness, object presence for recycling, and E-stop behavior.</p></li>
          <li><h2>Report</h2><p>Receipts are correlated by command, sequence, and boot. Expired commands with no acknowledgement stay unconfirmed.</p></li>
        </ol>
        <h2>Physical bench</h2><p>Assembly and calibration, independent angle feedback, physical verification, and model qualification remain future work. Use inert objects for demonstrations.</p>
        <a className="text-link" href={repo + '/blob/main/planning/PHYSICAL_HARDWARE_DEPLOYMENT.md'}>Physical bench plan</a>
      </section>
    </>}
    {path === '/documentation' && <>
      <div className="page-heading"><h1>Documentation</h1><p>Run the prototype locally and explore the technical contracts.</p></div>
      <section className="panel prose"><h2>Local startup</h2><p>Run <code>.\start.ps1</code> from the repository root. After dependency setup, use <code>.\start.ps1 -Offline</code> for loopback-only operation. Set <code>PYROGATE_MODEL_DIR</code> before startup to load an authorized local graph.</p>
        <div className="actions"><a className="secondary" href="/docs" target="_blank" rel="noreferrer">FastAPI reference</a>
          <a className="secondary" href={repo + '/blob/main/README.md'}>Repository guide</a>
          <a className="secondary" href={repo + '/blob/main/planning/DEMO.md'}>Demonstration guide</a></div></section>
    </>}
  </>
}

import { useState } from 'react'
import { ArrowDown, ArrowRight, CircuitBoard, ScanLine, ShieldCheck } from 'lucide-react'
import { ChuteSchematic } from './DigitalTwin'
import { Link, Next } from './navigation'

const steps = [
  { icon: ScanLine, name: 'Detect', detail: 'The model checks a photo for visible batteries and other objects.' },
  { icon: ShieldCheck, name: 'Decide', detail: 'Safety rules check image quality and give possible hazards priority.' },
  { icon: CircuitBoard, name: 'Sort', detail: 'The controller moves the sorting gate and reports its position.' },
]

export function Landing() {
  const [angle, setAngle] = useState(90)
  return <>
    <section className="hero">
      <div className="wrap hero-grid">
        <div className="hero-copy">
          <h1>Spot batteries before compaction</h1>
          <p>Try a recycling intake demo that uses a photo to spot possible battery hazards and route them away from ordinary recycling.</p>
          <div className="actions"><Next href="/get-started">Get Started</Next><a className="secondary" href="#how-it-works">How It Works <ArrowDown size={16}/></a></div>
        </div>
        <figure className="hero-machine" aria-label="Interactive chute illustration">
          <figcaption><CircuitBoard size={16}/> Sorting gate preview</figcaption>
          <ChuteSchematic angle={angle}/>
          <div className="preview-controls" aria-label="Preview sorting positions">
            {([[0, 'Quarantine'], [90, 'Hold'], [180, 'Recycle']] as const).map(([position, title]) =>
              <button key={position} aria-pressed={angle === position} onClick={() => setAngle(position)}>{title}<span>{position}°</span></button>)}
          </div>
        </figure>
      </div>
    </section>
    <section className="wrap story" id="how-it-works">
      <div className="story-lead">
        <h2>Why batteries are a sorting risk</h2>
        <p>Lithium-ion batteries can catch fire when damaged or crushed. Checking items at intake gives sorting staff another chance to catch them.</p>
      </div>
      <div className="process" aria-label="From detection to sorting">
        {steps.map(({ icon: Icon, name, detail }) => <article key={name}><Icon size={23}/><h3>{name}</h3><p>{detail}</p></article>)}
      </div>
      <div className="story-end">
        <h2>Try it with a photo or a test scenario</h2>
        <Next href="/get-started">Get Started</Next>
      </div>
      <p className="story-technology">YOLOX-Nano runs through ONNX Runtime. Sorting runs in Wokwi or the local lab. <Link href="/technology">Explore the technology <ArrowRight size={15}/></Link></p>
    </section>
  </>
}

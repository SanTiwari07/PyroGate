import { useState } from 'react'
import { ArrowDown, ArrowRight, CircuitBoard, ScanLine, ShieldCheck } from 'lucide-react'
import { ChuteSchematic } from './DigitalTwin'
import { Link, Next } from './navigation'

const steps = [
  { icon: ScanLine, name: 'Detect', detail: 'Computer vision looks for visible batteries, containers, and other objects in an intake image.' },
  { icon: ShieldCheck, name: 'Decide', detail: 'A deterministic safety policy checks image quality and gives potential hazards priority.' },
  { icon: CircuitBoard, name: 'Sort', detail: 'A simulated controller receives the permitted route and reports what happened at the chute.' },
]

export function Landing() {
  const [angle, setAngle] = useState(90)
  return <>
    <section className="hero">
      <div className="wrap hero-grid">
        <div className="hero-copy">
          <p className="eyebrow"><span className="signal-light"/> Recycling intake safety</p>
          <h1>Catch battery hazards <em>before the crush.</em></h1>
          <p>PyroGate looks for visible battery hazards in waste images and shows how a safety controller can route them before compaction.</p>
          <div className="actions"><Next href="/get-started">Get Started</Next><a className="secondary" href="#how-it-works">How It Works <ArrowDown size={16}/></a></div>
        </div>
        <figure className="hero-machine" aria-label="Interactive chute illustration">
          <figcaption><span><CircuitBoard size={16}/> Sorting gate</span><span>Illustrated preview</span></figcaption>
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
        <p className="eyebrow">Why it matters</p>
        <h2>A battery can look like ordinary waste.</h2>
        <p>When a lithium-ion battery is crushed or damaged during sorting, it can start a fire. PyroGate demonstrates how an image and a conservative routing policy can help flag potential hazards earlier.</p>
      </div>
      <div className="process" aria-label="From detection to sorting">
        {steps.map(({ icon: Icon, name, detail }) => <article key={name}><Icon size={23}/><h3>{name}</h3><p>{detail}</p></article>)}
      </div>
      <div className="story-end">
        <div><h2>Try an inspection.</h2><p>Use your own image or follow a diagnostic scenario from intake to the final report.</p></div>
        <Next href="/get-started">Get Started</Next>
      </div>
      <p className="story-technology">Built with YOLOX-Nano, ONNX Runtime, and an ESP32 sorting controller. The demo can use connected Wokwi or a local hardware simulation. <Link href="/technology">Explore the technology <ArrowRight size={15}/></Link></p>
    </section>
  </>
}

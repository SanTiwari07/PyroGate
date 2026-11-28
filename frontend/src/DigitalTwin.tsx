import { CircuitBoard } from 'lucide-react'
import type { Inspection } from './api'

export function chuteRoute(angle: number) {
  const tone = angle === 0 ? 'quarantine' : angle === 180 ? 'recycle' : 'hold'
  const route = { quarantine: 'Quarantine', hold: 'Safe hold', recycle: 'Recycling' }[tone]
  return { tone, route }
}

export function ChuteSchematic({ angle, objectId, virtual = false }: { angle: number; objectId?: string; virtual?: boolean }) {
  const { tone, route } = chuteRoute(angle)
  const path = { quarantine: 'M240 40 V142 L149 219 V252', hold: 'M240 40 V137', recycle: 'M240 40 V142 L331 219 V252' }[tone]
  return <div className={'schematic ' + tone} data-testid={virtual ? 'virtual-chute' : 'chute'} data-angle={angle}>
      <svg viewBox="0 0 480 285" role="img" aria-label={route + ', servo ' + angle + ' degrees'}>
        <path d="M202 49h76v90l91 77v44h-76v-40l-53-48-53 48v40h-76v-44l91-77Z" fill="#f9faf8" stroke="#b4bdb0" strokeWidth="2"/>
        <path d="M240 53v96m0 0-91 75v36m91-111 91 75v36" fill="none" stroke="#c4cbc2" strokeDasharray="4 6" strokeWidth="1.5"/>
        <path className="route-line" d={path} fill="none" strokeWidth="2" strokeDasharray="3 5"/>
        <path d="M196 50h88M105 260h88m94 0h88" stroke="#455145" strokeWidth="3" strokeLinecap="round"/>
        {virtual && <g className="virtual-hold-bay">
          <rect x="205" y="105" width="70" height="39" rx="5"/>
          <text x="240" y="130" textAnchor="middle">HOLD BAY</text>
        </g>}
        <circle cx="240" cy="155" r="10" fill="#e8ebe6" stroke="#455145" strokeWidth="2"/>
        <g className="flap" style={{ transform: 'rotate(' + (angle - 90) / 2 + 'deg)' }}>
          <rect x="199" y="150" width="82" height="10" rx="5" fill="currentColor"/><circle cx="240" cy="155" r="3" fill="#fff"/>
        </g>
        {objectId && <g key={objectId} className="chute-object" style={{ offsetPath: 'path("' + path + '")' }}>
          <circle r="8" fill="currentColor" stroke="#fff" strokeWidth="2"/>
        </g>}
        <text x="240" y="26" textAnchor="middle">{virtual ? 'VIRTUAL HOPPER' : 'OBJECT INTAKE'}</text>
        <text x="149" y="279" textAnchor="middle" className="outlet-q">QUARANTINE</text>
        <text x="331" y="279" textAnchor="middle" className="outlet-r">RECYCLING</text>
      </svg>
    </div>
}

export function DigitalTwin({ event, offline }: { event: Inspection | null; offline: boolean }) {
  const angle = event?.servo_deg ?? 90
  const { tone, route } = chuteRoute(angle)
  return <section className="panel twin" aria-labelledby="twin-title">
    <div className="panel-head"><div><span className="eyebrow"><CircuitBoard size={15} /> Actuator view</span>
      <h2 id="twin-title">Chute Digital Twin</h2></div><span className="pill neutral">Simulation</span></div>
    <ChuteSchematic angle={angle} objectId={event?.top_class ? event.event_id : undefined}/>
    <div className="twin-readout"><span className={'pill ' + tone}><i/>{route}</span>
      <div><span className="eyebrow">Servo angle</span><strong className="mono">{angle}°</strong></div></div>
    <p className="muted">{offline ? 'Connection lost. Flap closed at 90°.' : 'The flap and route follow the backend decision.'}</p>
  </section>
}

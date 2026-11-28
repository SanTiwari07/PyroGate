/**
 * Shared PyroGate motion-graphics helpers for HTML/SVG scenes.
 * Keeps chute geometry, angle kinematics, colors, and lower-thirds 100% faithful to
 * frontend/src/DigitalTwin.tsx and frontend/src/journey.css.
 */
window.PyroGateMotion = {
  clamp01(v) { return Math.max(0, Math.min(1, v)); },
  easeOutCubic(t) { t = Math.max(0, Math.min(1, t)); return 1 - Math.pow(1 - t, 3); },
  easeInOutCubic(t) {
    t = Math.max(0, Math.min(1, t));
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  },
  lerp(a, b, t) { return a + (b - a) * t; },
  segmentProgress(t, start, end) {
    if (end <= start) return t >= end ? 1 : 0;
    return Math.max(0, Math.min(1, (t - start) / (end - start)));
  },
  /**
   * Builds the exact SVG chute schematic from DigitalTwin.tsx,
   * styled for light (#f7f5ef) or dark (#191e1b) PyroGate surfaces.
   */
  chuteSVG({ angle = 90, dark = true, virtual = false, objectProgress = null, routeMode = null } = {}) {
    const mode = routeMode || (angle <= 30 ? 'quarantine' : angle >= 150 ? 'recycle' : 'hold');
    const accent = dark
      ? (mode === 'quarantine' ? '#ff8b7f' : mode === 'recycle' ? '#a6db9f' : '#ffc693')
      : (mode === 'quarantine' ? '#8b2229' : mode === 'recycle' ? '#054d28' : '#694600');
    const bgFill = dark ? '#28362d' : '#f9faf8';
    const bgStroke = dark ? '#819987' : '#b4bdb0';
    const guideStroke = dark ? '#596d5d' : '#c4cbc2';
    const rimStroke = dark ? '#96a89a' : '#455145';
    const textFill = dark ? '#cad3c9' : '#425143';
    const qFill = dark ? '#f99687' : '#8b2229';
    const rFill = dark ? '#aad4a7' : '#054d28';
    const rot = (angle - 90) / 2;
    const pathD = mode === 'quarantine'
      ? 'M240 40 V142 L149 219 V252'
      : mode === 'recycle'
        ? 'M240 40 V142 L331 219 V252'
        : 'M240 40 V137';

    // Interpolate object position along pathD when objectProgress in [0,1]
    let objMarkup = '';
    if (objectProgress !== null && objectProgress >= 0 && objectProgress <= 1) {
      let cx = 240, cy = 40;
      if (mode === 'hold') {
        cy = 40 + (137 - 40) * objectProgress;
      } else {
        const tx = mode === 'quarantine' ? 149 : 331;
        if (objectProgress < 0.45) {
          cy = 40 + (142 - 40) * (objectProgress / 0.45);
        } else if (objectProgress < 0.85) {
          const k = (objectProgress - 0.45) / 0.40;
          cx = 240 + (tx - 240) * k;
          cy = 142 + (219 - 142) * k;
        } else {
          const k = (objectProgress - 0.85) / 0.15;
          cx = tx;
          cy = 219 + (252 - 219) * k;
        }
      }
      objMarkup = `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="9" fill="${accent}" stroke="#ffffff" stroke-width="2.5"/>`;
    }

    return `
      <svg viewBox="0 0 480 285" style="width:100%;height:100%;display:block;" role="img">
        <path d="M202 49h76v90l91 77v44h-76v-40l-53-48-53 48v40h-76v-44l91-77Z" fill="${bgFill}" stroke="${bgStroke}" stroke-width="2"/>
        <path d="M240 53v96m0 0-91 75v36m91-111 91 75v36" fill="none" stroke="${guideStroke}" stroke-dasharray="4 6" stroke-width="1.5"/>
        <path d="${pathD}" fill="none" stroke="${accent}" stroke-width="2.5" stroke-dasharray="4 5" opacity="0.85"/>
        <path d="M196 50h88M105 260h88m94 0h88" stroke="${rimStroke}" stroke-width="3" stroke-linecap="round"/>
        ${virtual ? `<g><rect x="205" y="105" width="70" height="39" rx="5" fill="none" stroke="${accent}" stroke-width="1.8" stroke-dasharray="3 4"/><text x="240" y="130" text-anchor="middle" fill="${textFill}" font-family="JetBrains Mono, Consolas, monospace" font-size="12" font-weight="700">HOLD BAY</text></g>` : ''}
        <circle cx="240" cy="155" r="10" fill="${dark ? '#1a211c' : '#e8ebe6'}" stroke="${rimStroke}" stroke-width="2"/>
        <g transform="rotate(${rot.toFixed(2)} 240 155)">
          <rect x="199" y="150" width="82" height="10" rx="5" fill="${accent}"/>
          <circle cx="240" cy="155" r="3" fill="#ffffff"/>
        </g>
        ${objMarkup}
        <text x="240" y="26" text-anchor="middle" fill="${textFill}" font-family="JetBrains Mono, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1">${virtual ? 'VIRTUAL HOPPER' : 'OBJECT INTAKE'}</text>
        <text x="149" y="279" text-anchor="middle" fill="${qFill}" font-family="JetBrains Mono, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1">QUARANTINE · 0°</text>
        <text x="331" y="279" text-anchor="middle" fill="${rFill}" font-family="JetBrains Mono, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1">RECYCLING · 180°</text>
      </svg>`;
  },
};

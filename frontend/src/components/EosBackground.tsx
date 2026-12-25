// EosBackground — Perspektivischer Gitterboden für das Eos-Theme
// Flacher Boden mit echter Perspektive:
//   - Längslinien laufen alle zum Fluchtpunkt in der Mitte des Horizonts
//   - Querlinie n liegt bei y = H / (1 + n · DZ)  →  vorderste Felder sind quadratisch,
//     nach hinten werden sie flacher (so sieht ein flacher Boden aus)
// Bewegung: Phase läuft von 0 bis 1, jede Reihe rückt dabei genau auf den Platz der
// vorderen Reihe → nahtlose Schleife. Bei "Bewegung reduzieren" steht der Boden still.

import { useEffect, useMemo, useRef } from 'react'

const W = 1600                       // ViewBox-Breite
const H = 420                        // ViewBox-Höhe (Horizont oben, Bildschirmrand unten)
const CELL = 100                     // Kantenlänge der vordersten Felder
const DZ = CELL / (H - CELL)         // Tiefenschritt pro Reihe
const MIN_Y = 10                     // Linien näher am Horizont werden nicht gezeichnet
const ROWS = Math.ceil((H / MIN_Y - 1) / DZ) + 1
const ROWS_PER_SECOND = 0.4          // Tempo der Vorwärtsbewegung
const CX = W / 2                     // Fluchtpunkt

function rowY(n: number): number {
  return H / (1 + n * DZ)
}

function EosBackground() {
  const rowsRef = useRef<SVGGElement>(null)

  // Genug Längslinien, damit der Boden bis MIN_Y unter dem Horizont die ganze Breite füllt
  const verticals = useMemo(() => {
    const n = Math.ceil((CX * H) / (CELL * MIN_Y))
    return Array.from({ length: 2 * n + 1 }, (_, i) => CX + (i - n) * CELL)
  }, [])

  useEffect(() => {
    const group = rowsRef.current
    if (!group) return
    const rects = Array.from(group.children) as SVGRectElement[]
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    let raf = 0
    const start = performance.now()

    // Alle Querlinien für eine Phase setzen
    const place = (phase: number) => {
      rects.forEach((rect, i) => {
        const y = rowY(i - phase)
        rect.setAttribute('y', y.toFixed(2))
        rect.style.opacity = y < MIN_Y ? '0' : '1'
      })
    }

    const tick = (now: number) => {
      const phase = (((now - start) / 1000) * ROWS_PER_SECOND) % 1
      place(phase)
      raf = requestAnimationFrame(tick)
    }

    // Startet oder stoppt je nach System-Einstellung, reagiert auf Änderungen
    const run = () => {
      cancelAnimationFrame(raf)
      if (media.matches) place(0)
      else raf = requestAnimationFrame(tick)
    }

    run()
    media.addEventListener('change', run)
    return () => {
      cancelAnimationFrame(raf)
      media.removeEventListener('change', run)
    }
  }, [])

  return (
    <div className="eos-bg" aria-hidden="true">
      <div className="eos-bg__sky" />
      <svg className="eos-bg__floor" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMin slice">
        <g stroke="rgba(110, 180, 255, 0.85)" strokeWidth={1.5}>
          {verticals.map((x) => (
            <line key={x} x1={CX} y1={0} x2={x} y2={H} vectorEffect="non-scaling-stroke" />
          ))}
        </g>
        <g ref={rowsRef} fill="rgba(110, 180, 255, 0.85)">
          {Array.from({ length: ROWS }, (_, i) => (
            <rect key={i} x={0} y={rowY(i)} width={W} height={1.5} />
          ))}
        </g>
      </svg>
      <div className="eos-bg__horizon" />
      <div className="eos-bg__fade" />
      <div className="eos-bg__vignette" />
    </div>
  )
}

export default EosBackground

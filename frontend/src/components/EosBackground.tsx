// EosBackground — Boden mit Horizont für das Eos-Theme (Eos 8, Variante C)
// Flacher Boden mit quadratischen Feldern in echter Perspektive, steht still.
// Ein Punkt (i, j) auf dem Boden: i Felder nach rechts (X), j Felder nach hinten (Y).
// Der Nullpunkt liegt unten links unter der Sidebar. Von dort laufen fünf Winkellinien
// in den Horizont, wie auf der Schneidematte: 45° ab 0, die anderen ab 2 und 4.

import { useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import { getSidebarWidth, subscribeSidebarWidth } from '../utils/sidebarWidth'

const HORIZON = 0.5                  // Höhe des Horizonts, 0.5 = Mitte
const CELL = 96 / 700                // Breite der vordersten Felder, Anteil der Bodenhöhe
const DEPTH = 0.12 / 700             // Tiefenschritt pro Reihe, gleicher Bezug
const MIN_Y = 5                      // Linien näher am Horizont werden nicht gezeichnet
const FULL_Y = 14                    // ab hier füllen die Längslinien die ganze Breite
const RAYS = [[75, 0, 4], [60, 0, 2], [45, 0, 0], [30, 2, 0], [15, 4, 0]] // Winkel, X, Y

// Alle Linien als ein Pfad: so sind sie überall gleich hell, auch an den Kreuzungen
function floorPath(w: number, h: number, sidebar: number): string {
  const cell = CELL * h
  const step = DEPTH * h
  const cx = w / 2
  // So weit links, dass auch die Linie ab X 4 noch unter der Sidebar beginnt
  const left = sidebar ? Math.min(0, sidebar - 4 * cell - 12) : 0
  const x = (i: number, j: number) => cx + (left + i * cell - cx) / (1 + j * step)
  const y = (j: number) => h / (1 + j * step)

  let d = ''
  for (let j = 0; y(j) >= MIN_Y; j++) d += `M0 ${y(j).toFixed(1)}H${w}`
  const reach = Math.ceil((w * h) / FULL_Y / cell)
  for (let i = -reach; i <= reach; i++) d += `M${cx} 0L${x(i, 0).toFixed(1)} ${h}`
  for (const [deg, i, j] of RAYS) {
    const vanish = cx + cell / step / Math.tan((deg * Math.PI) / 180)
    d += `M${x(i, j).toFixed(1)} ${y(j).toFixed(1)}L${vanish.toFixed(1)} 0`
  }
  return d
}

function windowSize() {
  return { w: window.innerWidth, h: window.innerHeight }
}

function EosBackground() {
  const [size, setSize] = useState(windowSize)
  const sidebar = useSyncExternalStore(subscribeSidebarWidth, getSidebarWidth)

  useEffect(() => {
    const update = () => setSize(windowSize())
    window.addEventListener('resize', update)
    return () => window.removeEventListener('resize', update)
  }, [])

  const floorHeight = Math.max(1, Math.round(size.h * (1 - HORIZON)))
  const path = useMemo(
    () => floorPath(size.w, floorHeight, sidebar),
    [size.w, floorHeight, sidebar]
  )

  return (
    <div className="eos-bg" aria-hidden="true">
      <div className="eos-bg__sky" style={{ bottom: floorHeight }} />
      <svg className="eos-bg__floor" width={size.w} height={floorHeight}>
        <path d={path} />
      </svg>
      <div className="eos-bg__horizon" style={{ bottom: floorHeight - 1 }} />
    </div>
  )
}

export default EosBackground

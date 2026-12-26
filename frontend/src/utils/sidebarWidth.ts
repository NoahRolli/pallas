// sidebarWidth — kleine Ablage für die aktuelle Breite der Sidebar in px
// Sidebar meldet ihre Breite, EosBackground richtet den Nullpunkt des Bodens danach aus.
// 0 = keine Sidebar sichtbar (Begrüssung, Login, Mindmaps)

let width = 0
const listeners = new Set<() => void>()

export function setSidebarWidth(next: number): void {
  if (next === width) return
  width = next
  listeners.forEach((notify) => notify())
}

export function getSidebarWidth(): number {
  return width
}

export function subscribeSidebarWidth(notify: () => void): () => void {
  listeners.add(notify)
  return () => { listeners.delete(notify) }
}

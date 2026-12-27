// useJournalLock — Hält die Oberfläche mit der Sperre im Backend gleich
//
// Das Journal bleibt auf diesem Gerät offen, bis es von Hand gesperrt wird
// oder die Freigabe im Backend abläuft (höchstens 12 Stunden).
// Ist es im Backend gesperrt, verschwinden auch hier alle Einträge:
// geprüft wird jede Minute und beim Zurückkehren zum Tab.

import { useEffect, useRef } from 'react'
import { get } from './useAPI'
import type { JournalStatus } from '../types/models'

const CHECK_INTERVAL_MS = 60 * 1000

interface UseJournalLockOptions {
  isUnlocked: boolean
  onLocked: () => void
}

function useJournalLock({ isUnlocked, onLocked }: UseJournalLockOptions) {
  // Ref, damit der Effekt nicht bei jedem Render neu startet
  const onLockedRef = useRef(onLocked)
  useEffect(() => { onLockedRef.current = onLocked }, [onLocked])

  useEffect(() => {
    if (!isUnlocked) return

    async function checkLock() {
      try {
        const status = await get<JournalStatus>('/api/journal/status')
        if (!status.is_unlocked) onLockedRef.current()
      } catch {
        // Server kurz nicht erreichbar — nächste Prüfung abwarten
      }
    }

    function handleVisibilityChange() {
      if (!document.hidden) checkLock()
    }

    const timer = setInterval(checkLock, CHECK_INTERVAL_MS)
    document.addEventListener('visibilitychange', handleVisibilityChange)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [isUnlocked])
}

export default useJournalLock

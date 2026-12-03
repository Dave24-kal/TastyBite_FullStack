import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { getOrderAlerts } from '../services/api'
import { OrderAlertsContext } from './orderAlertsContext'


const POLL_INTERVAL_MS = 15000
const MUTE_KEY = 'tastybite_alerts_muted'
const BASE_TITLE = document.title



// A short two-tone chime made with the Web Audio API (no sound file needed).
// Browsers only allow sound after the admin has clicked somewhere on the page.
function playChime() {
  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext
    const context = new AudioContext()
    ;[880, 1320].forEach((frequency, index) => {
      const oscillator = context.createOscillator()
      const gain = context.createGain()
      const start = context.currentTime + index * 0.18
      oscillator.type = 'sine'
      oscillator.frequency.value = frequency
      gain.gain.setValueAtTime(0.0001, start)
      gain.gain.exponentialRampToValueAtTime(0.3, start + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.35)
      oscillator.connect(gain).connect(context.destination)
      oscillator.start(start)
      oscillator.stop(start + 0.4)
    })
    setTimeout(() => context.close(), 1000)
  } catch {
    // No audio available: the pop-up and tab title still show the alert.
  }
}

/**
 * Checks for new orders every 15 seconds while the dashboard is open.
 * A new order plays a chime, shows a pop-up, and puts the pending count in
 * the browser tab title and on the sidebar.
 */
export function OrderAlertsProvider({ children }) {
  const [pendingOrders, setPendingOrders] = useState(null)
  const [toast, setToast] = useState(null)
  const [muted, setMuted] = useState(() => localStorage.getItem(MUTE_KEY) === 'true')
  const lastSeenId = useRef(null)
  const mutedRef = useRef(muted)

  const toggleMuted = useCallback(() => {
    setMuted((previous) => {
      const next = !previous
      mutedRef.current = next
      localStorage.setItem(MUTE_KEY, String(next))
      return next
    })
  }, [])

  const check = useCallback(async () => {
    let alerts

    try {
      alerts = await getOrderAlerts()
    } catch {
      return // try again at the next interval
    }

    setPendingOrders(alerts.pending_orders)

    const latest = alerts.latest_order_id ?? 0

    // The first check only records where we are; it doesn't alert.
    if (lastSeenId.current !== null && latest > lastSeenId.current) {
      const count = latest - lastSeenId.current
      setToast({ latestId: latest, count })
      if (!mutedRef.current) playChime()
    }

    lastSeenId.current = latest
  }, [])

  useEffect(() => {
    // Polling the server is synchronizing with an external system, which is
    // what effects are for; the state is only set once the response arrives.
    // oxlint-disable-next-line react/set-state-in-effect
    check()
    const timer = setInterval(check, POLL_INTERVAL_MS)

    // Check right away when the admin comes back to the tab.
    function onVisible() {
      if (document.visibilityState === 'visible') check()
    }
    document.addEventListener('visibilitychange', onVisible)

    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [check])

  useEffect(() => {
    document.title = pendingOrders ? `(${pendingOrders}) ${BASE_TITLE}` : BASE_TITLE
    return () => {
      document.title = BASE_TITLE
    }
  }, [pendingOrders])

  return (
    <OrderAlertsContext.Provider value={{ pendingOrders, muted, toggleMuted }}>
      {children}

      {toast && (
        <div className="order-toast" role="alert">
          <div>
            <strong>{toast.count === 1 ? 'New order!' : `${toast.count} new orders!`}</strong>
            <p>{toast.count === 1 ? `Order #${toast.latestId} is waiting for confirmation.` : 'They are waiting for confirmation.'}</p>
          </div>

          <div className="order-toast-actions">
            <Link
              to={toast.count === 1 ? `/orders/${toast.latestId}` : '/orders?status=pending'}
              className="edit-button"
              onClick={() => setToast(null)}
            >
              View
            </Link>
            <button className="link-button" onClick={() => setToast(null)}>
              Dismiss
            </button>
          </div>
        </div>
      )}
    </OrderAlertsContext.Provider>
  )
}

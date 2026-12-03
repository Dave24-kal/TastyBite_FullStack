import { createContext, useContext } from 'react'

export const OrderAlertsContext = createContext({
  pendingOrders: null,
  muted: false,
  toggleMuted: () => {},
})

/** Pending-order count and the sound on/off switch, for the sidebar and header. */
export function useOrderAlerts() {
  return useContext(OrderAlertsContext)
}

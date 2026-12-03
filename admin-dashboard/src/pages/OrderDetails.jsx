import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { assignRider, getActivity, getOrder, getRiders, resolveImageUrl, updateOrderStatus } from '../services/api'
const PAYMENT_LABELS = {
  cash_on_delivery: 'Cash on delivery',
}

function OrderDetails() {
  const { orderId } = useParams()

  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [newStatus, setNewStatus] = useState('')
  const [updating, setUpdating] = useState(false)
  const [updateError, setUpdateError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const [riders, setRiders] = useState([])
  const [riderChoice, setRiderChoice] = useState('')
  const [riderSaving, setRiderSaving] = useState(false)
  const [riderMessage, setRiderMessage] = useState('')
  const [riderError, setRiderError] = useState('')

  const [history, setHistory] = useState([])

  async function loadHistory() {
    try {
      const page = await getActivity({ entityType: 'order', entityId: orderId, pageSize: 50 })
      setHistory(page.items)
    } catch {
      setHistory([]) // the history is extra information; the page works without it
    }
  }

  useEffect(() => {
    getRiders()
      .then(setRiders)
      .catch(() => setRiders([]))
    loadHistory()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orderId])

  async function handleAssignRider() {
    setRiderSaving(true)
    setRiderError('')
    setRiderMessage('')

    try {
      const updated = await assignRider(order.id, riderChoice ? Number(riderChoice) : null)
      setOrder(updated)
      setRiderChoice(updated.rider ? String(updated.rider.id) : '')
      setRiderMessage(updated.rider ? `${updated.rider.full_name} is delivering this order.` : 'Rider unassigned.')
      loadHistory()
    } catch (err) {
      setRiderError(err.message)
    } finally {
      setRiderSaving(false)
    }
  }


  useEffect(() => {
    async function loadOrder() {
      try {
        const selectedOrder = await getOrder(orderId)

        setOrder(selectedOrder)
        setNewStatus(selectedOrder.status)
        setRiderChoice(selectedOrder.rider ? String(selectedOrder.rider.id) : '')
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadOrder()
  }, [orderId])

  const statusOptions = {
  pending: ['confirmed', 'cancelled'],
  confirmed: ['preparing', 'cancelled'],
  preparing: ['ready', 'cancelled'],
  ready: ['delivered'],
  delivered: [],
  cancelled: [],
}

async function handleStatusUpdate() {
  if (!newStatus || newStatus === order.status) {
    return
  }

  try {
    setUpdating(true)
    setUpdateError('')
    setSuccessMessage('')

    await updateOrderStatus(order.id, newStatus)

    setOrder((previousOrder) => ({
      ...previousOrder,
      status: newStatus,
    }))

    setSuccessMessage('Order status updated successfully!')
    loadHistory()
  } catch (err) {
    setUpdateError(err.message)
  } finally {
    setUpdating(false)
  }
}

  if (loading) {
    return <main className="dashboard-content">Loading order details...</main>
  }

  if (error) {
    return (
      <main className="dashboard-content">
        <p className="login-error">{error}</p>
        <Link to="/orders">Back to Orders</Link>
      </main>
    )
  }

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Order Details #{order.id}</h2>
        <p>Complete information about this customer order.</p>
      </div>

      <Link to="/orders" className="edit-button">
        ← Back to Orders
      </Link>

      <div className="order-details-grid">

        {/* Order Information */}
        <section className="order-detail-card">
          <h3>Order Information</h3>

          <p>
            <strong>Order ID:</strong> #{order.id}
          </p>

          <p>
            <strong>Order Date:</strong>{' '}
            {new Date(order.created_at).toLocaleString()}
          </p>

          <p>
            <strong>Status:</strong>{' '}
            {order.status.charAt(0).toUpperCase() + order.status.slice(1)}
          </p>

          <p>
            <strong>Total Amount:</strong> {order.total_amount} ETB
          </p>
        </section>

        {/* Customer Information */}
        <section className="order-detail-card">
          <h3>Customer Information</h3>

          <p>
            <strong>Name:</strong> {order.customer_name}
          </p>

          <p>
            <strong>Phone:</strong> {order.customer_phone}
          </p>

          <p>
            <strong>Delivery Address:</strong> {order.delivery_address}
          </p>

          <p>
            <strong>Payment:</strong> {PAYMENT_LABELS[order.payment_method] || order.payment_method || 'Cash on delivery'}
          </p>

          <p>
            <Link to={`/customers/${order.user_id}`} className="edit-button">
              View Customer
            </Link>
          </p>
        </section>

      </div>
      <section className="order-detail-card status-management">
  <h3>Manage Order Status</h3>

  <p>
    <strong>Current Status:</strong>
    <span className={`status-badge status-${order.status}`}>
      {order.status.charAt(0).toUpperCase() + order.status.slice(1)}
    </span>
  </p>

  {statusOptions[order.status].length > 0 ? (
    <div className="status-update-controls">
      <select
        value={newStatus}
        onChange={(e) => setNewStatus(e.target.value)}
      >
        <option value={order.status}>
          Keep Current Status
        </option>

        {statusOptions[order.status].map((status) => (
          <option key={status} value={status}>
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </option>
        ))}
      </select>

      <button
        className="status-update-button"
        onClick={handleStatusUpdate}
        disabled={updating || newStatus === order.status}
      >
        {updating ? 'Updating...' : 'Update Status'}
      </button>
    </div>
  ) : (
    <p>This order has reached its final status.</p>
  )}

  {updateError && (
    <p className="login-error">{updateError}</p>
  )}

  {successMessage && (
    <p className="status-success">{successMessage}</p>
  )}
</section>

      <section className="order-detail-card status-management">
        <h3>Delivery Rider</h3>

        {order.rider ? (
          <p>
            <strong>{order.rider.full_name}</strong> ·{' '}
            <a href={`tel:${order.rider.phone}`}>{order.rider.phone}</a>
          </p>
        ) : (
          <p className="muted-text">No rider assigned yet.</p>
        )}

        {['delivered', 'cancelled'].includes(order.status) ? (
          <p className="muted-text">This order is {order.status}; its rider can no longer be changed.</p>
        ) : (
          <div className="status-update-controls">
            <select value={riderChoice} onChange={(event) => setRiderChoice(event.target.value)}>
              <option value="">No rider</option>
              {riders
                .filter((rider) => rider.is_active || rider.id === order.rider?.id)
                .map((rider) => (
                  <option key={rider.id} value={rider.id} disabled={!rider.is_active}>
                    {rider.full_name}
                    {rider.current_orders > 0 ? ` (${rider.current_orders} in progress)` : ' (free)'}
                  </option>
                ))}
            </select>

            <button
              className="status-update-button"
              onClick={handleAssignRider}
              disabled={riderSaving || riderChoice === (order.rider ? String(order.rider.id) : '')}
            >
              {riderSaving ? 'Saving...' : order.rider ? 'Change Rider' : 'Assign Rider'}
            </button>
          </div>
        )}

        {riders.length === 0 && (
          <p className="muted-text">
            No riders yet. <Link to="/riders">Add riders</Link> to assign deliveries.
          </p>
        )}
        {riderError && <p className="login-error">{riderError}</p>}
        {riderMessage && <p className="status-success">{riderMessage}</p>}
      </section>

      {/* Ordered Food Items */}
      <section className="order-detail-card order-items-section">
        <h3>Ordered Food Items</h3>

        <table>
          <thead>
            <tr>
              <th>Food</th>
              <th>Quantity</th>
              <th>Unit Price</th>
              <th>Subtotal</th>
            </tr>
          </thead>

          <tbody>
            {order.items.map((item) => (
              <tr key={item.id}>
                <td>
                  <div className="order-food-info">
                    {item.food_image_url && (
                      <img
                        src={resolveImageUrl(item.food_image_url)}
                        alt={item.food_name}
                      />
                    )}
                    <span>{item.food_name}</span>
                  </div>
                </td>

                <td>{item.quantity}</td>

                <td>{Number(item.unit_price).toFixed(2)} ETB</td>

                <td>
                  {(Number(item.unit_price) * item.quantity).toFixed(2)} ETB
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="order-grand-total">
          <strong>Grand Total:</strong>
          <strong>{Number(order.total_amount).toFixed(2)} ETB</strong>
        </div>
      </section>

      <section className="order-detail-card">
        <h3>Order History</h3>
        <ul className="history-list">
          <li>
            <span>{new Date(order.created_at).toLocaleString()}</span>
            Placed by {order.customer_name}
          </li>
          {[...history].reverse().map((entry) => (
            <li key={entry.id}>
              <span>{new Date(entry.created_at).toLocaleString()}</span>
              {entry.details} <span className="muted-text">by {entry.admin_name}</span>
            </li>
          ))}
        </ul>
      </section>
    </main>
  )
}

export default OrderDetails
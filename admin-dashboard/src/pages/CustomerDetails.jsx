import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getCustomer, getOrders, setCustomerActive } from '../services/api'
import Pagination from '../components/Pagination'
import { formatDate, formatMoney } from '../utils/format'

const ORDERS_PAGE_SIZE = 10

const SIGN_IN_LABELS = {
  password: 'Email and password',
  google: 'Google',
  'google+password': 'Google, or email and password',
}

function CustomerDetails() {
  const { customerId } = useParams()

  const [customer, setCustomer] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [updating, setUpdating] = useState(false)

  const [orders, setOrders] = useState(null)
  const [ordersPage, setOrdersPage] = useState(1)
  const [ordersLoading, setOrdersLoading] = useState(true)
  const [ordersError, setOrdersError] = useState('')

  useEffect(() => {
    async function loadCustomer() {
      setLoading(true)
      try {
        setCustomer(await getCustomer(customerId))
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadCustomer()
  }, [customerId])

  useEffect(() => {
    // Ignore a slow response if the admin has already moved to another page.
    let cancelled = false

    getOrders({ userId: customerId, page: ordersPage, pageSize: ORDERS_PAGE_SIZE })
      .then((result) => {
        if (!cancelled) {
          setOrders(result)
          setOrdersError('')
        }
      })
      .catch((err) => {
        if (!cancelled) setOrdersError(err.message)
      })
      .finally(() => {
        if (!cancelled) setOrdersLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [customerId, ordersPage])

  function changeOrdersPage(page) {
    setOrdersLoading(true)
    setOrdersPage(page)
  }

  async function toggleActive() {
    const disabling = customer.is_active
    const message = disabling
      ? `Disable ${customer.full_name}'s account?\n\nThey will be signed out and won't be able to sign in or place orders until you enable it again. Their order history is kept.`
      : `Enable ${customer.full_name}'s account again?`

    if (!window.confirm(message)) return

    setUpdating(true)
    try {
      setCustomer(await setCustomerActive(customer.id, !disabling))
    } catch (err) {
      alert(err.message)
    } finally {
      setUpdating(false)
    }
  }

  if (loading) {
    return <main className="dashboard-content">Loading customer...</main>
  }

  if (error) {
    return (
      <main className="dashboard-content">
        <p className="login-error">{error}</p>
        <Link to="/customers" className="edit-button">← Back to Customers</Link>
      </main>
    )
  }

  return (
    <main className="dashboard-content">
      <Link to="/customers" className="back-link">← Back to Customers</Link>

      <div className="page-heading order-page-heading">
        <div>
          <h2>{customer.full_name}</h2>
          <p>Customer #{customer.id}</p>
        </div>

        <button
          className={customer.is_active ? 'delete-button' : 'status-update-button'}
          onClick={toggleActive}
          disabled={updating}
        >
          {updating ? 'Saving...' : customer.is_active ? 'Disable Account' : 'Enable Account'}
        </button>
      </div>

      {!customer.is_active && (
        <div className="login-error">
          This account is disabled. The customer can't sign in or place orders.
        </div>
      )}

      <div className="order-details-grid">
        <section className="order-detail-card">
          <h3>Contact</h3>
          <p><strong>Email:</strong> {customer.email}</p>
          <p><strong>Phone:</strong> {customer.phone || 'Not provided'}</p>
          <p><strong>Signs in with:</strong> {SIGN_IN_LABELS[customer.sign_in_method]}</p>
          <p><strong>Joined:</strong> {formatDate(customer.created_at)}</p>
          <p>
            <strong>Status:</strong>{' '}
            <span className={`availability-badge ${customer.is_active ? 'available' : 'unavailable'}`}>
              {customer.is_active ? 'Active' : 'Disabled'}
            </span>
          </p>
        </section>

        <section className="order-detail-card">
          <h3>Orders</h3>
          <p><strong>Total orders:</strong> {customer.order_count}</p>
          <p><strong>Total spent:</strong> {formatMoney(customer.total_spent)}</p>
          <p className="muted-text">(Cancelled orders are not counted in total spent.)</p>
          <p><strong>Last order:</strong> {formatDate(customer.last_order_at)}</p>
        </section>
      </div>

      <div className="recent-orders">
        <h2>Order History{orders ? ` (${orders.total})` : ''}</h2>

        {ordersError && <p className="login-error">Error: {ordersError}</p>}

        <table className={ordersLoading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Order ID</th>
              <th>Items</th>
              <th>Total</th>
              <th>Status</th>
              <th>Date</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {(orders?.items ?? []).map((order) => (
              <tr key={order.id}>
                <td>#{order.id}</td>
                <td>
                  {order.items
                    .map((item) => `${item.food_name} × ${item.quantity}`)
                    .join(', ')}
                </td>
                <td>{order.total_amount} ETB</td>
                <td>
                  <span className={`status-badge status-${order.status}`}>
                    {order.status.charAt(0).toUpperCase() + order.status.slice(1)}
                  </span>
                </td>
                <td>{new Date(order.created_at).toLocaleString()}</td>
                <td>
                  <Link to={`/orders/${order.id}`} className="edit-button">
                    View Details
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!ordersLoading && orders?.total === 0 && <p>This customer hasn't ordered yet.</p>}

        {orders && (
          <Pagination
            page={orders.page}
            pages={orders.pages}
            total={orders.total}
            pageSize={orders.page_size}
            disabled={ordersLoading}
            onPageChange={changeOrdersPage}
          />
        )}
      </div>
    </main>
  )
}

export default CustomerDetails

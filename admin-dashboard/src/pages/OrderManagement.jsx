import { Link, useSearchParams } from 'react-router-dom'
import { useCallback, useEffect, useState } from 'react'
import { getOrders } from '../services/api'
import Pagination from '../components/Pagination'
import useDebouncedValue from '../hooks/useDebouncedValue'

const PAGE_SIZE = 20

const STATUSES = ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'cancelled']

function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

function OrderManagement() {
  // Filters live in the URL (?page=2&status=pending&search=abebe), so the
  // browser Back button and "View Details" -> back keep your place.
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(searchParams.get('page')) || 1
  const statusFilter = searchParams.get('status') || 'all'
  const urlSearch = searchParams.get('search') || ''

  const [searchInput, setSearchInput] = useState(urlSearch)
  const debouncedSearch = useDebouncedValue(searchInput)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  function updateParams(changes) {
    const next = new URLSearchParams(searchParams)
    Object.entries(changes).forEach(([key, value]) => {
      if (value === undefined || value === '' || value === 'all' || (key === 'page' && value === 1)) {
        next.delete(key)
      } else {
        next.set(key, String(value))
      }
    })
    setSearchParams(next)
  }

  // Typing in the search box: apply after a short pause, back to page 1.
  useEffect(() => {
    if (debouncedSearch.trim() !== urlSearch) {
      updateParams({ search: debouncedSearch.trim(), page: 1 })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch])

  const loadOrders = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getOrders({
        page,
        pageSize: PAGE_SIZE,
        status: statusFilter,
        search: urlSearch,
      })

      // A filter change can leave us past the last page.
      if (page > result.pages) {
        updateParams({ page: result.pages })
        return
      }

      setData(result)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, statusFilter, urlSearch])

  useEffect(() => {
    loadOrders()
  }, [loadOrders])

  function clearFilters() {
    setSearchInput('')
    setSearchParams(new URLSearchParams())
  }

  const orders = data?.items ?? []
  const hasFilters = statusFilter !== 'all' || urlSearch !== ''

  return (
    <main className="dashboard-content">
      <div className="page-heading order-page-heading">
        <div>
          <h2>Order Management</h2>
          <p>View and manage customer orders.</p>
        </div>

        <button className="refresh-button" onClick={loadOrders} disabled={loading}>
          {loading ? 'Loading...' : 'Refresh Orders'}
        </button>
      </div>

      <div className="recent-orders">
        <h2>
          {hasFilters ? 'Matching Orders' : 'All Orders'}
          {data ? ` (${data.total})` : ''}
        </h2>

        {/* Search and filter controls */}
        <div className="order-filters">
          <input
            type="text"
            placeholder="Search by order ID, customer name or phone..."
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />

          <select
            value={statusFilter}
            onChange={(event) => updateParams({ status: event.target.value, page: 1 })}
          >
            <option value="all">All Statuses</option>
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {capitalize(status)}
              </option>
            ))}
          </select>

          <button className="clear-filter-button" onClick={clearFilters} disabled={!hasFilters}>
            Clear Filters
          </button>
        </div>

        {error && <p className="login-error">Error: {error}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Order ID</th>
              <th>Customer</th>
              <th>Phone</th>
              <th>Total Amount</th>
              <th>Status</th>
              <th>Order Date</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {orders.map((order) => (
              <tr key={order.id}>
                <td>#{order.id}</td>
                <td>
                  <Link to={`/customers/${order.user_id}`} className="table-link">
                    {order.customer_name}
                  </Link>
                </td>
                <td>{order.customer_phone}</td>
                <td>{order.total_amount} ETB</td>
                <td>
                  <span className={`status-badge status-${order.status}`}>
                    {capitalize(order.status)}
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

        {!loading && !error && orders.length === 0 && (
          <p>{hasFilters ? 'No matching orders found.' : 'No orders yet.'}</p>
        )}

        {data && (
          <Pagination
            page={data.page}
            pages={data.pages}
            total={data.total}
            pageSize={data.page_size}
            disabled={loading}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        )}
      </div>
    </main>
  )
}

export default OrderManagement

import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { getCustomers } from '../services/api'
import Pagination from '../components/Pagination'
import useDebouncedValue from '../hooks/useDebouncedValue'
import { formatDate, formatMoney } from '../utils/format'

const PAGE_SIZE = 20

const SIGN_IN_LABELS = {
  password: 'Email',
  google: 'Google',
  'google+password': 'Google + Email',
}

function Customers() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(searchParams.get('page')) || 1
  const status = searchParams.get('status') || 'all'
  const sort = searchParams.get('sort') || 'newest'
  const urlSearch = searchParams.get('search') || ''

  const [searchInput, setSearchInput] = useState(urlSearch)
  const debouncedSearch = useDebouncedValue(searchInput)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  function updateParams(changes) {
    const next = new URLSearchParams(searchParams)
    Object.entries(changes).forEach(([key, value]) => {
      if (
        value === undefined || value === '' || value === 'all' ||
        (key === 'sort' && value === 'newest') || (key === 'page' && value === 1)
      ) {
        next.delete(key)
      } else {
        next.set(key, String(value))
      }
    })
    setSearchParams(next)
  }

  useEffect(() => {
    if (debouncedSearch.trim() !== urlSearch) {
      updateParams({ search: debouncedSearch.trim(), page: 1 })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch])

  const loadCustomers = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getCustomers({ page, pageSize: PAGE_SIZE, search: urlSearch, status, sort })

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
  }, [page, urlSearch, status, sort])

  useEffect(() => {
    loadCustomers()
  }, [loadCustomers])

  function clearFilters() {
    setSearchInput('')
    setSearchParams(new URLSearchParams())
  }

  const customers = data?.items ?? []
  const hasFilters = urlSearch !== '' || status !== 'all' || sort !== 'newest'

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Customers</h2>
        <p>See who orders from you, and disable accounts when needed.</p>
      </div>

      <div className="recent-orders">
        <h2>
          {urlSearch || status !== 'all' ? 'Matching Customers' : 'All Customers'}
          {data ? ` (${data.total})` : ''}
        </h2>

        <div className="order-filters">
          <input
            type="text"
            placeholder="Search by name, email or phone..."
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />

          <select value={status} onChange={(event) => updateParams({ status: event.target.value, page: 1 })}>
            <option value="all">All Accounts</option>
            <option value="active">Active</option>
            <option value="disabled">Disabled</option>
          </select>

          <select value={sort} onChange={(event) => updateParams({ sort: event.target.value, page: 1 })}>
            <option value="newest">Newest first</option>
            <option value="most_orders">Most orders</option>
            <option value="top_spenders">Top spenders</option>
          </select>

          <button className="clear-filter-button" onClick={clearFilters} disabled={!hasFilters}>
            Clear Filters
          </button>
        </div>

        {error && <p className="login-error">Error: {error}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Customer</th>
              <th>Phone</th>
              <th>Sign-in</th>
              <th>Orders</th>
              <th>Total Spent</th>
              <th>Last Order</th>
              <th>Joined</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {customers.map((customer) => (
              <tr key={customer.id}>
                <td>
                  <strong>{customer.full_name}</strong>
                  <div className="muted-text">{customer.email}</div>
                </td>
                <td>{customer.phone || '—'}</td>
                <td>{SIGN_IN_LABELS[customer.sign_in_method]}</td>
                <td>{customer.order_count}</td>
                <td>{formatMoney(customer.total_spent)}</td>
                <td>{formatDate(customer.last_order_at)}</td>
                <td>{formatDate(customer.created_at)}</td>
                <td>
                  <span className={`availability-badge ${customer.is_active ? 'available' : 'unavailable'}`}>
                    {customer.is_active ? 'Active' : 'Disabled'}
                  </span>
                </td>
                <td>
                  <Link to={`/customers/${customer.id}`} className="edit-button">
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!loading && !error && customers.length === 0 && (
          <p>{hasFilters ? 'No matching customers found.' : 'No customers yet.'}</p>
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

export default Customers

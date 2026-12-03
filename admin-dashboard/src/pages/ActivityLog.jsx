import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { getActivity } from '../services/api'
import Pagination from '../components/Pagination'
import useDebouncedValue from '../hooks/useDebouncedValue'

const PAGE_SIZE = 30

const ENTITY_LABELS = {
  order: 'Orders',
  food: 'Foods',
  category: 'Categories',
  customer: 'Customers',
  review: 'Reviews',
  rider: 'Riders',
  admin: 'Administrators',
}

// Where an entry's "View" link goes (deleted foods/reviews have no page).
function entityLink(entry) {
  if (entry.entity_id == null) return null
  switch (entry.entity_type) {
    case 'order':
      return `/orders/${entry.entity_id}`
    case 'customer':
      return `/customers/${entry.entity_id}`
    case 'food':
      return entry.action === 'food.delete' ? null : `/foods/${entry.entity_id}/edit`
    default:
      return null
  }
}

function ActivityLog() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(searchParams.get('page')) || 1
  const entity = searchParams.get('entity') || 'all'
  const entityId = searchParams.get('id') || ''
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

  useEffect(() => {
    if (debouncedSearch.trim() !== urlSearch) {
      updateParams({ search: debouncedSearch.trim(), page: 1 })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch])

  const load = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getActivity({
        page,
        pageSize: PAGE_SIZE,
        entityType: entity,
        entityId: entityId || undefined,
        search: urlSearch,
      })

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
  }, [page, entity, entityId, urlSearch])

  useEffect(() => {
    load()
  }, [load])

  function clearFilters() {
    setSearchInput('')
    setSearchParams(new URLSearchParams())
  }

  const entries = data?.items ?? []
  const hasFilters = entity !== 'all' || entityId !== '' || urlSearch !== ''

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Activity Log</h2>
        <p>Every change made by an administrator: who did what, and when.</p>
      </div>

      <div className="recent-orders">
        <h2>
          {hasFilters ? 'Matching Activity' : 'All Activity'}
          {data ? ` (${data.total})` : ''}
        </h2>

        <div className="order-filters">
          <input
            type="text"
            placeholder="Search details, e.g. a food or customer name..."
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />

          <select
            value={entity}
            onChange={(event) => updateParams({ entity: event.target.value, id: undefined, page: 1 })}
          >
            <option value="all">Everything</option>
            {Object.entries(ENTITY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>

          <button className="clear-filter-button" onClick={clearFilters} disabled={!hasFilters}>
            Clear Filters
          </button>
        </div>

        {entityId && (
          <p className="muted-text">
            Showing only {ENTITY_LABELS[entity]?.toLowerCase() || 'item'} #{entityId}.
          </p>
        )}

        {error && <p className="login-error">Error: {error}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>When</th>
              <th>Administrator</th>
              <th>What</th>
              <th>Details</th>
              <th></th>
            </tr>
          </thead>

          <tbody>
            {entries.map((entry) => {
              const link = entityLink(entry)
              return (
                <tr key={entry.id}>
                  <td style={{ whiteSpace: 'nowrap' }}>{new Date(entry.created_at).toLocaleString()}</td>
                  <td>{entry.admin_name}</td>
                  <td>
                    {ENTITY_LABELS[entry.entity_type] || entry.entity_type}
                    {entry.entity_id != null && ` #${entry.entity_id}`}
                  </td>
                  <td>{entry.details}</td>
                  <td>{link && <Link to={link}>View</Link>}</td>
                </tr>
              )
            })}
          </tbody>
        </table>

        {!loading && !error && entries.length === 0 && (
          <p>{hasFilters ? 'No matching activity.' : 'Nothing has been changed yet.'}</p>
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

export default ActivityLog

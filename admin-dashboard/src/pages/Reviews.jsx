import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { deleteReview, getReviews } from '../services/api'
import Pagination from '../components/Pagination'
import useDebouncedValue from '../hooks/useDebouncedValue'
import { formatDate } from '../utils/format'

const PAGE_SIZE = 20

function Stars({ rating }) {
  return (
    <span title={`${rating} out of 5`} style={{ color: '#f59e0b', whiteSpace: 'nowrap' }}>
      {'★'.repeat(rating)}
      <span style={{ color: '#d1d5db' }}>{'★'.repeat(5 - rating)}</span>
    </span>
  )
}

function Reviews() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(searchParams.get('page')) || 1
  const rating = searchParams.get('rating') || 'all'
  const urlSearch = searchParams.get('search') || ''

  const [searchInput, setSearchInput] = useState(urlSearch)
  const debouncedSearch = useDebouncedValue(searchInput)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [deletingId, setDeletingId] = useState(null)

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

  const loadReviews = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getReviews({ page, pageSize: PAGE_SIZE, search: urlSearch, rating })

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
  }, [page, urlSearch, rating])

  useEffect(() => {
    loadReviews()
  }, [loadReviews])

  async function handleDelete(review) {
    const confirmed = window.confirm(
      `Delete ${review.reviewer_name}'s ${review.rating}-star review of "${review.food_name}"? This cannot be undone.`,
    )
    if (!confirmed) return

    setDeletingId(review.id)
    setError('')

    try {
      await deleteReview(review.id)
      await loadReviews()
    } catch (err) {
      setError(err.message)
    } finally {
      setDeletingId(null)
    }
  }

  function clearFilters() {
    setSearchInput('')
    setSearchParams(new URLSearchParams())
  }

  const reviews = data?.items ?? []
  const hasFilters = urlSearch !== '' || rating !== 'all'

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Reviews</h2>
        <p>Read what customers say about your meals, and remove inappropriate reviews.</p>
      </div>

      <div className="recent-orders">
        <h2>
          {hasFilters ? 'Matching Reviews' : 'All Reviews'}
          {data ? ` (${data.total})` : ''}
        </h2>

        <div className="order-filters">
          <input
            type="text"
            placeholder="Search by meal, customer or comment..."
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />

          <select value={rating} onChange={(event) => updateParams({ rating: event.target.value, page: 1 })}>
            <option value="all">All Ratings</option>
            {[5, 4, 3, 2, 1].map((stars) => (
              <option key={stars} value={stars}>
                {stars} {stars === 1 ? 'star' : 'stars'}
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
              <th>Meal</th>
              <th>Customer</th>
              <th>Rating</th>
              <th>Comment</th>
              <th>Date</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {reviews.map((review) => (
              <tr key={review.id}>
                <td>
                  <Link to={`/foods/${review.food_id}/edit`}>{review.food_name}</Link>
                </td>
                <td>
                  <Link to={`/customers/${review.user_id}`}>{review.reviewer_name}</Link>
                  <div className="muted-text">{review.reviewer_email}</div>
                </td>
                <td>
                  <Stars rating={review.rating} />
                </td>
                <td style={{ maxWidth: 360, whiteSpace: 'pre-wrap' }}>
                  {review.comment || <span className="muted-text">No comment</span>}
                </td>
                <td>{formatDate(review.updated_at)}</td>
                <td>
                  <button
                    className="delete-button"
                    onClick={() => handleDelete(review)}
                    disabled={deletingId === review.id}
                  >
                    {deletingId === review.id ? 'Deleting...' : 'Delete'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!loading && !error && reviews.length === 0 && (
          <p>{hasFilters ? 'No matching reviews found.' : 'No reviews yet.'}</p>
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

export default Reviews

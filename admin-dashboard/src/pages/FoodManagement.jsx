import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  deleteFood,
  getFoodCategories,
  getFoods,
  resolveImageUrl,
  setFoodSoldOut,
  updateFoodAvailability,
} from '../services/api'
import Pagination from '../components/Pagination'
import useDebouncedValue from '../hooks/useDebouncedValue'

const PAGE_SIZE = 20

function FoodManagement() {
  // Filters live in the URL so Edit -> back returns to the same page.
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(searchParams.get('page')) || 1
  const category = searchParams.get('category') || ''
  const availability = searchParams.get('available') || 'all'
  const urlSearch = searchParams.get('search') || ''

  const [searchInput, setSearchInput] = useState(urlSearch)
  const debouncedSearch = useDebouncedValue(searchInput)

  const [data, setData] = useState(null)
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyFoodId, setBusyFoodId] = useState(null)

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

  useEffect(() => {
    getFoodCategories()
      .then(setCategories)
      .catch(() => setCategories([])) // the filter is optional
  }, [])

  const loadFoods = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getFoods({
        page,
        pageSize: PAGE_SIZE,
        search: urlSearch,
        category,
        available: availability === 'all' ? undefined : availability === 'available',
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
  }, [page, urlSearch, category, availability])

  useEffect(() => {
    loadFoods()
  }, [loadFoods])

  async function handleAvailabilityChange(food) {
    setBusyFoodId(food.id)
    try {
      const updatedFood = await updateFoodAvailability(food.id, !food.is_available)

      setData((previous) => ({
        ...previous,
        items: previous.items.map((item) => (item.id === food.id ? updatedFood : item)),
      }))
    } catch (err) {
      alert(err.message)
    } finally {
      setBusyFoodId(null)
    }
  }

  async function handleSoldOutChange(food) {
    setBusyFoodId(food.id)
    try {
      const updatedFood = await setFoodSoldOut(food.id, !food.is_sold_out)

      setData((previous) => ({
        ...previous,
        items: previous.items.map((item) => (item.id === food.id ? updatedFood : item)),
      }))
    } catch (err) {
      alert(err.message)
    } finally {
      setBusyFoodId(null)
    }
  }

  async function handleDelete(food) {
    const confirmed = window.confirm(`Are you sure you want to delete "${food.name}"?`)
    if (!confirmed) return

    setBusyFoodId(food.id)
    try {
      await deleteFood(food.id)
      // Reload so the page stays full and the total stays right.
      await loadFoods()
    } catch (err) {
      alert(err.message)
    } finally {
      setBusyFoodId(null)
    }
  }

  function clearFilters() {
    setSearchInput('')
    setSearchParams(new URLSearchParams())
  }

  const foods = data?.items ?? []
  const hasFilters = urlSearch !== '' || category !== '' || availability !== 'all'

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Food Management</h2>
        <p>Manage the foods available in your restaurant.</p>
      </div>

      <Link to="/foods/add" className="add-food-button">
        + Add New Food
      </Link>

      <div className="recent-orders">
        <h2>
          {hasFilters ? 'Matching Foods' : 'All Foods'}
          {data ? ` (${data.total})` : ''}
        </h2>

        <div className="order-filters">
          <input
            type="text"
            placeholder="Search by name or category..."
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />

          <select
            value={category}
            onChange={(event) => updateParams({ category: event.target.value, page: 1 })}
          >
            <option value="">All Categories</option>
            {categories.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>

          <select
            value={availability}
            onChange={(event) => updateParams({ available: event.target.value, page: 1 })}
          >
            <option value="all">Available &amp; Unavailable</option>
            <option value="available">Available only</option>
            <option value="unavailable">Unavailable only</option>
          </select>

          <button className="clear-filter-button" onClick={clearFilters} disabled={!hasFilters}>
            Clear Filters
          </button>
        </div>

        {error && <p className="login-error">Error: {error}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Photo</th>
              <th>ID</th>
              <th>Food Name</th>
              <th>Category</th>
              <th>Price</th>
              <th>Rating</th>
              <th>Availability</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {foods.map((food) => (
              <tr key={food.id}>
                <td>
                  {food.image_url ? (
                    <img
                      className="food-thumbnail"
                      src={resolveImageUrl(food.image_url)}
                      alt={food.name}
                      loading="lazy"
                    />
                  ) : (
                    <div className="food-thumbnail food-thumbnail-empty">—</div>
                  )}
                </td>
                <td>{food.id}</td>
                <td>{food.name}</td>
                <td>{food.category}</td>
                <td>{food.price} ETB</td>
                <td>
                  {food.review_count > 0
                    ? `★ ${food.average_rating.toFixed(1)} (${food.review_count})`
                    : '—'}
                </td>
                <td>
                  <span
                    className={
                      food.is_available
                        ? 'availability-badge available'
                        : 'availability-badge unavailable'
                    }
                  >
                    {food.is_available ? 'Available' : 'Unavailable'}
                  </span>

                  <button
                    className="availability-button"
                    onClick={() => handleAvailabilityChange(food)}
                    disabled={busyFoodId === food.id}
                  >
                    {food.is_available ? 'Mark Unavailable' : 'Make Available'}
                  </button>

                  {food.is_available && (
                    <>
                      {food.is_sold_out && (
                        <span className="availability-badge sold-out" title="Back on sale automatically at midnight">
                          Sold out today
                        </span>
                      )}
                      <button
                        className="availability-button"
                        onClick={() => handleSoldOutChange(food)}
                        disabled={busyFoodId === food.id}
                        title={
                          food.is_sold_out
                            ? 'Customers can order it again right away'
                            : 'Customers see it but cannot order it until midnight'
                        }
                      >
                        {food.is_sold_out ? 'Back on Sale' : 'Sold Out Today'}
                      </button>
                    </>
                  )}
                </td>
                <td className="food-actions">
                  <Link to={`/foods/${food.id}/edit`} className="edit-button">
                    Edit
                  </Link>

                  <button
                    className="delete-button"
                    onClick={() => handleDelete(food)}
                    disabled={busyFoodId === food.id}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!loading && !error && foods.length === 0 && (
          <p>{hasFilters ? 'No matching foods found.' : 'No foods yet.'}</p>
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

export default FoodManagement

import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getCategorySummaries, renameCategory } from '../services/api'

function Categories() {
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  // The category being renamed and the name typed for it.
  const [editing, setEditing] = useState(null)
  const [newName, setNewName] = useState('')
  const [saving, setSaving] = useState(false)

  // Loading starts as true and reloads after a change happen in place, so
  // nothing is set before the request (no extra render when the page opens).
  const load = useCallback(async () => {
    try {
      setCategories(await getCategorySummaries())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    // Fetching from the server; state is only set when the response arrives.
    // oxlint-disable-next-line react/set-state-in-effect
    load()
  }, [load])

  function startRename(name) {
    setEditing(name)
    setNewName(name)
    setMessage('')
    setError('')
  }

  const target = newName.trim()
  const mergeInto = categories.find(
    (category) => category.name !== editing && category.name.toLowerCase() === target.toLowerCase(),
  )

  async function handleRename(event) {
    event.preventDefault()
    if (!target || target === editing) return

    if (
      mergeInto &&
      !window.confirm(`"${mergeInto.name}" already exists. Move all foods from "${editing}" into it?`)
    ) {
      return
    }

    setSaving(true)
    setError('')

    try {
      const result = await renameCategory(editing, target)
      setMessage(
        `${result.merged ? 'Merged' : 'Renamed'} "${editing}" → "${target}" ` +
          `(${result.updated_foods} ${result.updated_foods === 1 ? 'food' : 'foods'} updated).`,
      )
      setEditing(null)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Categories</h2>
        <p>
          Rename categories or merge duplicates (like &quot;Pizza&quot; and &quot;pizza&quot;). A category
          appears here once a food uses it; set a food&apos;s category when adding or editing it.
        </p>
      </div>

      <div className="recent-orders">
        <h2>All Categories ({categories.length})</h2>

        {error && <p className="login-error">Error: {error}</p>}
        {message && <p className="status-success">{message}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Category</th>
              <th>Foods</th>
              <th>Available</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {categories.map((category) => (
              <tr key={category.name}>
                <td>
                  {editing === category.name ? (
                    <form className="inline-form" onSubmit={handleRename}>
                      <input
                        autoFocus
                        value={newName}
                        onChange={(event) => setNewName(event.target.value)}
                        minLength={2}
                        maxLength={100}
                        aria-label={`New name for ${category.name}`}
                      />
                      <button
                        type="submit"
                        className="edit-button"
                        disabled={saving || target.length < 2 || target === editing}
                      >
                        {saving ? 'Saving...' : mergeInto ? 'Merge' : 'Save'}
                      </button>
                      <button type="button" className="link-button" onClick={() => setEditing(null)}>
                        Cancel
                      </button>
                      {mergeInto && (
                        <div className="muted-text">Will merge into existing &quot;{mergeInto.name}&quot;.</div>
                      )}
                    </form>
                  ) : (
                    <strong>{category.name}</strong>
                  )}
                </td>
                <td>
                  <Link to={`/foods?category=${encodeURIComponent(category.name)}`}>{category.food_count}</Link>
                </td>
                <td>{category.available_count}</td>
                <td>
                  {editing !== category.name && (
                    <button className="edit-button" onClick={() => startRename(category.name)}>
                      Rename / Merge
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!loading && !error && categories.length === 0 && <p>No categories yet. Add a food to create one.</p>}
      </div>
    </main>
  )
}

export default Categories

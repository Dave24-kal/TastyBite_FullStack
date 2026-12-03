import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { createRider, getRiders, updateRider } from '../services/api'

const PHONE_PATTERN = '(\\+251|0)?9\\d{8}'

function Riders() {
  const [riders, setRiders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [form, setForm] = useState({ fullName: '', phone: '' })
  const [adding, setAdding] = useState(false)

  const [editing, setEditing] = useState(null) // { id, fullName, phone }
  const [busyId, setBusyId] = useState(null)

  // Loading starts as true and reloads after a change happen in place, so
  // nothing is set before the request (no extra render when the page opens).
  const load = useCallback(async () => {
    try {
      setRiders(await getRiders())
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

  async function handleAdd(event) {
    event.preventDefault()
    setAdding(true)
    setError('')
    setMessage('')

    try {
      const rider = await createRider(form.fullName.trim(), form.phone.trim())
      setMessage(`${rider.full_name} was added.`)
      setForm({ fullName: '', phone: '' })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setAdding(false)
    }
  }

  async function save(riderId, changes, successMessage) {
    setBusyId(riderId)
    setError('')
    setMessage('')

    try {
      await updateRider(riderId, changes)
      setMessage(successMessage)
      setEditing(null)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  function handleToggleActive(rider) {
    if (
      rider.is_active &&
      rider.current_orders > 0 &&
      !window.confirm(
        `${rider.full_name} has ${rider.current_orders} order(s) in progress. Deactivate anyway? ` +
          'Those orders keep this rider until you reassign them.',
      )
    ) {
      return
    }

    save(
      rider.id,
      { is_active: !rider.is_active },
      `${rider.full_name} ${rider.is_active ? 'deactivated' : 're-activated'}.`,
    )
  }

  function handleSaveEdit(event) {
    event.preventDefault()
    save(
      editing.id,
      { full_name: editing.fullName.trim(), phone: editing.phone.trim() },
      'Rider details saved.',
    )
  }

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Riders</h2>
        <p>Your delivery riders. Assign them to orders from an order&apos;s details page.</p>
      </div>

      <section className="order-detail-card">
        <h3>Add a Rider</h3>

        <form className="inline-form" onSubmit={handleAdd}>
          <input
            placeholder="Full name"
            value={form.fullName}
            onChange={(event) => setForm({ ...form, fullName: event.target.value })}
            minLength={3}
            maxLength={100}
            required
          />
          <input
            placeholder="Phone (09XXXXXXXX)"
            value={form.phone}
            onChange={(event) => setForm({ ...form, phone: event.target.value })}
            pattern={PHONE_PATTERN}
            title="Ethiopian mobile number: 09XXXXXXXX or +2519XXXXXXXX"
            required
          />
          <button type="submit" className="status-update-button" disabled={adding}>
            {adding ? 'Adding...' : 'Add Rider'}
          </button>
        </form>
      </section>

      <div className="recent-orders">
        <h2>All Riders ({riders.length})</h2>

        {error && <p className="login-error">Error: {error}</p>}
        {message && <p className="status-success">{message}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Name</th>
              <th>Phone</th>
              <th>Current Orders</th>
              <th>Delivered</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {riders.map((rider) =>
              editing?.id === rider.id ? (
                <tr key={rider.id}>
                  <td colSpan={6}>
                    <form className="inline-form" onSubmit={handleSaveEdit}>
                      <input
                        value={editing.fullName}
                        onChange={(event) => setEditing({ ...editing, fullName: event.target.value })}
                        minLength={3}
                        maxLength={100}
                        required
                        aria-label="Full name"
                      />
                      <input
                        value={editing.phone}
                        onChange={(event) => setEditing({ ...editing, phone: event.target.value })}
                        pattern={PHONE_PATTERN}
                        required
                        aria-label="Phone"
                      />
                      <button type="submit" className="edit-button" disabled={busyId === rider.id}>
                        Save
                      </button>
                      <button type="button" className="link-button" onClick={() => setEditing(null)}>
                        Cancel
                      </button>
                    </form>
                  </td>
                </tr>
              ) : (
                <tr key={rider.id}>
                  <td>
                    <strong>{rider.full_name}</strong>
                  </td>
                  <td>
                    <a href={`tel:${rider.phone}`}>{rider.phone}</a>
                  </td>
                  <td>{rider.current_orders}</td>
                  <td>{rider.delivered_orders}</td>
                  <td>
                    <span className={`availability-badge ${rider.is_active ? 'available' : 'unavailable'}`}>
                      {rider.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="food-actions">
                    <button
                      className="edit-button"
                      onClick={() => setEditing({ id: rider.id, fullName: rider.full_name, phone: rider.phone })}
                    >
                      Edit
                    </button>
                    <button
                      className={rider.is_active ? 'delete-button' : 'availability-button'}
                      onClick={() => handleToggleActive(rider)}
                      disabled={busyId === rider.id}
                    >
                      {rider.is_active ? 'Deactivate' : 'Re-activate'}
                    </button>
                    <Link to={`/activity?entity=rider&id=${rider.id}`} className="link-button">
                      History
                    </Link>
                  </td>
                </tr>
              ),
            )}
          </tbody>
        </table>

        {!loading && !error && riders.length === 0 && <p>No riders yet. Add your first rider above.</p>}
      </div>
    </main>
  )
}

export default Riders

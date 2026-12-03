import { useCallback, useEffect, useState } from 'react'
import { addAdmin, getAdmins, updateAdmin } from '../services/api'
import { formatDate } from '../utils/format'

const EMPTY_FORM = { email: '', fullName: '', password: '' }

function Admins() {
  const [admins, setAdmins] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [form, setForm] = useState(EMPTY_FORM)
  const [adding, setAdding] = useState(false)
  const [busyId, setBusyId] = useState(null)

  // Loading starts as true and reloads after a change happen in place, so
  // nothing is set before the request (no extra render when the page opens).
  const load = useCallback(async () => {
    try {
      setAdmins(await getAdmins())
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
      const admin = await addAdmin({
        email: form.email.trim(),
        fullName: form.fullName.trim(),
        password: form.password,
      })
      setMessage(`${admin.full_name} (${admin.email}) is now an administrator.`)
      setForm(EMPTY_FORM)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setAdding(false)
    }
  }

  async function change(admin, changes, confirmText, successText) {
    if (!window.confirm(confirmText)) return

    setBusyId(admin.id)
    setError('')
    setMessage('')

    try {
      await updateAdmin(admin.id, changes)
      setMessage(successText)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Administrators</h2>
        <p>People who can sign in to this dashboard.</p>
      </div>

      <section className="order-detail-card">
        <h3>Add an Administrator</h3>
        <p className="muted-text">
          If the email already has a TastyBite account, it is made an administrator and keeps its
          password. Otherwise, enter a name and a starting password (8+ characters with upper and
          lower case, a number and a symbol) and share it with them privately.
        </p>

        <form className="inline-form" onSubmit={handleAdd}>
          <input
            type="email"
            placeholder="Email"
            value={form.email}
            onChange={(event) => setForm({ ...form, email: event.target.value })}
            required
          />
          <input
            placeholder="Full name (new accounts)"
            value={form.fullName}
            onChange={(event) => setForm({ ...form, fullName: event.target.value })}
            minLength={3}
            maxLength={100}
          />
          <input
            type="password"
            placeholder="Password (new accounts)"
            value={form.password}
            onChange={(event) => setForm({ ...form, password: event.target.value })}
            minLength={8}
            autoComplete="new-password"
          />
          <button type="submit" className="status-update-button" disabled={adding}>
            {adding ? 'Adding...' : 'Add Administrator'}
          </button>
        </form>
      </section>

      <div className="recent-orders">
        <h2>All Administrators ({admins.length})</h2>

        {error && <p className="login-error">Error: {error}</p>}
        {message && <p className="status-success">{message}</p>}

        <table className={loading ? 'table-loading' : undefined}>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Since</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {admins.map((admin) => (
              <tr key={admin.id}>
                <td>
                  <strong>{admin.full_name}</strong>
                  {admin.is_you && <span className="muted-text"> (you)</span>}
                </td>
                <td>{admin.email}</td>
                <td>{formatDate(admin.created_at)}</td>
                <td>
                  <span className={`availability-badge ${admin.is_active ? 'available' : 'unavailable'}`}>
                    {admin.is_active ? 'Active' : 'Disabled'}
                  </span>
                </td>
                <td className="food-actions">
                  {admin.is_you ? (
                    <span className="muted-text">—</span>
                  ) : (
                    <>
                      <button
                        className={admin.is_active ? 'delete-button' : 'availability-button'}
                        disabled={busyId === admin.id}
                        onClick={() =>
                          change(
                            admin,
                            { is_active: !admin.is_active },
                            admin.is_active
                              ? `Disable ${admin.full_name}? They will be signed out and can't sign in.`
                              : `Re-enable ${admin.full_name}?`,
                            `${admin.full_name} ${admin.is_active ? 'disabled' : 're-enabled'}.`,
                          )
                        }
                      >
                        {admin.is_active ? 'Disable' : 'Re-enable'}
                      </button>
                      <button
                        className="link-button"
                        disabled={busyId === admin.id}
                        onClick={() =>
                          change(
                            admin,
                            { remove_admin: true },
                            `Remove administrator access from ${admin.full_name}? Their account becomes a regular customer account.`,
                            `${admin.full_name} is no longer an administrator.`,
                          )
                        }
                      >
                        Remove admin
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  )
}

export default Admins

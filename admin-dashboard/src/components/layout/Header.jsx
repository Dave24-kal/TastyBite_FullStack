import { useLocation, useNavigate } from 'react-router-dom'
import { useOrderAlerts } from '../orderAlertsContext'


// Title shown in the top bar for each section (matched by path prefix).
const SECTION_TITLES = [
  ['/foods', 'Food Management'],
  ['/orders', 'Order Management'],
  ['/customers', 'Customers'],
  ['/reviews', 'Reviews'],
  ['/categories', 'Categories'],
  ['/riders', 'Riders'],
  ['/reports', 'Reports'],
  ['/activity', 'Activity Log'],
  ['/admins', 'Administrators'],
]

function sectionTitle(pathname) {
  const match = SECTION_TITLES.find(([prefix]) => pathname.startsWith(prefix))
  return match ? match[1] : 'Dashboard'
}

function Header() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const { muted, toggleMuted } = useOrderAlerts()


  // Get the logged-in administrator
  const savedUser = sessionStorage.getItem('admin_user')
  const admin = savedUser ? JSON.parse(savedUser) : null

  // Logout function
  function handleLogout() {
    sessionStorage.removeItem('admin_token')
    sessionStorage.removeItem('admin_user')

    navigate('/login', { replace: true })
  }

  return (
    <header className="top-header">
      <div>
        <h3>{sectionTitle(pathname)}</h3>
        <p>Welcome back, {admin?.full_name || 'Administrator'}!</p>
      </div>

      <div className="admin-profile">
        <button
          className="secondary-button"
          onClick={toggleMuted}
          title="Play a sound when a new order arrives"
        >
          {muted ? '🔕 Order sound off' : '🔔 Order sound on'}
        </button>

        <div className="admin-avatar">
          {admin?.full_name?.charAt(0).toUpperCase() || 'A'}
        </div>

        <div className="admin-info">
          <strong>{admin?.full_name || 'Administrator'}</strong>
          <span>Admin</span>
        </div>

        <button className="logout-button" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </header>
  )
}

export default Header
import { NavLink } from 'react-router-dom'
import { useOrderAlerts } from '../orderAlertsContext'

function Sidebar() {
  const { pendingOrders } = useOrderAlerts()

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <h2>TastyBite</h2>
        <span>ADMIN PANEL</span>
      </div>

      <nav className="sidebar-nav">
        <p className="nav-heading">MENU</p>

        <NavLink to="/" end className="nav-link">
          Overview
        </NavLink>

        <NavLink to="/orders" className="nav-link">
          <span>Order Management</span>
          {pendingOrders > 0 && (
            <span className="nav-badge" title={`${pendingOrders} pending`}>
              {pendingOrders}
            </span>
          )}
        </NavLink>

        <NavLink to="/foods" className="nav-link">
          Food Management
        </NavLink>

        <NavLink to="/categories" className="nav-link">
          Categories
        </NavLink>

        <NavLink to="/customers" className="nav-link">
          Customers
        </NavLink>

        <NavLink to="/reviews" className="nav-link">
          Reviews
        </NavLink>

        <NavLink to="/riders" className="nav-link">
          Riders
        </NavLink>

        <p className="nav-heading">INSIGHTS</p>

        <NavLink to="/reports" className="nav-link">
          Reports
        </NavLink>

        <NavLink to="/activity" className="nav-link">
          Activity Log
        </NavLink>

        <p className="nav-heading">SETTINGS</p>

        <NavLink to="/admins" className="nav-link">
          Administrators
        </NavLink>
      </nav>
    </aside>
  )
}

export default Sidebar

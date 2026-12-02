import { NavLink } from 'react-router-dom'

function Sidebar() {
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

  <NavLink to="/foods" className="nav-link">
    Food Management
  </NavLink>
  <NavLink to="/orders" className="nav-link">
  <span>Order Management</span>
</NavLink>

  <NavLink to="/customers" className="nav-link">
    Customers
  </NavLink>

  <NavLink to="/reviews" className="nav-link">
    Reviews
  </NavLink>
</nav>
    </aside>
  )
}

export default Sidebar
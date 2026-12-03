import { BrowserRouter, Routes, Route, Outlet } from 'react-router-dom'

import './App.css'

import Sidebar from './components/layout/Sidebar'
import Header from './components/layout/Header'
import Dashboard from './pages/Dashboard'
import FoodManagement from './pages/FoodManagement'
import AddFood from './pages/AddFood'
import AdminLogin from './pages/AdminLogin'
import ProtectedRoute from './components/ProtectedRoute'
import EditFood from './pages/EditFood'
import OrderManagement from './pages/OrderManagement'
import OrderDetails from './pages/OrderDetails'
import Customers from './pages/Customers'
import CustomerDetails from './pages/CustomerDetails'
import Reviews from './pages/Reviews'
import Categories from './pages/Categories'
import Riders from './pages/Riders'
import Reports from './pages/Reports'
import ActivityLog from './pages/ActivityLog'
import Admins from './pages/Admins'
import { OrderAlertsProvider } from './components/OrderAlerts'


function AdminLayout() {
  return (
    <OrderAlertsProvider>
      <div className="app-layout">
        <Sidebar />

        <div className="main-area">
          <Header />
          <Outlet />
        </div>
      </div>
    </OrderAlertsProvider>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public login page */}
        <Route path="/login" element={<AdminLogin />} />

        {/* Protected administrator pages */}
        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<AdminLayout />}>
            <Route index element={<Dashboard />} />
            <Route path="foods" element={<FoodManagement />} />
            <Route path="foods/add" element={<AddFood />} />
            <Route path="orders" element={<OrderManagement />} />
            <Route path="orders/:orderId" element={<OrderDetails />} />
            <Route path="foods/:foodId/edit" element={<EditFood />} />
            <Route path="customers" element={<Customers />} />
            <Route path="customers/:customerId" element={<CustomerDetails />} />
            <Route path="reviews" element={<Reviews />} />
            <Route path="categories" element={<Categories />} />
            <Route path="riders" element={<Riders />} />
            <Route path="reports" element={<Reports />} />
            <Route path="activity" element={<ActivityLog />} />
            <Route path="admins" element={<Admins />} />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
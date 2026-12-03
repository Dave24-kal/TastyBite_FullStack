// Set VITE_API_BASE_URL in admin-dashboard/.env for a deployed backend.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

// ---------------------------------------------------------------------------
// Shared request helper
// ---------------------------------------------------------------------------

function getToken() {
  const token = sessionStorage.getItem('admin_token')

  if (!token) {
    throw new Error('Please sign in as an administrator.')
  }

  return token
}

// Turn a FastAPI error body into one readable message.
function errorMessage(data, fallback) {
  if (Array.isArray(data?.detail)) {
    return data.detail
      .map((error) => String(error.msg || '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join(', ')
  }

  return data?.detail || fallback
}

// Build "?a=1&b=x" from an object, skipping empty values.
function queryString(params = {}) {
  const query = new URLSearchParams()

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, String(value))
    }
  })

  const text = query.toString()
  return text ? `?${text}` : ''
}

async function request(path, { method = 'GET', body, formData, auth = true, fallbackError } = {}) {
  const headers = {}

  if (auth) {
    headers.Authorization = `Bearer ${getToken()}`
  }

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  let response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: formData ?? (body !== undefined ? JSON.stringify(body) : undefined),
    })
  } catch {
    throw new Error('Could not reach the server. Is the backend running?')
  }

  if (response.status === 401 && auth) {
    // Token expired or invalid: send the admin back to the login page.
    sessionStorage.removeItem('admin_token')
    sessionStorage.removeItem('admin_user')
    window.location.assign('/login')
    throw new Error('Your session has expired. Please sign in again.')
  }

  const text = await response.text()
  let data = null

  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    throw new Error(errorMessage(data, fallbackError || `Request failed (${response.status}).`))
  }

  return data
}

/**
 * Image URLs from our own uploads are stored as paths ("/uploads/foods/x.jpg")
 * so they work from any address; prefix them with the API address to display.
 */
export function resolveImageUrl(url) {
  if (!url) return ''
  return url.startsWith('/') ? `${API_BASE_URL}${url}` : url
}

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

export async function adminLogin(email, password) {
  const data = await request('/auth/login', {
    method: 'POST',
    auth: false,
    body: { email, password },
    fallbackError: 'Login failed',
  })

  if (data.user.role !== 'admin') {
    throw new Error('Access denied. Administrator account required.')
  }

  sessionStorage.setItem('admin_token', data.access_token)
  sessionStorage.setItem('admin_user', JSON.stringify(data.user))

  return data.user
}

// ---------------------------------------------------------------------------
// Foods
// ---------------------------------------------------------------------------

/**
 * One page of foods. Returns { items, total, page, page_size, pages }.
 * Filters: search (name/category), category, available (true/false).
 */
export function getFoods({ page = 1, pageSize = 20, search, category, available } = {}) {
  return request(
    `/foods/admin/all${queryString({ page, page_size: pageSize, search, category, available })}`,
    { fallbackError: 'Failed to fetch foods.' },
  )
}

export function getFood(foodId) {
  return request(`/foods/admin/${foodId}`, { fallbackError: 'Food not found.' })
}

export function getFoodCategories() {
  return request('/foods/admin/categories', { fallbackError: 'Failed to fetch categories.' })
}

function foodPayload(food) {
  return {
    ...food,
    price: Number(food.price),
    image_url: food.image_url?.trim() || null,
  }
}

export function createFood(food) {
  return request('/foods/', {
    method: 'POST',
    body: { ...foodPayload(food), is_available: true },
    fallbackError: 'Failed to create food.',
  })
}

export function updateFood(foodId, food) {
  return request(`/foods/${foodId}`, {
    method: 'PATCH',
    body: foodPayload(food),
    fallbackError: 'Failed to update food.',
  })
}

export async function deleteFood(foodId) {
  await request(`/foods/${foodId}`, { method: 'DELETE', fallbackError: 'Failed to delete food.' })
  return true
}

export function updateFoodAvailability(foodId, isAvailable) {
  return request(`/foods/${foodId}`, {
    method: 'PATCH',
    body: { is_available: isAvailable },
    fallbackError: 'Failed to update food availability.',
  })
}

/** soldOut true = sold out for the rest of today (back at midnight); false = on sale now. */
export function setFoodSoldOut(foodId, soldOut) {
  return request(`/foods/${foodId}/sold-out`, {
    method: 'PUT',
    body: { sold_out: soldOut },
    fallbackError: 'Failed to update food.',
  })
}

/** Uploads a photo and returns its image_url ("/uploads/foods/..."). */
export async function uploadFoodImage(file) {
  const formData = new FormData()
  formData.append('file', file)

  const data = await request('/admin/uploads/food-image', {
    method: 'POST',
    formData,
    fallbackError: 'Failed to upload image.',
  })

  return data.image_url
}

// ---------------------------------------------------------------------------
// Orders
// ---------------------------------------------------------------------------

/**
 * One page of orders, newest first. Returns { items, total, page, page_size, pages }.
 * Filters: status, search (order id / customer name / phone), userId.
 */
export function getOrders({ page = 1, pageSize = 20, status, search, userId } = {}) {
  return request(
    `/orders/${queryString({
      page,
      page_size: pageSize,
      status: status === 'all' ? undefined : status,
      search,
      user_id: userId,
    })}`,
    { fallbackError: 'Failed to fetch orders.' },
  )
}

export function getOrder(orderId) {
  return request(`/orders/${orderId}`, { fallbackError: 'Order not found.' })
}

/** riderId null = unassign. */
export function assignRider(orderId, riderId) {
  return request(`/orders/${orderId}/rider`, {
    method: 'PUT',
    body: { rider_id: riderId },
    fallbackError: 'Failed to assign rider.',
  })
}

export function updateOrderStatus(orderId, newStatus) {
  return request(`/orders/${orderId}/status`, {
    method: 'PATCH',
    body: { status: newStatus },
    fallbackError: 'Failed to update order status.',
  })
}

// ---------------------------------------------------------------------------
// Customers
// ---------------------------------------------------------------------------

/**
 * One page of customers with order statistics.
 * Filters: search (name/email/phone), status ('active' | 'disabled'),
 * sort ('newest' | 'most_orders' | 'top_spenders').
 */
export function getCustomers({ page = 1, pageSize = 20, search, status, sort } = {}) {
  return request(
    `/admin/customers/${queryString({
      page,
      page_size: pageSize,
      search,
      status: status === 'all' ? undefined : status,
      sort,
    })}`,
    { fallbackError: 'Failed to fetch customers.' },
  )
}

export function getCustomer(customerId) {
  return request(`/admin/customers/${customerId}`, { fallbackError: 'Customer not found.' })
}

export function setCustomerActive(customerId, isActive) {
  return request(`/admin/customers/${customerId}`, {
    method: 'PATCH',
    body: { is_active: isActive },
    fallbackError: 'Failed to update customer.',
  })
}

// ---------------------------------------------------------------------------
// Reviews
// ---------------------------------------------------------------------------

/**
 * One page of customer reviews, newest first.
 * Filters: search (food, reviewer or comment), rating (1-5), foodId.
 */
export function getReviews({ page = 1, pageSize = 20, search, rating, foodId } = {}) {
  return request(
    `/admin/reviews/${queryString({
      page,
      page_size: pageSize,
      search,
      rating: rating === 'all' ? undefined : rating,
      food_id: foodId,
    })}`,
    { fallbackError: 'Failed to fetch reviews.' },
  )
}

export async function deleteReview(reviewId) {
  await request(`/admin/reviews/${reviewId}`, {
    method: 'DELETE',
    fallbackError: 'Failed to delete review.',
  })
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

export function getDashboardStats() {
  return request('/admin/dashboard/stats', { fallbackError: 'Failed to fetch dashboard statistics.' })
}

/** { pending_orders, latest_order_id }, polled to notice new orders. */
export function getOrderAlerts() {
  return request('/admin/dashboard/alerts', { fallbackError: 'Failed to check for new orders.' })
}

// ---------------------------------------------------------------------------
// Categories
// ---------------------------------------------------------------------------

/** [{ name, food_count, available_count }] */
export function getCategorySummaries() {
  return request('/admin/categories/', { fallbackError: 'Failed to fetch categories.' })
}

/** Renames (or, if toName exists, merges) a category on all its foods. */
export function renameCategory(fromName, toName) {
  return request('/admin/categories/rename', {
    method: 'POST',
    body: { from_name: fromName, to_name: toName },
    fallbackError: 'Failed to rename category.',
  })
}

// ---------------------------------------------------------------------------
// Riders
// ---------------------------------------------------------------------------

export function getRiders() {
  return request('/admin/riders/', { fallbackError: 'Failed to fetch riders.' })
}

export function createRider(fullName, phone) {
  return request('/admin/riders/', {
    method: 'POST',
    body: { full_name: fullName, phone },
    fallbackError: 'Failed to add rider.',
  })
}

export function updateRider(riderId, changes) {
  return request(`/admin/riders/${riderId}`, {
    method: 'PATCH',
    body: changes,
    fallbackError: 'Failed to update rider.',
  })
}

// ---------------------------------------------------------------------------
// Administrators
// ---------------------------------------------------------------------------

export function getAdmins() {
  return request('/admin/admins/', { fallbackError: 'Failed to fetch administrators.' })
}

/** Promotes an existing account by email, or creates one (fullName + password needed). */
export function addAdmin({ email, fullName, password }) {
  return request('/admin/admins/', {
    method: 'POST',
    body: { email, full_name: fullName || null, password: password || null },
    fallbackError: 'Failed to add administrator.',
  })
}

/** changes: { is_active } or { remove_admin: true } */
export function updateAdmin(adminId, changes) {
  return request(`/admin/admins/${adminId}`, {
    method: 'PATCH',
    body: changes,
    fallbackError: 'Failed to update administrator.',
  })
}

// ---------------------------------------------------------------------------
// Reports
// ---------------------------------------------------------------------------

export function getSalesReport(days = 30) {
  return request(`/admin/reports/sales${queryString({ days })}`, {
    fallbackError: 'Failed to load the sales report.',
  })
}

/** Downloads the orders of the last `days` days as a CSV file. */
export async function downloadOrdersCsv(days = 30) {
  let response

  try {
    response = await fetch(`${API_BASE_URL}/admin/reports/orders.csv${queryString({ days })}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
  } catch {
    throw new Error('Could not reach the server. Is the backend running?')
  }

  if (!response.ok) {
    throw new Error(`Export failed (${response.status}).`)
  }

  const disposition = response.headers.get('Content-Disposition') || ''
  const filename = disposition.match(/filename="([^"]+)"/)?.[1] || 'tastybite-orders.csv'

  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

// ---------------------------------------------------------------------------
// Activity log
// ---------------------------------------------------------------------------

/** One page of admin activity. Filters: entityType, entityId, adminId, search. */
export function getActivity({ page = 1, pageSize = 30, entityType, entityId, adminId, search } = {}) {
  return request(
    `/admin/activity/${queryString({
      page,
      page_size: pageSize,
      entity_type: entityType === 'all' ? undefined : entityType,
      entity_id: entityId,
      admin_id: adminId,
      search,
    })}`,
    { fallbackError: 'Failed to fetch the activity log.' },
  )
}

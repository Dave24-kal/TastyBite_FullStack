import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import BarChart from '../components/BarChart'
import { downloadOrdersCsv, getSalesReport } from '../services/api'
import { formatMoney } from '../utils/format'

const PERIODS = [
  [7, 'Last 7 days'],
  [30, 'Last 30 days'],
  [90, 'Last 90 days'],
  [365, 'Last 12 months'],
]

function shortDate(isoDate) {
  // "2026-12-03" -> "Dec 3" (parsed as a calendar date, not shifted by time zone)
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

function compactMoney(value) {
  return value >= 1000 ? `${(value / 1000).toLocaleString(undefined, { maximumFractionDigits: 1 })}k` : String(value)
}

function Reports() {
  const [days, setDays] = useState(30)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [exporting, setExporting] = useState(false)
  const [showTable, setShowTable] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function load() {
      setLoading(true)
      setError('')
      try {
        const data = await getSalesReport(days)
        if (!cancelled) setReport(data)
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    load()
    return () => {
      cancelled = true
    }
  }, [days])

  async function handleExport() {
    setExporting(true)
    setError('')
    try {
      await downloadOrdersCsv(days)
    } catch (err) {
      setError(err.message)
    } finally {
      setExporting(false)
    }
  }

  const series = (report?.days ?? []).map((day) => ({
    key: day.date,
    label: shortDate(day.date),
    orders: day.orders,
    revenue: Number(day.revenue),
  }))
  const totals = report?.totals

  return (
    <main className="dashboard-content">
      <div className="page-heading">
        <h2>Reports</h2>
        <p>Sales over time and your best-selling meals. Dates follow the restaurant&apos;s clock.</p>
      </div>

      <div className="order-filters">
        <select value={days} onChange={(event) => setDays(Number(event.target.value))} aria-label="Period">
          {PERIODS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>

        <button className="status-update-button" onClick={handleExport} disabled={exporting}>
          {exporting ? 'Exporting...' : 'Export orders (CSV)'}
        </button>
      </div>

      {error && <p className="login-error">Error: {error}</p>}

      <div className="stats-grid">
        <div className="stat-card">
          <span>Revenue</span>
          <h2>{loading || !totals ? '...' : formatMoney(totals.revenue)}</h2>
          <p>From delivered orders</p>
        </div>
        <div className="stat-card">
          <span>Orders</span>
          <h2>{loading || !totals ? '...' : totals.orders}</h2>
          <p>Placed, not counting cancelled</p>
        </div>
        <div className="stat-card">
          <span>Average Order</span>
          <h2>{loading || !totals ? '...' : formatMoney(totals.average_order_value)}</h2>
          <p>Per delivered order</p>
        </div>
        <div className="stat-card">
          <span>Cancelled</span>
          <h2>{loading || !totals ? '...' : totals.cancelled_orders}</h2>
          <p>
            {totals && totals.orders + totals.cancelled_orders > 0
              ? `${Math.round((totals.cancelled_orders / (totals.orders + totals.cancelled_orders)) * 100)}% of all orders`
              : 'Orders cancelled'}
          </p>
        </div>
      </div>

      <section className="recent-orders">
        <h2>Revenue per day</h2>
        <p className="muted-text">Delivered orders, by the day they were placed.</p>
        {report && (
          <BarChart
            data={series.map((d) => ({ key: d.key, label: d.label, value: d.revenue }))}
            formatValue={formatMoney}
            formatTick={compactMoney}
            emptyText="No delivered orders in this period yet. Revenue appears once orders are marked delivered."
            ariaLabel={`Revenue per day, ${PERIODS.find(([v]) => v === days)[1].toLowerCase()}`}
          />
        )}
      </section>

      <section className="recent-orders">
        <h2>Orders per day</h2>
        <p className="muted-text">Orders placed, not counting cancelled ones.</p>
        {report && (
          <BarChart
            data={series.map((d) => ({ key: d.key, label: d.label, value: d.orders }))}
            formatValue={(value) => `${value} ${value === 1 ? 'order' : 'orders'}`}
            formatTick={(value) => String(value)}
            emptyText="No orders in this period."
            ariaLabel={`Orders per day, ${PERIODS.find(([v]) => v === days)[1].toLowerCase()}`}
          />
        )}

        <button className="link-button" onClick={() => setShowTable((shown) => !shown)}>
          {showTable ? 'Hide daily numbers' : 'Show daily numbers as a table'}
        </button>

        {showTable && (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Orders</th>
                <th>Revenue</th>
              </tr>
            </thead>
            <tbody>
              {[...series].reverse().map((day) => (
                <tr key={day.key}>
                  <td>{day.label}</td>
                  <td>{day.orders}</td>
                  <td>{formatMoney(day.revenue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="recent-orders">
        <h2>Best-selling meals</h2>
        <p className="muted-text">By quantity ordered (cancelled orders not counted).</p>

        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Meal</th>
              <th>Quantity Sold</th>
              <th>Sales</th>
            </tr>
          </thead>
          <tbody>
            {(report?.top_foods ?? []).map((food, index) => (
              <tr key={food.food_id}>
                <td>{index + 1}</td>
                <td>
                  <Link to={`/foods/${food.food_id}/edit`}>{food.name}</Link>
                </td>
                <td>{food.quantity}</td>
                <td>{formatMoney(food.revenue)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {report && report.top_foods.length === 0 && <p>No orders in this period.</p>}
      </section>
    </main>
  )
}

export default Reports

// Previous / Next controls for a server-side page ({ page, pages, total }).
function Pagination({ page, pages, total, pageSize, onPageChange, disabled = false }) {
  if (!total) return null

  const first = (page - 1) * pageSize + 1
  const last = Math.min(page * pageSize, total)

  return (
    <div className="pagination">
      <button onClick={() => onPageChange(page - 1)} disabled={disabled || page <= 1}>
        Previous
      </button>

      <span>
        Page {page} of {pages} · showing {first}–{last} of {total}
      </span>

      <button onClick={() => onPageChange(page + 1)} disabled={disabled || page >= pages}>
        Next
      </button>
    </div>
  )
}

export default Pagination

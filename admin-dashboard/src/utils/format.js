export function formatMoney(value) {
  return `${Number(value).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} ETB`
}

export function formatDate(value) {
  return value ? new Date(value).toLocaleDateString() : '—'
}

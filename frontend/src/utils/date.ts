const pad = (n: number) => String(n).padStart(2, '0')

/** Formats an ISO timestamp in local time as `YYYY-MM-DD HH:mm:ss`. */
export function formatDateTime(iso: string): string {
  const d = new Date(iso)
  const date = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  return `${date} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

const rtf = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
const UNITS: Array<[Intl.RelativeTimeFormatUnit, number]> = [
  ['day', 86_400],
  ['hour', 3600],
  ['minute', 60],
]

/** "just now", "5 minutes ago", "yesterday"; past a week, the date. */
export function formatRelative(iso: string, now = Date.now()): string {
  const s = Math.round((new Date(iso).getTime() - now) / 1000)
  if (Math.abs(s) < 45) {
    return 'just now'
  }
  if (Math.abs(s) >= 7 * 86_400) {
    return `on ${formatDateTime(iso).slice(0, 10)}`
  }
  const [unit, size] = UNITS.find(([, n]) => Math.abs(s) >= n) ?? ['minute', 60]
  return rtf.format(Math.round(s / size), unit)
}

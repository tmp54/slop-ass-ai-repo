const pad = (n: number) => String(n).padStart(2, '0')

/** Formats an ISO timestamp in local time as `YYYY-MM-DD HH:mm:ss`. */
export function formatDateTime(iso: string): string {
  const d = new Date(iso)
  const date = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  return `${date} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

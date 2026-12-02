export const linesToArray = (s: string): Array<string> =>
  s
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean)
export const arrayToLines = (a: Array<string>): string => a.join('\n')

export function parseLinks(s: string): Array<string> {
  return s
    .split(/[\s,]+/)
    .map((x) => x.trim())
    .filter(Boolean)
}

export function isHttpUrl(s: string): boolean {
  try {
    const u = new URL(s)
    return u.protocol === 'http:' || u.protocol === 'https:'
  } catch {
    return false
  }
}

/** The backend accepts only these as links and brief references (D-018). */
export function isGitHubUrl(s: string): boolean {
  return isHttpUrl(s) && ['github.com', 'www.github.com'].includes(new URL(s).hostname)
}

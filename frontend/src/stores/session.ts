import { defineStore } from 'pinia'
import { ref } from 'vue'

import { queryClient } from '@api/query'

const KEY = 'handoff.session'

interface Session {
  username: string
  token: string
}

function load(): Session | null {
  try {
    const v: unknown = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    return typeof v === 'object' && v !== null && 'username' in v && 'token' in v
      ? { username: String(v.username), token: String(v.token) }
      : null
  } catch {
    return null
  }
}

/** The signed-in account. The token lives in localStorage: acceptable for a prototype, not for production (D-019). */
export const useSessionStore = defineStore('session', () => {
  const current = ref<Session | null>(load())
  function signIn(s: Session) {
    current.value = { username: s.username, token: s.token }
    // Responses are per user: drop what the previous one cached and refetch as the new one. Mounted views
    // show their loading state meanwhile instead of the old user's data.
    void queryClient.resetQueries()
    try {
      localStorage.setItem(KEY, JSON.stringify(current.value))
    } catch {
      /* ignore */
    }
  }
  function signOut() {
    current.value = null
    queryClient.clear()
    try {
      localStorage.removeItem(KEY)
    } catch {
      /* ignore */
    }
  }
  return { current, signIn, signOut }
})

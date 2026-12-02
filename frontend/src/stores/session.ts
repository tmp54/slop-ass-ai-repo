import { defineStore } from 'pinia'
import { ref } from 'vue'

import type { Actor } from '@api/generated/handoff.schemas'
import { queryClient } from '@api/query'

export type Role = Exclude<Actor, 'ai'>

const KEY = 'handoff.role'

function load(): Role | null {
  try {
    const v = localStorage.getItem(KEY)
    return v === 'sender' || v === 'receiver' ? v : null
  } catch {
    return null
  }
}

export const useSessionStore = defineStore('session', () => {
  const role = ref<Role | null>(load())
  function setRole(r: Role) {
    role.value = r
    // Responses are role-specific (receivers get brief: null until approval), so drop them and refetch as the
    // new role. The views show their loading state meanwhile instead of the old role's data.
    void queryClient.resetQueries()
    try {
      localStorage.setItem(KEY, r)
    } catch {
      /* ignore */
    }
  }
  function clear() {
    role.value = null
    queryClient.clear()
    try {
      localStorage.removeItem(KEY)
    } catch {
      /* ignore */
    }
  }
  return { role, setRole, clear }
})

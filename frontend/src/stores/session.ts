import { defineStore } from 'pinia'
import { ref } from 'vue'

import type { Actor } from '../api/generated/handoff.schemas'
import { queryClient } from '../api/query'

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
    queryClient.clear() // cached responses are role-specific: receivers get brief: null until approval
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

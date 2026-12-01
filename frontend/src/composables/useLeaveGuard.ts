import { useEventListener } from '@vueuse/core'
import { computed, shallowRef } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

/**
 * Asks before leaving with unsaved changes: `asking` opens the caller's dialog for in-app navigation,
 * and the browser's own prompt covers reload and closing the tab.
 */
export function useLeaveGuard(dirty: () => boolean) {
  const pending = shallowRef<((leave: boolean) => void) | null>(null)
  onBeforeRouteLeave(
    () =>
      !dirty() ||
      new Promise<boolean>((resolve) => {
        pending.value = resolve
      }),
  )
  useEventListener(window, 'beforeunload', (e: BeforeUnloadEvent) => {
    if (dirty()) {
      e.preventDefault()
    }
  })
  function answer(leave: boolean) {
    pending.value?.(leave)
    pending.value = null
  }
  return { asking: computed(() => pending.value !== null), answer }
}

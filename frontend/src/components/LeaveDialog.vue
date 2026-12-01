<script setup lang="ts">
import { nextTick } from 'vue'

import { useLeaveGuard } from '@composables/useLeaveGuard'

import ConfirmDialog from './ConfirmDialog.vue'

/** Render inside a form with unsaved changes; asks before the user navigates away. */
const props = defineProps<{ dirty: boolean; what: string }>()
const { asking, answer } = useLeaveGuard(() => props.dirty)

let leave = false
function onOpen(open: boolean) {
  if (!open) {
    // The dialog may close before the action's click handler runs, so decide once both have.
    void nextTick(() => {
      answer(leave)
      leave = false
    })
  }
}
</script>

<template>
  <ConfirmDialog
    :open="asking"
    :title="`Leave without saving ${what}?`"
    :description="`Your changes to ${what} will be lost.`"
    action="Leave and discard"
    cancel="Keep editing"
    destructive
    @update:open="onOpen"
    @confirm="leave = true"
  />
</template>

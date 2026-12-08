<script setup lang="ts">
import { CheckCheckIcon, InfoIcon, UndoDotIcon } from '@lucide/vue'
import { reactive } from 'vue'

import { Button } from '@components/ui/button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@components/ui/dialog'
import { Field, FieldDescription, FieldError, FieldLabel } from '@components/ui/field'
import { Spinner } from '@components/ui/spinner'
import { injectHandoff } from '@composables/useHandoff'

import MarkdownTextarea from './MarkdownTextarea.vue'

/** The sender's decision on a restatement: two buttons, each opening its own dialog. */
const handoff = injectHandoff()

const DECISIONS = [
  {
    kind: 'confirm',
    event: 'confirm',
    trigger: 'Confirm and complete',
    icon: CheckCheckIcon,
    variant: 'default',
    title: 'Confirm and complete the handoff?',
    description: 'You accept the receiver’s restatement as matching your brief.',
    label: 'Comment for the receiver',
    optional: true,
    hint: null,
  },
  {
    kind: 'revise',
    event: 'request_revision',
    trigger: 'Request revision',
    icon: UndoDotIcon,
    variant: 'outline',
    title: 'Request a revision',
    description: 'The receiver restates the next steps again, with your comment in mind.',
    label: 'What should the receiver correct?',
    optional: false,
    hint: 'Point to the part of the brief they misread.',
  },
] as const
type Kind = (typeof DECISIONS)[number]['kind']

const open = reactive<Record<Kind, boolean>>({ confirm: false, revise: false })
const comment = reactive<Record<Kind, string>>({ confirm: '', revise: '' })
const err = reactive<Record<Kind, string | null>>({ confirm: null, revise: null })
const sending = reactive<Record<Kind, boolean>>({ confirm: false, revise: false })
// The dialog would focus its first tabbable element, which is the comment's Write tab
const focusComment = (kind: Kind) => document.getElementById(`${kind}-c`)?.focus()

async function decide(kind: Kind) {
  const c = comment[kind].trim()
  if (kind === 'revise' && !c) {
    err.revise = 'Explain what the receiver should correct.'
    return
  }
  err[kind] = null
  sending[kind] = true
  if (await (kind === 'revise' ? handoff.requestRevision(c) : handoff.confirm(c || null))) {
    comment[kind] = ''
    open[kind] = false
  }
  sending[kind] = false
}
</script>

<template>
  <template v-if="handoff.events.includes('confirm') || handoff.events.includes('request_revision')">
    <Dialog v-for="d in DECISIONS" :key="d.kind" v-model:open="open[d.kind]">
      <DialogTrigger as-child>
        <Button :variant="d.variant" :disabled="!handoff.can(d.event)" :data-test="d.kind">
          <component :is="d.icon" data-icon="inline-start" />
          {{ d.trigger }}
        </Button>
      </DialogTrigger>
      <DialogContent @open-auto-focus.prevent="focusComment(d.kind)">
        <form class="flex flex-col gap-6" :data-test="`${d.kind}-form`" @submit.prevent="decide(d.kind)">
          <DialogHeader>
            <DialogTitle>{{ d.title }}</DialogTitle>
            <DialogDescription>{{ d.description }}</DialogDescription>
          </DialogHeader>
          <Field :data-invalid="!!err[d.kind]">
            <FieldLabel :for="`${d.kind}-c`">
              {{ d.label }}
              <span v-if="d.optional" class="font-normal text-muted-foreground">(optional)</span>
            </FieldLabel>
            <MarkdownTextarea
              :id="`${d.kind}-c`"
              v-model="comment[d.kind]"
              :aria-invalid="!!err[d.kind]"
              :aria-describedby="d.hint ? `${d.kind}-d ${d.kind}-e` : `${d.kind}-e`"
            />
            <FieldError v-if="err[d.kind]" :id="`${d.kind}-e`">{{ err[d.kind] }}</FieldError>
            <FieldDescription v-if="d.hint" :id="`${d.kind}-d`">{{ d.hint }}</FieldDescription>
          </Field>
          <p v-if="d.kind === 'confirm'" class="flex items-start gap-2 text-sm" data-test="finalize-note">
            <InfoIcon class="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
            Confirming also completes the handoff. After that, the brief, restatement and questions are read-only.
          </p>
          <DialogFooter>
            <DialogClose as-child>
              <Button type="button" variant="outline">Cancel</Button>
            </DialogClose>
            <Button type="submit" :disabled="handoff.busy">
              <Spinner v-if="sending[d.kind]" data-icon="inline-start" />
              {{ d.trigger }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </template>
</template>

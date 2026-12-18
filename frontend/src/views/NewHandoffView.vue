<script setup lang="ts">
import { CheckIcon, CircleCheckIcon, CircleXIcon, LightbulbIcon, SparklesIcon } from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

import { describeError } from '@api/client'
import { useCreateHandoff, useListUsers } from '@api/generated/handoff'
import ConfirmDialog from '@components/ConfirmDialog.vue'
import ErrorAlert from '@components/ErrorAlert.vue'
import LeaveDialog from '@components/LeaveDialog.vue'
import MarkdownTextarea from '@components/MarkdownTextarea.vue'
import { Alert, AlertDescription } from '@components/ui/alert'
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from '@components/ui/breadcrumb'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardFooter } from '@components/ui/card'
import {
  Combobox,
  ComboboxAnchor,
  ComboboxEmpty,
  ComboboxGroup,
  ComboboxInput,
  ComboboxItem,
  ComboboxItemIndicator,
  ComboboxList,
  ComboboxViewport,
} from '@components/ui/combobox'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@components/ui/field'
import { Input } from '@components/ui/input'
import { Spinner } from '@components/ui/spinner'
import { Textarea } from '@components/ui/textarea'
import { cn } from '@utils/cn'
import { handle, isGitHubUrl, parseLinks } from '@utils/text'

const LIMITS = { title: 200, notes: 20_000, links: 20 }

type FieldName = 'receiver' | 'title' | 'notes' | 'links'

const { mutateAsync: create, isPending: busy, error, reset: resetError } = useCreateHandoff()
const { data: people, isPending: loadingPeople, error: peopleError } = useListUsers()
const router = useRouter()
const receiver = ref('')
const title = ref('')
const notes = ref('')
const linksText = ref('')
const submitted = ref(false)

const links = computed(() => parseLinks(linksText.value))
const hasInput = computed(() => !!(receiver.value || title.value || notes.value || linksText.value))
const errors = computed(() => {
  const e: Partial<Record<FieldName, string>> = {}
  if (!receiver.value) {
    e.receiver = 'Choose the person taking over.'
  }
  if (!title.value.trim()) {
    e.title = 'Give the handoff a title.'
  } else if (title.value.length > LIMITS.title) {
    e.title = `Keep the title under ${LIMITS.title} characters.`
  }
  if (!notes.value.trim()) {
    e.notes = 'Write some notes for the AI to draft from.'
  } else if (notes.value.length > LIMITS.notes) {
    e.notes = `Notes can be at most ${LIMITS.notes.toLocaleString('en')} characters.`
  }
  const bad = links.value.filter((l) => !isGitHubUrl(l))
  if (bad.length) {
    e.links = `${bad.length === 1 ? 'This isn’t a GitHub link' : 'These aren’t GitHub links'}: ${bad.join(', ')}`
  } else if (links.value.length > LIMITS.links) {
    e.links = `Add at most ${LIMITS.links} links.`
  }
  return e
})
const shown = computed(() => {
  const e: Partial<Record<FieldName, string>> = submitted.value ? { ...errors.value } : {}
  // The receiver comes from the list, so this only happens if their account is gone by the time we submit.
  if (error.value?.code === 'unknown_receiver') {
    e.receiver ??= error.value.message
  }
  return e
})

function clear() {
  receiver.value = ''
  title.value = ''
  notes.value = ''
  linksText.value = ''
  submitted.value = false
  resetError()
}

async function submit() {
  submitted.value = true
  const first = (['receiver', 'title', 'notes', 'links'] as const).find((k) => errors.value[k])
  if (first) {
    await nextTick()
    document.getElementById(first)?.focus()
    return
  }
  // A failure shows through `error`.
  const d = await create({
    data: { receiver: receiver.value, title: title.value.trim(), notes: notes.value.trim(), links: links.value },
  }).catch(() => undefined)
  if (!d && shown.value.receiver) {
    await nextTick()
    document.getElementById('receiver')?.focus()
  }
  if (d) {
    clear()
    await nextTick() // let the leave guard see the cleared form before navigating
    if (d.state === 'submitted') {
      toast.warning('Handoff created, but the AI draft failed', {
        description: 'Your notes are saved. Retry the draft from the handoff page.',
      })
    } else {
      toast.success('Handoff created', { description: 'The AI draft is ready for your review.' })
    }
    await router.push(`/handoffs/${d.id}`)
  }
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <header class="flex flex-col gap-3">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink as-child>
              <RouterLink to="/handoffs">Handoffs</RouterLink>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>New handoff</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <h1 class="font-heading text-2xl font-semibold tracking-tight sm:text-3xl">New handoff</h1>
      <p class="max-w-2xl text-muted-foreground">
        Write down where your work stands. The AI turns it into a structured brief, and you review it before the
        receiver sees anything.
      </p>
    </header>

    <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
      <form novalidate :aria-busy="busy" @submit.prevent="submit">
        <Card>
          <CardContent>
            <fieldset :disabled="busy" class="contents">
              <FieldGroup>
                <Field :data-invalid="!!shown.receiver">
                  <FieldLabel for="receiver">Receiver</FieldLabel>
                  <Combobox v-model="receiver" open-on-click>
                    <ComboboxAnchor>
                      <ComboboxInput
                        id="receiver"
                        :display-value="(v: string) => (v ? handle(v) : '')"
                        placeholder="Search by username"
                        :aria-invalid="!!shown.receiver"
                        aria-describedby="receiver-d receiver-e"
                      />
                    </ComboboxAnchor>
                    <ComboboxList align="start">
                      <ComboboxViewport>
                        <ComboboxEmpty>
                          {{
                            loadingPeople
                              ? 'Loading people…'
                              : peopleError
                                ? `Couldn’t load people. ${describeError(peopleError)}`
                                : people?.length
                                  ? 'No one by that name.'
                                  : 'No one else has an account yet.'
                          }}
                        </ComboboxEmpty>
                        <ComboboxGroup>
                          <ComboboxItem v-for="p in people" :key="p.username" :value="p.username">
                            {{ handle(p.username) }}
                            <ComboboxItemIndicator><CheckIcon /></ComboboxItemIndicator>
                          </ComboboxItem>
                        </ComboboxGroup>
                      </ComboboxViewport>
                    </ComboboxList>
                  </Combobox>
                  <FieldError v-if="shown.receiver" id="receiver-e">{{ shown.receiver }}</FieldError>
                  <FieldDescription id="receiver-d">
                    Everyone with an account is listed. Only you and they can open this handoff.
                  </FieldDescription>
                </Field>
                <Field :data-invalid="!!shown.title">
                  <div class="flex items-baseline justify-between gap-2">
                    <FieldLabel for="title">Title</FieldLabel>
                    <span
                      :class="
                        cn(
                          'text-xs text-muted-foreground tabular-nums',
                          title.length > LIMITS.title && 'text-destructive',
                        )
                      "
                      aria-hidden="true"
                    >
                      {{ title.length }}/{{ LIMITS.title }}
                    </span>
                  </div>
                  <Input
                    id="title"
                    v-model="title"
                    placeholder="e.g. Payment retries for the checkout service"
                    :aria-invalid="!!shown.title"
                    aria-describedby="title-e"
                  />
                  <FieldError v-if="shown.title" id="title-e">{{ shown.title }}</FieldError>
                </Field>
                <Field :data-invalid="!!shown.notes">
                  <div class="flex items-baseline justify-between gap-2">
                    <FieldLabel for="notes">Notes</FieldLabel>
                    <span
                      :class="
                        cn(
                          'text-xs text-muted-foreground tabular-nums',
                          notes.length > LIMITS.notes && 'text-destructive',
                        )
                      "
                      aria-hidden="true"
                    >
                      {{ notes.length.toLocaleString('en') }}/{{ LIMITS.notes.toLocaleString('en') }}
                    </span>
                  </div>
                  <MarkdownTextarea
                    id="notes"
                    v-model="notes"
                    class="min-h-56"
                    placeholder="What’s done, what you decided and why, what’s left, and what’s blocking you."
                    :aria-invalid="!!shown.notes"
                    aria-describedby="notes-d notes-e"
                  />
                  <FieldError v-if="shown.notes" id="notes-e">{{ shown.notes }}</FieldError>
                  <FieldDescription id="notes-d">File uploads aren’t supported.</FieldDescription>
                </Field>
                <Field :data-invalid="!!shown.links">
                  <FieldLabel for="links">
                    GitHub PR and issue links
                    <span class="font-normal text-muted-foreground">(optional)</span>
                  </FieldLabel>
                  <Textarea
                    id="links"
                    v-model="linksText"
                    class="font-mono text-sm"
                    placeholder="https://github.com/org/repo/pull/123"
                    :aria-invalid="!!shown.links"
                    aria-describedby="links-d links-e"
                  />
                  <ul v-if="links.length" class="flex flex-wrap gap-1.5" aria-label="Links found">
                    <li
                      v-for="(l, i) in links"
                      :key="i"
                      :class="
                        cn(
                          'flex max-w-full items-center gap-1 rounded-full border px-2 py-0.5 text-xs',
                          isGitHubUrl(l) ? 'bg-muted' : 'border-destructive/40 bg-destructive/10 text-destructive',
                        )
                      "
                    >
                      <CircleCheckIcon v-if="isGitHubUrl(l)" class="size-3 shrink-0 text-success" aria-label="Valid" />
                      <CircleXIcon v-else class="size-3 shrink-0" aria-label="Invalid" />
                      <span class="truncate">{{ l.replace(/^https?:\/\/(www\.)?/, '') }}</span>
                    </li>
                  </ul>
                  <FieldError v-if="shown.links" id="links-e">{{ shown.links }}</FieldError>
                  <FieldDescription id="links-d">
                    Links to github.com only, one per line or separated by commas. The AI reads their content for
                    context.
                  </FieldDescription>
                </Field>
              </FieldGroup>
            </fieldset>
          </CardContent>
          <CardFooter class="flex-col items-stretch gap-4">
            <Alert v-if="busy" role="status" class="border-ai/20 bg-ai/5 text-ai">
              <Spinner />
              <AlertDescription>
                Creating the handoff and drafting the brief. This can take up to a minute.
              </AlertDescription>
            </Alert>
            <ErrorAlert
              :message="error && error.code !== 'unknown_receiver' ? describeError(error) : null"
              title="Couldn’t create the handoff"
            />
            <div class="flex flex-wrap items-center justify-end gap-2">
              <ConfirmDialog
                v-if="hasInput"
                title="Clear the form?"
                description="Your receiver, title, notes and links will be deleted."
                action="Clear form"
                destructive
                @confirm="clear"
              >
                <Button type="button" variant="ghost" :disabled="busy">Clear</Button>
              </ConfirmDialog>
              <Button type="submit" :disabled="busy" data-test="submit">
                <Spinner v-if="busy" data-icon="inline-start" />
                <SparklesIcon v-else data-icon="inline-start" />
                {{ busy ? 'Drafting…' : 'Create and draft brief' }}
              </Button>
            </div>
          </CardFooter>
        </Card>
        <LeaveDialog :dirty="hasInput" what="this handoff" />
      </form>

      <aside class="flex flex-col gap-3 rounded-xl border bg-card p-5 text-sm" aria-labelledby="tips-h">
        <h2 id="tips-h" class="flex items-center gap-2 font-medium">
          <LightbulbIcon class="size-4 text-warning" aria-hidden="true" />
          What makes a good note
        </h2>
        <ul class="flex list-disc flex-col gap-2 pl-5 text-muted-foreground">
          <li>Say what is done and what isn’t, rather than describing the code.</li>
          <li>Write down decisions and why you made them, so they aren’t reopened.</li>
          <li>List open tasks in the order you would do them.</li>
          <li>Name blockers and who can unblock them.</li>
          <li>Link the PRs and issues. The AI reads them and flags anything it couldn’t fetch.</li>
        </ul>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { describeError } from '@api/client'
import { useCreateHandoff } from '@api/generated/handoff'
import ErrorAlert from '@components/ErrorAlert.vue'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@components/ui/field'
import { Input } from '@components/ui/input'
import { Spinner } from '@components/ui/spinner'
import { Textarea } from '@components/ui/textarea'
import { isHttpUrl, parseLinks } from '@utils/text'

const { mutateAsync: create, isPending: busy, error } = useCreateHandoff()
const router = useRouter()
const title = ref('')
const notes = ref('')
const linksText = ref('')
const submitted = ref(false)

const links = computed(() => parseLinks(linksText.value))
const errors = computed(() => {
  const e: Record<string, string> = {}
  if (!title.value.trim()) {
    e.title = 'Title is required.'
  } else if (title.value.length > 200) {
    e.title = 'Title must be at most 200 characters.'
  }
  if (!notes.value.trim()) {
    e.notes = 'Notes are required.'
  } else if (notes.value.length > 20_000) {
    e.notes = 'Notes must be at most 20000 characters.'
  }
  const bad = links.value.filter((l) => !isHttpUrl(l))
  if (bad.length) {
    e.links = `Not valid http(s) URLs: ${bad.join(', ')}`
  } else if (links.value.length > 20) {
    e.links = 'At most 20 links.'
  }
  return e
})
const shown = computed(() => (submitted.value ? errors.value : {}))

async function submit() {
  submitted.value = true
  if (Object.keys(errors.value).length) {
    return
  }
  // A failure shows through `error`.
  const d = await create({ data: { title: title.value.trim(), notes: notes.value.trim(), links: links.value } }).catch(
    () => undefined,
  )
  if (d) {
    await router.push(`/handoffs/${d.id}`)
  }
}
</script>

<template>
  <form novalidate @submit.prevent="submit">
    <Card>
      <CardHeader>
        <CardTitle><h1 class="text-2xl font-semibold">New handoff</h1></CardTitle>
        <CardDescription>
          The AI will draft a structured brief from this. Text and links only; file upload is not supported.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-6">
        <FieldGroup>
          <Field :data-invalid="!!shown.title">
            <FieldLabel for="title">Title</FieldLabel>
            <Input
              id="title"
              v-model="title"
              maxlength="200"
              :aria-invalid="!!shown.title"
              aria-describedby="title-e"
            />
            <FieldError v-if="shown.title" id="title-e">{{ shown.title }}</FieldError>
          </Field>
          <Field :data-invalid="!!shown.notes">
            <FieldLabel for="notes">Notes</FieldLabel>
            <Textarea
              id="notes"
              v-model="notes"
              class="min-h-40"
              :aria-invalid="!!shown.notes"
              aria-describedby="notes-d notes-e"
            />
            <FieldDescription id="notes-d">Progress, decisions, what is left, blockers.</FieldDescription>
            <FieldError v-if="shown.notes" id="notes-e">{{ shown.notes }}</FieldError>
          </Field>
          <Field :data-invalid="!!shown.links">
            <FieldLabel for="links">GitHub PR / issue links</FieldLabel>
            <Textarea id="links" v-model="linksText" :aria-invalid="!!shown.links" aria-describedby="links-d links-e" />
            <FieldDescription id="links-d">One per line or comma separated, optional.</FieldDescription>
            <FieldError v-if="shown.links" id="links-e">{{ shown.links }}</FieldError>
          </Field>
        </FieldGroup>
        <ErrorAlert :message="error ? describeError(error) : null" />
      </CardContent>
      <CardFooter>
        <Button type="submit" :disabled="busy" data-test="submit">
          <Spinner v-if="busy" data-icon="inline-start" />
          {{ busy ? 'Submitting and drafting...' : 'Submit and draft brief' }}
        </Button>
      </CardFooter>
    </Card>
  </form>
</template>

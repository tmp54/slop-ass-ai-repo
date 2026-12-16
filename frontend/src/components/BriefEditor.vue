<script setup lang="ts">
import { PlusIcon, XIcon } from '@lucide/vue'
import { computed, reactive, ref, watch } from 'vue'

import type { BriefContent } from '@api/generated/handoff.schemas'
import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@components/ui/card'
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
} from '@components/ui/field'
import { Input } from '@components/ui/input'
import { Spinner } from '@components/ui/spinner'
import { Textarea } from '@components/ui/textarea'
import { arrayToLines, isGitHubUrl, linesToArray } from '@utils/text'

import AiLabel from './AiLabel.vue'
import ConfirmDialog from './ConfirmDialog.vue'
import LeaveDialog from './LeaveDialog.vue'
import MarkdownTextarea from './MarkdownTextarea.vue'

const props = defineProps<{ content: BriefContent; version: number; busy: boolean; source: 'ai' | 'sender' }>()
const emit = defineEmits<{ save: [BriefContent]; cancel: [] }>()

const form = reactive({ progress: '', decisions: '', remaining: '', blockers: '', gaps: '' })
const refs = ref<Array<{ url: string; title: string; note: string }>>([])
const error = ref<string | null>(null)
const tried = ref(false)
// Shown after a save attempt. An empty URL is fine: saving drops that reference.
const badUrl = (url: string) => tried.value && !!url.trim() && !isGitHubUrl(url.trim())
const snapshot = ref('')
const current = () => JSON.stringify([form, refs.value])
const dirty = computed(() => current() !== snapshot.value)

// shortcut: written inline as a static attribute, this URL breaks vue-tsc 3.3.14 in the v-for below; inline it
// again once the vue-tsc fix is released
const URL_PLACEHOLDER = 'https://github.com/org/repo/pull/123'

const listFields = [
  { key: 'decisions', id: 'b-dec', label: 'Decisions' },
  { key: 'remaining', id: 'b-rem', label: 'Remaining tasks' },
  { key: 'blockers', id: 'b-blk', label: 'Blockers' },
] as const

function reset() {
  const c = props.content
  form.progress = c.progress
  form.decisions = arrayToLines(c.decisions)
  form.remaining = arrayToLines(c.remaining_tasks)
  form.blockers = arrayToLines(c.blockers)
  form.gaps = arrayToLines(c.gaps)
  refs.value = c.references.map((r) => ({ url: r.url, title: r.title ?? '', note: r.note ?? '' }))
  error.value = null
  tried.value = false
  snapshot.value = current()
}
watch(() => props.version, reset, { immediate: true })

function submit() {
  tried.value = true
  error.value = form.progress.trim() ? null : 'Progress cannot be empty.'
  if (error.value || refs.value.some((r) => badUrl(r.url))) {
    return
  }
  emit('save', {
    progress: form.progress.trim(),
    decisions: linesToArray(form.decisions),
    remaining_tasks: linesToArray(form.remaining),
    blockers: linesToArray(form.blockers),
    gaps: linesToArray(form.gaps),
    references: refs.value
      .filter((r) => r.url.trim())
      .map((r) => ({ url: r.url.trim(), title: r.title.trim() || null, note: r.note.trim() || null })),
  })
}
</script>

<template>
  <form aria-labelledby="edit-h" @submit.prevent="submit">
    <Card class="ring-2 ring-primary/40">
      <CardHeader>
        <CardTitle>
          <h2 id="edit-h" class="flex flex-wrap items-center gap-2 text-lg font-semibold">
            Edit brief
            <AiLabel v-if="source === 'ai'" />
            <Badge
              v-if="dirty"
              variant="outline"
              class="border-warning/30 bg-warning/10 text-warning"
              data-test="dirty"
            >
              Unsaved changes
            </Badge>
          </h2>
        </CardTitle>
        <CardDescription>
          Correct anything the AI got wrong before approving. Saving creates version {{ version + 1 }}.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <FieldGroup>
          <Field :data-invalid="!!error">
            <FieldLabel for="b-progress">Progress</FieldLabel>
            <MarkdownTextarea
              id="b-progress"
              v-model="form.progress"
              class="min-h-28"
              aria-required="true"
              :aria-invalid="!!error"
              aria-describedby="b-progress-e"
            />
            <FieldError v-if="error" id="b-progress-e">{{ error }}</FieldError>
          </Field>
          <Field v-for="f in listFields" :key="f.key">
            <FieldLabel :for="f.id">{{ f.label }}</FieldLabel>
            <Textarea :id="f.id" v-model="form[f.key]" :aria-describedby="`${f.id}-d`" />
            <FieldDescription :id="`${f.id}-d`">One per line, with inline Markdown.</FieldDescription>
          </Field>
          <FieldSet>
            <FieldLegend>References</FieldLegend>
            <FieldDescription v-if="!refs.length">No references yet.</FieldDescription>
            <FieldSet v-for="(r, i) in refs" :key="i" class="gap-3 border-t pt-4">
              <FieldLegend variant="label" class="mb-0">Reference {{ i + 1 }}</FieldLegend>
              <div class="grid gap-3 sm:grid-cols-2">
                <Field class="sm:col-span-2" :data-invalid="badUrl(r.url)">
                  <FieldLabel :for="`ref-${i}-url`">URL</FieldLabel>
                  <Input
                    :id="`ref-${i}-url`"
                    v-model="r.url"
                    type="url"
                    :placeholder="URL_PLACEHOLDER"
                    :aria-invalid="badUrl(r.url)"
                    :aria-describedby="`ref-${i}-url-e`"
                  />
                  <FieldError v-if="badUrl(r.url)" :id="`ref-${i}-url-e`">Use a github.com link.</FieldError>
                </Field>
                <Field>
                  <FieldLabel :for="`ref-${i}-title`">
                    Title
                    <span class="font-normal text-muted-foreground">(optional)</span>
                  </FieldLabel>
                  <Input :id="`ref-${i}-title`" v-model="r.title" />
                </Field>
                <Field>
                  <FieldLabel :for="`ref-${i}-note`">
                    Note
                    <span class="font-normal text-muted-foreground">(optional)</span>
                  </FieldLabel>
                  <Input :id="`ref-${i}-note`" v-model="r.note" :aria-describedby="`ref-${i}-note-d`" />
                  <FieldDescription :id="`ref-${i}-note-d`">Inline Markdown.</FieldDescription>
                </Field>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                class="self-end text-muted-foreground"
                @click="refs.splice(i, 1)"
              >
                <XIcon data-icon="inline-start" />
                Remove reference {{ i + 1 }}
              </Button>
            </FieldSet>
            <Button
              type="button"
              variant="outline"
              size="sm"
              class="self-start"
              @click="refs.push({ url: '', title: '', note: '' })"
            >
              <PlusIcon data-icon="inline-start" />
              Add reference
            </Button>
          </FieldSet>
          <Field>
            <FieldLabel for="b-gaps">Gaps</FieldLabel>
            <Textarea id="b-gaps" v-model="form.gaps" aria-describedby="b-gaps-d" />
            <FieldDescription id="b-gaps-d">
              One per line, with inline Markdown. Remove the ones you have resolved.
            </FieldDescription>
          </Field>
        </FieldGroup>
      </CardContent>
      <CardFooter class="flex-wrap justify-end gap-2">
        <ConfirmDialog
          v-if="dirty"
          title="Discard your changes?"
          description="Your edits to the brief will be lost. The current version stays as it is."
          action="Discard changes"
          cancel="Keep editing"
          destructive
          @confirm="emit('cancel')"
        >
          <Button type="button" variant="outline" :disabled="busy">Cancel</Button>
        </ConfirmDialog>
        <Button v-else type="button" variant="outline" :disabled="busy" data-test="cancel-edit" @click="emit('cancel')">
          Cancel
        </Button>
        <Button type="submit" :disabled="busy || !dirty" data-test="save-brief">
          <Spinner v-if="busy" data-icon="inline-start" />
          {{ busy ? 'Saving…' : 'Save as new version' }}
        </Button>
      </CardFooter>
    </Card>
    <LeaveDialog :dirty="dirty" what="the brief" />
  </form>
</template>

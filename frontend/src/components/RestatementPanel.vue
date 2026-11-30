<script setup lang="ts">
import { SparklesIcon } from '@lucide/vue'
import { ref } from 'vue'

import { Alert, AlertDescription, AlertTitle } from '@components/ui/alert'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldError, FieldLabel } from '@components/ui/field'
import { Separator } from '@components/ui/separator'
import { Textarea } from '@components/ui/textarea'
import { injectHandoff } from '@composables/useHandoff'
import { formatDateTime } from '@utils/date'

import AiLabel from './AiLabel.vue'

const handoff = injectHandoff()
const text = ref('')
const err = ref<string | null>(null)

async function submit() {
  if (!text.value.trim()) {
    err.value = 'Write your restatement of the next steps first.'
    return
  }
  err.value = null
  if (await handoff.restate(text.value.trim())) {
    text.value = ''
  }
}
</script>

<template>
  <Card role="region" aria-labelledby="r-h">
    <CardHeader>
      <CardTitle><h2 id="r-h">Receiver restatements</h2></CardTitle>
    </CardHeader>
    <CardContent class="flex flex-col gap-4">
      <p v-if="!handoff.detail?.restatements.length" class="text-muted-foreground">No restatement yet.</p>
      <article
        v-for="r in handoff.detail?.restatements"
        :key="r.id"
        class="flex flex-col gap-2"
        data-test="restatement"
      >
        <p class="text-sm text-muted-foreground">
          Based on brief v{{ r.brief_version }}, {{ formatDateTime(r.created_at) }}
        </p>
        <p class="whitespace-pre-wrap">{{ r.text }}</p>
        <Alert role="note">
          <SparklesIcon />
          <AlertTitle class="flex flex-wrap items-center gap-2">
            <AiLabel />
            Possible misunderstandings (may be inaccurate; the sender decides)
          </AlertTitle>
          <AlertDescription>
            <ul v-if="r.misunderstandings.length" class="list-disc pl-5">
              <li v-for="(m, i) in r.misunderstandings" :key="i">{{ m }}</li>
            </ul>
            <p v-else>None detected.</p>
          </AlertDescription>
        </Alert>
      </article>
      <template v-if="handoff.can('restate')">
        <Separator />
        <form @submit.prevent="submit">
          <Field :data-invalid="!!err">
            <FieldLabel for="restate">Restate the next steps in your own words</FieldLabel>
            <Textarea id="restate" v-model="text" :aria-invalid="!!err" />
            <FieldError v-if="err">{{ err }}</FieldError>
            <Button type="submit" class="self-start" :disabled="handoff.busy" data-test="restate">
              Submit restatement
            </Button>
          </Field>
        </form>
      </template>
    </CardContent>
  </Card>
</template>

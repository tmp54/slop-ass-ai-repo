<script setup lang="ts">
import { reactive, ref } from 'vue'

import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldError, FieldLabel } from '@components/ui/field'
import { Separator } from '@components/ui/separator'
import { Textarea } from '@components/ui/textarea'
import { injectHandoff } from '@composables/useHandoff'
import { formatDateTime } from '@utils/date'

const handoff = injectHandoff()
const text = ref('')
const askError = ref<string | null>(null)
const answers = reactive<Record<number, string>>({})
const answerErrors = reactive<Record<number, string>>({})

async function ask() {
  if (!text.value.trim()) {
    askError.value = 'Enter a question.'
    return
  }
  askError.value = null
  if (await handoff.ask(text.value.trim())) {
    text.value = ''
  }
}
async function answer(id: number) {
  if (!answers[id]?.trim()) {
    answerErrors[id] = 'Enter an answer.'
    return
  }
  delete answerErrors[id]
  if (await handoff.answer(id, answers[id].trim())) {
    delete answers[id]
  }
}
</script>

<template>
  <Card role="region" aria-labelledby="q-h">
    <CardHeader>
      <CardTitle>
        <h2 id="q-h">Questions ({{ handoff.detail?.questions.length ?? 0 }})</h2>
      </CardTitle>
    </CardHeader>
    <CardContent class="flex flex-col gap-4">
      <p v-if="!handoff.detail?.questions.length" class="text-muted-foreground">No questions yet.</p>
      <ul class="flex flex-col gap-4">
        <li v-for="q in handoff.detail?.questions" :key="q.id" class="flex flex-col gap-2" data-test="question">
          <div class="flex flex-wrap items-center gap-2">
            <span>
              <strong>Q:</strong>
              {{ q.text }}
            </span>
            <span class="text-muted-foreground">({{ formatDateTime(q.created_at) }})</span>
            <Badge :variant="q.answer !== null ? 'secondary' : 'outline'" data-test="question-status">
              {{ q.answer !== null ? 'Answered' : 'Unanswered' }}
            </Badge>
          </div>
          <p v-if="q.answer !== null">
            <strong>A:</strong>
            {{ q.answer }}
          </p>
          <Field v-else-if="handoff.can('answer_question')" :data-invalid="!!answerErrors[q.id]">
            <FieldLabel :for="`ans-${q.id}`">Your answer</FieldLabel>
            <Textarea :id="`ans-${q.id}`" v-model="answers[q.id]" :aria-invalid="!!answerErrors[q.id]" />
            <FieldError v-if="answerErrors[q.id]">{{ answerErrors[q.id] }}</FieldError>
            <Button class="self-start" :disabled="handoff.busy" @click="answer(q.id)">Send answer</Button>
          </Field>
        </li>
      </ul>
      <template v-if="handoff.can('ask_question')">
        <Separator />
        <form @submit.prevent="ask">
          <Field :data-invalid="!!askError">
            <FieldLabel for="q-new">Ask the sender a question</FieldLabel>
            <Textarea id="q-new" v-model="text" :aria-invalid="!!askError" />
            <FieldError v-if="askError">{{ askError }}</FieldError>
            <Button type="submit" class="self-start" :disabled="handoff.busy" data-test="ask">Ask question</Button>
          </Field>
        </form>
      </template>
    </CardContent>
  </Card>
</template>

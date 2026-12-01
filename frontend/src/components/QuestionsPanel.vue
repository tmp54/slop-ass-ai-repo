<script setup lang="ts">
import { reactive, ref } from 'vue'

import { injectHandoff } from '@composables/useHandoff'

import { fmtTime } from '../utils'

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
  <section class="card" aria-labelledby="q-h">
    <h2 id="q-h">Questions ({{ handoff.detail?.questions.length ?? 0 }})</h2>
    <p v-if="!handoff.detail?.questions.length" class="meta">No questions yet.</p>
    <ul class="plain" style="list-style: none; padding: 0">
      <li v-for="q in handoff.detail?.questions" :key="q.id" style="margin-bottom: 1rem" data-test="question">
        <strong>Q:</strong>
        {{ q.text }}
        <span class="meta">({{ fmtTime(q.created_at) }})</span>
        <span
          class="badge question-status"
          :class="q.answer !== null ? 'answered' : 'unanswered'"
          data-test="question-status"
        >
          {{ q.answer !== null ? 'Answered' : 'Unanswered' }}
        </span>
        <div v-if="q.answer !== null">
          <strong>A:</strong>
          {{ q.answer }}
        </div>
        <div v-else-if="handoff.can('answer_question')">
          <label :for="`ans-${q.id}`">Your answer</label>
          <textarea :id="`ans-${q.id}`" v-model="answers[q.id]"></textarea>
          <p v-if="answerErrors[q.id]" class="field-error" role="alert">{{ answerErrors[q.id] }}</p>
          <div class="row">
            <button type="button" class="primary" :disabled="handoff.busy" @click="answer(q.id)">Send answer</button>
          </div>
        </div>
      </li>
    </ul>
    <form v-if="handoff.can('ask_question')" @submit.prevent="ask">
      <label for="q-new">Ask the sender a question</label>
      <textarea id="q-new" v-model="text"></textarea>
      <p v-if="askError" class="field-error" role="alert">{{ askError }}</p>
      <div class="row">
        <button type="submit" class="primary" :disabled="handoff.busy" data-test="ask">Ask question</button>
      </div>
    </form>
  </section>
</template>

<style scoped>
.question-status {
  margin-left: 0.5rem;
}
.answered {
  color: var(--ok);
  background: var(--ok-bg);
}
.unanswered {
  color: var(--warn);
  background: var(--warn-bg);
}
</style>

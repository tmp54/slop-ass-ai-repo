<script setup lang="ts">
import { ref } from 'vue'

import { Button } from '@components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@components/ui/card'
import { Field, FieldDescription, FieldError, FieldLabel } from '@components/ui/field'
import { Separator } from '@components/ui/separator'
import { Textarea } from '@components/ui/textarea'
import { injectHandoff } from '@composables/useHandoff'

const handoff = injectHandoff()
const revision = ref('')
const confirmComment = ref('')
const revErr = ref<string | null>(null)

async function requestRevision() {
  if (!revision.value.trim()) {
    revErr.value = 'Explain what the receiver should correct.'
    return
  }
  revErr.value = null
  if (await handoff.requestRevision(revision.value.trim())) {
    revision.value = ''
  }
}
async function confirm() {
  if (await handoff.confirm(confirmComment.value.trim() || null)) {
    confirmComment.value = ''
  }
}
</script>

<template>
  <Card
    v-if="handoff.can('request_revision') || handoff.can('confirm') || handoff.can('complete')"
    role="region"
    aria-labelledby="sa-h"
  >
    <CardHeader>
      <CardTitle><h2 id="sa-h">Your decision</h2></CardTitle>
      <CardDescription v-if="handoff.events.includes('request_revision') || handoff.events.includes('confirm')">
        Review the receiver's restatement above. Confirm it if it is correct, or request a revision.
      </CardDescription>
      <CardDescription v-if="handoff.events.includes('complete')">
        The restatement is confirmed. Completing is a separate final step.
      </CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-6">
      <template v-if="handoff.events.includes('request_revision') || handoff.events.includes('confirm')">
        <Field>
          <FieldLabel for="conf-c">Confirmation comment</FieldLabel>
          <Textarea id="conf-c" v-model="confirmComment" />
          <FieldDescription>Optional.</FieldDescription>
          <Button class="self-start" :disabled="!handoff.can('confirm')" data-test="confirm" @click="confirm">
            Confirm restatement
          </Button>
        </Field>
        <Separator />
        <Field :data-invalid="!!revErr">
          <FieldLabel for="rev-c">Revision request</FieldLabel>
          <Textarea id="rev-c" v-model="revision" :aria-invalid="!!revErr" />
          <FieldError v-if="revErr">{{ revErr }}</FieldError>
          <FieldDescription v-else>Required.</FieldDescription>
          <Button
            variant="destructive"
            class="self-start"
            :disabled="!handoff.can('request_revision')"
            data-test="revise"
            @click="requestRevision"
          >
            Request revision
          </Button>
        </Field>
      </template>
      <Button
        v-if="handoff.events.includes('complete')"
        class="self-start"
        :disabled="!handoff.can('complete')"
        data-test="complete"
        @click="handoff.complete()"
      >
        Complete handoff
      </Button>
    </CardContent>
  </Card>
</template>

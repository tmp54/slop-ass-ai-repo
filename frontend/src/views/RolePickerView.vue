<script setup lang="ts">
import {
  ArrowRightIcon,
  CheckCircle2Icon,
  FileTextIcon,
  InboxIcon,
  MessagesSquareIcon,
  SendIcon,
  SparklesIcon,
} from '@lucide/vue'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { Badge } from '@components/ui/badge'
import { Button } from '@components/ui/button'
import { Field, FieldContent, FieldLabel, FieldLegend, FieldSet, FieldTitle } from '@components/ui/field'
import { RadioGroup, RadioGroupItem } from '@components/ui/radio-group'
import { useSessionStore } from '@stores/session'
import type { Role } from '@stores/session'

const session = useSessionStore()
const router = useRouter()
const choice = ref<Role | undefined>(session.role ?? undefined)
function pick(r: Role) {
  session.setRole(r)
  void router.push('/handoffs')
}

const roles = [
  {
    role: 'sender',
    icon: SendIcon,
    title: 'I’m handing work over',
    label: 'Sender',
    points: ['Write notes and link PRs', 'Review and approve the AI brief', 'Confirm the receiver got it right'],
  },
  {
    role: 'receiver',
    icon: InboxIcon,
    title: 'I’m picking work up',
    label: 'Receiver',
    points: ['Read the approved brief', 'Ask the sender questions', 'Restate the next steps in your words'],
  },
] as const

const flow = [
  { icon: FileTextIcon, title: 'Sender writes notes', text: 'Progress, decisions, blockers and links.' },
  { icon: SparklesIcon, title: 'AI drafts a brief', text: 'The sender edits and approves it.' },
  { icon: MessagesSquareIcon, title: 'Receiver restates', text: 'The AI flags possible misunderstandings.' },
  { icon: CheckCircle2Icon, title: 'Sender confirms', text: 'Or asks for a revision until it matches.' },
]
</script>

<template>
  <div class="mx-auto flex max-w-4xl flex-col gap-12 py-4 sm:py-10">
    <section class="flex flex-col items-center gap-4 text-center motion-safe:animate-in motion-safe:fade-in-0">
      <Badge variant="outline" class="bg-card px-3 py-1 text-xs">
        <SparklesIcon data-icon="inline-start" class="text-ai" />
        AI-assisted developer handoffs
      </Badge>
      <h1 class="max-w-2xl font-heading text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
        Hand over work without losing the context
      </h1>
      <p class="max-w-xl text-lg text-balance text-muted-foreground">
        Your notes and PRs become a structured brief. The receiver restates it, and the AI checks that you both mean the
        same thing.
      </p>
    </section>

    <form class="flex flex-col items-center gap-6" @submit.prevent="choice && pick(choice)">
      <FieldSet class="w-full">
        <FieldLegend class="mb-4 w-full text-center text-sm! font-medium text-muted-foreground">
          Choose your role
        </FieldLegend>
        <RadioGroup v-model="choice" class="gap-4 sm:grid-cols-2">
          <FieldLabel
            v-for="r in roles"
            :key="r.role"
            :for="`role-${r.role}`"
            class="rounded-2xl! bg-card shadow-xs transition-colors hover:border-primary/50"
          >
            <Field orientation="horizontal" class="gap-4 p-5!">
              <span
                class="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent text-primary"
                aria-hidden="true"
              >
                <component :is="r.icon" class="size-5" />
              </span>
              <FieldContent class="gap-3">
                <FieldTitle class="flex-col items-start gap-0.5">
                  <span class="flex items-center gap-2 text-xs font-medium tracking-wide text-primary uppercase">
                    {{ r.label }}
                    <Badge v-if="session.role === r.role" variant="secondary" class="normal-case">Current</Badge>
                  </span>
                  <span class="font-heading text-lg font-semibold">{{ r.title }}</span>
                </FieldTitle>
                <ul class="flex flex-col gap-1.5 text-sm font-normal text-muted-foreground">
                  <li v-for="pt in r.points" :key="pt" class="flex items-start gap-2">
                    <CheckCircle2Icon class="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
                    {{ pt }}
                  </li>
                </ul>
              </FieldContent>
              <RadioGroupItem :id="`role-${r.role}`" :value="r.role" :data-test="`pick-${r.role}`" />
            </Field>
          </FieldLabel>
        </RadioGroup>
      </FieldSet>
      <Button type="submit" size="lg" :disabled="!choice" data-test="continue">
        {{ choice ? `Continue as ${choice}` : 'Choose a role to continue' }}
        <ArrowRightIcon data-icon="inline-end" />
      </Button>
      <p class="text-center text-xs text-muted-foreground">
        This prototype has no sign-in. You can switch roles at any time from the header.
      </p>
    </form>

    <section aria-labelledby="how-h" class="flex flex-col gap-6">
      <h2 id="how-h" class="text-center font-heading text-xl font-semibold">How a handoff works</h2>
      <ol class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <li v-for="(f, i) in flow" :key="f.title" class="flex gap-3 rounded-xl border bg-card/60 p-4 lg:flex-col">
          <span
            class="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground"
            aria-hidden="true"
          >
            <component :is="f.icon" class="size-4.5" />
          </span>
          <div class="flex flex-col gap-0.5">
            <span class="text-xs text-muted-foreground tabular-nums">Step {{ i + 1 }}</span>
            <span class="font-medium">{{ f.title }}</span>
            <span class="text-sm text-muted-foreground">{{ f.text }}</span>
          </div>
        </li>
      </ol>
    </section>
  </div>
</template>

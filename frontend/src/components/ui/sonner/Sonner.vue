<script lang="ts" setup>
import { CircleCheckIcon, InfoIcon, Loader2Icon, OctagonXIcon, TriangleAlertIcon, XIcon } from '@lucide/vue'
import { reactiveOmit } from '@vueuse/core'
import { cn } from 'cn'
import type { ToasterProps } from 'vue-sonner'
import { Toaster as Sonner } from 'vue-sonner'

const props = defineProps<ToasterProps>()
const delegatedProps = reactiveOmit(props, 'class', 'toastOptions')
</script>

<template>
  <!-- richColors draws from the theme tokens, mixed like the alerts' bg-*/10 and border-*/30, not sonner's palette. -->
  <Sonner
    :class="cn('toaster group', props.class)"
    :style="{
      '--normal-bg': 'var(--popover)',
      '--normal-text': 'var(--popover-foreground)',
      '--normal-border': 'var(--border)',
      '--border-radius': 'var(--radius)',
      '--gray2': 'hsl(var(--popover) / 0.9)',
      '--gray3': 'var(--border)',
      '--gray4': 'var(--border)',
      '--gray5': 'var(--border)',
      '--gray12': 'var(--popover-foreground)',
      '--success-bg': 'color-mix(in oklab, var(--success) 10%, var(--popover))',
      '--success-border': 'color-mix(in oklab, var(--success) 30%, var(--popover))',
      '--success-text': 'var(--success)',
      '--info-bg': 'color-mix(in oklab, var(--primary) 10%, var(--popover))',
      '--info-border': 'color-mix(in oklab, var(--primary) 30%, var(--popover))',
      '--info-text': 'var(--primary)',
      '--warning-bg': 'color-mix(in oklab, var(--warning) 10%, var(--popover))',
      '--warning-border': 'color-mix(in oklab, var(--warning) 30%, var(--popover))',
      '--warning-text': 'var(--warning)',
      '--error-bg': 'color-mix(in oklab, var(--destructive) 10%, var(--popover))',
      '--error-border': 'color-mix(in oklab, var(--destructive) 30%, var(--popover))',
      '--error-text': 'var(--destructive)',
    }"
    :toast-options="
      props.toastOptions ?? {
        classes: {
          toast: 'rounded-2xl',
        },
      }
    "
    v-bind="delegatedProps"
  >
    <template #success-icon>
      <CircleCheckIcon class="size-4" />
    </template>
    <template #info-icon>
      <InfoIcon class="size-4" />
    </template>
    <template #warning-icon>
      <TriangleAlertIcon class="size-4" />
    </template>
    <template #error-icon>
      <OctagonXIcon class="size-4" />
    </template>
    <template #loading-icon>
      <div>
        <Loader2Icon class="size-4 animate-spin" />
      </div>
    </template>
    <template #close-icon>
      <XIcon class="size-4" />
    </template>
  </Sonner>
</template>

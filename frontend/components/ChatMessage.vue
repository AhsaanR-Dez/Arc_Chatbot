<script setup lang="ts">
import { computed, ref } from 'vue'
import type { ChatMessage as Msg } from '~/composables/useChats'
import { renderMarkdown } from '~/utils/markdown'

const props = defineProps<{ message: Msg }>()

const html = computed(() =>
  props.message.role === 'assistant' && !props.message.error
    ? renderMarkdown(props.message.content)
    : ''
)

const copied = ref(false)
async function copy() {
  try {
    await navigator.clipboard.writeText(props.message.content)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {
    // Clipboard unavailable (http context); ignore
  }
}
</script>

<template>
  <!-- User message: right-aligned bubble -->
  <div v-if="message.role === 'user'" class="flex justify-end">
    <div
      class="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-sky-600 px-4 py-2.5 text-[15px] leading-relaxed text-white sm:max-w-[75%]"
    >
      {{ message.content }}
    </div>
  </div>

  <!-- Assistant message: avatar plus rendered markdown -->
  <div v-else class="group flex gap-3">
    <div
      class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-blue-600"
    >
      <svg class="h-4 w-4 text-white" viewBox="0 0 24 24" fill="currentColor">
        <path
          d="M13 2 4.1 12.7c-.4.5-.1 1.3.6 1.3H11l-1.8 7.2c-.2.8.8 1.3 1.3.6L19.9 11c.4-.5.1-1.3-.6-1.3H13l1.8-7.1c.2-.8-.8-1.3-1.3-.6Z"
        />
      </svg>
    </div>

    <div class="min-w-0 flex-1">
      <div
        v-if="message.error"
        class="rounded-xl border border-red-900/60 bg-red-950/40 px-4 py-3 text-sm text-red-300"
      >
        {{ message.content }}
      </div>

      <div
        v-else
        class="prose prose-invert max-w-none prose-p:my-2 prose-pre:my-3 prose-headings:mt-4 prose-headings:mb-2 text-[15px]"
        v-html="html"
      />

      <button
        v-if="!message.error"
        class="mt-1 flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] text-zinc-500 opacity-0 transition hover:bg-zinc-800 hover:text-zinc-300 group-hover:opacity-100"
        @click="copy"
      >
        <svg v-if="!copied" class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <rect x="9" y="9" width="11" height="11" rx="2" />
          <path d="M5 15V5a2 2 0 0 1 2-2h10" />
        </svg>
        <svg v-else class="h-3.5 w-3.5 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="m5 13 4 4L19 7" />
        </svg>
        {{ copied ? 'Copied' : 'Copy' }}
      </button>
    </div>
  </div>
</template>

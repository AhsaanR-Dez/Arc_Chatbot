<script setup lang="ts">
import { nextTick, ref } from 'vue'

const model = defineModel<string>({ default: '' })
const props = defineProps<{ disabled?: boolean }>()
const emit = defineEmits<{ (e: 'send'): void }>()

const textarea = ref<HTMLTextAreaElement | null>(null)

function autoresize() {
  const el = textarea.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}

function send() {
  if (props.disabled || !model.value.trim()) return
  emit('send')
  nextTick(autoresize)
}

function focus() {
  textarea.value?.focus()
}

defineExpose({ focus })
</script>

<template>
  <div
    class="flex items-end gap-2 rounded-2xl border border-zinc-700 bg-zinc-900 p-2 shadow-lg transition focus-within:border-sky-500/70"
  >
    <textarea
      ref="textarea"
      v-model="model"
      rows="1"
      placeholder="Message ArcChat..."
      class="max-h-[200px] flex-1 resize-none bg-transparent px-2 py-1.5 text-[15px] text-zinc-100 placeholder-zinc-500 outline-none"
      @input="autoresize"
      @keydown="onKeydown"
    />
    <button
      class="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-600 text-white transition hover:bg-sky-500 disabled:cursor-not-allowed disabled:bg-zinc-700 disabled:text-zinc-500"
      :disabled="disabled || !model.trim()"
      title="Send"
      @click="send"
    >
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
        <path stroke-linecap="round" stroke-linejoin="round" d="M12 19V5m0 0-6 6m6-6 6 6" />
      </svg>
    </button>
  </div>
</template>

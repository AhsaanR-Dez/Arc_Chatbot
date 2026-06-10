<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

const emit = defineEmits<{ (e: 'navigate'): void }>()

const { chats, activeChatId, selectChat, createChat, deleteChat } = useChats()
const config = useRuntimeConfig()
const apiBase = (config.public.apiBase as string).replace(/\/$/, '')

type Status = 'checking' | 'online' | 'warming' | 'offline'
const status = ref<Status>('checking')
const device = ref('')
let timer: ReturnType<typeof setInterval> | null = null

async function checkHealth() {
  try {
    const data = await $fetch<{ ready: boolean; device?: string; backend?: string }>(
      `${apiBase}/api/health`,
      { timeout: 5000 }
    )
    status.value = data.ready ? 'online' : 'warming'
    device.value = data.ready ? `${data.backend} · ${data.device}` : 'loading model'
  } catch {
    status.value = 'offline'
    device.value = ''
  }
}

onMounted(() => {
  checkHealth()
  timer = setInterval(checkHealth, 8000)
})
onUnmounted(() => {
  if (timer) clearInterval(timer)
})

const statusMeta: Record<Status, { dot: string; label: string }> = {
  checking: { dot: 'bg-zinc-500', label: 'Checking backend' },
  online: { dot: 'bg-emerald-400', label: 'Backend online' },
  warming: { dot: 'bg-amber-400 animate-pulse', label: 'Model warming up' },
  offline: { dot: 'bg-red-500', label: 'Backend offline' },
}

function relativeTime(ts: number): string {
  const diff = Date.now() - ts
  const min = Math.floor(diff / 60000)
  if (min < 1) return 'now'
  if (min < 60) return `${min}m`
  const hr = Math.floor(min / 60)
  if (hr < 24) return `${hr}h`
  return `${Math.floor(hr / 24)}d`
}

function onSelect(id: string) {
  selectChat(id)
  emit('navigate')
}

function onNew() {
  createChat()
  emit('navigate')
}

function onDelete(id: string) {
  if (confirm('Delete this chat?')) deleteChat(id)
}
</script>

<template>
  <aside class="flex h-full w-72 flex-col border-r border-zinc-800 bg-zinc-900">
    <div class="p-3">
      <button
        class="flex w-full items-center gap-2 rounded-xl border border-zinc-700 px-3 py-2.5 text-sm font-medium transition hover:border-sky-500/60 hover:bg-zinc-800"
        @click="onNew"
      >
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" d="M12 5v14M5 12h14" />
        </svg>
        New chat
      </button>
    </div>

    <nav class="flex-1 space-y-0.5 overflow-y-auto px-2 pb-2">
      <p v-if="chats.length === 0" class="px-3 py-6 text-center text-xs text-zinc-500">
        No chats yet. Start one above.
      </p>
      <div
        v-for="chat in [...chats].sort((a, b) => b.updatedAt - a.updatedAt)"
        :key="chat.id"
        class="group flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-sm transition"
        :class="
          chat.id === activeChatId
            ? 'bg-zinc-800 text-zinc-100'
            : 'text-zinc-400 hover:bg-zinc-800/60 hover:text-zinc-200'
        "
        @click="onSelect(chat.id)"
      >
        <span class="flex-1 truncate">{{ chat.title }}</span>
        <span class="text-[10px] text-zinc-600">{{ relativeTime(chat.updatedAt) }}</span>
        <button
          class="hidden shrink-0 rounded p-1 text-zinc-500 transition hover:bg-zinc-700 hover:text-red-400 group-hover:block"
          title="Delete chat"
          @click.stop="onDelete(chat.id)"
        >
          <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M6 7h12M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2m-7 0v12a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V7"
            />
          </svg>
        </button>
      </div>
    </nav>

    <div class="border-t border-zinc-800 px-4 py-3">
      <div class="flex items-center gap-2 text-xs text-zinc-400">
        <span class="h-2 w-2 rounded-full" :class="statusMeta[status].dot" />
        <span>{{ statusMeta[status].label }}</span>
      </div>
      <p v-if="device" class="mt-0.5 pl-4 font-mono text-[10px] text-zinc-600">{{ device }}</p>
    </div>
  </aside>
</template>

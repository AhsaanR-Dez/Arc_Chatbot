<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

const { chats, activeChatId, isGenerating, activeChat, createChat, sendMessage } = useChats()

const input = ref('')
const sidebarOpen = ref(false)
const scrollBox = ref<HTMLElement | null>(null)
const chatInput = ref<{ focus: () => void } | null>(null)

const current = computed(() => activeChat())
const messages = computed(() => current.value?.messages ?? [])

const suggestions = [
  {
    title: 'Reword professionally',
    prompt: 'Reword this to sound professional but not stiff: "hey, the report is gonna be late, my bad"',
  },
  {
    title: 'Draft an email',
    prompt: 'Draft a short, firm email to my landlord about the heating not working for three days.',
  },
  {
    title: 'Explain something',
    prompt: 'Explain the difference between a CVT and a conventional automatic transmission in plain terms.',
  },
]

function scrollToBottom() {
  nextTick(() => {
    scrollBox.value?.scrollTo({ top: scrollBox.value.scrollHeight, behavior: 'smooth' })
  })
}

watch(() => messages.value.length, scrollToBottom)
watch(isGenerating, scrollToBottom)
watch(activeChatId, () => {
  scrollToBottom()
  chatInput.value?.focus()
})

async function onSend() {
  const text = input.value
  input.value = ''
  await sendMessage(text)
}

function useSuggestion(prompt: string) {
  input.value = prompt
  chatInput.value?.focus()
}

function onNewChat() {
  createChat()
  sidebarOpen.value = false
  chatInput.value?.focus()
}
</script>

<template>
  <div class="flex h-dvh overflow-hidden bg-zinc-950">
    <!-- Sidebar: static on desktop, drawer on mobile -->
    <div class="hidden lg:block">
      <ChatSidebar />
    </div>

    <Transition
      enter-active-class="transition-opacity duration-200"
      enter-from-class="opacity-0"
      leave-active-class="transition-opacity duration-200"
      leave-to-class="opacity-0"
    >
      <div v-if="sidebarOpen" class="fixed inset-0 z-40 lg:hidden">
        <div class="absolute inset-0 bg-black/60" @click="sidebarOpen = false" />
        <div class="absolute inset-y-0 left-0">
          <ChatSidebar @navigate="sidebarOpen = false" />
        </div>
      </div>
    </Transition>

    <!-- Main column -->
    <div class="flex min-w-0 flex-1 flex-col">
      <header
        class="flex h-14 shrink-0 items-center gap-3 border-b border-zinc-800 bg-zinc-950/80 px-4 backdrop-blur"
      >
        <button
          class="rounded-lg p-2 text-zinc-400 transition hover:bg-zinc-800 hover:text-zinc-200 lg:hidden"
          title="Menu"
          @click="sidebarOpen = true"
        >
          <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <h1 class="truncate text-sm font-semibold">
          {{ current?.title ?? 'ArcChat' }}
        </h1>
        <span
          class="ml-auto hidden rounded-full border border-zinc-700 px-2.5 py-0.5 font-mono text-[10px] text-zinc-400 sm:block"
        >
          Phi-3-mini · local
        </span>
      </header>

      <!-- Messages -->
      <main ref="scrollBox" class="flex-1 overflow-y-auto">
        <div v-if="messages.length === 0" class="flex h-full items-center justify-center px-4">
          <div class="w-full max-w-2xl text-center">
            <div
              class="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-400 to-blue-600 shadow-lg shadow-sky-500/20"
            >
              <svg class="h-7 w-7 text-white" viewBox="0 0 24 24" fill="currentColor">
                <path
                  d="M13 2 4.1 12.7c-.4.5-.1 1.3.6 1.3H11l-1.8 7.2c-.2.8.8 1.3 1.3.6L19.9 11c.4-.5.1-1.3-.6-1.3H13l1.8-7.1c.2-.8-.8-1.3-1.3-.6Z"
                />
              </svg>
            </div>
            <h2 class="text-xl font-semibold">What can I help with?</h2>
            <p class="mt-1 text-sm text-zinc-500">Running locally on your GPU. Nothing leaves your machine.</p>

            <div class="mt-6 grid gap-2 sm:grid-cols-3">
              <button
                v-for="s in suggestions"
                :key="s.title"
                class="rounded-xl border border-zinc-800 bg-zinc-900/60 p-3 text-left text-sm transition hover:border-sky-500/50 hover:bg-zinc-900"
                @click="useSuggestion(s.prompt)"
              >
                <span class="font-medium text-zinc-200">{{ s.title }}</span>
                <span class="mt-1 line-clamp-2 block text-xs text-zinc-500">{{ s.prompt }}</span>
              </button>
            </div>
          </div>
        </div>

        <div v-else class="mx-auto max-w-3xl space-y-6 px-4 py-6">
          <ChatMessage v-for="m in messages" :key="m.id" :message="m" />
          <TypingIndicator v-if="isGenerating" />
        </div>
      </main>

      <!-- Composer -->
      <footer class="shrink-0 px-4 pb-4 pt-2">
        <div class="mx-auto max-w-3xl">
          <ChatInput ref="chatInput" v-model="input" :disabled="isGenerating" @send="onSend" />
          <p class="mt-2 text-center text-[11px] text-zinc-600">
            ArcChat runs Phi-3-mini on your own hardware. Responses may contain mistakes.
          </p>
        </div>
      </footer>
    </div>
  </div>
</template>

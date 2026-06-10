import { ref, watch } from 'vue'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  error?: boolean
  createdAt: number
}

export interface Chat {
  id: string
  title: string
  messages: ChatMessage[]
  createdAt: number
  updatedAt: number
}

const STORAGE_KEY = 'arcchat:v1'

// Module-level state so every component shares one store
const chats = ref<Chat[]>([])
const activeChatId = ref<string | null>(null)
const isGenerating = ref(false)
let initialised = false

function uid(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
}

function persist() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ chats: chats.value, activeChatId: activeChatId.value })
    )
  } catch {
    // localStorage full or unavailable; the app keeps working in memory
  }
}

function load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return
    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed.chats)) chats.value = parsed.chats
    if (typeof parsed.activeChatId === 'string') activeChatId.value = parsed.activeChatId
  } catch {
    // Corrupt data: start fresh rather than crash
  }
}

export function useChats() {
  if (!initialised) {
    initialised = true
    load()
    watch([chats, activeChatId], persist, { deep: true })
  }

  const config = useRuntimeConfig()
  const apiBase = (config.public.apiBase as string).replace(/\/$/, '')

  function activeChat(): Chat | null {
    return chats.value.find((c) => c.id === activeChatId.value) ?? null
  }

  function createChat(): Chat {
    // Reuse an existing empty chat instead of stacking blanks
    const empty = chats.value.find((c) => c.messages.length === 0)
    if (empty) {
      activeChatId.value = empty.id
      return empty
    }
    const chat: Chat = {
      id: uid(),
      title: 'New chat',
      messages: [],
      createdAt: Date.now(),
      updatedAt: Date.now(),
    }
    chats.value.unshift(chat)
    activeChatId.value = chat.id
    return chat
  }

  function selectChat(id: string) {
    activeChatId.value = id
  }

  function deleteChat(id: string) {
    chats.value = chats.value.filter((c) => c.id !== id)
    if (activeChatId.value === id) {
      activeChatId.value = chats.value[0]?.id ?? null
    }
  }

  async function sendMessage(text: string) {
    const content = text.trim()
    if (!content || isGenerating.value) return

    const chat = activeChat() ?? createChat()

    if (chat.messages.length === 0) {
      chat.title = content.length > 48 ? content.slice(0, 48) + '…' : content
    }

    chat.messages.push({
      id: uid(),
      role: 'user',
      content,
      createdAt: Date.now(),
    })
    chat.updatedAt = Date.now()
    isGenerating.value = true

    // History excludes the new message and any failed turns
    const history = chat.messages
      .slice(0, -1)
      .filter((m) => !m.error)
      .map((m) => ({ role: m.role, content: m.content }))

    try {
      const data = await $fetch<{ response: string }>(`${apiBase}/api/chat`, {
        method: 'POST',
        body: { message: content, history },
        timeout: 180000,
      })
      chat.messages.push({
        id: uid(),
        role: 'assistant',
        content: data.response,
        createdAt: Date.now(),
      })
    } catch (err: any) {
      const detail = err?.data?.detail || err?.message || 'Unknown error'
      chat.messages.push({
        id: uid(),
        role: 'assistant',
        content: `Could not reach the model at ${apiBase}. ${detail}`,
        error: true,
        createdAt: Date.now(),
      })
    } finally {
      chat.updatedAt = Date.now()
      isGenerating.value = false
    }
  }

  return {
    chats,
    activeChatId,
    isGenerating,
    activeChat,
    createChat,
    selectChat,
    deleteChat,
    sendMessage,
  }
}

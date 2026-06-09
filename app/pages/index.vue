<template>
  <div class="flex h-screen bg-gray-50" @click="openConversationMenuId = null">
    <aside class="w-72 bg-gray-900 text-white flex flex-col">
      <div class="p-4 border-b border-gray-700">
        <button
          @click="startNewChat"
          class="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-bold py-2 px-4 rounded flex items-center justify-center gap-2 transition-colors"
          :disabled="isBootstrapping"
        >
          <span>+</span> New Chat
        </button>
      </div>

      <div class="flex-1 overflow-y-auto p-4">
        <div class="flex items-center justify-between mb-3">
          <h3 class="text-xs uppercase text-gray-400 font-semibold">History</h3>
          <span class="text-[11px] text-gray-500">{{ conversations.length }}</span>
        </div>

        <div v-if="isBootstrapping" class="text-sm text-gray-400 py-4">
          Loading history...
        </div>

        <div v-else-if="conversations.length === 0" class="text-sm text-gray-400 py-4">
          No conversations yet.
        </div>

        <ul v-else class="space-y-2">
          <li
            v-for="conversation in conversations"
            :key="conversation.id"
            @click="selectConversation(conversation.id)"
            class="group p-3 rounded cursor-pointer text-sm transition-colors border"
            :class="conversation.id === activeConversationId
              ? 'bg-gray-800 border-gray-600'
              : 'bg-gray-900 border-transparent hover:bg-gray-800'"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="font-medium truncate">
                  {{ conversation.title }}
                </div>
                <div class="text-xs text-gray-400 mt-1">
                  {{ formatConversationDate(conversation.created_at) }}
                </div>
              </div>
              <div class="relative shrink-0">
                <button
                  @click.stop="toggleConversationMenu(conversation.id)"
                  class="h-8 w-8 inline-flex items-center justify-center rounded hover:bg-gray-700 text-gray-300 hover:text-white opacity-0 group-hover:opacity-100 transition-opacity"
                  aria-label="Conversation actions"
                  title="Conversation actions"
                >
                  <svg viewBox="0 0 24 24" class="h-5 w-5" fill="currentColor" aria-hidden="true">
                    <circle cx="5" cy="12" r="1.8" />
                    <circle cx="12" cy="12" r="1.8" />
                    <circle cx="19" cy="12" r="1.8" />
                  </svg>
                </button>

                <div
                  v-if="openConversationMenuId === conversation.id"
                  class="absolute right-0 top-9 z-20 w-36 rounded border border-gray-700 bg-gray-950 py-1 shadow-xl"
                  @click.stop
                >
                  <button
                    @click="renameConversation(conversation)"
                    class="w-full flex items-center gap-2 px-3 py-2 text-left text-sm text-gray-100 hover:bg-gray-800"
                  >
                    <svg viewBox="0 0 24 24" class="h-4 w-4 shrink-0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <path d="M6 3.5h8.5L18 7v13.5H6z" />
                      <path d="M14.5 3.5V7H18" />
                      <path d="m9 15 6.7-6.7 2 2L11 17l-2.5.5z" />
                    </svg>
                    <span>Rename</span>
                  </button>
                  <button
                    @click="deleteConversation(conversation.id)"
                    class="w-full flex items-center gap-2 px-3 py-2 text-left text-sm text-red-300 hover:bg-red-950"
                  >
                    <svg viewBox="0 0 24 24" class="h-4 w-4 shrink-0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <path d="M3 6h18" />
                      <path d="M8 6V4h8v2" />
                      <path d="M6.5 6 7.5 20h9l1-14" />
                      <path d="M10 10v6" />
                      <path d="M14 10v6" />
                    </svg>
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            </div>
          </li>
        </ul>
      </div>

      <div class="p-4 border-t border-gray-700 flex items-center justify-between">
        <span class="text-sm font-medium">User Account</span>
        <button @click="logout" class="text-gray-400 hover:text-white text-sm">Logout</button>
      </div>
    </aside>

    <main class="flex-1 flex flex-col">
      <header class="bg-white border-b p-4 shadow-sm flex items-center justify-between">
        <div>
          <h1 class="text-xl font-semibold text-gray-800">Chatbot Service</h1>
          <p class="text-sm text-gray-500">{{ activeConversationTitle }}</p>
        </div>
        <div v-if="isSending" class="text-sm text-blue-600 font-medium">
          Thinking...
        </div>
      </header>

      <section ref="messagesContainer" class="flex-1 overflow-y-auto p-4 space-y-4">
        <div v-if="messages.length === 0" class="text-center text-gray-400 text-sm py-10">
          Start a conversation by sending a message.
        </div>

        <div
          v-for="message in messages"
          :key="message.id"
          class="flex"
          :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
        >
          <div v-if="message.role === 'user'" class="group flex max-w-2xl flex-col items-end">
            <div
              class="p-3 rounded-lg shadow-sm whitespace-pre-wrap bg-blue-500 text-white"
            >
              {{ message.content }}
            </div>
            <div class="mt-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click="editMessage(message)"
                class="h-8 w-8 inline-flex items-center justify-center rounded border border-gray-700 bg-gray-900 text-white hover:bg-gray-800 shadow"
                aria-label="Edit message"
                title="Edit message"
              >
                <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M6 3.5h8.5L18 7v13.5H6z" />
                  <path d="M14.5 3.5V7H18" />
                  <path d="m9 15 6.7-6.7 2 2L11 17l-2.5.5z" />
                </svg>
              </button>
              <button
                @click="deleteMessage(message.id)"
                class="h-8 w-8 inline-flex items-center justify-center rounded border border-red-500 bg-red-600 text-white hover:bg-red-500 shadow"
                aria-label="Delete message"
                title="Delete message"
              >
                <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M3 6h18" />
                  <path d="M8 6V4h8v2" />
                  <path d="M6.5 6 7.5 20h9l1-14" />
                  <path d="M10 10v6" />
                  <path d="M14 10v6" />
                </svg>
              </button>
            </div>
          </div>

          <div
            v-else
            class="p-3 rounded-lg max-w-2xl shadow-sm whitespace-pre-wrap bg-white border border-gray-200 text-gray-800"
          >
            {{ message.content }}
          </div>
        </div>
      </section>

      <footer class="p-4 bg-white border-t">
        <form @submit.prevent="sendMessage" class="flex gap-2 max-w-4xl mx-auto">
          <select
            v-model="selectedProvider"
            class="w-36 rounded-lg border border-gray-300 bg-white px-3 py-3 text-gray-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            :disabled="isSending || isBootstrapping"
            aria-label="Select model provider"
            title="Select model provider"
          >
            <option value="openai">OpenAI</option>
            <option value="gemini">Gemini</option>
          </select>
          <input
            v-model="newMessage"
            type="text"
            class="flex-1 border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Type your message here..."
            :disabled="isSending || isBootstrapping"
          />
          <button
            type="submit"
            class="bg-blue-500 hover:bg-blue-600 disabled:bg-blue-300 text-white px-6 py-3 rounded-lg font-semibold transition-colors"
            :disabled="isSending || isBootstrapping"
          >
            {{ isSending ? 'Sending...' : 'Send' }}
          </button>
        </form>
      </footer>
    </main>
  </div>
</template>

<script setup>
import { nextTick, onMounted, ref } from 'vue'

const config = useRuntimeConfig()
const token = useCookie('access_token')
const conversations = ref([])
const messages = ref([])
const newMessage = ref('')
const activeConversationId = ref(null)
const activeConversationTitle = ref('No conversation selected')
const isSending = ref(false)
const isBootstrapping = ref(false)
const messagesContainer = ref(null)
const openConversationMenuId = ref(null)
const selectedProvider = ref('openai')

const storageKey = 'chatbot_active_conversation_id'
const providerStorageKey = 'chatbot_selected_provider'

const createLocalMessage = (role, content) => ({
  id: `${role}-${Date.now()}-${Math.random().toString(16).slice(2)}`,
  role,
  content
})

const getErrorMessage = (error, fallback) => {
  const detail = error?.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  if (error instanceof Error && error.message) {
    return error.message
  }

  return fallback
}

const authHeaders = () => {
  if (!token.value) {
    return {}
  }

  return {
    Authorization: `Bearer ${token.value}`,
  }
}

const scrollToBottom = async () => {
  await nextTick()

  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const persistActiveConversationId = (conversationId) => {
  if (!process.client) return
  if (conversationId) {
    localStorage.setItem(storageKey, String(conversationId))
  } else {
    localStorage.removeItem(storageKey)
  }
}

const readPersistedConversationId = () => {
  if (!process.client) return null

  const raw = localStorage.getItem(storageKey)
  if (!raw) return null

  const parsed = Number(raw)
  return Number.isFinite(parsed) ? parsed : null
}

const readPersistedProvider = () => {
  if (!process.client) return 'openai'

  const provider = localStorage.getItem(providerStorageKey)
  return provider === 'gemini' ? 'gemini' : 'openai'
}

const persistProvider = () => {
  if (!process.client) return
  localStorage.setItem(providerStorageKey, selectedProvider.value)
}

const formatConversationDate = (value) => {
  if (!value) return ''
  return new Date(value).toLocaleString()
}

const loadConversations = async () => {
  const data = await $fetch('/conversations', {
    baseURL: config.public.apiBase,
    headers: authHeaders(),
  })

  conversations.value = Array.isArray(data) ? data : []
}

const loadMessages = async (conversationId) => {
  if (!conversationId) {
    messages.value = []
    return
  }

  const data = await $fetch(`/conversations/${conversationId}/messages`, {
    baseURL: config.public.apiBase,
    headers: authHeaders(),
  })

  messages.value = Array.isArray(data)
    ? data.map((message) => ({
        id: message.id,
        role: message.role,
        content: message.content,
      }))
    : []

  await scrollToBottom()
}

const refreshAfterConversationMutation = async (conversationId) => {
  await loadConversations()

  if (!conversationId) {
    if (conversations.value.length > 0) {
      await selectConversation(conversations.value[0].id)
      return
    }

    activeConversationId.value = null
    activeConversationTitle.value = 'No conversation selected'
    messages.value = []
    persistActiveConversationId(null)
    return
  }

  const stillExists = conversations.value.some((conversation) => conversation.id === conversationId)
  if (stillExists) {
    activeConversationId.value = conversationId
    persistActiveConversationId(conversationId)
    syncActiveConversationMeta()
    await loadMessages(conversationId)
    return
  }

  if (conversations.value.length > 0) {
    await selectConversation(conversations.value[0].id)
    return
  }

  activeConversationId.value = null
  activeConversationTitle.value = 'No conversation selected'
  messages.value = []
  persistActiveConversationId(null)
}

const syncActiveConversationMeta = () => {
  const current = conversations.value.find((conversation) => conversation.id === activeConversationId.value)
  activeConversationTitle.value = current?.title || 'New Chat'
}

const toggleConversationMenu = (conversationId) => {
  openConversationMenuId.value = openConversationMenuId.value === conversationId ? null : conversationId
}

const selectConversation = async (conversationId) => {
  openConversationMenuId.value = null
  activeConversationId.value = conversationId
  persistActiveConversationId(conversationId)
  syncActiveConversationMeta()
  await loadMessages(conversationId)
}

const renameConversation = async (conversation) => {
  openConversationMenuId.value = null
  const nextTitle = window.prompt('Enter a new conversation name', conversation.title)
  if (nextTitle === null) return

  const title = nextTitle.trim()
  if (!title) return

  try {
    await $fetch(`/conversations/${conversation.id}`, {
      baseURL: config.public.apiBase,
      method: 'PATCH',
      headers: authHeaders(),
      body: { title },
    })

    await loadConversations()
    if (activeConversationId.value === conversation.id) {
      activeConversationTitle.value = title
    }
  } catch (error) {
    messages.value.push(
      createLocalMessage('assistant', getErrorMessage(error, 'Rename failed'))
    )
  }
}

const deleteConversation = async (conversationId) => {
  openConversationMenuId.value = null
  const ok = window.confirm('Delete this conversation and all of its messages?')
  if (!ok) return

  try {
    await $fetch(`/conversations/${conversationId}`, {
      baseURL: config.public.apiBase,
      method: 'DELETE',
      headers: authHeaders(),
    })

    await refreshAfterConversationMutation(activeConversationId.value === conversationId ? null : activeConversationId.value)
  } catch (error) {
    messages.value.push(
      createLocalMessage('assistant', getErrorMessage(error, 'Delete failed'))
    )
  }
}

const editMessage = async (message) => {
  const nextContent = window.prompt('Edit your message', message.content)
  if (nextContent === null) return

  const content = nextContent.trim()
  if (!content) return

  try {
    await $fetch(`/messages/${message.id}`, {
      baseURL: config.public.apiBase,
      method: 'PATCH',
      headers: authHeaders(),
      body: { content },
    })

    if (activeConversationId.value) {
      await loadMessages(activeConversationId.value)
    }
    await loadConversations()
    syncActiveConversationMeta()
  } catch (error) {
    messages.value.push(
      createLocalMessage('assistant', getErrorMessage(error, 'Edit failed'))
    )
  }
}

const deleteMessage = async (messageId) => {
  const ok = window.confirm('Delete this message and all messages after it?')
  if (!ok) return

  try {
    await $fetch(`/messages/${messageId}`, {
      baseURL: config.public.apiBase,
      method: 'DELETE',
      headers: authHeaders(),
    })

    if (activeConversationId.value) {
      await loadMessages(activeConversationId.value)
    }
    await loadConversations()
    syncActiveConversationMeta()
  } catch (error) {
    messages.value.push(
      createLocalMessage('assistant', getErrorMessage(error, 'Delete failed'))
    )
  }
}

const createConversation = async ({ clearMessages = true, loadMessagesAfterCreate = true } = {}) => {
  const conversation = await $fetch('/conversations', {
    baseURL: config.public.apiBase,
    method: 'POST',
    headers: authHeaders(),
    body: { title: 'New Chat' },
  })

  await loadConversations()

  activeConversationId.value = conversation.id
  persistActiveConversationId(conversation.id)
  syncActiveConversationMeta()

  if (loadMessagesAfterCreate) {
    await loadMessages(conversation.id)
  }

  if (clearMessages) {
    messages.value = []
  }

  await scrollToBottom()
  return conversation
}

const startNewChat = async () => {
  if (isBootstrapping.value || isSending.value) return
  openConversationMenuId.value = null
  await createConversation()
  newMessage.value = ''
}

const ensureConversation = async () => {
  if (activeConversationId.value) {
    return activeConversationId.value
  }

  const conversation = await createConversation({
    clearMessages: false,
    loadMessagesAfterCreate: false,
  })
  return conversation.id
}

const logout = async () => {
  openConversationMenuId.value = null
  token.value = null
  persistActiveConversationId(null)
  activeConversationId.value = null
  conversations.value = []
  messages.value = []
  await navigateTo('/login')
}

const sendMessage = async () => {
  const content = newMessage.value.trim()
  if (!content || isSending.value) return

  isSending.value = true
  newMessage.value = ''

  const optimisticMessage = createLocalMessage('user', content)
  messages.value.push(optimisticMessage)
  await scrollToBottom()

  try {
    const conversationId = await ensureConversation()

    const response = await $fetch(`/conversations/${conversationId}/chat`, {
      baseURL: config.public.apiBase,
      method: 'POST',
      headers: authHeaders(),
      body: {
        content,
        provider: selectedProvider.value,
      },
    })

    if (response?.assistant_message) {
      messages.value.push({
        id: response.assistant_message.id,
        role: response.assistant_message.role,
        content: response.assistant_message.content,
      })
    }

    await loadConversations()
    syncActiveConversationMeta()
    await scrollToBottom()
  } catch (error) {
    messages.value.push(
      createLocalMessage(
        'assistant',
        getErrorMessage(error, 'Send failed')
      )
    )
    await scrollToBottom()
  } finally {
    isSending.value = false
  }
}

const bootstrap = async () => {
  isBootstrapping.value = true

  try {
    selectedProvider.value = readPersistedProvider()
    await loadConversations()

    const persistedConversationId = readPersistedConversationId()
    const conversationExists = conversations.value.some(
      (conversation) => conversation.id === persistedConversationId
    )

    if (conversationExists) {
      await selectConversation(persistedConversationId)
      return
    }

    if (conversations.value.length > 0) {
      await selectConversation(conversations.value[0].id)
      return
    }

    activeConversationId.value = null
    activeConversationTitle.value = 'No conversation selected'
    messages.value = []
  } finally {
    isBootstrapping.value = false
    await scrollToBottom()
  }
}

onMounted(() => {
  bootstrap()
})

watch(selectedProvider, persistProvider)
</script>

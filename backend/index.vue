<template>
  <div class="flex h-screen bg-gray-50">
    <!-- Sidebar -->
    <div class="w-64 bg-gray-900 text-white flex flex-col">
      <div class="p-4 border-b border-gray-700">
        <button @click="createNewChat" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded flex items-center justify-center gap-2 transition-colors">
          <span>+</span> New Chat
        </button>
      </div>
      <div class="flex-1 overflow-y-auto p-4">
        <h3 class="text-xs uppercase text-gray-400 font-semibold mb-2">History</h3>
        <ul class="space-y-2">
          <li v-for="conv in conversations" :key="conv.id" 
              @click="selectConversation(conv)"
              class="p-2 hover:bg-gray-800 rounded cursor-pointer text-sm flex justify-between items-center group"
              :class="{'bg-gray-800': selectedConv?.id === conv.id}">
            <span class="truncate flex-1">{{ conv.title }}</span>
            <!-- Nút xóa đoạn chat -->
            <button @click.stop="deleteChat(conv.id)" class="text-red-500 opacity-0 group-hover:opacity-100 hover:text-red-400 font-bold ml-2">
              X
            </button>
          </li>
        </ul>
      </div>
      <div class="p-4 border-t border-gray-700 flex items-center justify-between">
        <span class="text-sm font-medium truncate">{{ currentUser?.username || 'User Account' }}</span>
        <button @click="logout" class="text-gray-400 hover:text-white text-sm">Logout</button>
      </div>
    </div>

    <!-- Main Chat Area -->
    <div class="flex-1 flex flex-col">
      <!-- Header -->
      <header class="bg-white border-b p-4 shadow-sm flex justify-between items-center">
        <h1 class="text-xl font-semibold text-gray-800">
          {{ selectedConv ? selectedConv.title : 'Chatbot Service' }}
        </h1>
        <!-- Bộ chọn Model AI -->
        <div v-if="selectedConv" class="flex gap-2 items-center">
          <label class="text-sm text-gray-600 font-medium">Model AI:</label>
          <select v-model="selectedProvider" class="border border-gray-300 rounded-md p-1.5 text-sm outline-none focus:ring-2 focus:ring-blue-500">
            <option value="openai">OpenAI (GPT)</option>
            <option value="gemini">Google Gemini</option>
          </select>
        </div>
      </header>

      <!-- Messages Content -->
      <div class="flex-1 overflow-y-auto p-4 space-y-4" ref="messagesContainer">
        <template v-if="selectedConv">
          <div v-for="msg in selectedConv.messages" :key="msg.id" 
               class="flex" :class="msg.role === 'user' ? 'justify-end' : 'justify-start'">
            <div :class="msg.role === 'user' ? 'bg-blue-500 text-white' : 'bg-white border border-gray-200 text-gray-800'"
                 class="p-3 rounded-lg max-w-lg shadow-sm whitespace-pre-wrap">
              {{ msg.content }}
            </div>
          </div>
        </template>
        <div v-else class="flex h-full items-center justify-center text-gray-400">
          Select or create a chat to start messaging
        </div>
      </div>

      <!-- Input Area -->
      <div class="p-4 bg-white border-t">
        <form @submit.prevent="sendMessage" class="flex gap-2 max-w-4xl mx-auto">
          <!-- Vô hiệu hoá Input nếu như bị Hết Quota -->
          <input v-model="newMessage" :disabled="!selectedConv || isQuotaExceeded" type="text" 
                 class="flex-1 border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-red-50 disabled:cursor-not-allowed" 
                 :placeholder="isQuotaExceeded ? 'Đã hết Quota AI. Không thể nhắn tin.' : 'Type your message here...'" />
                 
          <button type="submit" :disabled="!selectedConv || !newMessage.trim() || isQuotaExceeded || isSending"
                  class="bg-blue-500 hover:bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed">
            {{ isSending ? 'Sending...' : 'Send' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRuntimeConfig, useCookie, navigateTo, useFetch } from '#app'

const config = useRuntimeConfig()
const token = useCookie('access_token')

const currentUser = ref(null)
const conversations = ref([])
const selectedConv = ref(null)
const newMessage = ref('')
const selectedProvider = ref('openai')
const isSending = ref(false)
const isQuotaExceeded = ref(false)
const messagesContainer = ref(null)

// Khởi chạy khi load trang
onMounted(async () => {
  if (!token.value) return navigateTo('/login')
  await fetchCurrentUser()
  await fetchConversations()
})

const fetchCurrentUser = async () => {
  const { data, error } = await useFetch('/users/me', {
    baseURL: config.public.apiBase,
    headers: { Authorization: `Bearer ${token.value}` }
  })
  if (data.value) currentUser.value = data.value
  if (error.value) logout()
}

const fetchConversations = async () => {
  const { data } = await useFetch('/conversations', {
    baseURL: config.public.apiBase,
    headers: { Authorization: `Bearer ${token.value}` }
  })
  if (data.value) {
    conversations.value = data.value
    // Tự động focus vào chat đầu tiên nếu chưa chọn gì
    if (conversations.value.length > 0 && !selectedConv.value) {
      selectConversation(conversations.value[0])
    }
  }
}

const createNewChat = async () => {
  const { data } = await useFetch('/conversations', {
    baseURL: config.public.apiBase,
    method: 'POST',
    headers: { Authorization: `Bearer ${token.value}` },
    body: { title: 'New Chat' }
  })
  if (data.value) {
    data.value.messages = [] // Khởi tạo mảng tin nhắn rỗng cho an toàn
    conversations.value.unshift(data.value)
    selectConversation(data.value)
  }
}

const selectConversation = (conv) => {
  selectedConv.value = conv
  isQuotaExceeded.value = false // Reset trạng thái chặn Quota khi đổi chat
  scrollToBottom()
}

const deleteChat = async (id) => {
  if(!confirm("Bạn có chắc chắn muốn xóa đoạn chat này không?")) return
  await useFetch(`/conversations/${id}`, {
    baseURL: config.public.apiBase,
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token.value}` }
  })
  if (selectedConv.value?.id === id) selectedConv.value = null
  await fetchConversations()
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const sendMessage = async () => {
  if (!newMessage.value.trim() || !selectedConv.value || isQuotaExceeded.value) return

  const content = newMessage.value
  newMessage.value = ''
  isSending.value = true

  // 1. Push tạm tin nhắn lên giao diện để trải nghiệm mượt mà
  if (!selectedConv.value.messages) selectedConv.value.messages = []
  selectedConv.value.messages.push({
    id: Date.now(),
    role: 'user',
    content: content
  })
  scrollToBottom()

  // 2. Gửi API sang Backend
  const { data, error } = await useFetch(`/conversations/${selectedConv.value.id}/chat`, {
    baseURL: config.public.apiBase,
    method: 'POST',
    headers: { Authorization: `Bearer ${token.value}` },
    body: { 
      content: content,
      provider: selectedProvider.value // Chuyền Model đang chọn
    }
  })

  isSending.value = false

  if (error.value) {
    // Rút lại tin nhắn vừa push tạm vì gửi thất bại
    selectedConv.value.messages.pop()

    // Bắt lỗi Hết Quota (429) và hiển thị thông báo
    if (error.value.statusCode === 429) {
      isQuotaExceeded.value = true
      alert('THÔNG BÁO: ' + error.value.data.detail)
    } else {
      alert('Lỗi: ' + (error.value.data?.detail || 'Không thể gửi tin nhắn'))
    }
  } else if (data.value) {
    // 3. Thay thế tin nhắn tạm bằng dữ liệu chuẩn từ Database và push phản hồi của AI
    selectedConv.value.messages.pop()
    selectedConv.value.messages.push(data.value.user_message)
    selectedConv.value.messages.push(data.value.assistant_message)
    
    // Refresh lịch sử để tự động đổi tên Title nếu đó là New Chat
    await fetchConversations()
    selectedConv.value = conversations.value.find(c => c.id === selectedConv.value.id)
    scrollToBottom()
  }
}

const logout = () => {
  token.value = null
  navigateTo('/login')
}
</script>
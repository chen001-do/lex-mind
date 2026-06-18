<template>
  <div class="chat-view" ref="chatViewRef">
    <!-- Header -->
    <header class="chat-view__header">
      <h1 class="chat-view__title">法律问答</h1>
      <button
        class="chat-view__new-btn"
        @click="newSession"
        :disabled="loading || messages.length === 0"
      >
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 5v14"></path>
          <path d="M5 12h14"></path>
        </svg>
        新会话
      </button>
    </header>

    <!-- Body -->
    <div class="chat-view__body" ref="messagesContainerRef">
      <!-- Welcome state -->
      <div v-if="messages.length === 0 && !loading" class="chat-view__welcome">
        <div class="welcome-icon">&#9878;</div>
        <h2 class="welcome-title">法智 LexMind</h2>
        <p class="welcome-subtitle">您的智能法律助手，基于中国法律知识库提供专业法律咨询</p>
        <div class="welcome-chips">
          <button
            v-for="q in suggestedQuestions"
            :key="q"
            class="welcome-chip"
            @click="sendSuggested(q)"
          >
            {{ q }}
          </button>
        </div>
      </div>

      <!-- Message list -->
      <div v-if="messages.length > 0" class="chat-view__messages">
        <ChatBubble
          v-for="msg in messages"
          :key="msg.id"
          :role="msg.role"
          :content="msg.content"
          :time="msg.time"
        />

        <!-- Streaming bubble -->
        <ChatBubble
          v-if="streamingContent"
          role="assistant"
          :content="streamingContent"
          :time="streamingTime"
        />
      </div>
    </div>

    <!-- Bottom input -->
    <ChatInput
      v-model="inputMessage"
      :loading="loading"
      :disabled="loading"
      @send="sendMessage"
      ref="chatInputRef"
    />
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ChatBubble from '../components/ChatBubble.vue'
import ChatInput from '../components/ChatInput.vue'

const route = useRoute()
const router = useRouter()

const suggestedQuestions = [
  '合同违约金过高如何处理？',
  '劳动争议的诉讼时效是多久？',
  '公司违法解除劳动合同的赔偿标准？',
  '离婚财产分割的基本原则是什么？',
]

const messagesContainerRef = ref(null)
const chatInputRef = ref(null)

const messages = ref([])
const inputMessage = ref('')
const loading = ref(false)
const streamingContent = ref('')
const streamingTime = ref('')
const threadId = ref('')

function generateThreadId() {
  return 'legal_' + Math.random().toString(36).substring(2, 10)
}

function formatTime() {
  return new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function scrollToBottom() {
  nextTick(() => {
    const el = messagesContainerRef.value
    if (el) {
      el.scrollTop = el.scrollHeight
    }
  })
}

async function loadThread(tid) {
  threadId.value = tid
  messages.value = []
  streamingContent.value = ''
  try {
    const resp = await fetch(`/api/v1/chat/messages?thread_id=${tid}`)
    if (resp.ok) {
      const data = await resp.json()
      if (data.messages && Array.isArray(data.messages)) {
        messages.value = data.messages.map((m, i) => ({
          id: tid + '_' + i,
          role: m.role,
          content: m.content,
          time: '',
        }))
      }
    }
  } catch {
    // Thread may not exist yet
  }
  scrollToBottom()
}

async function newSession() {
  if (loading.value) return
  messages.value = []
  streamingContent.value = ''
  threadId.value = generateThreadId()
  inputMessage.value = ''
  router.replace({ path: '/', query: { thread: threadId.value } })
  nextTick(() => {
    chatInputRef.value?.focus()
  })
}

async function sendMessage(text) {
  if (loading.value || !text.trim()) return

  const userContent = text.trim()
  const now = formatTime()

  messages.value.push({
    id: 'u_' + Date.now(),
    role: 'user',
    content: userContent,
    time: now,
  })
  scrollToBottom()

  inputMessage.value = ''

  loading.value = true
  streamingContent.value = ''
  streamingTime.value = now

  try {
    const resp = await fetch('/api/v1/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: userContent,
        image_url: '',
        thread_id: threadId.value,
      }),
    })

    if (!resp.ok) {
      throw new Error(`API error: ${resp.status}`)
    }

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      streamingContent.value += decoder.decode(value, { stream: true })
      scrollToBottom()
    }
  } catch (err) {
    console.error('Stream error:', err)
    streamingContent.value += '\n\n> *请求中断，请重试*'
  }

  if (streamingContent.value) {
    messages.value.push({
      id: 'a_' + Date.now(),
      role: 'assistant',
      content: streamingContent.value,
      time: formatTime(),
    })
  } else {
    messages.value.push({
      id: 'a_' + Date.now(),
      role: 'assistant',
      content: '抱歉，未能获取到回复。',
      time: formatTime(),
    })
  }

  streamingContent.value = ''
  loading.value = false
  scrollToBottom()
}

function sendSuggested(q) {
  sendMessage(q)
}

// 监听路由变化来切换会话
watch(() => route.query.thread, (newThread) => {
  if (newThread && newThread !== threadId.value) {
    loadThread(newThread)
  } else if (!newThread && threadId.value) {
    // 回到新对话
    messages.value = []
    streamingContent.value = ''
    threadId.value = generateThreadId()
  }
}, { immediate: false })

onMounted(() => {
  const tid = route.query.thread
  if (tid) {
    loadThread(tid)
  } else {
    threadId.value = generateThreadId()
    router.replace({ path: '/', query: { thread: threadId.value } })
  }
})
</script>

<style scoped>
.chat-view {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--bg);
}

/* Header */
.chat-view__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.chat-view__title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: 0.03em;
}

.chat-view__new-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 0.85rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: var(--font-sans);
}

.chat-view__new-btn:hover:not(:disabled) {
  border-color: var(--primary-light);
  color: var(--primary-light);
  background: rgba(44, 82, 130, 0.04);
}

.chat-view__new-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Body */
.chat-view__body {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}

/* Welcome state */
.chat-view__welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 70vh;
  text-align: center;
  animation: welcomeFadeIn 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes welcomeFadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.welcome-icon {
  font-size: 5rem;
  color: var(--accent);
  filter: drop-shadow(0 4px 12px rgba(200, 144, 46, 0.3));
  margin-bottom: 20px;
  animation: iconFloat 3s ease-in-out infinite;
}

@keyframes iconFloat {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}

.welcome-title {
  font-size: 2rem;
  font-weight: 800;
  color: var(--primary);
  letter-spacing: 0.04em;
  margin-bottom: 10px;
}

.welcome-subtitle {
  font-size: 0.95rem;
  color: var(--text-secondary);
  max-width: 440px;
  line-height: 1.7;
  margin-bottom: 36px;
}

.welcome-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: center;
  max-width: 640px;
}

.welcome-chip {
  padding: 10px 20px;
  border-radius: 100px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 0.88rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: var(--font-sans);
  white-space: nowrap;
}

.welcome-chip:hover {
  border-color: var(--accent);
  color: var(--accent);
  background: rgba(200, 144, 46, 0.05);
  transform: translateY(-2px);
  box-shadow: 0 4px 14px rgba(200, 144, 46, 0.12);
}

.welcome-chip:active {
  transform: translateY(0);
}

/* Messages area */
.chat-view__messages {
  max-width: 820px;
  margin: 0 auto;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .chat-view__header {
    padding: 12px 16px;
  }
  .chat-view__title {
    font-size: 1rem;
  }
  .chat-view__new-btn {
    padding: 6px 12px;
    font-size: 0.8rem;
    gap: 4px;
  }
  .chat-view__new-btn svg { width: 13px; height: 13px; }

  .chat-view__body {
    padding: 12px 8px;
  }

  .chat-view__welcome {
    min-height: 55vh;
    padding: 0 16px;
  }
  .welcome-icon { font-size: 3.5rem; }
  .welcome-title { font-size: 1.4rem; }
  .welcome-subtitle { font-size: 0.85rem; }
  .welcome-chips { gap: 8px; }
  .welcome-chip {
    padding: 8px 14px;
    font-size: 0.8rem;
  }

  .chat-view__messages {
    max-width: 100%;
  }
}

@media (max-width: 380px) {
  .chat-view__header {
    padding: 10px 12px;
  }
  .chat-view__body {
    padding: 8px 4px;
  }
  .welcome-icon { font-size: 2.8rem; }
  .welcome-title { font-size: 1.2rem; }
  .welcome-chip {
    padding: 7px 12px;
    font-size: 0.75rem;
  }
}
</style>

<template>
  <div class="chat-view" ref="chatViewRef">
    <header class="chat-view__header">
      <h1 class="chat-view__title">法律问答</h1>
      <button class="chat-view__new-btn" @click="newSession" :disabled="loading || messages.length === 0">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 5v14"/><path d="M5 12h14"/>
        </svg>
        新会话
      </button>
    </header>

    <div class="chat-view__body" ref="messagesContainerRef">
      <div v-if="messages.length === 0 && !loading" class="chat-view__welcome">
        <div class="welcome-icon">
          <svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>
          </svg>
        </div>
        <h2 class="welcome-title">法智 LexMind</h2>
        <p class="welcome-subtitle">专业法律AI助手，基于中国法律知识库提供智能法律咨询</p>
        <div class="welcome-chips">
          <button v-for="q in suggestedQuestions" :key="q" class="welcome-chip" @click="sendSuggested(q)">{{ q }}</button>
        </div>
      </div>

      <div v-if="messages.length > 0" class="chat-view__messages">
        <ChatBubble v-for="msg in messages" :key="msg.id" :role="msg.role" :content="msg.content" :time="msg.time" />

        <!-- Retrieval status -->
        <div v-if="loading && retrievalStatus" class="retrieval-status">
          <div class="retrieval-phase">
            <span class="retrieval-spinner"></span>
            <span class="retrieval-message">{{ retrievalStatus.message }}</span>
          </div>
          <div v-if="retrievalStatus.detail" class="retrieval-detail">{{ retrievalStatus.detail }}</div>
          <div v-if="retrievalStatus.keywords?.length" class="retrieval-keywords">
            <span v-for="k in retrievalStatus.keywords" :key="k" class="retrieval-keyword">{{ k }}</span>
          </div>
        </div>

        <!-- Found sources -->
        <div v-if="retrievalSources.length > 0" class="retrieval-sources">
          <div class="rs-header">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <span>检索到 {{ retrievalSources.length }} 条法条依据</span>
          </div>
          <div v-for="(s, i) in retrievalSources" :key="i" class="rs-item">
            <span class="rs-source">{{ s.source }}</span>
            <span v-if="s.statute" class="rs-statute">{{ s.statute }}</span>
            <span class="rs-snippet">{{ s.snippet }}</span>
          </div>
        </div>

        <!-- Streaming bubble -->
        <ChatBubble v-if="streamingContent" role="assistant" :content="streamingContent" :time="streamingTime" />
      </div>
    </div>

    <ChatInput v-model="inputMessage" :loading="loading" :disabled="loading" @send="sendMessage" ref="chatInputRef" />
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

const retrievalStatus = ref(null)
const retrievalSources = ref([])

function generateThreadId() { return 'legal_' + Math.random().toString(36).substring(2, 10) }
function formatTime() { return new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }) }

function scrollToBottom() {
  nextTick(() => { const el = messagesContainerRef.value; if (el) el.scrollTop = el.scrollHeight })
}

function parseSSE(buffer) {
  const events = []
  const parts = buffer.split('\n\n')
  for (const part of parts) {
    if (!part.trim()) continue
    const lines = part.split('\n')
    let event = '', data = ''
    for (const line of lines) {
      if (line.startsWith('event: ')) event = line.slice(7).trim()
      else if (line.startsWith('data: ')) data = line.slice(6).trim()
    }
    if (event && data) events.push({ event, data })
  }
  return events
}

async function loadThread(tid) {
  threadId.value = tid; messages.value = []; streamingContent.value = ''; retrievalSources.value = []; retrievalStatus.value = null
  try {
    const resp = await fetch(`/api/v1/chat/messages?thread_id=${tid}`)
    if (resp.ok) {
      const data = await resp.json()
      if (data.messages && Array.isArray(data.messages)) {
        messages.value = data.messages.map((m, i) => ({ id: tid + '_' + i, role: m.role, content: m.content, time: '' }))
      }
    }
  } catch { /* thread may not exist yet */ }
  scrollToBottom()
}

async function newSession() {
  if (loading.value) return
  messages.value = []; streamingContent.value = ''; retrievalSources.value = []; retrievalStatus.value = null
  threadId.value = generateThreadId(); inputMessage.value = ''
  router.replace({ path: '/', query: { thread: threadId.value } })
  nextTick(() => { chatInputRef.value?.focus() })
}

async function sendMessage(text) {
  if (loading.value || !text.trim()) return
  const userContent = text.trim()
  const now = formatTime()
  messages.value.push({ id: 'u_' + Date.now(), role: 'user', content: userContent, time: now })
  scrollToBottom()
  inputMessage.value = ''
  loading.value = true; streamingContent.value = ''; streamingTime.value = now
  retrievalStatus.value = null; retrievalSources.value = []

  try {
    const resp = await fetch('/api/v1/chat/stream', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: userContent, image_url: '', thread_id: threadId.value })
    })
    if (!resp.ok) throw new Error(`API error: ${resp.status}`)

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // Parse complete SSE events
      const lastDoubleNewline = buffer.lastIndexOf('\n\n')
      if (lastDoubleNewline === -1) continue

      const complete = buffer.slice(0, lastDoubleNewline + 2)
      buffer = buffer.slice(lastDoubleNewline + 2)

      const events = parseSSE(complete)
      for (const { event, data } of events) {
        try {
          const payload = JSON.parse(data)
          switch (event) {
            case 'status':
              retrievalStatus.value = payload
              scrollToBottom()
              break
            case 'sources':
              retrievalSources.value = payload
              scrollToBottom()
              break
            case 'content':
              streamingContent.value += payload.text
              scrollToBottom()
              break
            case 'error':
              streamingContent.value += payload.message
              scrollToBottom()
              break
            case 'done':
              break
          }
        } catch (e) {
          // Non-JSON content — treat as raw text (backward compat)
          if (event === 'content' || !event) {
            streamingContent.value += data
            scrollToBottom()
          }
        }
      }
    }
    // Process any remaining buffer
    if (buffer.trim()) {
      const events = parseSSE(buffer)
      for (const { event, data } of events) {
        try {
          const payload = JSON.parse(data)
          if (event === 'content') streamingContent.value += payload.text
        } catch { /* ignore */ }
      }
    }
  } catch (err) {
    console.error('Stream error:', err)
    streamingContent.value += '\n\n> *请求中断，请重试*'
  }

  if (streamingContent.value) {
    messages.value.push({ id: 'a_' + Date.now(), role: 'assistant', content: streamingContent.value, time: formatTime() })
  } else {
    messages.value.push({ id: 'a_' + Date.now(), role: 'assistant', content: '抱歉，未能获取到回复。', time: formatTime() })
  }
  streamingContent.value = ''; loading.value = false; retrievalStatus.value = null; retrievalSources.value = []
  scrollToBottom()
}

function sendSuggested(q) { sendMessage(q) }

watch(() => route.query.thread, (newThread) => {
  if (newThread && newThread !== threadId.value) { loadThread(newThread) }
  else if (!newThread && threadId.value) { messages.value = []; streamingContent.value = ''; retrievalSources.value = []; retrievalStatus.value = null; threadId.value = generateThreadId() }
}, { immediate: false })

onMounted(() => {
  const tid = route.query.thread
  if (tid) { loadThread(tid) }
  else { threadId.value = generateThreadId(); router.replace({ path: '/', query: { thread: threadId.value } }) }
})
</script>

<style scoped>
.chat-view { display: flex; flex-direction: column; height: 100vh; background: var(--bg); }

.chat-view__header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 16px 24px; background: var(--bg-card); border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.chat-view__title { font-family: var(--font-heading); font-size: 1.2rem; font-weight: 700; color: var(--text); letter-spacing: 0.03em; }

.chat-view__new-btn {
  display: flex; align-items: center; gap: 6px; padding: 8px 16px; border-radius: 10px;
  border: 1px solid var(--border); background: var(--bg-card); color: var(--text-secondary);
  font-size: 0.85rem; font-weight: 500; cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); font-family: var(--font-sans);
}
.chat-view__new-btn:hover:not(:disabled) { border-color: var(--primary-light); color: var(--primary-light); background: rgba(30,58,138,0.04); }
.chat-view__new-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.chat-view__body { flex: 1; overflow-y: auto; padding: 20px 24px; }

/* Welcome */
.chat-view__welcome {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-height: 70vh; text-align: center; animation: welcomeIn 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}
@keyframes welcomeIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.welcome-icon { color: var(--accent); margin-bottom: 24px; animation: float 3.5s ease-in-out infinite; }
@keyframes float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
.welcome-title { font-family: var(--font-heading); font-size: 2.4rem; font-weight: 700; color: var(--primary); letter-spacing: 0.05em; margin-bottom: 12px; }
.welcome-subtitle { font-size: 0.95rem; color: var(--text-secondary); max-width: 440px; line-height: 1.7; margin-bottom: 40px; }
.welcome-chips { display: flex; flex-wrap: wrap; gap: 12px; justify-content: center; max-width: 680px; }
.welcome-chip {
  padding: 10px 22px; border-radius: 100px; border: 1.5px solid var(--border);
  background: var(--bg-card); color: var(--text-secondary); font-size: 0.88rem; font-weight: 500;
  cursor: pointer; transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1); font-family: var(--font-sans); white-space: nowrap;
}
.welcome-chip:hover { border-color: var(--accent); color: var(--accent); background: rgba(180,83,9,0.05); transform: translateY(-2px); box-shadow: 0 4px 14px rgba(180,83,9,0.1); }
.welcome-chip:active { transform: translateY(0); }

.chat-view__messages { max-width: 820px; margin: 0 auto; }

/* Retrieval status */
.retrieval-status {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px;
  padding: 14px 18px; margin-bottom: 12px; animation: slideIn 0.25s ease-out;
}
@keyframes slideIn { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: translateY(0); } }
.retrieval-phase { display: flex; align-items: center; gap: 10px; }
.retrieval-spinner {
  width: 16px; height: 16px; border: 2px solid var(--border); border-top-color: var(--accent);
  border-radius: 50%; animation: spin 0.8s linear infinite; flex-shrink: 0;
}
@keyframes spin { to { transform: rotate(360deg); } }
.retrieval-message { font-size: 0.88rem; font-weight: 600; color: var(--text); }
.retrieval-detail { margin-top: 6px; font-size: 0.8rem; color: var(--text-secondary); padding-left: 26px; }
.retrieval-keywords { margin-top: 8px; padding-left: 26px; display: flex; flex-wrap: wrap; gap: 6px; }
.retrieval-keyword {
  font-size: 0.72rem; padding: 2px 10px; border-radius: 20px;
  background: rgba(30,58,138,0.06); color: var(--primary); font-weight: 500;
}

/* Sources */
.retrieval-sources {
  background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 12px;
  padding: 14px 18px; margin-bottom: 12px; animation: slideIn 0.3s ease-out;
}
.rs-header {
  display: flex; align-items: center; gap: 6px; font-weight: 700; font-size: 0.8rem;
  text-transform: uppercase; letter-spacing: 0.04em; color: #B45309; margin-bottom: 10px;
}
.rs-item {
  padding: 8px 0; border-bottom: 1px solid rgba(253,230,138,0.5);
  display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px;
}
.rs-item:last-child { border-bottom: none; padding-bottom: 0; }
.rs-source { font-size: 0.8rem; font-weight: 600; color: #78350F; flex-shrink: 0; }
.rs-statute {
  font-size: 0.72rem; padding: 1px 8px; border-radius: 4px;
  background: rgba(180,83,9,0.1); color: #92400E; font-weight: 500;
}
.rs-snippet {
  font-size: 0.78rem; color: #A16207; line-height: 1.5; width: 100%;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}

@media (max-width: 768px) {
  .chat-view__header { padding: 12px 16px; }
  .chat-view__title { font-size: 1.05rem; }
  .chat-view__new-btn { padding: 6px 12px; font-size: 0.8rem; gap: 4px; }
  .chat-view__new-btn svg { width: 13px; height: 13px; }
  .chat-view__body { padding: 12px 8px; }
  .chat-view__welcome { min-height: 55vh; padding: 0 16px; }
  .welcome-icon svg { width: 56px; height: 56px; }
  .welcome-title { font-size: 1.6rem; }
  .welcome-subtitle { font-size: 0.85rem; }
  .welcome-chips { gap: 8px; }
  .welcome-chip { padding: 8px 16px; font-size: 0.8rem; }
  .chat-view__messages { max-width: 100%; }
  .retrieval-status { padding: 10px 14px; }
  .retrieval-sources { padding: 10px 14px; }
}

@media (max-width: 380px) {
  .chat-view__header { padding: 10px 12px; }
  .chat-view__body { padding: 8px 4px; }
  .welcome-icon svg { width: 44px; height: 44px; }
  .welcome-title { font-size: 1.3rem; }
  .welcome-chip { padding: 7px 14px; font-size: 0.75rem; }
}
</style>

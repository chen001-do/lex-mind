<template>
  <div class="chat-bubble" :class="[`chat-bubble--${role}`]">
    <div v-if="role === 'assistant'" class="chat-bubble__avatar">
      <span class="avatar-icon">&#9878;</span>
    </div>
    <div class="chat-bubble__body">
      <div class="chat-bubble__content" v-html="renderedContent"></div>
      <div class="chat-bubble__time">{{ formattedTime }}</div>
    </div>
    <div v-if="role === 'user'" class="chat-bubble__avatar chat-bubble__avatar--user">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
        <circle cx="12" cy="7" r="4"></circle>
      </svg>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  role: {
    type: String,
    default: 'assistant',
    validator: (v) => ['user', 'assistant'].includes(v),
  },
  content: {
    type: String,
    default: '',
  },
  time: {
    type: String,
    default: '',
  },
})

const renderedContent = computed(() => {
  if (!props.content) return ''
  return marked.parse(props.content)
})

const formattedTime = computed(() => {
  if (props.time) return props.time
  return new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
})
</script>

<style scoped>
.chat-bubble {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: bubbleIn 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes bubbleIn {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* Assistant (left-aligned) */
.chat-bubble--assistant {
  flex-direction: row;
  justify-content: flex-start;
}

.chat-bubble--assistant .chat-bubble__content {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 4px 16px 16px 16px;
  color: var(--text);
  padding: 16px 20px;
}

/* User (right-aligned) */
.chat-bubble--user {
  flex-direction: row-reverse;
  justify-content: flex-start;
}

.chat-bubble--user .chat-bubble__content {
  background: var(--primary);
  color: #fff;
  border-radius: 16px 4px 16px 16px;
  padding: 16px 20px;
}

/* Avatar */
.chat-bubble__avatar {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
  margin-top: 2px;
}

.chat-bubble--assistant .chat-bubble__avatar {
  background: linear-gradient(135deg, #1a365d 0%, #2c5282 100%);
  color: #fff;
}

.chat-bubble--user .chat-bubble__avatar {
  background: var(--accent);
  color: #fff;
}

/* Body */
.chat-bubble__body {
  max-width: 72%;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.chat-bubble--user .chat-bubble__body {
  align-items: flex-end;
}

/* Content / Markdown */
.chat-bubble__content {
  font-size: 0.95rem;
  line-height: 1.75;
  word-break: break-word;
  overflow-wrap: break-word;
}

.chat-bubble__content :deep(p) {
  margin-bottom: 0.75em;
}
.chat-bubble__content :deep(p:last-child) {
  margin-bottom: 0;
}

.chat-bubble__content :deep(strong) {
  font-weight: 700;
}

.chat-bubble__content :deep(em) {
  font-style: italic;
}

.chat-bubble__content :deep(code) {
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.85em;
  background: rgba(0, 0, 0, 0.06);
  padding: 2px 6px;
  border-radius: 4px;
}

.chat-bubble--user .chat-bubble__content :deep(code) {
  background: rgba(255, 255, 255, 0.15);
}

.chat-bubble__content :deep(pre) {
  background: rgba(0, 0, 0, 0.05);
  border-radius: 8px;
  padding: 14px 16px;
  overflow-x: auto;
  margin: 0.75em 0;
}

.chat-bubble__content :deep(pre code) {
  background: none;
  padding: 0;
}

/* blockquote - for legal statute references */
.chat-bubble__content :deep(blockquote) {
  border-left: 3px solid var(--accent);
  margin: 0.75em 0;
  padding: 12px 16px;
  background: rgba(200, 144, 46, 0.06);
  border-radius: 0 8px 8px 0;
  color: var(--text-secondary);
  font-size: 0.9em;
}

.chat-bubble__content :deep(ul),
.chat-bubble__content :deep(ol) {
  padding-left: 1.5em;
  margin-bottom: 0.75em;
}

.chat-bubble__content :deep(li) {
  margin-bottom: 0.35em;
}

.chat-bubble__content :deep(a) {
  color: var(--primary-light);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.chat-bubble--user .chat-bubble__content :deep(a) {
  color: var(--accent-light);
}

.chat-bubble__content :deep(h1),
.chat-bubble__content :deep(h2),
.chat-bubble__content :deep(h3) {
  margin: 1em 0 0.5em;
  font-weight: 700;
  line-height: 1.35;
}

.chat-bubble__content :deep(h1) { font-size: 1.2em; }
.chat-bubble__content :deep(h2) { font-size: 1.1em; }
.chat-bubble__content :deep(h3) { font-size: 1.05em; }

.chat-bubble__content :deep(hr) {
  border: none;
  border-top: 1px solid var(--border);
  margin: 1em 0;
}

.chat-bubble__content :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.75em 0;
  font-size: 0.9em;
}

.chat-bubble__content :deep(th),
.chat-bubble__content :deep(td) {
  border: 1px solid var(--border);
  padding: 8px 12px;
  text-align: left;
}

.chat-bubble__content :deep(th) {
  background: rgba(0, 0, 0, 0.03);
  font-weight: 600;
}

/* Time */
.chat-bubble__time {
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-top: 4px;
  padding: 0 4px;
}

.chat-bubble--user .chat-bubble__time {
  text-align: right;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .chat-bubble {
    gap: 8px;
    margin-bottom: 14px;
  }
  .chat-bubble__avatar {
    width: 30px; height: 30px;
    font-size: 1rem;
    border-radius: 8px;
  }
  .chat-bubble__body {
    max-width: 82%;
  }
  .chat-bubble__content {
    padding: 12px 14px !important;
    font-size: 0.88rem;
    line-height: 1.7;
  }
  .chat-bubble__time {
    font-size: 0.68rem;
  }
}

@media (max-width: 380px) {
  .chat-bubble__body {
    max-width: 88%;
  }
  .chat-bubble__content {
    padding: 10px 12px !important;
    font-size: 0.85rem;
  }
  .chat-bubble__avatar {
    width: 26px; height: 26px;
  }
}
</style>

<template>
  <div class="chat-bubble" :class="[`chat-bubble--${role}`]">
    <div v-if="role === 'assistant'" class="chat-bubble__avatar">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="10"/>
        <line x1="12" y1="8" x2="12" y2="16"/>
        <line x1="8" y1="12" x2="16" y2="12"/>
      </svg>
    </div>
    <div class="chat-bubble__body">
      <!-- Thinking indicator -->
      <div v-if="role === 'assistant' && isThinking" class="chat-bubble__thinking">
        <span class="thinking-dot"></span>
        <span class="thinking-dot"></span>
        <span class="thinking-dot"></span>
        <span class="thinking-label">检索中...</span>
      </div>

      <!-- Sources / 检索到的法条 -->
      <div v-if="role === 'assistant' && sourceSection" class="chat-bubble__sources">
        <div class="sources-header">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
          </svg>
          <span>检索来源</span>
        </div>
        <div class="sources-content" v-html="sourceSection"></div>
      </div>

      <!-- Main answer -->
      <div class="chat-bubble__content" v-html="answerSection"></div>

      <div class="chat-bubble__time">{{ formattedTime }}</div>
    </div>
    <div v-if="role === 'user'" class="chat-bubble__avatar chat-bubble__avatar--user">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
        <circle cx="12" cy="7" r="4"/>
      </svg>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  role: { type: String, default: 'assistant', validator: (v) => ['user', 'assistant'].includes(v) },
  content: { type: String, default: '' },
  time: { type: String, default: '' },
  isThinking: { type: Boolean, default: false },
})

const sourceSection = computed(() => {
  if (!props.content || props.role !== 'assistant') return ''
  const m = props.content.match(/(?:📜|1\.)\s*\*?\*?相关法条\*?\*?[\s\S]*?(?=(?:⚖️|2\.)\s*\*?\*?法律分析|$)/)
  return m ? marked.parse(m[0].trim()) : ''
})

const answerSection = computed(() => {
  if (!props.content) return ''
  if (props.role === 'user') return marked.parse(props.content)
  const m = props.content.match(/(?:📜|1\.)\s*\*?\*?相关法条\*?\*?[\s\S]*?(?=(?:⚖️|2\.)\s*\*?\*?法律分析|$)/)
  let answer = props.content
  if (m) answer = props.content.replace(m[0], '').trim()
  return marked.parse(answer)
})

const formattedTime = computed(() => {
  if (props.time) return props.time
  return new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
})
</script>

<style scoped>
.chat-bubble { display: flex; gap: 12px; margin-bottom: 20px; animation: bubbleIn 0.35s cubic-bezier(0.4, 0, 0.2, 1); }

@keyframes bubbleIn { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: translateY(0); } }

.chat-bubble--assistant { flex-direction: row; justify-content: flex-start; }
.chat-bubble--assistant .chat-bubble__content {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: 4px 16px 16px 16px; color: var(--text); padding: 16px 20px;
}

.chat-bubble--user { flex-direction: row-reverse; justify-content: flex-start; }
.chat-bubble--user .chat-bubble__content {
  background: var(--primary); color: #fff; border-radius: 16px 4px 16px 16px; padding: 14px 18px;
}

.chat-bubble__avatar {
  flex-shrink: 0; width: 36px; height: 36px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center; margin-top: 2px;
}
.chat-bubble--assistant .chat-bubble__avatar { background: linear-gradient(135deg, #1E3A8A 0%, #1E40AF 100%); color: #fff; }
.chat-bubble--user .chat-bubble__avatar { background: var(--accent); color: #fff; }

.chat-bubble__body { max-width: 72%; min-width: 0; display: flex; flex-direction: column; }
.chat-bubble--user .chat-bubble__body { align-items: flex-end; }

/* Sources */
.chat-bubble__sources {
  margin-bottom: 8px; background: #FFFBEB; border: 1px solid #FDE68A;
  border-radius: 10px; padding: 12px 16px; font-size: 0.85rem; color: #92400E; line-height: 1.65;
}
.sources-header {
  display: flex; align-items: center; gap: 6px; font-weight: 700; font-size: 0.78rem;
  text-transform: uppercase; letter-spacing: 0.04em; color: #B45309; margin-bottom: 8px;
}
.sources-content :deep(p) { margin-bottom: 0.4em; }
.sources-content :deep(p:last-child) { margin-bottom: 0; }
.sources-content :deep(strong) { color: #78350F; }
.sources-content :deep(hr) { border: none; border-top: 1px dashed #FCD34D; margin: 0.6em 0; }

/* Thinking */
.chat-bubble__thinking {
  display: flex; align-items: center; gap: 6px; padding: 16px 20px;
  background: var(--bg-card); border: 1px solid var(--border); border-radius: 4px 16px 16px 16px;
}
.thinking-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: dotPulse 1.2s infinite ease-in-out; }
.thinking-dot:nth-child(1) { animation-delay: 0s; }
.thinking-dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes dotPulse { 0%, 60%, 100% { opacity: 0.2; transform: scale(0.8); } 30% { opacity: 1; transform: scale(1); } }
.thinking-label { margin-left: 4px; font-size: 0.85rem; color: var(--text-muted); }

/* Markdown */
.chat-bubble__content { font-size: 0.95rem; line-height: 1.75; word-break: break-word; overflow-wrap: break-word; }
.chat-bubble__content :deep(p) { margin-bottom: 0.75em; }
.chat-bubble__content :deep(p:last-child) { margin-bottom: 0; }
.chat-bubble__content :deep(strong) { font-weight: 700; }
.chat-bubble__content :deep(em) { font-style: italic; }
.chat-bubble__content :deep(code) { font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 0.85em; background: rgba(0,0,0,0.06); padding: 2px 6px; border-radius: 4px; }
.chat-bubble--user .chat-bubble__content :deep(code) { background: rgba(255,255,255,0.15); }
.chat-bubble__content :deep(pre) { background: #1E293B; color: #E2E8F0; border-radius: 8px; padding: 14px 16px; overflow-x: auto; margin: 0.75em 0; font-size: 0.85rem; }
.chat-bubble__content :deep(pre code) { background: none; padding: 0; }
.chat-bubble__content :deep(blockquote) { border-left: 3px solid var(--accent); margin: 0.75em 0; padding: 12px 16px; background: rgba(180,83,9,0.05); border-radius: 0 8px 8px 0; color: var(--text-secondary); font-size: 0.9em; }
.chat-bubble__content :deep(ul), .chat-bubble__content :deep(ol) { padding-left: 1.5em; margin-bottom: 0.75em; }
.chat-bubble__content :deep(li) { margin-bottom: 0.35em; }
.chat-bubble__content :deep(a) { color: var(--primary-light); text-decoration: underline; text-underline-offset: 2px; }
.chat-bubble--user .chat-bubble__content :deep(a) { color: #FDE68A; }
.chat-bubble__content :deep(h1), .chat-bubble__content :deep(h2), .chat-bubble__content :deep(h3) { margin: 1em 0 0.5em; font-weight: 700; line-height: 1.35; font-family: var(--font-heading); }
.chat-bubble__content :deep(h1) { font-size: 1.2em; } .chat-bubble__content :deep(h2) { font-size: 1.1em; } .chat-bubble__content :deep(h3) { font-size: 1.05em; }
.chat-bubble__content :deep(hr) { border: none; border-top: 1px solid var(--border); margin: 1em 0; }
.chat-bubble__content :deep(table) { width: 100%; border-collapse: collapse; margin: 0.75em 0; font-size: 0.9em; }
.chat-bubble__content :deep(th), .chat-bubble__content :deep(td) { border: 1px solid var(--border); padding: 8px 12px; text-align: left; }
.chat-bubble__content :deep(th) { background: #F1F5F9; font-weight: 600; }

.chat-bubble__time { font-size: 0.72rem; color: var(--text-muted); margin-top: 4px; padding: 0 4px; }
.chat-bubble--user .chat-bubble__time { text-align: right; }

@media (max-width: 768px) {
  .chat-bubble { gap: 8px; margin-bottom: 14px; }
  .chat-bubble__avatar { width: 30px; height: 30px; border-radius: 8px; }
  .chat-bubble__body { max-width: 85%; }
  .chat-bubble__content { padding: 12px 14px !important; font-size: 0.88rem; line-height: 1.7; }
  .chat-bubble__sources { padding: 10px 12px; font-size: 0.8rem; }
  .chat-bubble__thinking { padding: 12px 14px; }
  .thinking-label { font-size: 0.78rem; }
  .chat-bubble__time { font-size: 0.68rem; }
}

@media (max-width: 380px) {
  .chat-bubble__body { max-width: 90%; }
  .chat-bubble__content { padding: 10px 12px !important; font-size: 0.85rem; }
  .chat-bubble__avatar { width: 26px; height: 26px; }
}
</style>

<template>
  <div class="analysis-panel">
    <!-- Header -->
    <header class="analysis-panel__header">
      <h3 class="analysis-panel__title">{{ title }}</h3>
      <span v-if="loading" class="analysis-panel__spinner">分析中...</span>
    </header>

    <!-- Body -->
    <div class="analysis-panel__body">
      <!-- Loading state -->
      <div v-if="loading" class="analysis-panel__state analysis-panel__state--loading">
        <div class="loading-dots">
          <span></span><span></span><span></span>
        </div>
        <p>正在分析文档，请稍候...</p>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="analysis-panel__state analysis-panel__state--error">
        <svg class="error-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="15" y1="9" x2="9" y2="15"></line>
          <line x1="9" y1="9" x2="15" y2="15"></line>
        </svg>
        <p>{{ error }}</p>
      </div>

      <!-- Markdown content -->
      <div v-else-if="content" class="analysis-panel__content markdown-body" v-html="renderedContent"></div>

      <!-- Empty state -->
      <div v-else class="analysis-panel__state analysis-panel__state--empty">
        <svg class="empty-icon" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
          <polyline points="14 2 14 8 20 8"></polyline>
        </svg>
        <p>上传文档开始分析</p>
      </div>
    </div>

    <!-- Footer: Q&A input (only when content is available) -->
    <footer v-if="content && !loading" class="analysis-panel__footer">
      <div class="qa-input-row">
        <input
          v-model="question"
          type="text"
          class="qa-input"
          placeholder="基于该文档追问..."
          :disabled="askLoading"
          @keyup.enter="handleAsk"
        />
        <button
          class="qa-send-btn"
          :disabled="!question.trim() || askLoading"
          @click="handleAsk"
        >
          <svg v-if="!askLoading" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
          <span v-else class="btn-loading-dot">...</span>
        </button>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  title: { type: String, default: '分析结果' },
  content: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  askLoading: { type: Boolean, default: false },
})

const emit = defineEmits(['ask'])

const question = ref('')

const renderedContent = computed(() => {
  if (!props.content) return ''
  return marked.parse(props.content)
})

function handleAsk() {
  const q = question.value.trim()
  if (!q) return
  emit('ask', q)
  question.value = ''
}
</script>

<style scoped>
.analysis-panel {
  display: flex;
  flex-direction: column;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
  overflow: hidden;
  height: 100%;
}

/* Header */
.analysis-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.analysis-panel__title {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text);
  margin: 0;
}

.analysis-panel__spinner {
  font-size: 0.82rem;
  color: var(--primary-light);
  font-weight: 600;
  animation: pulse-text 1.4s ease-in-out infinite;
}

@keyframes pulse-text {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

/* Body */
.analysis-panel__body {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

/* States */
.analysis-panel__state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.88rem;
  gap: 12px;
}

.analysis-panel__state--loading {
  color: var(--primary-light);
}

.loading-dots {
  display: flex;
  gap: 6px;
}

.loading-dots span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--primary-light);
  animation: dot-bounce 1.2s ease-in-out infinite both;
}

.loading-dots span:nth-child(1) { animation-delay: 0s; }
.loading-dots span:nth-child(2) { animation-delay: 0.2s; }
.loading-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes dot-bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

.analysis-panel__state--error {
  color: var(--danger);
}

.error-icon {
  flex-shrink: 0;
}

.analysis-panel__state--empty .empty-icon {
  color: var(--text-muted);
  opacity: 0.5;
}

/* Markdown content */
.analysis-panel__content {
  line-height: 1.75;
  color: var(--text);
  font-size: 0.9rem;
}

/* Markdown styling overrides */
.markdown-body :deep(h2) {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--primary);
  margin: 1.4em 0 0.6em;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}

.markdown-body :deep(h3) {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text);
  margin: 1.2em 0 0.5em;
}

.markdown-body :deep(p) {
  margin: 0.6em 0;
  color: var(--text-secondary);
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 1.4em;
  margin: 0.5em 0;
}

.markdown-body :deep(li) {
  margin: 0.25em 0;
  color: var(--text-secondary);
}

.markdown-body :deep(strong) {
  color: var(--text);
  font-weight: 700;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--primary-light);
  padding: 6px 14px;
  margin: 0.8em 0;
  background: rgba(44, 82, 130, 0.04);
  border-radius: 0 6px 6px 0;
  color: var(--text-secondary);
}

.markdown-body :deep(code) {
  background: rgba(26, 54, 93, 0.06);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.85em;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
}

.markdown-body :deep(pre) {
  background: #1a202c;
  color: #e2e8f0;
  padding: 14px 18px;
  border-radius: 10px;
  overflow-x: auto;
  margin: 0.8em 0;
  font-size: 0.82rem;
  line-height: 1.6;
}

.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
  font-size: inherit;
  color: inherit;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.8em 0;
  font-size: 0.85rem;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid var(--border);
  padding: 8px 12px;
  text-align: left;
}

.markdown-body :deep(th) {
  background: rgba(26, 54, 93, 0.04);
  font-weight: 700;
  color: var(--text);
}

.markdown-body :deep(a) {
  color: var(--primary-light);
  text-decoration: underline;
}

/* Footer */
.analysis-panel__footer {
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  flex-shrink: 0;
}

.qa-input-row {
  display: flex;
  gap: 8px;
}

.qa-input {
  flex: 1;
  padding: 9px 14px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg);
  color: var(--text);
  font-size: 0.85rem;
  font-family: var(--font-sans);
  outline: none;
  transition: border-color 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.qa-input:focus {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 3px rgba(44, 82, 130, 0.1);
}

.qa-input::placeholder {
  color: var(--text-muted);
}

.qa-send-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 10px;
  border: 1px solid var(--primary);
  background: var(--primary);
  color: #fff;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
}

.qa-send-btn:hover:not(:disabled) {
  background: var(--primary-light);
  border-color: var(--primary-light);
}

.qa-send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.btn-loading-dot {
  font-weight: 700;
  letter-spacing: 2px;
  animation: pulse-text 0.8s ease-in-out infinite;
}
</style>

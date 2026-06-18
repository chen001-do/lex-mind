<template>
  <div class="document-view">
    <!-- Header -->
    <header class="document-view__header">
      <h1 class="document-view__title">文档分析</h1>
    </header>

    <!-- Body: left-right layout -->
    <div class="document-view__body">
      <!-- Left panel -->
      <aside class="document-view__left">
        <!-- Upload zone -->
        <section class="left-section">
          <UploadZone @upload="handleUpload" />
          <div v-if="uploadStatus" class="upload-status" :class="`upload-status--${uploadStatus.type}`">
            {{ uploadStatus.message }}
          </div>
        </section>

        <!-- Doc type selector -->
        <section class="left-section">
          <label class="section-label">文档类型</label>
          <select v-model="docType" class="doc-type-select">
            <option value="">自动识别</option>
            <option value="contract">合同</option>
            <option value="judgment">判决书</option>
            <option value="indictment">起诉状 / 答辩状</option>
          </select>
        </section>

        <!-- Analysis history -->
        <section class="left-section left-section--history">
          <label class="section-label">
            分析历史
            <span v-if="history.length" class="history-count">({{ history.length }})</span>
          </label>
          <div v-if="history.length === 0" class="history-empty">暂无分析记录</div>
          <ul v-else class="history-list">
            <li
              v-for="item in history"
              :key="item.fileName"
              class="history-item"
              :class="{ 'history-item--active': activeFile === item.fileName }"
              @click="switchToHistory(item)"
            >
              <span class="history-item__name">{{ item.fileName }}</span>
              <span class="history-item__type">{{ item.docType || '自动识别' }}</span>
            </li>
          </ul>
        </section>
      </aside>

      <!-- Right panel -->
      <main class="document-view__right">
        <!-- Main analysis panel -->
        <AnalysisPanel
          title="分析结果"
          :content="analysisContent"
          :loading="analyzing"
          :error="analysisError"
          :ask-loading="asking"
          @ask="handleAsk"
        />

        <!-- Q&A result panel -->
        <div v-if="qaPairs.length > 0" class="qa-results">
          <div
            v-for="(qa, idx) in qaPairs"
            :key="idx"
            class="qa-result-item"
          >
            <div class="qa-result__question">
              <span class="qa-label">Q:</span>
              <span>{{ qa.question }}</span>
            </div>
            <div class="qa-result__answer">
              <span class="qa-label">A:</span>
              <div class="markdown-body" v-html="renderMarkdown(qa.answer)"></div>
            </div>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { marked } from 'marked'
import UploadZone from '../components/UploadZone.vue'
import AnalysisPanel from '../components/AnalysisPanel.vue'

// --- Upload state ---
const uploadStatus = ref(null)
const docType = ref('')
const activeFile = ref('')

// --- History ---
const history = ref([])

// --- Analysis state ---
const analyzing = ref(false)
const analysisContent = ref('')
const analysisError = ref('')

// --- Q&A state ---
const asking = ref(false)
const qaPairs = ref([])

// --- Helper: render markdown ---
function renderMarkdown(text) {
  if (!text) return ''
  return marked.parse(text)
}

// --- Helper: read SSE/stream from response ---
async function readStream(response) {
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let content = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    content += decoder.decode(value, { stream: true })
  }
  return content
}

// --- Handle file upload & analysis ---
async function handleUpload(file) {
  uploadStatus.value = { type: 'info', message: `正在上传: ${file.name}...` }

  try {
    const formData = new FormData()
    formData.append('file', file)
    if (docType.value) {
      formData.append('doc_type', docType.value)
    }

    // Reset analysis state
    analyzing.value = true
    analysisContent.value = ''
    analysisError.value = ''
    activeFile.value = file.name

    const resp = await fetch('/api/v1/document/analyze', {
      method: 'POST',
      body: formData,
    })

    if (!resp.ok) {
      const errText = await resp.text().catch(() => 'Unknown error')
      throw new Error(errText || `HTTP ${resp.status}`)
    }

    const content = await readStream(resp)

    if (!content) {
      throw new Error('未获取到分析结果')
    }

    analysisContent.value = content
    uploadStatus.value = { type: 'success', message: `分析完成: ${file.name}` }

    // Add to history
    const existingIdx = history.value.findIndex((h) => h.fileName === file.name)
    const entry = {
      fileName: file.name,
      docType: docType.value || '自动识别',
      content,
      timestamp: Date.now(),
    }
    if (existingIdx >= 0) {
      history.value[existingIdx] = entry
    } else {
      history.value.unshift(entry)
    }

    // Clear Q&A for new analysis
    qaPairs.value = []

  } catch (err) {
    console.error('Analysis error:', err)
    analysisError.value = err.message || '分析失败，请重试'
    uploadStatus.value = { type: 'error', message: `分析失败: ${err.message}` }
  } finally {
    analyzing.value = false
  }

  // Clear status after 5 seconds
  setTimeout(() => {
    uploadStatus.value = null
  }, 5000)
}

// --- Handle follow-up question ---
async function handleAsk(question) {
  if (!question.trim() || !activeFile.value) return

  asking.value = true
  const currentQ = question.trim()

  try {
    const resp = await fetch('/api/v1/document/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        file_name: activeFile.value,
        question: currentQ,
      }),
    })

    if (!resp.ok) {
      const errText = await resp.text().catch(() => 'Unknown error')
      throw new Error(errText || `HTTP ${resp.status}`)
    }

    const answer = await readStream(resp)

    qaPairs.value.push({
      question: currentQ,
      answer: answer || '未获取到回复',
    })
  } catch (err) {
    console.error('Q&A error:', err)
    qaPairs.value.push({
      question: currentQ,
      answer: `*请求失败: ${err.message}*`,
    })
  } finally {
    asking.value = false
  }
}

// --- Switch to history item ---
function switchToHistory(item) {
  activeFile.value = item.fileName
  analysisContent.value = item.content || ''
  analysisError.value = ''
  qaPairs.value = []
}
</script>

<style scoped>
.document-view {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--bg);
}

/* Header */
.document-view__header {
  display: flex;
  align-items: center;
  padding: 16px 24px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.document-view__title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: 0.03em;
}

/* Body (left-right layout) */
.document-view__body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

/* Left panel */
.document-view__left {
  width: 300px;
  flex-shrink: 0;
  border-right: 1px solid var(--border);
  background: var(--bg-card);
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.left-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.left-section--history {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.section-label {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  display: flex;
  align-items: center;
  gap: 4px;
}

.history-count {
  font-weight: 500;
  color: var(--text-muted);
  text-transform: none;
}

/* Upload status */
.upload-status {
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 0.8rem;
  font-weight: 500;
}

.upload-status--info {
  background: rgba(44, 82, 130, 0.08);
  color: var(--primary-light);
  border: 1px solid rgba(44, 82, 130, 0.2);
}

.upload-status--success {
  background: rgba(39, 103, 73, 0.08);
  color: var(--success);
  border: 1px solid rgba(39, 103, 73, 0.2);
}

.upload-status--error {
  background: rgba(139, 26, 26, 0.08);
  color: var(--danger);
  border: 1px solid rgba(139, 26, 26, 0.2);
}

/* Doc type selector */
.doc-type-select {
  width: 100%;
  padding: 9px 12px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg);
  color: var(--text);
  font-size: 0.85rem;
  font-family: var(--font-sans);
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.doc-type-select:focus {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 3px rgba(44, 82, 130, 0.1);
}

/* History */
.history-empty {
  text-align: center;
  padding: 20px 0;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.history-list {
  list-style: none;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.history-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid transparent;
}

.history-item:hover {
  background: rgba(44, 82, 130, 0.04);
  border-color: rgba(44, 82, 130, 0.12);
}

.history-item--active {
  background: rgba(44, 82, 130, 0.08);
  border-color: var(--primary-light);
}

.history-item__name {
  font-size: 0.82rem;
  color: var(--text);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  margin-right: 8px;
}

.history-item__type {
  font-size: 0.7rem;
  padding: 1px 8px;
  background: rgba(200, 144, 46, 0.1);
  color: var(--accent);
  border-radius: 4px;
  font-weight: 500;
  flex-shrink: 0;
}

/* Right panel */
.document-view__right {
  flex: 1;
  padding: 16px 20px 20px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Q&A results */
.qa-results {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.qa-result-item {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px 18px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.qa-result__question {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text);
  align-items: flex-start;
}

.qa-result__answer {
  display: flex;
  gap: 8px;
  font-size: 0.85rem;
  color: var(--text-secondary);
  line-height: 1.7;
  align-items: flex-start;
}

.qa-label {
  color: var(--primary-light);
  font-weight: 700;
  flex-shrink: 0;
  width: 20px;
}

/* Markdown in Q&A answers */
.qa-result__answer .markdown-body :deep(h2) {
  font-size: 1rem;
  margin: 0.8em 0 0.4em;
  color: var(--primary);
}

.qa-result__answer .markdown-body :deep(h3) {
  font-size: 0.92rem;
  margin: 0.6em 0 0.3em;
}

.qa-result__answer .markdown-body :deep(p) {
  margin: 0.3em 0;
  font-size: 0.85rem;
}

.qa-result__answer .markdown-body :deep(ul),
.qa-result__answer .markdown-body :deep(ol) {
  padding-left: 1.3em;
}

.qa-result__answer .markdown-body :deep(code) {
  background: rgba(26, 54, 93, 0.06);
  padding: 1px 5px;
  border-radius: 3px;
  font-size: 0.83em;
}

.qa-result__answer .markdown-body :deep(pre) {
  background: #1a202c;
  color: #e2e8f0;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 0.8rem;
}

.qa-result__answer .markdown-body :deep(pre code) {
  background: none;
  padding: 0;
}

.qa-result__answer .markdown-body :deep(a) {
  color: var(--primary-light);
  text-decoration: underline;
}

.qa-result__answer .markdown-body :deep(strong) {
  color: var(--text);
}

.qa-result__answer .markdown-body :deep(blockquote) {
  border-left: 3px solid var(--primary-light);
  padding: 4px 12px;
  margin: 0.4em 0;
  background: rgba(44, 82, 130, 0.04);
  border-radius: 0 6px 6px 0;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .document-view {
    padding: 16px;
  }
  .document-view__header {
    margin-bottom: 20px;
  }
  .document-view__title {
    font-size: 1.05rem;
  }

  .document-view__body {
    flex-direction: column;
  }
  .document-view__left {
    width: 100%;
    flex-shrink: 1;
  }
  .document-view__right {
    width: 100%;
  }

  .left-section {
    margin-bottom: 14px;
  }

  .upload-status {
    font-size: 0.8rem;
  }

  .history-item {
    font-size: 0.8rem;
    padding: 8px 10px;
  }

  .analysis-panel {
    padding: 16px;
  }
  .panel-title {
    font-size: 0.92rem;
  }
  .panel_ask-input {
    flex-direction: column;
  }

  .qa-result {
    padding: 14px;
  }
}

@media (max-width: 380px) {
  .document-view {
    padding: 12px;
  }
  .document-view__title {
    font-size: 0.95rem;
  }
  .analysis-panel {
    padding: 12px;
  }
}
</style>

<template>
  <div class="knowledge-view">
    <!-- Header -->
    <header class="knowledge-view__header">
      <h1 class="knowledge-view__title">知识库管理</h1>
      <div class="knowledge-view__stats">
        <span class="stat-item">
          <span class="stat-label">内置法律库</span>
          <span class="stat-value">{{ stats.builtin_laws }}</span>
          <span class="stat-unit">条</span>
        </span>
        <span class="stat-divider">|</span>
        <span class="stat-item">
          <span class="stat-label">用户上传</span>
          <span class="stat-value">{{ stats.user_uploads }}</span>
          <span class="stat-unit">条</span>
        </span>
      </div>
    </header>

    <!-- Body -->
    <div class="knowledge-view__body">
      <!-- Section: Upload -->
      <section class="knowledge-section">
        <h2 class="section-title">上传文档</h2>
        <UploadZone @upload="handleUpload" />
        <div v-if="uploadStatus" class="upload-status" :class="`upload-status--${uploadStatus.type}`">
          {{ uploadStatus.message }}
        </div>
      </section>

      <!-- Section: User Documents -->
      <section class="knowledge-section">
        <h2 class="section-title">
          用户知识库文档
          <span class="section-count" v-if="documents.length">({{ documents.length }})</span>
        </h2>

        <div v-if="loadingDocs" class="loading-indicator">加载中...</div>

        <div v-else-if="documents.length === 0" class="empty-state">
          <p>暂无用户上传的文档</p>
        </div>

        <div v-else class="doc-list">
          <DocCard
            v-for="doc in documents"
            :key="doc.id"
            :doc="doc"
            @delete="handleDelete"
          />
        </div>

        <div v-if="deletingId" class="loading-indicator">删除中...</div>
      </section>

      <!-- Section: Search Test -->
      <section class="knowledge-section">
        <h2 class="section-title">知识库检索测试</h2>
        <div class="search-bar">
          <input
            v-model="searchQuery"
            type="text"
            class="search-input"
            placeholder="输入检索关键词..."
            @keyup.enter="handleSearch"
          />
          <button
            class="search-btn"
            :disabled="!searchQuery.trim() || searching"
            @click="handleSearch"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="11" cy="11" r="8"></circle>
              <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
            检索
          </button>
        </div>

        <div v-if="searching" class="loading-indicator">检索中...</div>

        <div v-if="searchResults.length > 0" class="search-results">
          <div
            v-for="(result, idx) in searchResults"
            :key="idx"
            class="search-result-item"
          >
            <div class="search-result__meta">
              <span v-if="result.metadata?.source" class="search-result__source">
                {{ extractFileName(result.metadata.source) }}
              </span>
              <span v-if="result.metadata?.statute_ref" class="search-result__statute">
                {{ result.metadata.statute_ref }}
              </span>
            </div>
            <div class="search-result__content">{{ result.content }}</div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import DocCard from '../components/DocCard.vue'
import UploadZone from '../components/UploadZone.vue'

// --- Stats ---
const stats = reactive({
  builtin_laws: 0,
  user_uploads: 0,
})

// --- Documents ---
const documents = ref([])
const loadingDocs = ref(false)
const deletingId = ref(null)

// --- Upload ---
const uploadStatus = ref(null)

// --- Search ---
const searchQuery = ref('')
const searching = ref(false)
const searchResults = ref([])

// --- API helpers ---
async function api(url, options = {}) {
  const resp = await fetch(url, options)
  if (!resp.ok) {
    const errText = await resp.text().catch(() => 'Unknown error')
    throw new Error(errText || `HTTP ${resp.status}`)
  }
  return resp.json()
}

// --- Fetch stats ---
async function fetchStats() {
  try {
    const data = await api('/api/v1/knowledge/stats')
    stats.builtin_laws = data.builtin_laws ?? 0
    stats.user_uploads = data.user_uploads ?? 0
  } catch (err) {
    console.error('Failed to fetch knowledge stats:', err)
  }
}

// --- Fetch documents ---
async function fetchDocuments() {
  loadingDocs.value = true
  try {
    const data = await api('/api/v1/knowledge/list?collection=user_uploads')
    documents.value = data.documents || []
  } catch (err) {
    console.error('Failed to fetch documents:', err)
    documents.value = []
  } finally {
    loadingDocs.value = false
  }
}

// --- Upload handler ---
async function handleUpload(file) {
  uploadStatus.value = { type: 'info', message: `正在上传: ${file.name}...` }
  try {
    const formData = new FormData()
    formData.append('file', file)

    const resp = await fetch('/api/v1/knowledge/upload', {
      method: 'POST',
      body: formData,
    })

    if (!resp.ok) {
      const errText = await resp.text().catch(() => 'Unknown error')
      throw new Error(errText || `HTTP ${resp.status}`)
    }

    uploadStatus.value = { type: 'success', message: `上传成功: ${file.name}` }
    // Refresh stats and document list
    await Promise.all([fetchStats(), fetchDocuments()])
  } catch (err) {
    console.error('Upload failed:', err)
    uploadStatus.value = { type: 'error', message: `上传失败: ${err.message}` }
  }

  // Clear status after 4 seconds
  setTimeout(() => {
    uploadStatus.value = null
  }, 4000)
}

// --- Delete handler ---
async function handleDelete(docId) {
  if (!confirm('确认删除该文档？')) return
  deletingId.value = docId
  try {
    await fetch('/api/v1/knowledge/delete', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        doc_ids: [docId],
        collection: 'user_uploads',
      }),
    })
    // Refresh stats and documents
    await Promise.all([fetchStats(), fetchDocuments()])
  } catch (err) {
    console.error('Delete failed:', err)
  } finally {
    deletingId.value = null
  }
}

// --- Search handler ---
async function handleSearch() {
  const query = searchQuery.value.trim()
  if (!query) return

  searching.value = true
  searchResults.value = []

  try {
    const data = await fetch('/api/v1/knowledge/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, top_k: 5 }),
    }).then((resp) => {
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      return resp.json()
    })

    searchResults.value = data.results || []
  } catch (err) {
    console.error('Search failed:', err)
    searchResults.value = []
  } finally {
    searching.value = false
  }
}

// --- Extract file name from path ---
function extractFileName(source) {
  if (!source) return ''
  const parts = source.replace(/\\/g, '/').split('/')
  return parts[parts.length - 1] || source
}

// --- Lifecycle ---
onMounted(() => {
  fetchStats()
  fetchDocuments()
})
</script>

<style scoped>
.knowledge-view {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--bg);
}

/* Header */
.knowledge-view__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.knowledge-view__title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: 0.03em;
}

.knowledge-view__stats {
  display: flex;
  align-items: center;
  gap: 12px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.85rem;
}

.stat-label {
  color: var(--text-secondary);
}

.stat-value {
  font-weight: 700;
  color: var(--primary);
  font-size: 1rem;
}

.stat-unit {
  color: var(--text-muted);
  font-size: 0.78rem;
}

.stat-divider {
  color: var(--border);
  font-size: 0.85rem;
}

/* Body */
.knowledge-view__body {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 28px;
}

/* Sections */
.knowledge-section {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px 24px;
}

.section-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.section-count {
  font-weight: 500;
  color: var(--text-muted);
  font-size: 0.85rem;
}

/* Upload status */
.upload-status {
  margin-top: 12px;
  padding: 10px 16px;
  border-radius: 8px;
  font-size: 0.85rem;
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

/* Loading & Empty */
.loading-indicator {
  text-align: center;
  padding: 20px 0;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.empty-state {
  text-align: center;
  padding: 32px 0;
  color: var(--text-muted);
  font-size: 0.88rem;
}

/* Document list */
.doc-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* Search bar */
.search-bar {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
}

.search-input {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg);
  color: var(--text);
  font-size: 0.9rem;
  font-family: var(--font-sans);
  outline: none;
  transition: border-color 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.search-input:focus {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 3px rgba(44, 82, 130, 0.1);
}

.search-input::placeholder {
  color: var(--text-muted);
}

.search-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  border-radius: 10px;
  border: 1px solid var(--primary);
  background: var(--primary);
  color: #fff;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: var(--font-sans);
  white-space: nowrap;
}

.search-btn:hover:not(:disabled) {
  background: var(--primary-light);
  border-color: var(--primary-light);
}

.search-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Search results */
.search-results {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.search-result-item {
  padding: 14px 18px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.search-result-item:hover {
  border-color: var(--primary-light);
  box-shadow: 0 2px 10px rgba(26, 54, 93, 0.06);
}

.search-result__meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.search-result__source {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--primary-light);
}

.search-result__statute {
  font-size: 0.7rem;
  padding: 1px 8px;
  background: rgba(200, 144, 46, 0.1);
  color: var(--accent);
  border-radius: 4px;
  font-weight: 500;
}

.search-result__content {
  font-size: 0.85rem;
  line-height: 1.7;
  color: var(--text-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 5;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .knowledge-view {
    padding: 16px;
  }
  .knowledge-view__header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  .knowledge-view__title {
    font-size: 1.05rem;
  }
  .knowledge-view__stats {
    flex-wrap: wrap;
    gap: 8px;
  }
  .stat-item {
    font-size: 0.8rem;
  }

  .section {
    margin-bottom: 24px;
  }
  .section__title {
    font-size: 0.92rem;
  }

  .upload-zone {
    padding: 24px 16px;
  }

  .doc-list {
    gap: 6px;
  }

  .search-box {
    flex-direction: column;
  }
  .search-box input {
    width: 100%;
  }
}

@media (max-width: 380px) {
  .knowledge-view {
    padding: 12px;
  }
  .knowledge-view__title {
    font-size: 0.95rem;
  }
  .doc-card {
    padding: 10px 12px;
  }
  .search-results {
    gap: 8px;
  }
  .search-result-item {
    padding: 10px 12px;
  }
}
</style>

<template>
  <div class="doc-card" @mouseenter="hover = true" @mouseleave="hover = false">
    <span class="doc-card__icon">{{ icon }}</span>
    <div class="doc-card__body">
      <div class="doc-card__name" :title="fileName">{{ fileName }}</div>
      <div class="doc-card__meta">
        <span v-if="doc.statute_ref" class="doc-card__statute">{{ doc.statute_ref }}</span>
        <span class="doc-card__id">{{ shortId }}</span>
      </div>
    </div>
    <button
      class="doc-card__delete"
      :class="{ 'doc-card__delete--hover': hover }"
      @click.stop="$emit('delete', doc.id)"
      title="删除文档"
    >
      &times;
    </button>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  doc: {
    type: Object,
    required: true,
  },
})

defineEmits(['delete'])

const hover = ref(false)

const fileName = computed(() => {
  const source = props.doc.source || ''
  const parts = source.replace(/\\/g, '/').split('/')
  return parts[parts.length - 1] || '未知文件'
})

const extension = computed(() => {
  const dot = fileName.value.lastIndexOf('.')
  if (dot === -1) return ''
  return fileName.value.slice(dot + 1).toLowerCase()
})

const icon = computed(() => {
  switch (extension.value) {
    case 'pdf':
      return '📕' // 📕
    case 'doc':
    case 'docx':
      return '📘' // 📘
    case 'txt':
    case 'md':
      return '📄' // 📄
    default:
      return '📝' // 📝
  }
})

const shortId = computed(() => {
  const id = props.doc.id || ''
  return id.length > 12 ? id.substring(0, 12) : id
})
</script>

<style scoped>
.doc-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: default;
}

.doc-card:hover {
  box-shadow: 0 4px 16px rgba(26, 54, 93, 0.1);
  transform: translateY(-1px);
}

.doc-card__icon {
  font-size: 1.6rem;
  flex-shrink: 0;
  line-height: 1;
}

.doc-card__body {
  flex: 1;
  min-width: 0;
}

.doc-card__name {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 2px;
}

.doc-card__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.doc-card__statute {
  padding: 1px 8px;
  background: rgba(200, 144, 46, 0.1);
  color: var(--accent);
  border-radius: 4px;
  font-weight: 500;
  font-size: 0.72rem;
}

.doc-card__delete {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  font-size: 1.3rem;
  line-height: 1;
  cursor: pointer;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: var(--font-sans);
}

.doc-card__delete--hover {
  color: var(--danger);
  background: rgba(139, 26, 26, 0.08);
}
</style>

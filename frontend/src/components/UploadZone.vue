<template>
  <div
    class="upload-zone"
    :class="{ 'upload-zone--dragover': isDragover }"
    @dragover.prevent="onDragOver"
    @dragleave.prevent="onDragLeave"
    @drop.prevent="onDrop"
    @click="triggerInput"
  >
    <svg
      class="upload-zone__icon"
      width="40"
      height="40"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="1.5"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
      <polyline points="17 8 12 3 7 8"></polyline>
      <line x1="12" y1="3" x2="12" y2="15"></line>
    </svg>
    <p class="upload-zone__text">拖拽文件到此处，或点击上传</p>
    <p class="upload-zone__hint">支持 PDF / Word / TXT / Markdown</p>
    <input
      ref="fileInputRef"
      type="file"
      class="upload-zone__input"
      :accept="acceptFormats"
      @change="onFileChange"
    />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const emit = defineEmits(['upload'])

const isDragover = ref(false)
const fileInputRef = ref(null)

const allowedExtensions = ['.pdf', '.docx', '.doc', '.txt', '.md']

const acceptFormats = computed(() => allowedExtensions.join(','))

function isValidFile(file) {
  const name = file.name.toLowerCase()
  return allowedExtensions.some((ext) => name.endsWith(ext))
}

function onDragOver(e) {
  isDragover.value = true
}

function onDragLeave(e) {
  isDragover.value = false
}

function onDrop(e) {
  isDragover.value = false
  const files = e.dataTransfer?.files
  if (files && files.length > 0) {
    const file = files[0]
    if (isValidFile(file)) {
      emit('upload', file)
    } else {
      alert('不支持的文件格式，请上传 PDF、Word、TXT 或 Markdown 文件')
    }
  }
}

function triggerInput() {
  fileInputRef.value?.click()
}

function onFileChange(e) {
  const files = e.target?.files
  if (files && files.length > 0) {
    const file = files[0]
    if (isValidFile(file)) {
      emit('upload', file)
    } else {
      alert('不支持的文件格式，请上传 PDF、Word、TXT 或 Markdown 文件')
    }
  }
  // Reset input so the same file can be re-selected
  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}
</script>

<style scoped>
.upload-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 36px 24px;
  border: 2px dashed var(--border);
  border-radius: 14px;
  background: var(--bg-card);
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
}

.upload-zone:hover {
  border-color: var(--primary-light);
  background: rgba(44, 82, 130, 0.02);
}

.upload-zone--dragover {
  border-color: var(--primary-light);
  background: rgba(44, 82, 130, 0.06);
  box-shadow: 0 0 0 3px rgba(44, 82, 130, 0.1);
}

.upload-zone__icon {
  color: var(--text-muted);
  transition: color 0.25s;
}

.upload-zone:hover .upload-zone__icon,
.upload-zone--dragover .upload-zone__icon {
  color: var(--primary-light);
}

.upload-zone__text {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin: 0;
}

.upload-zone__hint {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: 0;
}

.upload-zone__input {
  display: none;
}
</style>

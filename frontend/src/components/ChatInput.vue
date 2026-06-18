<template>
  <div class="chat-input">
    <div class="chat-input__wrapper" :class="{ 'chat-input__wrapper--focused': isFocused, 'chat-input__wrapper--disabled': disabled }">
      <textarea
        ref="textareaRef"
        v-model="localMessage"
        class="chat-input__textarea"
        :placeholder="placeholder"
        :disabled="disabled"
        :rows="1"
        @focus="isFocused = true"
        @blur="isFocused = false"
        @keydown="handleKeydown"
        @input="autoResize"
      ></textarea>
      <button
        class="chat-input__send-btn"
        :class="{ 'chat-input__send-btn--loading': loading }"
        :disabled="!canSend || disabled"
        @click="send"
        :title="loading ? 'AI 回复中...' : '发送'"
      >
        <svg v-if="!loading" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <line x1="22" y1="2" x2="11" y2="13"></line>
          <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
        </svg>
        <span v-else class="loading-dots">
          <span class="dot"></span>
          <span class="dot"></span>
          <span class="dot"></span>
        </span>
      </button>
    </div>
    <p class="chat-input__disclaimer">基于中国法律知识库 &#183; AI回答仅供参考</p>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'

const props = defineProps({
  modelValue: {
    type: String,
    default: '',
  },
  placeholder: {
    type: String,
    default: '输入您的法律问题...',
  },
  loading: {
    type: Boolean,
    default: false,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue', 'send'])

const textareaRef = ref(null)
const isFocused = ref(false)

const localMessage = ref(props.modelValue)

watch(() => props.modelValue, (val) => {
  if (val !== localMessage.value) {
    localMessage.value = val
    nextTick(autoResize)
  }
})

watch(localMessage, (val) => {
  emit('update:modelValue', val)
})

const canSend = computed(() => {
  return localMessage.value.trim().length > 0 && !props.loading && !props.disabled
})

function autoResize() {
  nextTick(() => {
    const el = textareaRef.value
    if (!el) return
    el.style.height = 'auto'
    const lineHeight = parseInt(getComputedStyle(el).lineHeight) || 24
    const maxHeight = lineHeight * 4 + 24 // 4 lines + padding
    el.style.height = Math.min(el.scrollHeight, maxHeight) + 'px'
  })
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}

function send() {
  if (!canSend.value) return
  const content = localMessage.value.trim()
  if (!content) return
  emit('send', content)
  localMessage.value = ''
  nextTick(() => {
    const el = textareaRef.value
    if (el) {
      el.style.height = 'auto'
    }
  })
}

defineExpose({ focus: () => textareaRef.value?.focus() })
</script>

<style scoped>
.chat-input {
  padding: 16px 24px 12px;
  background: linear-gradient(180deg, transparent 0%, var(--bg) 20%);
}

.chat-input__wrapper {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  background: var(--bg-card);
  border: 1.5px solid var(--border);
  border-radius: 16px;
  padding: 10px 10px 10px 18px;
  transition: border-color 0.25s, box-shadow 0.25s;
}

.chat-input__wrapper--focused {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 4px rgba(44, 82, 130, 0.1), 0 4px 16px rgba(26, 54, 93, 0.06);
}

.chat-input__wrapper--disabled {
  opacity: 0.55;
  pointer-events: none;
  background: #f1f3f5;
}

.chat-input__textarea {
  flex: 1;
  border: none;
  outline: none;
  resize: none;
  font-family: var(--font-sans);
  font-size: 0.95rem;
  line-height: 1.6;
  color: var(--text);
  background: transparent;
  min-height: 26px;
  max-height: 126px; /* ~4 lines */
  overflow-y: auto;
}

.chat-input__textarea::placeholder {
  color: var(--text-muted);
}

.chat-input__textarea:disabled {
  color: var(--text-muted);
}

.chat-input__send-btn {
  flex-shrink: 0;
  width: 42px;
  height: 42px;
  border-radius: 12px;
  border: none;
  background: var(--primary);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.chat-input__send-btn:hover:not(:disabled) {
  background: var(--primary-light);
  transform: scale(1.05);
}

.chat-input__send-btn:active:not(:disabled) {
  transform: scale(0.96);
}

.chat-input__send-btn:disabled:not(.chat-input__send-btn--loading) {
  background: #cbd5e0;
  cursor: not-allowed;
  opacity: 0.6;
}

.chat-input__send-btn--loading {
  background: var(--primary-light);
  cursor: wait;
}

/* Loading dots */
.loading-dots {
  display: flex;
  gap: 3px;
  align-items: center;
  justify-content: center;
}

.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #fff;
  animation: dotPulse 1.2s infinite ease-in-out;
}

.dot:nth-child(1) { animation-delay: 0s; }
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes dotPulse {
  0%, 60%, 100% {
    opacity: 0.3;
    transform: scale(0.75);
  }
  30% {
    opacity: 1;
    transform: scale(1);
  }
}

/* Disclaimer */
.chat-input__disclaimer {
  text-align: center;
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-top: 8px;
  user-select: none;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .chat-input {
    padding: 10px 12px 14px;
  }
  .chat-input__wrapper {
    padding: 8px 8px 8px 14px;
    border-radius: 14px;
    gap: 8px;
  }
  .chat-input__textarea {
    font-size: 0.88rem;
    min-height: 22px;
    max-height: 100px;
  }
  .chat-input__send-btn {
    width: 38px; height: 38px;
    border-radius: 10px;
  }
  .chat-input__disclaimer {
    font-size: 0.68rem;
    margin-top: 6px;
  }
}

@media (max-width: 380px) {
  .chat-input {
    padding: 8px 8px 12px;
  }
  .chat-input__wrapper {
    padding: 6px 6px 6px 10px;
    border-radius: 12px;
  }
  .chat-input__textarea {
    font-size: 0.82rem;
  }
  .chat-input__send-btn {
    width: 36px; height: 36px;
    border-radius: 10px;
  }
}
</style>

<template>
  <aside class="sidebar">
    <div class="sidebar-brand" @click="goHome">
      <span class="brand-icon">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="10"></circle>
        <line x1="12" y1="8" x2="12" y2="16"></line>
        <line x1="8" y1="12" x2="16" y2="12"></line>
      </svg>
    </span>
      <div>
        <span class="brand-name">法智</span>
        <span class="brand-sub">LexMind</span>
      </div>
    </div>

    <!-- Mobile close button -->
    <button class="sidebar-close" @click="emitNavigate" aria-label="关闭菜单">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
      </svg>
    </button>

    <nav class="sidebar-nav">
      <router-link to="/" class="nav-item" :class="{ 'nav-item--active': $route.path === '/' && !$route.query.thread }" @click.native="emitNavigate">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
        </span>
        <span class="nav-label">新对话</span>
      </router-link>
      <router-link to="/knowledge" class="nav-item" active-class="nav-item--active" @click.native="emitNavigate">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
        </span>
        <span class="nav-label">知识库</span>
      </router-link>
      <router-link to="/document" class="nav-item" active-class="nav-item--active" @click.native="emitNavigate">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
        </span>
        <span class="nav-label">文档分析</span>
      </router-link>
    </nav>

    <!-- 历史会话 -->
    <div class="sidebar-sessions" v-if="sessions.length > 0">
      <div class="sessions-header">
        <span>历史会话</span>
        <span class="sessions-count">{{ sessions.length }}</span>
      </div>
      <div class="sessions-list">
        <div
          v-for="s in sessions"
          :key="s.thread_id"
          :class="['session-item', { 'session-item--active': activeThreadId === s.thread_id }]"
          @click="selectSession(s.thread_id)"
        >
          <span class="session-title">{{ s.title }}</span>
          <span class="session-time">{{ formatDate(s.updated_at) }}</span>
          <button class="session-del" @click.stop="handleDelete(s.thread_id)" title="删除会话">×</button>
        </div>
      </div>
    </div>

    <div class="sidebar-footer">
      <router-link to="/about" class="nav-item" active-class="nav-item--active" @click.native="emitNavigate">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
        </span>
        <span class="nav-label">关于</span>
      </router-link>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const sessions = ref([])
const emit = defineEmits(['navigate'])

const activeThreadId = computed(() => route.query.thread || null)

function emitNavigate() {
  emit('navigate')
}

function goHome() {
  router.push('/')
  emitNavigate()
}

async function fetchSessions() {
  try {
    const resp = await fetch('/api/v1/chat/sessions')
    const data = await resp.json()
    sessions.value = data.sessions || []
  } catch (e) { console.error('Failed to fetch sessions:', e) }
}

function selectSession(threadId) {
  router.push({ path: '/', query: { thread: threadId } })
}

async function handleDelete(threadId) {
  try {
    await fetch('/api/v1/chat/sessions/' + threadId, { method: 'DELETE' })
    sessions.value = sessions.value.filter(s => s.thread_id !== threadId)
    if (activeThreadId.value === threadId) {
      router.push('/')
    }
  } catch (e) { console.error(e) }
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  const now = new Date()
  const diff = now - d
  if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前'
  if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前'
  return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

onMounted(fetchSessions)
// 监听路由变化，有消息发送后刷新列表
watch(() => route.fullPath, () => {
  setTimeout(fetchSessions, 500)
})
</script>

<style scoped>
.sidebar {
  width: 260px;
  height: 100vh;
  background: linear-gradient(180deg, #0F172A 0%, #1E3A8A 100%);
  color: #fff;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  user-select: none;
}
.sidebar-brand {
  padding: 22px 20px 24px;
  display: flex; align-items: center; gap: 12px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
  cursor: pointer;
}
.brand-icon { font-size: 1.6rem; }
.brand-name {
  display: block;
  font-size: 1.15rem; font-weight: 700;
  letter-spacing: 0.06em; line-height: 1.2;
}
.brand-sub {
  display: block;
  font-size: 0.68rem; font-weight: 400;
  color: rgba(255,255,255,0.45);
  letter-spacing: 0.08em; text-transform: uppercase;
}

/* Nav */
.sidebar-nav { padding: 12px 0; flex-shrink: 0; }
.sidebar-footer { padding: 12px 0; border-top: 1px solid rgba(255,255,255,0.08); flex-shrink: 0; }
.nav-item {
  display: flex; align-items: center; gap: 12px;
  padding: 11px 20px; margin: 0 8px 2px;
  border-radius: 10px;
  color: rgba(255,255,255,0.6);
  font-size: 0.9rem; font-weight: 500;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  text-decoration: none;
}
.nav-item:hover { background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.85); }
.nav-item--active {
  background: rgba(255,255,255,0.1);
  color: #fff;
  font-weight: 600;
  box-shadow: 0 1px 3px rgba(0,0,0,0.15);
}
.nav-icon { display: flex; align-items: center; opacity: 0.7; }
.nav-item--active .nav-icon { opacity: 1; }

/* Sessions */
.sidebar-sessions {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  border-top: 1px solid rgba(255,255,255,0.08);
  overflow: hidden;
}
.sessions-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 20px 10px;
  font-size: 0.75rem; font-weight: 600;
  color: rgba(255,255,255,0.4);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  flex-shrink: 0;
}
.sessions-count {
  background: rgba(255,255,255,0.1);
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 0.7rem;
}
.sessions-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 12px;
}
.sessions-list::-webkit-scrollbar { width: 3px; }
.sessions-list::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.15);
  border-radius: 2px;
}

.session-item {
  display: flex; align-items: center; gap: 8px;
  padding: 9px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s;
  position: relative;
}
.session-item:hover { background: rgba(255,255,255,0.06); }
.session-item--active {
  background: rgba(200,144,46,0.15);
  color: var(--accent-light, #e4b84b);
}
.session-title {
  flex: 1;
  font-size: 0.82rem;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  line-height: 1.3;
}
.session-time {
  font-size: 0.68rem;
  color: rgba(255,255,255,0.3);
  flex-shrink: 0;
}
.session-item--active .session-time { color: rgba(200,144,46,0.5); }
.session-del {
  width: 22px; height: 22px;
  border: none; border-radius: 6px;
  background: transparent;
  color: rgba(255,255,255,0.25);
  cursor: pointer;
  font-size: 1rem;
  flex-shrink: 0;
  display: none;
  align-items: center; justify-content: center;
  transition: all 0.15s;
}
.session-item:hover .session-del { display: flex; }
.session-del:hover { background: rgba(212,132,122,0.3); color: #f2d0cc; }

/* ---- Close button (mobile only) ---- */
.sidebar-close {
  display: none;
  position: absolute;
  top: 14px; right: 14px;
  width: 34px; height: 34px;
  border: none; border-radius: 8px;
  background: rgba(255,255,255,0.08);
  color: rgba(255,255,255,0.7);
  cursor: pointer;
  align-items: center;
  justify-content: center;
  z-index: 10;
}
.sidebar-close:active { background: rgba(255,255,255,0.15); }

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    top: 0; left: 0; bottom: 0;
    width: 280px;
    max-width: 85vw;
    z-index: 100;
    transform: translateX(-100%);
    transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: none;
  }
  .sidebar--mobile-open {
    transform: translateX(0);
    box-shadow: 8px 0 40px rgba(0,0,0,0.35);
  }
  .sidebar-close {
    display: flex;
  }
  .sidebar-brand {
    padding-top: 18px;
    padding-bottom: 20px;
  }
}

@media (max-width: 380px) {
  .sidebar {
    width: 100vw;
    max-width: 100vw;
  }
}
</style>

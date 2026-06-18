<template>
  <div class="app-layout">
    <!-- Mobile top bar -->
    <header v-if="isMobile" class="mobile-bar">
      <button class="hamburger-btn" @click="sidebarOpen = !sidebarOpen" aria-label="菜单">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
          <line x1="3" y1="6" x2="21" y2="6"></line>
          <line x1="3" y1="12" x2="21" y2="12"></line>
          <line x1="3" y1="18" x2="21" y2="18"></line>
        </svg>
      </button>
      <span class="mobile-bar__title">法智 LexMind</span>
      <span class="mobile-bar__spacer"></span>
    </header>

    <!-- Sidebar overlay (mobile only) -->
    <div
      v-if="isMobile && sidebarOpen"
      class="sidebar-overlay"
      @click="sidebarOpen = false"
    ></div>

    <!-- Sidebar -->
    <AppSidebar
      :class="{ 'sidebar--mobile-open': sidebarOpen }"
      @navigate="sidebarOpen = false"
    />

    <!-- Main content -->
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, provide } from 'vue'
import { useRoute } from 'vue-router'
import AppSidebar from './components/AppSidebar.vue'

const route = useRoute()
const sidebarOpen = ref(false)
const isMobile = ref(false)

function checkMobile() {
  isMobile.value = window.innerWidth <= 768
  if (!isMobile.value) sidebarOpen.value = false
}

onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
})
onUnmounted(() => {
  window.removeEventListener('resize', checkMobile)
})

// Close sidebar on route change (mobile)
watch(() => route.fullPath, () => {
  if (isMobile.value) sidebarOpen.value = false
})
</script>

<style scoped>
.app-layout {
  display: flex;
  height: 100vh;
  position: relative;
}

/* ---- Mobile top bar ---- */
.mobile-bar {
  display: none;
  height: 52px;
  background: var(--primary-dark, #0f2440);
  color: #fff;
  align-items: center;
  padding: 0 12px;
  gap: 12px;
  flex-shrink: 0;
  z-index: 100;
  position: relative;
}
.hamburger-btn {
  width: 36px; height: 36px;
  border: none; border-radius: 8px;
  background: transparent;
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s;
}
.hamburger-btn:active { background: rgba(255,255,255,0.1); }
.mobile-bar__title {
  font-size: 1rem;
  font-weight: 600;
  letter-spacing: 0.03em;
}
.mobile-bar__spacer { flex: 1; }

/* ---- Sidebar overlay ---- */
.sidebar-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.45);
  z-index: 90;
  animation: fadeIn 0.2s ease;
}
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

/* ---- Main content ---- */
.main-content {
  flex: 1;
  overflow-y: auto;
  background: var(--bg, #f7f8fa);
  min-width: 0;
}

/* ---- Mobile ---- */
@media (max-width: 768px) {
  .app-layout {
    flex-direction: column;
  }
  .mobile-bar {
    display: flex;
  }
  .main-content {
    height: calc(100vh - 52px);
  }
}
</style>

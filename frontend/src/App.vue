<template>
  <div class="app-layout">
    <AppSidebar />
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import AppSidebar from './components/AppSidebar.vue'
</script>

<style scoped>
.app-layout { display: flex; height: 100vh; }
.main-content { flex: 1; overflow-y: auto; background: var(--bg); }
</style>

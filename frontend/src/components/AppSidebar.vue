<template>
  <aside class="sidebar">
    <div class="sidebar-brand">
      <span class="brand-icon">⚖️</span>
      <div>
        <span class="brand-name">法智</span>
        <span class="brand-sub">LexMind</span>
      </div>
    </div>
    <nav class="sidebar-nav">
      <router-link to="/" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
        </span>
        <span class="nav-label">法律问答</span>
      </router-link>
      <router-link to="/knowledge" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
        </span>
        <span class="nav-label">知识库</span>
      </router-link>
      <router-link to="/document" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
        </span>
        <span class="nav-label">文档分析</span>
      </router-link>
    </nav>
    <div class="sidebar-footer">
      <router-link to="/about" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
        </span>
        <span class="nav-label">关于</span>
      </router-link>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-width);
  height: 100vh;
  background: linear-gradient(180deg, #0f2440 0%, #1a365d 100%);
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
.sidebar-nav { flex: 1; padding: 16px 0; }
.sidebar-footer { padding: 12px 0; border-top: 1px solid rgba(255,255,255,0.08); }
.nav-item {
  display: flex; align-items: center; gap: 12px;
  padding: 11px 20px; margin: 0 8px 2px;
  border-radius: 10px;
  color: rgba(255,255,255,0.6);
  font-size: 0.9rem; font-weight: 500;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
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
</style>

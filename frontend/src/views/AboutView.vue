<template>
  <div class="about-page">
    <!-- 台灯光晕效果 -->
    <div class="lamp-glow" />

    <!-- 内容容器 -->
    <div class="about-container">
      <!-- 徽章 -->
      <div class="badge">
        <span class="badge__dot" />
        <span class="badge__text">法律科技方向 · 软件工程 · 大三</span>
      </div>

      <!-- 标题 -->
      <h1 class="title">你好，我是陈国栋</h1>

      <!-- 副标题 -->
      <p class="subtitle">
        用代码连接法律与智能。这里是「<strong>法智 LexMind</strong>」的起点。
      </p>

      <!-- 特性卡片 -->
      <div class="cards">
        <div class="card">
          <div class="card__clip" />
          <h3 class="card__title">法智 LexMind</h3>
          <p class="card__desc">
            专业法律AI助手，RAG知识库驱动
          </p>
        </div>

        <div class="card">
          <div class="card__clip" />
          <h3 class="card__title">技术实现</h3>
          <p class="card__desc">
            FastAPI · LangChain · Vue 3 · ChromaDB
          </p>
        </div>

        <div class="card">
          <div class="card__clip" />
          <h3 class="card__title">开源精神</h3>
          <p class="card__desc">
            内置核心法律库，支持用户自建
          </p>
        </div>
      </div>

      <!-- CTA 按钮 -->
      <router-link to="/" class="cta-btn">
        进入法律助手&ensp;&rarr;
      </router-link>

      <!-- 底部装饰文字 -->
      <p class="footer-note">
        法智 LexMind &mdash; 让每一份法律咨询都有据可依
      </p>
    </div>
  </div>
</template>

<script setup>
// AboutView — 陈国栋个人品牌彩蛋页
// 独立主题，不使用项目全局CSS变量
</script>

<style scoped>
/* ================================================================
   配色方案（硬编码，独立于法律工作台深蓝主题）
   暖纸色 #faf5ed  ·  琥珀色 #e8983e  ·  墨色 #3d3226
   ================================================================ */

/* ---- 页面容器 ---- */
.about-page {
  position: relative;
  min-height: 100vh;
  background-color: #faf5ed;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  font-family: 'Noto Serif SC', 'Source Han Serif SC', 'SimSun', serif;
}

/* ---- 笔记本横线背景 ---- */
.about-page::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image: repeating-linear-gradient(
    to bottom,
    transparent,
    transparent 27px,
    rgba(180, 160, 140, 0.18) 27px,
    rgba(180, 160, 140, 0.18) 28px
  );
  z-index: 0;
}

/* ---- 台灯光晕 ---- */
.lamp-glow {
  position: fixed;
  top: -120px;
  left: 50%;
  transform: translateX(-50%);
  width: 620px;
  height: 420px;
  border-radius: 50%;
  background: radial-gradient(
    ellipse at 50% 40%,
    rgba(232, 152, 62, 0.22) 0%,
    rgba(232, 152, 62, 0.08) 35%,
    rgba(250, 245, 237, 0) 70%
  );
  z-index: 0;
  pointer-events: none;
  animation: lampFlicker 5s ease-in-out infinite alternate;
}

@keyframes lampFlicker {
  0%   { opacity: 0.75; }
  50%  { opacity: 1; }
  100% { opacity: 0.8; }
}

/* ---- 内容容器 ---- */
.about-container {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 3rem 2rem 4rem;
  max-width: 720px;
  width: 100%;
}

/* ---- 徽章 ---- */
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.35rem 1rem;
  border-radius: 999px;
  background: rgba(61, 50, 38, 0.06);
  border: 1px solid rgba(61, 50, 38, 0.12);
  color: #3d3226;
  font-size: 0.85rem;
  letter-spacing: 0.03em;
  margin-bottom: 2rem;
}

.badge__dot {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #4a9e6b;
  box-shadow: 0 0 6px rgba(74, 158, 107, 0.5);
  flex-shrink: 0;
}

/* ---- 标题 — 手写体 ---- */
.title {
  font-family: 'Ma Shan Zheng', 'KaiTi', 'STKaiti', cursive;
  font-size: 3rem;
  font-weight: 400;
  color: #3d3226;
  line-height: 1.3;
  margin: 0 0 0.75rem;
  letter-spacing: 0.04em;
}

/* ---- 副标题 ---- */
.subtitle {
  font-size: 1.1rem;
  color: rgba(61, 50, 38, 0.72);
  line-height: 1.8;
  margin: 0 0 3rem;
  max-width: 480px;
}

.subtitle strong {
  color: #3d3226;
  font-weight: 600;
}

/* ---- 卡片网格 ---- */
.cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.25rem;
  width: 100%;
  margin-bottom: 2.5rem;
}

/* ---- 单张卡片 — 论文纸风格 ---- */
.card {
  position: relative;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-radius: 4px 12px 6px 10px / 6px 10px 4px 12px;
  padding: 1.5rem 1.25rem;
  box-shadow:
    0 2px 8px rgba(61, 50, 38, 0.06),
    0 6px 20px rgba(61, 50, 38, 0.04);
  border: 1px solid rgba(61, 50, 38, 0.08);
}

/* 回形针装饰 */
.card__clip {
  position: absolute;
  top: -5px;
  left: 50%;
  transform: translateX(-50%);
  width: 26px;
  height: 14px;
  border: 2px solid #c0b0a0;
  border-radius: 6px 6px 3px 3px / 8px 8px 4px 4px;
  background: transparent;
}

.card__clip::after {
  content: '';
  position: absolute;
  top: 3px;
  left: 4px;
  right: 4px;
  height: 4px;
  border: 1.5px solid #c0b0a0;
  border-top: none;
  border-radius: 0 0 2px 2px;
}

.card__title {
  font-size: 1rem;
  font-weight: 700;
  color: #3d3226;
  margin: 0 0 0.5rem;
}

.card__desc {
  font-size: 0.88rem;
  color: rgba(61, 50, 38, 0.65);
  line-height: 1.6;
  margin: 0;
}

/* ---- CTA 按钮 ---- */
.cta-btn {
  display: inline-flex;
  align-items: center;
  padding: 0.75rem 2rem;
  border-radius: 8px;
  background: #1e3a5f;
  color: #fff;
  font-size: 1rem;
  font-weight: 500;
  text-decoration: none;
  letter-spacing: 0.04em;
  transition: background 0.25s, box-shadow 0.25s, transform 0.25s;
  box-shadow: 0 4px 14px rgba(30, 58, 95, 0.25);
}

.cta-btn:hover {
  background: #2c5282;
  box-shadow: 0 6px 22px rgba(30, 58, 95, 0.35);
  transform: translateY(-1px);
}

.cta-btn:active {
  transform: translateY(0);
}

/* ---- 底部装饰文字 ---- */
.footer-note {
  margin-top: 2rem;
  font-size: 0.8rem;
  color: rgba(61, 50, 38, 0.38);
  letter-spacing: 0.05em;
}

/* ---- 响应式 ---- */
@media (max-width: 768px) {
  .lamp-glow { width: 340px; height: 260px; }
  .about-container {
    padding: 2rem 1.25rem 3rem;
    max-width: 100%;
  }
  .title { font-size: 2.2rem; }
  .subtitle {
    font-size: 0.92rem;
    max-width: 320px;
  }
  .badge { font-size: 0.78rem; padding: 6px 16px; }
  .cards { grid-template-columns: 1fr; gap: 1rem; }
  .enter-btn {
    padding: 10px 28px;
    font-size: 0.88rem;
  }
}

@media (max-width: 380px) {
  .title { font-size: 1.8rem; }
  .subtitle { font-size: 0.82rem; max-width: 280px; }
  .badge { font-size: 0.72rem; padding: 4px 12px; }
  .card {
    padding: 18px 14px;
  }
  .card__title { font-size: 1rem; }
  .card__desc { font-size: 0.72rem; }
}
</style>

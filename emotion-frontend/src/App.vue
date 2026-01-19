<template>
  <div class="app-root">
    <!-- 手势调试指示器 -->
    <GestureDebugIndicator />

    <!-- 顶部导航栏 -->
    <header class="app-header">
      <div class="header-inner">
        <div class="app-title">AI 情绪健康助理</div>
        <nav class="app-nav">
          <router-link to="/emotion" class="nav-tab" active-class="nav-tab--active">
            实时情绪
          </router-link>
          <router-link to="/suggestions" class="nav-tab" active-class="nav-tab--active">
            建议浏览
          </router-link>
          <router-link to="/exercise/breath" class="nav-tab" active-class="nav-tab--active">
            呼吸练习
          </router-link>
          <router-link to="/session/summary" class="nav-tab" active-class="nav-tab--active">
            会话总结
          </router-link>
          <router-link to="/history" class="nav-tab" active-class="nav-tab--active">
            历史与设置
          </router-link>
        </nav>
        <div class="spacer"></div>
        <div class="session-controls">
          <!-- 手势控制开关 -->
          <button 
            class="gesture-toggle-button"
            :class="{ 'gesture-enabled': gestureEnabled }"
            @click="toggleGesture"
            :title="gestureEnabled ? '手势控制已启用' : '手势控制已禁用'"
          >
            <span class="gesture-icon">{{ gestureEnabled ? '👋' : '🚫' }}</span>
          </button>

          <button 
            v-if="!sessionStore.isActive" 
            class="session-button session-button--start"
            @click="startSession"
          >
            开始会话
          </button>
          <button 
            v-else 
            class="session-button session-button--end"
            @click="endSession"
          >
            结束会话
          </button>
        </div>
      </div>
    </header>

    <!-- 主内容区域 -->
    <main class="app-main">
      <div class="main-container">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup>
import { onMounted, onBeforeUnmount } from 'vue'
import { sessionStore } from './store/session'
import { saveSession } from './utils/sessionStorage'
import { buildSessionSummary } from './utils/sessionSummary'
import { useRouter } from 'vue-router'
import { useGesture } from './composables/useGesture'
import GestureDebugIndicator from './components/GestureDebugIndicator.vue'

const router = useRouter()

// 手势控制
const { 
  gestureEnabled, 
  onRawGestureEvent, 
  onKeyboardEvent,
  toggleGesture 
} = useGesture()

// 键盘事件监听（用于开发调试）
onMounted(() => {
  window.addEventListener('keydown', onKeyboardEvent)
  console.log('[App] 手势系统已初始化，可使用键盘模拟：← → Enter Esc')
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeyboardEvent)
})

// 暴露给全局，供 WebSocket 调用
window.__onGestureEvent = onRawGestureEvent

// 开始会话
function startSession() {
  sessionStore.isActive = true
  sessionStore.startTime = Date.now()
  sessionStore.events = []
  sessionStore.exerciseCount = 0
  sessionStore.adoptedSuggestionCount = 0
  sessionStore.exerciseSessions = []
  sessionStore.adoptedSuggestionList = []
  console.log('[Session] 会话已开始')
}

// 结束会话并保存
function endSession() {
  if (!sessionStore.isActive || !sessionStore.startTime) return

  const endTime = Date.now()
  const durationSec = Math.round((endTime - sessionStore.startTime) / 1000)
  const events = [...sessionStore.events]

  // 统计主情绪
  const emotionCount = {}
  events.forEach(e => {
    const emo = e.emotion || 'neutral'
    emotionCount[emo] = (emotionCount[emo] || 0) + 1
  })

  let mainEmotion = 'neutral'
  let maxCount = 0
  Object.entries(emotionCount).forEach(([emo, cnt]) => {
    if (cnt > maxCount) {
      maxCount = cnt
      mainEmotion = emo
    }
  })

  // 构建会话对象草稿
  const draft = {
    id: `sess_${new Date().toISOString()}`,
    startTime: sessionStore.startTime,
    endTime,
    durationSec,
    events,
    exerciseCount: sessionStore.exerciseCount,
    adoptedSuggestionCount: sessionStore.adoptedSuggestionCount,
    exerciseSessions: [...sessionStore.exerciseSessions],
    adoptedSuggestionList: [...sessionStore.adoptedSuggestionList],
    summary: {
      mainEmotion,
      emotionCount,
      totalEvents: events.length
    }
  }

  // 生成会话总结文本
  const { summaryText, volatilityLabel, durationLabel } = buildSessionSummary(draft)
  draft.summary.summaryText = summaryText
  draft.summary.volatilityLabel = volatilityLabel
  draft.summary.durationLabel = durationLabel

  const sessionObj = draft

  // 保存到 localStorage
  saveSession(sessionObj)
  console.log('[Session] 会话已结束并保存', sessionObj)

  // 重置状态
  sessionStore.isActive = false
  sessionStore.startTime = null
  sessionStore.events = []

  router.push('/session/summary')
}
</script>

<style>
/* 全局样式重置 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

/* CSS 变量 - 深色主题（默认） */
:root,
:root[data-theme="dark"] {
  --bg-gradient-start: #1a1a2e;
  --bg-gradient-mid: #16213e;
  --bg-gradient-end: #0f3460;
  
  --header-bg: rgba(10, 18, 40, 0.85);
  --card-bg: rgba(10, 18, 40, 0.6);
  --card-bg-alt: rgba(8, 17, 35, 0.85);
  
  --text-primary: #ffffff;
  --text-secondary: rgba(255, 255, 255, 0.7);
  --text-tertiary: rgba(255, 255, 255, 0.5);
  
  --border-color: rgba(255, 255, 255, 0.08);
  --border-color-hover: rgba(79, 192, 255, 0.6);
  
  /* 深色模式特有的阴影 */
  --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.4);
  --shadow-lg: 0 20px 40px rgba(0, 0, 0, 0.6);
}

/* CSS 变量 - 浅色主题 */
:root[data-theme="light"] {
  --bg-gradient-start: #f5f7fa;
  --bg-gradient-mid: #e8ecf1;
  --bg-gradient-end: #dce3eb;
  
  --header-bg: rgba(255, 255, 255, 0.95);
  --card-bg: rgba(255, 255, 255, 0.95);
  --card-bg-alt: rgba(248, 250, 252, 1);
  
  --text-primary: #1a202c;
  --text-secondary: #4a5568;
  --text-tertiary: #718096;
  
  --border-color: rgba(0, 0, 0, 0.1);
  --border-color-hover: rgba(79, 172, 254, 0.6);
  
  /* 浅色模式特有的阴影 */
  --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.08);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.12);
  --shadow-lg: 0 20px 40px rgba(0, 0, 0, 0.15);
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Helvetica Neue', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  transition: background 0.3s ease, color 0.3s ease;
}

/* 全局背景 */
.app-root {
  width: 100%;
  min-height: 100vh;
  background: linear-gradient(135deg, var(--bg-gradient-start) 0%, var(--bg-gradient-mid) 50%, var(--bg-gradient-end) 100%);
  position: relative;
  transition: background 0.3s ease;
}

/* 顶部导航栏 */
.app-header {
  height: 64px;
  background: var(--header-bg);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  z-index: 100;
  transition: background 0.3s ease, border-color 0.3s ease;
}

.header-inner {
  max-width: 1400px;
  height: 100%;
  margin: 0 auto;
  padding: 0 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.app-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: 0.5px;
  margin-right: 48px;
  transition: color 0.3s ease;
}

.app-nav {
  display: flex;
  gap: 8px;
}

.spacer {
  flex: 1;
  min-width: 40px;
}

.session-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.gesture-toggle-button {
  width: 40px;
  height: 40px;
  border: 2px solid var(--border-color);
  border-radius: 50%;
  background: var(--card-bg);
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
}

.gesture-toggle-button:hover {
  border-color: var(--border-color-hover);
  transform: scale(1.05);
}

.gesture-toggle-button.gesture-enabled {
  border-color: #2ecc71;
  background: rgba(46, 204, 113, 0.1);
}

.gesture-icon {
  line-height: 1;
}

.session-button {
  padding: 8px 20px;
  border: none;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.session-button--start {
  background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
  color: #ffffff;
}

.session-button--start:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(46, 204, 113, 0.4);
}

.session-button--end {
  background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
  color: #ffffff;
}

.session-button--end:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(231, 76, 60, 0.4);
}

.session-button:active {
  transform: translateY(0);
}

.nav-tab {
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tab:hover {
  color: var(--text-primary);
  background: rgba(79, 172, 254, 0.1);
}

.nav-tab--active {
  color: var(--text-primary);
  background: rgba(79, 172, 254, 0.15);
}

.nav-tab--active::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 16px;
  right: 16px;
  height: 2px;
  background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%);
  border-radius: 2px;
}

/* 主内容区域 */
.app-main {
  min-height: calc(100vh - 64px);
  padding: 32px 40px;
}

.main-container {
  max-width: 1400px;
  margin: 0 auto;
}

/* 响应式 */
@media (max-width: 960px) {
  .header-inner {
    padding: 0 20px;
  }

  .app-title {
    font-size: 16px;
  }

  .app-nav {
    gap: 4px;
  }

  .nav-tab {
    padding: 6px 12px;
    font-size: 13px;
  }

  .app-main {
    padding: 24px 16px;
  }
}

@media (max-width: 768px) {
  .app-nav {
    flex-wrap: wrap;
  }
  
  .header-inner {
    flex-wrap: wrap;
    height: auto;
    padding: 12px 16px;
  }
  
  .app-title {
    font-size: 15px;
    margin-right: 0;
    width: 100%;
    margin-bottom: 8px;
  }
  
  .app-nav {
    order: 3;
    width: 100%;
    margin-top: 8px;
    justify-content: flex-start;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
  
  .nav-tab {
    padding: 6px 10px;
    font-size: 12px;
    white-space: nowrap;
  }
  
  .spacer {
    display: none;
  }
  
  .session-controls {
    margin-left: auto;
  }
  
  .gesture-toggle-button {
    width: 36px;
    height: 36px;
    font-size: 18px;
  }
  
  .session-button {
    padding: 6px 16px;
    font-size: 12px;
  }
  
  .app-main {
    padding: 16px 12px;
  }
}
</style>

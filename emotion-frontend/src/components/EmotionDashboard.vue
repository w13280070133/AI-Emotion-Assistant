<script setup>
import { reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import VideoStream from './VideoStream.vue'

// WebSocket 连接实例（模块级变量）
let ws = null

// 状态数据
const state = reactive({
  connected: false,
  emotion: '-',          // 原始英文标签：neutral / happy / sad ...
  confidence: null,      // 0.0 ~ 1.0
  timestamp: null,       // 后端传来的时间字符串
  lastUpdated: null,     // 前端本地更新时间
  messages: []           // 最近的原始 JSON 日志
})

// 情绪映射表：英文 -> 中文 + 颜色
const EMOTION_MAP = {
  neutral: { label: '平静', color: '#38bdf8' },
  happy: { label: '愉悦', color: '#22c55e' },
  sad: { label: '低落', color: '#6366f1' },
  angry: { label: '愤怒', color: '#f97316' },
  surprise: { label: '惊讶', color: '#a855f7' },
  fear: { label: '紧张/恐惧', color: '#facc15' },
  disgust: { label: '厌恶', color: '#fb7185' }
}

// 计算属性：展示用情绪文字
const displayEmotion = computed(() => {
  const info = EMOTION_MAP[state.emotion]
  if (info) return info.label
  if (!state.connected) return '未连接'
  return '识别中...'
})

// 计算属性：情绪英文代号展示
const displayEmotionCode = computed(() => {
  return state.emotion && state.emotion !== '-' ? state.emotion : '-'
})

// 计算属性：置信度百分比
const confidencePercent = computed(() => {
  if (state.confidence == null) return '-'
  return Math.round(state.confidence * 100) + '%'
})

// WebSocket 连接状态文案
const statusText = computed(() => {
  return state.connected ? 'WebSocket 已连接' : '未连接'
})

const statusClass = computed(() => {
  return state.connected ? 'status-badge online' : 'status-badge offline'
})

// 最近更新时间显示
const lastUpdatedText = computed(() => {
  if (!state.lastUpdated) return '尚未收到数据'
  return state.lastUpdated.toLocaleTimeString()
})

// 建立 WebSocket 连接
function connect() {
  // 避免重复连接
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
    return
  }

  ws = new WebSocket('ws://127.0.0.1:9200/ws/emotion')

  ws.onopen = () => {
    state.connected = true
    console.log('[WS] connected')
  }

  ws.onclose = () => {
    state.connected = false
    console.log('[WS] closed')
  }

  ws.onerror = (err) => {
    state.connected = false
    console.error('[WS] error', err)
  }

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      state.emotion = data.emotion || '-'
      state.confidence = data.confidence ?? null
      state.timestamp = data.timestamp || null
      state.lastUpdated = new Date()

      const timeLabel = state.lastUpdated.toLocaleTimeString()
      state.messages.unshift(`[${timeLabel}] ${event.data}`)

      // 只保留最近 40 条记录
      if (state.messages.length > 40) {
        state.messages.pop()
      }
    } catch (e) {
      console.error('解析 WebSocket 消息失败:', e)
    }
  }
}

// 主动断开
function disconnect() {
  if (ws) {
    ws.close()
    ws = null
  }
}

onMounted(() => {
  connect()
})

onBeforeUnmount(() => {
  disconnect()
})
</script>

<template>
  <div class="dashboard-root">
    <!-- 顶部标题区 -->
    <header class="dashboard-header">
      <div>
        <h1 class="title">Emotion Assistant · 实时情绪面板</h1>
        <p class="subtitle">
          从 Python 视觉服务 → Java 后端 → WebSocket → 前端的完整实时链路。
        </p>
      </div>
      <div class="header-right">
        <span :class="statusClass">
          {{ statusText }}
        </span>
        <button class="pill-button" type="button" @click="state.connected ? disconnect() : connect()">
          {{ state.connected ? '断开连接' : '重新连接' }}
        </button>
      </div>
    </header>

    <!-- 主体布局：视频流 + 情绪卡片 + 日志 -->
    <main class="dashboard-main">
      <!-- 视频流区域 -->
      <section class="card video-card">
        <VideoStream />
      </section>

      <!-- 左侧：当前情绪卡片 -->
      <section class="card primary-card">
        <div class="card-header">
          <span class="card-label">当前主情绪</span>
          <span class="timestamp">最近更新：{{ lastUpdatedText }}</span>
        </div>

        <div class="emotion-row">
          <div class="emotion-main">
            <div class="emotion-text">
              {{ displayEmotion }}
            </div>
            <div class="emotion-code">
              {{ displayEmotionCode }}
            </div>
          </div>

          <div class="emotion-meta">
            <div class="meta-item">
              <div class="meta-label">置信度</div>
              <div class="meta-value">{{ confidencePercent }}</div>
            </div>
            <div class="meta-item">
              <div class="meta-label">原始时间戳</div>
              <div class="meta-value small">
                {{ state.timestamp || '-' }}
              </div>
            </div>
          </div>
        </div>

        <div class="hint-row">
          <p>说明：当前展示的是后端每秒聚合后的主情绪结果。后续会在这里叠加「情绪状态」与「建议文案」。</p>
        </div>
      </section>

      <!-- 右侧：原始消息日志 -->
      <section class="card log-card">
        <div class="card-header">
          <span class="card-label">实时消息流（WebSocket 原始数据）</span>
        </div>
        <div class="log-body">
          <div
            v-if="state.messages.length === 0"
            class="log-empty"
          >
            尚未收到任何消息，请确认 Python 服务和 Java 后端均已启动。
          </div>
          <pre v-else class="log-content">
<span
  v-for="(line, index) in state.messages"
  :key="index"
>{{ line }}</span>
          </pre>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.dashboard-root {
  max-width: 1120px;
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 顶部标题区 */
.dashboard-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.title {
  margin: 0;
  font-size: 26px;
  letter-spacing: 0.04em;
}

.subtitle {
  margin: 6px 0 0;
  font-size: 13px;
  color: #a1a1aa;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 状态徽章 */
.status-badge {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  border: 1px solid rgba(148, 163, 184, 0.6);
}

.status-badge.online {
  background: rgba(22, 163, 74, 0.18);
  border-color: rgba(34, 197, 94, 0.9);
  color: #bbf7d0;
}

.status-badge.offline {
  background: rgba(148, 163, 184, 0.12);
  border-color: rgba(148, 163, 184, 0.75);
  color: #e5e7eb;
}

/* 按钮 */
.pill-button {
  border: none;
  outline: none;
  border-radius: 999px;
  padding: 6px 14px;
  font-size: 13px;
  cursor: pointer;
  background: linear-gradient(135deg, #4f46e5, #22c1c3);
  color: #e5e7eb;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.7);
  transition: transform 0.12s ease, box-shadow 0.12s ease, opacity 0.12s ease;
}

.pill-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 28px rgba(15, 23, 42, 0.9);
}

.pill-button:active {
  transform: translateY(0);
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.7);
  opacity: 0.9;
}

/* 主体布局 */
.dashboard-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  grid-template-rows: auto auto;
  gap: 18px;
}

/* 视频流占据左上角 */
.video-card {
  grid-column: 1;
  grid-row: 1;
}

/* 情绪卡片占据右上角 */
.primary-card {
  grid-column: 2;
  grid-row: 1;
}

/* 日志卡片占据整个第二行 */
.log-card {
  grid-column: 1 / -1;
  grid-row: 2;
}

@media (max-width: 900px) {
  .dashboard-main {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto auto auto;
  }
  
  .video-card {
    grid-column: 1;
    grid-row: 1;
  }
  
  .primary-card {
    grid-column: 1;
    grid-row: 2;
  }
  
  .log-card {
    grid-column: 1;
    grid-row: 3;
  }
}

/* 通用卡片 */
.card {
  position: relative;
  border-radius: 20px;
  padding: 18px 20px;
  background:
    radial-gradient(circle at top left, rgba(56, 189, 248, 0.12), transparent 55%),
    radial-gradient(circle at bottom right, rgba(129, 140, 248, 0.22), transparent 55%),
    rgba(15, 23, 42, 0.9);
  border: 1px solid rgba(148, 163, 184, 0.5);
  box-shadow:
    0 18px 45px rgba(15, 23, 42, 0.9),
    0 0 0 1px rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(18px);
}

/* 左侧主卡片 */
.primary-card {
  min-height: 220px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.card-label {
  font-size: 13px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #a5b4fc;
}

.timestamp {
  font-size: 12px;
  color: #9ca3af;
}

/* 情绪主展示行 */
.emotion-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: stretch;
}

/* 左半：大号情绪文字，更亮、更醒目 */
.emotion-main {
  flex: 1.2;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.emotion-text {
  font-size: 44px;
  line-height: 1.1;
  font-weight: 700;
  background: linear-gradient(135deg, #e5e7eb, #c7d2fe);
  -webkit-background-clip: text;
  color: transparent;
  text-shadow: 0 10px 30px rgba(15, 23, 42, 0.85);
}

.emotion-code {
  margin-top: 8px;
  font-size: 14px;
  color: #a5b4fc;
}

/* 右半：元信息区（置信度 + 时间戳），提升对比度 */
.emotion-meta {
  flex: 0.9;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-left: 16px;
  border-left: 1px solid rgba(148, 163, 184, 0.4);
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.meta-label {
  font-size: 12px;
  color: #a1a1aa;
}

/* 关键数字：置信度、主要数值，用渐变 + 更大字号 */
.meta-value {
  font-size: 20px;
  font-weight: 600;
  background: linear-gradient(135deg, #38bdf8, #a855f7);
  -webkit-background-clip: text;
  color: transparent;
}

/* 时间戳：变亮一点、减小透明度但保持可读 */
.meta-value.small {
  font-size: 12px;
  color: #e5e7eb;
  opacity: 0.85;
  background: none;
}

/* 底部说明文字稍微亮一点 */
.hint-row {
  margin-top: 16px;
  font-size: 12px;
  color: #cbd5f5;
}

/* 日志卡片 */
.log-card {
  min-height: 220px;
}

.log-body {
  margin-top: 8px;
  border-radius: 14px;
  border: 1px solid rgba(148, 163, 184, 0.5);
  background: rgba(15, 23, 42, 0.96);
  padding: 6px 8px;
  height: 230px;
  display: flex;
  flex-direction: column;
}

/* 空状态 */
.log-empty {
  font-size: 13px;
  color: #9ca3af;
}

/* ===== WebSocket 日志区：隐藏滚动条但保留滚动能力 ===== */
.log-content {
  margin: 0;
  padding: 0 4px 0 0;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas,
    "Liberation Mono", "Courier New", monospace;
  font-size: 11px;
  line-height: 1.4;
  color: #e5e7eb;
  /* 关键：按换行符分行，不要整串挤在一行 */
  white-space: pre-line;
  word-break: break-all;
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;

  /* Firefox 隐藏滚动条 */
  scrollbar-width: none;
}



/* Chrome / Edge 隐藏滚动条 */
.log-content::-webkit-scrollbar {
  width: 0;
  height: 0;
}

/* 保持内容不被切掉底部一点点 */
.log-content span:last-child {
  padding-bottom: 2px;
}
</style>


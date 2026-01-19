<template>
  <div class="emotion-dashboard">
    <div class="dashboard-grid">
      <!-- 左侧列 -->
      <div class="left-column">
        <!-- 视频流卡片 -->
        <div class="video-card">
          <VideoStream 
            :emotion="latestEmotion.emotion"
            :emotionZh="emotionDisplay.zh"
            :confidence="latestEmotion.confidence"
            :gesture="latestEmotion.gesture"
            :gestureZh="gestureZhMap[latestEmotion.gesture] || '无'"
            :hasFace="latestEmotion.hasFace"
          />
        </div>

        <!-- WebSocket 状态卡片 -->
        <div class="status-card">
          <div class="status-content">
            <div class="status-icon" :class="{ 'status-icon--ok': isConnected }">
              <span v-if="isConnected">✓</span>
              <span v-else>○</span>
            </div>
            <div class="status-info">
              <div class="status-label">WebSocket</div>
              <div class="status-text">{{ wsStatusText }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：主情绪卡片 -->
      <div class="emotion-card">
        <header class="card-header">
          <div class="title-row">
            <span class="live-pill">🔴 实时</span>
            <h2 class="card-title">情绪面板</h2>
          </div>
          <p class="card-subtitle">
            AI 实时识别你的面部表情，帮助你了解当前的情绪状态
          </p>
        </header>

        <div class="card-body">
          <!-- 未检测到人脸时的显示 -->
          <div v-if="!latestEmotion.hasFace" class="no-face-state">
            <div class="no-face-icon-large">👤</div>
            <div class="no-face-title">未检测到人脸</div>
            <div class="no-face-hint">请将面部对准摄像头</div>
          </div>

          <!-- 检测到人脸时的正常显示 -->
          <div v-else class="emotion-main">
            <div class="emotion-hero">
              <div class="hero-label">当前主情绪</div>
              <div class="hero-text">{{ emotionDisplay.zh }}</div>
              <div class="hero-sub">{{ emotionDisplay.en }}</div>
              <div class="gesture-line">
                当前手势：{{ gestureZhMap[latestEmotion.gesture] || '无' }}
                <span v-if="latestEmotion.gestureConfidence > 0" class="gesture-conf">
                  （{{ Math.round(latestEmotion.gestureConfidence * 100) }}%）
                </span>
              </div>
            </div>
            <div class="confidence-block">
              <div class="confidence-label">置信度</div>
              <div class="confidence-value">{{ confidencePercent }}%</div>
            </div>
          </div>

          <!-- 情绪状态 - 只在检测到人脸时显示 -->
          <div v-if="latestEmotion.hasFace && latestEmotion.stateText" class="state-row">
            <div class="state-label">当前状态</div>
            <div class="state-value">{{ latestEmotion.stateText }}</div>
          </div>

          <!-- 建议卡片 - 只在检测到人脸时显示 -->
          <div v-if="latestEmotion.hasFace && latestEmotion.suggestionTitle" class="suggestion-card">
            <div class="suggestion-header">
              <span class="badge" :class="`badge-${latestEmotion.suggestionLevel?.toLowerCase()}`">
                {{ latestEmotion.suggestionLevel }}
              </span>
              <h3 class="suggestion-title">{{ latestEmotion.suggestionTitle }}</h3>
            </div>
            <p class="suggestion-main">{{ latestEmotion.suggestionMain }}</p>
            <p v-if="latestEmotion.suggestionSub" class="suggestion-sub">{{ latestEmotion.suggestionSub }}</p>
            
            <div class="suggestion-actions">
              <button 
                v-if="latestEmotion.suggestionType === 'EXERCISE'" 
                class="action-button action-button--primary"
                @click="goToBreathExercise"
              >
                进入呼吸练习
              </button>
              <button 
                v-if="sessionStore.isActive && latestEmotion.suggestionId"
                class="action-button action-button--secondary"
                @click="adoptSuggestion"
              >
                采纳建议
              </button>
            </div>
          </div>

        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { sessionStore } from '../store/session'
import VideoStream from '../components/VideoStream.vue'

const router = useRouter()
const ws = ref(null)
const isConnected = ref(false)
const isConnecting = ref(false)
const reconnectAttempts = ref(0)
const nextRetryDelaySec = ref(0)
let reconnectTimerId = null

const latestEmotion = ref({
  emotion: 'neutral',
  confidence: 0,
  timestamp: '',
  gesture: 'none',
  gestureConfidence: 0,
  state: '',
  stateText: '',
  suggestionId: '',
  suggestionLevel: '',
  suggestionType: '',
  suggestionTitle: '',
  suggestionMain: '',
  suggestionSub: '',
  hasFace: true  // 是否检测到人脸，默认 true
})





const gestureZhMap = {
  'thumbs_up': '点赞 👍',
  'thumbs_down': '倒赞 👎',
  'ok': 'OK 👌',
  'open_hand': '张开手掌 ✋',
  'none': '无'
}

const emotionMetaMap = {
  neutral: { zh: '平静 / 中性' },
  happy: { zh: '愉快 / 积极' },
  sad: { zh: '低落 / 疲惫' },
  angry: { zh: '紧张 / 易怒' },
  fear: { zh: '焦虑 / 不安' },
  surprised: { zh: '惊讶 / 波动' }
}

const emotionDisplay = computed(() => {
  const meta = emotionMetaMap[latestEmotion.value.emotion] || emotionMetaMap.neutral
  return {
    zh: meta.zh,
    en: latestEmotion.value.emotion || 'neutral'
  }
})

const confidencePercent = computed(() => {
  return Math.round((latestEmotion.value.confidence ?? 0) * 100)
})

const wsStatusText = computed(() => {
  if (isConnected.value) return '已连接'
  if (isConnecting.value && reconnectAttempts.value === 0) return '连接中…'
  return '未连接'
})

function goToBreathExercise() {
  router.push('/exercise/breath')
}

// P6-1 阶段 2/3: 采纳建议
function adoptSuggestion() {
  if (!sessionStore.isActive || !latestEmotion.value.suggestionId) return
  
  sessionStore.adoptedSuggestionCount += 1
  sessionStore.adoptedSuggestionList.push({
    suggestionId: latestEmotion.value.suggestionId,
    timestamp: Date.now()
  })
  
  console.log('[Suggestion] 建议已采纳:', latestEmotion.value.suggestionId)
}



function scheduleReconnect() {
  if (reconnectTimerId) return
  reconnectAttempts.value += 1
  const delay = Math.min(10, Math.pow(2, reconnectAttempts.value - 1))
  nextRetryDelaySec.value = delay
  reconnectTimerId = window.setTimeout(() => {
    reconnectTimerId = null
    connectWebSocket()
  }, delay * 1000)
}

function connectWebSocket() {
  if (ws.value) {
    try {
      ws.value.close()
    } catch (e) {
      console.warn('关闭旧 WebSocket 时出错', e)
    }
    ws.value = null
  }

  isConnecting.value = true
  
  // 连接到本地WebSocket服务
  const wsUrl = 'ws://localhost:9200/ws/emotion'
  
  console.log('[WebSocket] 连接地址:', wsUrl)
  const socket = new WebSocket(wsUrl)
  ws.value = socket

  socket.onopen = () => {
    isConnected.value = true
    isConnecting.value = false
    reconnectAttempts.value = 0
    nextRetryDelaySec.value = 0
    if (reconnectTimerId) {
      clearTimeout(reconnectTimerId)
      reconnectTimerId = null
    }
  }

  socket.onmessage = event => {
    try {
      const data = JSON.parse(event.data || '{}')
      
      // 使用后端的 no_face 字段判断是否检测到人脸
      const hasFace = !(data.no_face ?? false)
      
      // 调试：打印接收到的数据
      if (!window.__wsFrameCount) window.__wsFrameCount = 0
      window.__wsFrameCount++
      
      // 每帧都打印情绪，方便调试同步问题
      console.log(`[WS] Frame ${window.__wsFrameCount}: emotion=${data.emotion}, conf=${data.confidence}`)
      
      if (window.__wsFrameCount % 30 === 0 || data.gesture !== 'none') {
        console.log('[WebSocket] 详细数据:', {
          frame: window.__wsFrameCount,
          emotion: data.emotion,
          confidence: data.confidence,
          backend: data.backend,
          no_face: data.no_face,
          hasFace: hasFace,
          gesture: data.gesture,
          gesture_confidence: data.gesture_confidence
        })
      }
      
      // 人脸检测状态变化时立即打印
      if (latestEmotion.value.hasFace !== hasFace) {
        console.log('[FaceDetection] 状态变化:', {
          from: latestEmotion.value.hasFace ? '有人脸' : '无人脸',
          to: hasFace ? '有人脸' : '无人脸',
          backend: data.backend,
          emotion: data.emotion,
          confidence: data.confidence,
          no_face: data.no_face
        })
      }
      
      // 准备更新数据
      const updateData = {
        emotion: data.emotion ?? 'neutral',
        confidence: data.confidence ?? 0,
        timestamp: data.timestamp ?? '',
        gesture: data.gesture ?? 'none',
        gestureConfidence: data.gesture_confidence ?? 0,
        state: data.state ?? '',
        stateText: data.stateText ?? '',
        suggestionId: data.suggestionId ?? '',
        suggestionLevel: data.suggestionLevel ?? '',
        suggestionType: data.suggestionType ?? '',
        suggestionTitle: data.suggestionTitle ?? '',
        suggestionMain: data.suggestionMain ?? '',
        suggestionSub: data.suggestionSub ?? '',
        hasFace: hasFace
      }

      // 实时更新，不做节流
      latestEmotion.value = updateData
      
      // 调试：打印更新的情绪
      if (window.__wsFrameCount % 30 === 0) {
        console.log('[UI Update] 情绪已更新:', {
          emotion: updateData.emotion,
          confidence: updateData.confidence,
          display: emotionMetaMap[updateData.emotion]?.zh || '未知'
        })
      }

      // P6-1: 如果会话进行中，记录事件到会话
      if (sessionStore.isActive) {
        sessionStore.events.push(data)
      }

      // 手势事件分发：将后端手势转换为标准格式并分发
      if (data.gesture && data.gesture !== 'none') {
        // 支持多种格式：SWIPE_LEFT, swipe_left, SWIPE-LEFT 等
        const gestureStr = String(data.gesture).toUpperCase().replace(/-/g, '_')
        
        // 标准化映射
        const gestureMap = {
          'SWIPE_LEFT': 'SWIPE_LEFT',
          'SWIPE_RIGHT': 'SWIPE_RIGHT',
          'THUMBS_UP': 'THUMBS_UP',
          'THUMBSUP': 'THUMBS_UP',
          'FIST': 'FIST',
          'OPEN_HAND': 'OPEN_HAND',
          'OPENHAND': 'OPEN_HAND'
        }
        
        const standardGesture = gestureMap[gestureStr]
        if (standardGesture && window.__onGestureEvent) {
          console.log(`[Gesture] 原始手势: ${data.gesture} -> 标准格式: ${standardGesture}`)
          window.__onGestureEvent(standardGesture)
        } else {
          console.warn(`[Gesture] 无法识别的手势格式: ${data.gesture}`)
        }
      }
    } catch (err) {
      console.error('解析 WebSocket 消息失败', err)
    }
  }

  const handleCloseOrError = () => {
    isConnected.value = false
    isConnecting.value = false
    if (!reconnectTimerId) {
      scheduleReconnect()
    }
  }

  socket.onerror = handleCloseOrError
  socket.onclose = handleCloseOrError
}

onMounted(() => {
  connectWebSocket()
})

onBeforeUnmount(() => {
  if (ws.value) {
    try {
      ws.value.close()
    } catch (e) {
      console.warn('卸载时关闭 WebSocket 失败', e)
    }
  }
  if (reconnectTimerId) {
    clearTimeout(reconnectTimerId)
  }
})
</script>

<style scoped>
.emotion-dashboard {
  width: 100%;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  max-width: 1400px;
  margin: 0 auto;
  align-items: stretch;
}

.left-column {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.video-card {
  flex: 1;
  padding: 0;
  display: flex;
  align-items: center;
}

.status-card {
  padding: 24px 32px;
  border-radius: 20px;
  background: var(--card-bg, rgba(10, 18, 40, 0.6));
  border: 1px solid var(--border-color, rgba(255, 255, 255, 0.08));
  box-shadow: var(--shadow-md, 0 8px 24px rgba(0, 0, 0, 0.4));
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
}

.emotion-card {
  padding: 40px;
  border-radius: 28px;
  background: var(--card-bg, rgba(10, 18, 40, 0.6));
  border: 1px solid var(--border-color, rgba(255, 255, 255, 0.08));
  box-shadow: var(--shadow-lg, 0 20px 40px rgba(0, 0, 0, 0.6));
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  display: flex;
  flex-direction: column;
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
  /* 确保卡片始终可见 */
  min-height: 400px;
}

.card-header {
  margin-bottom: 28px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border-color);
  transition: border-color 0.3s ease;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.live-pill {
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.02em;
  background: rgba(231, 76, 60, 0.15);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
  display: flex;
  align-items: center;
  gap: 6px;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}

.card-title {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0;
  letter-spacing: -0.01em;
  transition: color 0.3s ease;
}

.card-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
  margin: 0;
  line-height: 1.6;
  font-weight: 500;
  transition: color 0.3s ease;
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 20px;
  flex: 1;
}

/* 未检测到人脸状态 */
.no-face-state {
  text-align: center;
  padding: 60px 20px;
}

.no-face-icon-large {
  font-size: 96px;
  margin-bottom: 24px;
  opacity: 0.4;
}

.no-face-title {
  font-size: 40px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 16px;
  letter-spacing: -0.02em;
  transition: color 0.3s ease;
}

.no-face-hint {
  font-size: 18px;
  color: var(--text-secondary);
  font-weight: 500;
  transition: color 0.3s ease;
}

.emotion-main {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  padding: 8px 0;
}

.emotion-hero {
  flex: 1;
}

.hero-label {
  font-size: 12px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 6px;
  transition: color 0.3s ease;
}

.hero-text {
  font-size: 64px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.1;
  margin-bottom: 8px;
  letter-spacing: -0.03em;
  transition: color 0.3s ease;
}

.hero-sub {
  font-size: 20px;
  color: var(--text-secondary);
  font-weight: 500;
  transition: color 0.3s ease;
}

.gesture-line {
  margin-top: 20px;
  font-size: 19px;
  color: var(--text-primary);
  font-weight: 500;
  transition: color 0.3s ease;
}

.gesture-conf {
  font-size: 17px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

.confidence-block {
  text-align: right;
}

.confidence-label {
  font-size: 14px;
  color: var(--text-tertiary);
  margin-bottom: 10px;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  transition: color 0.3s ease;
}

.confidence-value {
  font-size: 56px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  transition: color 0.3s ease;
}

.state-row {
  padding: 16px 20px;
  border-radius: 12px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.state-label {
  font-size: 12px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  margin-bottom: 6px;
  letter-spacing: 0.05em;
  transition: color 0.3s ease;
}

.state-value {
  font-size: 17px;
  font-weight: 500;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.suggestion-card {
  padding: 20px;
  border-radius: 14px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.badge {
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.badge-info {
  background: rgba(52, 152, 219, 0.2);
  color: #3498db;
  border: 1px solid rgba(52, 152, 219, 0.4);
}

.badge-good {
  background: rgba(46, 213, 115, 0.2);
  color: #2ecc71;
  border: 1px solid rgba(46, 213, 115, 0.4);
}

.badge-warn {
  background: rgba(231, 76, 60, 0.2);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.4);
}

.suggestion-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  transition: color 0.3s ease;
}

.suggestion-main {
  font-size: 15px;
  color: var(--text-primary);
  line-height: 1.6;
  margin: 0 0 10px 0;
  transition: color 0.3s ease;
}

.suggestion-sub {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.65);
  line-height: 1.4;
  margin: 0;
}

.suggestion-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}

.action-button {
  flex: 1;
  padding: 10px 20px;
  border: none;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.action-button--primary {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #ffffff;
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.3);
}

.action-button--primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(79, 172, 254, 0.4);
}

.action-button--secondary {
  background: rgba(46, 213, 115, 0.15);
  color: #2ecc71;
  border: 1px solid rgba(46, 213, 115, 0.3);
}

.action-button--secondary:hover {
  background: rgba(46, 213, 115, 0.25);
  transform: translateY(-1px);
}

.action-button:active {
  transform: translateY(0);
}

.status-content {
  display: flex;
  align-items: center;
  gap: 20px;
}

.status-icon {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: rgba(231, 76, 60, 0.2);
  border: 2px solid rgba(231, 76, 60, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  color: #e74c3c;
  transition: all 0.3s ease;
}

.status-icon--ok {
  background: rgba(46, 213, 115, 0.2);
  border-color: rgba(46, 213, 115, 0.4);
  color: #2ecc71;
  box-shadow: 0 0 20px rgba(46, 213, 115, 0.3);
}

.status-info {
  flex: 1;
}

.status-label {
  font-size: 13px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-bottom: 4px;
  font-weight: 600;
  transition: color 0.3s ease;
}

.status-text {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.01em;
  transition: color 0.3s ease;
}



@media (max-width: 960px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
  }
  
  .emotion-card {
    padding: 28px 24px;
  }
  
  .card-title {
    font-size: 22px;
  }
  
  .card-subtitle {
    font-size: 14px;
  }
  
  .hero-text {
    font-size: 48px;
  }
  
  .confidence-value {
    font-size: 42px;
  }
}

@media (max-width: 768px) {
  .dashboard-grid {
    gap: 16px;
  }
  
  .left-column {
    gap: 16px;
  }
  
  .emotion-card {
    padding: 20px 16px;
    border-radius: 20px;
  }
  
  .card-header {
    margin-bottom: 20px;
    padding-bottom: 16px;
  }
  
  .title-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .card-title {
    font-size: 20px;
  }
  
  .card-subtitle {
    font-size: 13px;
  }
  
  .live-pill {
    font-size: 11px;
    padding: 4px 10px;
  }
  
  .emotion-main {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .hero-text {
    font-size: 36px;
  }
  
  .hero-sub {
    font-size: 16px;
  }
  
  .gesture-line {
    font-size: 15px;
    margin-top: 12px;
  }
  
  .gesture-conf {
    font-size: 14px;
  }
  
  .confidence-block {
    text-align: left;
    width: 100%;
  }
  
  .confidence-value {
    font-size: 36px;
  }
  
  .no-face-icon-large {
    font-size: 72px;
    margin-bottom: 16px;
  }
  
  .no-face-title {
    font-size: 28px;
    margin-bottom: 12px;
  }
  
  .no-face-hint {
    font-size: 15px;
  }
  
  .suggestion-card {
    padding: 16px;
  }
  
  .suggestion-title {
    font-size: 15px;
  }
  
  .suggestion-main {
    font-size: 14px;
  }
  
  .suggestion-actions {
    flex-direction: column;
  }
  
  .action-button {
    width: 100%;
  }
  
  .status-card {
    padding: 16px 20px;
  }
  
  .status-icon {
    width: 48px;
    height: 48px;
    font-size: 24px;
  }
  
  .status-text {
    font-size: 18px;
  }
}

@media (max-width: 480px) {
  .hero-text {
    font-size: 28px;
  }
  
  .confidence-value {
    font-size: 28px;
  }
  
  .no-face-title {
    font-size: 24px;
  }
}
</style>

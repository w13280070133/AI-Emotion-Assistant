<template>
  <div class="session-summary-page">
    <div class="page-header">
      <h1 class="page-title">会话总结</h1>
      <p class="page-subtitle">
        结束一次会话后，这里会展示本次会话的主情绪、时长、练习/采纳次数和一条总结语。
        当前为占位内容，P6-1 完成 Session 生命周期后将接入真实数据。
      </p>
    </div>

    <div class="summary-card">
      <div class="summary-header">
        <h2 class="summary-title">{{ latestSession ? '最近会话概览' : '本次会话概览' }}</h2>
        <span v-if="latestSession" class="status-badge status-badge--completed">已完成</span>
        <span v-else class="status-badge">暂无会话</span>
      </div>

      <div class="summary-grid">
        <div class="summary-item">
          <div class="item-label">主情绪</div>
          <div class="item-value" :class="{ placeholder: !latestSession }">{{ mainEmotionZh }}</div>
          <div class="item-hint">会话中出现最多的情绪</div>
        </div>

        <div class="summary-item">
          <div class="item-label">会话时长</div>
          <div class="item-value" :class="{ placeholder: !latestSession }">{{ formattedDuration }}</div>
          <div class="item-hint">从开始到结束的总时长</div>
        </div>

        <div class="summary-item">
          <div class="item-label">练习次数</div>
          <div class="item-value" :class="{ placeholder: !latestSession }">{{ exerciseCount }}</div>
          <div class="item-hint">完成的呼吸练习次数</div>
        </div>

        <div class="summary-item">
          <div class="item-label">采纳建议次数</div>
          <div class="item-value" :class="{ placeholder: !latestSession }">{{ adoptedSuggestionCount }}</div>
          <div class="item-hint">查看或采纳的建议数量</div>
        </div>
      </div>

      <!-- 情绪分布图表 -->
      <div v-if="latestSession" class="emotion-chart-section">
        <h3 class="section-title">情绪分布</h3>
        <div class="emotion-bars">
          <div 
            v-for="(count, emotion) in emotionDistribution" 
            :key="emotion"
            class="emotion-bar-item"
          >
            <div class="emotion-bar-label">
              <span class="emotion-name">{{ emotionZhMap[emotion] || emotion }}</span>
              <span class="emotion-count">{{ count }} 次</span>
            </div>
            <div class="emotion-bar-track">
              <div 
                class="emotion-bar-fill" 
                :style="{ width: getEmotionPercentage(count) + '%' }"
                :class="`emotion-${emotion}`"
              ></div>
            </div>
            <div class="emotion-bar-percentage">{{ getEmotionPercentage(count) }}%</div>
          </div>
        </div>
      </div>

      <!-- 情绪时间轴 -->
      <div v-if="latestSession && emotionTimeline.length > 0" class="timeline-section">
        <h3 class="section-title">情绪时间轴</h3>
        <div class="timeline-container">
          <div class="timeline-line"></div>
          <div 
            v-for="(event, index) in emotionTimeline.slice(0, 10)" 
            :key="index"
            class="timeline-event"
          >
            <div class="timeline-dot" :class="`emotion-${event.emotion}`"></div>
            <div class="timeline-content">
              <div class="timeline-time">{{ event.timeLabel }}</div>
              <div class="timeline-emotion">{{ event.emotionZh }}</div>
              <div class="timeline-confidence">置信度: {{ event.confidencePercent }}%</div>
            </div>
          </div>
        </div>
        <div v-if="emotionTimeline.length > 10" class="timeline-more">
          还有 {{ emotionTimeline.length - 10 }} 个事件，查看完整详情可导出数据或访问会话详情页
        </div>
      </div>

      <div class="summary-conclusion">
        <h3 class="conclusion-title">会话总结</h3>
        <p class="conclusion-text">
          {{ summaryText }}
        </p>
        <p v-if="volatilityLabel" class="conclusion-meta">
          系统评估本次情绪波动：{{ volatilityLabel }}
        </p>
      </div>

      <div class="summary-actions">
        <button 
          class="action-button primary" 
          @click="startNewSession"
          :disabled="!latestSession"
        >
          开始新会话
        </button>
        <button 
          class="action-button secondary" 
          @click="exportData"
          :disabled="!latestSession"
        >
          导出数据 (JSON)
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { loadSessions } from '../utils/sessionStorage'
import { sessionStore } from '../store/session'

const router = useRouter()
const latestSession = ref(null)

// 情绪中文映射
const emotionZhMap = {
  neutral: '平静',
  happy: '愉快',
  sad: '低落',
  angry: '紧张',
  fear: '焦虑',
  surprised: '惊讶'
}

// 格式化时长
const formattedDuration = computed(() => {
  if (!latestSession.value) return '—'
  const sec = latestSession.value.durationSec
  const minutes = Math.floor(sec / 60)
  const seconds = sec % 60
  return `${minutes} 分钟 ${seconds} 秒`
})

// 主情绪中文
const mainEmotionZh = computed(() => {
  if (!latestSession.value) return '—'
  return emotionZhMap[latestSession.value.summary.mainEmotion] || latestSession.value.summary.mainEmotion
})

// 事件总数
const totalEvents = computed(() => {
  if (!latestSession.value) return '—'
  return latestSession.value.summary.totalEvents
})

// 练习次数
const exerciseCount = computed(() => {
  if (!latestSession.value) return '—'
  return latestSession.value.exerciseCount || 0
})

// 采纳建议次数
const adoptedSuggestionCount = computed(() => {
  if (!latestSession.value) return '—'
  return latestSession.value.adoptedSuggestionCount || 0
})

// 会话总结文案
const summaryText = computed(() => {
  return latestSession.value?.summary?.summaryText || '当前会话总结暂不可用，请先完成一次会话。'
})

// 情绪波动标签
const volatilityLabel = computed(() => {
  return latestSession.value?.summary?.volatilityLabel || ''
})

// 情绪分布数据
const emotionDistribution = computed(() => {
  if (!latestSession.value) return {}
  return latestSession.value.summary.emotionCount || {}
})

// 计算情绪百分比
function getEmotionPercentage(count) {
  if (!latestSession.value) return 0
  const total = latestSession.value.summary.totalEvents || 1
  return Math.round((count / total) * 100)
}

// 情绪时间轴数据
const emotionTimeline = computed(() => {
  if (!latestSession.value || !Array.isArray(latestSession.value.events)) {
    return []
  }

  // 按时间排序
  const events = [...latestSession.value.events].sort((a, b) => {
    return new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  })

  return events.map((ev, index) => {
    const emotion = ev.emotion || 'neutral'
    const confidence = typeof ev.confidence === 'number' ? ev.confidence : 0
    const date = new Date(ev.timestamp)
    
    return {
      index: index + 1,
      emotion,
      emotionZh: emotionZhMap[emotion] || emotion,
      confidencePercent: Math.round(confidence * 100),
      timeLabel: date.toLocaleTimeString('zh-CN'),
      timestamp: ev.timestamp
    }
  })
})

// 开始新会话
function startNewSession() {
  sessionStore.isActive = true
  sessionStore.startTime = Date.now()
  sessionStore.events = []
  sessionStore.exerciseCount = 0
  sessionStore.adoptedSuggestionCount = 0
  sessionStore.exerciseSessions = []
  sessionStore.adoptedSuggestionList = []
  console.log('[Session] 新会话已开始')
  router.push('/emotion')
}

// 导出数据
function exportData() {
  if (!latestSession.value) return
  
  const dataStr = JSON.stringify(latestSession.value, null, 2)
  const blob = new Blob([dataStr], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `session_${latestSession.value.id}.json`
  link.click()
  URL.revokeObjectURL(url)
  console.log('[SessionSummary] 数据已导出')
}

onMounted(() => {
  const sessions = loadSessions()
  if (sessions.length > 0) {
    latestSession.value = sessions[sessions.length - 1]
    console.log('[SessionSummary] 加载最近会话:', latestSession.value)
  }
})
</script>

<style scoped>
.session-summary-page {
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 32px;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 8px 0;
  transition: color 0.3s ease;
}

.page-subtitle {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0;
  transition: color 0.3s ease;
}

.summary-card {
  padding: 32px;
  border-radius: 20px;
  background: var(--card-bg, rgba(10, 18, 40, 0.6));
  border: 1px solid var(--border-color, rgba(255, 255, 255, 0.08));
  box-shadow: var(--shadow-lg, 0 20px 40px rgba(0, 0, 0, 0.6));
  backdrop-filter: blur(24px);
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
}

.summary-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-color);
  transition: border-color 0.3s ease;
}

.summary-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  transition: color 0.3s ease;
}

.status-badge {
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
  border: 1px solid rgba(255, 193, 7, 0.3);
}

.status-badge--completed {
  background: rgba(46, 213, 115, 0.15);
  color: #2ecc71;
  border: 1px solid rgba(46, 213, 115, 0.3);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px;
  margin-bottom: 32px;
}

.summary-item {
  padding: 20px;
  border-radius: 12px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.item-label {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 8px;
  transition: color 0.3s ease;
}

.item-value {
  font-size: 32px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
  transition: color 0.3s ease;
}

.item-value.placeholder {
  opacity: 0.3;
}

.item-hint {
  font-size: 11px;
  color: var(--text-tertiary);
  transition: color 0.3s ease;
}

.emotion-chart-section {
  margin-bottom: 32px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 20px 0;
  transition: color 0.3s ease;
}

.emotion-bars {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.emotion-bar-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.emotion-bar-label {
  min-width: 100px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.emotion-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.emotion-count {
  font-size: 11px;
  color: var(--text-tertiary);
  transition: color 0.3s ease;
}

.emotion-bar-track {
  flex: 1;
  height: 24px;
  background: var(--card-bg-alt);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.emotion-bar-fill {
  height: 100%;
  transition: width 0.6s ease, background 0.3s ease;
  border-radius: 12px;
}

.emotion-bar-fill.emotion-neutral {
  background: linear-gradient(90deg, #95a5a6, #7f8c8d);
}

.emotion-bar-fill.emotion-happy {
  background: linear-gradient(90deg, #f39c12, #e67e22);
}

.emotion-bar-fill.emotion-sad {
  background: linear-gradient(90deg, #3498db, #2980b9);
}

.emotion-bar-fill.emotion-angry {
  background: linear-gradient(90deg, #e74c3c, #c0392b);
}

.emotion-bar-fill.emotion-fear {
  background: linear-gradient(90deg, #9b59b6, #8e44ad);
}

.emotion-bar-fill.emotion-surprised {
  background: linear-gradient(90deg, #1abc9c, #16a085);
}

.emotion-bar-percentage {
  min-width: 45px;
  text-align: right;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

/* 情绪时间轴样式 */
.timeline-section {
  margin-bottom: 32px;
}

.timeline-container {
  position: relative;
  padding-left: 32px;
  margin-top: 16px;
}

.timeline-line {
  position: absolute;
  left: 16px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: linear-gradient(
    180deg,
    rgba(79, 172, 254, 0.3),
    rgba(79, 172, 254, 0.1)
  );
}

.timeline-event {
  position: relative;
  margin-bottom: 16px;
  padding: 12px 16px;
  border-radius: 12px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: all 0.2s ease;
}

.timeline-event:hover {
  border-color: var(--border-color-hover);
  transform: translateX(4px);
}

.timeline-dot {
  position: absolute;
  left: -18px;
  top: 18px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  box-shadow: 0 0 8px rgba(79, 172, 254, 0.6);
}

.timeline-dot.emotion-neutral { background: #95a5a6; }
.timeline-dot.emotion-happy { background: #f39c12; }
.timeline-dot.emotion-sad { background: #3498db; }
.timeline-dot.emotion-angry { background: #e74c3c; }
.timeline-dot.emotion-fear { background: #9b59b6; }
.timeline-dot.emotion-surprised { background: #1abc9c; }

.timeline-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.timeline-time {
  font-size: 12px;
  color: var(--text-tertiary);
  font-family: monospace;
  transition: color 0.3s ease;
}

.timeline-emotion {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.timeline-confidence {
  font-size: 12px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

.timeline-more {
  margin-top: 12px;
  padding: 12px;
  text-align: center;
  font-size: 12px;
  color: var(--text-tertiary);
  background: var(--card-bg-alt);
  border-radius: 8px;
  border: 1px dashed var(--border-color);
  transition: all 0.3s ease;
}

.summary-conclusion {
  padding: 24px;
  border-radius: 12px;
  background: rgba(79, 172, 254, 0.08);
  border: 1px solid rgba(79, 172, 254, 0.2);
  margin-bottom: 24px;
}

.conclusion-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.conclusion-text {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
  margin: 0;
  transition: color 0.3s ease;
}

.conclusion-meta {
  font-size: 12px;
  color: var(--text-secondary);
  margin: 8px 0 0 0;
  font-style: italic;
  transition: color 0.3s ease;
}

.summary-actions {
  display: flex;
  gap: 12px;
}

.action-button {
  flex: 1;
  padding: 12px 24px;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.action-button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.action-button:not(:disabled):hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.3);
}

.action-button.primary {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #ffffff;
}

.action-button.secondary {
  background: var(--card-bg-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease, color 0.3s ease;
}

.action-button.secondary:not(:disabled):hover {
  border-color: var(--border-color-hover);
}

@media (max-width: 768px) {
  .summary-card {
    padding: 24px;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }

  .summary-actions {
    flex-direction: column;
  }
}
</style>

<template>
  <div class="session-detail-page">
    <h1 class="page-title">会话详情</h1>

    <!-- 找不到会话时的空状态 -->
    <div v-if="!hasSession" class="empty-state-card">
      <div class="empty-title">未找到会话记录</div>
      <div class="empty-sub">
        可能是本地记录已被清理，或链接中的会话 ID 无效。
      </div>
      <button class="back-button" @click="$router.push('/history')">
        返回历史记录
      </button>
    </div>

    <!-- 正常情况：会话概览 + 各个区域占位 -->
    <div v-else>
      <!-- 1. 会话概览卡片 -->
      <section class="card overview-card">
        <div class="overview-main">
          <div class="label">主情绪</div>
          <div class="value emotion">{{ mainEmotionZh }}</div>
        </div>
        <div class="overview-grid">
          <div class="item">
            <div class="label">会话时长</div>
            <div class="value">{{ durationLabel }}</div>
          </div>
          <div class="item">
            <div class="label">完成练习次数</div>
            <div class="value">{{ exerciseCount }}</div>
          </div>
          <div class="item">
            <div class="label">采纳建议次数</div>
            <div class="value">{{ adoptedSuggestionCount }}</div>
          </div>
          <div class="item">
            <div class="label">开始时间</div>
            <div class="value small">{{ startTimeText }}</div>
          </div>
          <div class="item">
            <div class="label">结束时间</div>
            <div class="value small">{{ endTimeText }}</div>
          </div>
        </div>
      </section>

      <!-- 2. 情绪时间线 -->
      <section class="card">
        <div class="card-title">情绪时间线</div>
        <div class="card-subtitle">
          按时间顺序展示本次会话内的情绪变化情况。
        </div>

        <div v-if="emotionTimeline.length === 0" class="timeline-empty">
          本次会话未记录到情绪事件。
        </div>

        <div v-else class="timeline-wrapper">
          <div class="timeline-line"></div>
          <div class="timeline-list">
            <div
              v-for="item in emotionTimeline"
              :key="item.index"
              class="timeline-item"
            >
              <div class="timeline-dot"></div>
              <div class="timeline-content">
                <div class="timeline-header">
                  <span class="timeline-time">{{ item.timeLabel }}</span>
                  <span class="timeline-emotion">
                    {{ item.emotionZh }}
                    <span class="timeline-confidence">
                      {{ item.confidencePercent }}%
                    </span>
                  </span>
                </div>

                <div class="timeline-meta">
                  <span class="meta-label">原始情绪：</span>
                  <span class="meta-value">{{ item.emotion }}</span>
                  <span class="meta-divider">·</span>
                  <span class="meta-label">手势：</span>
                  <span class="meta-value">
                    {{ item.gesture === 'none' ? '无' : item.gesture }}
                    <template v-if="item.gesture !== 'none'">
                      （{{ item.gestureConfidencePercent }}%）
                    </template>
                  </span>
                </div>

                <!-- 可选：原始 JSON 精简展示 -->
                <details class="timeline-raw">
                  <summary>查看原始数据</summary>
                  <pre>{{ JSON.stringify(item.raw, null, 2) }}</pre>
                </details>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 3. 情绪占比统计 -->
      <section class="card">
        <div class="card-title">情绪占比统计</div>
        <div class="card-subtitle">
          展示本次会话中出现频率最高的前 3 种情绪及其占比。
        </div>

        <div v-if="emotionTopStats.length === 0" class="stats-empty">
          当前会话暂无情绪数据，无法生成占比统计。
        </div>

        <div v-else class="emotion-stats-wrapper">
          <div
            v-for="item in emotionTopStats"
            :key="item.key"
            class="emotion-bar-row"
          >
            <div class="emotion-bar-label">
              <span class="emotion-name">{{ item.zh }}</span>
              <span class="emotion-percent">{{ item.percent }}%</span>
            </div>
            <div class="emotion-bar-track">
              <div
                class="emotion-bar-fill"
                :style="{ width: item.barWidth + '%' }"
              ></div>
            </div>
          </div>
        </div>
      </section>

      <!-- 4. 练习与建议记录 -->
      <section class="card">
        <div class="card-header-row">
          <div>
            <div class="card-title">练习与建议记录</div>
            <div class="card-subtitle">
              回顾本次会话中完成的呼吸练习和采纳过的建议。
            </div>
          </div>
        </div>

        <div class="exercise-suggestion-grid">
          <!-- 左列：呼吸练习记录 -->
          <div class="panel-block">
            <div class="panel-title-row">
              <span class="panel-title">呼吸练习记录</span>
              <span class="panel-count" v-if="exerciseRecords.length > 0">
                共 {{ exerciseRecords.length }} 次
              </span>
            </div>

            <div v-if="exerciseRecords.length === 0" class="panel-empty">
              本次会话未记录到呼吸练习。
            </div>

            <ul v-else class="record-list">
              <li
                v-for="rec in exerciseRecords"
                :key="`ex-${rec.index}`"
                class="record-item"
              >
                <div class="record-main">
                  <div class="record-title">
                    第 {{ rec.index }} 次呼吸练习
                  </div>
                  <div class="record-meta">
                    <span>开始：{{ rec.startLabel }}</span>
                    <span class="divider">·</span>
                    <span>结束：{{ rec.endLabel }}</span>
                    <span class="divider">·</span>
                    <span>时长：{{ rec.durationLabel }}</span>
                  </div>
                </div>
              </li>
            </ul>
          </div>

          <!-- 右列：建议采纳记录 -->
          <div class="panel-block">
            <div class="panel-title-row">
              <span class="panel-title">建议采纳记录</span>
              <span class="panel-count" v-if="suggestionRecords.length > 0">
                共 {{ suggestionRecords.length }} 条
              </span>
            </div>

            <div v-if="suggestionRecords.length === 0" class="panel-empty">
              本次会话暂未采纳任何建议。
            </div>

            <ul v-else class="record-list">
              <li
                v-for="rec in suggestionRecords"
                :key="`sg-${rec.index}-${rec.id}`"
                class="record-item"
              >
                <div class="record-main">
                  <div class="record-title">
                    第 {{ rec.index }} 条建议 · {{ rec.title }}
                  </div>
                  <div class="record-meta">
                    <span>时间：{{ rec.timeLabel }}</span>
                    <span class="divider">·</span>
                    <span class="id-tag">ID：{{ rec.id }}</span>
                  </div>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <!-- 操作按钮 -->
      <div class="actions">
        <button class="back-button" @click="$router.push('/history')">
          返回历史记录
        </button>
        <button class="export-button" @click="exportSessionData">
          导出会话数据
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { loadSessions } from '../utils/sessionStorage'

const route = useRoute()
const sessionId = computed(() => route.params.id)

const allSessions = loadSessions() || []

const currentSession = computed(() =>
  allSessions.find(s => String(s.id) === String(sessionId.value)) || null
)

const hasSession = computed(() => !!currentSession.value)

// 情绪中文映射
const emotionTextMap = {
  neutral: '平静',
  happy: '愉悦',
  sad: '低落',
  angry: '烦躁/愤怒',
  fear: '焦虑',
  surprised: '惊讶'
}

function getEmotionZh(e) {
  if (!e) return '未知'
  return emotionTextMap[e] || e
}

function emotionToZh(code) {
  return emotionTextMap[code] || '未知'
}

// 时间格式化（HH:MM:SS）
function formatTimeHHMMSS(timestamp) {
  if (!timestamp) return '--:--:--'
  const d = new Date(timestamp)
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  const ss = String(d.getSeconds()).padStart(2, '0')
  return `${hh}:${mm}:${ss}`
}

// 时长格式化（秒 → "X 分 Y 秒 / 约 X 分钟"）
function formatDurationSec(sec) {
  if (!sec || sec <= 0) return '不到 1 分钟'
  if (sec < 60) return `${Math.round(sec)} 秒`
  const minutes = Math.round(sec / 60)
  return `约 ${minutes} 分钟`
}

// 派生字段
const mainEmotionZh = computed(() => {
  if (!currentSession.value) return '—'
  const code = currentSession.value.summary?.mainEmotion || 'neutral'
  return emotionToZh(code)
})

const durationLabel = computed(() =>
  currentSession.value?.summary?.durationLabel || '—'
)

const exerciseCount = computed(() =>
  currentSession.value?.exerciseCount ?? 0
)

const adoptedSuggestionCount = computed(() =>
  currentSession.value?.adoptedSuggestionCount ?? 0
)

const startTimeText = computed(() => {
  const t = currentSession.value?.startTime
  if (!t) return '—'
  return new Date(t).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
})

const endTimeText = computed(() => {
  const t = currentSession.value?.endTime
  if (!t) return '—'
  return new Date(t).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
})

// 情绪时间线数据
const emotionTimeline = computed(() => {
  if (!currentSession.value || !Array.isArray(currentSession.value.events)) {
    return []
  }

  // 按时间排序（从早到晚）
  const events = [...currentSession.value.events].sort((a, b) => {
    return new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  })

  return events.map((ev, index) => {
    const emotion = ev.emotion || 'neutral'
    const confidence = typeof ev.confidence === 'number' ? ev.confidence : 0
    const gesture = ev.gesture || 'none'
    const gestureConfidence =
      typeof ev.gesture_confidence === 'number' ? ev.gesture_confidence : 0

    return {
      index: index + 1,
      raw: ev,
      timeLabel: formatTimeHHMMSS(ev.timestamp),
      emotion,
      emotionZh: getEmotionZh(emotion),
      confidencePercent: Math.round(confidence * 100),
      gesture,
      gestureZh: gesture === 'none' ? '无' : gesture,
      gestureConfidencePercent: Math.round(gestureConfidence * 100)
    }
  })
})

// 情绪占比统计（前 3 名）
const emotionTopStats = computed(() => {
  if (!currentSession.value) {
    return []
  }

  // 1. 获取原始计数
  let emotionCount = {}
  
  // 优先使用 summary.emotionCount
  if (currentSession.value.summary?.emotionCount && 
      typeof currentSession.value.summary.emotionCount === 'object') {
    emotionCount = { ...currentSession.value.summary.emotionCount }
  } else if (Array.isArray(currentSession.value.events)) {
    // 否则从 events 遍历统计
    currentSession.value.events.forEach(ev => {
      const emotion = ev.emotion || 'neutral'
      emotionCount[emotion] = (emotionCount[emotion] || 0) + 1
    })
  }

  // 2. 计算总数
  const total = Object.values(emotionCount).reduce((sum, count) => sum + count, 0)
  
  if (total === 0) {
    return []
  }

  // 3. 转成数组并排序
  const stats = Object.entries(emotionCount)
    .map(([key, count]) => {
      const percent = Math.round((count / total) * 100)
      return {
        key,
        zh: getEmotionZh(key),
        count,
        percent,
        barWidth: Math.max(percent, 8) // 最小宽度 8%
      }
    })
    .sort((a, b) => b.count - a.count) // 按 count 降序
    .slice(0, 3) // 只取前 3 个

  return stats
})

// 呼吸练习记录
const exerciseRecords = computed(() => {
  const s = currentSession.value
  if (!s || !Array.isArray(s.exerciseSessions) || s.exerciseSessions.length === 0) {
    return []
  }
  return s.exerciseSessions.map((item, index) => {
    const start = item.start || item.startTime || item.start_ts
    const end = item.end || item.endTime || item.end_ts
    const startDate = start ? new Date(start) : null
    const endDate = end ? new Date(end) : null
    const durationSec = (startDate && endDate) ? Math.max(0, (endDate.getTime() - startDate.getTime()) / 1000) : 0

    return {
      index: index + 1,
      startLabel: startDate ? startDate.toLocaleTimeString() : '未知开始时间',
      endLabel: endDate ? endDate.toLocaleTimeString() : '未知结束时间',
      durationLabel: formatDurationSec(durationSec),
    }
  })
})

// 建议采纳记录
const suggestionRecords = computed(() => {
  const s = currentSession.value
  if (!s || !Array.isArray(s.adoptedSuggestionList) || s.adoptedSuggestionList.length === 0) {
    return []
  }

  return s.adoptedSuggestionList
    .slice() // 避免修改原数组
    .sort((a, b) => (a.timestamp || 0) - (b.timestamp || 0))
    .map((item, index) => {
      const ts = item.timestamp ? new Date(item.timestamp) : null
      const timeLabel = ts ? ts.toLocaleTimeString() : '未知时间'
      const id = item.suggestionId || item.id || 'UNKNOWN'

      // 简单的建议 ID → 中文名称映射
      const suggestionNameMap = {
        STABLE_NEUTRAL_CONTINUE: '状态平稳，继续当前节奏',
        MILD_SAD_TAKE_A_BREAK: '轻度低落，稍作休息',
        DEEP_SAD_BREATH_EXERCISE: '明显低落，建议呼吸练习',
        ANGRY_TENSE_COOL_DOWN: '紧张易怒，放松一下',
        POSITIVE_KEEP_GOING: '积极愉悦，保持状态',
      }

      const title = suggestionNameMap[id] || '系统建议'

      return {
        index: index + 1,
        timeLabel,
        id,
        title,
      }
    })
})

// 导出会话数据
function exportSessionData() {
  if (!currentSession.value) return
  
  const dataStr = JSON.stringify(currentSession.value, null, 2)
  const blob = new Blob([dataStr], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `session_${currentSession.value.id}_${new Date(currentSession.value.startTime).toISOString().split('T')[0]}.json`
  link.click()
  URL.revokeObjectURL(url)
  console.log('[SessionDetail] 会话数据已导出')
}
</script>

<style scoped>
.session-detail-page {
  width: 100%;
  max-width: 1000px;
  margin: 0 auto;
  padding: 32px 40px;
  color: #fff;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: #ffffff;
  margin: 0 0 24px 0;
}

.card {
  background: radial-gradient(
      circle at top left,
      rgba(88, 131, 255, 0.12),
      transparent 55%
    ),
    rgba(10, 18, 40, 0.95);
  border-radius: 20px;
  padding: 24px 28px;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.6);
  margin-bottom: 20px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(24px);
}

/* 空状态卡片 */
.empty-state-card {
  background: radial-gradient(
      circle at top left,
      rgba(88, 131, 255, 0.12),
      transparent 55%
    ),
    rgba(10, 18, 40, 0.95);
  border-radius: 20px;
  padding: 48px 40px;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(24px);
  text-align: center;
}

.empty-title {
  font-size: 20px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.9);
  margin-bottom: 8px;
}

.empty-sub {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.6);
  margin-bottom: 32px;
  line-height: 1.6;
}

/* 会话概览卡片 */
.overview-card {
  padding: 28px 32px;
}

.overview-main {
  margin-bottom: 24px;
  padding-bottom: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.overview-main .label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 8px;
}

.overview-main .emotion {
  font-size: 32px;
  font-weight: 600;
  color: #ffffff;
  margin-top: 4px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.overview-grid .item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.overview-grid .label {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.overview-grid .value {
  font-size: 16px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.95);
}

.overview-grid .value.small {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.85);
}

/* 占位卡片 */
.placeholder-card {
  padding: 24px 28px;
}

.card-title {
  font-size: 18px;
  font-weight: 600;
  color: #ffffff;
  margin-bottom: 8px;
}

.card-subtitle {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
  line-height: 1.6;
  margin-bottom: 16px;
}

.card-placeholder-text {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
  line-height: 1.6;
}

/* 情绪时间线样式 */
.timeline-wrapper {
  position: relative;
  margin-top: 16px;
  padding-left: 32px;
}

.timeline-line {
  position: absolute;
  left: 16px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: linear-gradient(
    180deg,
    rgba(255, 255, 255, 0.18),
    rgba(255, 255, 255, 0.04)
  );
}

.timeline-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.timeline-item {
  position: relative;
  padding: 12px 16px;
  border-radius: 16px;
  background: rgba(15, 23, 42, 0.6);
  box-shadow: 0 18px 45px rgba(15, 23, 42, 0.6);
  border: 1px solid rgba(148, 163, 184, 0.2);
  backdrop-filter: blur(18px);
}

.timeline-item:hover {
  border-color: rgba(56, 189, 248, 0.8);
  box-shadow: 0 22px 55px rgba(15, 23, 42, 0.9);
  transform: translateY(-1px);
  transition: all 0.18s ease-out;
}

.timeline-dot {
  position: absolute;
  left: -18px;
  top: 18px;
  width: 12px;
  height: 12px;
  border-radius: 999px;
  background: radial-gradient(circle, #22c1c3 0%, #0ea5e9 55%, #22c1c3 100%);
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.9);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.timeline-time {
  font-family: SFMono-Regular, ui-monospace, Menlo, Monaco, Consolas,
    'Liberation Mono', 'Courier New', monospace;
  font-size: 12px;
  color: rgba(148, 163, 184, 0.9);
}

.timeline-emotion {
  font-size: 14px;
  font-weight: 600;
  color: #e5f2ff;
}

.timeline-confidence {
  margin-left: 8px;
  font-size: 12px;
  font-weight: 400;
  color: rgba(148, 163, 184, 0.9);
}

.timeline-meta {
  font-size: 12px;
  color: rgba(148, 163, 184, 0.85);
  margin-bottom: 6px;
}

.meta-label {
  color: rgba(148, 163, 184, 0.9);
}

.meta-value {
  color: rgba(226, 232, 240, 0.95);
}

.meta-divider {
  margin: 0 6px;
  color: rgba(107, 114, 128, 0.9);
}

.timeline-raw {
  margin-top: 4px;
  font-size: 12px;
  color: rgba(148, 163, 184, 0.9);
}

.timeline-raw summary {
  cursor: pointer;
  outline: none;
}

.timeline-raw pre {
  margin-top: 4px;
  padding: 8px;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.9);
  max-height: 180px;
  overflow: auto;
  font-size: 11px;
  line-height: 1.4;
}

.timeline-empty {
  margin-top: 16px;
  font-size: 13px;
  color: rgba(148, 163, 184, 0.9);
}

/* 情绪占比统计样式 */
.emotion-stats-wrapper {
  margin-top: 16px;
}

.emotion-bar-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}

.emotion-bar-row:last-child {
  margin-bottom: 0;
}

.emotion-bar-label {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.82);
}

.emotion-name {
  font-weight: 500;
}

.emotion-percent {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
}

.emotion-bar-track {
  width: 100%;
  height: 10px;
  border-radius: 999px;
  background: radial-gradient(
    circle at 0 0,
    rgba(255, 255, 255, 0.18),
    transparent 60%
  );
  overflow: hidden;
  position: relative;
}

.emotion-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #42a5ff, #4bd3ff);
  box-shadow: 0 0 10px rgba(75, 211, 255, 0.55);
  transition: width 0.4s ease;
}

.stats-empty {
  margin-top: 16px;
  font-size: 13px;
  color: rgba(148, 163, 184, 0.9);
}

/* 练习与建议记录样式 */
.card-header-row {
  margin-bottom: 16px;
}

.exercise-suggestion-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  margin-top: 16px;
}

@media (max-width: 900px) {
  .exercise-suggestion-grid {
    grid-template-columns: 1fr;
  }
}

.panel-block {
  background: rgba(9, 18, 40, 0.82);
  border-radius: 16px;
  padding: 18px 20px;
  border: 1px solid rgba(255, 255, 255, 0.06);
  box-shadow: 0 18px 45px rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(18px);
}

.panel-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: #ffffff;
}

.panel-count {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
}

.panel-empty {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.5);
  padding: 10px 0;
}

.record-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.record-item {
  padding: 10px 12px;
  border-radius: 12px;
  background: radial-gradient(
      circle at top left,
      rgba(66, 165, 255, 0.16),
      transparent 55%
    ),
    rgba(8, 18, 36, 0.95);
  border: 1px solid rgba(66, 165, 255, 0.25);
  transition: transform 0.16s ease, box-shadow 0.16s ease,
    border-color 0.16s ease;
}

.record-item:hover {
  transform: translateY(-1px);
  box-shadow: 0 14px 35px rgba(0, 0, 0, 0.7);
  border-color: rgba(75, 211, 255, 0.6);
}

.record-title {
  font-size: 14px;
  font-weight: 500;
  color: #ffffff;
  margin-bottom: 4px;
}

.record-meta {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.7);
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.record-meta .divider {
  opacity: 0.6;
}

.id-tag {
  font-family: SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono',
    'Courier New', monospace;
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.16);
}

/* 操作按钮 */
.actions {
  margin-top: 24px;
  display: flex;
  gap: 12px;
  justify-content: center;
}

.back-button {
  padding: 12px 32px;
  border: none;
  border-radius: 12px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.3);
}

.back-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(79, 172, 254, 0.4);
}

.export-button {
  padding: 12px 32px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.05);
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.export-button:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.3);
  transform: translateY(-2px);
}

/* 响应式 */
@media (max-width: 768px) {
  .session-detail-page {
    padding: 24px 20px;
  }

  .overview-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
  }

  .overview-main .emotion {
    font-size: 28px;
  }

  .timeline-wrapper {
    padding-left: 24px;
  }

  .timeline-dot {
    left: -14px;
  }
}
</style>

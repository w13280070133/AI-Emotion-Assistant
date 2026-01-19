<template>
  <div class="timeline-page">
    <div class="timeline-inner">
      <section class="timeline-card">
        <header class="card-header">
          <div class="title-block">
            <h1 class="title-text">情绪助手 · 本次会话时间轴</h1>
            <p class="subtitle-text">
              记录从连接开始到现在的情绪变化序列与统计摘要
            </p>
          </div>
          <div v-if="!isConnected && reconnectHint" class="connection-hint">
            {{ reconnectHint }}
          </div>
        </header>

        <main class="card-main">
          <div class="timeline-layout">
            <!-- 左侧：时间轴列表 -->
            <div class="timeline-left">
              <h3 class="section-title">本次会话情绪时间轴</h3>
              
              <div v-if="events.length === 0" class="empty-hint">
                当前会话尚未收到任何情绪数据，请先在实时情绪面板保持连接。
              </div>

              <div v-else class="timeline-list">
                <div
                  v-for="event in events"
                  :key="event.id"
                  class="timeline-item"
                >
                  <div class="item-header">
                    <span class="item-time">{{ formatTime(event.timestamp) }}</span>
                    <span class="item-emotion">{{ getEmotionZh(event.emotion) }}</span>
                  </div>
                  <div class="item-confidence">
                    置信度 {{ Math.round(event.confidence * 100) }}%
                  </div>
                  <div class="item-gesture">
                    手势：
                    <span v-if="event.gesture && event.gesture !== 'none'">
                      {{ getGestureZh(event.gesture) }}
                      <span v-if="event.gestureConfidence">
                        （{{ Math.round(event.gestureConfidence * 100) }}%）
                      </span>
                    </span>
                    <span v-else>无</span>
                  </div>
                  <div class="item-raw">
                    {{ truncateRaw(event.raw) }}
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：会话摘要 -->
            <div class="timeline-right">
              <div class="summary-card">
                <h3 class="section-title">会话摘要</h3>
                
                <div class="summary-item">
                  <div class="summary-label">总消息数</div>
                  <div class="summary-value">{{ events.length }} 条</div>
                </div>

                <div class="summary-item">
                  <div class="summary-label">会话主情绪</div>
                  <div class="summary-value summary-main-emotion">
                    {{ mainEmotion }}
                  </div>
                </div>

                <div v-if="events.length > 0" class="summary-item">
                  <div class="summary-label">情绪占比</div>
                  <div class="emotion-stats">
                    <div
                      v-for="stat in topEmotionStats"
                      :key="stat.emotion"
                      class="stat-row"
                    >
                      <span class="stat-emotion">{{ stat.zh }}</span>
                      <span class="stat-percent">{{ stat.percent }}%</span>
                      <span class="stat-count">({{ stat.count }} 条)</span>
                    </div>
                  </div>
                </div>

                <!-- 情绪占比条形图 -->
                <div v-if="events.length > 0" class="summary-chart">
                  <div class="summary-chart-title">情绪占比可视化</div>
                  <div
                    v-for="stat in topEmotionStats"
                    :key="stat.emotion"
                    class="summary-chart-row"
                  >
                    <div class="summary-chart-label">
                      {{ stat.zh }}
                    </div>
                    <div class="summary-chart-bar-track">
                      <div
                        class="summary-chart-bar-fill"
                        :style="{ width: Math.max(stat.percent, 4) + '%' }"
                      ></div>
                    </div>
                    <div class="summary-chart-percent">
                      {{ Math.round(stat.percent) }}%
                    </div>
                  </div>
                </div>

                <!-- 情绪变化时间条 -->
                <div class="trend-section" v-if="events.length > 0">
                  <div class="trend-title">情绪变化时间条</div>
                  
                  <div class="trend-bar">
                    <div
                      v-for="(seg, index) in emotionTimelineSegments"
                      :key="index + '-' + seg.emotion"
                      class="trend-bar-segment"
                      :class="'trend-emotion-' + seg.emotion"
                      :style="{ width: Math.max(seg.percent, 4) + '%' }"
                      :title="seg.zh + ' · ' + seg.count + ' 条'"
                    ></div>
                  </div>
                  
                  <div class="trend-legend">
                    <div
                      v-for="stat in emotionStats"
                      :key="'legend-' + stat.emotion"
                      class="trend-legend-item"
                    >
                      <span
                        class="trend-legend-dot"
                        :class="'trend-emotion-' + stat.emotion"
                      ></span>
                      <span class="trend-legend-text">
                        {{ stat.zh }}（{{ Math.round(stat.percent) }}%）
                      </span>
                    </div>
                  </div>
                </div>

                <!-- 会话建议（实验） -->
                <div class="advice-section">
                  <div class="advice-header">
                    <div class="advice-title">
                      会话建议 <span class="advice-badge">实验功能</span>
                    </div>
                    <div
                      class="advice-level-pill"
                      :class="{
                        'advice-good': sessionAdvice.level === 'good',
                        'advice-warn': sessionAdvice.level === 'warn',
                        'advice-info': sessionAdvice.level === 'info'
                      }"
                    >
                      {{ sessionAdvice.title }}
                    </div>
                  </div>
                  <div class="advice-main-text">
                    {{ sessionAdvice.main }}
                  </div>
                  <div class="advice-sub-text">
                    {{ sessionAdvice.sub }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'

const ws = ref(null)
const isConnected = ref(false)
const reconnectHint = ref('')
const events = ref([])

// 情绪中英文映射
const emotionTextMap = {
  neutral: '中性',
  happy: '愉快',
  sad: '低落',
  angry: '愤怒',
  fear: '焦虑',
  surprised: '惊讶'
}

const getEmotionZh = (emotion) => {
  return emotionTextMap[emotion] || emotion || '未知'
}

// P4-3: 手势中文映射
const gestureTextMap = {
  thumbs_up: '点赞',
  thumbs_down: '倒赞',
  none: '无'
}

const getGestureZh = (gesture) => {
  return gestureTextMap[gesture] || gesture || '无'
}

// 格式化时间戳，提取 HH:MM:SS
const formatTime = (timestamp) => {
  if (!timestamp) return '--:--:--'
  
  if (typeof timestamp === 'string' && timestamp.includes('T')) {
    const timePart = timestamp.split('T')[1]
    return timePart ? timePart.substring(0, 8) : '--:--:--'
  }
  
  return String(timestamp).substring(0, 8)
}

// 截断原始 JSON 字符串
const truncateRaw = (raw) => {
  if (!raw) return ''
  const str = String(raw)
  return str.length > 80 ? str.substring(0, 80) + '...' : str
}

// 统一的情绪统计数据结构
const emotionStats = computed(() => {
  if (events.value.length === 0) return []
  
  const emotionCounts = {}
  events.value.forEach(event => {
    const emotion = event.emotion || 'unknown'
    emotionCounts[emotion] = (emotionCounts[emotion] || 0) + 1
  })
  
  const total = events.value.length
  const stats = Object.entries(emotionCounts).map(([emotion, count]) => ({
    emotion,
    zh: getEmotionZh(emotion),
    count,
    percent: Math.round((count / total) * 100 * 10) / 10  // 保留 1 位小数
  }))
  
  stats.sort((a, b) => b.count - a.count)
  
  return stats
})

// 计算会话主情绪
const mainEmotion = computed(() => {
  if (emotionStats.value.length === 0) return '—'
  return emotionStats.value[0].zh
})

// 前 3 个情绪统计（用于文字列表和条形图）
const topEmotionStats = computed(() => {
  return emotionStats.value.slice(0, 3)
})

// 会话建议（基于规则引擎）
const sessionAdvice = computed(() => {
  const total = events.value.length
  if (!total) {
    return {
      level: 'info',
      title: '数据不足，暂不生成建议',
      main: '当前会话还没有收到情绪数据，等右侧事件多一点后，我会尝试给出简单的文字总结。',
      sub: '保持摄像头与服务运行，稍后再来看这里。'
    }
  }

  const stats = emotionStats.value
  if (!stats.length) {
    return {
      level: 'info',
      title: '暂时无法分析情绪分布',
      main: '虽然收到了消息，但暂时没有识别出有效的情绪标签。',
      sub: '可以稍等一会儿，或者检查 Python 视觉服务的输出是否正常。'
    }
  }

  const mainEmotion = stats[0]          // 出现次数最多的情绪
  const diversity = stats.length        // 出现过的情绪种类数
  const dominant = mainEmotion.percent  // 主情绪占比（0~100）

  let title = ''
  let main = ''
  let sub = ''
  let level = 'info' // info / good / warn

  const e = mainEmotion.emotion

  // 1) 根据主情绪 & 占比给出整体基调
  if (e === 'happy') {
    if (dominant >= 70) {
      level = 'good'
      title = '整体情绪偏积极'
      main = '本次会话大部分时间处于愉快/放松状态，可以考虑安排一些难度稍高、需要集中注意力的任务。'
      sub = `当前"${mainEmotion.zh}"占比约 ${Math.round(dominant)}%，情绪波动不大。`
    } else {
      level = 'good'
      title = '情绪整体较正向'
      main = '积极情绪占比较高，偶尔有其它情绪穿插，整体仍然比较稳定。'
      sub = '如果接下来需要处理重要任务，可以在这种状态下完成。'
    }
  } else if (e === 'neutral') {
    if (dominant >= 80 && diversity === 1) {
      level = 'info'
      title = '情绪非常平稳'
      main = '本次会话的情绪几乎一直保持在中性区间，说明当前状态比较均衡、不过度兴奋也不过度低落。'
      sub = '这是适合进行长时间专注或日常事务处理的状态。'
    } else if (dominant >= 60) {
      level = 'info'
      title = '整体平稳，偶有波动'
      main = '中性情绪占据主导，期间夹杂少量其它情绪，属于正常波动范围。'
      sub = '如果在意这些波动，可以在需要前专注前先做一次深呼吸或短暂走动。'
    } else {
      level = 'info'
      title = '情绪略有起伏'
      main = '不同情绪之间来回切换较多，但总体仍以中性为主。'
      sub = '可以留意哪些情境会触发明显波动，为后续优化学习/工作方式做准备。'
    }
  } else if (e === 'sad' || e === 'angry' || e === 'fear') {
    if (dominant >= 40) {
      level = 'warn'
      title = '负面情绪占比较高'
      main = `本次会话中"${mainEmotion.zh}"出现得比较频繁，可能意味着当前状态略有压力或不适。`
      sub = '建议先暂停当前任务，做 3~5 次缓慢深呼吸，或短暂离开座位活动一下，再继续后续的内容。'
    } else {
      level = 'warn'
      title = '检测到若干负面波动'
      main = `虽然总体不算严重，但可以注意这些"${mainEmotion.zh}"出现的时间点，与具体内容是否有关。`
      sub = '如果后续准备长期使用，可在 Java 侧增加规则引擎，把这些信息持久化做更精细的分析。'
    }
  } else {
    level = 'info'
    title = '情绪分布较为分散'
    main = '多种情绪轮流出现，目前尚未形成特别明显的主导情绪。'
    sub = '这通常出现在内容变化较快或场景切换较多的对话中，属于正常现象。'
  }

  return { level, title, main, sub }
})

// 情绪时间段数据（合并连续相同情绪）
const emotionTimelineSegments = computed(() => {
  const list = events.value
  if (!list.length) return []
  
  // 1. 按 id 排序（从早到晚）
  const sorted = [...list].sort((a, b) => a.id - b.id)
  
  // 2. 合并相同情绪的连续段
  const segments = []
  let current = {
    emotion: sorted[0].emotion,
    count: 1
  }
  
  for (let i = 1; i < sorted.length; i++) {
    const item = sorted[i]
    if (item.emotion === current.emotion) {
      current.count += 1
    } else {
      segments.push(current)
      current = { emotion: item.emotion, count: 1 }
    }
  }
  segments.push(current)
  
  const total = sorted.length || 1
  
  // 3. 转成带中文和百分比的结构
  return segments.map(seg => {
    const percent = (seg.count / total) * 100
    return {
      emotion: seg.emotion,
      zh: getEmotionZh(seg.emotion),
      count: seg.count,
      percent
    }
  })
})

// 连接 WebSocket
function connectWebSocket() {
  if (ws.value) {
    try {
      ws.value.close()
    } catch (e) {
      console.warn('关闭旧 WebSocket 时出错', e)
    }
    ws.value = null
  }

  const socket = new WebSocket('ws://127.0.0.1:9200/ws/emotion')
  ws.value = socket

  socket.onopen = () => {
    isConnected.value = true
    reconnectHint.value = ''
    console.log('[SessionTimeline] WebSocket 已连接')
  }

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data || '{}')
      
      // P4-1: 解析手势字段（暂不展示）
      const gesture = data.gesture ?? 'none'
      const gestureConfidence = data.gesture_confidence ?? 0
      
      const newEvent = {
        id: events.value.length + 1,
        emotion: data.emotion || 'neutral',
        confidence: data.confidence || 0,
        timestamp: data.timestamp || '',
        gesture,  // P4-1: 存储手势字段
        gestureConfidence,  // P4-1: 存储手势置信度
        raw: JSON.stringify(data)
      }
      
      events.value.push(newEvent)
      
      // 限制最大 200 条
      if (events.value.length > 200) {
        events.value.shift()
        // 重新编号
        events.value.forEach((evt, index) => {
          evt.id = index + 1
        })
      }
    } catch (err) {
      console.error('[SessionTimeline] 解析消息失败', err)
    }
  }

  socket.onerror = () => {
    isConnected.value = false
    reconnectHint.value = '连接已中断，如需继续记录时间轴，请返回实时情绪面板确认服务状态。'
  }

  socket.onclose = () => {
    isConnected.value = false
    reconnectHint.value = '连接已中断，如需继续记录时间轴，请返回实时情绪面板确认服务状态。'
  }
}

onMounted(() => {
  connectWebSocket()
})

onBeforeUnmount(() => {
  if (ws.value) {
    try {
      ws.value.close()
    } catch (e) {
      console.warn('[SessionTimeline] 卸载时关闭 WebSocket 失败', e)
    }
  }
})
</script>

<style scoped>
.timeline-page {
  width: 100%;
  min-height: 100vh;
  padding: 32px 40px;
  box-sizing: border-box;
}

.timeline-inner {
  max-width: 1200px;
  margin: 0 auto;
}

.timeline-card {
  border-radius: 24px;
  padding: 24px 28px;
  box-sizing: border-box;
  background: radial-gradient(
      circle at top left,
      rgba(88, 131, 255, 0.18),
      transparent 55%
    ),
    radial-gradient(
      circle at bottom right,
      rgba(64, 214, 255, 0.16),
      transparent 50%
    ),
    rgba(10, 18, 40, 0.96);
  box-shadow: 0 20px 45px rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(26px);
}

.card-header {
  margin-bottom: 20px;
}

.title-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.title-text {
  font-size: 20px;
  font-weight: 600;
  color: #ffffff;
  margin: 0;
}

.subtitle-text {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.62);
  margin: 0;
}

.connection-hint {
  margin-top: 12px;
  padding: 8px 12px;
  border-radius: 8px;
  background: rgba(231, 76, 60, 0.15);
  border: 1px solid rgba(231, 76, 60, 0.3);
  font-size: 12px;
  color: rgba(255, 255, 255, 0.85);
}

.card-main {
  padding: 0;
}

.timeline-layout {
  display: flex;
  gap: 24px;
}

.timeline-left {
  flex: 2;
}

.timeline-right {
  flex: 1;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.9);
  margin: 0 0 16px;
}

/* 左侧时间轴列表 */

.empty-hint {
  padding: 40px 20px;
  text-align: center;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
}

.timeline-list {
  max-height: 360px;
  overflow-y: auto;
  padding-right: 8px;
}

.timeline-item {
  padding: 12px 0;
  border-bottom: 1px dashed rgba(255, 255, 255, 0.08);
}

.timeline-item:last-child {
  border-bottom: none;
}

.item-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 4px;
}

.item-time {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  font-family: 'Courier New', monospace;
}

.item-emotion {
  font-size: 14px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.9);
}

.item-confidence {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
  margin-bottom: 4px;
}

/* P4-3: 手势显示样式 */
.item-gesture {
  margin-top: 2px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.72);
  margin-bottom: 4px;
}

.item-gesture span {
  margin-left: 4px;
}

.item-raw {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
  font-family: 'Courier New', monospace;
  line-height: 1.4;
  word-break: break-all;
}

/* 右侧会话摘要 */

.summary-card {
  padding: 16px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.summary-item {
  margin-bottom: 16px;
}

.summary-item:last-child {
  margin-bottom: 0;
}

.summary-label {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 4px;
}

.summary-value {
  font-size: 16px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.95);
}

.summary-main-emotion {
  font-size: 18px;
  color: #58f29b;
}

.emotion-stats {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.stat-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.stat-emotion {
  color: rgba(255, 255, 255, 0.85);
  min-width: 50px;
}

.stat-percent {
  color: rgba(255, 255, 255, 0.7);
  font-weight: 500;
}

.stat-count {
  color: rgba(255, 255, 255, 0.5);
  font-size: 11px;
}

/* 情绪占比条形图 */

.summary-chart {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.summary-chart-title {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 8px;
}

.summary-chart-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.summary-chart-row:last-child {
  margin-bottom: 0;
}

.summary-chart-label {
  width: 40px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
  flex-shrink: 0;
}

.summary-chart-bar-track {
  flex: 1;
  height: 6px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  overflow: hidden;
}

.summary-chart-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #4facfe, #00f2fe);
  box-shadow: 0 0 8px rgba(0, 242, 254, 0.45);
  transition: width 0.25s ease-out;
}

.summary-chart-percent {
  width: 40px;
  text-align: right;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.75);
  flex-shrink: 0;
}

/* 情绪变化时间条 */

.trend-section {
  margin-top: 14px;
  padding-top: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.trend-title {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 8px;
}

.trend-bar {
  height: 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.04);
  display: flex;
  overflow: hidden;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.3) inset;
  margin-bottom: 8px;
}

.trend-bar-segment {
  height: 100%;
  transition: width 0.25s ease-out;
}

.trend-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
}

.trend-legend-item {
  display: flex;
  align-items: center;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.75);
}

.trend-legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 6px;
  background: rgba(255, 255, 255, 0.2);
  box-shadow: 0 0 4px rgba(0, 0, 0, 0.5);
}

/* 情绪颜色类（用于时间条和图例） */

.trend-emotion-neutral {
  background: linear-gradient(90deg, #4facfe, #00f2fe);
}

.trend-emotion-happy {
  background: linear-gradient(90deg, #43e97b, #38f9d7);
}

.trend-emotion-sad {
  background: linear-gradient(90deg, #a18cd1, #fbc2eb);
}

.trend-emotion-angry {
  background: linear-gradient(90deg, #f5576c, #f093fb);
}

.trend-emotion-fear {
  background: linear-gradient(90deg, #fa709a, #fee140);
}

.trend-emotion-surprised {
  background: linear-gradient(90deg, #f6d365, #fda085);
}

/* 会话建议区域 */

.advice-section {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.advice-header {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 6px;
}

.advice-title {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.72);
  display: flex;
  align-items: center;
  gap: 6px;
}

.advice-badge {
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 10px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  border: 1px solid rgba(255, 255, 255, 0.18);
  color: rgba(255, 255, 255, 0.7);
}

.advice-level-pill {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  line-height: 1.3;
  backdrop-filter: blur(12px);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.84);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.07);
  white-space: nowrap;
  text-overflow: ellipsis;
  overflow: hidden;
}

.advice-good {
  background: linear-gradient(120deg, rgba(67, 233, 123, 0.18), rgba(56, 249, 215, 0.18));
  box-shadow: 0 0 12px rgba(56, 249, 215, 0.35);
}

.advice-warn {
  background: linear-gradient(120deg, rgba(245, 87, 108, 0.18), rgba(240, 147, 251, 0.18));
  box-shadow: 0 0 12px rgba(245, 87, 108, 0.35);
}

.advice-info {
  /* 默认样式已足够，保持轻量即可 */
}

.advice-main-text {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.9);
  line-height: 1.6;
  margin-bottom: 4px;
}

.advice-sub-text {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.7);
  line-height: 1.5;
}

/* 响应式 */

@media (max-width: 960px) {
  .timeline-page {
    padding: 24px 16px;
  }

  .timeline-layout {
    flex-direction: column;
  }

  .timeline-list {
    max-height: 300px;
  }
}
</style>

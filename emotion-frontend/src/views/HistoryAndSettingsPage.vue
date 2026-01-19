<template>
  <div class="history-settings-page">
    <div class="page-header">
      <h1 class="page-title">历史记录与设置</h1>
      <p class="page-subtitle">
        查看以往会话的情绪概况、练习完成情况与建议采纳次数。
      </p>
    </div>

    <!-- 历史记录列表 -->
    <div class="history-card">
      <div class="history-header">
        <div>
          <h2 class="section-title">历史记录</h2>
          <p class="section-subtitle">查看以往会话的情绪概况、练习完成情况与建议采纳次数。</p>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="sessions.length === 0" class="history-empty">
        <p class="empty-title">暂时还没有历史会话</p>
        <p class="empty-tip">从「实时情绪」开始一次新的会话，结束后就会出现在这里。</p>
      </div>

      <!-- 列表 -->
      <div v-else class="history-list">
        <div
          v-for="session in sessions"
          :key="session.id"
          class="session-item"
          :class="{ 'expanded': expandedSession === session.id }"
        >
          <div class="session-header" @click="toggleSession(session.id)">
            <div class="session-main">
              <div class="session-emotion">
                <div class="emotion-label">{{ getEmotionZh(session.summary.mainEmotion) }}</div>
                <div class="emotion-tag">主情绪</div>
              </div>
              <div class="session-meta">
                <div class="meta-row">
                  <span class="meta-label">会话时长</span>
                  <span class="meta-value">{{ session.summary.durationLabel || formatDuration(session.durationSec) }}</span>
                </div>
                <div class="meta-row">
                  <span class="meta-label">完成练习</span>
                  <span class="meta-value">{{ session.exerciseCount || 0 }} 次</span>
                </div>
                <div class="meta-row">
                  <span class="meta-label">采纳建议</span>
                  <span class="meta-value">{{ session.adoptedSuggestionCount || 0 }} 次</span>
                </div>
              </div>
            </div>

            <div class="session-side">
              <div class="session-time">{{ formatTime(session.startTime) }}</div>
              <span class="expand-icon">{{ expandedSession === session.id ? '▼' : '▶' }}</span>
            </div>
          </div>

          <!-- 展开的详细信息 -->
          <div v-if="expandedSession === session.id" class="session-details">
            <div class="details-grid">
              <!-- 基础统计 -->
              <div class="detail-card">
                <h4 class="detail-title">基础统计</h4>
                <div class="detail-stats">
                  <div class="stat-row">
                    <span class="stat-label">会话时长</span>
                    <span class="stat-value">{{ session.summary.durationLabel }}</span>
                  </div>
                  <div class="stat-row">
                    <span class="stat-label">主要情绪</span>
                    <span class="stat-value">{{ getEmotionZh(session.summary.mainEmotion) }}</span>
                  </div>
                  <div class="stat-row">
                    <span class="stat-label">练习次数</span>
                    <span class="stat-value">{{ session.exerciseCount }} 次</span>
                  </div>
                  <div class="stat-row">
                    <span class="stat-label">采纳建议</span>
                    <span class="stat-value">{{ session.adoptedSuggestionCount }} 条</span>
                  </div>
                  <div class="stat-row">
                    <span class="stat-label">情绪事件</span>
                    <span class="stat-value">{{ session.events.length }} 个</span>
                  </div>
                </div>
              </div>

              <!-- 情绪分布 -->
              <div class="detail-card">
                <h4 class="detail-title">情绪分布</h4>
                <div class="emotion-mini-bars">
                  <div 
                    v-for="(count, emotion) in session.summary.emotionCount" 
                    :key="emotion"
                    class="mini-bar-item"
                  >
                    <span class="mini-emotion-name">{{ getEmotionZh(emotion) }}</span>
                    <div class="mini-bar-track">
                      <div 
                        class="mini-bar-fill" 
                        :style="{ width: getMiniPercentage(count, session.summary.totalEvents) + '%' }"
                        :class="`emotion-${emotion}`"
                      ></div>
                    </div>
                    <span class="mini-count">{{ count }}</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 操作按钮 -->
            <div class="session-actions">
              <button 
                class="action-btn secondary"
                @click.stop="goSessionDetail(session.id)"
              >
                完整详情
              </button>
              <button 
                class="action-btn secondary"
                @click.stop="exportSession(session)"
              >
                导出数据
              </button>
              <button 
                class="action-btn danger"
                @click.stop="deleteSession(session.id)"
              >
                删除会话
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 系统设置 -->
    <div class="settings-card">
      <div class="settings-header">
        <div class="card-icon">⚙️</div>
        <div>
          <h2 class="card-title">系统设置</h2>
          <p class="card-description">
            自定义系统行为，包括通知偏好、数据管理、隐私设置等。
          </p>
        </div>
      </div>

      <!-- 设置项列表 -->
      <div class="settings-section">
        <!-- 主题设置 -->
        <div class="setting-item">
          <div class="setting-info">
            <div class="setting-label">外观主题</div>
            <div class="setting-desc">选择深色或浅色界面风格</div>
          </div>
          <div class="theme-toggle">
            <button 
              class="theme-option"
              :class="{ active: themeStore.mode === 'dark' }"
              @click="themeStore.setMode('dark')"
            >
              🌙 深色
            </button>
            <button 
              class="theme-option"
              :class="{ active: themeStore.mode === 'light' }"
              @click="themeStore.setMode('light')"
            >
              ☀️ 浅色
            </button>
          </div>
        </div>

        <!-- 数据管理 -->
        <div class="setting-item">
          <div class="setting-info">
            <div class="setting-label">数据管理</div>
            <div class="setting-desc">
              清除所有历史会话数据（当前共 {{ sessions.length }} 条记录）
            </div>
          </div>
          <button 
            class="clear-data-btn"
            @click="clearAllData"
            :disabled="sessions.length === 0"
          >
            🗑️ 清除所有数据
          </button>
        </div>
      </div>
    </div>

    <!-- 确认清除数据弹窗 -->
    <div v-if="showClearConfirm" class="confirm-modal" @click="showClearConfirm = false">
      <div class="confirm-content" @click.stop>
        <div class="confirm-icon">⚠️</div>
        <h3 class="confirm-title">确认清除所有数据？</h3>
        <p class="confirm-message">
          此操作将永久删除所有历史会话记录（共 {{ sessions.length }} 条），此操作无法撤销。
        </p>
        <div class="confirm-actions">
          <button class="confirm-btn cancel" @click="showClearConfirm = false">
            取消
          </button>
          <button class="confirm-btn danger" @click="confirmClearAllData">
            确认清除
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { loadSessions, saveSessions } from '../utils/sessionStorage'
import { themeStore } from '../store/theme'

const router = useRouter()
const sessions = ref([])
const expandedSession = ref(null)
const showClearConfirm = ref(false)

// 情绪中文映射
const emotionZhMap = {
  neutral: '平静',
  happy: '愉悦',
  sad: '低落',
  angry: '烦躁',
  fear: '焦虑',
  surprised: '惊讶'
}

function getEmotionZh(emotion) {
  return emotionZhMap[emotion] || '未知'
}

// 时间格式化
function formatTime(ts) {
  const d = new Date(ts)
  const pad = n => String(n).padStart(2, '0')
  const y = d.getFullYear()
  const m = pad(d.getMonth() + 1)
  const day = pad(d.getDate())
  const h = pad(d.getHours())
  const min = pad(d.getMinutes())
  return `${y}-${m}-${day} ${h}:${min}`
}

// 时长格式化
function formatDuration(sec) {
  if (sec < 60) return '不到 1 分钟'
  const minutes = Math.round(sec / 60)
  return `约 ${minutes} 分钟`
}

// 切换会话展开状态
function toggleSession(sessionId) {
  expandedSession.value = expandedSession.value === sessionId ? null : sessionId
}

// 计算迷你图表百分比
function getMiniPercentage(count, total) {
  return total > 0 ? Math.round((count / total) * 100) : 0
}

// 导出会话数据
function exportSession(session) {
  const dataStr = JSON.stringify(session, null, 2)
  const blob = new Blob([dataStr], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `session_${session.id}_${new Date(session.startTime).toISOString().split('T')[0]}.json`
  link.click()
  URL.revokeObjectURL(url)
  console.log('[History] 会话数据已导出:', session.id)
}

// 删除会话
function deleteSession(sessionId) {
  if (confirm('确定要删除这个会话吗？此操作无法撤销。')) {
    const updatedSessions = sessions.value.filter(s => s.id !== sessionId)
    sessions.value = updatedSessions
    saveSessions(updatedSessions)
    
    // 如果删除的是当前展开的会话，收起展开状态
    if (expandedSession.value === sessionId) {
      expandedSession.value = null
    }
    
    console.log('[History] 会话已删除:', sessionId)
  }
}

// 跳转到会话详情
function goSessionDetail(id) {
  router.push({ name: 'SessionDetail', params: { id } })
}

// 清除所有数据
function clearAllData() {
  if (sessions.value.length === 0) return
  showClearConfirm.value = true
}

// 确认清除所有数据
function confirmClearAllData() {
  // 清除 localStorage 中的所有会话数据
  localStorage.removeItem('sessions')
  
  // 清空当前列表
  sessions.value = []
  
  // 关闭确认弹窗
  showClearConfirm.value = false
  
  // 收起展开状态
  expandedSession.value = null
  
  console.log('[History] 所有会话数据已清除')
}

onMounted(() => {
  const all = loadSessions() || []
  // 最新的在最前面
  sessions.value = all.slice().sort((a, b) => b.startTime - a.startTime)
  console.log('[History] 加载历史会话:', sessions.value.length, '条')
})
</script>

<style scoped>
.history-settings-page {
  width: 100%;
  max-width: 1000px;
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

/* 历史记录卡片 */
.history-card {
  padding: 24px 28px;
  border-radius: 24px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(24px);
  margin-bottom: 24px;
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
}

.history-header {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-color);
  transition: border-color 0.3s ease;
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 4px 0;
  transition: color 0.3s ease;
}

.section-subtitle {
  font-size: 13px;
  color: var(--text-secondary);
  margin: 0;
  transition: color 0.3s ease;
}

/* 空状态 */
.history-empty {
  padding: 60px 20px;
  text-align: center;
}

.empty-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 8px 0;
  transition: color 0.3s ease;
}

.empty-tip {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0;
  transition: color 0.3s ease;
}

/* 历史列表 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.session-item {
  padding: 16px 18px;
  border-radius: 18px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: all 0.3s ease;
  overflow: hidden;
}

.session-item.expanded {
  border-color: rgba(79, 172, 254, 0.3);
  box-shadow: 0 4px 20px rgba(79, 172, 254, 0.1);
}

.session-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  transition: all 0.2s ease;
}

.session-header:hover {
  background: rgba(79, 172, 254, 0.05);
  border-radius: 12px;
  margin: -8px;
  padding: 8px;
}

.session-main {
  display: flex;
  align-items: center;
  gap: 24px;
  flex: 1;
}

.session-emotion {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 80px;
}

.emotion-label {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.emotion-tag {
  font-size: 11px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  transition: color 0.3s ease;
}

.session-meta {
  display: flex;
  gap: 20px;
  flex: 1;
}

.meta-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.meta-label {
  font-size: 11px;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  transition: color 0.3s ease;
}

.meta-value {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.session-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.session-time {
  font-size: 13px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

.expand-icon {
  font-size: 12px;
  color: var(--text-tertiary);
  transition: transform 0.3s ease;
}

/* 会话详情展开区域 */
.session-details {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--border-color);
  animation: slideDown 0.3s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.details-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

.detail-card {
  padding: 16px;
  border-radius: 8px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.detail-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.detail-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

.stat-value {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.emotion-mini-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.mini-bar-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.mini-emotion-name {
  min-width: 40px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

.mini-bar-track {
  flex: 1;
  height: 12px;
  background: var(--card-bg-alt);
  border-radius: 6px;
  overflow: hidden;
  transition: background 0.3s ease;
}

.mini-bar-fill {
  height: 100%;
  transition: width 0.6s ease;
}

.mini-bar-fill.emotion-neutral { background: #95a5a6; }
.mini-bar-fill.emotion-happy { background: #f39c12; }
.mini-bar-fill.emotion-sad { background: #3498db; }
.mini-bar-fill.emotion-angry { background: #e74c3c; }
.mini-bar-fill.emotion-fear { background: #9b59b6; }
.mini-bar-fill.emotion-surprised { background: #1abc9c; }

.mini-count {
  min-width: 20px;
  text-align: right;
  color: var(--text-tertiary);
  font-weight: 600;
  transition: color 0.3s ease;
}

.session-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.action-btn {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.action-btn.secondary {
  background: var(--card-bg-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
}

.action-btn.secondary:hover {
  border-color: var(--border-color-hover);
  transform: translateY(-1px);
}

.action-btn.danger {
  background: rgba(231, 76, 60, 0.1);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
}

.action-btn.danger:hover {
  background: rgba(231, 76, 60, 0.2);
  transform: translateY(-1px);
}

/* 系统设置卡片 */
.settings-card {
  padding: 32px;
  border-radius: 24px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(24px);
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
}

.settings-header {
  display: flex;
  align-items: flex-start;
  gap: 20px;
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-color);
  transition: border-color 0.3s ease;
}

.card-icon {
  font-size: 48px;
}

.card-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 8px 0;
  transition: color 0.3s ease;
}

.card-description {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0;
  transition: color 0.3s ease;
}

/* 设置项 */
.settings-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-radius: 16px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.setting-info {
  flex: 1;
}

.setting-label {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
  transition: color 0.3s ease;
}

.setting-desc {
  font-size: 13px;
  color: var(--text-secondary);
  transition: color 0.3s ease;
}

/* 主题切换 */
.theme-toggle {
  display: flex;
  gap: 8px;
  padding: 4px;
  border-radius: 12px;
  background: rgba(0, 0, 0, 0.3);
}

.theme-option {
  padding: 10px 20px;
  border: 1px solid transparent;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-secondary);
  background: transparent;
  cursor: pointer;
  transition: all 0.2s ease;
}

.theme-option:hover {
  color: var(--text-primary);
  background: rgba(79, 172, 254, 0.1);
}

.theme-option.active {
  color: var(--text-primary);
  background: rgba(79, 172, 254, 0.2);
  border: 1px solid rgba(79, 172, 254, 0.4);
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.2);
}

/* 清除数据按钮 */
.clear-data-btn {
  padding: 10px 20px;
  border: 1px solid rgba(231, 76, 60, 0.4);
  border-radius: 10px;
  background: rgba(231, 76, 60, 0.1);
  color: #e74c3c;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.clear-data-btn:hover:not(:disabled) {
  background: rgba(231, 76, 60, 0.2);
  border-color: rgba(231, 76, 60, 0.6);
  transform: translateY(-1px);
}

.clear-data-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 确认弹窗 */
.confirm-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.confirm-content {
  background: var(--card-bg);
  border-radius: 16px;
  border: 1px solid var(--border-color);
  padding: 32px;
  max-width: 400px;
  width: 90%;
  text-align: center;
  animation: slideUp 0.3s ease;
  transition: background 0.3s ease, border-color 0.3s ease;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.confirm-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.confirm-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.confirm-message {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0 0 24px 0;
  transition: color 0.3s ease;
}

.confirm-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.confirm-btn {
  padding: 10px 24px;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.confirm-btn.cancel {
  background: var(--card-bg-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
}

.confirm-btn.cancel:hover {
  border-color: var(--border-color-hover);
  transform: translateY(-1px);
}

.confirm-btn.danger {
  background: #e74c3c;
  color: #ffffff;
  border: 1px solid #e74c3c;
}

.confirm-btn.danger:hover {
  background: #c0392b;
  border-color: #c0392b;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(231, 76, 60, 0.3);
}

/* 响应式 */
@media (max-width: 768px) {
  .session-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .session-side {
    width: 100%;
    flex-direction: row;
    justify-content: space-between;
    align-items: center;
  }

  .session-meta {
    flex-direction: column;
    gap: 12px;
  }

  .details-grid {
    grid-template-columns: 1fr;
  }

  .session-actions {
    flex-direction: column;
  }

  .action-btn {
    width: 100%;
  }

  .confirm-content {
    padding: 24px;
  }

  .confirm-actions {
    flex-direction: column;
  }

  .confirm-btn {
    width: 100%;
  }
}
</style>

<template>
  <div class="suggestion-browser-page">
    <div class="page-header">
      <h1 class="page-title">建议管理中心</h1>
      <p class="page-subtitle">
        浏览和管理系统生成的情绪建议，查看历史建议记录。
      </p>
    </div>

    <!-- 筛选和搜索 -->
    <div class="filters-section">
      <div class="filter-group">
        <label class="filter-label">类型筛选：</label>
        <select v-model="selectedType" class="filter-select">
          <option value="all">全部类型</option>
          <option value="GENERAL">一般建议</option>
          <option value="EXERCISE">练习建议</option>
        </select>
      </div>
      
      <div class="filter-group">
        <label class="filter-label">优先级：</label>
        <select v-model="selectedPriority" class="filter-select">
          <option value="all">全部优先级</option>
          <option value="INFO">信息</option>
          <option value="GOOD">良好</option>
          <option value="WARN">警告</option>
        </select>
      </div>

      <div class="filter-group">
        <label class="filter-label">排序：</label>
        <select v-model="sortBy" class="filter-select">
          <option value="time">按时间</option>
          <option value="priority">按优先级</option>
          <option value="adopted">按采纳状态</option>
        </select>
      </div>

      <div class="search-group">
        <input 
          v-model="searchQuery" 
          type="text" 
          placeholder="搜索建议内容..."
          class="search-input"
        >
      </div>
    </div>

    <!-- 建议列表 -->
    <div class="suggestions-container">
      <div class="suggestions-header">
        <h2 class="section-title">
          建议列表 
          <span class="count">({{ filteredSuggestions.length }} 条)</span>
        </h2>
        <button 
          class="refresh-btn"
          @click="refreshSuggestions"
          :disabled="isRefreshing"
        >
          {{ isRefreshing ? '刷新中...' : '刷新建议' }}
        </button>
      </div>

      <div v-if="filteredSuggestions.length === 0" class="empty-state">
        <div class="empty-icon">📝</div>
        <p class="empty-text">暂无符合条件的建议</p>
        <p class="empty-hint">尝试调整筛选条件或开始一个新会话</p>
      </div>

      <div v-else class="suggestion-grid">
        <div 
          v-for="suggestion in filteredSuggestions" 
          :key="suggestion.id"
          class="suggestion-card"
          :class="{ 
            'adopted': suggestion.adopted,
            'highlighted': suggestion.id === highlightedSuggestion
          }"
        >
          <div class="suggestion-header">
            <span class="suggestion-type" :class="suggestion.type.toLowerCase()">
              {{ suggestion.type }}
            </span>
            <span class="suggestion-priority" :class="suggestion.level.toLowerCase()">
              {{ suggestion.level }}
            </span>
            <span v-if="suggestion.adopted" class="adopted-badge">✓ 已采纳</span>
          </div>
          
          <h3 class="suggestion-title">{{ suggestion.title }}</h3>
          <p class="suggestion-content">{{ suggestion.mainText }}</p>
          
          <div class="suggestion-meta">
            <span class="suggestion-time">{{ formatTime(suggestion.timestamp) }}</span>
            <span v-if="suggestion.sessionId" class="suggestion-session">
              会话 #{{ suggestion.sessionId }}
            </span>
          </div>

          <div class="suggestion-actions">
            <button 
              v-if="!suggestion.adopted"
              class="adopt-button"
              @click="adoptSuggestion(suggestion)"
            >
              {{ suggestion.type === 'EXERCISE' ? '开始练习' : '采纳建议' }}
            </button>
            <button 
              class="detail-button"
              @click="showSuggestionDetail(suggestion)"
            >
              查看详情
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 建议详情弹窗 -->
    <div v-if="selectedSuggestion" class="suggestion-modal" @click="closeSuggestionDetail">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>建议详情</h3>
          <button class="close-btn" @click="closeSuggestionDetail">×</button>
        </div>
        <div class="modal-body">
          <div class="detail-info">
            <div class="info-row">
              <span class="info-label">类型：</span>
              <span class="info-value">{{ selectedSuggestion.type }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">优先级：</span>
              <span class="info-value">{{ selectedSuggestion.level }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">时间：</span>
              <span class="info-value">{{ formatTime(selectedSuggestion.timestamp) }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">状态：</span>
              <span class="info-value">{{ selectedSuggestion.adopted ? '已采纳' : '未采纳' }}</span>
            </div>
          </div>
          <div class="detail-content">
            <h4>{{ selectedSuggestion.title }}</h4>
            <p>{{ selectedSuggestion.mainText }}</p>
            <p v-if="selectedSuggestion.subText" class="sub-text">{{ selectedSuggestion.subText }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { loadSessions } from '../utils/sessionStorage'
import { sessionStore } from '../store/session'

const router = useRouter()

// 响应式数据
const allSuggestions = ref([])
const selectedType = ref('all')
const selectedPriority = ref('all')
const sortBy = ref('time')
const searchQuery = ref('')
const isRefreshing = ref(false)
const selectedSuggestion = ref(null)
const highlightedSuggestion = ref(null)



// 筛选后的建议
const filteredSuggestions = computed(() => {
  let filtered = allSuggestions.value

  // 类型筛选
  if (selectedType.value !== 'all') {
    filtered = filtered.filter(s => s.type === selectedType.value)
  }

  // 优先级筛选
  if (selectedPriority.value !== 'all') {
    filtered = filtered.filter(s => s.level === selectedPriority.value)
  }

  // 搜索筛选
  if (searchQuery.value.trim()) {
    const query = searchQuery.value.toLowerCase()
    filtered = filtered.filter(s => 
      s.title.toLowerCase().includes(query) ||
      s.mainText.toLowerCase().includes(query) ||
      (s.subText && s.subText.toLowerCase().includes(query))
    )
  }

  // 排序
  filtered.sort((a, b) => {
    switch (sortBy.value) {
      case 'time':
        return new Date(b.timestamp) - new Date(a.timestamp)
      case 'priority':
        const priorityOrder = { 'WARN': 3, 'GOOD': 2, 'INFO': 1 }
        return priorityOrder[b.level] - priorityOrder[a.level]
      case 'adopted':
        return (b.adopted ? 1 : 0) - (a.adopted ? 1 : 0)
      default:
        return 0
    }
  })

  return filtered
})

// 格式化时间
function formatTime(timestamp) {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) { // 1分钟内
    return '刚刚'
  } else if (diff < 3600000) { // 1小时内
    return `${Math.floor(diff / 60000)} 分钟前`
  } else if (diff < 86400000) { // 1天内
    return `${Math.floor(diff / 3600000)} 小时前`
  } else {
    return date.toLocaleDateString('zh-CN')
  }
}

// 从历史会话加载建议
function loadHistoricalSuggestions() {
  const sessions = loadSessions()
  const suggestions = []
  
  sessions.forEach(session => {
    // 从会话的采纳建议列表中提取
    if (session.adoptedSuggestionList) {
      session.adoptedSuggestionList.forEach(suggestion => {
        suggestions.push({
          ...suggestion,
          adopted: true,
          sessionId: session.id
        })
      })
    }
  })
  
  return suggestions
}

// 刷新建议
function refreshSuggestions() {
  isRefreshing.value = true
  
  setTimeout(() => {
    // 只加载历史建议，不生成任何示例数据
    const historical = loadHistoricalSuggestions()
    allSuggestions.value = historical
    
    isRefreshing.value = false
    console.log('[SuggestionBrowser] 建议已刷新:', allSuggestions.value.length, '条')
  }, 1000)
}

// 采纳建议
function adoptSuggestion(suggestion) {
  if (suggestion.adopted) return
  
  suggestion.adopted = true
  
  // 如果当前有活动会话，记录到会话中
  if (sessionStore.isActive) {
    sessionStore.adoptedSuggestionCount += 1
    sessionStore.adoptedSuggestionList.push({
      ...suggestion,
      adoptedAt: new Date().toISOString()
    })
  }
  
  // 如果是练习建议，跳转到练习页面
  if (suggestion.type === 'EXERCISE') {
    router.push('/exercise/breath')
  }
  
  console.log('[SuggestionBrowser] 建议已采纳:', suggestion.title)
}

// 显示建议详情
function showSuggestionDetail(suggestion) {
  selectedSuggestion.value = suggestion
  highlightedSuggestion.value = suggestion.id
}

// 关闭建议详情
function closeSuggestionDetail() {
  selectedSuggestion.value = null
  highlightedSuggestion.value = null
}

// 页面加载时初始化
onMounted(() => {
  refreshSuggestions()
  console.log('[SuggestionBrowser] 建议浏览页已加载')
})
</script>

<style scoped>
.suggestion-browser-page {
  width: 100%;
  max-width: 1200px;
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

/* 筛选区域 */
.filters-section {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 24px;
  padding: 20px;
  background: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
  transition: color 0.3s ease;
}

.filter-select {
  padding: 6px 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg-alt);
  color: var(--text-primary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.filter-select:hover {
  border-color: var(--border-color-hover);
}

.search-group {
  flex: 1;
  min-width: 200px;
}

.search-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg-alt);
  color: var(--text-primary);
  font-size: 14px;
  transition: all 0.2s ease;
}

.search-input:focus {
  outline: none;
  border-color: rgba(79, 172, 254, 0.5);
  box-shadow: 0 0 0 3px rgba(79, 172, 254, 0.1);
}

/* 建议容器 */
.suggestions-container {
  margin-bottom: 32px;
}

.suggestions-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  transition: color 0.3s ease;
}

.count {
  font-size: 16px;
  font-weight: 400;
  color: var(--text-tertiary);
  transition: color 0.3s ease;
}

.refresh-btn {
  padding: 8px 16px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg-alt);
  color: var(--text-primary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
}

.refresh-btn:hover:not(:disabled) {
  border-color: var(--border-color-hover);
  transform: translateY(-1px);
}

.refresh-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  border-radius: 12px;
  background: var(--card-bg-alt);
  border: 1px solid var(--border-color);
  transition: background 0.3s ease, border-color 0.3s ease;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-text {
  font-size: 18px;
  font-weight: 500;
  color: var(--text-primary);
  margin: 0 0 8px 0;
  transition: color 0.3s ease;
}

.empty-hint {
  font-size: 14px;
  color: var(--text-tertiary);
  margin: 0;
  transition: color 0.3s ease;
}

/* 建议网格 */
.suggestion-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 20px;
}

.suggestion-card {
  padding: 20px;
  border-radius: 12px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  transition: all 0.3s ease;
  position: relative;
}

.suggestion-card:hover {
  border-color: var(--border-color-hover);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.suggestion-card.adopted {
  border-color: rgba(46, 204, 113, 0.3);
  background: rgba(46, 204, 113, 0.05);
}

.suggestion-card.highlighted {
  border-color: rgba(79, 172, 254, 0.5);
  box-shadow: 0 0 0 3px rgba(79, 172, 254, 0.1);
}

.suggestion-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-type {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  border: 1px solid var(--border-color);
  transition: all 0.3s ease;
}

.suggestion-type.general {
  background: rgba(95, 158, 160, 0.2);
  color: #5f9ea0;
  border-color: rgba(95, 158, 160, 0.3);
}

.suggestion-type.exercise {
  background: rgba(255, 165, 0, 0.2);
  color: #ffa500;
  border-color: rgba(255, 165, 0, 0.3);
}

.suggestion-priority {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
}

.suggestion-priority.info {
  background: rgba(52, 152, 219, 0.2);
  color: #3498db;
  border: 1px solid rgba(52, 152, 219, 0.3);
}

.suggestion-priority.good {
  background: rgba(46, 204, 113, 0.2);
  color: #2ecc71;
  border: 1px solid rgba(46, 204, 113, 0.3);
}

.suggestion-priority.warn {
  background: rgba(231, 76, 60, 0.2);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
}

.adopted-badge {
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 10px;
  font-weight: 600;
  background: rgba(46, 204, 113, 0.2);
  color: #2ecc71;
  border: 1px solid rgba(46, 204, 113, 0.3);
}

.suggestion-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 8px 0;
  transition: color 0.3s ease;
}

.suggestion-content {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.5;
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.suggestion-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  font-size: 12px;
  color: var(--text-tertiary);
  transition: color 0.3s ease;
}

.suggestion-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.adopt-button {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.adopt-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.4);
}

.detail-button {
  padding: 8px 16px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--card-bg-alt);
  color: var(--text-primary);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
}

.detail-button:hover {
  border-color: var(--border-color-hover);
  transform: translateY(-1px);
}

/* 弹窗样式 */
.suggestion-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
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

.modal-content {
  background: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  max-width: 500px;
  width: 90%;
  max-height: 80vh;
  overflow-y: auto;
  animation: slideUp 0.3s ease;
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

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-color);
  transition: border-color 0.3s ease;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  transition: color 0.3s ease;
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 50%;
  background: var(--card-bg-alt);
  color: var(--text-secondary);
  font-size: 18px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.close-btn:hover {
  background: var(--border-color);
  color: var(--text-primary);
}

.modal-body {
  padding: 24px;
}

.detail-info {
  margin-bottom: 20px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.info-label {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: 500;
  transition: color 0.3s ease;
}

.info-value {
  font-size: 14px;
  color: var(--text-primary);
  font-weight: 600;
  transition: color 0.3s ease;
}

.detail-content h4 {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.detail-content p {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin: 0 0 12px 0;
  transition: color 0.3s ease;
}

.sub-text {
  font-size: 13px;
  color: var(--text-tertiary);
  font-style: italic;
  transition: color 0.3s ease;
}

@media (max-width: 768px) {
  .filters-section {
    flex-direction: column;
    gap: 12px;
  }

  .filter-group {
    width: 100%;
  }

  .suggestion-grid {
    grid-template-columns: 1fr;
  }

  .suggestions-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .modal-content {
    width: 95%;
    margin: 20px;
  }
}
</style>

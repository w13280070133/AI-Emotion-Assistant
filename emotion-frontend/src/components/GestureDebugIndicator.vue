<template>
  <div v-if="showIndicator" class="gesture-debug-indicator">
    <div class="indicator-content">
      <div class="indicator-icon">{{ gestureIcon }}</div>
      <div class="indicator-info">
        <div class="indicator-label">{{ gestureLabel }}</div>
        <div class="indicator-time">{{ timeAgo }}</div>
      </div>
    </div>
    <div class="indicator-status" :class="{ 'status-enabled': gestureEnabled }">
      {{ gestureEnabled ? '已启用' : '已禁用' }}
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { gestureStore } from '../store/gesture'

// 手势图标映射
const gestureIconMap = {
  'SWIPE_LEFT': '👈',
  'SWIPE_RIGHT': '👉',
  'THUMBS_UP': '👍',
  'FIST': '✊',
  'OPEN_HAND': '✋'
}

// 手势标签映射
const gestureLabelMap = {
  'SWIPE_LEFT': '左滑',
  'SWIPE_RIGHT': '右滑',
  'THUMBS_UP': '竖大拇指',
  'FIST': '握拳',
  'OPEN_HAND': '张开手掌'
}

const gestureEnabled = computed(() => gestureStore.enabled)
const lastGesture = computed(() => gestureStore.lastRawGesture)
const lastTime = computed(() => gestureStore.lastGestureTime)

const gestureIcon = computed(() => {
  return gestureIconMap[lastGesture.value] || '👋'
})

const gestureLabel = computed(() => {
  return gestureLabelMap[lastGesture.value] || '未知手势'
})

// 显示指示器（有手势时显示 3 秒）
const showIndicator = ref(false)
let hideTimer = null

watch(lastTime, (newTime) => {
  if (newTime) {
    showIndicator.value = true
    
    // 清除之前的定时器
    if (hideTimer) {
      clearTimeout(hideTimer)
    }
    
    // 3 秒后隐藏
    hideTimer = setTimeout(() => {
      showIndicator.value = false
    }, 3000)
  }
})

// 时间显示
const timeAgo = computed(() => {
  if (!lastTime.value) return ''
  const seconds = Math.floor((Date.now() - lastTime.value) / 1000)
  if (seconds < 1) return '刚刚'
  if (seconds < 60) return `${seconds}秒前`
  return '1分钟前'
})
</script>

<style scoped>
.gesture-debug-indicator {
  position: fixed;
  top: 80px;
  right: 20px;
  z-index: 9999;
  background: var(--card-bg);
  backdrop-filter: blur(20px);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 12px 16px;
  box-shadow: var(--shadow-md);
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 200px;
  animation: slideIn 0.3s ease;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateX(20px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.indicator-content {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
}

.indicator-icon {
  font-size: 32px;
  line-height: 1;
}

.indicator-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.indicator-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.indicator-time {
  font-size: 12px;
  color: var(--text-tertiary);
}

.indicator-status {
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  background: rgba(231, 76, 60, 0.2);
  color: #e74c3c;
  white-space: nowrap;
}

.indicator-status.status-enabled {
  background: rgba(46, 204, 113, 0.2);
  color: #2ecc71;
}

@media (max-width: 768px) {
  .gesture-debug-indicator {
    top: 70px;
    right: 10px;
    min-width: 160px;
    padding: 10px 12px;
  }

  .indicator-icon {
    font-size: 24px;
  }

  .indicator-label {
    font-size: 12px;
  }

  .indicator-time {
    font-size: 10px;
  }
}
</style>

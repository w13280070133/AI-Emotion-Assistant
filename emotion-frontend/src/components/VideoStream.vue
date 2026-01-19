<script setup>
import { ref, onMounted, onBeforeUnmount, defineProps } from 'vue'

const props = defineProps({
  emotion: {
    type: String,
    default: 'neutral'
  },
  emotionZh: {
    type: String,
    default: '平静'
  },
  confidence: {
    type: Number,
    default: 0
  },
  gesture: {
    type: String,
    default: 'none'
  },
  gestureZh: {
    type: String,
    default: '无'
  },
  hasFace: {
    type: Boolean,
    default: false
  }
})

const videoRef = ref(null)
const canvasRef = ref(null)
const stream = ref(null)
const isStreaming = ref(false)
const error = ref(null)

// 启动摄像头
async function startCamera() {
  try {
    error.value = null
    stream.value = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 640 },
        height: { ideal: 480 },
        facingMode: 'user'
      }
    })
    
    if (videoRef.value) {
      videoRef.value.srcObject = stream.value
      isStreaming.value = true
    }
  } catch (err) {
    console.error('摄像头启动失败:', err)
    error.value = '无法访问摄像头，请检查权限设置'
    isStreaming.value = false
  }
}

// 停止摄像头
function stopCamera() {
  if (stream.value) {
    stream.value.getTracks().forEach(track => track.stop())
    stream.value = null
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  isStreaming.value = false
}

// 组件挂载时自动启动摄像头
onMounted(() => {
  startCamera()
})

// 组件卸载时停止摄像头
onBeforeUnmount(() => {
  stopCamera()
})
</script>

<template>
  <div class="video-stream-container">
    <div class="video-wrapper">
      <video
        ref="videoRef"
        class="video-element"
        autoplay
        playsinline
        muted
      ></video>
      
      <!-- 只在检测到人脸时显示情绪信息 -->
      <div v-show="isStreaming && hasFace" class="info-overlay">
        <div class="emotion-badge">
          <div class="emotion-text">{{ emotionZh }}</div>
          <div class="confidence-text">{{ Math.round(confidence * 100) }}%</div>
        </div>
      </div>
      
      <!-- 未检测到人脸时的提示 -->
      <div v-show="isStreaming && !hasFace" class="no-face-overlay">
        <div class="no-face-message">
          <span class="no-face-icon">👤</span>
          <p>未检测到人脸</p>
        </div>
      </div>
      
      <div v-if="error" class="error-overlay">
        <div class="error-message">
          <span class="error-icon">⚠️</span>
          <p>{{ error }}</p>
          <button class="retry-button" @click="startCamera">重试</button>
        </div>
      </div>

      <div v-if="!isStreaming && !error" class="placeholder-overlay">
        <div class="placeholder-content">
          <span class="placeholder-icon">📹</span>
          <p>正在启动摄像头...</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.video-stream-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.video-wrapper {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 3;
  border-radius: 24px;
  overflow: hidden;
  background: #000;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
}

.video-element {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  min-width: 100%;
  min-height: 100%;
  width: auto;
  height: auto;
  object-fit: cover;
}

/* 情绪信息叠加层 - 极简风格 */
.info-overlay {
  position: absolute;
  top: 24px;
  left: 24px;
  pointer-events: none;
}

.emotion-badge {
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-radius: 16px;
  padding: 12px 20px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
}

.emotion-text {
  font-size: 20px;
  font-weight: 600;
  color: #ffffff;
  letter-spacing: -0.02em;
}

.confidence-text {
  font-size: 16px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.7);
}

/* 未检测到人脸 */
.no-face-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

.no-face-message {
  text-align: center;
  padding: 24px;
}

.no-face-icon {
  font-size: 48px;
  display: block;
  margin-bottom: 12px;
  opacity: 0.6;
}

.no-face-message p {
  margin: 0;
  font-size: 16px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.8);
}

.error-overlay,
.placeholder-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.95);
}

.error-message,
.placeholder-content {
  text-align: center;
  padding: 32px;
}

.error-icon,
.placeholder-icon {
  font-size: 56px;
  display: block;
  margin-bottom: 16px;
}

.error-message p,
.placeholder-content p {
  margin: 0 0 20px 0;
  font-size: 15px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.7);
}

.error-message p {
  color: #ff6b6b;
}

.retry-button {
  padding: 12px 28px;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  background: #007aff;
  color: #ffffff;
  transition: all 0.2s ease;
}

.retry-button:hover {
  background: #0051d5;
  transform: scale(1.02);
}

.retry-button:active {
  transform: scale(0.98);
}

/* 移动端适配 */
@media (max-width: 768px) {
  .video-wrapper {
    border-radius: 16px;
  }
  
  .info-overlay {
    top: 16px;
    left: 16px;
  }
  
  .emotion-badge {
    padding: 8px 16px;
    border-radius: 12px;
  }
  
  .emotion-text {
    font-size: 16px;
  }
  
  .confidence-text {
    font-size: 14px;
  }
  
  .no-face-icon {
    font-size: 36px;
    margin-bottom: 8px;
  }
  
  .no-face-message p {
    font-size: 14px;
  }
  
  .error-icon,
  .placeholder-icon {
    font-size: 42px;
    margin-bottom: 12px;
  }
  
  .error-message p,
  .placeholder-content p {
    font-size: 13px;
    margin-bottom: 16px;
  }
  
  .retry-button {
    padding: 10px 24px;
    font-size: 14px;
  }
}

@media (max-width: 480px) {
  .video-wrapper {
    border-radius: 12px;
  }
  
  .info-overlay {
    top: 12px;
    left: 12px;
  }
  
  .emotion-badge {
    padding: 6px 12px;
    gap: 8px;
  }
  
  .emotion-text {
    font-size: 14px;
  }
  
  .confidence-text {
    font-size: 12px;
  }
}
</style>

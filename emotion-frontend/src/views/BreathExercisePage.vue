<template>
  <div class="breath-exercise-page">
    <div class="exercise-container">
      <!-- A. 标题区 -->
      <div class="exercise-header">
        <p class="exercise-title">30 秒呼吸练习</p>
      </div>

      <!-- B. 呼吸动画区 -->
      <div class="breath-animation-area">
        <div class="breath-circle" :class="{ breathing: isActive }">
          <span class="breath-text">{{ breathText }}</span>
        </div>
      </div>

      <!-- C. 底部区：倒计时 + 返回提示 -->
      <div class="exercise-footer">
        <p class="countdown-text">剩余 {{ remainingSeconds }} 秒</p>
        <p class="hint-text">你可以随时握拳退出练习</p>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount } from 'vue';
import { useRouter } from 'vue-router';
import { sessionStore } from '../store/session';

export default {
  name: 'BreathExercisePage',
  setup() {
    const router = useRouter();
    const breathText = ref('吸气');
    const remainingSeconds = ref(30);
    const isActive = ref(false);
    
    let breathTimer = null;
    let countdownTimer = null;
    let ws = null;
    let exerciseStartTime = null;

    // 呼吸文案切换（每 4 秒切换一次）
    const startBreathCycle = () => {
      isActive.value = true;
      breathText.value = '吸气';
      exerciseStartTime = Date.now(); // 记录练习开始时间
      
      breathTimer = setInterval(() => {
        breathText.value = breathText.value === '吸气' ? '呼气' : '吸气';
      }, 4000);
    };

    // 倒计时
    const startCountdown = () => {
      countdownTimer = setInterval(() => {
        remainingSeconds.value--;
        
        if (remainingSeconds.value <= 0) {
          finishExercise();
        }
      }, 1000);
    };

    // 完成练习，返回主情绪面板
    const finishExercise = () => {
      // P6-1 阶段 2/3: 记录练习完成
      if (sessionStore.isActive && exerciseStartTime) {
        sessionStore.exerciseCount += 1;
        sessionStore.exerciseSessions.push({
          start: exerciseStartTime,
          end: Date.now()
        });
        console.log('[Exercise] 练习已完成并记录到会话');
      }
      
      cleanup();
      router.push('/emotion');
    };

    // 清理定时器和 WebSocket
    const cleanup = () => {
      if (breathTimer) {
        clearInterval(breathTimer);
        breathTimer = null;
      }
      if (countdownTimer) {
        clearInterval(countdownTimer);
        countdownTimer = null;
      }
      if (ws) {
        ws.close();
        ws = null;
      }
    };

    // 建立 WebSocket 连接，监听手势
    const connectWebSocket = () => {
      ws = new WebSocket('ws://127.0.0.1:9200/ws/emotion');
      
      ws.onopen = () => {
        console.log('[BreathExercise] WebSocket 已连接');
      };
      
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const gesture = data.gesture;
          
          // OK 手势：开始练习（如果尚未开始）
          if (gesture === 'ok' && !isActive.value) {
            console.log('[BreathExercise] 检测到 OK 手势，开始练习');
            startBreathCycle();
            startCountdown();
          }
          
          // OPEN_HAND 手势：立即退出
          if (gesture === 'open_hand') {
            console.log('[BreathExercise] 检测到 OPEN_HAND 手势，退出练习');
            finishExercise();
          }
        } catch (e) {
          console.error('[BreathExercise] 解析消息失败:', e);
        }
      };
      
      ws.onerror = (error) => {
        console.error('[BreathExercise] WebSocket 错误:', error);
      };
      
      ws.onclose = () => {
        console.log('[BreathExercise] WebSocket 已断开');
      };
    };

    onMounted(() => {
      // 自动开始练习
      startBreathCycle();
      startCountdown();
      
      // 连接 WebSocket 监听手势
      connectWebSocket();
    });

    onBeforeUnmount(() => {
      cleanup();
    });

    return {
      breathText,
      remainingSeconds,
      isActive
    };
  }
};
</script>

<style scoped>
.breath-exercise-page {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  min-height: 600px;
}

.exercise-container {
  width: 100%;
  max-width: 600px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 60px;
}

/* A. 标题区 */
.exercise-header {
  text-align: center;
}

.exercise-title {
  font-size: 14px;
  color: var(--text-secondary);
  letter-spacing: 1px;
  margin: 0;
  font-weight: 400;
  transition: color 0.3s ease;
}

/* B. 呼吸动画区 */
.breath-animation-area {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
}

.breath-circle {
  width: 200px;
  height: 200px;
  border-radius: 50%;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 32px rgba(79, 172, 254, 0.3);
  transition: transform 0.3s ease;
}

.breath-circle.breathing {
  animation: breathe 8s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.25);
  }
}

.breath-text {
  font-size: 28px;
  font-weight: 600;
  color: #ffffff;
  letter-spacing: 2px;
}

/* C. 底部区 */
.exercise-footer {
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.countdown-text {
  font-size: 18px;
  font-weight: 500;
  color: var(--text-primary);
  margin: 0;
  transition: color 0.3s ease;
}

.hint-text {
  font-size: 12px;
  color: var(--text-tertiary);
  margin: 0;
  letter-spacing: 0.5px;
  transition: color 0.3s ease;
}

/* 响应式 */
@media (max-width: 768px) {
  .exercise-container {
    gap: 40px;
  }

  .breath-circle {
    width: 160px;
    height: 160px;
  }

  .breath-text {
    font-size: 24px;
  }
}
</style>

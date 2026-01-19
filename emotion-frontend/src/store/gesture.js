import { reactive } from 'vue'

/**
 * 手势控制状态管理
 * 管理手势识别的开关状态和调试信息
 */
export const gestureStore = reactive({
  // 手势控制总开关
  enabled: false,
  
  // 最近识别的原始手势（用于调试显示）
  lastRawGesture: null,
  lastGestureTime: null,
  
  /**
   * 切换手势控制开关
   */
  toggle() {
    this.enabled = !this.enabled
    console.log(`[Gesture] 手势控制已${this.enabled ? '开启' : '关闭'}`)
  },
  
  /**
   * 设置手势控制状态
   * @param {boolean} enabled - 是否启用
   */
  setEnabled(enabled) {
    this.enabled = !!enabled
    console.log(`[Gesture] 手势控制已${this.enabled ? '开启' : '关闭'}`)
  },
  
  /**
   * 更新最近识别的手势（用于调试）
   * @param {string} gesture - 原始手势类型
   */
  updateLastGesture(gesture) {
    this.lastRawGesture = gesture
    this.lastGestureTime = Date.now()
  }
})

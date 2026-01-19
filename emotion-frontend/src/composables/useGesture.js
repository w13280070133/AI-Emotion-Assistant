import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { gestureStore } from '../store/gesture'
import { gesturePageBindings } from '../config/gestureBindings'

// 主导航配置
const MAIN_TABS = [
  { name: 'EmotionDashboard', path: '/emotion' },
  { name: 'SuggestionBrowser', path: '/suggestions' },
  { name: 'BreathExercise', path: '/exercise/breath' },
  { name: 'SessionSummary', path: '/session/summary' },
  { name: 'HistoryAndSettings', path: '/history' }
]

// 手势映射：原始手势 -> 抽象按键
export function mapRawGestureToKey(event) {
  const mapping = {
    'SWIPE_LEFT': 'LEFT',
    'SWIPE_RIGHT': 'RIGHT',
    'THUMBS_UP': 'ENTER',
    'FIST': 'ESC'
  }
  return mapping[event] || null
}

// 手势控制核心逻辑
export function useGesture() {
  const router = useRouter()
  const route = useRoute()

  // 防抖：记录上次手势时间
  let lastGestureTime = 0
  const DEBOUNCE_MS = 500 // 500ms 防抖

  /**
   * 获取当前激活的 tab 索引
   */
  const activeTabIndex = computed(() => {
    const currentName = route.name
    const index = MAIN_TABS.findIndex(tab => tab.name === currentName)
    return index >= 0 ? index : 0
  })

  /**
   * 处理导航左切
   */
  function handleNavLeft() {
    const currentIndex = activeTabIndex.value
    if (currentIndex > 0) {
      const targetTab = MAIN_TABS[currentIndex - 1]
      console.log(`[Gesture] 导航左切: ${MAIN_TABS[currentIndex].name} -> ${targetTab.name}`)
      router.push(targetTab.path)
    } else {
      console.log('[Gesture] 已在最左侧 tab，无法继续左切')
    }
  }

  /**
   * 处理导航右切
   */
  function handleNavRight() {
    const currentIndex = activeTabIndex.value
    if (currentIndex < MAIN_TABS.length - 1) {
      const targetTab = MAIN_TABS[currentIndex + 1]
      console.log(`[Gesture] 导航右切: ${MAIN_TABS[currentIndex].name} -> ${targetTab.name}`)
      router.push(targetTab.path)
    } else {
      console.log('[Gesture] 已在最右侧 tab，无法继续右切')
    }
  }

  /**
   * 尝试关闭最上层的弹窗/抽屉
   * @returns {boolean} 是否成功关闭了弹窗
   */
  function tryCloseTopMostOverlay() {
    // 查找所有可能的弹窗元素
    const overlays = [
      document.querySelector('.el-dialog__wrapper'),
      document.querySelector('.el-drawer__wrapper'),
      document.querySelector('[role="dialog"]'),
      document.querySelector('.modal-overlay'),
      document.querySelector('.overlay-container')
    ].filter(Boolean)

    if (overlays.length > 0) {
      // 尝试触发关闭按钮
      const closeBtn = overlays[0].querySelector('.el-dialog__close, .el-drawer__close, .close-btn, [aria-label="Close"]')
      if (closeBtn) {
        closeBtn.click()
        console.log('[Gesture] 关闭了最上层弹窗')
        return true
      }
      
      // 尝试触发 ESC 键事件
      const escEvent = new KeyboardEvent('keydown', {
        key: 'Escape',
        code: 'Escape',
        keyCode: 27,
        bubbles: true
      })
      overlays[0].dispatchEvent(escEvent)
      console.log('[Gesture] 向弹窗发送了 ESC 事件')
      return true
    }

    return false
  }

  /**
   * 获取当前页面的手势处理器
   * @returns {GesturePageHandlers}
   */
  function getCurrentPageHandlers() {
    const currentName = route.name
    return gesturePageBindings[currentName] || {}
  }

  /**
   * 分发手势按键事件
   * @param {GestureKey} key - 抽象按键
   */
  function dispatchGestureKey(key) {
    // 防抖检查
    const now = Date.now()
    if (now - lastGestureTime < DEBOUNCE_MS) {
      console.log(`[Gesture] 防抖忽略，距上次手势仅 ${now - lastGestureTime}ms`)
      return
    }
    lastGestureTime = now

    console.log(`[Gesture] 分发手势按键: ${key}`)
    
    const handlers = getCurrentPageHandlers()

    switch (key) {
      case 'LEFT':
        handleNavLeft()
        break
      
      case 'RIGHT':
        handleNavRight()
        break
      
      case 'ENTER':
        if (handlers.onEnter) {
          console.log(`[Gesture] 执行页面 ENTER 操作: ${route.name}`)
          handlers.onEnter()
        } else {
          console.log(`[Gesture] 当前页面 ${route.name} 未绑定 ENTER 操作`)
        }
        break
      
      case 'ESC':
        // ESC 优先关闭弹窗，再执行页面 onEsc
        if (!tryCloseTopMostOverlay()) {
          if (handlers.onEsc) {
            console.log(`[Gesture] 执行页面 ESC 操作: ${route.name}`)
            handlers.onEsc(router)
          } else {
            console.log(`[Gesture] 当前页面 ${route.name} 未绑定 ESC 操作`)
          }
        }
        break
      
      default:
        console.warn(`[Gesture] 未知的手势按键: ${key}`)
    }
  }

  /**
   * 处理原始手势事件（入口函数）
   * @param {RawGestureEvent} event - 原始手势事件
   */
  function onRawGestureEvent(event) {
    console.log(`[Gesture] 收到原始手势: ${event}`)
    
    // 更新调试状态
    gestureStore.updateLastGesture(event)

    // 如果手势控制未开启，仅用于调试显示
    if (!gestureStore.enabled) {
      console.log('[Gesture] 手势控制未开启，忽略事件')
      return
    }

    // 映射为抽象按键
    const key = mapRawGestureToKey(event)
    if (!key) {
      console.warn(`[Gesture] 无法映射手势: ${event}`)
      return
    }

    // 分发按键事件
    dispatchGestureKey(key)
  }

  /**
   * 模拟键盘事件（用于开发调试）
   * @param {KeyboardEvent} event - 键盘事件
   */
  function onKeyboardEvent(event) {
    if (!gestureStore.enabled) return

    const keyMapping = {
      'ArrowLeft': 'LEFT',
      'ArrowRight': 'RIGHT',
      'Enter': 'ENTER',
      'Escape': 'ESC'
    }

    const gestureKey = keyMapping[event.key]
    if (gestureKey) {
      event.preventDefault()
      console.log(`[Gesture] 键盘模拟: ${event.key} -> ${gestureKey}`)
      dispatchGestureKey(gestureKey)
    }
  }

  return {
    // 状态
    gestureEnabled: computed(() => gestureStore.enabled),
    lastRawGesture: computed(() => gestureStore.lastRawGesture),
    lastGestureTime: computed(() => gestureStore.lastGestureTime),
    activeTabIndex,

    // 方法
    onRawGestureEvent,
    onKeyboardEvent,
    dispatchGestureKey,
    
    // 工具方法
    toggleGesture: () => gestureStore.toggle(),
    setGestureEnabled: (enabled) => gestureStore.setEnabled(enabled)
  }
}

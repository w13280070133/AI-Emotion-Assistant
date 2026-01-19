import { reactive } from 'vue'

/**
 * 主题状态管理
 * 支持深色模式和浅色模式切换
 */
export const themeStore = reactive({
  // 当前主题：'dark' 或 'light'
  mode: 'dark',
  
  /**
   * 切换主题
   */
  toggle() {
    this.mode = this.mode === 'dark' ? 'light' : 'dark'
    this.apply()
  },
  
  /**
   * 设置主题
   * @param {string} mode - 'dark' 或 'light'
   */
  setMode(mode) {
    if (mode === 'dark' || mode === 'light') {
      this.mode = mode
      this.apply()
    }
  },
  
  /**
   * 应用主题到 DOM
   */
  apply() {
    document.documentElement.setAttribute('data-theme', this.mode)
  }
})

// 初始化时应用默认主题
themeStore.apply()

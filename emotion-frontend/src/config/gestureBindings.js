import { useRouter } from 'vue-router'
import { sessionStore } from '../store/session'

/**
 * 手势页面绑定配置
 * 定义每个页面对 ENTER/ESC 手势的响应行为
 * 
 * 注意：
 * - LEFT/RIGHT 手势由全局导航处理，不在此配置
 * - ENTER = 当前页面的主操作按钮
 * - ESC = 返回/取消操作（会先尝试关闭弹窗）
 */

/**
 * 实时情绪面板页面
 */
const emotionDashboardHandlers = {
  onEnter: () => {
    console.log('[Gesture] 实时情绪页 ENTER: 尝试采纳主建议或开始会话')
    
    // 查找页面上的主操作按钮
    // 优先级：采纳建议 > 进入呼吸练习 > 开始会话
    const adoptBtn = document.querySelector('.action-button--secondary')
    const exerciseBtn = document.querySelector('.action-button--primary')
    const startSessionBtn = document.querySelector('.session-button--start')
    
    if (adoptBtn && !adoptBtn.disabled) {
      adoptBtn.click()
      console.log('[Gesture] 点击了"采纳建议"按钮')
    } else if (exerciseBtn && !exerciseBtn.disabled) {
      exerciseBtn.click()
      console.log('[Gesture] 点击了"进入呼吸练习"按钮')
    } else if (startSessionBtn && !startSessionBtn.disabled) {
      startSessionBtn.click()
      console.log('[Gesture] 点击了"开始会话"按钮')
    } else {
      console.log('[Gesture] 未找到可用的主操作按钮')
    }
  },
  onEsc: () => {
    console.log('[Gesture] 实时情绪页 ESC: 尝试结束会话')
    
    // 查找"结束会话"按钮
    const endSessionBtn = document.querySelector('.session-button--end')
    
    if (endSessionBtn && !endSessionBtn.disabled) {
      endSessionBtn.click()
      console.log('[Gesture] 点击了"结束会话"按钮')
    } else {
      console.log('[Gesture] 未找到"结束会话"按钮或会话未开始')
    }
  }
}

/**
 * 建议浏览页面
 */
const suggestionBrowserHandlers = {
  onEnter: () => {
    console.log('[Gesture] 建议浏览页 ENTER: 采纳当前高亮建议')
    
    // 查找高亮的建议卡片上的操作按钮
    const highlightedCard = document.querySelector('.suggestion-card.highlighted, .suggestion-card:first-child')
    if (highlightedCard) {
      const adoptBtn = highlightedCard.querySelector('.adopt-button, .action-button--primary')
      if (adoptBtn) {
        adoptBtn.click()
        console.log('[Gesture] 点击了建议卡片的采纳按钮')
      } else {
        console.log('[Gesture] 建议卡片未找到采纳按钮')
      }
    } else {
      console.log('[Gesture] 未找到高亮的建议卡片')
    }
  },
  onEsc: (router) => {
    console.log('[Gesture] 建议浏览页 ESC: 返回实时情绪页')
    router.push('/emotion')
  }
}

/**
 * 呼吸练习页面
 */
const breathExerciseHandlers = {
  onEnter: () => {
    console.log('[Gesture] 呼吸练习页 ENTER: 当前不支持（练习进行中）')
    // 练习进行中不需要 ENTER 操作
  },
  onEsc: (router) => {
    console.log('[Gesture] 呼吸练习页 ESC: 退出练习并返回')
    
    // 如果练习正在进行，记录完成状态
    if (sessionStore.isActive) {
      sessionStore.exerciseCount += 1
      console.log('[Gesture] 练习被手动退出，已记录')
    }
    
    router.push('/emotion')
  }
}

/**
 * 会话总结页面
 */
const sessionSummaryHandlers = {
  onEnter: () => {
    console.log('[Gesture] 会话总结页 ENTER: 开始新会话')
    
    // 查找"开始新会话"按钮
    const newSessionBtn = document.querySelector('.new-session-button, .action-button--primary')
    if (newSessionBtn) {
      newSessionBtn.click()
      console.log('[Gesture] 点击了"开始新会话"按钮')
    } else {
      console.log('[Gesture] 未找到"开始新会话"按钮')
    }
  },
  onEsc: (router) => {
    console.log('[Gesture] 会话总结页 ESC: 返回实时情绪页')
    router.push('/emotion')
  }
}

/**
 * 历史与设置页面
 */
const historyAndSettingsHandlers = {
  onEnter: null, // 历史页通常不需要主操作
  onEsc: (router) => {
    console.log('[Gesture] 历史与设置页 ESC: 返回实时情绪页')
    router.push('/emotion')
  }
}

/**
 * 会话详情页面
 */
const sessionDetailHandlers = {
  onEnter: null,
  onEsc: (router) => {
    console.log('[Gesture] 会话详情页 ESC: 返回上一页')
    router.back()
  }
}

/**
 * 会话时间轴页面
 */
const sessionTimelineHandlers = {
  onEnter: null,
  onEsc: (router) => {
    console.log('[Gesture] 会话时间轴页 ESC: 返回上一页')
    router.back()
  }
}

/**
 * 手势页面绑定配置表
 * key 为路由名称（route.name）
 */
export const gesturePageBindings = {
  'EmotionDashboard': emotionDashboardHandlers,
  'SuggestionBrowser': suggestionBrowserHandlers,
  'BreathExercise': breathExerciseHandlers,
  'SessionSummary': sessionSummaryHandlers,
  'HistoryAndSettings': historyAndSettingsHandlers,
  'SessionDetail': sessionDetailHandlers,
  'SessionTimeline': sessionTimelineHandlers
}

/**
 * 获取指定路由的手势处理器
 * @param {string} routeName - 路由名称
 * @returns {Object} 手势处理器对象
 */
export function getGestureHandlers(routeName) {
  return gesturePageBindings[routeName] || {}
}

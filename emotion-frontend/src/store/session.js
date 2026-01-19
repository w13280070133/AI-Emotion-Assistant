import { reactive } from 'vue'

/**
 * 全局会话状态
 * 用于管理当前会话的生命周期和事件记录
 */
export const sessionStore = reactive({
  isActive: false,                // 会话是否进行中
  startTime: null,                // 会话开始时间戳
  events: [],                     // 当前会话内记录的 WebSocket 事件
  exerciseCount: 0,               // 完成的呼吸练习次数
  adoptedSuggestionCount: 0,      // 采纳的建议次数
  exerciseSessions: [],           // 练习记录 [{ start: timestamp, end: timestamp }]
  adoptedSuggestionList: []       // 采纳建议记录 [{ suggestionId, timestamp }]
})

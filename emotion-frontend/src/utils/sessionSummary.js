/**
 * 会话总结生成工具
 * 根据会话数据生成一句话总结
 */

/**
 * 构建会话总结
 * @param {Object} session - 会话对象
 * @returns {Object} { summaryText, volatilityLabel, durationLabel }
 */
export function buildSessionSummary(session) {
  // 1. 提取关键信息
  const mainEmotion = session.summary?.mainEmotion || 'neutral'
  const events = session.events || []
  const durationSec = session.durationSec || 0
  const exerciseCount = session.exerciseCount || 0
  const adoptedSuggestionCount = session.adoptedSuggestionCount || 0

  // 2. 计算辅助指标

  // 时长标签
  let durationLabel = ''
  if (durationSec < 60) {
    durationLabel = '不到 1 分钟'
  } else {
    const minutes = Math.round(durationSec / 60)
    durationLabel = `约 ${minutes} 分钟`
  }

  // 非中性情绪占比
  let nonNeutralRate = 0
  if (events.length > 0) {
    const nonNeutralCount = events.filter(e => e.emotion !== 'neutral').length
    nonNeutralRate = nonNeutralCount / events.length
  }

  // 情绪波动标签
  let volatilityLabel = ''
  if (nonNeutralRate < 0.3) {
    volatilityLabel = '整体较为平稳'
  } else if (nonNeutralRate < 0.6) {
    volatilityLabel = '略有波动'
  } else {
    volatilityLabel = '波动较大'
  }

  // 练习相关短语
  let exercisePart = ''
  if (exerciseCount === 1) {
    exercisePart = '，期间完成了 1 次呼吸练习'
  } else if (exerciseCount > 1) {
    exercisePart = `，期间完成了 ${exerciseCount} 次呼吸练习`
  }

  // 采纳建议短语
  let suggestionPart = ''
  if (adoptedSuggestionCount === 1) {
    suggestionPart = '，并采纳了 1 条系统建议'
  } else if (adoptedSuggestionCount > 1) {
    suggestionPart = `，并采纳了 ${adoptedSuggestionCount} 条系统建议`
  }

  // 3. 根据主情绪生成总结文案
  let summaryText = ''

  switch (mainEmotion) {
    case 'neutral':
      summaryText = `本次会话整体以平静情绪为主，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。`
      break

    case 'happy':
      summaryText = `本次会话整体偏积极愉悦，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}，当前状态适合继续当前任务。`
      break

    case 'sad':
      if (exercisePart || suggestionPart) {
        summaryText = `本次会话中低落情绪出现较多，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。`
      } else {
        summaryText = `本次会话中低落情绪出现较多，${volatilityLabel}，持续时间 ${durationLabel}。建议在需要时使用呼吸练习或站起来走动一下。`
      }
      break

    case 'angry':
      if (exercisePart || suggestionPart) {
        summaryText = `本次会话中紧张或易怒情绪较为突出，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。`
      } else {
        summaryText = `本次会话中紧张或易怒情绪较为突出，${volatilityLabel}，持续时间 ${durationLabel}。建议在紧张时尝试做几次深呼吸或短暂离开当前任务。`
      }
      break

    case 'fear':
      summaryText = `本次会话中焦虑情绪较为明显，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。建议适当减缓任务节奏。`
      break

    case 'surprised':
      summaryText = `本次会话情绪变化较为频繁，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。`
      break

    default:
      summaryText = `本次会话情绪分布较为混合，${volatilityLabel}，持续时间 ${durationLabel}${exercisePart}${suggestionPart}。`
      break
  }

  return {
    summaryText,
    volatilityLabel,
    durationLabel
  }
}

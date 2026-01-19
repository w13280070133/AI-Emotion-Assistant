// 会话数据持久化 - 使用 localStorage

// 保存单个会话
export function saveSession(sessionObj) {
  const list = JSON.parse(localStorage.getItem('sessions') || '[]')
  list.push(sessionObj)
  localStorage.setItem('sessions', JSON.stringify(list))
}

// 加载所有会话
export function loadSessions() {
  return JSON.parse(localStorage.getItem('sessions') || '[]')
}

// 批量保存（用于删除等操作）
export function saveSessions(sessionsList) {
  localStorage.setItem('sessions', JSON.stringify(sessionsList))
}

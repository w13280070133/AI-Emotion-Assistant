import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/emotion'
  },
  {
    path: '/emotion',
    name: 'EmotionDashboard',
    component: () => import('../views/EmotionDashboardPage.vue'),
    meta: { title: '实时情绪面板' }
  },
  {
    path: '/suggestions',
    name: 'SuggestionBrowser',
    component: () => import('../views/SuggestionBrowserPage.vue'),
    meta: { title: '情绪建议' }
  },
  {
    path: '/exercise/breath',
    name: 'BreathExercise',
    component: () => import('../views/BreathExercisePage.vue'),
    meta: { title: '呼吸练习' }
  },
  {
    path: '/session/summary',
    name: 'SessionSummary',
    component: () => import('../views/SessionSummaryPage.vue'),
    meta: { title: '会话总结' }
  },
  {
    path: '/history',
    name: 'HistoryAndSettings',
    component: () => import('../views/HistoryAndSettingsPage.vue'),
    meta: { title: '历史与设置' }
  },
  {
    path: '/sessions/:id',
    name: 'SessionDetail',
    component: () => import('../views/SessionDetailPlaceholderPage.vue'),
    meta: { title: '会话详情' }
  },
  {
    path: '/session-timeline',
    name: 'SessionTimeline',
    component: () => import('../views/SessionTimelinePage.vue'),
    meta: { title: '会话时间轴' }
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/emotion'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router

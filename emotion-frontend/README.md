# 情绪识别系统 - 前端

基于 Vue 3 + Vite 构建的实时情绪识别系统前端。

## 快速开始

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

## 核心功能

### 实时情绪识别
- 基于摄像头的实时面部情绪识别
- WebSocket 实时数据流
- 多种情绪状态检测（平静、愉快、低落、紧张等）

### 手势控制系统（新功能）
- 无接触手势交互
- 4 种手势映射为功能按键
- 全局导航 + 页面级操作

**手势映射**：
- 左滑 → 导航到左侧页面
- 右滑 → 导航到右侧页面
- 竖大拇指 → 确认/执行主操作
- 握拳 → 返回/取消

**快速体验**：
1. 点击顶部导航栏的手势开关
2. 使用键盘模拟：`← → Enter Esc`
3. 或对着摄像头做手势

详细文档：
- [快速启动](./GESTURE_QUICK_START.md)
- [完整指南](./GESTURE_CONTROL_GUIDE.md)
- [测试指南](./GESTURE_TESTING.md)

### 呼吸练习
- 30 秒引导式呼吸练习
- 可视化呼吸动画
- 练习记录与统计

### 会话管理
- 会话生命周期管理
- 情绪数据记录
- 会话总结与历史

### 主题切换
- 深色模式 / 浅色模式
- 平滑过渡动画

## 项目结构

```
src/
├── components/          # 可复用组件
│   ├── EmotionDashboard.vue
│   ├── VideoStream.vue
│   └── GestureDebugIndicator.vue  # 手势调试指示器
├── views/              # 页面组件
│   ├── EmotionDashboardPage.vue
│   ├── SuggestionBrowserPage.vue
│   ├── BreathExercisePage.vue
│   ├── SessionSummaryPage.vue
│   └── HistoryAndSettingsPage.vue
├── composables/        # 组合式函数
│   └── useGesture.js   # 手势控制逻辑
├── store/              # 状态管理
│   ├── session.js
│   ├── theme.js
│   └── gesture.js      # 手势状态
├── config/             # 配置文件
│   └── gestureBindings.js  # 手势页面绑定
├── router/             # 路由配置
│   └── index.js
└── utils/              # 工具函数
    ├── sessionStorage.js
    └── sessionSummary.js
```

## 技术栈

- **框架**：Vue 3 (Composition API)
- **构建工具**：Vite
- **路由**：Vue Router 4
- **状态管理**：Reactive API
- **样式**：CSS Variables + Scoped CSS
- **实时通信**：WebSocket

## 开发指南

### 环境要求

- Node.js >= 16
- npm >= 8

### 开发服务器

```bash
npm run dev
```

访问：http://localhost:5173

### 构建生产版本

```bash
npm run build
```

构建产物位于 `dist/` 目录。

### 代码检查

```bash
npm run lint
```

## 手势控制开发

### 添加新页面的手势支持

编辑 `src/config/gestureBindings.js`：

```javascript
export const gesturePageBindings = {
  'YourPageName': {
    onEnter: () => {
      // 定义 ENTER 键操作
    },
    onEsc: () => {
      // 定义 ESC 键操作
    }
  }
}
```

### 键盘模拟测试

开发时可使用键盘快速测试手势逻辑：
- `←` / `→` - 左右导航
- `Enter` - 确认操作
- `Esc` - 返回/取消

### 调试技巧

1. 查看右上角手势指示器
2. 打开控制台查看详细日志
3. 使用 `window.__onGestureEvent('SWIPE_LEFT')` 手动触发

## 配置

### WebSocket 连接

默认连接地址：`ws://127.0.0.1:9200/ws/emotion`

修改连接地址：编辑对应页面的 WebSocket 初始化代码。

### 手势映射

修改手势映射：编辑 `src/composables/useGesture.js` 中的 `mapRawGestureToKey()` 函数。

## 故障排查

### WebSocket 连接失败
- 确保后端服务已启动
- 检查端口是否被占用
- 查看浏览器控制台错误信息

### 手势不响应
- 检查手势开关是否开启（顶部导航栏）
- 确认 WebSocket 连接正常
- 查看右上角手势指示器是否显示

### 摄像头无法访问
- 检查浏览器权限设置
- 确保使用 HTTPS 或 localhost
- 尝试刷新页面重新授权

## 相关文档

- [项目完整汇总](../docs/项目完整汇总.md)
- [手势控制实现文档](../docs/GESTURE_CONTROL_IMPLEMENTATION.md)
- [视频流指南](./VIDEO_STREAM_GUIDE.md)

## License

MIT

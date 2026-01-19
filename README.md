# 实时情绪识别系统

一个基于计算机视觉的情绪识别项目，可以通过摄像头实时识别面部表情，支持手势控制。

## 项目介绍

这个项目主要实现了：
- 通过摄像头实时识别6种情绪（平静、愉快、低落、紧张、焦虑、惊讶）
- 支持4种手势控制（左滑、右滑、竖大拇指、握拳）
- 会话记录和数据统计
- 呼吸练习引导
- 根据情绪状态给出建议

## 运行截图

### 主界面
![主界面](assets/1.png)

### 呼吸练习
![手势控制](assets/3.png)

### 会话总结1
![情绪识别](assets/2.png)

### 会话总结2
![呼吸练习](assets/4.png)

### 历史记录
![会话总结](assets/5.png)

### 系统设置
![历史记录](assets/6.png)

## 技术栈

**前端**
- Vue 3 + Vite
- WebSocket 实时通信

**后端**
- Spring Boot (Java)
- FastAPI (Python)

**AI模型**
- YOLO v8 - 人脸检测
- EmoNet - 情绪分类
- MediaPipe - 手势识别

## 快速开始

### 环境要求
- Python 3.12+
- Node.js 18+
- Java 17+
- 摄像头

### 安装依赖

**Python服务**
```bash
cd python-service
pip install -r requirements.txt
```

**前端**
```bash
cd emotion-frontend
npm install
```

**Java后端**
```bash
cd java-backend
mvn clean install
```

### 启动项目

**方式一：一键启动（推荐）**
```bash
start-all.bat
```

**方式二：手动启动**

1. 启动Python服务
```bash
cd python-service
python -m uvicorn app.main:app --reload --port 9100
```

2. 启动Java后端
```bash
cd java-backend
mvn spring-boot:run
```

3. 启动前端
```bash
cd emotion-frontend
npm run dev
```

4. 打开浏览器访问 `http://localhost:5173`

## 使用说明

1. 点击右上角"开始会话"按钮
2. 将面部对准摄像头，系统会自动识别情绪
3. 可以使用手势进行导航和操作
4. 根据系统建议进行呼吸练习
5. 结束会话后查看统计报告

## 主要功能

### 情绪识别
- 支持6种基本情绪
- 实时识别，30 FPS推送
- 多模型架构，自动降级
- 情绪平滑算法，减少抖动

### 手势控制
- 左滑/右滑：页面导航
- 竖大拇指：确认/采纳建议
- 握拳：返回/退出

### 会话管理
- 记录完整的情绪变化
- 统计练习次数和建议采纳
- 生成会话总结报告
- 本地存储历史数据

### 呼吸练习
- 30秒引导式练习
- 可视化呼吸动画
- 练习记录统计

## 项目结构

```
EmotionAssistant/
├── python-service/      # Python AI服务
│   ├── app/
│   │   ├── main.py
│   │   ├── emotion_engine.py
│   │   └── gesture_recognizer.py
│   └── requirements.txt
├── java-backend/        # Java后端
│   └── src/
├── emotion-frontend/    # Vue前端
│   └── src/
└── start-all.bat       # 一键启动脚本
```

## 技术实现

### 多后端架构
系统采用三层降级策略：
1. YOLO + EmoNet（主要）- 准确率最高
2. FER（备用）- 深度学习模型
3. Haar Cascade（兜底）- 传统方法

### 情绪平滑
使用滑动窗口算法，保留最近10帧结果进行加权平均，有效减少识别抖动。

### 实时通信
前端通过WebSocket与后端保持连接，实现30 FPS的实时数据推送。

## 🛡️ 工程质量与测试保障
本项目不仅实现了核心算法，还构建了完善的自动化测试矩阵，确保系统在复杂场景下的鲁棒性：
- **`test_smoothing.py`**: 验证时序平滑算法对情绪抖动的抑制效果。
- **`test_multi_backend.py`**: 测试 YOLO/EmoNet 等多模型后端在热切换时的稳定性。
- **`test_low_confidence.py`**: 模拟低置信度极端场景，验证系统的降级处理逻辑。
- **`test_long_run.py`**: 7x24小时稳定性测试，监控内存泄漏与连接状态。

## 性能指标

- 情绪识别：20 FPS
- 手势识别：20 FPS
- WebSocket推送：30 FPS
- 内存占用：< 500MB
- 识别准确率：85%+

## 浏览器支持

- Chrome 90+
- Edge 90+
- Firefox 88+

## 常见问题

**Q: 摄像头无法打开？**  
A: 检查浏览器权限设置，确保允许访问摄像头。

**Q: WebSocket连接失败？**  
A: 确保Java后端已启动，端口9200未被占用。

**Q: 情绪识别不准确？**  
A: 确保光线充足，面部正对摄像头，距离30-60cm。

**Q: 手势识别不灵敏？**  
A: 手势要明显，保持1-2秒，确保手部完整出现在画面中。

## 开发笔记

开发过程中遇到的主要问题：
1. 情绪识别结果抖动 → 实现了滑动窗口平滑算法
2. 手势误识别 → 添加了置信度阈值和防抖机制
3. WebSocket连接管理 → 实现了自动重连机制

## License

MIT

---

开发时间：2025年9-至今
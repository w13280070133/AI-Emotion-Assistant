# YOLO_EMONET 后端验证指南

本文档提供完整的验证步骤，确保 YOLO_EMONET 后端在主流程中正常工作。

---

## 步骤 1：修正依赖版本

### 问题背景
FER 库依赖的 protobuf 6.x 与 mediapipe 不兼容，导致 `cannot import name 'runtime_version'` 错误。

### 解决方案

在 PowerShell 中执行以下命令：

```powershell
cd D:\EmotionAssistant\python-service
.\venv\Scripts\activate
pip install --force-reinstall "protobuf>=4.25.3,<5.0.0"
pip install --force-reinstall "numpy>=1.24.0,<2.0.0" "pillow>=10.2.0,<10.3.0"
```

### 验证依赖版本

```powershell
python -c "import numpy; import PIL; import google.protobuf; print('numpy=', numpy.__version__, 'PIL=', PIL.__version__, 'protobuf=', google.protobuf.__version__)"
```

**预期输出**：
- numpy: 1.24.x ~ 1.26.x
- PIL: 10.2.x
- protobuf: 4.25.x ~ 4.x

### 验证 FER 可用性

```powershell
python -c "from fer import FER; print('FER OK')"
```

**预期输出**：
```
FER OK
```

如果看到这个输出，说明 FER 依赖已修复。

---

## 步骤 2：验证 FER 摄像头测试（可选）

如果想单独测试 FER 是否正常工作：

```powershell
python test_fer_camera.py
```

**预期结果**：
- 摄像头能打开
- 控制台周期性打印 7 类情绪的分数
- 不再出现 `cannot import name 'runtime_version'` 错误
- 按 'q' 键退出

---

## 步骤 3：启动主服务，验证 YOLO_EMONET

### 3.1 启动 Python 服务

```powershell
cd D:\EmotionAssistant\python-service
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 9100
```

### 3.2 观察启动日志

**关键日志 1：初始化成功**
```
[EmotionEngine] 已初始化（优先后端：YOLO_EMONET，后端顺序：['YOLO_EMONET', 'FER', 'HAAR']）
[EmotionEngine] FER 模型已加载
```

✅ 如果看到 "FER 模型已加载"，说明 FER 依赖修复成功。
❌ 如果看到 "FER 加载失败: cannot import name 'runtime_version'"，说明依赖未修复，请返回步骤 1。

**关键日志 2：YOLO 加载成功**
```
[YoloFaceDetector] 已加载模型：yolov8n.pt，设备：CUDA (NVIDIA GeForce RTX 3060 Laptop GPU)
[EmotionEngine] YOLO 检测器已加载：yolov8n.pt
```

✅ 如果看到 "设备：CUDA"，说明 GPU 加速正常。
⚠️ 如果看到 "设备：CPU"，说明 GPU 不可用，性能会较低。

**关键日志 3：摄像头启动**
```
[VisionLoop] 摄像头打开成功，开始表情 + 手势识别（按 Ctrl+C 停止 FastAPI）。
```

### 3.3 观察运行日志（真人脸测试）

**坐在摄像头前，保持光线正常，观察日志：**

**成功案例（YOLO_EMONET 正常工作）**：
```
[EmotionEngine] YOLO_EMONET 使用主脸：box=(150,80,420,350), conf=0.87
[EmotionEngine] ✓ 本次使用的后端：YOLO_EMONET，主情绪：happy，置信度：0.85
[EmotionLoop] backend=YOLO_EMONET, emotion=happy, confidence=0.85, time=2025-11-29T...
```

**兜底案例（无人脸时）**：
```
[EmotionEngine] YOLO 未检测到人脸
[EmotionEngine] ✗ 后端 YOLO_EMONET 失败：...
[EmotionEngine] ✗ 后端 FER 失败：...
[EmotionEngine] ✓ 本次使用的后端：HAAR，主情绪：neutral，置信度：0.40
[EmotionLoop] backend=HAAR, emotion=neutral, confidence=0.40, time=2025-11-29T...
```

### 3.4 验证要点

✅ **成功标志**：
1. 启动时看到 "FER 模型已加载"（不是 "FER 加载失败"）
2. 启动时看到 "YOLO 检测器已加载"
3. 人脸清晰时，绝大多数帧显示 `backend=YOLO_EMONET`
4. 无人脸时，自动降级到 `backend=HAAR`
5. FPS 在 20-25 左右（GPU 环境）

❌ **失败标志**：
1. 启动时看到 "FER 加载失败: cannot import name 'runtime_version'"
2. 所有帧都显示 `backend=HAAR`（说明 YOLO_EMONET 未启用）
3. FPS 低于 10（可能是 CPU 模式或其他问题）

---

## 步骤 4：启动完整链路（可选）

如果想测试完整的前端效果：

### 4.1 启动 Java 后端

```powershell
cd D:\EmotionAssistant\java-backend
.\mvnw.cmd spring-boot:run
```

### 4.2 启动前端

```powershell
cd D:\EmotionAssistant\emotion-frontend
npm run dev
```

### 4.3 观察前端效果

打开浏览器访问前端地址（通常是 http://localhost:5173），观察：

1. **实时情绪面板**：
   - 情绪识别应该更稳定
   - 响应速度应该更快
   - 情绪切换应该更自然

2. **WebSocket 日志**：
   - 右侧日志区应该看到持续更新的情绪数据
   - debug_scores 应该包含 6 种情绪的完整分布

---

## 步骤 5：使用测试脚本（推荐）

我们提供了专门的测试脚本，可以更直观地验证 YOLO_EMONET：

```powershell
cd D:\EmotionAssistant\python-service
.\venv\Scripts\activate
python test_real_face.py
```

**测试脚本功能**：
- 实时显示使用的后端（YOLO_EMONET / FER / HAAR）
- 统计各后端使用次数和占比
- 显示 FPS 和情绪信息
- 提供可视化窗口

**预期结果**：
- 画面上显示 `Backend: YOLO_EMONET`
- 退出时统计显示 YOLO_EMONET 使用率 > 80%（人脸清晰时）
- FPS 在 20-25 左右

---

## 常见问题

### Q1: 启动时报 "cannot import name 'runtime_version'"
**A**: 依赖版本未修复，请返回步骤 1 重新执行依赖安装命令。

### Q2: 所有帧都显示 backend=HAAR
**A**: 可能原因：
1. YOLO 未检测到人脸（光线太暗、侧脸、遮挡）
2. YOLO 模型未加载成功（检查启动日志）
3. 配置未生效（检查 main.py 中的配置）

### Q3: FPS 很低（< 10）
**A**: 可能原因：
1. GPU 不可用，使用了 CPU 模式
2. YOLO 模型太大（可以尝试更小的模型）
3. 摄像头分辨率太高（可以降低分辨率）

### Q4: YOLO 检测不到人脸
**A**: 建议：
1. 确保人脸在画面中较大（占画面 1/3 以上）
2. 确保光线充足
3. 确保正脸朝向摄像头
4. 降低 yolo_conf_threshold（当前 0.4，可以降到 0.3）

---

## 验证成功标志

当你看到以下所有标志时，说明 YOLO_EMONET 后端已成功启用：

- ✅ FER 模型加载成功（无 runtime_version 错误）
- ✅ YOLO 检测器加载成功（显示 CUDA 设备）
- ✅ 人脸清晰时，backend=YOLO_EMONET 占比 > 80%
- ✅ 无人脸时，自动降级到 HAAR
- ✅ FPS 在 20-25 左右（GPU 环境）
- ✅ 前端情绪识别更稳定、响应更快

恭喜！你的系统现在具备真正的深度学习情绪识别能力！🎉

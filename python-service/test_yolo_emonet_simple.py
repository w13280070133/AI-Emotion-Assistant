"""
测试 YOLO + EmoNet 集成（无需摄像头）

使用模拟图像验证：
1. YOLO 人脸检测
2. EmoNet 情绪分类
3. 完整流程
"""

import numpy as np
import cv2
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

print("=" * 60)
print("YOLO + EmoNet 集成测试（无摄像头）")
print("=" * 60)
print()

# 创建配置（使用 YOLO_EMONET 后端，开启调试）
config = EmotionEngineConfig(
    backend_preference="YOLO_EMONET",
    debug=True,
    smoothing_enabled=False  # 暂时关闭平滑，方便观察原始结果
)

# 创建引擎
print("[1/3] 创建 EmotionEngine...")
engine = EmotionEngine(config)
print()

# 创建测试图像（模拟一个人脸在中间）
print("[2/3] 创建测试图像...")
# 创建 640x480 的图像
test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

# 在中间画一个简单的"人脸"（矩形 + 圆圈模拟眼睛）
# 这样 YOLO 可能会检测到（虽然不一定）
center_x, center_y = 320, 240
face_size = 200

# 画脸部轮廓
cv2.rectangle(test_frame, 
             (center_x - face_size//2, center_y - face_size//2),
             (center_x + face_size//2, center_y + face_size//2),
             (200, 180, 160), -1)

# 画眼睛
cv2.circle(test_frame, (center_x - 40, center_y - 30), 15, (50, 50, 50), -1)
cv2.circle(test_frame, (center_x + 40, center_y - 30), 15, (50, 50, 50), -1)

# 画嘴巴
cv2.ellipse(test_frame, (center_x, center_y + 40), (50, 30), 0, 0, 180, (100, 50, 50), -1)

print(f"    图像尺寸: {test_frame.shape}")
print()

# 测试情绪识别
print("[3/3] 测试情绪识别...")
print("-" * 60)
print()

try:
    emotion, confidence, scores = engine.analyze_emotion(test_frame)
    
    print()
    print("=" * 60)
    print("测试结果")
    print("=" * 60)
    print(f"使用的后端: {engine.get_last_used_backend()}")
    print(f"主情绪: {emotion}")
    print(f"置信度: {confidence:.4f}")
    print()
    print("所有情绪分数:")
    for emo, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        bar = "█" * int(score * 50)
        print(f"  {emo:12s}: {score:.4f} {bar}")
    print("=" * 60)
    print()
    
    # 验证结果
    backend = engine.get_last_used_backend()
    if backend == "YOLO_EMONET":
        print("✅ YOLO_EMONET 后端工作正常！")
    elif backend == "FER":
        print("⚠️  YOLO_EMONET 失败，降级到 FER")
        print("   （这是正常的，因为测试图像可能无法被 YOLO 识别为人脸）")
    elif backend == "HAAR":
        print("⚠️  YOLO_EMONET 和 FER 都失败，降级到 HAAR")
        print("   （这是正常的，因为测试图像可能无法被识别为人脸）")
    else:
        print(f"⚠️  使用了兜底方案: {backend}")
    
    print()
    print("💡 提示：")
    print("   - 如果使用 YOLO_EMONET：说明集成成功！")
    print("   - 如果降级到 FER/HAAR：说明测试图像不够真实")
    print("   - 建议使用真实摄像头或真实人脸图片进行测试")
    
except Exception as e:
    print(f"[错误] 测试失败: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

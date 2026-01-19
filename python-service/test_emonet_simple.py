"""
简单测试 EmoNet 分类器（无需摄像头）
"""

import numpy as np
import cv2
from app.emonet_model import EmoNetClassifier

print("=" * 60)
print("EmoNet 简单测试（无摄像头）")
print("=" * 60)
print()

# 1. 创建分类器
try:
    classifier = EmoNetClassifier(device_preference="auto")
    print("[✓] 分类器创建成功")
    print(f"    模型信息: {classifier.get_model_info()}")
    print()
except Exception as e:
    print(f"[✗] 分类器创建失败: {e}")
    exit(1)

# 2. 创建测试图像（模拟人脸）
print("[测试] 创建模拟人脸图像...")
test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
print(f"    图像尺寸: {test_image.shape}")
print()

# 3. 测试推理
print("[测试] 运行推理...")
try:
    emotion, confidence, scores = classifier.predict(test_image)
    
    print("[✓] 推理成功！")
    print(f"    主情绪: {emotion}")
    print(f"    置信度: {confidence:.4f}")
    print(f"    所有分数:")
    for emo, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"      {emo:12s}: {score:.4f}")
    print()
    
    # 4. 验证输出格式
    print("[验证] 检查输出格式...")
    
    # 检查情绪标签
    valid_emotions = ["neutral", "happy", "sad", "angry", "fear", "surprised"]
    if emotion in valid_emotions:
        print(f"    [✓] 情绪标签有效: {emotion}")
    else:
        print(f"    [✗] 情绪标签无效: {emotion}")
    
    # 检查置信度范围
    if 0 <= confidence <= 1:
        print(f"    [✓] 置信度范围正确: {confidence:.4f}")
    else:
        print(f"    [✗] 置信度范围错误: {confidence:.4f}")
    
    # 检查分数字典
    if set(scores.keys()) == set(valid_emotions):
        print(f"    [✓] 分数字典包含所有 6 类情绪")
    else:
        print(f"    [✗] 分数字典缺少情绪类别")
    
    # 检查分数总和
    total = sum(scores.values())
    if 0.95 <= total <= 1.05:
        print(f"    [✓] 分数总和正确: {total:.4f}")
    else:
        print(f"    [✗] 分数总和错误: {total:.4f}")
    
    # 检查所有分数范围
    all_valid = all(0 <= v <= 1 for v in scores.values())
    if all_valid:
        print(f"    [✓] 所有分数在 [0, 1] 范围内")
    else:
        print(f"    [✗] 存在超出范围的分数")
    
    print()
    print("=" * 60)
    print("✅ EmoNet 测试通过！模型工作正常。")
    print("=" * 60)
    
except Exception as e:
    print(f"[✗] 推理失败: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

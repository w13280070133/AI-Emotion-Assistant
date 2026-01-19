"""
多后端架构快速测试脚本

测试三种场景：
1. 全黑图像 → 应该返回 neutral（无人脸）
2. 随机噪声图像 → 应该能兜底到 HAAR
3. YOLO_EMONET 后端 → 观察日志中的后端调用顺序
"""

import cv2
import numpy as np
from app.emotion_engine import EmotionEngine, EmotionEngineConfig


def test_black_image():
    """测试 1：全黑图像（无人脸）"""
    print("=" * 60)
    print("测试 1：全黑图像（无人脸）")
    print("=" * 60)
    
    # 创建全黑图像
    black_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # 使用默认配置（FER → HAAR）
    config = EmotionEngineConfig(
        backend_preference="FER",
        debug=True
    )
    engine = EmotionEngine(config)
    
    # 分析情绪
    emotion, confidence, scores = engine.analyze_emotion(black_frame)
    
    print(f"\n结果：")
    print(f"  主情绪：{emotion}")
    print(f"  置信度：{confidence:.2f}")
    print(f"  分数分布：{scores}")
    print(f"\n预期：主情绪应该是 neutral（因为无人脸）")
    print()


def test_noise_image():
    """测试 2：随机噪声图像（测试兜底机制）"""
    print("=" * 60)
    print("测试 2：随机噪声图像（测试兜底机制）")
    print("=" * 60)
    
    # 创建随机噪声图像
    noise_frame = np.random.randint(0, 256, (480, 640, 3), dtype=np.uint8)
    
    # 使用默认配置（FER → HAAR）
    config = EmotionEngineConfig(
        backend_preference="FER",
        debug=True
    )
    engine = EmotionEngine(config)
    
    # 分析情绪
    emotion, confidence, scores = engine.analyze_emotion(noise_frame)
    
    print(f"\n结果：")
    print(f"  主情绪：{emotion}")
    print(f"  置信度：{confidence:.2f}")
    print(f"  分数分布：{scores}")
    print(f"\n预期：应该能兜底到 HAAR 或返回 neutral")
    print()


def test_yolo_emonet_backend():
    """测试 3：YOLO_EMONET 后端（观察日志）"""
    print("=" * 60)
    print("测试 3：YOLO_EMONET 后端（观察日志）")
    print("=" * 60)
    
    # 创建一个简单的测试图像（白色背景）
    test_frame = np.ones((480, 640, 3), dtype=np.uint8) * 255
    
    # 配置为优先使用 YOLO_EMONET
    config = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=True,
        yolo_model_path="yolov8n.pt",
        yolo_conf_threshold=0.4
    )
    engine = EmotionEngine(config)
    
    # 分析情绪
    emotion, confidence, scores = engine.analyze_emotion(test_frame)
    
    print(f"\n结果：")
    print(f"  主情绪：{emotion}")
    print(f"  置信度：{confidence:.2f}")
    print(f"  分数分布：{scores}")
    print(f"\n预期：日志中应该看到 YOLO_EMONET → FER → HAAR 的尝试顺序")
    print()


def test_backend_order():
    """测试 4：验证不同配置的后端顺序"""
    print("=" * 60)
    print("测试 4：验证不同配置的后端顺序")
    print("=" * 60)
    
    configs = [
        ("YOLO_EMONET", "应该是：YOLO_EMONET → FER → HAAR"),
        ("FER", "应该是：FER → HAAR"),
        ("HAAR", "应该是：HAAR")
    ]
    
    for backend_pref, expected in configs:
        print(f"\n配置：backend_preference = '{backend_pref}'")
        config = EmotionEngineConfig(
            backend_preference=backend_pref,
            debug=False
        )
        engine = EmotionEngine(config)
        print(f"预期：{expected}")
    
    print()


def main():
    print("\n" + "=" * 60)
    print("EmotionEngine 多后端架构测试")
    print("=" * 60)
    print()
    
    try:
        # 测试 1：全黑图像
        test_black_image()
        
        # 测试 2：随机噪声图像
        test_noise_image()
        
        # 测试 3：YOLO_EMONET 后端
        test_yolo_emonet_backend()
        
        # 测试 4：后端顺序验证
        test_backend_order()
        
        print("=" * 60)
        print("所有测试完成！")
        print("=" * 60)
        print()
        print("验证要点：")
        print("1. 全黑图像应该返回 neutral")
        print("2. 噪声图像应该能兜底（FER 失败 → HAAR）")
        print("3. YOLO_EMONET 配置应该看到完整的后端尝试日志")
        print("4. 不同配置应该有不同的后端顺序")
        print()
        
    except Exception as e:
        print(f"\n[错误] 测试失败：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

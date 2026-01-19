"""
生成测试报告

测试所有功能并生成完整的测试报告
"""

import sys
import time
from datetime import datetime

print("=" * 80)
print("EmotionAssistant 测试报告生成器")
print("=" * 80)
print()

# 测试结果收集
results = {
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "tests": []
}

def test_emonet_model():
    """测试 EmoNet 模型"""
    print("[1/4] 测试 EmoNet 模型...")
    try:
        from app.emonet_model import EmoNetClassifier
        import numpy as np
        
        # 创建分类器
        classifier = EmoNetClassifier(device_preference="auto")
        
        # 创建测试图像
        test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        
        # 测试推理
        emotion, confidence, scores = classifier.predict(test_image)
        
        # 验证结果
        assert emotion in ["neutral", "happy", "sad", "angry", "fear", "surprised"]
        assert 0 <= confidence <= 1
        assert len(scores) == 6
        assert 0.95 <= sum(scores.values()) <= 1.05
        
        print("  [✓] EmoNet 模型测试通过")
        print(f"      - 设备: {classifier.get_model_info()['device']}")
        print(f"      - 模型: {classifier.get_model_info()['model_name']}")
        print()
        
        results["tests"].append({
            "name": "EmoNet 模型",
            "status": "PASS",
            "device": classifier.get_model_info()['device'],
            "model": classifier.get_model_info()['model_name']
        })
        return True
        
    except Exception as e:
        print(f"  [✗] EmoNet 模型测试失败: {e}")
        print()
        results["tests"].append({
            "name": "EmoNet 模型",
            "status": "FAIL",
            "error": str(e)
        })
        return False

def test_yolo_detector():
    """测试 YOLO 检测器"""
    print("[2/4] 测试 YOLO 检测器...")
    try:
        from app.yolo_face_detector import YoloFaceDetector
        import numpy as np
        
        # 创建检测器
        detector = YoloFaceDetector(model_path="yolov8n.pt", conf_threshold=0.4)
        
        # 创建测试图像
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # 测试检测
        faces = detector.detect_faces(test_frame)
        
        print("  [✓] YOLO 检测器测试通过")
        print(f"      - 设备: {detector.device}")
        print(f"      - 模型: {detector.model_path}")
        print()
        
        results["tests"].append({
            "name": "YOLO 检测器",
            "status": "PASS",
            "device": str(detector.device),
            "model": detector.model_path
        })
        return True
        
    except Exception as e:
        print(f"  [✗] YOLO 检测器测试失败: {e}")
        print()
        results["tests"].append({
            "name": "YOLO 检测器",
            "status": "FAIL",
            "error": str(e)
        })
        return False

def test_emotion_engine():
    """测试 EmotionEngine"""
    print("[3/4] 测试 EmotionEngine...")
    try:
        from app.emotion_engine import EmotionEngine, EmotionEngineConfig
        import numpy as np
        
        # 创建配置
        config = EmotionEngineConfig(
            backend_preference="YOLO_EMONET",
            debug=False,
            smoothing_enabled=False
        )
        
        # 创建引擎
        engine = EmotionEngine(config)
        
        # 创建测试图像
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # 测试识别
        emotion, confidence, scores = engine.analyze_emotion(test_frame)
        
        # 验证结果
        assert emotion in ["neutral", "happy", "sad", "angry", "fear", "surprised"]
        assert 0 <= confidence <= 1
        assert len(scores) == 6
        
        backend = engine.get_last_used_backend()
        
        print("  [✓] EmotionEngine 测试通过")
        print(f"      - 使用后端: {backend}")
        print(f"      - 主情绪: {emotion}")
        print(f"      - 置信度: {confidence:.4f}")
        print()
        
        results["tests"].append({
            "name": "EmotionEngine",
            "status": "PASS",
            "backend": backend,
            "emotion": emotion,
            "confidence": confidence
        })
        return True
        
    except Exception as e:
        print(f"  [✗] EmotionEngine 测试失败: {e}")
        print()
        results["tests"].append({
            "name": "EmotionEngine",
            "status": "FAIL",
            "error": str(e)
        })
        return False

def test_multi_backend():
    """测试多后端降级"""
    print("[4/4] 测试多后端降级...")
    try:
        from app.emotion_engine import EmotionEngine, EmotionEngineConfig
        import numpy as np
        
        backends_tested = []
        
        # 测试 YOLO_EMONET
        config1 = EmotionEngineConfig(backend_preference="YOLO_EMONET", debug=False)
        engine1 = EmotionEngine(config1)
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        engine1.analyze_emotion(test_frame)
        backends_tested.append(engine1.get_last_used_backend())
        
        # 测试 FER
        config2 = EmotionEngineConfig(backend_preference="FER", debug=False)
        engine2 = EmotionEngine(config2)
        engine2.analyze_emotion(test_frame)
        backends_tested.append(engine2.get_last_used_backend())
        
        # 测试 HAAR
        config3 = EmotionEngineConfig(backend_preference="HAAR", debug=False)
        engine3 = EmotionEngine(config3)
        engine3.analyze_emotion(test_frame)
        backends_tested.append(engine3.get_last_used_backend())
        
        print("  [✓] 多后端降级测试通过")
        print(f"      - 测试的后端: {backends_tested}")
        print()
        
        results["tests"].append({
            "name": "多后端降级",
            "status": "PASS",
            "backends": backends_tested
        })
        return True
        
    except Exception as e:
        print(f"  [✗] 多后端降级测试失败: {e}")
        print()
        results["tests"].append({
            "name": "多后端降级",
            "status": "FAIL",
            "error": str(e)
        })
        return False

# 运行所有测试
print("开始测试...")
print()

test1 = test_emonet_model()
test2 = test_yolo_detector()
test3 = test_emotion_engine()
test4 = test_multi_backend()

# 生成报告
print("=" * 80)
print("测试报告")
print("=" * 80)
print()

print(f"测试时间: {results['timestamp']}")
print()

passed = sum(1 for t in results["tests"] if t["status"] == "PASS")
failed = sum(1 for t in results["tests"] if t["status"] == "FAIL")
total = len(results["tests"])

print(f"测试结果: {passed}/{total} 通过")
print()

for test in results["tests"]:
    status_icon = "✓" if test["status"] == "PASS" else "✗"
    print(f"  [{status_icon}] {test['name']}: {test['status']}")
    if test["status"] == "FAIL":
        print(f"      错误: {test.get('error', 'Unknown')}")

print()
print("=" * 80)

if failed == 0:
    print("✅ 所有测试通过！系统工作正常。")
    print()
    print("下一步：")
    print("  1. 启动服务：.\\start_service.bat")
    print("  2. 运行对比测试：.\\venv\\Scripts\\python.exe test_emonet_vs_fer.py")
    sys.exit(0)
else:
    print(f"⚠️  {failed} 个测试失败，请检查错误信息。")
    sys.exit(1)

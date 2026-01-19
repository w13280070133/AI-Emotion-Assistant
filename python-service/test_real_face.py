"""
真人脸实机测试脚本

用于验证 YOLO_EMONET 后端在真实场景下的表现。
"""

import cv2
import time
from app.emotion_engine import EmotionEngine, EmotionEngineConfig


def main():
    print("=" * 60)
    print("真人脸实机测试 - YOLO_EMONET 后端")
    print("=" * 60)
    print()
    
    # 配置为优先使用 YOLO_EMONET
    config = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=True,
        yolo_model_path="yolov8n.pt",
        yolo_conf_threshold=0.4
    )
    
    print("初始化情绪引擎...")
    engine = EmotionEngine(config)
    print()
    
    # 打开摄像头
    print("打开摄像头...")
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("错误：无法打开摄像头")
        return
    print("摄像头已打开")
    print()
    
    print("=" * 60)
    print("开始实时检测...")
    print("操作说明：")
    print("  - 请确保你的脸在画面中较大、光线正常")
    print("  - 观察日志中的 '本次使用的后端' 信息")
    print("  - 按 'q' 键退出")
    print("=" * 60)
    print()
    
    frame_count = 0
    backend_stats = {
        "YOLO_EMONET": 0,
        "FER": 0,
        "HAAR": 0,
        "FALLBACK": 0
    }
    
    last_time = time.time()
    fps = 0.0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("警告：读取摄像头失败")
                break
            
            # 分析情绪
            emotion, confidence, scores = engine.analyze_emotion(frame)
            backend = engine.get_last_used_backend()
            
            # 统计后端使用次数
            if backend in backend_stats:
                backend_stats[backend] += 1
            
            # 计算 FPS
            frame_count += 1
            if frame_count >= 10:
                now = time.time()
                fps = frame_count / (now - last_time)
                last_time = now
                frame_count = 0
            
            # 在画面上显示信息
            annotated = frame.copy()
            
            # 显示后端信息
            cv2.putText(
                annotated,
                f"Backend: {backend}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )
            
            # 显示情绪信息
            cv2.putText(
                annotated,
                f"Emotion: {emotion} ({confidence:.2f})",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )
            
            # 显示 FPS
            cv2.putText(
                annotated,
                f"FPS: {fps:.1f}",
                (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )
            
            # 显示画面
            cv2.imshow("Real Face Test - YOLO_EMONET (Press Q to quit)", annotated)
            
            # 检测按键
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print()
                print("用户按下 'q' 键，退出测试")
                break
    
    except KeyboardInterrupt:
        print()
        print("用户按下 Ctrl+C，退出测试")
    
    finally:
        # 清理资源
        cap.release()
        cv2.destroyAllWindows()
        
        # 打印统计信息
        print()
        print("=" * 60)
        print("测试统计")
        print("=" * 60)
        total = sum(backend_stats.values())
        print(f"总帧数：{total}")
        print(f"最终 FPS：{fps:.1f}")
        print()
        print("后端使用统计：")
        for backend, count in backend_stats.items():
            if total > 0:
                percentage = (count / total) * 100
                print(f"  {backend:15s}: {count:5d} 次 ({percentage:5.1f}%)")
        print()
        print("验证要点：")
        print("  1. YOLO_EMONET 使用率应该较高（如果人脸清晰可见）")
        print("  2. FPS 应该在 20+ 左右（GPU 环境）")
        print("  3. 情绪识别应该比之前更稳定、响应更敏锐")
        print("=" * 60)


if __name__ == "__main__":
    main()

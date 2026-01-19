"""
测试 YOLO + EmoNet 集成（摄像头实时测试）

验证：
1. YOLO 人脸检测是否正常
2. EmoNet 情绪分类是否正常
3. 两者集成是否无缝
"""

import cv2
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

print("=" * 60)
print("YOLO + EmoNet 集成测试")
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

# 打开摄像头
print("[2/3] 打开摄像头...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("[错误] 无法打开摄像头")
    exit(1)

print("[✓] 摄像头已打开")
print()

# 开始测试
print("[3/3] 开始实时测试（按 'q' 退出）...")
print("-" * 60)
print()

frame_count = 0
success_count = 0

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[警告] 无法读取帧")
            break
        
        frame_count += 1
        
        # 分析情绪
        emotion, confidence, scores = engine.analyze_emotion(frame)
        
        # 统计成功次数
        backend = engine.get_last_used_backend()
        if backend == "YOLO_EMONET":
            success_count += 1
        
        # 显示结果
        display_frame = frame.copy()
        
        # 显示主情绪和置信度
        text = f"{emotion} ({confidence:.2f}) - {backend}"
        cv2.putText(display_frame, text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # 显示所有分数
        y = 60
        for emo, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
            cv2.putText(display_frame, f"{emo}: {score:.2f}", 
                       (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            y += 25
        
        # 显示统计信息
        success_rate = (success_count / frame_count * 100) if frame_count > 0 else 0
        stats_text = f"Frames: {frame_count} | YOLO_EMONET: {success_count} ({success_rate:.1f}%)"
        cv2.putText(display_frame, stats_text, (10, frame.shape[0] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        cv2.imshow("YOLO + EmoNet Test", display_frame)
        
        # 按 'q' 退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n[信息] 用户中断")

finally:
    cap.release()
    cv2.destroyAllWindows()
    
    print()
    print("=" * 60)
    print("测试完成")
    print("=" * 60)
    print(f"总帧数: {frame_count}")
    print(f"YOLO_EMONET 成功: {success_count} ({success_count/frame_count*100:.1f}%)")
    print(f"降级到其他后端: {frame_count - success_count} ({(frame_count-success_count)/frame_count*100:.1f}%)")
    print("=" * 60)

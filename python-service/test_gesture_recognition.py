"""
手势识别测试脚本

测试所有手势识别功能：
1. SWIPE_LEFT（向左滑动）
2. SWIPE_RIGHT（向右滑动）
3. THUMBS_UP（竖起大拇指）
4. FIST（握拳）
"""

import cv2
import mediapipe as mp
from app.gesture_recognizer import GestureRecognizer

print("=" * 80)
print("手势识别测试")
print("=" * 80)
print()

# 创建手势识别器
recognizer = GestureRecognizer()
print("[✓] 手势识别器已创建")
print()

# 创建 MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)
mp_drawing = mp.solutions.drawing_utils

print("[✓] MediaPipe Hands 已初始化")
print()

# 打开摄像头
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("[错误] 无法打开摄像头")
    exit(1)

print("[✓] 摄像头已打开")
print()

print("=" * 80)
print("开始测试（按 'q' 退出）")
print("=" * 80)
print()

print("请尝试以下手势：")
print("  1. 向左快速滑动 → SWIPE_LEFT")
print("  2. 向右快速滑动 → SWIPE_RIGHT")
print("  3. 竖起大拇指（保持 1-2 秒）→ THUMBS_UP")
print("  4. 握拳（保持 1-2 秒）→ FIST")
print()
print("-" * 80)
print()

# 统计数据
gesture_counts = {
    "SWIPE_LEFT": 0,
    "SWIPE_RIGHT": 0,
    "THUMBS_UP": 0,
    "FIST": 0
}

frame_count = 0
last_gesture = None
last_gesture_time = None

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[警告] 无法读取帧")
            break
        
        frame_count += 1
        
        # 转换为 RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # MediaPipe 处理
        results = hands.process(rgb)
        
        # 手势识别
        hand_landmarks = None
        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # 在图像上绘制手部关键点
            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )
        
        # 识别手势
        gesture = recognizer.recognize(hand_landmarks)
        
        # 如果识别到手势
        if gesture is not None:
            gesture_counts[gesture] += 1
            last_gesture = gesture
            import time
            last_gesture_time = time.time()
            print(f"[手势识别] {gesture} (第 {gesture_counts[gesture]} 次)")
        
        # 显示结果
        display_frame = frame.copy()
        h, w = display_frame.shape[:2]
        
        # 显示当前手势
        if last_gesture is not None:
            import time
            if time.time() - last_gesture_time < 2.0:  # 显示 2 秒
                cv2.putText(display_frame, f"Gesture: {last_gesture}", 
                           (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        
        # 显示统计信息
        y = 80
        cv2.putText(display_frame, "Gesture Counts:", 
                   (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        y += 30
        for gest, count in gesture_counts.items():
            cv2.putText(display_frame, f"{gest}: {count}", 
                       (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            y += 25
        
        # 显示提示
        cv2.putText(display_frame, "Press 'q' to quit", 
                   (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        cv2.imshow("Gesture Recognition Test", display_frame)
        
        # 按 'q' 退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n[信息] 用户中断")

finally:
    cap.release()
    hands.close()
    cv2.destroyAllWindows()
    
    print()
    print("=" * 80)
    print("测试完成")
    print("=" * 80)
    print()
    
    print(f"总帧数: {frame_count}")
    print()
    
    print("手势识别统计:")
    for gesture, count in gesture_counts.items():
        print(f"  {gesture:15s}: {count} 次")
    
    total_gestures = sum(gesture_counts.values())
    print()
    print(f"总手势数: {total_gestures}")
    
    if total_gestures > 0:
        print()
        print("✅ 手势识别测试成功！")
        print()
        print("建议:")
        print("  - SWIPE_LEFT/RIGHT: 快速滑动效果最好")
        print("  - THUMBS_UP: 竖起大拇指并保持 1-2 秒")
        print("  - FIST: 握紧拳头并保持 1-2 秒")
    else:
        print()
        print("⚠️  未识别到任何手势")
        print()
        print("建议:")
        print("  - 确保手部在摄像头视野内")
        print("  - 手势要明显且保持稳定")
        print("  - 光照要充足")
    
    print()
    print("=" * 80)

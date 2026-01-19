"""
A-3-2 置信度阈值过滤测试脚本

测试目标：
1. 验证低置信度检测功能
2. 观察低置信度时的行为（emotion = neutral, low_confidence = True）
3. 测试不同置信度阈值的效果

使用方法：
1. 启动脚本：python test_low_confidence.py
2. 测试场景：
   - 正常光线 + 正对摄像头 → 高置信度
   - 侧脸 / 遮挡 / 暗光 → 低置信度
   - 快速移动 → 低置信度
3. 按 'q' 键退出
4. 查看终端输出的统计信息
"""

import cv2
import time
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

def main():
    print("=" * 60)
    print("A-3-2 置信度阈值过滤测试")
    print("=" * 60)
    print()
    print("测试说明：")
    print("1. 正常光线 + 正对摄像头 → 观察置信度是否 ≥ 0.5")
    print("2. 侧脸 / 遮挡 / 暗光 → 观察是否标记为低置信度")
    print("3. 快速移动 → 观察低置信度检测")
    print("4. 按 'q' 键退出")
    print()
    print("=" * 60)
    print()
    
    # 创建引擎实例（启用置信度过滤）
    config = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=False,
        smoothing_enabled=True,
        smoothing_window_size=10,
        smoothing_min_confidence=0.5,
        confidence_filter_enabled=True,
        min_confidence_for_state=0.7  # 阈值 0.7（提高灵敏度，更容易触发）
    )
    
    engine = EmotionEngine(config)
    
    print("[测试] 已创建引擎实例：")
    print(f"  - 置信度过滤：启用")
    print(f"  - 最小置信度阈值：{config.min_confidence_for_state}")
    print()
    
    # 打开摄像头
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("[错误] 无法打开摄像头")
        return
    
    print("[测试] 摄像头已打开，开始测试...")
    print()
    
    frame_count = 0
    start_time = time.time()
    last_print_time = time.time()
    
    # 统计
    total_frames = 0
    low_confidence_count = 0
    high_confidence_count = 0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[错误] 读取摄像头失败")
                break
            
            frame_count += 1
            total_frames += 1
            
            # 调用引擎
            emotion, confidence, scores = engine.analyze_emotion(frame)
            
            # 判断是否为低置信度
            is_low = engine.is_low_confidence(confidence)
            
            if is_low:
                low_confidence_count += 1
            else:
                high_confidence_count += 1
            
            # 每 1 秒打印一次结果
            now = time.time()
            if now - last_print_time >= 1.0:
                status = "⚠️  低置信度" if is_low else "✅ 正常"
                print(f"[帧 {frame_count:4d}] {status} | "
                      f"情绪: {emotion:10s} | "
                      f"置信度: {confidence:.2f} | "
                      f"low_confidence: {is_low}")
                last_print_time = now
            
            # 在窗口中显示结果
            display_frame = frame.copy()
            
            # 显示情绪和置信度
            color = (0, 0, 255) if is_low else (0, 255, 0)  # 红色 = 低置信度，绿色 = 正常
            cv2.putText(display_frame, f"Emotion: {emotion} ({confidence:.2f})", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # 显示低置信度标记
            if is_low:
                cv2.putText(display_frame, "LOW CONFIDENCE - Adjust lighting/angle", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            else:
                cv2.putText(display_frame, "Confidence OK", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 显示统计
            elapsed = int(now - start_time)
            cv2.putText(display_frame, f"Frame: {frame_count} | Time: {elapsed}s", 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            low_rate = (low_confidence_count / total_frames * 100) if total_frames > 0 else 0
            cv2.putText(display_frame, f"Low Conf Rate: {low_rate:.1f}%", 
                       (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.imshow("A-3-2 Low Confidence Test", display_frame)
            
            # 按 'q' 退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
            
            time.sleep(0.1)  # 控制帧率
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
        # 打印最终统计
        print()
        print("=" * 60)
        print("测试结束 - 统计信息")
        print("=" * 60)
        print()
        
        print(f"总帧数: {total_frames}")
        print(f"高置信度帧数: {high_confidence_count} ({high_confidence_count/total_frames*100:.1f}%)")
        print(f"低置信度帧数: {low_confidence_count} ({low_confidence_count/total_frames*100:.1f}%)")
        print()
        
        if low_confidence_count > 0:
            print("✅ 低置信度检测功能正常工作")
            print()
            print("建议：")
            print("- 如果低置信度比例过高（>30%），可能需要调整光线或摄像头角度")
            print("- 如果低置信度比例过低（<5%），可以降低阈值以提高灵敏度")
        else:
            print("⚠️  未检测到低置信度情况")
            print("建议：尝试侧脸、遮挡或暗光场景来触发低置信度检测")
        
        print()
        print("=" * 60)

if __name__ == "__main__":
    main()

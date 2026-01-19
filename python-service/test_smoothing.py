"""
A-3-1 平滑算法测试脚本

测试目标：
1. 固定表情测试：保持 happy 5 秒，观察情绪是否稳定（几乎不跳变）
2. 快速切换测试：快速切换表情，观察是否有 0.5-1 秒的渐变过程
3. 统计对比：打印平滑前后的情绪变化次数

使用方法：
1. 启动脚本：python test_smoothing.py
2. 对着摄像头做表情：
   - 保持中性表情 5 秒
   - 保持微笑 5 秒
   - 快速切换中性和微笑
3. 按 'q' 键退出
4. 查看终端输出的统计信息
"""

import cv2
import time
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

def main():
    print("=" * 60)
    print("A-3-1 平滑算法测试")
    print("=" * 60)
    print()
    print("测试说明：")
    print("1. 保持中性表情 5 秒 → 观察情绪是否稳定")
    print("2. 保持微笑 5 秒 → 观察情绪是否稳定")
    print("3. 快速切换表情 → 观察是否有渐变过程")
    print("4. 按 'q' 键退出")
    print()
    print("=" * 60)
    print()
    
    # 创建两个引擎实例：一个启用平滑，一个不启用
    config_with_smoothing = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=False,
        smoothing_enabled=True,
        smoothing_window_size=10,
        smoothing_min_confidence=0.5
    )
    
    config_without_smoothing = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=False,
        smoothing_enabled=False
    )
    
    engine_with_smoothing = EmotionEngine(config_with_smoothing)
    engine_without_smoothing = EmotionEngine(config_without_smoothing)
    
    print("[测试] 已创建两个引擎实例：")
    print("  - 引擎 A：启用平滑（窗口 10 帧，最小置信度 0.5）")
    print("  - 引擎 B：不启用平滑（对照组）")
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
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[错误] 读取摄像头失败")
                break
            
            frame_count += 1
            
            # 分别调用两个引擎
            emotion_a, conf_a, scores_a = engine_with_smoothing.analyze_emotion(frame)
            emotion_b, conf_b, scores_b = engine_without_smoothing.analyze_emotion(frame)
            
            # 每 1 秒打印一次对比结果
            now = time.time()
            if now - last_print_time >= 1.0:
                print(f"[对比] 帧 {frame_count:4d} | "
                      f"平滑: {emotion_a:10s} ({conf_a:.2f}) | "
                      f"原始: {emotion_b:10s} ({conf_b:.2f})")
                last_print_time = now
            
            # 在窗口中显示结果
            display_frame = frame.copy()
            
            # 显示平滑结果（绿色）
            cv2.putText(display_frame, f"Smoothed: {emotion_a} ({conf_a:.2f})", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 显示原始结果（红色）
            cv2.putText(display_frame, f"Raw: {emotion_b} ({conf_b:.2f})", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # 显示帧数和时间
            elapsed = int(now - start_time)
            cv2.putText(display_frame, f"Frame: {frame_count} | Time: {elapsed}s", 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.imshow("A-3-1 Smoothing Test", display_frame)
            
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
        
        stats_a = engine_with_smoothing.get_smoothing_stats()
        stats_b = engine_without_smoothing.get_smoothing_stats()
        
        print("[引擎 A - 启用平滑]")
        print(f"  总帧数: {stats_a['total_frames']}")
        print(f"  参与平滑帧数: {stats_a['smoothed_frames']}")
        print(f"  情绪变化次数: {stats_a['emotion_changes_after']} 次")
        print()
        
        print("[引擎 B - 不启用平滑]")
        print(f"  总帧数: {stats_b['total_frames']}")
        print(f"  情绪变化次数: {stats_b['emotion_changes_before']} 次")
        print()
        
        if stats_a['emotion_changes_after'] > 0 and stats_b['emotion_changes_before'] > 0:
            reduction = (stats_b['emotion_changes_before'] - stats_a['emotion_changes_after']) / stats_b['emotion_changes_before']
            print(f"[对比结果]")
            print(f"  平滑前变化次数: {stats_b['emotion_changes_before']} 次")
            print(f"  平滑后变化次数: {stats_a['emotion_changes_after']} 次")
            print(f"  变化减少率: {reduction * 100:.1f}%")
            print()
            
            if reduction > 0.5:
                print("✅ 平滑效果显著！情绪变化次数减少超过 50%")
            elif reduction > 0.3:
                print("✅ 平滑效果良好！情绪变化次数减少超过 30%")
            else:
                print("⚠️  平滑效果一般，可能需要调整参数")
        
        print()
        print("=" * 60)

if __name__ == "__main__":
    main()

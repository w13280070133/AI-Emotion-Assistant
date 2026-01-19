"""
A-3-3 长时间运行稳定性测试脚本

测试目标：
1. 验证系统长时间运行稳定性（30 分钟）
2. 监控 FPS 和资源使用
3. 检查内存泄漏
4. 验证性能优化效果

使用方法：
1. 启动脚本：python test_long_run.py
2. 让系统运行 30 分钟（或按 'q' 提前退出）
3. 查看终端输出的统计信息
"""

import cv2
import time
import psutil
import os
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

def get_memory_usage():
    """获取当前进程的内存使用（MB）"""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024  # 转换为 MB

def main():
    print("=" * 60)
    print("A-3-3 长时间运行稳定性测试")
    print("=" * 60)
    print()
    print("测试说明：")
    print("1. 系统将运行 30 分钟（1800 秒）")
    print("2. 每 60 秒打印一次统计信息")
    print("3. 监控 FPS、内存使用、情绪识别调用次数")
    print("4. 按 'q' 键可提前退出")
    print()
    print("=" * 60)
    print()
    
    # 创建引擎实例（启用所有优化）
    config = EmotionEngineConfig(
        backend_preference="YOLO_EMONET",
        debug=False,
        # A-3-1 平滑配置
        smoothing_enabled=True,
        smoothing_window_size=10,
        smoothing_min_confidence=0.5,
        # A-3-2 置信度过滤配置
        confidence_filter_enabled=True,
        min_confidence_for_state=0.6
    )
    
    engine = EmotionEngine(config)
    
    print("[测试] 已创建引擎实例（启用 A-3-1 平滑 + A-3-2 置信度过滤）")
    print()
    
    # 打开摄像头
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("[错误] 无法打开摄像头")
        return
    
    print("[测试] 摄像头已打开，开始长时间运行测试...")
    print()
    
    # 测试配置
    target_duration = 30 * 60  # 30 分钟（秒）
    target_fps = 20.0
    emotion_interval_frames = 2  # 每 2 帧跑一次情绪识别
    
    # 统计变量
    start_time = time.time()
    last_print_time = start_time
    frame_count = 0
    emotion_calls = 0
    skipped_frames = 0
    last_emotion_result = None
    
    # 内存监控
    initial_memory = get_memory_usage()
    memory_samples = [initial_memory]
    
    print(f"[测试] 初始内存使用: {initial_memory:.1f} MB")
    print(f"[测试] 目标 FPS: {target_fps}, 节流间隔: 每 {emotion_interval_frames} 帧")
    print()
    
    try:
        while True:
            iteration_start = time.time()
            
            ret, frame = cap.read()
            if not ret:
                print("[错误] 读取摄像头失败")
                break
            
            frame_count += 1
            
            # 情绪识别节流
            should_analyze = (frame_count % emotion_interval_frames == 0)
            
            if should_analyze:
                emotion, confidence, scores = engine.analyze_emotion(frame)
                last_emotion_result = (emotion, confidence, scores)
                emotion_calls += 1
            else:
                if last_emotion_result is not None:
                    emotion, confidence, scores = last_emotion_result
                else:
                    emotion, confidence, scores = engine.analyze_emotion(frame)
                    last_emotion_result = (emotion, confidence, scores)
                    emotion_calls += 1
                skipped_frames += 1
            
            # 在窗口中显示结果
            display_frame = frame.copy()
            
            # 显示情绪和置信度
            cv2.putText(display_frame, f"Emotion: {emotion} ({confidence:.2f})", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 显示运行时间
            elapsed = time.time() - start_time
            elapsed_min = int(elapsed / 60)
            elapsed_sec = int(elapsed % 60)
            remaining = target_duration - elapsed
            remaining_min = int(remaining / 60)
            remaining_sec = int(remaining % 60)
            
            cv2.putText(display_frame, f"Running: {elapsed_min:02d}:{elapsed_sec:02d} / 30:00", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.putText(display_frame, f"Remaining: {remaining_min:02d}:{remaining_sec:02d}", 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            # 显示帧数和 FPS
            current_fps = frame_count / elapsed if elapsed > 0 else 0
            cv2.putText(display_frame, f"Frame: {frame_count} | FPS: {current_fps:.1f}", 
                       (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.imshow("A-3-3 Long Run Test", display_frame)
            
            # 按 'q' 退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("\n[测试] 用户提前退出")
                break
            
            # 每 60 秒打印一次统计
            now = time.time()
            if now - last_print_time >= 60.0:
                interval_elapsed = now - last_print_time
                interval_frames = frame_count
                interval_fps = interval_frames / (now - start_time) if (now - start_time) > 0 else 0
                
                # 内存使用
                current_memory = get_memory_usage()
                memory_samples.append(current_memory)
                memory_increase = current_memory - initial_memory
                
                # 平滑统计
                smoothing_stats = engine.get_smoothing_stats()
                
                print(f"\n{'='*60}")
                print(f"[统计] 运行时间: {elapsed_min:02d}:{elapsed_sec:02d}")
                print(f"  总帧数: {frame_count}")
                print(f"  情绪识别调用: {emotion_calls} 次")
                print(f"  跳过帧数: {skipped_frames} 次")
                print(f"  平均 FPS: {interval_fps:.1f}")
                print(f"  当前内存: {current_memory:.1f} MB")
                print(f"  内存增长: {memory_increase:+.1f} MB")
                print(f"  平滑队列长度: {smoothing_stats['queue_size']}")
                print(f"{'='*60}\n")
                
                last_print_time = now
            
            # FPS 控制
            iteration_elapsed = time.time() - iteration_start
            target_frame_time = 1.0 / target_fps
            
            if iteration_elapsed < target_frame_time:
                sleep_time = target_frame_time - iteration_elapsed
                time.sleep(sleep_time)
            
            # 检查是否达到目标时长
            if elapsed >= target_duration:
                print("\n[测试] 已达到目标时长（30 分钟）")
                break
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
        # 打印最终统计
        total_elapsed = time.time() - start_time
        total_elapsed_min = int(total_elapsed / 60)
        total_elapsed_sec = int(total_elapsed % 60)
        
        final_memory = get_memory_usage()
        total_memory_increase = final_memory - initial_memory
        avg_memory = sum(memory_samples) / len(memory_samples)
        
        avg_fps = frame_count / total_elapsed if total_elapsed > 0 else 0
        emotion_rate = (emotion_calls / frame_count * 100) if frame_count > 0 else 0
        
        print()
        print("=" * 60)
        print("测试结束 - 最终统计")
        print("=" * 60)
        print()
        
        print(f"[运行时间]")
        print(f"  总时长: {total_elapsed_min:02d}:{total_elapsed_sec:02d}")
        print()
        
        print(f"[性能指标]")
        print(f"  总帧数: {frame_count}")
        print(f"  情绪识别调用: {emotion_calls} 次")
        print(f"  跳过帧数: {skipped_frames} 次")
        print(f"  平均 FPS: {avg_fps:.1f}")
        print(f"  情绪识别比例: {emotion_rate:.1f}%")
        print()
        
        print(f"[内存使用]")
        print(f"  初始内存: {initial_memory:.1f} MB")
        print(f"  最终内存: {final_memory:.1f} MB")
        print(f"  平均内存: {avg_memory:.1f} MB")
        print(f"  总增长: {total_memory_increase:+.1f} MB")
        print()
        
        # 评估
        print(f"[评估]")
        
        if avg_fps >= 15 and avg_fps <= 25:
            print(f"  ✅ FPS 正常（目标 15-25，实际 {avg_fps:.1f}）")
        elif avg_fps < 15:
            print(f"  ⚠️  FPS 偏低（目标 15-25，实际 {avg_fps:.1f}）")
        else:
            print(f"  ⚠️  FPS 偏高（目标 15-25，实际 {avg_fps:.1f}）")
        
        if total_memory_increase < 100:
            print(f"  ✅ 内存增长正常（{total_memory_increase:+.1f} MB < 100 MB）")
        elif total_memory_increase < 200:
            print(f"  ⚠️  内存增长偏高（{total_memory_increase:+.1f} MB）")
        else:
            print(f"  ❌ 内存泄漏风险（{total_memory_increase:+.1f} MB > 200 MB）")
        
        if emotion_rate >= 40 and emotion_rate <= 60:
            print(f"  ✅ 节流效果良好（识别比例 {emotion_rate:.1f}%）")
        else:
            print(f"  ℹ️  节流比例: {emotion_rate:.1f}%")
        
        print()
        print("=" * 60)

if __name__ == "__main__":
    main()

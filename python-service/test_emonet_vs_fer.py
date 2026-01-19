"""
EmoNet vs FER 对比测试

对比两个模型在相同图像上的表现：
1. YOLO + EmoNet (HSEmotion)
2. FER (纯 FER 模型)

输出：
- 每个模型的识别结果
- 置信度对比
- 情绪分布对比
- 性能指标对比
"""

import cv2
import time
import numpy as np
from app.emotion_engine import EmotionEngine, EmotionEngineConfig

print("=" * 80)
print("EmoNet vs FER 对比测试")
print("=" * 80)
print()

# 创建两个引擎
print("[1/4] 创建两个 EmotionEngine 实例...")
print()

# 引擎 1：YOLO + EmoNet
print("  [1.1] 创建 YOLO_EMONET 引擎...")
config_emonet = EmotionEngineConfig(
    backend_preference="YOLO_EMONET",
    debug=False,  # 关闭调试，减少输出
    smoothing_enabled=False  # 关闭平滑，观察原始结果
)
engine_emonet = EmotionEngine(config_emonet)
print("  [✓] YOLO_EMONET 引擎已创建")
print()

# 引擎 2：纯 FER
print("  [1.2] 创建 FER 引擎...")
config_fer = EmotionEngineConfig(
    backend_preference="FER",
    debug=False,
    smoothing_enabled=False
)
engine_fer = EmotionEngine(config_fer)
print("  [✓] FER 引擎已创建")
print()

# 打开摄像头
print("[2/4] 打开摄像头...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("[错误] 无法打开摄像头")
    print()
    print("💡 提示：如果摄像头被占用，请关闭其他使用摄像头的程序")
    exit(1)

print("[✓] 摄像头已打开")
print()

# 统计数据
stats = {
    "total_frames": 0,
    "emonet_success": 0,
    "fer_success": 0,
    "emonet_time": [],
    "fer_time": [],
    "emonet_confidence": [],
    "fer_confidence": [],
    "emotion_match": 0,  # 两个模型识别结果一致的次数
}

print("[3/4] 开始对比测试（按 'q' 退出，按 's' 保存当前帧对比）...")
print("-" * 80)
print()

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[警告] 无法读取帧")
            break
        
        stats["total_frames"] += 1
        
        # 测试 YOLO + EmoNet
        start_time = time.time()
        emotion_emonet, conf_emonet, scores_emonet = engine_emonet.analyze_emotion(frame)
        time_emonet = (time.time() - start_time) * 1000  # 转换为毫秒
        
        backend_emonet = engine_emonet.get_last_used_backend()
        if backend_emonet == "YOLO_EMONET":
            stats["emonet_success"] += 1
            stats["emonet_time"].append(time_emonet)
            stats["emonet_confidence"].append(conf_emonet)
        
        # 测试 FER
        start_time = time.time()
        emotion_fer, conf_fer, scores_fer = engine_fer.analyze_emotion(frame)
        time_fer = (time.time() - start_time) * 1000
        
        backend_fer = engine_fer.get_last_used_backend()
        if backend_fer == "FER":
            stats["fer_success"] += 1
            stats["fer_time"].append(time_fer)
            stats["fer_confidence"].append(conf_fer)
        
        # 统计一致性
        if emotion_emonet == emotion_fer:
            stats["emotion_match"] += 1
        
        # 显示对比结果
        display_frame = frame.copy()
        h, w = display_frame.shape[:2]
        
        # 左侧：YOLO + EmoNet
        cv2.putText(display_frame, "YOLO + EmoNet", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display_frame, f"{emotion_emonet} ({conf_emonet:.2f})", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(display_frame, f"Backend: {backend_emonet}", (10, 85), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(display_frame, f"Time: {time_emonet:.1f}ms", (10, 105), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # 右侧：FER
        cv2.putText(display_frame, "FER", (w - 200, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(display_frame, f"{emotion_fer} ({conf_fer:.2f})", (w - 200, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(display_frame, f"Backend: {backend_fer}", (w - 200, 85), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(display_frame, f"Time: {time_fer:.1f}ms", (w - 200, 105), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # 底部：统计信息
        match_rate = (stats["emotion_match"] / stats["total_frames"] * 100) if stats["total_frames"] > 0 else 0
        stats_text = f"Frames: {stats['total_frames']} | Match: {stats['emotion_match']} ({match_rate:.1f}%)"
        cv2.putText(display_frame, stats_text, (10, h - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        # 显示情绪分数对比（左右分栏）
        y_start = 130
        emotions = ["neutral", "happy", "sad", "angry", "fear", "surprised"]
        for i, emo in enumerate(emotions):
            y = y_start + i * 20
            # 左侧：EmoNet
            score_emonet = scores_emonet.get(emo, 0)
            cv2.putText(display_frame, f"{emo}: {score_emonet:.2f}", (10, y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
            # 右侧：FER
            score_fer = scores_fer.get(emo, 0)
            cv2.putText(display_frame, f"{emo}: {score_fer:.2f}", (w - 200, y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        cv2.imshow("EmoNet vs FER Comparison", display_frame)
        
        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # 保存当前帧对比
            filename = f"comparison_{stats['total_frames']}.jpg"
            cv2.imwrite(filename, display_frame)
            print(f"[保存] 已保存对比图：{filename}")

except KeyboardInterrupt:
    print("\n[信息] 用户中断")

finally:
    cap.release()
    cv2.destroyAllWindows()
    
    # 输出统计报告
    print()
    print("=" * 80)
    print("对比测试报告")
    print("=" * 80)
    print()
    
    print(f"总帧数: {stats['total_frames']}")
    print()
    
    # YOLO + EmoNet 统计
    print("【YOLO + EmoNet】")
    if stats["emonet_success"] > 0:
        avg_time = np.mean(stats["emonet_time"])
        avg_conf = np.mean(stats["emonet_confidence"])
        print(f"  成功帧数: {stats['emonet_success']} ({stats['emonet_success']/stats['total_frames']*100:.1f}%)")
        print(f"  平均推理时间: {avg_time:.2f} ms")
        print(f"  平均置信度: {avg_conf:.4f}")
        print(f"  FPS: {1000/avg_time:.1f}")
    else:
        print(f"  成功帧数: 0 (未能成功识别)")
    print()
    
    # FER 统计
    print("【FER】")
    if stats["fer_success"] > 0:
        avg_time = np.mean(stats["fer_time"])
        avg_conf = np.mean(stats["fer_confidence"])
        print(f"  成功帧数: {stats['fer_success']} ({stats['fer_success']/stats['total_frames']*100:.1f}%)")
        print(f"  平均推理时间: {avg_time:.2f} ms")
        print(f"  平均置信度: {avg_conf:.4f}")
        print(f"  FPS: {1000/avg_time:.1f}")
    else:
        print(f"  成功帧数: 0 (未能成功识别)")
    print()
    
    # 一致性统计
    print("【一致性】")
    match_rate = (stats["emotion_match"] / stats["total_frames"] * 100) if stats["total_frames"] > 0 else 0
    print(f"  情绪识别一致: {stats['emotion_match']} / {stats['total_frames']} ({match_rate:.1f}%)")
    print()
    
    # 结论
    print("=" * 80)
    print("结论")
    print("=" * 80)
    
    if stats["emonet_success"] > 0 and stats["fer_success"] > 0:
        emonet_conf = np.mean(stats["emonet_confidence"])
        fer_conf = np.mean(stats["fer_confidence"])
        emonet_time = np.mean(stats["emonet_time"])
        fer_time = np.mean(stats["fer_time"])
        
        print()
        if emonet_conf > fer_conf:
            print(f"✅ YOLO + EmoNet 置信度更高：{emonet_conf:.4f} vs {fer_conf:.4f} (+{(emonet_conf-fer_conf)*100:.1f}%)")
        else:
            print(f"⚠️  FER 置信度更高：{fer_conf:.4f} vs {emonet_conf:.4f}")
        
        if emonet_time < fer_time:
            print(f"✅ YOLO + EmoNet 速度更快：{emonet_time:.2f}ms vs {fer_time:.2f}ms")
        else:
            print(f"⚠️  FER 速度更快：{fer_time:.2f}ms vs {emonet_time:.2f}ms")
        
        print()
        print(f"💡 两个模型识别结果一致率：{match_rate:.1f}%")
        if match_rate > 80:
            print("   → 一致率很高，说明两个模型对大部分情绪判断相同")
        elif match_rate > 60:
            print("   → 一致率中等，两个模型在某些情绪上有分歧")
        else:
            print("   → 一致率较低，两个模型识别结果差异较大")
    else:
        print()
        print("⚠️  测试数据不足，无法得出结论")
        print("   建议：确保摄像头能检测到人脸，并运行更长时间")
    
    print()
    print("=" * 80)

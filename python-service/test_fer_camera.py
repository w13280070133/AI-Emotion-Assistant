"""
FER 情绪识别库测试脚本

目标：
1. 独立测试 FER 库的情绪识别能力
2. 观察 FER 返回的情绪概率分布
3. 验证 FER 在不同表情下的识别效果

使用方法：
1. 确保已安装 FER：pip install fer
2. 在虚拟环境中运行：python test_fer_camera.py
3. 对着摄像头做不同表情，观察终端输出
4. 按 'q' 键退出

输出说明：
FER 返回的 emotions 字典包含 7 种情绪：
- angry: 愤怒
- disgust: 厌恶
- fear: 恐惧
- happy: 开心
- sad: 悲伤
- surprise: 惊讶
- neutral: 中性/平静
"""

import cv2
import time
import sys

try:
    from fer.fer import FER
except ImportError:
    print("[错误] 未安装 FER 库，请先执行：pip install fer")
    sys.exit(1)


def main():
    print("=" * 60)
    print("FER 情绪识别测试脚本")
    print("=" * 60)
    print()
    
    # 1. 初始化摄像头
    print("[1/3] 正在打开摄像头...")
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("[错误] 无法打开摄像头（索引 0）")
        print("请检查：")
        print("  - 摄像头是否被其他程序占用")
        print("  - 摄像头驱动是否正常")
        return
    
    print("[成功] 摄像头已打开")
    print()
    
    # 2. 初始化 FER 检测器
    print("[2/3] 正在初始化 FER 检测器...")
    print("提示：首次运行可能需要下载模型文件，请稍候...")
    
    try:
        # 使用默认的 MTCNN 人脸检测器（更准确但稍慢）
        detector = FER(mtcnn=True)
        print("[成功] FER 检测器已初始化（使用 MTCNN 人脸检测）")
    except Exception as e:
        print(f"[警告] MTCNN 初始化失败，尝试使用默认检测器：{e}")
        try:
            detector = FER(mtcnn=False)
            print("[成功] FER 检测器已初始化（使用默认人脸检测）")
        except Exception as e2:
            print(f"[错误] FER 初始化失败：{e2}")
            cap.release()
            return
    
    print()
    
    # 3. 开始检测循环
    print("[3/3] 开始情绪检测...")
    print("-" * 60)
    print("操作说明：")
    print("  - 对着摄像头做不同表情")
    print("  - 观察终端输出的情绪概率")
    print("  - 按 'q' 键退出")
    print("-" * 60)
    print()
    
    frame_count = 0
    last_print_time = time.time()
    print_interval = 1.5  # 每 1.5 秒打印一次结果
    
    try:
        while True:
            # 读取一帧
            ret, frame = cap.read()
            
            if not ret or frame is None:
                print("[警告] 读取摄像头画面失败，跳过本帧")
                continue
            
            frame_count += 1
            current_time = time.time()
            
            # 每隔一定时间进行一次检测和打印
            if current_time - last_print_time >= print_interval:
                # 使用 FER 检测情绪
                try:
                    result = detector.detect_emotions(frame)
                    
                    if result and len(result) > 0:
                        # 取第一个检测到的人脸
                        face_data = result[0]
                        emotions = face_data.get('emotions', {})
                        
                        # 找出主情绪（概率最高的）
                        if emotions:
                            main_emotion = max(emotions, key=emotions.get)
                            main_score = emotions[main_emotion]
                            
                            print(f"[帧 {frame_count}] 检测到人脸，主情绪：{main_emotion} ({main_score:.3f})")
                            print("完整情绪分布：")
                            
                            # 按概率从高到低排序显示
                            sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
                            for emotion, score in sorted_emotions:
                                bar_length = int(score * 40)  # 可视化进度条
                                bar = "█" * bar_length + "░" * (40 - bar_length)
                                print(f"  {emotion:10s} {score:.4f} {bar}")
                            
                            print("-" * 60)
                        else:
                            print(f"[帧 {frame_count}] 检测到人脸，但未获取到情绪数据")
                            print("-" * 60)
                    else:
                        print(f"[帧 {frame_count}] 未检测到人脸")
                        print("提示：请确保面部正对摄像头，光线充足")
                        print("-" * 60)
                
                except Exception as e:
                    print(f"[错误] FER 检测失败：{e}")
                    print("-" * 60)
                
                last_print_time = current_time
            
            # 显示画面（可选，方便调试）
            cv2.imshow('FER Test - Press Q to quit', frame)
            
            # 检测按键
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                print()
                print("[退出] 用户按下 'q' 键")
                break
    
    except KeyboardInterrupt:
        print()
        print("[退出] 用户按下 Ctrl+C")
    
    finally:
        # 清理资源
        print()
        print("正在清理资源...")
        cap.release()
        cv2.destroyAllWindows()
        print("[完成] 测试结束")
        print()
        print("=" * 60)
        print("测试总结：")
        print(f"  - 总帧数：{frame_count}")
        print(f"  - 检测间隔：{print_interval} 秒")
        print("=" * 60)


if __name__ == "__main__":
    main()

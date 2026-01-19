"""
EmoNet 情绪分类器封装

使用 HSEmotion 作为底层实现
HSEmotion: High-Speed face Emotion recognition
GitHub: https://github.com/HSE-asavchenko/face-emotion-recognition
"""

import cv2
import numpy as np
import torch
from typing import Tuple, Dict, Literal, Optional

# 系统标准情绪标签
EmotionLabel = Literal["neutral", "happy", "sad", "angry", "fear", "surprised"]


class EmoNetClassifier:
    """
    EmoNet 情绪分类器
    
    使用 HSEmotion 预训练模型进行情绪识别
    输入：BGR 格式的人脸图像
    输出：系统标准 6 类情绪 + 置信度 + 分数分布
    """
    
    def __init__(
        self,
        model_name: str = "enet_b0_8_best_afew",
        device_preference: Literal["auto", "cuda", "cpu"] = "auto",
        input_size: int = 224
    ):
        """
        初始化 EmoNet 分类器
        
        参数:
            model_name: HSEmotion 模型名称
                - "enet_b0_8_best_afew": EfficientNet-B0 (8 类，AffectNet)
                - "enet_b0_8_best_vgaf": EfficientNet-B0 (8 类，VGGFace2)
                - "enet_b2_8": EfficientNet-B2 (8 类)
            device_preference: 设备偏好 ("auto" / "cuda" / "cpu")
            input_size: 输入图像尺寸（默认 224）
        """
        self.input_size = input_size
        self.model_name = model_name
        
        # 判定设备
        if device_preference == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        elif device_preference == "cuda":
            if not torch.cuda.is_available():
                print("[EmoNetClassifier] CUDA 不可用，回退到 CPU")
                self.device = torch.device("cpu")
            else:
                self.device = torch.device("cuda")
        else:
            self.device = torch.device("cpu")
        
        # 加载 HSEmotion 模型
        try:
            from hsemotion.facial_emotions import HSEmotionRecognizer
            
            self.model = HSEmotionRecognizer(model_name=model_name, device=str(self.device))
            
            print(f"[EmoNetClassifier] 模型已加载：{model_name}，设备：{self.device}")
            
        except ImportError:
            raise ImportError(
                "HSEmotion 未安装。请运行：pip install hsemotion\n"
                "GitHub: https://github.com/HSE-asavchenko/face-emotion-recognition"
            )
        except Exception as e:
            raise RuntimeError(f"[EmoNetClassifier] 模型加载失败：{e}")
        
        # HSEmotion 的 8 类情绪标签（AffectNet 数据集）
        # 顺序：Anger, Contempt, Disgust, Fear, Happiness, Neutral, Sadness, Surprise
        self.hsemotion_labels = [
            "Anger",      # 0
            "Contempt",   # 1
            "Disgust",    # 2
            "Fear",       # 3
            "Happiness",  # 4
            "Neutral",    # 5
            "Sadness",    # 6
            "Surprise"    # 7
        ]
        
        # 系统标准 6 类
        self.system_labels = ["neutral", "happy", "sad", "angry", "fear", "surprised"]
    
    def predict(self, face_bgr: np.ndarray) -> Tuple[EmotionLabel, float, Dict[str, float]]:
        """
        对单张人脸图像进行情绪识别
        
        参数:
            face_bgr: BGR 格式的人脸图像（OpenCV 格式）
        
        返回:
            (emotion, confidence, scores) 元组
            - emotion: 主情绪标签（系统 6 类之一）
            - confidence: 主情绪置信度（0-1）
            - scores: 系统 6 类情绪的概率分布（和为 1）
        """
        try:
            # 1. 预处理：BGR → RGB
            face_rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
            
            # 2. 调用 HSEmotion 预测
            # HSEmotion 返回格式：emotion_label, scores
            emotion_label, emotion_scores = self.model.predict_emotions(face_rgb, logits=False)
            
            # 3. 映射到系统 6 类
            system_scores = self._map_to_system_classes(emotion_scores)
            
            # 4. 选择主情绪
            main_emotion = max(system_scores, key=system_scores.get)  # type: ignore
            main_confidence = system_scores[main_emotion]
            
            return main_emotion, main_confidence, system_scores  # type: ignore
            
        except Exception as e:
            # 识别失败，抛出异常让上层处理
            raise RuntimeError(f"[EmoNetClassifier] 预测失败：{e}")
    
    def _map_to_system_classes(self, hsemotion_scores: np.ndarray) -> Dict[str, float]:
        """
        将 HSEmotion 的 8 类情绪映射到系统标准 6 类
        
        HSEmotion 8 类：Anger, Contempt, Disgust, Fear, Happiness, Neutral, Sadness, Surprise
        系统 6 类：neutral, happy, sad, angry, fear, surprised
        
        映射规则：
        - neutral = Neutral
        - happy = Happiness
        - sad = Sadness
        - angry = Anger + Contempt + Disgust（合并负面情绪）
        - fear = Fear
        - surprised = Surprise
        
        参数:
            hsemotion_scores: HSEmotion 返回的 8 类概率数组
        
        返回:
            系统 6 类概率字典（和为 1）
        """
        # 确保输入是 numpy 数组
        if not isinstance(hsemotion_scores, np.ndarray):
            hsemotion_scores = np.array(hsemotion_scores)
        
        # 映射到系统 6 类
        system_scores = {
            "neutral": float(hsemotion_scores[5]),      # Neutral
            "happy": float(hsemotion_scores[4]),        # Happiness
            "sad": float(hsemotion_scores[6]),          # Sadness
            "angry": float(hsemotion_scores[0] + hsemotion_scores[1] + hsemotion_scores[2]),  # Anger + Contempt + Disgust
            "fear": float(hsemotion_scores[3]),         # Fear
            "surprised": float(hsemotion_scores[7])     # Surprise
        }
        
        # 归一化（确保总和为 1）
        total = sum(system_scores.values())
        if total > 0:
            system_scores = {k: v / total for k, v in system_scores.items()}
        else:
            # 异常情况，返回均匀分布
            system_scores = {k: 1.0 / 6 for k in self.system_labels}
        
        return system_scores
    
    def get_model_info(self) -> Dict[str, str]:
        """
        获取模型信息
        
        返回:
            模型信息字典
        """
        return {
            "model_name": self.model_name,
            "device": str(self.device),
            "input_size": str(self.input_size),
            "backend": "HSEmotion",
            "classes": "8 (AffectNet) → 6 (System)"
        }


# 测试代码
if __name__ == "__main__":
    print("=" * 60)
    print("EmoNet 分类器测试")
    print("=" * 60)
    print()
    
    # 创建分类器
    try:
        classifier = EmoNetClassifier(device_preference="auto")
        
        print("[测试] 分类器已创建")
        print(f"  模型信息: {classifier.get_model_info()}")
        print()
        
        # 打开摄像头测试
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("[错误] 无法打开摄像头")
        else:
            print("[测试] 摄像头已打开，按 'q' 退出")
            print()
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 假设整个帧就是人脸（实际应该先用 YOLO 检测）
                try:
                    emotion, confidence, scores = classifier.predict(frame)
                    
                    # 显示结果
                    display_frame = frame.copy()
                    cv2.putText(display_frame, f"Emotion: {emotion} ({confidence:.2f})", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # 显示所有分数
                    y = 60
                    for emo, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
                        cv2.putText(display_frame, f"{emo}: {score:.2f}", 
                                   (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                        y += 25
                    
                    cv2.imshow("EmoNet Test", display_frame)
                    
                except Exception as e:
                    print(f"[错误] 预测失败：{e}")
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            cap.release()
            cv2.destroyAllWindows()
            
    except Exception as e:
        print(f"[错误] {e}")
        print()
        print("请确保已安装 hsemotion：")
        print("  pip install hsemotion")

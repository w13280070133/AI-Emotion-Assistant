"""
YOLO 人脸检测模块

提供基于 YOLOv8 的人脸检测功能，用于 YOLO+EmoNet 情绪识别后端。
"""

from typing import List, Dict, Any, Optional, Tuple
import cv2
import numpy as np
import torch

# 延迟导入 YOLO，避免在不使用时加载
_YOLO_AVAILABLE = False
try:
    from ultralytics import YOLO
    _YOLO_AVAILABLE = True
except ImportError:
    YOLO = None  # type: ignore


# 人脸框数据结构
FaceBox = Dict[str, Any]
# 约定键：
# - x1, y1, x2, y2: int 像素坐标
# - confidence: float 置信度
# - crop: np.ndarray BGR 子图（用于后续送入 EmoNet）


class YoloFaceDetector:
    """
    YOLO 人脸检测器
    
    职责：
    1. 加载 YOLO 模型
    2. 检测图像中的人脸
    3. 返回人脸框和裁剪后的子图
    
    使用示例：
        detector = YoloFaceDetector(model_path="yolov8n-face.pt")
        faces = detector.detect_faces(frame)
        for face in faces:
            x1, y1, x2, y2 = face["x1"], face["y1"], face["x2"], face["y2"]
            crop = face["crop"]
            confidence = face["confidence"]
    """
    
    def __init__(
        self,
        model_path: str,
        conf_threshold: float = 0.4,
        device: Optional[str] = None,
        margin_ratio: float = 0.1
    ):
        """
        初始化 YOLO 人脸检测器
        
        参数:
            model_path: YOLO 模型文件路径（如 "yolov8n-face.pt"）
            conf_threshold: 置信度阈值，低于此值的检测结果将被过滤
            device: 设备类型（"cuda" 或 "cpu"），None 时自动选择
            margin_ratio: 人脸框扩张比例（0.1 表示向外扩张 10%）
        """
        if not _YOLO_AVAILABLE:
            raise ImportError(
                "ultralytics 未安装，请执行：pip install ultralytics"
            )
        
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.margin_ratio = margin_ratio
        
        # 自动选择设备
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        # 加载模型
        try:
            self._model = YOLO(self.model_path)
            print(f"[YoloFaceDetector] 已加载模型：{model_path}，设备：{self.device}")
        except Exception as e:
            raise RuntimeError(f"YOLO 模型加载失败：{e}")
    
    def detect_faces(self, frame: np.ndarray) -> List[FaceBox]:
        """
        检测图像中的人脸
        
        参数:
            frame: OpenCV 图像帧（BGR 格式）
        
        返回:
            人脸框列表，每个元素包含：
            - x1, y1, x2, y2: 人脸框坐标
            - confidence: 置信度
            - crop: 裁剪后的人脸子图（BGR 格式）
        """
        h, w, _ = frame.shape
        
        # 调用 YOLO 检测
        try:
            results = self._model(
                frame,
                conf=self.conf_threshold,
                device=self.device,
                verbose=False  # 不打印详细日志
            )
        except Exception as e:
            print(f"[YoloFaceDetector] 检测失败：{e}")
            return []
        
        faces: List[FaceBox] = []
        
        # 检查结果
        if not results or len(results) == 0:
            return faces
        
        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return faces
        
        # 遍历所有检测框
        for box in boxes:
            # 获取坐标和置信度
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0].item())
            
            # 计算扩张后的坐标（向外扩张 margin_ratio）
            box_w = x2 - x1
            box_h = y2 - y1
            margin_w = box_w * self.margin_ratio
            margin_h = box_h * self.margin_ratio
            
            x1_expanded = x1 - margin_w
            y1_expanded = y1 - margin_h
            x2_expanded = x2 + margin_w
            y2_expanded = y2 + margin_h
            
            # 限制在图像范围内
            x1_i = max(int(x1_expanded), 0)
            y1_i = max(int(y1_expanded), 0)
            x2_i = min(int(x2_expanded), w - 1)
            y2_i = min(int(y2_expanded), h - 1)
            
            # 裁剪子图
            crop = frame[y1_i:y2_i, x1_i:x2_i].copy()
            
            # 检查裁剪是否有效
            if crop.size == 0:
                continue
            
            # 添加到结果列表
            faces.append({
                "x1": x1_i,
                "y1": y1_i,
                "x2": x2_i,
                "y2": y2_i,
                "confidence": conf,
                "crop": crop
            })
        
        return faces
    
    def get_device_info(self) -> str:
        """
        获取设备信息
        
        返回:
            设备信息字符串
        """
        if self.device == "cuda":
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
                return f"CUDA ({gpu_name})"
            else:
                return "CUDA (不可用，回退到 CPU)"
        else:
            return "CPU"

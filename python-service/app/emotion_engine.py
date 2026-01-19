"""
情绪识别引擎 - 多后端架构
YOLO_EMONET（主）、FER（备）、HAAR（兜底）
"""

import cv2
import random
from typing import Dict, Tuple, Literal, Optional
from dataclasses import dataclass

EmotionLabel = Literal["neutral", "happy", "sad", "angry", "fear", "surprised"]


@dataclass
class EmotionEngineConfig:
    """引擎配置：后端选择、模型路径、阈值等
    A-3-1 平滑配置：
    - smoothing_enabled: 是否启用平滑算法
    - smoothing_window_size: 平滑窗口大小（最近 N 帧）
    - smoothing_min_confidence: 最小置信度阈值（低于此值的结果不参与平滑）
    
    A-3-2 置信度过滤配置：
    - confidence_filter_enabled: 是否启用置信度过滤
    - min_confidence_for_state: 最小置信度阈值（低于此值标记为 low_confidence）
    """
    backend_preference: Literal["YOLO_EMONET", "FER", "HAAR"] = "FER"
    debug: bool = False
    yolo_model_path: Optional[str] = None
    yolo_conf_threshold: float = 0.4
    
    # A-3-1 平滑配置
    smoothing_enabled: bool = True
    smoothing_window_size: int = 10
    smoothing_min_confidence: float = 0.5
    
    # A-3-2 置信度过滤配置
    confidence_filter_enabled: bool = True
    min_confidence_for_state: float = 0.5


class EmotionEngine:
    """
    情绪识别引擎
    
    职责：
    1. 接收摄像头帧（frame）
    2. 返回主情绪标签、置信度和多情绪分数分布
    
    当前实现：基于 OpenCV Haar Cascade
    未来可替换：FER、DeepFace 等深度学习模型
    """
    
    def __init__(self, config: Optional[EmotionEngineConfig] = None):
        """
        初始化情绪引擎
        
        参数:
            config: 引擎配置，None 时使用默认配置
        """
        # 使用默认配置或传入的配置
        self.config = config if config is not None else EmotionEngineConfig()
        
        # 构建后端优先级顺序
        self._backend_order = self._build_backend_order()
        
        # 记录最后使用的后端（用于调试）
        self._last_used_backend = None
        
        # 初始化 YOLO 人脸检测器（延迟加载）
        self._yolo_detector = None
        
        # A-4 新增：初始化 EmoNet 模型（延迟加载）
        self._emonet = None
        
        # 初始化 FER 模型
        self._fer_detector = None
        try:
            from fer.fer import FER
            self._fer_detector = FER(mtcnn=False)  # 使用默认人脸检测器（更快）
            if self.config.debug:
                print("[EmotionEngine] FER 模型已加载")
        except Exception as e:
            if self.config.debug:
                print(f"[EmotionEngine] FER 加载失败: {e}")
        
        # 初始化 Haar Cascade（兜底方案）
        self._face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self._smile_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_smile.xml"
        )
        
        # A-3-1 平滑算法：循环队列存储最近 N 帧结果
        self._smoothing_queue = []  # 存储 (emotion, confidence) 元组
        self._smoothing_stats = {
            "total_frames": 0,
            "smoothed_frames": 0,
            "emotion_changes_before": 0,
            "emotion_changes_after": 0,
            "last_raw_emotion": None,
            "last_smoothed_emotion": None
        }
        
        print(f"[EmotionEngine] 已初始化（优先后端：{self.config.backend_preference}，后端顺序：{self._backend_order}）")
        
        # 打印平滑配置
        if self.config.smoothing_enabled:
            print(f"[EmotionEngine] 平滑已启用：窗口 {self.config.smoothing_window_size} 帧，最小置信度 {self.config.smoothing_min_confidence}")
    
    def _build_backend_order(self) -> list:
        """
        根据配置构建后端尝试顺序
        
        返回:
            后端名称列表，按优先级排序
        """
        if self.config.backend_preference == "YOLO_EMONET":
            return ["YOLO_EMONET", "FER", "HAAR"]
        elif self.config.backend_preference == "FER":
            return ["FER", "HAAR"]
        elif self.config.backend_preference == "HAAR":
            return ["HAAR"]
        else:
            # 默认回退到 FER
            return ["FER", "HAAR"]
    
    def analyze_emotion(self, frame) -> Tuple[EmotionLabel, float, Dict[str, float]]:
        """
        分析单帧图像的情绪（多后端架构，自动降级 + A-3-1 平滑）
        
        参数:
            frame: OpenCV 图像帧（BGR 格式）
        
        返回:
            (emotion, confidence, scores) 元组
            - emotion: 主情绪标签（字符串，6 类之一）
            - confidence: 主情绪置信度（0-1）
            - scores: 所有情绪的分数字典，6 个键，和≈1
        """
        # 遍历后端顺序，依次尝试
        raw_result = None
        for backend_name in self._backend_order:
            try:
                if backend_name == "YOLO_EMONET":
                    result = self._try_yolo_emonet(frame)
                elif backend_name == "FER":
                    result = self._try_fer(frame)
                elif backend_name == "HAAR":
                    result = self._try_haar(frame)
                else:
                    continue
                
                # 如果返回有效结果，记录并跳出循环
                if result is not None:
                    raw_result = result
                    # 记录实际使用的后端
                    self._last_used_backend = backend_name
                    if self.config.debug:
                        emotion, confidence, scores = result
                        print(f"[EmotionEngine] ✓ 本次使用的后端：{backend_name}，主情绪：{emotion}，置信度：{confidence:.2f}")
                    break
                
            except Exception as e:
                # 记录错误，继续尝试下一个后端
                if self.config.debug:
                    print(f"[EmotionEngine] ✗ 后端 {backend_name} 失败：{e}")
                continue
        
        # 如果所有后端都失败，使用兜底结果
        if raw_result is None:
            self._last_used_backend = "FALLBACK"
            if self.config.debug:
                print("[EmotionEngine] ✗ 所有后端失败，返回兜底 neutral")
            raw_result = self._get_fallback_result()
        
        # A-3-1 平滑处理
        if self.config.smoothing_enabled:
            smoothed_result = self._apply_smoothing(raw_result)
        else:
            smoothed_result = raw_result
        
        # A-3-2 置信度过滤（在平滑之后）
        # 注意：这里不改变返回值类型，low_confidence 信息将在 main.py 中处理
        return smoothed_result
    
    def _try_yolo_emonet(self, frame) -> Optional[Tuple[EmotionLabel, float, Dict[str, float]]]:
        """
        尝试使用 YOLO_EMONET 后端（YOLO 人脸检测 + EmoNet 情绪分类）
        
        参数:
            frame: OpenCV 图像帧（BGR 格式）
        
        返回:
            成功: (emotion, confidence, scores) 元组
            失败: None
        """
        # 延迟加载 YOLO 检测器
        if self._yolo_detector is None:
            try:
                from app.yolo_face_detector import YoloFaceDetector
                model_path = self.config.yolo_model_path or "yolov8n.pt"
                self._yolo_detector = YoloFaceDetector(
                    model_path=model_path,
                    conf_threshold=self.config.yolo_conf_threshold
                )
                if self.config.debug:
                    print(f"[EmotionEngine] YOLO 检测器已加载：{model_path}")
            except Exception as e:
                if self.config.debug:
                    print(f"[EmotionEngine] YOLO 检测器加载失败：{e}")
                return None
        
        # 检测人脸
        try:
            faces = self._yolo_detector.detect_faces(frame)
        except Exception as e:
            if self.config.debug:
                print(f"[EmotionEngine] YOLO 检测失败：{e}")
            return None
        
        # 检查是否检测到人脸
        if not faces or len(faces) == 0:
            if self.config.debug:
                print("[EmotionEngine] YOLO 未检测到人脸")
            return None
        
        # 选择置信度最高的人脸
        main_face = max(faces, key=lambda f: f["confidence"])
        face_crop = main_face["crop"]
        face_conf = main_face["confidence"]
        
        # 检查裁剪图是否有效
        if face_crop is None or face_crop.size == 0:
            if self.config.debug:
                print("[EmotionEngine] YOLO 人脸裁剪无效")
            return None
        
        if self.config.debug:
            x1, y1, x2, y2 = main_face["x1"], main_face["y1"], main_face["x2"], main_face["y2"]
            print(f"[EmotionEngine] YOLO_EMONET 使用主脸：box=({x1},{y1},{x2},{y2}), yolo_conf={face_conf:.2f}")
        
        # A-4：延迟加载 EmoNet 模型
        if self._emonet is None:
            try:
                from app.emonet_model import EmoNetClassifier
                self._emonet = EmoNetClassifier(device_preference="auto")
                if self.config.debug:
                    print(f"[EmotionEngine] EmoNet 模型已加载")
            except Exception as e:
                if self.config.debug:
                    print(f"[EmotionEngine] EmoNet 加载失败：{e}")
                return None
        
        # A-4：使用 EmoNet 对裁剪后的人脸进行情绪识别
        try:
            emotion, confidence, scores = self._emonet.predict(face_crop)
            
            # 基本校验
            if emotion not in ["neutral", "happy", "sad", "angry", "fear", "surprised"]:
                if self.config.debug:
                    print(f"[EmotionEngine] EmoNet 返回无效情绪：{emotion}")
                return None
            
            # 校验 scores
            if not all(0 <= v <= 1 for v in scores.values()):
                if self.config.debug:
                    print(f"[EmotionEngine] EmoNet scores 超出范围：{scores}")
                return None
            
            total = sum(scores.values())
            if not (0.95 <= total <= 1.05):
                if self.config.debug:
                    print(f"[EmotionEngine] EmoNet scores 总和异常：{total}")
                return None
            
            # 成功，返回结果
            if self.config.debug:
                print(f"[EmotionEngine] YOLO_EMONET 成功：emo={emotion}, conf={confidence:.2f}")
            
            return emotion, confidence, scores  # type: ignore
            
        except Exception as e:
            # EmoNet 推理失败，返回 None 降级到下一个后端
            if self.config.debug:
                print(f"[EmotionEngine] YOLO_EMONET EmoNet 推理失败，将降级到下一个后端：{e}")
            return None
    
    def _run_fer_on_crop(self, crop: any) -> Optional[Tuple[EmotionLabel, float, Dict[str, float]]]:
        """
        对裁剪后的人脸图像运行 FER
        
        参数:
            crop: 裁剪后的人脸图像（BGR 格式）
        
        返回:
            成功: (emotion, confidence, scores) 元组
            失败: None
        """
        if self._fer_detector is None:
            return None
        
        try:
            # 调用 FER 检测
            result = self._fer_detector.detect_emotions(crop)
            
            # 检查是否有结果
            if not result or len(result) == 0:
                return None
            
            # 取第一个结果（因为输入已经是裁剪后的人脸）
            face_data = result[0]
            emotions = face_data.get('emotions', {})
            
            if not emotions:
                return None
            
            # 映射 FER 7 类到系统 6 类
            return self._map_fer_to_system(emotions)
            
        except Exception as e:
            if self.config.debug:
                print(f"[EmotionEngine] FER 检测异常：{e}")
            return None
    
    def _try_fer(self, frame) -> Optional[Tuple[EmotionLabel, float, Dict[str, float]]]:
        """
        尝试使用 FER 模型进行情绪识别（完整图像）
        
        参数:
            frame: OpenCV 图像帧（BGR 格式）
        
        返回:
            成功: (emotion, confidence, scores) 元组
            失败: None
        """
        if self._fer_detector is None:
            return None
        
        try:
            # 调用 FER 检测
            result = self._fer_detector.detect_emotions(frame)
            
            # 检查是否检测到人脸
            if not result or len(result) == 0:
                return None
            
            # 取第一个检测到的人脸
            face_data = result[0]
            emotions = face_data.get('emotions', {})
            
            # 检查情绪数据是否有效
            if not emotions:
                return None
            
            # 映射 FER 7 类到系统 6 类
            return self._map_fer_to_system(emotions)
            
        except Exception as e:
            # 捕获所有 FER 异常，返回 None 触发兜底
            if self.config.debug:
                print(f"[EmotionEngine] FER 检测异常: {e}")
            return None
    
    def _map_fer_to_system(self, fer_emotions: Dict[str, float]) -> Optional[Tuple[EmotionLabel, float, Dict[str, float]]]:
        """
        将 FER 的 7 类情绪映射到系统标准 6 类
        
        参数:
            fer_emotions: FER 返回的情绪字典（7 类）
        
        返回:
            成功: (emotion, confidence, scores) 元组
            失败: None
        """
        # 1. 强制负数为 0
        fer_emotions = {k: max(v, 0.0) for k, v in fer_emotions.items()}
        
        # 2. 计算总和并归一化
        total = sum(fer_emotions.values())
        if total <= 0:
            # FER 返回无效数据
            return None
        
        fer_emotions = {k: v / total for k, v in fer_emotions.items()}
        
        # 3. 映射到系统 6 类
        # 系统情绪 angry = FER 的 angry + disgust
        # 系统情绪 surprised = FER 的 surprise
        # 其他直接取原值
        system_scores: Dict[str, float] = {
            'neutral': fer_emotions.get('neutral', 0.0),
            'happy': fer_emotions.get('happy', 0.0),
            'sad': fer_emotions.get('sad', 0.0),
            'angry': fer_emotions.get('angry', 0.0) + fer_emotions.get('disgust', 0.0),
            'fear': fer_emotions.get('fear', 0.0),
            'surprised': fer_emotions.get('surprise', 0.0)
        }
        
        # 4. 再次归一化（确保总和≈1）
        total = sum(system_scores.values())
        if total > 0:
            system_scores = {k: v / total for k, v in system_scores.items()}
        else:
            # 异常情况，返回 None
            return None
        
        # 5. 找出主情绪
        main_emotion = max(system_scores, key=system_scores.get)  # type: ignore
        main_confidence = system_scores[main_emotion]
        
        return main_emotion, main_confidence, system_scores  # type: ignore
    
    def _try_haar(self, frame) -> Optional[Tuple[EmotionLabel, float, Dict[str, float]]]:
        """
        尝试使用 Haar Cascade 进行情绪识别（只区分 happy / neutral）
        
        参数:
            frame: OpenCV 图像帧（BGR 格式）
        
        返回:
            成功: (emotion, confidence, scores) 元组
            失败（未检测到人脸）: None
        """
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 检测人脸
        faces = self._face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.3,
            minNeighbors=5,
            minSize=(60, 60),
        )
        
        # 如果没有检测到人脸，返回 None
        has_face = len(faces) > 0
        if not has_face:
            if self.config.debug:
                print("[EmotionEngine] HAAR 未检测到人脸")
            return None
        
        # 默认情绪和置信度
        emotion: EmotionLabel = "neutral"
        confidence = 0.4
        has_smile = False
        
        # 检测到人脸，进一步检测笑容
        if has_face:
            for (x, y, w, h) in faces:
                roi_gray = gray[y: y + h, x: x + w]
                smiles = self._smile_cascade.detectMultiScale(
                    roi_gray,
                    scaleFactor=1.7,
                    minNeighbors=20,
                    minSize=(25, 25),
                )
                if len(smiles) > 0:
                    has_smile = True
                    emotion = "happy"
                    confidence = 0.9
                    break
        
        # 构造系统 6 类情绪分数（Haar 只区分 happy / neutral）
        if has_smile:
            # 有笑容：happy 为主
            scores: Dict[str, float] = {
                "happy": 0.85,
                "neutral": 0.10,
                "surprised": 0.03,
                "sad": 0.01,
                "angry": 0.005,
                "fear": 0.005
            }
        else:
            # 无笑容：neutral 为主
            scores: Dict[str, float] = {
                "neutral": 0.80,
                "happy": 0.10,
                "sad": 0.04,
                "angry": 0.03,
                "fear": 0.02,
                "surprised": 0.01
            }
        
        return emotion, confidence, scores
    
    def _apply_smoothing(self, raw_result: Tuple[EmotionLabel, float, Dict[str, float]]) -> Tuple[EmotionLabel, float, Dict[str, float]]:
        """
        A-3-1 平滑算法：基于时间窗口的多数表决 + 置信度平滑
        
        参数:
            raw_result: 原始识别结果 (emotion, confidence, scores)
        
        返回:
            平滑后的结果 (smoothed_emotion, smoothed_confidence, scores)
        """
        emotion, confidence, scores = raw_result
        
        # 统计：总帧数
        self._smoothing_stats["total_frames"] += 1
        
        # 统计：原始情绪变化次数
        if self._smoothing_stats["last_raw_emotion"] is not None:
            if self._smoothing_stats["last_raw_emotion"] != emotion:
                self._smoothing_stats["emotion_changes_before"] += 1
        self._smoothing_stats["last_raw_emotion"] = emotion
        
        # 1. 判断是否满足入队条件（置信度阈值）
        if confidence >= self.config.smoothing_min_confidence:
            # 满足条件，加入队列
            self._smoothing_queue.append((emotion, confidence))
            
            # 限制队列长度
            if len(self._smoothing_queue) > self.config.smoothing_window_size:
                self._smoothing_queue.pop(0)  # 移除最旧的一条
        
        # 2. 如果队列为空，直接返回原始结果
        if len(self._smoothing_queue) == 0:
            return raw_result
        
        # 3. 多数表决：统计队列中每个情绪的出现次数
        emotion_counts = {}
        for emo, conf in self._smoothing_queue:
            emotion_counts[emo] = emotion_counts.get(emo, 0) + 1
        
        # 4. 选择出现次数最多的情绪作为平滑后的主情绪
        smoothed_emotion = max(emotion_counts, key=emotion_counts.get)  # type: ignore
        
        # 5. 计算该情绪在队列中的平均置信度
        emotion_confidences = [conf for emo, conf in self._smoothing_queue if emo == smoothed_emotion]
        smoothed_confidence = sum(emotion_confidences) / len(emotion_confidences) if emotion_confidences else confidence
        
        # 统计：平滑后情绪变化次数
        if self._smoothing_stats["last_smoothed_emotion"] is not None:
            if self._smoothing_stats["last_smoothed_emotion"] != smoothed_emotion:
                self._smoothing_stats["emotion_changes_after"] += 1
        self._smoothing_stats["last_smoothed_emotion"] = smoothed_emotion
        self._smoothing_stats["smoothed_frames"] += 1
        
        # 6. 返回平滑后的结果（scores 保持不变，因为它是多情绪分布）
        return smoothed_emotion, smoothed_confidence, scores  # type: ignore
    
    def get_smoothing_stats(self) -> dict:
        """
        获取平滑算法的统计信息
        
        返回:
            统计信息字典，包含：
            - total_frames: 总帧数
            - smoothed_frames: 参与平滑的帧数
            - emotion_changes_before: 平滑前情绪变化次数
            - emotion_changes_after: 平滑后情绪变化次数
            - queue_size: 当前队列长度
            - reduction_rate: 变化次数减少率（百分比）
        """
        stats = self._smoothing_stats.copy()
        stats["queue_size"] = len(self._smoothing_queue)
        
        # 计算变化次数减少率
        if stats["emotion_changes_before"] > 0:
            reduction = (stats["emotion_changes_before"] - stats["emotion_changes_after"]) / stats["emotion_changes_before"]
            stats["reduction_rate"] = f"{reduction * 100:.1f}%"
        else:
            stats["reduction_rate"] = "N/A"
        
        return stats
    
    def is_low_confidence(self, confidence: float) -> bool:
        """
        A-3-2 判断置信度是否过低
        
        参数:
            confidence: 置信度值（0-1）
        
        返回:
            True: 置信度过低，识别不确定
            False: 置信度正常
        """
        if not self.config.confidence_filter_enabled:
            return False
        
        return confidence < self.config.min_confidence_for_state
    
    def get_last_used_backend(self) -> Optional[str]:
        """
        获取最后一次分析使用的后端名称
        
        返回:
            后端名称（"YOLO_EMONET" / "FER" / "HAAR" / "FALLBACK" / None）
        """
        return self._last_used_backend
    
    def _get_fallback_result(self) -> Tuple[EmotionLabel, float, Dict[str, float]]:
        """
        获取兜底结果（所有后端都失败时使用）
        
        返回:
            neutral 单一情绪的结果
        """
        scores: Dict[str, float] = {
            "neutral": 1.0,
            "happy": 0.0,
            "sad": 0.0,
            "angry": 0.0,
            "fear": 0.0,
            "surprised": 0.0
        }
        return "neutral", 1.0, scores
    


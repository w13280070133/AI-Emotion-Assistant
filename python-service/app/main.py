from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
from typing import Literal, Optional, List
from dataclasses import dataclass
import threading
import time

import cv2

# 导入情绪和手势识别模块
from app.emotion_engine import EmotionEngine, EmotionEngineConfig
from app.gesture_recognizer import GestureRecognizer, GestureConfig

# MediaPipe 手势识别（可选）
try:
    import mediapipe as mp  # type: ignore
    HAS_MEDIAPIPE = True
except ImportError:
    mp = None  # type: ignore
    HAS_MEDIAPIPE = False
    print("[Gesture] MediaPipe 未安装，手势识别不可用")

# FastAPI 应用
app = FastAPI(title="EmotionAssistant Python Service", version="0.4.1")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据结构

@dataclass
class EmotionState:
    emotion: Literal["neutral", "happy", "sad", "angry", "fear", "surprised"] = "neutral"
    confidence: float = 0.0
    timestamp: str = ""
    debug_scores: dict = None  # 存储多情绪分数分布
    
    def __post_init__(self):
        if self.debug_scores is None:
            self.debug_scores = {}


@dataclass
class GestureEvent:
    gesture: Literal["SWIPE_LEFT", "SWIPE_RIGHT", "THUMBS_UP", "FIST"]
    timestamp: str


class FakeEmotionState(BaseModel):
    emotion: Literal["neutral", "happy", "sad", "angry"] = "neutral"
    confidence: float = 0.9
    timestamp: str


class EmotionStateResponse(BaseModel):
    """
    提供给 Java / 前端正式调用的情绪状态返回模型。
    """

    emotion: Literal["neutral", "happy", "sad", "angry"]
    confidence: float
    timestamp: str


class GestureEventModel(BaseModel):
    gesture: Literal["SWIPE_LEFT", "SWIPE_RIGHT", "THUMBS_UP", "FIST"]
    timestamp: str


# =========================
# 统一视觉循环：表情 + 手势
# =========================

class VisionLoop:
    """
    使用 OpenCV Haar 做简易“表情识别”，并在同一循环内调用 MediaPipe Hands 做手势识别。
    - 表情部分：neutral / happy
    - 手势部分（已实现左右滑）：
        - 向左快速移动 -> SWIPE_LEFT
        - 向右快速移动 -> SWIPE_RIGHT
      OK / OPEN_HAND 类型暂预留，将来可继续完善。
    """

    def __init__(self) -> None:
        # 情绪状态（供 /state/current 使用）
        self.state: EmotionState = EmotionState()
        # 摄像头是否工作正常（仅用于调试和 /camera/check）
        self.camera_ok: bool = False

        # 手势事件队列
        self._gesture_events: List[GestureEvent] = []
        self._gesture_lock = threading.Lock()

        # 线程控制
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # 初始化情绪引擎（多后端架构，优先 YOLO_EMONET）
        emotion_config = EmotionEngineConfig(
            backend_preference="YOLO_EMONET",
            debug=True,
            yolo_model_path="yolov8n.pt",
            yolo_conf_threshold=0.4,
            # A-3-1 平滑配置（默认启用）
            smoothing_enabled=True,
            smoothing_window_size=10,
            smoothing_min_confidence=0.5,
            # A-3-2 置信度过滤配置（默认启用）
            confidence_filter_enabled=True,
            min_confidence_for_state=0.6  # 生产推荐值：0.6（平衡准确性和灵敏度）
        )
        self._emotion_engine = EmotionEngine(emotion_config)

        # MediaPipe Hands（可选）
        if HAS_MEDIAPIPE:
            self._mp_hands = mp.solutions.hands  # type: ignore[attr-defined]
            
            # 初始化手势识别器配置
            from app.gesture_recognizer import GestureConfig
            gesture_config = GestureConfig(
                swipe_cooldown=0.5,  # 优化：更快的响应
                static_hold_frames=3,  # 优化：更快的响应
                static_cooldown=0.5,  # 优化：实现防抖
                min_detection_confidence=0.6,  # 优化：提高准确率
                min_tracking_confidence=0.6,  # 优化：提高准确率
                enable_light_detection=True,  # 启用光线检测
                min_brightness_threshold=50.0  # 最小亮度阈值
            )
            
            # 使用优化后的置信度配置
            self._hands = self._mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=gesture_config.min_detection_confidence,
                min_tracking_confidence=gesture_config.min_tracking_confidence,
            )
            
            # 初始化手势识别器
            self._gesture_recognizer = GestureRecognizer(gesture_config)
            print("[Gesture] 已启用 MediaPipe Hands 手势识别（优化版）")
            print(f"  - 检测置信度: {gesture_config.min_detection_confidence}")
            print(f"  - 追踪置信度: {gesture_config.min_tracking_confidence}")
            print(f"  - 光线检测: 启用")
        else:
            self._mp_hands = None
            self._hands = None
            self._gesture_recognizer = None
            print("[Gesture] 未启用 MediaPipe Hands，仅提供情绪识别。")
        
        # A-3-3 性能优化配置
        self._target_fps: float = 20.0  # 目标 FPS（15-25 推荐）
        self._emotion_interval_frames: int = 2  # 每 N 帧跑一次情绪识别（节流）
        self._last_emotion_result = None  # 缓存上次情绪识别结果
        
        # A-3-3 打印性能配置
        print(f"[A-3-3 性能优化] 目标 FPS: {self._target_fps}, 节流间隔: 每 {self._emotion_interval_frames} 帧")
        
        # A-3-3 性能统计
        self._perf_stats = {
            "total_frames": 0,
            "emotion_calls": 0,
            "skipped_frames": 0,
            "avg_fps": 0.0,
            "last_reset_time": time.time()
        }

    # ---------- 对外：线程控制 ----------

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        print("[VisionLoop] 视觉循环线程已启动。")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        print("[VisionLoop] 视觉循环线程已请求停止。")

    # ---------- 对外：手势事件拉取 ----------

    def pull_gesture_events(self, since: Optional[str]) -> List[GestureEvent]:
        """
        按时间过滤事件：
        - since 为空：返回所有事件（仅用于调试）
        - since 为 ISO 时间字符串：返回 timestamp > since 的事件
        """
        with self._gesture_lock:
            if since:
                return [e for e in self._gesture_events if e.timestamp > since]
            else:
                return list(self._gesture_events)

    # ---------- 内部：添加手势事件 ----------

    def _push_gesture(
        self,
        gesture: Literal["SWIPE_LEFT", "SWIPE_RIGHT", "THUMBS_UP", "FIST"],
    ) -> None:
        ts = datetime.now().isoformat()
        event = GestureEvent(gesture=gesture, timestamp=ts)
        with self._gesture_lock:
            self._gesture_events.append(event)
        print(f"[Gesture] detected={gesture}, time={ts}")

    # ---------- 内部：主循环 ----------

    def _run_loop(self) -> None:
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

        if not cap.isOpened():
            print("[VisionLoop] 无法打开摄像头 (index=0)")
            self.camera_ok = False
            return

        self.camera_ok = True
        print("[VisionLoop] 摄像头打开成功，开始表情 + 手势识别（按 Ctrl+C 停止 FastAPI）。")

        frame_count = 0
        last_stats_print_time = time.time()
        loop_start_time = time.time()  # A-3-3 FPS 计算
        
        try:
            while not self._stop_event.is_set():
                iteration_start = time.time()  # A-3-3 单次循环计时
                
                ok, frame = cap.read()
                if not ok or frame is None:
                    print("[VisionLoop] 读取摄像头画面失败。")
                    self.camera_ok = False
                    break

                frame_count += 1
                self._perf_stats["total_frames"] += 1
                
                # A-3-3 情绪识别节流：每 N 帧跑一次
                should_analyze = (frame_count % self._emotion_interval_frames == 0)
                
                if should_analyze:
                    # 1）情绪识别：使用情绪引擎（多后端架构 + A-3-1 平滑）
                    emotion, confidence, scores = self._emotion_engine.analyze_emotion(frame)
                    self._last_emotion_result = (emotion, confidence, scores)
                    self._perf_stats["emotion_calls"] += 1
                else:
                    # 重用上次结果（节流）
                    if self._last_emotion_result is not None:
                        emotion, confidence, scores = self._last_emotion_result
                    else:
                        # 首次运行，强制识别
                        emotion, confidence, scores = self._emotion_engine.analyze_emotion(frame)
                        self._last_emotion_result = (emotion, confidence, scores)
                        self._perf_stats["emotion_calls"] += 1
                    self._perf_stats["skipped_frames"] += 1
                
                ts = datetime.now().isoformat()
                self.state.emotion = emotion  # type: ignore[assignment]
                self.state.confidence = confidence
                self.state.timestamp = ts
                self.state.debug_scores = scores  # 存储多情绪分数（debug_scores 字段）

                # 情绪分析日志输出（每 10 帧打印一次，避免刷屏）
                if frame_count % 10 == 0:
                    backend = self._emotion_engine.get_last_used_backend()
                    skip_info = "" if should_analyze else " (cached)"
                    print(
                        f"[EmotionLoop] frame={frame_count}, backend={backend}, "
                        f"emotion={emotion}, confidence={confidence:.2f}{skip_info}"
                    )
                
                # A-3-1 平滑统计 + A-3-3 性能统计（每 60 秒打印一次）
                now = time.time()
                if now - last_stats_print_time >= 60.0:
                    # A-3-1 平滑统计
                    smoothing_stats = self._emotion_engine.get_smoothing_stats()
                    print(f"\n{'='*60}")
                    print(f"[A-3-1 平滑统计] 过去 60 秒:")
                    print(f"  总帧数: {smoothing_stats['total_frames']}")
                    print(f"  参与平滑帧数: {smoothing_stats['smoothed_frames']}")
                    print(f"  平滑前情绪变化: {smoothing_stats['emotion_changes_before']} 次")
                    print(f"  平滑后情绪变化: {smoothing_stats['emotion_changes_after']} 次")
                    print(f"  变化减少率: {smoothing_stats['reduction_rate']}")
                    print(f"  当前队列长度: {smoothing_stats['queue_size']}")
                    
                    # A-3-3 性能统计
                    elapsed = now - self._perf_stats["last_reset_time"]
                    avg_fps = self._perf_stats["total_frames"] / elapsed if elapsed > 0 else 0
                    emotion_rate = (self._perf_stats["emotion_calls"] / self._perf_stats["total_frames"] * 100) if self._perf_stats["total_frames"] > 0 else 0
                    
                    print(f"\n[A-3-3 性能统计] 过去 60 秒:")
                    print(f"  总帧数: {self._perf_stats['total_frames']}")
                    print(f"  情绪识别调用: {self._perf_stats['emotion_calls']} 次")
                    print(f"  跳过帧数: {self._perf_stats['skipped_frames']} 次")
                    print(f"  平均 FPS: {avg_fps:.1f}")
                    print(f"  情绪识别比例: {emotion_rate:.1f}%")
                    print(f"  目标 FPS: {self._target_fps}")
                    print(f"  节流间隔: 每 {self._emotion_interval_frames} 帧")
                    print(f"{'='*60}\n")
                    
                    # 重置统计
                    last_stats_print_time = now
                    self._perf_stats = {
                        "total_frames": 0,
                        "emotion_calls": 0,
                        "skipped_frames": 0,
                        "avg_fps": 0.0,
                        "last_reset_time": now
                    }

                # 2）手势识别：MediaPipe Hands（若可用）
                if HAS_MEDIAPIPE and self._hands is not None and self._gesture_recognizer is not None:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = self._hands.process(rgb)

                    # 使用手势识别器识别手势（传入帧用于光线检测）
                    hand_landmarks = None
                    if results.multi_hand_landmarks:
                        hand_landmarks = results.multi_hand_landmarks[0]
                    
                    gesture = self._gesture_recognizer.recognize(hand_landmarks, frame)
                    
                    if gesture is not None:
                        self._push_gesture(gesture)

                # A-3-3 FPS 控制：动态调整 sleep 时间
                iteration_elapsed = time.time() - iteration_start
                target_frame_time = 1.0 / self._target_fps
                
                if iteration_elapsed < target_frame_time:
                    sleep_time = target_frame_time - iteration_elapsed
                    time.sleep(sleep_time)
                # 如果处理时间超过目标，不 sleep（尽力而为）

        finally:
            cap.release()
            if HAS_MEDIAPIPE and self._hands is not None:
                self._hands.close()
            print("[VisionLoop] 摄像头已释放，视觉循环结束。")


# 创建全局单例
vision_loop = VisionLoop()


# =========================
# FastAPI 生命周期事件
# =========================

@app.on_event("startup")
def on_startup():
    vision_loop.start()


@app.on_event("shutdown")
def on_shutdown():
    vision_loop.stop()


# =========================
# FastAPI 路由
# =========================

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "python-ai",
        "time": datetime.now().isoformat(),
    }


@app.get("/debug/fake-state", response_model=FakeEmotionState)
def debug_fake_state():
    return FakeEmotionState(
        emotion="neutral",
        confidence=0.9,
        timestamp=datetime.now().isoformat(),
    )


@app.get("/camera/check")
def camera_check():
    if not vision_loop.camera_ok:
        raise HTTPException(
            status_code=500,
            detail="视觉循环未就绪或摄像头不可用",
        )

    return {
        "camera_ok": True,
        "timestamp": datetime.now().isoformat(),
        "message": "视觉循环已运行，摄像头工作正常",
        "current_emotion": {
            "emotion": vision_loop.state.emotion,
            "confidence": vision_loop.state.confidence,
            "timestamp": vision_loop.state.timestamp,
        },
    }


@app.get("/state/current")
def get_current_state():
    if not vision_loop.camera_ok:
        raise HTTPException(
            status_code=503,
            detail="emotion service not ready (camera or loop unavailable)",
        )

    # 简单 stub 规则生成 gesture_label 与 gesture_conf
    emotion = vision_loop.state.emotion
    confidence = vision_loop.state.confidence
    
    if emotion == "happy" and confidence >= 0.7:
        gesture_label = "thumbs_up"
        gesture_conf = 0.9
    else:
        gesture_label = "none"
        gesture_conf = 0.0

    # 从 state 中读取 debug_scores
    debug_scores = vision_loop.state.debug_scores or {}
    
    # A-3-2 判断是否为低置信度
    low_confidence = vision_loop._emotion_engine.is_low_confidence(confidence)
    
    # 判断是否未检测到人脸
    # 简化逻辑：只有 FALLBACK 后端才判定为无人脸
    # FALLBACK 表示所有后端（YOLO/FER/HAAR）都未能检测到人脸
    # 其他情况（即使置信度低）都认为检测到了人脸
    
    backend = vision_loop._emotion_engine.get_last_used_backend()
    no_face = (backend == "FALLBACK")
    
    # 调试日志：每 30 帧打印一次人脸检测状态
    if not hasattr(vision_loop, '_face_debug_count'):
        vision_loop._face_debug_count = 0
    vision_loop._face_debug_count += 1
    
    if vision_loop._face_debug_count % 30 == 0:
        print(f"[FaceDetection] backend={backend}, emotion={emotion}, "
              f"confidence={confidence:.2f}, no_face={no_face}")

    return {
        "emotion": emotion,
        "confidence": confidence,
        "timestamp": vision_loop.state.timestamp,
        "gesture": gesture_label,
        "gesture_confidence": gesture_conf,
        "debug_scores": debug_scores,  # 多情绪分数分布
        "low_confidence": low_confidence,  # A-3-2 低置信度标记
        "no_face": no_face,  # 未检测到人脸标记
        "backend": backend,  # 调试：返回使用的后端
    }


@app.get("/gesture/pull", response_model=List[GestureEventModel])
def pull_gestures(
    since: Optional[str] = Query(
        None,
        description="只返回 timestamp 大于 since 的手势事件（ISO 时间字符串）",
    )
):
    """
    手势事件拉取接口：
    - 依赖 MediaPipe；若 mediapipe 不可用，则返回 503；
    - 不再强制检查 camera_ok，避免因为短暂抖动导致 503。
    """
    if not HAS_MEDIAPIPE:
        raise HTTPException(
            status_code=503,
            detail="mediapipe not installed, gesture service unavailable",
        )

    events = vision_loop.pull_gesture_events(since)
    return [GestureEventModel(gesture=e.gesture, timestamp=e.timestamp) for e in events]


# uvicorn 启动命令：
#   uvicorn app.main:app --reload --port 9100

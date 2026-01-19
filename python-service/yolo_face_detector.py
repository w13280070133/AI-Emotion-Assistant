"""
yolo_face_detector.py

封装 YOLO 人脸检测逻辑，为 EmotionEngine 的 YOLO_EMONET 后端提供统一接口。

当前实现：
- 使用 YOLOv8n 通用模型（COCO 数据集，person 类 id=0）
- 将检测到的 person 框视为“上半身区域”，简单取上半部分作为人脸区域
- 返回主目标（置信度最高）的 bbox 和裁剪人脸图像

后续可以将权重替换为专用的人脸模型（如 yolov8n-face.pt），
只需修改 _load_model() 和 _filter_face_boxes() 即可。
"""

from typing import Optional, Tuple

import cv2
import numpy as np
import torch
from ultralytics import YOLO


# ------------------------- 模型加载与全局单例 -------------------------


_MODEL: Optional[YOLO] = None
_DEVICE: str = "cpu"


def _load_model() -> YOLO:
    """
    懒加载 YOLO 模型，只在第一次调用时真正创建。
    """
    global _MODEL, _DEVICE
    if _MODEL is not None:
        return _MODEL

    # 检查 CUDA
    if torch.cuda.is_available():
        _DEVICE = "cuda"
    else:
        _DEVICE = "cpu"

    # 这里先使用 yolov8n.pt 通用模型
    # 后续可以替换为专门的人脸检测模型权重，如 yolov8n-face.pt
    model = YOLO("yolov8n.pt")
    model.to(_DEVICE)
    _MODEL = model

    print(f"[YOLO_FACE] model loaded on device: {_DEVICE}")
    return _MODEL


# ------------------------- 核心检测函数 -------------------------


def detect_main_face(
    frame_bgr: np.ndarray,
    min_conf: float = 0.5,
) -> Tuple[Optional[Tuple[int, int, int, int]], float, Optional[np.ndarray]]:
    """
    在给定的 BGR 帧中检测“主脸”。

    参数：
        frame_bgr: OpenCV BGR 图像 (H, W, 3)
        min_conf: 置信度阈值（过滤低置信度框）

    返回：
        (bbox, score, face_crop)

        - bbox: (x1, y1, x2, y2)，如果没有检测到则为 None
        - score: 主脸置信度（无检测时为 0.0）
        - face_crop: 裁剪出的人脸 BGR 图像，如果没有检测到则为 None
    """
    model = _load_model()
    h, w, _ = frame_bgr.shape

    # YOLO 使用 RGB 输入，这里先转换一下
    img_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

    results = model.predict(
        img_rgb,
        device=_DEVICE,
        verbose=False,
        conf=min_conf,
    )

    main_box = None
    main_conf = 0.0

    for r in results:
        boxes = r.boxes
        if boxes is None:
            continue

        for box in boxes:
            cls_id = int(box.cls[0])
            conf_score = float(box.conf[0])

            # 现在使用 COCO 的 person 类（id=0）作为“候选人脸区域”
            # 后续替换人脸模型时，可直接改为 cls_id == face_class_id
            if cls_id != 0:
                continue

            if conf_score < min_conf:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()
            x1 = max(0, int(x1))
            y1 = max(0, int(y1))
            x2 = min(w - 1, int(x2))
            y2 = min(h - 1, int(y2))

            # 选择置信度最高的一个作为“主目标”
            if conf_score > main_conf:
                main_conf = conf_score
                main_box = (x1, y1, x2, y2)

    if main_box is None:
        return None, 0.0, None

    x1, y1, x2, y2 = main_box

    # 简单策略：取上半部分作为“人脸区域”
    # 后续如果换做人脸模型，可以直接用整框
    face_y2 = y1 + (y2 - y1) // 2
    face_y2 = max(face_y2, y1 + 1)  # 避免高度为 0
    face_box = (x1, y1, x2, face_y2)

    fx1, fy1, fx2, fy2 = face_box
    face_crop = frame_bgr[fy1:fy2, fx1:fx2].copy()

    return face_box, main_conf, face_crop


# ------------------------- 调试入口 -------------------------


def debug_camera_demo():
    """
    简单调试用：打开摄像头，画出检测到的“人脸框”和 FPS。
    """
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[YOLO_FACE] ERROR: cannot open camera")
        return

    frame_count = 0
    fps = 0.0
    last_time = cv2.getTickCount()
    freq = cv2.getTickFrequency()

    print("[YOLO_FACE] Press 'q' to quit demo window.")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[YOLO_FACE] WARNING: failed to read frame")
            break

        bbox, score, _ = detect_main_face(frame, min_conf=0.5)

        annotated = frame.copy()
        if bbox is not None:
            x1, y1, x2, y2 = bbox
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(
                annotated,
                f"face {score:.2f}",
                (x1, max(0, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )

        # 更新 FPS
        frame_count += 1
        if frame_count >= 10:
            now = cv2.getTickCount()
            fps = frame_count * freq / (now - last_time)
            last_time = now
            frame_count = 0

        cv2.putText(
            annotated,
            f"FPS: {fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.imshow("YOLO Face Detector Demo (press q to quit)", annotated)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    debug_camera_demo()

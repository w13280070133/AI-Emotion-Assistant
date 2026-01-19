"""
手势识别模块

基于 MediaPipe Hands 实现稳定的手势识别：
- SWIPE_LEFT：向左滑动（张开手掌）
- SWIPE_RIGHT：向右滑动（张开手掌）
- THUMBS_UP：竖起大拇指
- FIST：握拳（替代 OPEN_HAND）

设计原则：
1. 稳定性优先：使用多帧验证，避免误判
2. 防抖动：同一手势有冷却时间
3. 清晰的判定逻辑：基于关键点位置关系
4. 避免冲突：滑动用张开手掌，退出用握拳
"""

import time
from typing import Optional, Literal
from dataclasses import dataclass

GestureType = Literal["SWIPE_LEFT", "SWIPE_RIGHT", "THUMBS_UP", "FIST"]


@dataclass
class GestureConfig:
    """手势识别配置"""
    # 滑动手势
    swipe_threshold: float = 0.15  # 滑动距离阈值（归一化坐标）
    swipe_cooldown: float = 0.5    # 滑动冷却时间（秒）- 优化：从 0.8 降到 0.5，提升响应速度
    min_swipe_speed: float = 0.3   # 最小滑动速度（归一化坐标/秒）
    
    # 静态手势
    static_hold_frames: int = 3    # 静态手势需要保持的帧数 - 优化：从 5 降到 3，提升响应速度
    static_cooldown: float = 0.5   # 静态手势冷却时间（秒）- 优化：从 1.5 降到 0.5，实现防抖
    
    # MediaPipe 置信度（在 main.py 中配置）
    min_detection_confidence: float = 0.6  # 最小检测置信度 - 优化：从 0.5 提升到 0.6
    min_tracking_confidence: float = 0.6   # 最小追踪置信度 - 优化：从 0.5 提升到 0.6
    
    # 光线检测
    enable_light_detection: bool = True    # 是否启用光线检测
    min_brightness_threshold: float = 50.0 # 最小亮度阈值（0-255）


class GestureRecognizer:
    """
    手势识别器
    
    功能：
    - 识别滑动手势（SWIPE_LEFT / SWIPE_RIGHT）
    - 识别静态手势（THUMBS_UP / FIST）
    - 防抖动和误判
    - 光线检测和提示
    - 失败重试机制
    """
    
    def __init__(self, config: Optional[GestureConfig] = None):
        """
        初始化手势识别器
        
        参数:
            config: 手势识别配置
        """
        self.config = config if config is not None else GestureConfig()
        
        # 滑动手势状态
        self._hand_position_history = []  # 存储最近 N 帧的手部位置 (x, timestamp)
        self._position_history_size = 5   # 保留最近 5 帧
        self._last_swipe_time: float = 0.0
        
        # 静态手势状态
        self._static_gesture_buffer = []  # 存储最近几帧的手势识别结果
        self._last_static_gesture_time: float = 0.0
        
        # 光线检测状态
        self._low_light_warning_shown = False
        self._last_brightness_check = 0.0
        self._brightness_check_interval = 5.0  # 每 5 秒检查一次光线
        
        # 失败重试状态
        self._failed_recognition_count = 0
        self._last_failed_time = 0.0
        self._max_retry_attempts = 3
        
        print("[GestureRecognizer] 手势识别器已初始化")
        print(f"  - 滑动冷却: {self.config.swipe_cooldown}s")
        print(f"  - 静态手势保持帧数: {self.config.static_hold_frames}")
        print(f"  - 静态手势冷却: {self.config.static_cooldown}s (防抖)")
        print(f"  - 光线检测: {'启用' if self.config.enable_light_detection else '禁用'}")
    
    def recognize(self, hand_landmarks, frame=None) -> Optional[GestureType]:
        """
        识别手势
        
        参数:
            hand_landmarks: MediaPipe 手部关键点
            frame: 当前帧图像（用于光线检测，可选）
        
        返回:
            识别到的手势类型，或 None
        """
        if hand_landmarks is None:
            self._hand_position_history.clear()
            self._static_gesture_buffer.clear()
            self._failed_recognition_count += 1
            self._last_failed_time = time.time()
            return None
        
        # 光线检测（可选）
        if frame is not None and self.config.enable_light_detection:
            self._check_brightness(frame)
        
        # 1. 尝试识别滑动手势（优先级高，因为是动态的）
        swipe_gesture = self._recognize_swipe(hand_landmarks)
        if swipe_gesture is not None:
            self._failed_recognition_count = 0  # 重置失败计数
            return swipe_gesture
        
        # 2. 尝试识别静态手势
        static_gesture = self._recognize_static(hand_landmarks)
        if static_gesture is not None:
            self._failed_recognition_count = 0  # 重置失败计数
            return static_gesture
        
        return None
    
    def _check_brightness(self, frame):
        """
        检查光线亮度
        
        参数:
            frame: 当前帧图像（BGR 格式）
        """
        import cv2
        import numpy as np
        
        now = time.time()
        
        # 限制检查频率
        if now - self._last_brightness_check < self._brightness_check_interval:
            return
        
        self._last_brightness_check = now
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 计算平均亮度
        avg_brightness = np.mean(gray)
        
        # 如果亮度过低，显示警告
        if avg_brightness < self.config.min_brightness_threshold:
            if not self._low_light_warning_shown:
                print(f"[GestureRecognizer] ⚠️  光线不足！当前亮度: {avg_brightness:.1f}, 建议 > {self.config.min_brightness_threshold}")
                print("[GestureRecognizer] 提示：请改善光线条件以提高手势识别准确率")
                self._low_light_warning_shown = True
        else:
            if self._low_light_warning_shown:
                print(f"[GestureRecognizer] ✓ 光线恢复正常，当前亮度: {avg_brightness:.1f}")
                self._low_light_warning_shown = False
    
    def get_recognition_stats(self) -> dict:
        """
        获取识别统计信息
        
        返回:
            统计信息字典
        """
        return {
            "failed_count": self._failed_recognition_count,
            "last_failed_time": self._last_failed_time,
            "low_light_warning": self._low_light_warning_shown
        }
    
    def _recognize_swipe(self, hand_landmarks) -> Optional[GestureType]:
        """
        识别滑动手势（使用位置历史和累积位移 + 速度检测）
        
        参数:
            hand_landmarks: MediaPipe 手部关键点
        
        返回:
            SWIPE_LEFT / SWIPE_RIGHT / None
        """
        # 计算手部中心 x 坐标
        xs = [lm.x for lm in hand_landmarks.landmark]
        center_x = sum(xs) / len(xs)
        
        now = time.time()
        
        # 检查是否在冷却时间内
        if now - self._last_swipe_time < self.config.swipe_cooldown:
            # 即使在冷却期，也要更新位置历史
            self._hand_position_history.append((center_x, now))
            if len(self._hand_position_history) > self._position_history_size:
                self._hand_position_history.pop(0)
            return None
        
        # 将当前位置和时间加入历史
        self._hand_position_history.append((center_x, now))
        
        # 限制历史队列大小
        if len(self._hand_position_history) > self._position_history_size:
            self._hand_position_history.pop(0)
        
        # 需要至少 3 帧数据才能判断滑动
        if len(self._hand_position_history) < 3:
            return None
        
        # 提取位置和时间
        positions = [pos for pos, _ in self._hand_position_history]
        timestamps = [ts for _, ts in self._hand_position_history]
        
        # 计算累积位移（最新位置 - 最旧位置）
        total_displacement = positions[-1] - positions[0]
        
        # 计算时间跨度
        time_span = timestamps[-1] - timestamps[0]
        
        # 计算平均速度（位移 / 时间）
        if time_span > 0:
            avg_speed = abs(total_displacement) / time_span
        else:
            avg_speed = 0
        
        # 滑动手势需要满足：
        # 1. 足够的位移
        # 2. 足够的速度（区分滑动和静止）
        min_speed = self.config.min_swipe_speed  # 使用配置中的最小速度阈值
        
        # 检查是否所有中间帧都在同一方向移动（确保是连续滑动）
        is_consistent_direction = True
        for i in range(1, len(positions)):
            frame_displacement = positions[i] - positions[i-1]
            # 如果方向不一致（符号不同），则不是有效滑动
            if total_displacement > 0 and frame_displacement < -0.02:  # 向右滑但有明显回退
                is_consistent_direction = False
                break
            elif total_displacement < 0 and frame_displacement > 0.02:  # 向左滑但有明显回退
                is_consistent_direction = False
                break
        
        if not is_consistent_direction:
            return None
        
        # 向右滑动：位移 > 阈值 且 速度 > 最小速度
        if total_displacement > self.config.swipe_threshold and avg_speed > min_speed:
            self._last_swipe_time = now
            self._hand_position_history.clear()  # 清空历史，准备下次识别
            print(f"[Swipe] RIGHT detected! displacement={total_displacement:.3f}, speed={avg_speed:.2f}")
            return "SWIPE_RIGHT"
        
        # 向左滑动：位移 > 阈值 且 速度 > 最小速度
        elif total_displacement < -self.config.swipe_threshold and avg_speed > min_speed:
            self._last_swipe_time = now
            self._hand_position_history.clear()  # 清空历史，准备下次识别
            print(f"[Swipe] LEFT detected! displacement={total_displacement:.3f}, speed={avg_speed:.2f}")
            return "SWIPE_LEFT"
        
        return None
    
    def _recognize_static(self, hand_landmarks) -> Optional[GestureType]:
        """
        识别静态手势（需要多帧验证）
        
        参数:
            hand_landmarks: MediaPipe 手部关键点
        
        返回:
            THUMBS_UP / FIST / None
        """
        now = time.time()
        
        # 检查是否在冷却时间内
        if now - self._last_static_gesture_time < self.config.static_cooldown:
            return None
        
        # 识别当前帧的静态手势
        current_gesture = None
        
        # 先检查握拳（优先级更高，避免被误识别为竖大拇指）
        if self._is_fist(hand_landmarks):
            current_gesture = "FIST"
        # 再检查竖起大拇指（更特殊的手势）
        elif self._is_thumbs_up(hand_landmarks):
            current_gesture = "THUMBS_UP"
        
        # 如果没有识别到手势，清空缓冲区
        if current_gesture is None:
            self._static_gesture_buffer.clear()
            return None
        
        # 将当前手势加入缓冲区
        self._static_gesture_buffer.append(current_gesture)
        
        # 限制缓冲区大小
        if len(self._static_gesture_buffer) > self.config.static_hold_frames:
            self._static_gesture_buffer.pop(0)
        
        # 检查缓冲区是否满足条件（连续 N 帧都是同一手势）
        if len(self._static_gesture_buffer) >= self.config.static_hold_frames:
            # 检查是否所有帧都是同一手势
            if all(g == current_gesture for g in self._static_gesture_buffer):
                # 识别成功，清空缓冲区并记录时间
                self._static_gesture_buffer.clear()
                self._last_static_gesture_time = now
                print(f"[Static] {current_gesture} detected!")
                return current_gesture
        
        return None
    
    def _is_fist(self, hand_landmarks) -> bool:
        """
        判断是否为握拳手势（支持多角度）
        
        判定逻辑（改进版）：
        1. 所有手指（包括大拇指）都必须弯曲
        2. 使用距离判断而非单纯的坐标比较
        3. 手指尖必须接近手掌
        
        参数:
            hand_landmarks: MediaPipe 手部关键点
        
        返回:
            True: 是握拳
            False: 不是
        """
        landmarks = hand_landmarks.landmark
        
        wrist = landmarks[0]
        
        # 1. 检查大拇指是否弯曲（使用距离）
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]
        
        # 大拇指尖到 MCP 的距离（如果弯曲，距离会很短）
        thumb_length = ((thumb_tip.x - thumb_mcp.x) ** 2 + 
                       (thumb_tip.y - thumb_mcp.y) ** 2) ** 0.5
        
        # 大拇指必须弯曲（长度较短，稍微放宽）
        thumb_bent = thumb_length < 0.10
        
        if not thumb_bent:
            return False
        
        # 2. 检查其他四个手指是否弯曲（使用距离）
        fingers_bent = 0
        finger_tips = [8, 12, 16, 20]
        finger_mcps = [5, 9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcps):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            # 计算手指长度（指尖到 MCP 的距离）
            finger_length = ((tip.x - mcp.x) ** 2 + 
                           (tip.y - mcp.y) ** 2) ** 0.5
            
            # 如果手指长度很短，说明弯曲了（稍微放宽）
            if finger_length < 0.12:
                fingers_bent += 1
        
        # 必须所有 4 个手指都弯曲
        if fingers_bent < 4:
            return False
        
        # 3. 额外检查：所有指尖必须接近手掌中心（握拳的特征）
        # 计算手掌中心
        palm_center_x = (wrist.x + landmarks[5].x + landmarks[9].x) / 3
        palm_center_y = (wrist.y + landmarks[5].y + landmarks[9].y) / 3
        
        # 检查所有指尖到手掌中心的距离
        all_tips = [4, 8, 12, 16, 20]
        tips_close_to_palm = 0
        
        for tip_idx in all_tips:
            tip = landmarks[tip_idx]
            distance_to_palm = ((tip.x - palm_center_x) ** 2 + 
                              (tip.y - palm_center_y) ** 2) ** 0.5
            
            # 如果指尖接近手掌中心，说明握拳了（稍微放宽）
            if distance_to_palm < 0.18:
                tips_close_to_palm += 1
        
        # 至少 4 个指尖接近手掌中心
        return tips_close_to_palm >= 4
    
    def _is_thumbs_up(self, hand_landmarks) -> bool:
        """
        判断是否为竖起大拇指手势（支持多角度）
        
        判定逻辑（改进版）：
        1. 大拇指必须明显伸展（使用距离而非单纯的 y 坐标）
        2. 大拇指必须远离手掌中心
        3. 其他四个手指必须明显弯曲
        4. 大拇指方向必须与其他手指方向相反
        
        参数:
            hand_landmarks: MediaPipe 手部关键点
        
        返回:
            True: 是竖起大拇指
            False: 不是
        """
        landmarks = hand_landmarks.landmark
        
        # 关键点
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        thumb_mcp = landmarks[2]
        wrist = landmarks[0]
        index_mcp = landmarks[5]
        
        # 1. 大拇指必须明显伸展（使用欧氏距离）
        # 计算大拇指尖到 MCP 的距离
        thumb_length = ((thumb_tip.x - thumb_mcp.x) ** 2 + 
                       (thumb_tip.y - thumb_mcp.y) ** 2) ** 0.5
        
        # 计算大拇指尖到手腕的距离
        thumb_to_wrist = ((thumb_tip.x - wrist.x) ** 2 + 
                         (thumb_tip.y - wrist.y) ** 2) ** 0.5
        
        # 大拇指必须伸展（长度足够，提高阈值）
        thumb_extended = thumb_length > 0.10
        
        # 大拇指尖必须远离手腕（整体伸展，提高阈值）
        thumb_away_from_wrist = thumb_to_wrist > 0.18
        
        if not (thumb_extended and thumb_away_from_wrist):
            return False
        
        # 2. 大拇指必须远离手掌中心（横向伸展）
        # 计算手掌中心
        palm_center_x = (wrist.x + index_mcp.x) / 2
        palm_center_y = (wrist.y + index_mcp.y) / 2
        
        # 大拇指尖到手掌中心的距离
        thumb_to_palm_center = ((thumb_tip.x - palm_center_x) ** 2 + 
                               (thumb_tip.y - palm_center_y) ** 2) ** 0.5
        
        # 必须有足够的横向距离（提高阈值，避免握拳时误判）
        thumb_away_from_palm = thumb_to_palm_center > 0.15
        
        if not thumb_away_from_palm:
            return False
        
        # 3. 其他四个手指必须明显弯曲（使用距离判断）
        fingers_bent = 0
        finger_tips = [8, 12, 16, 20]
        finger_mcps = [5, 9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcps):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            # 计算手指长度（指尖到 MCP 的距离）
            finger_length = ((tip.x - mcp.x) ** 2 + 
                           (tip.y - mcp.y) ** 2) ** 0.5
            
            # 如果手指长度很短，说明弯曲了
            if finger_length < 0.10:
                fingers_bent += 1
        
        # 必须所有 4 个手指都弯曲（更严格，避免误判）
        if fingers_bent < 4:
            return False
        
        # 4. 大拇指方向必须与其他手指方向大致相反
        # 计算大拇指的方向向量（从 MCP 到 TIP）
        thumb_dir_x = thumb_tip.x - thumb_mcp.x
        thumb_dir_y = thumb_tip.y - thumb_mcp.y
        
        # 计算食指的方向向量（从 MCP 到 TIP）
        index_tip = landmarks[8]
        index_mcp_point = landmarks[5]
        index_dir_x = index_tip.x - index_mcp_point.x
        index_dir_y = index_tip.y - index_mcp_point.y
        
        # 计算点积（如果方向相反，点积应该是负数或接近 0）
        dot_product = thumb_dir_x * index_dir_x + thumb_dir_y * index_dir_y
        
        # 如果点积为正且较大，说明方向相同（不是竖起大拇指）
        if dot_product > 0.02:
            return False
        
        return True
    
    def reset(self):
        """重置手势识别器状态"""
        self._hand_position_history.clear()
        self._last_swipe_time = 0.0
        self._static_gesture_buffer.clear()
        self._last_static_gesture_time = 0.0


# 测试代码
if __name__ == "__main__":
    print("=" * 60)
    print("手势识别器测试")
    print("=" * 60)
    print()
    
    # 创建手势识别器
    recognizer = GestureRecognizer()
    
    print("[✓] 手势识别器创建成功")
    print()
    
    print("手势识别逻辑：")
    print()
    
    print("1. SWIPE_LEFT / SWIPE_RIGHT（滑动手势）")
    print("   - 张开手掌向左/右滑动")
    print("   - 阈值：0.15（归一化坐标）")
    print("   - 最小速度：0.3（归一化坐标/秒）")
    print("   - 冷却时间：0.8 秒")
    print()
    
    print("2. THUMBS_UP（竖起大拇指）")
    print("   - 大拇指向上伸展")
    print("   - 其他手指弯曲")
    print("   - 需要连续 5 帧确认")
    print("   - 冷却时间：1.5 秒")
    print()
    
    print("3. FIST（握拳）")
    print("   - 所有手指弯曲")
    print("   - 需要连续 5 帧确认")
    print("   - 冷却时间：1.5 秒")
    print()
    
    print("=" * 60)
    print("配置参数：")
    print("=" * 60)
    print(f"  滑动阈值：{recognizer.config.swipe_threshold}")
    print(f"  滑动冷却：{recognizer.config.swipe_cooldown} 秒")
    print(f"  静态手势保持帧数：{recognizer.config.static_hold_frames}")
    print(f"  静态手势冷却：{recognizer.config.static_cooldown} 秒")
    print()
    
    print("=" * 60)
    print("✅ 手势识别器测试完成")
    print("=" * 60)

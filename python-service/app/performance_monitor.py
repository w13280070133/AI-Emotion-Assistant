"""
性能监控模块

实时监控系统性能指标：
- 推理时间
- FPS
- CPU/GPU 使用率
- 内存占用
"""

import time
from collections import deque
from typing import Dict, List, Optional
import psutil

class PerformanceMonitor:
    """
    性能监控器
    
    功能：
    - 记录推理时间
    - 计算 FPS
    - 监控系统资源
    """
    
    def __init__(self, window_size: int = 100):
        """
        初始化性能监控器
        
        参数:
            window_size: 滑动窗口大小（记录最近 N 次推理）
        """
        self.window_size = window_size
        self.inference_times = deque(maxlen=window_size)
        self.start_time = time.time()
        self.total_frames = 0
        
        # 后端使用统计
        self.backend_counts = {
            "YOLO_EMONET": 0,
            "FER": 0,
            "HAAR": 0,
            "FALLBACK": 0
        }
    
    def record_inference(self, time_ms: float, backend: str):
        """
        记录一次推理
        
        参数:
            time_ms: 推理时间（毫秒）
            backend: 使用的后端
        """
        self.inference_times.append(time_ms)
        self.total_frames += 1
        
        # 统计后端使用
        if backend in self.backend_counts:
            self.backend_counts[backend] += 1
    
    def get_stats(self) -> Dict:
        """
        获取性能统计
        
        返回:
            性能统计字典
        """
        if not self.inference_times:
            return {
                "status": "no_data",
                "message": "暂无性能数据"
            }
        
        times = list(self.inference_times)
        
        # 计算推理时间统计
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        # 计算 FPS
        fps = 1000 / avg_time if avg_time > 0 else 0
        
        # 系统资源使用
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used_mb = memory.used / (1024 * 1024)
        memory_total_mb = memory.total / (1024 * 1024)
        
        # GPU 使用率（尝试获取）
        gpu_stats = self._get_gpu_stats()
        
        # 运行时间
        uptime_seconds = time.time() - self.start_time
        uptime_minutes = uptime_seconds / 60
        uptime_hours = uptime_minutes / 60
        
        # 后端使用率
        backend_usage = {}
        if self.total_frames > 0:
            for backend, count in self.backend_counts.items():
                backend_usage[backend] = {
                    "count": count,
                    "percentage": (count / self.total_frames) * 100
                }
        
        return {
            "status": "ok",
            "inference": {
                "avg_time_ms": round(avg_time, 2),
                "min_time_ms": round(min_time, 2),
                "max_time_ms": round(max_time, 2),
                "fps": round(fps, 1),
                "window_size": len(times)
            },
            "system": {
                "cpu_percent": round(cpu_percent, 1),
                "memory_percent": round(memory_percent, 1),
                "memory_used_mb": round(memory_used_mb, 1),
                "memory_total_mb": round(memory_total_mb, 1),
                **gpu_stats
            },
            "runtime": {
                "total_frames": self.total_frames,
                "uptime_seconds": round(uptime_seconds, 1),
                "uptime_minutes": round(uptime_minutes, 1),
                "uptime_hours": round(uptime_hours, 2)
            },
            "backends": backend_usage
        }
    
    def _get_gpu_stats(self) -> Dict:
        """
        获取 GPU 统计（如果可用）
        
        返回:
            GPU 统计字典
        """
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                return {
                    "gpu_available": True,
                    "gpu_name": gpu.name,
                    "gpu_load_percent": round(gpu.load * 100, 1),
                    "gpu_memory_percent": round(gpu.memoryUtil * 100, 1),
                    "gpu_memory_used_mb": round(gpu.memoryUsed, 1),
                    "gpu_memory_total_mb": round(gpu.memoryTotal, 1),
                    "gpu_temperature": round(gpu.temperature, 1) if gpu.temperature else None
                }
        except:
            pass
        
        return {
            "gpu_available": False,
            "gpu_message": "GPU 信息不可用"
        }
    
    def reset(self):
        """重置统计数据"""
        self.inference_times.clear()
        self.start_time = time.time()
        self.total_frames = 0
        self.backend_counts = {k: 0 for k in self.backend_counts}
    
    def get_summary(self) -> str:
        """
        获取性能摘要（文本格式）
        
        返回:
            性能摘要字符串
        """
        stats = self.get_stats()
        
        if stats["status"] != "ok":
            return stats["message"]
        
        inf = stats["inference"]
        sys = stats["system"]
        rt = stats["runtime"]
        
        summary = f"""
性能摘要：
  推理性能：
    - 平均推理时间：{inf['avg_time_ms']}ms
    - FPS：{inf['fps']}
    - 最小/最大时间：{inf['min_time_ms']}ms / {inf['max_time_ms']}ms
  
  系统资源：
    - CPU 使用率：{sys['cpu_percent']}%
    - 内存使用率：{sys['memory_percent']}%
    - 内存使用：{sys['memory_used_mb']}MB / {sys['memory_total_mb']}MB
  
  运行时间：
    - 总帧数：{rt['total_frames']}
    - 运行时长：{rt['uptime_minutes']:.1f} 分钟
"""
        
        if sys.get("gpu_available"):
            summary += f"""
  GPU 状态：
    - GPU 名称：{sys['gpu_name']}
    - GPU 负载：{sys['gpu_load_percent']}%
    - GPU 显存：{sys['gpu_memory_percent']}%
"""
        
        return summary.strip()


# 测试代码
if __name__ == "__main__":
    import random
    
    print("=" * 60)
    print("性能监控器测试")
    print("=" * 60)
    print()
    
    # 创建监控器
    monitor = PerformanceMonitor(window_size=10)
    
    # 模拟记录数据
    print("[测试] 模拟记录 20 次推理...")
    for i in range(20):
        # 模拟推理时间（15-25ms）
        time_ms = random.uniform(15, 25)
        # 模拟后端选择
        backend = random.choice(["YOLO_EMONET", "FER", "HAAR"])
        
        monitor.record_inference(time_ms, backend)
        time.sleep(0.01)  # 模拟间隔
    
    print("[✓] 记录完成")
    print()
    
    # 获取统计
    print("[测试] 获取性能统计...")
    stats = monitor.get_stats()
    
    print()
    print("=" * 60)
    print("性能统计结果")
    print("=" * 60)
    print()
    
    import json
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    
    print()
    print("=" * 60)
    print("性能摘要")
    print("=" * 60)
    print()
    print(monitor.get_summary())

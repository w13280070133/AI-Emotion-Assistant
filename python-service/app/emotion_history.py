"""
情绪历史记录模块

记录和管理情绪识别历史：
- 记录每次识别结果
- 提供查询和统计
- 支持导出数据
"""

from datetime import datetime, timedelta
from collections import deque
from typing import List, Dict, Optional
import json
import csv
import io

class EmotionHistory:
    """
    情绪历史记录器
    
    功能：
    - 记录情绪识别结果
    - 提供查询接口
    - 统计分析
    - 导出数据
    """
    
    def __init__(self, max_size: int = 1000):
        """
        初始化历史记录器
        
        参数:
            max_size: 最大记录数（超过后自动删除最旧的）
        """
        self.max_size = max_size
        self.records = deque(maxlen=max_size)
    
    def add_record(self, emotion: str, confidence: float, 
                   backend: str, scores: dict, low_confidence: bool = False):
        """
        添加一条记录
        
        参数:
            emotion: 情绪标签
            confidence: 置信度
            backend: 使用的后端
            scores: 所有情绪的分数
            low_confidence: 是否为低置信度
        """
        record = {
            "emotion": emotion,
            "confidence": confidence,
            "backend": backend,
            "scores": scores,
            "low_confidence": low_confidence,
            "timestamp": datetime.now().isoformat()
        }
        self.records.append(record)
    
    def get_recent(self, limit: int = 100) -> List[Dict]:
        """
        获取最近的记录
        
        参数:
            limit: 返回的记录数
        
        返回:
            记录列表
        """
        return list(self.records)[-limit:]
    
    def get_range(self, start_time: Optional[datetime] = None, 
                  end_time: Optional[datetime] = None) -> List[Dict]:
        """
        获取时间范围内的记录
        
        参数:
            start_time: 开始时间
            end_time: 结束时间
        
        返回:
            记录列表
        """
        if start_time is None:
            start_time = datetime.min
        if end_time is None:
            end_time = datetime.max
        
        result = []
        for record in self.records:
            record_time = datetime.fromisoformat(record["timestamp"])
            if start_time <= record_time <= end_time:
                result.append(record)
        
        return result
    
    def get_stats(self) -> Dict:
        """
        获取统计信息
        
        返回:
            统计信息字典
        """
        if not self.records:
            return {
                "status": "no_data",
                "message": "暂无历史数据"
            }
        
        # 情绪分布统计
        emotion_counts = {}
        for record in self.records:
            emo = record["emotion"]
            emotion_counts[emo] = emotion_counts.get(emo, 0) + 1
        
        # 后端使用统计
        backend_counts = {}
        for record in self.records:
            backend = record["backend"]
            backend_counts[backend] = backend_counts.get(backend, 0) + 1
        
        # 置信度统计
        confidences = [r["confidence"] for r in self.records]
        avg_confidence = sum(confidences) / len(confidences)
        min_confidence = min(confidences)
        max_confidence = max(confidences)
        
        # 低置信度统计
        low_conf_count = sum(1 for r in self.records if r.get("low_confidence", False))
        low_conf_rate = (low_conf_count / len(self.records)) * 100
        
        # 时间范围
        first_record = self.records[0]
        last_record = self.records[-1]
        first_time = datetime.fromisoformat(first_record["timestamp"])
        last_time = datetime.fromisoformat(last_record["timestamp"])
        duration_seconds = (last_time - first_time).total_seconds()
        
        return {
            "status": "ok",
            "total_records": len(self.records),
            "emotion_distribution": emotion_counts,
            "backend_distribution": backend_counts,
            "confidence": {
                "avg": round(avg_confidence, 4),
                "min": round(min_confidence, 4),
                "max": round(max_confidence, 4)
            },
            "low_confidence": {
                "count": low_conf_count,
                "rate_percent": round(low_conf_rate, 2)
            },
            "time_range": {
                "first": first_record["timestamp"],
                "last": last_record["timestamp"],
                "duration_seconds": round(duration_seconds, 1)
            }
        }
    
    def get_emotion_trend(self, window_size: int = 10) -> List[Dict]:
        """
        获取情绪变化趋势
        
        参数:
            window_size: 滑动窗口大小
        
        返回:
            趋势数据列表
        """
        if len(self.records) < window_size:
            return []
        
        trend = []
        records_list = list(self.records)
        
        for i in range(len(records_list) - window_size + 1):
            window = records_list[i:i+window_size]
            
            # 统计窗口内的情绪分布
            emotion_counts = {}
            for record in window:
                emo = record["emotion"]
                emotion_counts[emo] = emotion_counts.get(emo, 0) + 1
            
            # 主情绪
            main_emotion = max(emotion_counts, key=emotion_counts.get)
            
            # 平均置信度
            avg_conf = sum(r["confidence"] for r in window) / len(window)
            
            trend.append({
                "index": i,
                "timestamp": window[-1]["timestamp"],
                "main_emotion": main_emotion,
                "avg_confidence": round(avg_conf, 4),
                "distribution": emotion_counts
            })
        
        return trend
    
    def export_csv(self) -> str:
        """
        导出为 CSV 格式
        
        返回:
            CSV 字符串
        """
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        writer.writerow([
            "timestamp", 
            "emotion", 
            "confidence", 
            "backend", 
            "low_confidence",
            "neutral_score",
            "happy_score",
            "sad_score",
            "angry_score",
            "fear_score",
            "surprised_score"
        ])
        
        # 写入数据
        for record in self.records:
            scores = record["scores"]
            writer.writerow([
                record["timestamp"],
                record["emotion"],
                record["confidence"],
                record["backend"],
                record.get("low_confidence", False),
                scores.get("neutral", 0),
                scores.get("happy", 0),
                scores.get("sad", 0),
                scores.get("angry", 0),
                scores.get("fear", 0),
                scores.get("surprised", 0)
            ])
        
        return output.getvalue()
    
    def export_json(self) -> str:
        """
        导出为 JSON 格式
        
        返回:
            JSON 字符串
        """
        return json.dumps(list(self.records), indent=2, ensure_ascii=False)
    
    def clear(self):
        """清空所有记录"""
        self.records.clear()
    
    def get_summary(self) -> str:
        """
        获取历史摘要（文本格式）
        
        返回:
            历史摘要字符串
        """
        stats = self.get_stats()
        
        if stats["status"] != "ok":
            return stats["message"]
        
        # 情绪分布
        emo_dist = stats["emotion_distribution"]
        emo_dist_str = "\n    ".join([f"- {k}: {v} ({v/stats['total_records']*100:.1f}%)" 
                                      for k, v in sorted(emo_dist.items(), key=lambda x: x[1], reverse=True)])
        
        # 后端分布
        backend_dist = stats["backend_distribution"]
        backend_dist_str = "\n    ".join([f"- {k}: {v} ({v/stats['total_records']*100:.1f}%)" 
                                          for k, v in sorted(backend_dist.items(), key=lambda x: x[1], reverse=True)])
        
        conf = stats["confidence"]
        low_conf = stats["low_confidence"]
        time_range = stats["time_range"]
        
        summary = f"""
历史记录摘要：
  总记录数：{stats['total_records']}
  
  情绪分布：
    {emo_dist_str}
  
  后端使用：
    {backend_dist_str}
  
  置信度：
    - 平均：{conf['avg']:.4f}
    - 最小：{conf['min']:.4f}
    - 最大：{conf['max']:.4f}
  
  低置信度：
    - 数量：{low_conf['count']}
    - 比例：{low_conf['rate_percent']}%
  
  时间范围：
    - 开始：{time_range['first']}
    - 结束：{time_range['last']}
    - 时长：{time_range['duration_seconds']:.1f} 秒
"""
        
        return summary.strip()


# 测试代码
if __name__ == "__main__":
    import random
    import time
    
    print("=" * 60)
    print("情绪历史记录器测试")
    print("=" * 60)
    print()
    
    # 创建历史记录器
    history = EmotionHistory(max_size=100)
    
    # 模拟记录数据
    print("[测试] 模拟记录 50 条数据...")
    emotions = ["neutral", "happy", "sad", "angry", "fear", "surprised"]
    backends = ["YOLO_EMONET", "FER", "HAAR"]
    
    for i in range(50):
        emotion = random.choice(emotions)
        confidence = random.uniform(0.5, 0.95)
        backend = random.choice(backends)
        
        # 模拟分数
        scores = {emo: random.uniform(0, 0.3) for emo in emotions}
        scores[emotion] = confidence
        
        # 归一化
        total = sum(scores.values())
        scores = {k: v/total for k, v in scores.items()}
        
        low_confidence = confidence < 0.6
        
        history.add_record(emotion, confidence, backend, scores, low_confidence)
        time.sleep(0.01)  # 模拟间隔
    
    print("[✓] 记录完成")
    print()
    
    # 获取统计
    print("[测试] 获取历史统计...")
    stats = history.get_stats()
    
    print()
    print("=" * 60)
    print("历史统计结果")
    print("=" * 60)
    print()
    
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    
    print()
    print("=" * 60)
    print("历史摘要")
    print("=" * 60)
    print()
    print(history.get_summary())
    
    print()
    print("=" * 60)
    print("最近 5 条记录")
    print("=" * 60)
    print()
    
    recent = history.get_recent(5)
    for i, record in enumerate(recent, 1):
        print(f"{i}. {record['timestamp']}: {record['emotion']} ({record['confidence']:.2f}) - {record['backend']}")

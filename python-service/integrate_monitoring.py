"""
集成性能监控和历史记录到主程序

这个脚本会修改 app/main.py，添加：
1. 性能监控
2. 情绪历史记录
3. 新的 API 接口
"""

print("=" * 80)
print("集成性能监控和历史记录")
print("=" * 80)
print()

print("需要手动完成以下步骤：")
print()

print("步骤 1：在 app/main.py 顶部添加导入")
print("-" * 80)
print("""
from app.performance_monitor import PerformanceMonitor
from app.emotion_history import EmotionHistory
from fastapi.responses import Response
""")
print()

print("步骤 2：在 VisionLoop.__init__ 中添加监控器")
print("-" * 80)
print("""
# A-4 新增：性能监控和历史记录
self._performance_monitor = PerformanceMonitor(window_size=100)
self._emotion_history = EmotionHistory(max_size=1000)
print("[监控] 性能监控和历史记录已启用")
""")
print()

print("步骤 3：在 _vision_loop 中记录数据")
print("-" * 80)
print("""
# 在情绪识别后添加：
import time
start_time = time.time()
emotion, confidence, scores = self._emotion_engine.analyze_emotion(frame)
inference_time_ms = (time.time() - start_time) * 1000

# 记录性能
backend = self._emotion_engine.get_last_used_backend()
self._performance_monitor.record_inference(inference_time_ms, backend)

# 记录历史
low_confidence = self._emotion_engine.is_low_confidence(confidence)
self._emotion_history.add_record(emotion, confidence, backend, scores, low_confidence)
""")
print()

print("步骤 4：在 app/main.py 底部添加新的 API 接口")
print("-" * 80)
print("""
# =========================
# 性能监控和历史记录 API
# =========================

@app.get("/performance/stats")
def get_performance_stats():
    \"\"\"获取性能统计\"\"\"
    return vision_loop._performance_monitor.get_stats()

@app.get("/history/recent")
def get_recent_history(limit: int = 100):
    \"\"\"获取最近的情绪记录\"\"\"
    return vision_loop._emotion_history.get_recent(limit)

@app.get("/history/stats")
def get_history_stats():
    \"\"\"获取历史统计\"\"\"
    return vision_loop._emotion_history.get_stats()

@app.get("/history/export/csv")
def export_history_csv():
    \"\"\"导出历史数据为 CSV\"\"\"
    csv_data = vision_loop._emotion_history.export_csv()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=emotion_history.csv"}
    )

@app.get("/history/export/json")
def export_history_json():
    \"\"\"导出历史数据为 JSON\"\"\"
    json_data = vision_loop._emotion_history.export_json()
    return Response(
        content=json_data,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=emotion_history.json"}
    )

@app.get("/history/trend")
def get_emotion_trend(window_size: int = 10):
    \"\"\"获取情绪变化趋势\"\"\"
    return vision_loop._emotion_history.get_emotion_trend(window_size)

@app.post("/performance/reset")
def reset_performance():
    \"\"\"重置性能统计\"\"\"
    vision_loop._performance_monitor.reset()
    return {"status": "ok", "message": "性能统计已重置"}

@app.post("/history/clear")
def clear_history():
    \"\"\"清空历史记录\"\"\"
    vision_loop._emotion_history.clear()
    return {"status": "ok", "message": "历史记录已清空"}
""")
print()

print("=" * 80)
print("或者使用自动集成脚本（推荐）")
print("=" * 80)
print()

print("运行以下命令自动集成：")
print("  python integrate_monitoring_auto.py")
print()

print("=" * 80)
print("新增的 API 接口")
print("=" * 80)
print()

print("性能监控：")
print("  GET  /performance/stats     - 获取性能统计")
print("  POST /performance/reset     - 重置性能统计")
print()

print("历史记录：")
print("  GET  /history/recent        - 获取最近记录")
print("  GET  /history/stats         - 获取历史统计")
print("  GET  /history/trend         - 获取情绪趋势")
print("  GET  /history/export/csv    - 导出 CSV")
print("  GET  /history/export/json   - 导出 JSON")
print("  POST /history/clear         - 清空历史")
print()

print("=" * 80)
print("测试新接口")
print("=" * 80)
print()

print("启动服务后访问：")
print("  http://localhost:9100/docs")
print()

print("测试接口：")
print("  curl http://localhost:9100/performance/stats")
print("  curl http://localhost:9100/history/stats")
print()

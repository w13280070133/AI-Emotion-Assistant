package com.emotionassistant.backend.schedule;

import com.emotionassistant.backend.model.EmotionSnapshot;
import com.emotionassistant.backend.model.EmotionState;
import com.emotionassistant.backend.model.Suggestion;
import com.emotionassistant.backend.service.EmotionStateCalculator;
import com.emotionassistant.backend.service.EmotionSuggestionService;
import com.emotionassistant.backend.service.PythonStateService;
import com.emotionassistant.backend.ws.EmotionWebSocketHandler;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;

/**
 * 定时从 Python 服务拉取当前情绪状态，
 * 维护情绪快照窗口，计算情绪状态，生成建议，
 * 并通过 WebSocket 广播给所有前端连接。
 */
@Component
public class PythonPollScheduler {

    private final PythonStateService pythonStateService;
    private final EmotionWebSocketHandler emotionWebSocketHandler;
    private final EmotionStateCalculator emotionStateCalculator;
    private final EmotionSuggestionService emotionSuggestionService;

    // 情绪快照窗口（保留最近 5 秒的数据）
    private final LinkedList<EmotionSnapshot> emotionWindow = new LinkedList<>();
    private static final long WINDOW_DURATION_MS = 5000; // 5 秒
    
    // 计数器，用于控制日志打印频率
    private int pollCount = 0;
    
    // 记录上次拉取手势的时间戳，用于增量拉取
    private String lastGestureTimestamp = null;

    public PythonPollScheduler(PythonStateService pythonStateService,
                               EmotionWebSocketHandler emotionWebSocketHandler,
                               EmotionStateCalculator emotionStateCalculator,
                               EmotionSuggestionService emotionSuggestionService) {
        this.pythonStateService = pythonStateService;
        this.emotionWebSocketHandler = emotionWebSocketHandler;
        this.emotionStateCalculator = emotionStateCalculator;
        this.emotionSuggestionService = emotionSuggestionService;
    }

    @Scheduled(fixedRate = 1000) // 每秒执行一次
    public void pollPythonState() {
        Map<String, Object> state = pythonStateService.getCurrentState();
        if (state != null) {
            System.out.println("[PythonState] " + state);
            
            // 提取情绪数据并创建快照
            String emotion = (String) state.get("emotion");
            Object confidenceObj = state.get("confidence");
            double confidence = 0.0;
            if (confidenceObj instanceof Number) {
                confidence = ((Number) confidenceObj).doubleValue();
            }
            
            // A-3-2 提取 low_confidence 字段
            boolean lowConfidence = false;
            Object lowConfidenceObj = state.get("low_confidence");
            if (lowConfidenceObj instanceof Boolean) {
                lowConfidence = (Boolean) lowConfidenceObj;
            }
            
            // 提取 no_face 字段
            boolean noFace = false;
            Object noFaceObj = state.get("no_face");
            if (noFaceObj instanceof Boolean) {
                noFace = (Boolean) noFaceObj;
            }
            
            long timestamp = System.currentTimeMillis();
            
            EmotionSnapshot snapshot = new EmotionSnapshot(emotion, confidence, timestamp, lowConfidence, noFace);
            
            // 添加到窗口
            emotionWindow.add(snapshot);
            
            // 移除过期的快照（超过 5 秒）
            long cutoffTime = timestamp - WINDOW_DURATION_MS;
            while (!emotionWindow.isEmpty() && emotionWindow.getFirst().getTimestamp() < cutoffTime) {
                emotionWindow.removeFirst();
            }
            
            // 计算情绪状态
            EmotionState emotionState = emotionStateCalculator.calculateState(new ArrayList<>(emotionWindow));
            
            // 生成建议
            Suggestion suggestion = emotionSuggestionService.pickPrimarySuggestion(emotionState);
            
            // 打印窗口统计和建议（调试用）
            pollCount++;
            if (pollCount % 5 == 0) { // 每 5 次打印一次，避免日志过多
                emotionStateCalculator.printWindowStats(new ArrayList<>(emotionWindow));
                System.out.println("[EmotionState] 当前状态: " + emotionState.name() + " (" + emotionState.getZhText() + ")");
                System.out.println("[EmotionSuggestion] state=" + emotionState.name() + "(" + emotionState.getZhText() + "), suggestion=" + suggestion.getTitle());
            }
            
            // 将状态信息添加到消息中
            state.put("state", emotionState.name());
            state.put("stateText", emotionState.getZhText());
            
            // 将建议信息添加到消息中
            state.put("suggestionId", suggestion.getId());
            state.put("suggestionLevel", suggestion.getLevel().name());
            state.put("suggestionType", suggestion.getType().name());
            state.put("suggestionTitle", suggestion.getTitle());
            state.put("suggestionMain", suggestion.getMainText());
            state.put("suggestionSub", suggestion.getSubText());
            
            // 拉取真实手势事件
            List<Map<String, Object>> gestures = pythonStateService.getRecentGestures(lastGestureTimestamp);
            if (!gestures.isEmpty()) {
                // 获取最新的手势事件
                Map<String, Object> latestGesture = gestures.get(gestures.size() - 1);
                String gestureType = (String) latestGesture.get("gesture");
                String gestureTimestamp = (String) latestGesture.get("timestamp");
                
                // 更新状态中的手势信息（覆盖 stub 数据）
                state.put("gesture", gestureType);
                state.put("gesture_confidence", 0.95); // 真实手势的置信度
                
                // 更新时间戳
                lastGestureTimestamp = gestureTimestamp;
                
                System.out.println("[Gesture] 检测到手势: " + gestureType + " at " + gestureTimestamp);
            }
            
            // 通过 WebSocket 广播给所有连接的客户端
            emotionWebSocketHandler.broadcastState(state);
        }
    }
}

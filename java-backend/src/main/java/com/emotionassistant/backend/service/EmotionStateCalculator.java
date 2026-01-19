package com.emotionassistant.backend.service;

import com.emotionassistant.backend.model.EmotionSnapshot;
import com.emotionassistant.backend.model.EmotionState;
import org.springframework.stereotype.Service;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 情绪状态计算器
 * 基于一段时间内的情绪快照，计算当前的情绪状态
 */
@Service
public class EmotionStateCalculator {

    /**
     * 根据情绪快照窗口计算当前情绪状态
     * @param window 最近一段时间的情绪快照列表（建议 5 秒窗口）
     * @return 计算得出的情绪状态
     */
    public EmotionState calculateState(List<EmotionSnapshot> window) {
        // 兜底：窗口为空或数据太少时，返回平稳状态
        if (window == null || window.size() < 2) {
            return EmotionState.STABLE_NEUTRAL;
        }

        // 检查最近的快照
        EmotionSnapshot latestSnapshot = window.get(window.size() - 1);
        
        // 优先检查：如果未检测到人脸，返回 NO_FACE
        if (latestSnapshot.isNoFace()) {
            return EmotionState.NO_FACE;
        }
        
        // A-3-2 低置信度检查：如果最近的快照标记为低置信度，返回 UNCERTAIN
        if (latestSnapshot.isLowConfidence()) {
            return EmotionState.UNCERTAIN;
        }

        int total = window.size();
        
        // 统计各情绪的出现次数和置信度总和
        Map<String, Integer> emotionCount = new HashMap<>();
        Map<String, Double> emotionConfidenceSum = new HashMap<>();
        
        for (EmotionSnapshot snapshot : window) {
            String emotion = snapshot.getEmotion();
            emotionCount.put(emotion, emotionCount.getOrDefault(emotion, 0) + 1);
            emotionConfidenceSum.put(emotion, 
                emotionConfidenceSum.getOrDefault(emotion, 0.0) + snapshot.getConfidence());
        }

        // 计算各情绪的占比和平均置信度
        Map<String, Double> emotionRatio = new HashMap<>();
        Map<String, Double> emotionAvgConfidence = new HashMap<>();
        
        for (String emotion : emotionCount.keySet()) {
            int count = emotionCount.get(emotion);
            emotionRatio.put(emotion, (double) count / total);
            emotionAvgConfidence.put(emotion, emotionConfidenceSum.get(emotion) / count);
        }

        // 计算波动度（相邻快照情绪切换的比例）
        int switchCount = 0;
        for (int i = 1; i < window.size(); i++) {
            if (!window.get(i).getEmotion().equals(window.get(i - 1).getEmotion())) {
                switchCount++;
            }
        }
        double volatility = (double) switchCount / (total - 1);

        // 获取各情绪的占比和平均置信度
        double ratioHappy = emotionRatio.getOrDefault("happy", 0.0);
        double ratioSad = emotionRatio.getOrDefault("sad", 0.0);
        double ratioAngry = emotionRatio.getOrDefault("angry", 0.0);
        double ratioFear = emotionRatio.getOrDefault("fear", 0.0);
        
        double avgConfidenceHappy = emotionAvgConfidence.getOrDefault("happy", 0.0);
        double avgConfidenceSad = emotionAvgConfidence.getOrDefault("sad", 0.0);
        double avgConfidenceAngry = emotionAvgConfidence.getOrDefault("angry", 0.0);

        // 计算不同情绪的种类数
        int emotionTypeCount = emotionCount.size();

        // 按优先级判断情绪状态
        // 1. 波动大且情绪种类多 → VOLATILE
        if (volatility >= 0.6 && emotionTypeCount >= 3) {
            return EmotionState.VOLATILE;
        }

        // 2. 深度悲伤 → DEEP_SAD
        if (ratioSad >= 0.6 && avgConfidenceSad >= 0.6) {
            return EmotionState.DEEP_SAD;
        }

        // 3. 轻度悲伤 → MILD_SAD
        if (ratioSad >= 0.3) {
            return EmotionState.MILD_SAD;
        }

        // 4. 紧张焦虑（angry 或 fear 占比较高）→ ANGRY_TENSE
        if (ratioAngry >= 0.4 || (ratioAngry >= 0.3 && avgConfidenceAngry >= 0.6)) {
            return EmotionState.ANGRY_TENSE;
        }
        if (ratioFear >= 0.4) {
            return EmotionState.ANGRY_TENSE;
        }

        // 5. 积极愉悦 → POSITIVE
        if (ratioHappy >= 0.5 && avgConfidenceHappy >= 0.6) {
            return EmotionState.POSITIVE;
        }

        // 6. 默认 → STABLE_NEUTRAL
        return EmotionState.STABLE_NEUTRAL;
    }

    /**
     * 打印窗口统计信息（用于调试）
     */
    public void printWindowStats(List<EmotionSnapshot> window) {
        if (window == null || window.isEmpty()) {
            System.out.println("[EmotionState] 窗口为空");
            return;
        }

        Map<String, Integer> emotionCount = new HashMap<>();
        for (EmotionSnapshot snapshot : window) {
            String emotion = snapshot.getEmotion();
            emotionCount.put(emotion, emotionCount.getOrDefault(emotion, 0) + 1);
        }

        System.out.println("[EmotionState] 窗口统计 (总数=" + window.size() + "): " + emotionCount);
    }
}

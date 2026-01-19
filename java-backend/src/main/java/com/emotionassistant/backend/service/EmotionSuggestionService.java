package com.emotionassistant.backend.service;

import com.emotionassistant.backend.model.EmotionState;
import com.emotionassistant.backend.model.Suggestion;
import com.emotionassistant.backend.model.SuggestionLevel;
import com.emotionassistant.backend.model.SuggestionType;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * 情绪建议服务
 * 维护建议模板库，根据情绪状态提供建议
 */
@Service
public class EmotionSuggestionService {

    private final Map<EmotionState, List<Suggestion>> suggestionTemplates;

    public EmotionSuggestionService() {
        this.suggestionTemplates = new HashMap<>();
        initializeSuggestionTemplates();
    }

    /**
     * 初始化建议模板库
     */
    private void initializeSuggestionTemplates() {
        // STABLE_NEUTRAL（情绪平稳）
        List<Suggestion> stableNeutralSuggestions = new ArrayList<>();
        stableNeutralSuggestions.add(new Suggestion(
                "STABLE_NEUTRAL_CONTINUE",
                EmotionState.STABLE_NEUTRAL,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "状态平稳",
                "当前情绪比较稳定，可以继续专注当前任务。",
                "如果已经久坐很久，可以稍微起身活动一下。"
        ));
        suggestionTemplates.put(EmotionState.STABLE_NEUTRAL, stableNeutralSuggestions);

        // POSITIVE（积极愉悦）
        List<Suggestion> positiveSuggestions = new ArrayList<>();
        positiveSuggestions.add(new Suggestion(
                "POSITIVE_KEEP_GOING",
                EmotionState.POSITIVE,
                SuggestionLevel.GOOD,
                SuggestionType.TIP,
                "状态积极",
                "心情不错，适合处理需要专注和创造力的事情。",
                "可以尝试推进一件你一直想完成的小目标。"
        ));
        suggestionTemplates.put(EmotionState.POSITIVE, positiveSuggestions);

        // MILD_SAD（轻度低落）
        List<Suggestion> mildSadSuggestions = new ArrayList<>();
        mildSadSuggestions.add(new Suggestion(
                "MILD_SAD_TAKE_A_BREAK",
                EmotionState.MILD_SAD,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "稍微放松一下",
                "情绪略有低落，建议站起来走动 1–2 分钟，喝口水。",
                "可以回想一下今天发生的一件小的正面事情。"
        ));
        suggestionTemplates.put(EmotionState.MILD_SAD, mildSadSuggestions);

        // DEEP_SAD（明显低落）
        List<Suggestion> deepSadSuggestions = new ArrayList<>();
        deepSadSuggestions.add(new Suggestion(
                "DEEP_SAD_BREATHING_EXERCISE",
                EmotionState.DEEP_SAD,
                SuggestionLevel.WARN,
                SuggestionType.EXERCISE,
                "做一个简短的呼吸练习",
                "当前情绪偏低落，建议先暂停一下，做 30 秒深呼吸练习。",
                "若这种状态持续很久，可以考虑和信任的人聊聊感受。"
        ));
        suggestionTemplates.put(EmotionState.DEEP_SAD, deepSadSuggestions);

        // ANGRY_TENSE（紧张/易怒）
        List<Suggestion> angryTenseSuggestions = new ArrayList<>();
        angryTenseSuggestions.add(new Suggestion(
                "ANGRY_TENSE_SLOW_DOWN",
                EmotionState.ANGRY_TENSE,
                SuggestionLevel.WARN,
                SuggestionType.EXERCISE,
                "放慢一下节奏",
                "检测到紧张/易怒，建议先停下来，做几次缓慢的深呼吸。",
                "可以暂时离开当前环境 1–2 分钟，再回来继续。"
        ));
        suggestionTemplates.put(EmotionState.ANGRY_TENSE, angryTenseSuggestions);

        // VOLATILE（情绪波动大）
        List<Suggestion> volatileSuggestions = new ArrayList<>();
        volatileSuggestions.add(new Suggestion(
                "VOLATILE_BUFFER_TIME",
                EmotionState.VOLATILE,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "情绪变化偏快",
                "最近几秒情绪变化较快，建议给自己一个短暂的缓冲时间。",
                "可以暂时减少外部刺激，比如关闭多余的提醒。"
        ));
        suggestionTemplates.put(EmotionState.VOLATILE, volatileSuggestions);

        // NO_FACE（未检测到人脸）
        List<Suggestion> noFaceSuggestions = new ArrayList<>();
        noFaceSuggestions.add(new Suggestion(
                "NO_FACE_ADJUST_POSITION",
                EmotionState.NO_FACE,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "未检测到人脸",
                "摄像头未检测到人脸，请确保您在摄像头前。",
                "建议调整坐姿、正对摄像头，并确保光线充足。"
        ));
        suggestionTemplates.put(EmotionState.NO_FACE, noFaceSuggestions);
        
        // UNCERTAIN（识别不确定）- A-3-2
        List<Suggestion> uncertainSuggestions = new ArrayList<>();
        uncertainSuggestions.add(new Suggestion(
                "UNCERTAIN_ADJUST_ENVIRONMENT",
                EmotionState.UNCERTAIN,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "识别不太确定",
                "当前情绪识别置信度较低，可能是光线不足或角度不佳。",
                "建议调整光线、正对摄像头，或稍微调整坐姿。"
        ));
        suggestionTemplates.put(EmotionState.UNCERTAIN, uncertainSuggestions);
    }

    /**
     * 获取指定情绪状态的所有建议
     */
    public List<Suggestion> getSuggestionsForState(EmotionState state) {
        return suggestionTemplates.getOrDefault(state, Collections.emptyList());
    }

    /**
     * 为指定情绪状态选择主建议
     * 当前实现：返回第一个建议；若无配置则返回默认建议
     */
    public Suggestion pickPrimarySuggestion(EmotionState state) {
        List<Suggestion> suggestions = getSuggestionsForState(state);
        
        if (!suggestions.isEmpty()) {
            return suggestions.get(0);
        }
        
        // 默认建议（兜底）
        return new Suggestion(
                "DEFAULT_TIP",
                state,
                SuggestionLevel.INFO,
                SuggestionType.TIP,
                "保持关注",
                "系统正在监测您的情绪状态。",
                "如有需要，可以随时查看建议或进行放松练习。"
        );
    }
}

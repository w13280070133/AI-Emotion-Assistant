package com.emotionassistant.backend.model;

/**
 * 情绪状态枚举
 * 基于一段时间内的情绪快照（主情绪占比、置信度、波动度）计算得出
 */
public enum EmotionState {
    STABLE_NEUTRAL("情绪平稳"),
    POSITIVE("积极愉悦"),
    MILD_SAD("轻度低落"),
    DEEP_SAD("明显低落"),
    ANGRY_TENSE("紧张焦虑"),
    VOLATILE("情绪波动"),
    NO_FACE("未检测到人脸"),  // 无人脸状态
    UNCERTAIN("识别不确定");  // A-3-2 低置信度状态

    private final String zhText;

    EmotionState(String zhText) {
        this.zhText = zhText;
    }

    public String getZhText() {
        return zhText;
    }
}

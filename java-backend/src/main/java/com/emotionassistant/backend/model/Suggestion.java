package com.emotionassistant.backend.model;

/**
 * 建议模型类
 * 包含建议的完整信息
 */
public class Suggestion {
    private String id;                  // 建议唯一标识，如 "MILD_SAD_TAKE_A_BREAK"
    private EmotionState state;         // 关联的情绪状态
    private SuggestionLevel level;      // INFO / GOOD / WARN
    private SuggestionType type;        // TIP / EXERCISE
    private String title;               // 标题，如 "稍微放松一下"
    private String mainText;            // 主体建议文本
    private String subText;             // 可选补充说明

    public Suggestion() {
    }

    public Suggestion(String id, EmotionState state, SuggestionLevel level, 
                     SuggestionType type, String title, String mainText, String subText) {
        this.id = id;
        this.state = state;
        this.level = level;
        this.type = type;
        this.title = title;
        this.mainText = mainText;
        this.subText = subText;
    }

    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public EmotionState getState() {
        return state;
    }

    public void setState(EmotionState state) {
        this.state = state;
    }

    public SuggestionLevel getLevel() {
        return level;
    }

    public void setLevel(SuggestionLevel level) {
        this.level = level;
    }

    public SuggestionType getType() {
        return type;
    }

    public void setType(SuggestionType type) {
        this.type = type;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getMainText() {
        return mainText;
    }

    public void setMainText(String mainText) {
        this.mainText = mainText;
    }

    public String getSubText() {
        return subText;
    }

    public void setSubText(String subText) {
        this.subText = subText;
    }

    @Override
    public String toString() {
        return "Suggestion{" +
                "id='" + id + '\'' +
                ", state=" + state +
                ", level=" + level +
                ", type=" + type +
                ", title='" + title + '\'' +
                '}';
    }
}

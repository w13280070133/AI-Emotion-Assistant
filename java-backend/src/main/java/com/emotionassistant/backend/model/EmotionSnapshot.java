package com.emotionassistant.backend.model;

/**
 * 情绪快照
 * 记录某一时刻的情绪识别结果
 */
public class EmotionSnapshot {
    private String emotion;      // "neutral"/"happy"/"sad"/"angry"/"fear"/"surprised"
    private double confidence;   // 0.0 - 1.0
    private long timestamp;      // System.currentTimeMillis()
    private boolean lowConfidence;  // A-3-2 低置信度标记
    private boolean noFace;      // 未检测到人脸标记

    public EmotionSnapshot() {
    }

    public EmotionSnapshot(String emotion, double confidence, long timestamp) {
        this.emotion = emotion;
        this.confidence = confidence;
        this.timestamp = timestamp;
        this.lowConfidence = false;  // 默认为 false
        this.noFace = false;  // 默认为 false
    }
    
    public EmotionSnapshot(String emotion, double confidence, long timestamp, boolean lowConfidence) {
        this.emotion = emotion;
        this.confidence = confidence;
        this.timestamp = timestamp;
        this.lowConfidence = lowConfidence;
        this.noFace = false;  // 默认为 false
    }
    
    public EmotionSnapshot(String emotion, double confidence, long timestamp, boolean lowConfidence, boolean noFace) {
        this.emotion = emotion;
        this.confidence = confidence;
        this.timestamp = timestamp;
        this.lowConfidence = lowConfidence;
        this.noFace = noFace;
    }

    public String getEmotion() {
        return emotion;
    }

    public void setEmotion(String emotion) {
        this.emotion = emotion;
    }

    public double getConfidence() {
        return confidence;
    }

    public void setConfidence(double confidence) {
        this.confidence = confidence;
    }

    public long getTimestamp() {
        return timestamp;
    }

    public void setTimestamp(long timestamp) {
        this.timestamp = timestamp;
    }

    public boolean isLowConfidence() {
        return lowConfidence;
    }

    public void setLowConfidence(boolean lowConfidence) {
        this.lowConfidence = lowConfidence;
    }

    public boolean isNoFace() {
        return noFace;
    }

    public void setNoFace(boolean noFace) {
        this.noFace = noFace;
    }

    @Override
    public String toString() {
        return "EmotionSnapshot{" +
                "emotion='" + emotion + '\'' +
                ", confidence=" + confidence +
                ", timestamp=" + timestamp +
                ", lowConfidence=" + lowConfidence +
                ", noFace=" + noFace +
                '}';
    }
}

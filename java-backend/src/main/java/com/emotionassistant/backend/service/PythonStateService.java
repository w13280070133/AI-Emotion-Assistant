package com.emotionassistant.backend.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

@Service
public class PythonStateService {

    private final RestTemplate restTemplate = new RestTemplate();

    @Value("${python.base-url}")
    private String pythonBaseUrl;

    /**
     * 获取最近的手势事件
     */
    public List<Map<String, Object>> getRecentGestures(String since) {
        try {
            String url = pythonBaseUrl + "/gesture/pull";
            if (since != null && !since.isEmpty()) {
                url += "?since=" + since;
            }
            
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> result = restTemplate.getForObject(url, List.class);
            return result != null ? result : new ArrayList<>();
        } catch (Exception e) {
            System.err.println("[PythonStateService] 获取手势事件失败: " + e.getMessage());
            return new ArrayList<>();
        }
    }
    
    public Map<String, Object> getCurrentState() {
        try {
            String url = pythonBaseUrl + "/state/current";
            Map<String, Object> result = restTemplate.getForObject(url, Map.class);
            return result;
        } catch (Exception e) {
            System.err.println("[PythonState] 调用失败: " + e.getMessage());
            return null;
        }
    }
}

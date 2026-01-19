package com.emotionassistant.backend.ws;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import java.io.IOException;
import java.util.Collections;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * WebSocket 处理器：
 * - 维护所有已连接的会话
 * - 提供 broadcastState(...) 方法给定时任务调用
 *   用于把最新情绪状态推送给所有前端。
 */
@Component
public class EmotionWebSocketHandler extends TextWebSocketHandler {

    private final Set<WebSocketSession> sessions =
            Collections.newSetFromMap(new ConcurrentHashMap<>());

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    public void afterConnectionEstablished(WebSocketSession session) {
        sessions.add(session);
        System.out.println("[WebSocket] 客户端已连接: " + session.getId());
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
        sessions.remove(session);
        System.out.println("[WebSocket] 客户端断开: " + session.getId());
    }

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) {
        // 当前阶段不处理客户端发送的内容，可作为心跳占位。
        System.out.println("[WebSocket] 收到客户端消息: " + message.getPayload());
    }

    /**
     * 向所有已连接客户端广播最新情绪状态（JSON 格式）。
     */
    public void broadcastState(Map<String, Object> state) {
        if (state == null || sessions.isEmpty()) {
            return;
        }
        try {
            String json = objectMapper.writeValueAsString(state);
            TextMessage msg = new TextMessage(json);
            for (WebSocketSession session : sessions) {
                if (session.isOpen()) {
                    session.sendMessage(msg);
                }
            }
        } catch (IOException e) {
            System.err.println("[WebSocket] 广播情绪状态失败: " + e.getMessage());
        }
    }
}

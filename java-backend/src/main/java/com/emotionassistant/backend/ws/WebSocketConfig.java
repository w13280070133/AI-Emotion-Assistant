package com.emotionassistant.backend.ws;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;

/**
 * WebSocket 配置：
 * - 将 EmotionWebSocketHandler 映射到 /ws/emotion 路径。
 * - 允许任何来源连接（开发阶段）。
 */
@Configuration
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {

    private final EmotionWebSocketHandler emotionWebSocketHandler;

    public WebSocketConfig(EmotionWebSocketHandler emotionWebSocketHandler) {
        this.emotionWebSocketHandler = emotionWebSocketHandler;
    }

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(emotionWebSocketHandler, "/ws/emotion")
                .setAllowedOrigins("*");
    }
}

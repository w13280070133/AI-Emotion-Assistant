import { defineConfig } from "vite"
import vue from "@vitejs/plugin-vue"

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:9200",
        changeOrigin: true
      },
      "/ws": {
        target: "ws://localhost:9200",
        ws: true,
        changeOrigin: true
      }
    }
  }
})

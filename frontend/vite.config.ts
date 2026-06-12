/**
 * Vite 构建配置
 *
 * 配置 React 插件、Tailwind CSS 插件和开发服务器代理规则。
 * 开发时前端运行在端口 5173，API 请求通过代理转发到后端 11259 端口。
 */

import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'        // React 支持（含 HMR 热更新）
import tailwindcss from '@tailwindcss/vite'      // Tailwind CSS v4 支持

// https://vite.dev/config/
export default defineConfig({
  // 插件配置
  plugins: [
    react(),         // React 编译和 HMR
    tailwindcss(),   // Tailwind CSS 工具类
  ],

  // 开发服务器配置
  server: {
    port: 5173,      // 开发服务器端口
    proxy: {
      // 将以 /api 开头的请求代理到后端 FastAPI 服务
      '/api': {
        target: 'http://127.0.0.1:11259',  // 后端地址
        changeOrigin: true,                  // 修改请求源地址
      }
    }
  }
})

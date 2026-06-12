/**
 * 应用入口文件
 *
 * 负责初始化 React 应用，挂载根组件到 DOM。
 * 使用 React 18 的 createRoot API 启动 Concurrent Mode。
 */

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'   // 导入全局样式
import App from './App.tsx'

// 将根组件 <App /> 挂载到 id 为 "root" 的 DOM 节点上
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

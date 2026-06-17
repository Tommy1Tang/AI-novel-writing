/**
 * 系统设置页面
 *
 * 提供系统配置的管理界面，包括三个标签页：
 * 1. API 配置：LLM 提供商、API Key、地址、模型
 * 2. Prompt 配置：系统提示词、章节生成提示词、信息提取提示词
 * 3. 生成参数：温度、最大 token 数、Top P
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 清晰的标签页导航，易于切换
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { settingsApi } from '../api';
import api from '../api';

/**
 * LLM 提供商选项列表
 */
const PROVIDER_OPTIONS = [
  { label: 'DeepSeek', value: 'deepseek' },
  { label: 'OpenAI', value: 'openai' },
  { label: '自定义', value: 'custom' },
];

/**
 * 各提供商的默认配置
 */
const PROVIDER_DEFAULTS: Record<string, { base_url: string; model: string }> = {
  deepseek: { base_url: 'https://api.deepseek.com', model: 'deepseek-chat' },
  openai: { base_url: 'https://api.openai.com/v1', model: 'gpt-4' },
  custom: { base_url: '', model: '' },
};

export default function SettingsPage() {
  const navigate = useNavigate();

  // 加载和保存状态
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<'success' | 'fail' | null>(null);

  // 当前激活的标签页
  const [activeTab, setActiveTab] = useState('api');

  // API 配置状态
  const [apiConfig, setApiConfig] = useState({
    provider: 'deepseek',
    api_key: '',
    base_url: 'https://api.deepseek.com',
    model: 'deepseek-chat',
  });

  // Prompt 配置状态
  const [promptConfig, setPromptConfig] = useState({
    system_prompt: '',
  });

  // 生成参数状态
  const [paramsConfig, setParamsConfig] = useState({
    temperature: 0.7,
    max_tokens: 4096,
    top_p: 1.0,
  });

  // 已删除故事列表
  const [deletedStories, setDeletedStories] = useState<any[]>([]);
  const [loadingDeleted, setLoadingDeleted] = useState(false);

  /**
   * 页面加载时获取所有设置
   */
  useEffect(() => {
    const load = async () => {
      try {
        const [api, prompt, params] = await Promise.all([
          settingsApi.getApiSettings(),
          settingsApi.getPromptSettings(),
          settingsApi.getGenerationParams(),
        ]);
        setApiConfig(api);
        setPromptConfig(prompt);
        setParamsConfig(params);
      } catch {
        console.error('加载设置失败');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  /**
   * 提供商变更处理
   */
  const handleProviderChange = useCallback((provider: string) => {
    const defaults = PROVIDER_DEFAULTS[provider];
    if (defaults) {
      setApiConfig(prev => ({
        ...prev,
        provider,
        base_url: defaults.base_url,
        model: defaults.model,
      }));
    }
    setTestResult(null);
  }, []);

  /**
   * 保存 API 设置
   */
  const handleSaveApi = async () => {
    setSaving(true);
    try {
      await settingsApi.updateApiSettings(apiConfig);
    } catch {
      console.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  /**
   * 保存 Prompt 设置
   */
  const handleSavePrompt = async () => {
    setSaving(true);
    try {
      await settingsApi.updatePromptSettings(promptConfig);
    } catch {
      console.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  /**
   * 保存生成参数
   */
  const handleSaveParams = async () => {
    setSaving(true);
    try {
      await settingsApi.updateGenerationParams(paramsConfig);
    } catch {
      console.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  /**
   * 测试 API 连接
   */
  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      // 先保存配置
      await settingsApi.updateApiSettings(apiConfig);
      // 测试连接
      const result = await settingsApi.testApiConnection();
      setTestResult(result.success || result.status === 'ok' ? 'success' : 'fail');
    } catch {
      setTestResult('fail');
    } finally {
      setTesting(false);
    }
  };

  /**
   * 获取已删除故事列表
   */
  const fetchDeletedStories = async () => {
    setLoadingDeleted(true);
    try {
      const response = await api.get('/stories/deleted');
      setDeletedStories(response.data);
    } catch {
      console.error('获取已删除故事失败');
    } finally {
      setLoadingDeleted(false);
    }
  };

  /**
   * 物理删除故事
   */
  const handlePhysicalDelete = async (storyId: string, storyName: string) => {
    if (!window.confirm(`确定要永久删除故事「${storyName}」吗？此操作不可恢复！`)) {
      return;
    }
    try {
      await api.delete(`/stories/${storyId}/physical`);
      // 刷新列表
      fetchDeletedStories();
    } catch {
      console.error('物理删除失败');
    }
  };

  // 标签页配置
  const tabs = [
    { key: 'api', label: 'API 配置', icon: 'M13 10V3L4 14h7v7l9-11h-7z' },
    { key: 'prompt', label: 'Prompt 配置', icon: 'M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z' },
    { key: 'params', label: '生成参数', icon: 'M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4' },
    { key: 'data', label: '数据管理', icon: 'M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4' },
  ];

  if (loading) {
    return (
      <div 
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: 'var(--color-bg-secondary)' }}
      >
        <div className="spinner-lg"></div>
      </div>
    );
  }

  return (
    <div 
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* 顶部栏 */}
      <header 
        className="sticky top-0 z-10 backdrop-blur-md"
        style={{ 
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          borderBottom: '1px solid var(--color-border)',
          boxShadow: 'var(--shadow-sm)'
        }}
      >
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="btn btn-ghost btn-sm"
            style={{ 
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-secondary)'
            }}
          >
            <svg 
              className="w-5 h-5" 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
              />
            </svg>
            返回
          </button>
          <div 
            className="flex-1 min-w-0"
            style={{ 
              paddingLeft: 'var(--space-4)',
              borderLeft: '1px solid var(--color-border)'
            }}
          >
            <h1 
              style={{ 
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-gray-800)',
                margin: 0,
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)'
              }}
            >
              <svg 
                className="w-6 h-6" 
                style={{ color: 'var(--color-gray-600)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
                />
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                />
              </svg>
              系统设置
            </h1>
            <p 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0'
              }}
            >
              配置 API 连接、Prompt 模板和生成参数
            </p>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-4xl mx-auto px-6 py-6">
        {/* 标签页导航 */}
        <div 
          className="flex gap-2 mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => {
                setActiveTab(tab.key);
                if (tab.key === 'data') {
                  fetchDeletedStories();
                }
              }}
              className="btn btn-md"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                backgroundColor: activeTab === tab.key ? 'var(--color-primary)' : 'var(--color-bg)',
                color: activeTab === tab.key ? 'white' : 'var(--color-text)',
                border: `1px solid ${activeTab === tab.key ? 'var(--color-primary)' : 'var(--color-border)'}`,
                boxShadow: activeTab === tab.key ? 'var(--shadow-primary)' : 'none',
                transition: 'var(--transition-normal)'
              }}
            >
              <svg 
                className="w-5 h-5" 
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d={tab.icon}
                />
              </svg>
              {tab.label}
            </button>
          ))}
        </div>

        {/* 设置卡片 */}
        <div 
          className="card"
          style={{ 
            animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards',
            opacity: 0
          }}
        >
          {/* API 配置 */}
          {activeTab === 'api' && (
            <div style={{ padding: 'var(--space-6)' }}>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: '0 0 var(--space-6)'
                }}
              >
                API 配置
              </h3>
              <div className="space-y-4">
                <div className="form-group">
                  <label className="form-label">API 提供商</label>
                  <select
                    value={apiConfig.provider}
                    onChange={(e) => handleProviderChange(e.target.value)}
                    className="select"
                  >
                    {PROVIDER_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">API Key</label>
                  <input
                    type="password"
                    placeholder="sk-xxxxxxxxxxxxxxxx"
                    value={apiConfig.api_key}
                    onChange={(e) => setApiConfig(prev => ({ ...prev, api_key: e.target.value }))}
                    className="input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">API 地址</label>
                  <input
                    type="text"
                    placeholder="https://api.deepseek.com"
                    value={apiConfig.base_url}
                    onChange={(e) => setApiConfig(prev => ({ ...prev, base_url: e.target.value }))}
                    className="input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">模型名称</label>
                  <input
                    type="text"
                    placeholder="deepseek-chat"
                    value={apiConfig.model}
                    onChange={(e) => setApiConfig(prev => ({ ...prev, model: e.target.value }))}
                    className="input"
                  />
                </div>
              </div>
              <div 
                className="flex items-center gap-3 mt-6"
                style={{ paddingTop: 'var(--space-6)', borderTop: '1px solid var(--color-border)' }}
              >
                <button
                  onClick={handleSaveApi}
                  disabled={saving}
                  className={`btn btn-primary btn-md ${saving ? 'btn-loading' : ''}`}
                  style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}
                >
                  <svg 
                    className="w-5 h-5" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M5 13l4 4L19 7"
                    />
                  </svg>
                  保存配置
                </button>
                <button
                  onClick={handleTestConnection}
                  disabled={testing}
                  className={`btn btn-secondary btn-md ${testing ? 'btn-loading' : ''}`}
                  style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}
                >
                  <svg 
                    className="w-5 h-5" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M13 10V3L4 14h7v7l9-11h-7z"
                    />
                  </svg>
                  {testing ? '测试中...' : '测试连接'}
                </button>
                {testResult === 'success' && (
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-success)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-1)'
                    }}
                  >
                    <svg 
                      className="w-4 h-4" 
                      fill="none" 
                      stroke="currentColor" 
                      viewBox="0 0 24 24"
                    >
                      <path 
                        strokeLinecap="round" 
                        strokeLinejoin="round" 
                        strokeWidth={2} 
                        d="M5 13l4 4L19 7"
                      />
                    </svg>
                    连接正常
                  </span>
                )}
                {testResult === 'fail' && (
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-error)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-1)'
                    }}
                  >
                    <svg 
                      className="w-4 h-4" 
                      fill="none" 
                      stroke="currentColor" 
                      viewBox="0 0 24 24"
                    >
                      <path 
                        strokeLinecap="round" 
                        strokeLinejoin="round" 
                        strokeWidth={2} 
                        d="M6 18L18 6M6 6l12 12"
                      />
                    </svg>
                    连接失败
                  </span>
                )}
              </div>
            </div>
          )}

          {/* Prompt 配置 */}
          {activeTab === 'prompt' && (
            <div style={{ padding: 'var(--space-6)' }}>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: '0 0 var(--space-6)'
                }}
              >
                Prompt 配置
              </h3>
              <div className="space-y-4">
                <div className="form-group">
                  <label className="form-label">系统 Prompt</label>
                  <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginBottom: 'var(--space-2)' }}>
                    定义 AI 的角色和行为准则，会在每次生成时作为系统消息发送。
                  </p>
                  <textarea
                    placeholder="你是一个专业的 AI 故事编写助手，擅长创作精彩的小说章节..."
                    value={promptConfig.system_prompt}
                    onChange={(e) => setPromptConfig(prev => ({ ...prev, system_prompt: e.target.value }))}
                    rows={6}
                    className="textarea"
                    style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)' }}
                  />
                </div>
              </div>
              <div 
                className="mt-6"
                style={{ paddingTop: 'var(--space-6)', borderTop: '1px solid var(--color-border)' }}
              >
                <button
                  onClick={handleSavePrompt}
                  disabled={saving}
                  className={`btn btn-primary btn-md ${saving ? 'btn-loading' : ''}`}
                  style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}
                >
                  <svg 
                    className="w-5 h-5" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M5 13l4 4L19 7"
                    />
                  </svg>
                  保存配置
                </button>
              </div>
            </div>
          )}

          {/* 生成参数 */}
          {activeTab === 'params' && (
            <div style={{ padding: 'var(--space-6)' }}>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: '0 0 var(--space-6)'
                }}
              >
                生成参数
              </h3>
              <div className="space-y-6">
                <div className="form-group">
                  <label className="form-label">温度 (Temperature)</label>
                  <div className="flex items-center gap-4">
                    <input
                      type="range"
                      min="0"
                      max="2"
                      step="0.1"
                      value={paramsConfig.temperature}
                      onChange={(e) => setParamsConfig(prev => ({ ...prev, temperature: parseFloat(e.target.value) }))}
                      style={{ flex: 1 }}
                    />
                    <span 
                      style={{ 
                        fontFamily: 'var(--font-mono)',
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-secondary)',
                        minWidth: '3rem',
                        textAlign: 'right'
                      }}
                    >
                      {paramsConfig.temperature}
                    </span>
                  </div>
                  <p 
                    style={{ 
                      fontSize: 'var(--text-xs)',
                      color: 'var(--color-text-tertiary)',
                      margin: 'var(--space-1) 0 0'
                    }}
                  >
                    值越高，输出越随机和创造性；值越低，输出越确定和保守
                  </p>
                </div>
                <div className="form-group">
                  <label className="form-label">最大 Token 数</label>
                  <input
                    type="number"
                    min="256"
                    max="128000"
                    step="256"
                    value={paramsConfig.max_tokens}
                    onChange={(e) => setParamsConfig(prev => ({ ...prev, max_tokens: parseInt(e.target.value) }))}
                    className="input"
                    placeholder="4096"
                  />
                  <p 
                    style={{ 
                      fontSize: 'var(--text-xs)',
                      color: 'var(--color-text-tertiary)',
                      margin: 'var(--space-1) 0 0'
                    }}
                  >
                    生成内容的最大长度限制
                  </p>
                </div>
                <div className="form-group">
                  <label className="form-label">Top P</label>
                  <div className="flex items-center gap-4">
                    <input
                      type="range"
                      min="0"
                      max="1"
                      step="0.05"
                      value={paramsConfig.top_p}
                      onChange={(e) => setParamsConfig(prev => ({ ...prev, top_p: parseFloat(e.target.value) }))}
                      style={{ flex: 1 }}
                    />
                    <span 
                      style={{ 
                        fontFamily: 'var(--font-mono)',
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-secondary)',
                        minWidth: '3rem',
                        textAlign: 'right'
                      }}
                    >
                      {paramsConfig.top_p}
                    </span>
                  </div>
                  <p 
                    style={{ 
                      fontSize: 'var(--text-xs)',
                      color: 'var(--color-text-tertiary)',
                      margin: 'var(--space-1) 0 0'
                    }}
                  >
                    核采样参数，控制输出的多样性
                  </p>
                </div>
              </div>
              <div 
                className="mt-6"
                style={{ paddingTop: 'var(--space-6)', borderTop: '1px solid var(--color-border)' }}
              >
                <button
                  onClick={handleSaveParams}
                  disabled={saving}
                  className={`btn btn-primary btn-md ${saving ? 'btn-loading' : ''}`}
                  style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}
                >
                  <svg 
                    className="w-5 h-5" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M5 13l4 4L19 7"
                    />
                  </svg>
                  保存参数
                </button>
              </div>
            </div>
          )}

          {/* 数据管理 */}
          {activeTab === 'data' && (
            <div style={{ padding: 'var(--space-6)' }}>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: '0 0 var(--space-6)'
                }}
              >
                数据管理
              </h3>
              
              <div className="space-y-6">
                {/* 已删除故事 */}
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <h4 style={{ fontSize: 'var(--text-base)', fontWeight: 'var(--font-medium)' }}>
                      已删除的故事
                    </h4>
                    <button
                      onClick={fetchDeletedStories}
                      disabled={loadingDeleted}
                      className="btn btn-ghost btn-sm"
                    >
                      {loadingDeleted ? '加载中...' : '刷新'}
                    </button>
                  </div>
                  
                  <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginBottom: 'var(--space-4)' }}>
                    以下故事已被软删除（标记为删除状态），但数据文件仍保留在服务器上。
                    如需彻底删除，请点击"物理删除"按钮。
                  </p>

                  {deletedStories.length === 0 ? (
                    <div 
                      className="card"
                      style={{ 
                        padding: 'var(--space-8)',
                        textAlign: 'center',
                        color: 'var(--color-text-tertiary)'
                      }}
                    >
                      暂无已删除的故事
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {deletedStories.map((story) => (
                        <div 
                          key={story.id}
                          className="card"
                          style={{ 
                            padding: 'var(--space-4)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between'
                          }}
                        >
                          <div>
                            <div style={{ fontWeight: 'var(--font-medium)' }}>
                              {story.name}
                            </div>
                            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                              {story.description || '暂无描述'}
                            </div>
                            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-tertiary)', marginTop: 'var(--space-1)' }}>
                              ID: {story.id}
                            </div>
                          </div>
                          <button
                            onClick={() => handlePhysicalDelete(story.id, story.name)}
                            className="btn btn-danger btn-sm"
                            style={{ 
                              display: 'flex',
                              alignItems: 'center',
                              gap: 'var(--space-1)'
                            }}
                          >
                            <svg 
                              className="w-4 h-4" 
                              fill="none" 
                              stroke="currentColor" 
                              viewBox="0 0 24 24"
                            >
                              <path 
                                strokeLinecap="round" 
                                strokeLinejoin="round" 
                                strokeWidth={2} 
                                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                              />
                            </svg>
                            物理删除
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

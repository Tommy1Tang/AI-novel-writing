/**
 * 系统设置页面
 *
 * 提供系统配置的管理界面，包括三个标签页：
 * 1. API 配置：LLM 提供商、API Key、地址、模型
 * 2. Prompt 配置：系统提示词、章节生成提示词、信息提取提示词
 * 3. 生成参数：温度、最大 token 数、Top P
 *
 * 功能：
 * - 读取和保存各项配置
 * - 测试 API 连接
 * - 切换提供商时自动填充默认配置
 */

import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Card, Form, Input, Select, Slider, InputNumber, Tabs, message, Spin, Typography } from 'antd';
import { SaveOutlined, ApiOutlined, LoadingOutlined, CheckCircleOutlined, CloseCircleOutlined, ArrowLeftOutlined } from '@ant-design/icons';
import { settingsApi } from '../api';

const { TextArea } = Input;
const { Title } = Typography;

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
 *
 * 切换提供商时自动填充对应的 API 地址和模型名称。
 */
const PROVIDER_DEFAULTS: Record<string, { base_url: string; model: string }> = {
  deepseek: { base_url: 'https://api.deepseek.com', model: 'deepseek-chat' },
  openai: { base_url: 'https://api.openai.com/v1', model: 'gpt-4' },
  custom: { base_url: '', model: '' },
};

/**
 * SettingsPage 组件
 *
 * 系统设置页面的主组件。
 */
export default function SettingsPage() {
  const navigate = useNavigate();

  // 加载和保存状态
  const [loading, setLoading] = useState(true);
  const [savingApi, setSavingApi] = useState(false);
  const [savingPrompt, setSavingPrompt] = useState(false);
  const [savingParams, setSavingParams] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<'success' | 'fail' | null>(null);

  // 表单实例
  const [apiForm] = Form.useForm();
  const [promptForm] = Form.useForm();
  const [paramsForm] = Form.useForm();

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
        apiForm.setFieldsValue(api);
        promptForm.setFieldsValue(prompt);
        paramsForm.setFieldsValue(params);
      } catch {
        message.error('加载设置失败');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [apiForm, promptForm, paramsForm]);

  /**
   * 提供商变更处理
   *
   * 切换提供商时自动填充默认的 API 地址和模型名称。
   */
  const handleProviderChange = useCallback(
    (provider: string) => {
      const defaults = PROVIDER_DEFAULTS[provider];
      if (defaults) {
        apiForm.setFieldsValue({
          base_url: defaults.base_url,
          model: defaults.model,
        });
      }
      setTestResult(null);
    },
    [apiForm],
  );

  /**
   * 保存 API 设置
   */
  const handleSaveApi = async () => {
    try {
      const values = await apiForm.validateFields();
      setSavingApi(true);
      await settingsApi.updateApiSettings(values);
      message.success('API 配置已保存');
    } catch {
      message.error('请检查输入');
    } finally {
      setSavingApi(false);
    }
  };

  /**
   * 保存 Prompt 设置
   */
  const handleSavePrompt = async () => {
    try {
      const values = await promptForm.validateFields();
      setSavingPrompt(true);
      await settingsApi.updatePromptSettings(values);
      message.success('Prompt 配置已保存');
    } catch {
      message.error('请检查输入');
    } finally {
      setSavingPrompt(false);
    }
  };

  /**
   * 保存生成参数
   */
  const handleSaveParams = async () => {
    try {
      const values = await paramsForm.validateFields();
      setSavingParams(true);
      await settingsApi.updateGenerationParams(values);
      message.success('生成参数已保存');
    } catch {
      message.error('请检查输入');
    } finally {
      setSavingParams(false);
    }
  };

  /**
   * 测试 API 连接
   *
   * 先保存当前配置，然后发送测试请求验证连接。
   */
  const handleTestConnection = async () => {
    try {
      await apiForm.validateFields(['provider', 'api_key', 'base_url', 'model']);
    } catch {
      message.warning('请先填写完整的 API 配置');
      return;
    }
    // 先保存配置
    try {
      setSavingApi(true);
      const values = apiForm.getFieldsValue();
      await settingsApi.updateApiSettings(values);
    } catch {
      // 忽略保存错误
    } finally {
      setSavingApi(false);
    }

    // 测试连接
    setTesting(true);
    setTestResult(null);
    try {
      const result = await settingsApi.testApiConnection();
      if (result.success || result.status === 'ok') {
        setTestResult('success');
        message.success('连接测试成功');
      } else {
        setTestResult('fail');
        message.error(`测试失败: ${result.message || '未知错误'}`);
      }
    } catch (err: unknown) {
      setTestResult('fail');
      const errMsg = err instanceof Error ? err.message : '无法连接到 API';
      message.error(`测试失败: ${errMsg}`);
    } finally {
      setTesting(false);
    }
  };

  // 加载中状态
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-6 flex items-center justify-center">
        <Spin size="large" tip="加载设置中..." />
      </div>
    );
  }

  // Tab: API 配置
  const apiTabContent = (
    <Form
      form={apiForm}
      layout="vertical"
      className="max-w-xl"
      onValuesChange={() => setTestResult(null)}
    >
      <Form.Item label="API 提供商" name="provider" rules={[{ required: true, message: '请选择 API 提供商' }]}>
        <Select
          placeholder="选择 API 提供商"
          options={PROVIDER_OPTIONS}
          onChange={handleProviderChange}
        />
      </Form.Item>

      <Form.Item label="API Key" name="api_key" rules={[{ required: true, message: '请输入 API Key' }]}>
        <Input.Password placeholder="sk-xxxxxxxxxxxxxxxx" visibilityToggle />
      </Form.Item>

      <Form.Item label="API 地址" name="base_url" rules={[{ required: true, message: '请输入 API 地址' }]}>
        <Input placeholder="https://api.deepseek.com" />
      </Form.Item>

      <Form.Item label="模型名称" name="model" rules={[{ required: true, message: '请输入模型名称' }]}>
        <Input placeholder="deepseek-chat" />
      </Form.Item>

      <div className="flex items-center gap-3 mt-6">
        <Button
          type="primary"
          icon={<SaveOutlined />}
          loading={savingApi}
          onClick={handleSaveApi}
        >
          保存配置
        </Button>

        <Button
          icon={<ApiOutlined />}
          loading={testing}
          onClick={handleTestConnection}
        >
          {testing ? '测试中...' : '测试连接'}
        </Button>

        {/* 测试结果指示器 */}
        {testResult === 'success' && (
          <span className="text-green-600 flex items-center gap-1">
            <CheckCircleOutlined /> 连接正常
          </span>
        )}
        {testResult === 'fail' && (
          <span className="text-red-500 flex items-center gap-1">
            <CloseCircleOutlined /> 连接失败
          </span>
        )}
      </div>
    </Form>
  );

  // Tab: Prompt 配置
  const promptTabContent = (
    <Form form={promptForm} layout="vertical" className="max-w-2xl">
      <Form.Item label="系统 Prompt" name="system_prompt">
        <TextArea
          rows={6}
          placeholder="你是一个专业的 AI 故事编写助手，擅长创作精彩的小说章节..."
          className="font-mono text-sm"
        />
      </Form.Item>

      <Form.Item label="章节生成 Prompt" name="chapter_prompt">
        <TextArea
          rows={6}
          placeholder="请根据以下要求生成章节内容..."
          className="font-mono text-sm"
        />
      </Form.Item>

      <Form.Item label="信息提取 Prompt" name="extract_prompt">
        <TextArea
          rows={6}
          placeholder="请从以下内容中提取角色、场景、物品等结构化信息..."
          className="font-mono text-sm"
        />
      </Form.Item>

      <div className="mt-6">
        <Button
          type="primary"
          icon={<SaveOutlined />}
          loading={savingPrompt}
          onClick={handleSavePrompt}
        >
          保存配置
        </Button>
      </div>
    </Form>
  );

  // Tab: 生成参数
  const paramsTabContent = (
    <Form form={paramsForm} layout="vertical" className="max-w-xl">
      {/* 温度参数 */}
      <Form.Item label="温度 (Temperature)" name="temperature">
        <div className="flex items-center gap-4">
          <Slider
            min={0}
            max={2}
            step={0.1}
            className="flex-1"
            marks={{ 0: '0', 0.5: '0.5', 1: '1', 1.5: '1.5', 2: '2' }}
          />
          <Form.Item name="temperature" noStyle>
            <InputNumber min={0} max={2} step={0.1} className="w-20" />
          </Form.Item>
        </div>
      </Form.Item>

      {/* 最大 Token 数 */}
      <Form.Item label="最大 Token 数" name="max_tokens">
        <InputNumber min={256} max={128000} step={256} className="w-full" placeholder="4096" />
      </Form.Item>

      {/* Top P 参数 */}
      <Form.Item label="Top P" name="top_p">
        <div className="flex items-center gap-4">
          <Slider
            min={0}
            max={1}
            step={0.05}
            className="flex-1"
            marks={{ 0: '0', 0.25: '0.25', 0.5: '0.5', 0.75: '0.75', 1: '1' }}
          />
          <Form.Item name="top_p" noStyle>
            <InputNumber min={0} max={1} step={0.05} className="w-20" />
          </Form.Item>
        </div>
      </Form.Item>

      <div className="mt-6">
        <Button
          type="primary"
          icon={<SaveOutlined />}
          loading={savingParams}
          onClick={handleSaveParams}
        >
          保存参数
        </Button>
      </div>
    </Form>
  );

  // 标签页配置
  const tabItems = [
    { key: 'api', label: 'API 配置', children: apiTabContent },
    { key: 'prompt', label: 'Prompt 配置', children: promptTabContent },
    { key: 'params', label: '生成参数', children: paramsTabContent },
  ];

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto">
        {/* 页面标题 */}
        <div className="mb-6 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate('/')}
          >
            返回
          </Button>
          <div>
            <Title level={3} className="!mb-1">系统设置</Title>
            <p className="text-gray-500 text-sm">配置 API 连接、Prompt 模板和生成参数</p>
          </div>
        </div>

        {/* 设置卡片 */}
        <Card>
          <Tabs
            defaultActiveKey="api"
            items={tabItems}
          />
        </Card>
      </div>
    </div>
  );
}

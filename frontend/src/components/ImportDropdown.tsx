/**
 * 通用导入下拉组件
 *
 * 提供统一的导入入口，支持：
 * - 快速导入（对话框输入 JSON）
 * - 批量导入（文件上传）
 * - 复制 Prompt（给 AI 生成数据）
 */

import { useState, useRef } from 'react';
import { Button, Modal, Input, message, Dropdown } from 'antd';
import {
  ImportOutlined,
  FileTextOutlined,
  CopyOutlined,
  UploadOutlined,
} from '@ant-design/icons';

const { TextArea } = Input;

interface ImportDropdownProps {
  /** 实体名称（角色/场景/物品） */
  entityName: string;
  /** 快速导入回调 */
  onQuickImport: (data: any) => Promise<void>;
  /** 批量导入回调 */
  onBatchImport: (file: File) => Promise<void>;
  /** Prompt 模板内容 */
  promptTemplate: string;
  /** 按钮样式 */
  buttonStyle?: 'dropdown' | 'group';
}

export default function ImportDropdown({
  entityName,
  onQuickImport,
  onBatchImport,
  promptTemplate,
  buttonStyle = 'dropdown',
}: ImportDropdownProps) {
  const [quickImportOpen, setQuickImportOpen] = useState(false);
  const [quickImportText, setQuickImportText] = useState('');
  const [importing, setImporting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // ── 快速导入 ──
  const handleQuickImport = async () => {
    if (!quickImportText.trim()) {
      message.warning(`请输入${entityName}数据`);
      return;
    }

    setImporting(true);
    try {
      const data = JSON.parse(quickImportText);
      await onQuickImport(data);
      message.success('导入成功');
      setQuickImportOpen(false);
      setQuickImportText('');
    } catch (e: any) {
      if (e instanceof SyntaxError) {
        message.error('JSON 格式错误，请检查输入');
      } else {
        message.error(e.message || '导入失败');
      }
    } finally {
      setImporting(false);
    }
  };

  // ── 批量导入 ──
  const handleBatchImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setImporting(true);
    try {
      await onBatchImport(file);
      message.success('导入成功');
    } catch (e: any) {
      message.error(e.message || '导入失败');
    } finally {
      setImporting(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // ── 复制 Prompt ──
  const handleCopyPrompt = async () => {
    try {
      await navigator.clipboard.writeText(promptTemplate);
      message.success('Prompt 已复制到剪贴板');
    } catch {
      // 降级方案
      const textarea = document.createElement('textarea');
      textarea.value = promptTemplate;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand('copy');
      document.body.removeChild(textarea);
      message.success('Prompt 已复制到剪贴板');
    }
  };

  // ── 下拉菜单项 ──
  const menuItems = [
    {
      key: 'quick',
      label: '快速导入',
      icon: <FileTextOutlined />,
      onClick: () => setQuickImportOpen(true),
    },
    {
      key: 'batch',
      label: '批量导入',
      icon: <UploadOutlined />,
      onClick: () => fileInputRef.current?.click(),
    },
    {
      key: 'prompt',
      label: '复制 Prompt',
      icon: <CopyOutlined />,
      onClick: handleCopyPrompt,
    },
  ];

  // ── 渲染：下拉按钮模式 ──
  if (buttonStyle === 'dropdown') {
    return (
      <>
        <Dropdown menu={{ items: menuItems }} placement="bottomRight">
          <Button icon={<ImportOutlined />} loading={importing}>
            导入
          </Button>
        </Dropdown>

        <input
          ref={fileInputRef}
          type="file"
          accept=".json"
          className="hidden"
          onChange={handleBatchImport}
        />

        <Modal
          title={`快速导入${entityName}`}
          open={quickImportOpen}
          onOk={handleQuickImport}
          onCancel={() => {
            setQuickImportOpen(false);
            setQuickImportText('');
          }}
          okText="导入"
          cancelText="取消"
          confirmLoading={importing}
          width={600}
        >
          <div className="space-y-4">
            <p className="text-gray-500 text-sm">
              请粘贴 JSON 格式的{entityName}数据：
            </p>
            <TextArea
              placeholder={`{\n  "${entityName}": [\n    {\n      "name": "...",\n      ...\n    }\n  ]\n}`}
              value={quickImportText}
              onChange={(e) => setQuickImportText(e.target.value)}
              rows={12}
              style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)' }}
            />
            <p className="text-gray-400 text-xs">
              💡 提示：可以使用"复制 Prompt"功能生成 AI Prompt，让 AI 帮你生成数据
            </p>
          </div>
        </Modal>
      </>
    );
  }

  // ── 渲染：按钮组模式 ──
  return (
    <>
      <div className="flex gap-2">
        <Button
          icon={<FileTextOutlined />}
          onClick={() => setQuickImportOpen(true)}
          loading={importing}
        >
          快速导入
        </Button>
        <Button
          icon={<UploadOutlined />}
          onClick={() => fileInputRef.current?.click()}
          loading={importing}
        >
          批量导入
        </Button>
        <Button
          icon={<CopyOutlined />}
          onClick={handleCopyPrompt}
        >
          复制 Prompt
        </Button>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".json"
        className="hidden"
        onChange={handleBatchImport}
      />

      <Modal
        title={`快速导入${entityName}`}
        open={quickImportOpen}
        onOk={handleQuickImport}
        onCancel={() => {
          setQuickImportOpen(false);
          setQuickImportText('');
        }}
        okText="导入"
        cancelText="取消"
        confirmLoading={importing}
        width={600}
      >
        <div className="space-y-4">
          <p className="text-gray-500 text-sm">
            请粘贴 JSON 格式的{entityName}数据：
          </p>
          <TextArea
            placeholder={`{\n  "${entityName}": [\n    {\n      "name": "...",\n      ...\n    }\n  ]\n}`}
            value={quickImportText}
            onChange={(e) => setQuickImportText(e.target.value)}
            rows={12}
            style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)' }}
          />
          <p className="text-gray-400 text-xs">
            💡 提示：可以使用"复制 Prompt"功能生成 AI Prompt，让 AI 帮你生成数据
          </p>
        </div>
      </Modal>
    </>
  );
}

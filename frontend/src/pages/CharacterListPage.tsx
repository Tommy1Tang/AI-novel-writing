/**
 * 角色列表页面
 *
 * 展示故事中所有角色的列表，支持创建、删除和批量导入角色。
 * 使用卡片网格布局展示角色信息，包含类型标签和描述预览。
 */

import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Input, Modal, Select, message, Empty, Spin, Tag } from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  ImportOutlined,
  DownloadOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { useCharacterStore } from '../stores/characterStore';
import { useStoryStore } from '../stores/storyStore';

const CHARACTER_TYPE_OPTIONS = [
  { label: '主角', value: 'protagonist' },
  { label: 'NPC', value: 'npc' },
];

const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'blue',
  npc: 'default',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  npc: 'NPC',
};

export default function CharacterListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    characters,
    loading,
    fetchCharacters,
    createCharacter,
    deleteCharacter,
    importCharacters,
  } = useCharacterStore();
  const { currentStory, fetchStory } = useStoryStore();

  // ── 创建表单状态 ──
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('protagonist');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // ── 导入状态 ──
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchCharacters(storyId);
    }
  }, [storyId, fetchStory, fetchCharacters]);

  // ── 创建角色 ──
  const handleCreate = async () => {
    if (!newName.trim()) {
      message.warning('请输入角色名称');
      return;
    }
    setCreating(true);
    try {
      await createCharacter(storyId!, {
        name: newName.trim(),
        character_type: newType,
        description: newDesc.trim() || undefined,
      });
      message.success('角色创建成功');
      setCreateModalOpen(false);
      resetForm();
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  const resetForm = () => {
    setNewName('');
    setNewType('protagonist');
    setNewDesc('');
  };

  // ── 删除角色 ──
  const handleDelete = async (characterId: string, name: string) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除角色「${name}」吗？此操作不可恢复。`,
      onOk: async () => {
        try {
          await deleteCharacter(storyId!, characterId);
          message.success('已删除');
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  // ── 批量导入 ──
  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true);
    try {
      const result = await importCharacters(storyId!, file);
      message.success(`导入完成：成功 ${result.imported} 个，跳过 ${result.skipped} 个`);
    } catch {
      message.error('导入失败');
    } finally {
      setImporting(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // ── 下载角色导入模板 ──
  const handleDownloadTemplate = () => {
    const template = {
      characters: [
        {
          name: "林远",
          character_type: "protagonist",
          description: "一个普通的山村少年，性格坚毅",
          features: {
            "feature_name": "林远",
            "feature_age": 18,
            "feature_gender": "男"
          }
        },
        {
          name: "清虚道人",
          character_type: "npc",
          description: "青云宗长老，修为高深",
          features: {
            "feature_name": "清虚道人",
            "feature_age": 200,
            "feature_gender": "男"
          }
        }
      ]
    };
    const blob = new Blob([JSON.stringify(template, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = '角色导入模板.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ── */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <UserOutlined className="mr-2" />
            角色管理 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 操作栏 ── */}
        <div className="flex items-center justify-between mb-6">
          <span className="text-gray-500">共 {characters.length} 个角色</span>
          <div className="flex gap-2">
            <Button
              icon={<DownloadOutlined />}
              onClick={handleDownloadTemplate}
            >
              下载模板
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".json,.csv"
              className="hidden"
              onChange={handleImport}
            />
            <Button
              icon={<ImportOutlined />}
              loading={importing}
              onClick={() => fileInputRef.current?.click()}
            >
              批量导入
            </Button>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setCreateModalOpen(true)}
            >
              创建角色
            </Button>
          </div>
        </div>

        {/* ── 角色卡片列表 ── */}
        <Spin spinning={loading}>
          {characters.length === 0 && !loading ? (
            <Empty description="暂无角色，点击上方按钮创建">
              <Button type="primary" onClick={() => setCreateModalOpen(true)}>
                创建第一个角色
              </Button>
            </Empty>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {characters.map((character) => (
                <Card
                  key={character.id}
                  hoverable
                  className="transition-shadow hover:shadow-md"
                  onClick={() =>
                    navigate(`/stories/${storyId}/characters/${character.id}`)
                  }
                  actions={[
                    <Button
                      key="edit"
                      type="link"
                      onClick={(e) => {
                        e.stopPropagation();
                        navigate(`/stories/${storyId}/characters/${character.id}`);
                      }}
                    >
                      查看详情
                    </Button>,
                    <Button
                      key="delete"
                      type="link"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(character.id, character.name);
                      }}
                    >
                      删除
                    </Button>,
                  ]}
                >
                  <Card.Meta
                    title={
                      <div className="flex items-center gap-2">
                        <span>{character.name}</span>
                        <Tag color={TYPE_COLOR_MAP[character.character_type] || 'default'}>
                          {TYPE_LABEL_MAP[character.character_type] || character.character_type}
                        </Tag>
                      </div>
                    }
                    description={
                      <p className="text-gray-500 line-clamp-2 m-0">
                        {character.description || '暂无描述'}
                      </p>
                    }
                  />
                </Card>
              ))}
            </div>
          )}
        </Spin>
      </div>

      {/* ── 创建角色弹窗 ── */}
      <Modal
        title="创建新角色"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setCreateModalOpen(false);
          resetForm();
        }}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">角色名称 *</label>
            <Input
              placeholder="请输入角色名称"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onPressEnter={handleCreate}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">角色类型</label>
            <Select
              className="w-full"
              options={CHARACTER_TYPE_OPTIONS}
              value={newType}
              onChange={(v) => setNewType(v)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">角色描述</label>
            <Input.TextArea
              placeholder="请输入角色描述（选填）"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}

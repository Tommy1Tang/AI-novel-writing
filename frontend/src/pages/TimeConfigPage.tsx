/**
 * 时间配置页面
 *
 * 三大模块：
 * 1. 预设时间模板选择 — 5 种模板一键应用
 * 2. 时间单位层级树 — 可视化展示/编辑时间单位结构
 * 3. 季节配置 — 管理春夏秋冬的天气、节日与描写参考
 *
 * 使用自定义 CSS 设计系统，零 antd 依赖。
 */

import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTimeStore } from '../stores/timeStore';
import { timeApi } from '../api/timeApi';
import type { TimeUnit, SeasonConfig } from '../api/timeApi';
import TimeTemplateSelector from '../components/TimeTemplateSelector';
import TimeUnitEditor from '../components/TimeUnitEditor';

/* ═════════════════════════════════════════════════════
   类型 / 常量
   ═════════════════════════════════════════════════════ */

const TYPE_STYLE_MAP: Record<string, { bg: string; color: string }> = {
  era: { bg: 'rgba(217, 119, 87, 0.15)', color: 'var(--color-warning-dark)' },
  year: { bg: 'rgba(106, 155, 204, 0.15)', color: 'var(--color-info-dark)' },
  season: { bg: 'rgba(120, 140, 93, 0.15)', color: 'var(--color-success-dark)' },
  month: { bg: 'rgba(106, 155, 204, 0.15)', color: 'var(--color-info-dark)' },
  day: { bg: 'rgba(217, 119, 87, 0.15)', color: 'var(--color-warning-dark)' },
  period: { bg: 'rgba(135, 124, 163, 0.15)', color: 'var(--color-secondary)' },
};

const TYPE_LABELS: Record<string, string> = {
  era: '纪元',
  year: '年',
  season: '季节',
  month: '月',
  day: '日',
  period: '时段',
};

const SEASONS = ['春', '夏', '秋', '冬'];

/* ═════════════════════════════════════════════════════
   主组件
   ═════════════════════════════════════════════════════ */

export default function TimeConfigPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    timeUnits,
    seasonConfigs,
    loading,
    fetchTimeUnits,
    fetchSeasonConfigs,
    deleteTimeUnit,
  } = useTimeStore();

  // ── 通知状态 ──
  const [notification, setNotification] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  const showNotification = (type: 'success' | 'error', text: string) => {
    setNotification({ type, text });
    setTimeout(() => setNotification(null), 3000);
  };

  // ── 树展开状态 ──
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());

  // ── 时间单位编辑器状态 ──
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingUnit, setEditingUnit] = useState<TimeUnit | null>(null);
  const [parentId, setParentId] = useState<string | undefined>();

  // ── 季节编辑状态 ──
  const [seasonEditOpen, setSeasonEditOpen] = useState(false);
  const [editingSeason, setEditingSeason] = useState<SeasonConfig | null>(null);

  const loadData = useCallback(() => {
    if (!storyId) return;
    fetchTimeUnits(storyId, true);
    fetchSeasonConfigs(storyId);
  }, [storyId, fetchTimeUnits, fetchSeasonConfigs]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // 初始化展开所有节点
  useEffect(() => {
    if (timeUnits.length > 0) {
      const collectIds = (units: TimeUnit[]): string[] =>
        units.flatMap((u) => [
          u.id,
          ...(u.children ? collectIds(u.children) : []),
        ]);
      setExpandedNodes(new Set(collectIds(timeUnits)));
    }
  }, [timeUnits]);

  if (!storyId)
    return (
      <div
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: 'var(--color-bg-secondary)' }}
      >
        <p style={{ color: 'var(--color-error)', fontFamily: 'var(--font-body)' }}>
          故事ID缺失
        </p>
      </div>
    );

  /* ── 树节点展开/收起 ── */

  const toggleExpand = (id: string) => {
    setExpandedNodes((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  /* ── 时间单位删除 ── */

  const handleDeleteNode = (unit: TimeUnit) => {
    if (
      window.confirm(
        `确认删除「${unit.name}」？删除后将同时移除其所有子级时间单位，此操作不可恢复。`,
      )
    ) {
      deleteTimeUnit(storyId, unit.id)
        .then(() => showNotification('success', '已删除'))
        .catch(() => showNotification('error', '删除失败'));
    }
  };

  /* ── 递归渲染树节点 ── */

  const renderTreeNodes = (units: TimeUnit[], depth = 0): React.ReactNode => {
    if (!units || units.length === 0) return null;

    return units.map((unit) => {
      const hasChildren = unit.children && unit.children.length > 0;
      const isExpanded = expandedNodes.has(unit.id);
      const typeStyle = TYPE_STYLE_MAP[unit.type] || {
        bg: 'var(--color-gray-100)',
        color: 'var(--color-gray-500)',
      };

      return (
        <div key={unit.id}>
          <div
            className="flex items-center gap-2 py-1.5 px-3 rounded-lg transition-colors group"
            style={{
              paddingLeft: `calc(var(--space-4) + ${depth * 20}px)`,
              minHeight: 36,
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.backgroundColor =
                'var(--color-gray-50)';
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.backgroundColor =
                'transparent';
            }}
          >
            {/* 展开/收起按钮 */}
            {hasChildren ? (
              <button
                onClick={() => toggleExpand(unit.id)}
                className="btn btn-ghost"
                style={{
                  padding: 0,
                  width: 20,
                  height: 20,
                  minWidth: 20,
                  flexShrink: 0,
                }}
                title={isExpanded ? '收起' : '展开'}
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  style={{
                    transform: isExpanded ? 'rotate(90deg)' : 'rotate(0deg)',
                    transition: 'transform 0.2s ease',
                    color: 'var(--color-text-tertiary)',
                  }}
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 5l7 7-7 7"
                  />
                </svg>
              </button>
            ) : (
              <div style={{ width: 20, flexShrink: 0 }} />
            )}

            {/* 节点名称 */}
            <span
              style={{
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-sm)',
                fontWeight: 'var(--font-medium)',
                color: 'var(--color-gray-800)',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {unit.name}
            </span>

            {/* 类型标签 */}
            <span
              className="tag"
              style={{
                backgroundColor: typeStyle.bg,
                color: typeStyle.color,
                fontSize: 'var(--text-xs)',
                padding: '0.125rem 0.5rem',
                flexShrink: 0,
              }}
            >
              {TYPE_LABELS[unit.type] || unit.type}
            </span>

            {/* 换算因子 */}
            {unit.conversion_factor !== undefined &&
              unit.conversion_factor !== 1 && (
                <span
                  style={{
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-tertiary)',
                    flexShrink: 0,
                  }}
                >
                  ×{unit.conversion_factor}
                </span>
              )}

            {/* 默认值 */}
            {unit.default_value && (
              <span
                style={{
                  fontSize: 'var(--text-xs)',
                  color: 'var(--color-text-tertiary)',
                  flexShrink: 0,
                }}
              >
                默认:{unit.default_value}
              </span>
            )}

            {/* 操作按钮（hover 显示） */}
            <div
              className="flex gap-0.5"
              style={{
                marginLeft: 'auto',
                opacity: 0,
                transition: 'opacity 0.15s ease',
                flexShrink: 0,
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLElement).style.opacity = '1';
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLElement).style.opacity = '0';
              }}
            >
              <button
                className="btn btn-ghost btn-sm"
                style={{ padding: '0.125rem 0.25rem', minWidth: 24, height: 24 }}
                onClick={(e) => {
                  e.stopPropagation();
                  setEditingUnit(null);
                  setParentId(unit.id);
                  setEditorOpen(true);
                }}
                title="添加子级"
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
                    d="M12 4v16m8-8H4"
                  />
                </svg>
              </button>
              <button
                className="btn btn-ghost btn-sm"
                style={{ padding: '0.125rem 0.25rem', minWidth: 24, height: 24 }}
                onClick={(e) => {
                  e.stopPropagation();
                  setEditingUnit(unit);
                  setParentId(undefined);
                  setEditorOpen(true);
                }}
                title="编辑"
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
                    d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"
                  />
                </svg>
              </button>
              <button
                className="btn btn-ghost btn-sm"
                style={{
                  padding: '0.125rem 0.25rem',
                  minWidth: 24,
                  height: 24,
                  color: 'var(--color-error)',
                }}
                onClick={(e) => {
                  e.stopPropagation();
                  handleDeleteNode(unit);
                }}
                title="删除"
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
              </button>
            </div>
          </div>

          {/* 递归渲染子节点 */}
          {hasChildren && isExpanded && renderTreeNodes(unit.children, depth + 1)}
        </div>
      );
    });
  };

  /* ── 季节编辑保存 ── */

  const handleSaveSeason = async () => {
    if (!editingSeason) return;
    try {
      await timeApi.updateSeasonConfig(storyId, editingSeason.id, {
        weather: editingSeason.weather,
        festivals: editingSeason.festivals,
        descriptions: editingSeason.descriptions,
      });
      showNotification('success', '季节配置已更新');
      setSeasonEditOpen(false);
      fetchSeasonConfigs(storyId);
    } catch {
      showNotification('error', '保存失败');
    }
  };

  /* ═════════════════════════════════════════════════════
     Render
     ═════════════════════════════════════════════════════ */

  return (
    <div
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* ── 顶部栏 ── */}
      <header
        className="sticky top-0 z-10 backdrop-blur-md"
        style={{
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          borderBottom: '1px solid var(--color-border)',
          boxShadow: 'var(--shadow-sm)',
        }}
      >
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate(`/stories/${storyId}`)}
            className="btn btn-ghost btn-sm"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-secondary)',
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
              borderLeft: '1px solid var(--color-border)',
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
                gap: 'var(--space-2)',
              }}
            >
              <svg
                className="w-6 h-6"
                style={{ color: 'var(--color-secondary)' }}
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
              时间配置
            </h1>
          </div>
        </div>
      </header>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 通知横幅 ── */}
        {notification && (
          <div
            style={{
              padding: 'var(--space-2) var(--space-4)',
              marginBottom: 'var(--space-4)',
              backgroundColor:
                notification.type === 'success'
                  ? 'var(--color-success)'
                  : 'var(--color-error)',
              color: 'var(--color-text-inverse)',
              borderRadius: 'var(--radius-lg)',
              fontSize: 'var(--text-sm)',
              animation: 'slideUp 0.3s var(--ease-out)',
            }}
          >
            {notification.text}
          </div>
        )}

        {/* ── 加载状态 ── */}
        {loading ? (
          <div
            className="flex items-center justify-center"
            style={{ padding: 'var(--space-16) 0' }}
          >
            <div className="spinner-lg" />
          </div>
        ) : (
          <>
            {/* ════════ 模块一：模板选择器 ════════ */}
            <div
              className="card mb-6"
              style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
            >
              <div className="card-header">
                <div className="flex items-center gap-2">
                  <svg
                    className="w-5 h-5"
                    style={{ color: 'var(--color-warning)' }}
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
                  <h3 className="card-title">预设时间模板</h3>
                </div>
              </div>
              <div className="card-content">
                <TimeTemplateSelector storyId={storyId} onApplied={loadData} />
              </div>
            </div>

            {/* ════════ 模块二 & 三：时间单位树 + 季节配置 ════════ */}
            <div
              className="grid grid-cols-1 lg:grid-cols-3 gap-4"
              style={{
                animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards',
                opacity: 0,
              }}
            >
              {/* ── 时间单位层级树 ── */}
              <div className="card lg:col-span-2">
                <div className="card-header">
                  <div className="flex items-center gap-2">
                    <h3 className="card-title">时间单位层级</h3>
                    <span
                      className="tag"
                      style={{
                        backgroundColor: 'var(--color-gray-100)',
                        color: 'var(--color-gray-600)',
                        fontSize: 'var(--text-xs)',
                      }}
                    >
                      {timeUnits.length} 个根节点
                    </span>
                  </div>
                  <button
                    className="btn btn-primary btn-sm"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-1)',
                    }}
                    onClick={() => {
                      setEditingUnit(null);
                      setParentId(undefined);
                      setEditorOpen(true);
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
                        d="M12 4v16m8-8H4"
                      />
                    </svg>
                    添加根节点
                  </button>
                </div>
                <div className="card-content">
                  {timeUnits.length > 0 ? (
                    <div className="tree-container">
                      {renderTreeNodes(timeUnits)}
                    </div>
                  ) : (
                    <div
                      style={{
                        textAlign: 'center' as const,
                        padding: 'var(--space-10) 0',
                      }}
                    >
                      <p
                        style={{
                          marginBottom: 'var(--space-3)',
                          color: 'var(--color-text-tertiary)',
                          fontSize: 'var(--text-sm)',
                        }}
                      >
                        暂无时间单位
                      </p>
                      <button
                        className="btn btn-secondary btn-md"
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: 'var(--space-1)',
                        }}
                        onClick={() => {
                          setEditingUnit(null);
                          setParentId(undefined);
                          setEditorOpen(true);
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
                            d="M12 4v16m8-8H4"
                          />
                        </svg>
                        创建第一个时间单位
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {/* ── 季节配置卡片 ── */}
              <div className="card">
                <div className="card-header">
                  <h3 className="card-title">季节配置</h3>
                </div>
                <div className="card-content">
                  <div
                    className="flex flex-col gap-3"
                    style={{ padding: 0 }}
                  >
                    {SEASONS.map((seasonName) => {
                      const cfg = seasonConfigs.find(
                        (s) => s.season === seasonName,
                      );
                      if (!cfg) {
                        return (
                          <div
                            key={seasonName}
                            className="card card-sm"
                            style={{
                              borderStyle: 'dashed',
                              backgroundColor: 'var(--color-gray-50)',
                              cursor: 'default',
                            }}
                          >
                            <div
                              style={{
                                textAlign: 'center' as const,
                                color: 'var(--color-text-tertiary)',
                                fontSize: 'var(--text-sm)',
                                fontWeight: 'var(--font-medium)',
                              }}
                            >
                              {seasonName}季
                            </div>
                            <div
                              style={{
                                textAlign: 'center' as const,
                                fontSize: 'var(--text-xs)',
                                color: 'var(--color-text-tertiary)',
                                marginTop: 'var(--space-1)',
                              }}
                            >
                              未配置
                            </div>
                          </div>
                        );
                      }
                      return (
                        <div
                          key={cfg.id}
                          className="card card-sm card-interactive"
                          onClick={() => {
                            setEditingSeason({ ...cfg });
                            setSeasonEditOpen(true);
                          }}
                        >
                          <div
                            style={{
                              fontFamily: 'var(--font-heading)',
                              fontSize: 'var(--text-sm)',
                              fontWeight: 'var(--font-semibold)',
                              color: 'var(--color-gray-800)',
                              marginBottom: 'var(--space-2)',
                            }}
                          >
                            {cfg.season}季
                          </div>
                          <div
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 'var(--space-1)',
                              flexWrap: 'wrap',
                              marginBottom: 'var(--space-1)',
                            }}
                          >
                            <span
                              className="tag tag-info"
                              style={{ fontSize: 'var(--text-xs)' }}
                            >
                              天气
                            </span>
                            <span
                              style={{
                                fontSize: 'var(--text-xs)',
                                color: 'var(--color-text-secondary)',
                              }}
                            >
                              {cfg.weather?.length
                                ? cfg.weather.join('、')
                                : '—'}
                            </span>
                          </div>
                          <div
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 'var(--space-1)',
                              flexWrap: 'wrap',
                            }}
                          >
                            <span
                              className="tag tag-warning"
                              style={{ fontSize: 'var(--text-xs)' }}
                            >
                              节日
                            </span>
                            <span
                              style={{
                                fontSize: 'var(--text-xs)',
                                color: 'var(--color-text-secondary)',
                              }}
                            >
                              {cfg.festivals?.length
                                ? cfg.festivals.join('、')
                                : '—'}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          </>
        )}
      </div>

      {/* ── 时间单位编辑器弹窗 ── */}
      <TimeUnitEditor
        storyId={storyId}
        open={editorOpen}
        editingUnit={editingUnit}
        parentId={parentId}
        onClose={() => {
          setEditorOpen(false);
          setEditingUnit(null);
          setParentId(undefined);
        }}
      />

      {/* ── 季节配置编辑弹窗 ── */}
      {seasonEditOpen && editingSeason && (
        <div
          className="modal-overlay"
          onClick={() => setSeasonEditOpen(false)}
        >
          <div
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <div className="flex items-center gap-2">
                <svg
                  className="w-5 h-5"
                  style={{ color: 'var(--color-success)' }}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                  />
                </svg>
                <h3 className="modal-title">
                  编辑「{editingSeason.season}季」配置
                </h3>
              </div>
              <button
                onClick={() => setSeasonEditOpen(false)}
                className="modal-close"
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
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>
            <div className="modal-body">
              <div
                className="flex flex-col gap-4"
                style={{ padding: 'var(--space-2) 0' }}
              >
                <div className="form-group">
                  <label className="form-label">
                    天气（中文顿号分隔）
                  </label>
                  <input
                    className="input"
                    value={editingSeason.weather?.join('、') || ''}
                    onChange={(e) =>
                      setEditingSeason({
                        ...editingSeason,
                        weather: e.target.value
                          .split('、')
                          .map((s) => s.trim())
                          .filter(Boolean),
                      })
                    }
                    placeholder="晴朗、多云、细雨"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">
                    节日（中文顿号分隔）
                  </label>
                  <input
                    className="input"
                    value={editingSeason.festivals?.join('、') || ''}
                    onChange={(e) =>
                      setEditingSeason({
                        ...editingSeason,
                        festivals: e.target.value
                          .split('、')
                          .map((s) => s.trim())
                          .filter(Boolean),
                      })
                    }
                    placeholder="春节、元宵、清明"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">
                    描写参考（每行一条）
                  </label>
                  <textarea
                    className="textarea"
                    rows={3}
                    value={editingSeason.descriptions?.join('\n') || ''}
                    onChange={(e) =>
                      setEditingSeason({
                        ...editingSeason,
                        descriptions: e.target.value
                          .split('\n')
                          .map((s) => s.trim())
                          .filter(Boolean),
                      })
                    }
                    placeholder="百花盛开的季节，温暖湿润"
                  />
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => setSeasonEditOpen(false)}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleSaveSeason}
                className="btn btn-primary btn-md"
              >
                保存配置
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

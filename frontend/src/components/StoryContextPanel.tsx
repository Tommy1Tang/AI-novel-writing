/**
 * 故事上下文面板组件
 *
 * 在故事编写对话页面右侧显示故事的相关信息：
 * - 章节信息（当前章节、章节列表、字数统计）
 * - 角色列表（主角、NPC）
 * - 场景列表（当前场景、相关场景）
 * - 物品列表（关键物品）
 * - 伏笔/任务（待激活伏笔、进行中任务）
 * - 写作统计（总字数、章节数）
 *
 * 设计特点：
 * - 可折叠的模块化设计
 * - 可隐藏的面板
 * - 实时数据同步
 */

import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useChapterStore } from '../stores/chapterStore';
import { useCharacterStore } from '../stores/characterStore';
import { useLocationStore } from '../stores/locationStore';
import { useItemStore } from '../stores/itemStore';
import { useForeshadowStore } from '../stores/foreshadowStore';
import { useQuestStore } from '../stores/questStore';

interface StoryContextPanelProps {
  /** 是否可见 */
  visible: boolean;
  /** 切换可见性 */
  onToggle: () => void;
  /** 点击角色/场景/物品时的回调 */
  onInsertText?: (text: string) => void;
}

/** 可折叠模块组件 */
function CollapsibleSection({
  title,
  icon,
  count,
  defaultOpen = true,
  children,
}: {
  title: string;
  icon: React.ReactNode;
  count?: number;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  return (
    <div style={{ borderBottom: '1px solid var(--color-border)' }}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-50 transition-colors"
        style={{ 
          cursor: 'pointer',
          border: 'none',
          background: 'none',
          textAlign: 'left'
        }}
      >
        <div className="flex items-center gap-2">
          {icon}
          <span 
            style={{ 
              fontFamily: 'var(--font-heading)',
              fontSize: 'var(--text-sm)',
              fontWeight: 'var(--font-semibold)',
              color: 'var(--color-gray-700)'
            }}
          >
            {title}
          </span>
          {count !== undefined && (
            <span 
              className="tag"
              style={{ 
                backgroundColor: 'var(--color-gray-100)',
                color: 'var(--color-gray-600)',
                fontSize: 'var(--text-xs)',
                padding: '0.125rem 0.375rem'
              }}
            >
              {count}
            </span>
          )}
        </div>
        <svg 
          className="w-4 h-4" 
          style={{ 
            color: 'var(--color-text-tertiary)',
            transform: isOpen ? 'rotate(180deg)' : 'rotate(0)',
            transition: 'transform 0.2s ease'
          }}
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </button>
      {isOpen && (
        <div style={{ padding: '0 var(--space-4) var(--space-3)' }}>
          {children}
        </div>
      )}
    </div>
  );
}

export default function StoryContextPanel({ 
  visible, 
  onToggle,
  onInsertText 
}: StoryContextPanelProps) {
  const { storyId } = useParams<{ storyId: string }>();

  // 获取各个 store 的数据
  const { chapters, fetchChapters } = useChapterStore();
  const { characters, fetchCharacters } = useCharacterStore();
  const { locationTree, fetchLocationTree } = useLocationStore();
  const { items, fetchItems } = useItemStore();
  const { foreshadows, fetchForeshadows } = useForeshadowStore();
  const { quests, fetchQuests } = useQuestStore();

  // 加载数据
  useEffect(() => {
    if (storyId) {
      fetchChapters(storyId);
      fetchCharacters(storyId);
      fetchLocationTree(storyId);
      fetchItems(storyId);
      fetchForeshadows(storyId);
      fetchQuests(storyId);
    }
  }, [storyId, fetchChapters, fetchCharacters, fetchLocationTree, fetchItems, fetchForeshadows, fetchQuests]);

  // 计算统计数据
  const totalWords = chapters.reduce((sum, ch) => sum + (ch.word_count || 0), 0);
  const totalChapters = chapters.length;
  const totalCharacters = characters.length;
  const totalLocations = locationTree.length;
  const totalItems = items.length;
  const activeForeshadows = foreshadows.filter(f => f.status !== 'activated').length;
  const activeQuests = quests.filter(q => q.status === 'active' || q.status === 'ready').length;

  // 如果面板不可见，只显示一个展开按钮
  if (!visible) {
    return (
      <button
        onClick={onToggle}
        className="fixed right-4 top-20 z-20 btn btn-ghost btn-sm"
        style={{ 
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-1)',
          backgroundColor: 'var(--color-bg)',
          border: '1px solid var(--color-border)',
          boxShadow: 'var(--shadow-md)',
          padding: 'var(--space-2)'
        }}
        title="显示故事信息"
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
            d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      </button>
    );
  }

  return (
    <div 
      className="flex-shrink-0 flex flex-col"
      style={{ 
        width: '320px',
        backgroundColor: 'var(--color-bg)',
        borderLeft: '1px solid var(--color-border)',
        overflow: 'hidden'
      }}
    >
      {/* 面板头部 */}
      <div 
        className="flex items-center justify-between px-4 py-3 flex-shrink-0"
        style={{ 
          borderBottom: '1px solid var(--color-border)',
          backgroundColor: 'var(--color-bg-secondary)'
        }}
      >
        <div className="flex items-center gap-2">
          <svg 
            className="w-5 h-5" 
            style={{ color: 'var(--color-primary)' }}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path 
              strokeLinecap="round" 
              strokeLinejoin="round" 
              strokeWidth={2} 
              d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <span 
            style={{ 
              fontFamily: 'var(--font-heading)',
              fontSize: 'var(--text-sm)',
              fontWeight: 'var(--font-semibold)',
              color: 'var(--color-gray-800)'
            }}
          >
            故事信息
          </span>
        </div>
        <button
          onClick={onToggle}
          className="btn btn-ghost btn-sm"
          style={{ padding: 'var(--space-1)' }}
          title="隐藏面板"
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
        </button>
      </div>

      {/* 可滚动内容区 */}
      <div className="flex-1 overflow-y-auto">
        {/* 写作统计 */}
        <CollapsibleSection
          title="写作统计"
          icon={
            <svg 
              className="w-4 h-4" 
              style={{ color: 'var(--color-primary)' }}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
              />
            </svg>
          }
        >
          <div className="grid grid-cols-2 gap-3">
            <div 
              className="text-center p-3 rounded-lg"
              style={{ backgroundColor: 'var(--color-gray-50)' }}
            >
              <div 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-2xl)',
                  fontWeight: 'var(--font-bold)',
                  color: 'var(--color-primary)'
                }}
              >
                {totalChapters}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)' }}>
                章节
              </div>
            </div>
            <div 
              className="text-center p-3 rounded-lg"
              style={{ backgroundColor: 'var(--color-gray-50)' }}
            >
              <div 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-2xl)',
                  fontWeight: 'var(--font-bold)',
                  color: 'var(--color-secondary)'
                }}
              >
                {totalWords.toLocaleString()}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-secondary)' }}>
                总字数
              </div>
            </div>
          </div>
        </CollapsibleSection>

        {/* 章节信息 */}
        <CollapsibleSection
          title="章节信息"
          icon={
            <svg 
              className="w-4 h-4" 
              style={{ color: 'var(--color-primary)' }}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
          }
          count={totalChapters}
        >
          {chapters.length === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-tertiary)', textAlign: 'center', padding: 'var(--space-4)' }}>
              暂无章节
            </p>
          ) : (
            <div className="space-y-1" style={{ maxHeight: '200px', overflowY: 'auto' }}>
              {chapters.slice(-10).reverse().map((chapter) => (
                <div 
                  key={chapter.id}
                  className="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[章节: ${chapter.title || `第${chapter.chapter_number}章`}]`)}
                >
                  <span 
                    style={{ 
                      fontSize: 'var(--text-xs)',
                      color: 'var(--color-text-tertiary)',
                      minWidth: '2rem'
                    }}
                  >
                    {chapter.chapter_number}
                  </span>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      flex: 1
                    }}
                  >
                    {chapter.title || `第${chapter.chapter_number}章`}
                  </span>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-xs)',
                      color: 'var(--color-text-tertiary)'
                    }}
                  >
                    {chapter.word_count}字
                  </span>
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>

        {/* 角色列表 */}
        <CollapsibleSection
          title="角色列表"
          icon={
            <svg 
              className="w-4 h-4" 
              style={{ color: 'var(--color-secondary)' }}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
              />
            </svg>
          }
          count={totalCharacters}
        >
          {characters.length === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-tertiary)', textAlign: 'center', padding: 'var(--space-4)' }}>
              暂无角色
            </p>
          ) : (
            <div className="space-y-1" style={{ maxHeight: '150px', overflowY: 'auto' }}>
              {characters.map((char) => (
                <div 
                  key={char.id}
                  className="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[${char.name}]`)}
                >
                  <span 
                    className="tag"
                    style={{ 
                      backgroundColor: char.character_type === 'protagonist' 
                        ? 'rgba(106, 155, 204, 0.1)' 
                        : 'var(--color-gray-100)',
                      color: char.character_type === 'protagonist' 
                        ? 'var(--color-secondary)' 
                        : 'var(--color-gray-600)',
                      fontSize: 'var(--text-xs)',
                      padding: '0.125rem 0.375rem'
                    }}
                  >
                    {char.character_type === 'protagonist' ? '主角' : 'NPC'}
                  </span>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      flex: 1
                    }}
                  >
                    {char.name}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>

        {/* 场景列表 */}
        <CollapsibleSection
          title="场景列表"
          icon={
            <svg 
              className="w-4 h-4" 
              style={{ color: 'var(--color-tertiary)' }}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
              />
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
              />
            </svg>
          }
          count={totalLocations}
          defaultOpen={false}
        >
          {locationTree.length === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-tertiary)', textAlign: 'center', padding: 'var(--space-4)' }}>
              暂无场景
            </p>
          ) : (
            <div className="space-y-1" style={{ maxHeight: '150px', overflowY: 'auto' }}>
              {locationTree.map((loc) => (
                <div 
                  key={loc.id}
                  className="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[场景: ${loc.name}]`)}
                >
                  <svg 
                    className="w-4 h-4 flex-shrink-0" 
                    style={{ color: 'var(--color-tertiary)' }}
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                    />
                  </svg>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      flex: 1
                    }}
                  >
                    {loc.name}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>

        {/* 物品列表 */}
        <CollapsibleSection
          title="物品列表"
          icon={
            <svg 
              className="w-4 h-4" 
              style={{ color: 'var(--color-accent)' }}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
              />
            </svg>
          }
          count={totalItems}
          defaultOpen={false}
        >
          {items.length === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-tertiary)', textAlign: 'center', padding: 'var(--space-4)' }}>
              暂无物品
            </p>
          ) : (
            <div className="space-y-1" style={{ maxHeight: '150px', overflowY: 'auto' }}>
              {items.map((item) => (
                <div 
                  key={item.id}
                  className="flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[物品: ${item.name}]`)}
                >
                  <svg 
                    className="w-4 h-4 flex-shrink-0" 
                    style={{ color: 'var(--color-accent)' }}
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                    />
                  </svg>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      flex: 1
                    }}
                  >
                    {item.name}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>

        {/* 伏笔/任务 */}
        <CollapsibleSection
          title="伏笔/任务"
          icon={
            <svg 
              className="w-4 h-4" 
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
          }
          count={activeForeshadows + activeQuests}
          defaultOpen={false}
        >
          {activeForeshadows === 0 && activeQuests === 0 ? (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-tertiary)', textAlign: 'center', padding: 'var(--space-4)' }}>
              暂无活跃的伏笔或任务
            </p>
          ) : (
            <div className="space-y-2">
              {/* 伏笔 */}
              {foreshadows.filter(f => f.status !== 'activated').slice(0, 5).map((f) => (
                <div 
                  key={f.id}
                  className="py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[伏笔: ${f.content.substring(0, 30)}...]`)}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span 
                      className="tag"
                      style={{ 
                        backgroundColor: f.status === 'pending' 
                          ? 'rgba(217, 119, 87, 0.1)' 
                          : 'rgba(106, 155, 204, 0.1)',
                        color: f.status === 'pending' 
                          ? 'var(--color-warning)' 
                          : 'var(--color-info)',
                        fontSize: 'var(--text-xs)',
                        padding: '0.125rem 0.375rem'
                      }}
                    >
                      {f.status === 'pending' ? '待激活' : '已就绪'}
                    </span>
                  </div>
                  <p 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      margin: 0,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}
                  >
                    {f.content}
                  </p>
                </div>
              ))}

              {/* 任务 */}
              {quests.filter(q => q.status === 'active' || q.status === 'ready').slice(0, 5).map((q) => (
                <div 
                  key={q.id}
                  className="py-1 px-2 rounded hover:bg-gray-50 cursor-pointer"
                  onClick={() => onInsertText?.(`[任务: ${q.name}]`)}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span 
                      className="tag"
                      style={{ 
                        backgroundColor: q.status === 'active' 
                          ? 'rgba(217, 119, 87, 0.1)' 
                          : 'rgba(106, 155, 204, 0.1)',
                        color: q.status === 'active' 
                          ? 'var(--color-warning)' 
                          : 'var(--color-info)',
                        fontSize: 'var(--text-xs)',
                        padding: '0.125rem 0.375rem'
                      }}
                    >
                      {q.status === 'active' ? '进行中' : '就绪'}
                    </span>
                  </div>
                  <p 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text)',
                      margin: 0,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}
                  >
                    {q.name}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CollapsibleSection>
      </div>
    </div>
  );
}

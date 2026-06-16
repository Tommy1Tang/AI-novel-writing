/**
 * 章节列表页面
 *
 * 展示故事中所有章节的列表，支持查看、编辑和删除操作。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useChapterStore } from '../stores/chapterStore';
import { useStoryStore } from '../stores/storyStore';

export default function ChapterListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const { chapters, loading, fetchChapters, deleteChapter } = useChapterStore();

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchChapters(storyId);
    }
  }, [storyId, fetchStory, fetchChapters]);

  // 删除章节
  const handleDelete = async (chapterId: string, title: string) => {
    if (window.confirm(`确定要删除章节「${title || '未命名'}」吗？此操作不可恢复。`)) {
      try {
        await deleteChapter(storyId!, chapterId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // 格式化日期
  const formatDate = (dateStr: string) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleString('zh-CN');
  };

  // 获取章节标题
  const getChapterTitle = (chapter: any) => {
    return chapter.title || `第 ${chapter.chapter_number} 章`;
  };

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
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate(`/stories/${storyId}`)}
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
              章节管理
            </h1>
            <p 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0'
              }}
            >
              {currentStory?.name || '加载中...'}
            </p>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* 统计信息 */}
        <div 
          className="flex items-center justify-between mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          <span 
            style={{ 
              fontSize: 'var(--text-sm)',
              color: 'var(--color-text-secondary)'
            }}
          >
            共 {chapters.length} 个章节
          </span>
        </div>

        {/* 章节列表 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : chapters.length === 0 ? (
          <div 
            className="empty-state"
            style={{ padding: 'var(--space-16) var(--space-6)' }}
          >
            <div 
              className="empty-state-icon"
              style={{ 
                width: '5rem',
                height: '5rem',
                marginBottom: 'var(--space-6)',
                background: 'linear-gradient(135deg, rgba(217, 119, 87, 0.1), rgba(217, 119, 87, 0.2))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-primary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
            </div>
            <h3 
              className="empty-state-title"
              style={{ 
                fontSize: 'var(--text-2xl)',
                marginBottom: 'var(--space-3)'
              }}
            >
              暂无章节
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              通过故事编写对话功能，让 AI 帮你生成章节内容
            </p>
            <button
              onClick={() => navigate(`/stories/${storyId}/chat`)}
              className="btn btn-primary btn-lg"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                padding: 'var(--space-4) var(--space-8)'
              }}
            >
              <svg 
                className="w-6 h-6" 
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
              开始编写
            </button>
          </div>
        ) : (
          <div 
            className="space-y-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {chapters.map((chapter, index) => (
              <div
                key={chapter.id}
                className="card"
                style={{ 
                  animationDelay: `${index * 50}ms`,
                  animation: 'slideUp 0.5s var(--ease-out) forwards',
                  opacity: 0
                }}
              >
                <div className="flex items-start gap-4">
                  {/* 章节序号 */}
                  <div 
                    className="flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center"
                    style={{ 
                      backgroundColor: 'var(--color-primary-50)',
                      color: 'var(--color-primary)'
                    }}
                  >
                    <span 
                      style={{ 
                        fontFamily: 'var(--font-heading)',
                        fontSize: 'var(--text-lg)',
                        fontWeight: 'var(--font-bold)'
                      }}
                    >
                      {chapter.chapter_number}
                    </span>
                  </div>

                  {/* 章节信息 */}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="flex items-center gap-2 mb-2">
                      <h3 
                        style={{ 
                          fontFamily: 'var(--font-heading)',
                          fontSize: 'var(--text-base)',
                          fontWeight: 'var(--font-semibold)',
                          color: 'var(--color-gray-800)',
                          margin: 0
                        }}
                      >
                        {getChapterTitle(chapter)}
                      </h3>
                      <span 
                        className="tag"
                        style={{ 
                          backgroundColor: chapter.status === 'saved' 
                            ? 'rgba(120, 140, 93, 0.1)' 
                            : 'var(--color-gray-100)',
                          color: chapter.status === 'saved' 
                            ? 'var(--color-success-dark)' 
                            : 'var(--color-gray-600)',
                          fontSize: 'var(--text-xs)'
                        }}
                      >
                        {chapter.status === 'saved' ? '已保存' : chapter.status}
                      </span>
                    </div>
                    
                    {chapter.summary && (
                      <p 
                        style={{ 
                          fontSize: 'var(--text-sm)',
                          color: 'var(--color-text-secondary)',
                          margin: '0 0 var(--space-2)',
                          lineHeight: 'var(--leading-relaxed)',
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden'
                        }}
                      >
                        {chapter.summary}
                      </p>
                    )}

                    <div className="flex items-center gap-4">
                      <span 
                        style={{ 
                          fontSize: 'var(--text-xs)',
                          color: 'var(--color-text-tertiary)'
                        }}
                      >
                        字数: {chapter.word_count}
                      </span>
                      <span 
                        style={{ 
                          fontSize: 'var(--text-xs)',
                          color: 'var(--color-text-tertiary)'
                        }}
                      >
                        创建时间: {formatDate(chapter.created_at)}
                      </span>
                    </div>
                  </div>

                  {/* 操作按钮 */}
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => navigate(`/stories/${storyId}/chapters/${chapter.id}`)}
                      className="btn btn-ghost btn-sm"
                      style={{ 
                        display: 'flex',
                        alignItems: 'center',
                        gap: 'var(--space-1)',
                        color: 'var(--color-primary)'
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
                          d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                        />
                      </svg>
                      编辑
                    </button>
                    <button
                      onClick={() => handleDelete(chapter.id, getChapterTitle(chapter))}
                      className="btn btn-ghost btn-sm"
                      style={{ 
                        display: 'flex',
                        alignItems: 'center',
                        gap: 'var(--space-1)',
                        color: 'var(--color-error)'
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
                      删除
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

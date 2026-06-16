/**
 * 章节编辑页面
 *
 * 展示章节的完整内容，支持编辑标题、内容和摘要。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 大文本编辑区域，便于阅读和编辑
 * - 微交动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useChapterStore } from '../stores/chapterStore';
import { useStoryStore } from '../stores/storyStore';

export default function ChapterEditPage() {
  const { storyId, chapterId } = useParams<{ storyId: string; chapterId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const { currentChapter, loading, fetchChapter, updateChapter, clearCurrent } = useChapterStore();

  // 编辑状态
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [editSummary, setEditSummary] = useState('');
  const [saving, setSaving] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  useEffect(() => {
    if (storyId && chapterId) {
      fetchStory(storyId);
      fetchChapter(storyId, chapterId);
    }
    return () => clearCurrent();
  }, [storyId, chapterId, fetchStory, fetchChapter, clearCurrent]);

  // 当章节数据加载完成后，初始化编辑状态
  useEffect(() => {
    if (currentChapter) {
      setEditTitle(currentChapter.title || '');
      setEditContent(currentChapter.content || '');
      setEditSummary(currentChapter.summary || '');
    }
  }, [currentChapter]);

  // 检测内容变化
  useEffect(() => {
    if (currentChapter) {
      const changed = 
        editTitle !== (currentChapter.title || '') ||
        editContent !== (currentChapter.content || '') ||
        editSummary !== (currentChapter.summary || '');
      setHasChanges(changed);
    }
  }, [editTitle, editContent, editSummary, currentChapter]);

  // 保存章节
  const handleSave = async () => {
    if (!storyId || !chapterId) return;
    
    setSaving(true);
    try {
      await updateChapter(storyId, chapterId, {
        title: editTitle || undefined,
        content: editContent || undefined,
        summary: editSummary || undefined,
      });
      setHasChanges(false);
    } catch {
      console.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  // 格式化日期
  const formatDate = (dateStr: string) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleString('zh-CN');
  };

  if (loading || !currentChapter) {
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
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate(`/stories/${storyId}/chapters`)}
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
            返回列表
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
                margin: 0
              }}
            >
              编辑章节
            </h1>
            <p 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0'
              }}
            >
              {currentStory?.name || '加载中...'} - 第 {currentChapter.chapter_number} 章
            </p>
          </div>
          <div className="flex items-center gap-2">
            {hasChanges && (
              <span 
                style={{ 
                  fontSize: 'var(--text-xs)',
                  color: 'var(--color-warning)'
                }}
              >
                未保存的更改
              </span>
            )}
            <button
              onClick={handleSave}
              disabled={!hasChanges || saving}
              className={`btn btn-primary btn-md ${saving ? 'btn-loading' : ''}`}
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                opacity: (!hasChanges || saving) ? 0.5 : 1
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
                  d="M5 13l4 4L19 7"
                />
              </svg>
              {saving ? '保存中...' : '保存'}
            </button>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        <div 
          className="space-y-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          {/* 章节信息卡片 */}
          <div className="card">
            <div 
              className="flex items-center gap-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
              <div 
                className="w-12 h-12 rounded-xl flex items-center justify-center"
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
                  {currentChapter.chapter_number}
                </span>
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span 
                    className="tag"
                    style={{ 
                      backgroundColor: currentChapter.status === 'saved' 
                        ? 'rgba(120, 140, 93, 0.1)' 
                        : 'var(--color-gray-100)',
                      color: currentChapter.status === 'saved' 
                        ? 'var(--color-success-dark)' 
                        : 'var(--color-gray-600)',
                      fontSize: 'var(--text-xs)'
                    }}
                  >
                    {currentChapter.status === 'saved' ? '已保存' : currentChapter.status}
                  </span>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text-secondary)'
                    }}
                  >
                    字数: {currentChapter.word_count}
                  </span>
                </div>
                <p 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-tertiary)',
                    margin: 'var(--space-1) 0 0'
                  }}
                >
                  创建时间: {formatDate(currentChapter.created_at)} | 
                  更新时间: {formatDate(currentChapter.updated_at)}
                </p>
              </div>
            </div>

            {/* 标题编辑 */}
            <div className="form-group" style={{ marginTop: 'var(--space-4)' }}>
              <label className="form-label">章节标题</label>
              <input
                type="text"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                placeholder={`第 ${currentChapter.chapter_number} 章`}
                className="input"
                style={{ fontSize: 'var(--text-lg)', fontWeight: 'var(--font-semibold)' }}
              />
            </div>
          </div>

          {/* 内容编辑卡片 */}
          <div className="card">
            <div 
              className="flex items-center gap-2 mb-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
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
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: 0
                }}
              >
                章节内容
              </h3>
            </div>
            <textarea
              value={editContent}
              onChange={(e) => setEditContent(e.target.value)}
              placeholder="输入章节内容..."
              style={{ 
                width: '100%',
                minHeight: '400px',
                padding: 'var(--space-4)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-lg)',
                fontSize: 'var(--text-base)',
                lineHeight: 'var(--leading-relaxed)',
                fontFamily: 'var(--font-body)',
                color: 'var(--color-text)',
                backgroundColor: 'var(--color-bg)',
                resize: 'vertical'
              }}
            />
          </div>

          {/* 摘要编辑卡片 */}
          <div className="card">
            <div 
              className="flex items-center gap-2 mb-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
              <svg 
                className="w-5 h-5" 
                style={{ color: 'var(--color-secondary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M4 6h16M4 12h16M4 18h7"
                />
              </svg>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: 0
                }}
              >
                章节摘要
              </h3>
            </div>
            <textarea
              value={editSummary}
              onChange={(e) => setEditSummary(e.target.value)}
              placeholder="输入章节摘要（可选）..."
              style={{ 
                width: '100%',
                minHeight: '120px',
                padding: 'var(--space-4)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-lg)',
                fontSize: 'var(--text-sm)',
                lineHeight: 'var(--leading-relaxed)',
                fontFamily: 'var(--font-body)',
                color: 'var(--color-text)',
                backgroundColor: 'var(--color-bg)',
                resize: 'vertical'
              }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

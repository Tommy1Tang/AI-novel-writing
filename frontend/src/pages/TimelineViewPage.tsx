/**
 * 时间线总览页面
 *
 * 以可视化时间线 + 表格列表展示故事章节的时间跨度与季节信息。
 * - 顶部：当前进度与总跨度摘要
 * - 中部：SVG 时间线图表（TimelineChart）
 * - 底部：按季节筛选的章节详情表格（点击行跳转章节编辑）
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTimeStore } from '../stores/timeStore';
import TimelineChart from '../components/TimelineChart';
import type { ChapterTimeline } from '../api/timeApi';

/** 季节列表 */
const SEASONS = ['春', '夏', '秋', '冬'] as const;

/** 季节 Tag 颜色映射 */
const SEASON_TAG_COLOR: Record<string, string> = {
  '春': 'var(--color-tertiary)',
  '夏': 'var(--color-error)',
  '秋': 'var(--color-warning)',
  '冬': 'var(--color-info)',
};

const SEASON_TAG_BG: Record<string, string> = {
  '春': 'rgba(86, 111, 71, 0.1)',
  '夏': 'rgba(196, 90, 58, 0.1)',
  '秋': 'rgba(217, 119, 87, 0.1)',
  '冬': 'rgba(106, 155, 204, 0.1)',
};

/** 跨度颜色 */
const SPAN_TAG_COLOR = (v: number) => {
  if (v > 7) return { bg: 'rgba(196, 90, 58, 0.1)', color: 'var(--color-error)' };
  if (v > 3) return { bg: 'rgba(217, 119, 87, 0.1)', color: 'var(--color-warning)' };
  return { bg: 'rgba(86, 111, 71, 0.1)', color: 'var(--color-tertiary)' };
};

export default function TimelineViewPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { timeline, timelineMeta, loading, fetchTimeline } = useTimeStore();
  const [seasonFilter, setSeasonFilter] = useState<string>('all');
  const [fetching, setFetching] = useState(false);
  const [sortAsc, setSortAsc] = useState<boolean | null>(null);

  // ── 初始化数据 ──
  useEffect(() => {
    if (!storyId) return;
    setFetching(true);
    fetchTimeline(storyId, 20).finally(() => setFetching(false));
  }, [storyId]);

  // ── 按季节过滤 + 排序 ──
  const filteredData = useMemo(() => {
    let data = seasonFilter === 'all' ? timeline : timeline.filter((t) => t.start?.season === seasonFilter);
    if (sortAsc === true) {
      data = [...data].sort((a, b) => a.days_span - b.days_span);
    } else if (sortAsc === false) {
      data = [...data].sort((a, b) => b.days_span - a.days_span);
    }
    return data;
  }, [timeline, seasonFilter, sortAsc]);

  // ── 各季节统计（用于 Filter 按钮上的计数） ──
  const seasonCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const t of timeline) {
      const s = t.start?.season;
      if (s) counts[s] = (counts[s] || 0) + 1;
    }
    return counts;
  }, [timeline]);

  if (!storyId) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: 'var(--color-bg-secondary)' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-base)' }}>故事ID缺失</p>
      </div>
    );
  }

  const isLoading = loading || fetching;

  // 构建显示时间文本
  const formatTimeParts = (t: ChapterTimeline['start'] | ChapterTimeline['end']) => {
    if (!t) return '';
    const parts: string[] = [];
    if (t.season) parts.push(t.season);
    if (t.month) parts.push(`${t.month}月`);
    if (t.day) parts.push(`${t.day}日`);
    return parts.join(' ');
  };

  const handleSortToggle = () => {
    if (sortAsc === null) setSortAsc(true);
    else if (sortAsc === true) setSortAsc(false);
    else setSortAsc(null);
  };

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
            onClick={() => navigate(`/stories/${storyId}/time`)}
            className="btn btn-ghost btn-sm"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-secondary)',
            }}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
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
              <svg className="w-6 h-6" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
              故事时间线总览
            </h1>
            <p
              style={{
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0',
              }}
            >
              章节时间跨度与季节信息
            </p>
          </div>
        </div>
      </header>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {isLoading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
            {/* ── 摘要栏 ── */}
            {timelineMeta && (
              <div
                className="card"
                style={{
                  animation: 'slideUp 0.5s var(--ease-out) forwards',
                  opacity: 0,
                  padding: 'var(--space-3) var(--space-4)',
                }}
              >
                <div className="flex items-center gap-4" style={{ flexWrap: 'wrap' }}>
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                    <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>当前进度：</span>
                    <span style={{ fontSize: 'var(--text-sm)', fontWeight: 'var(--font-semibold)', color: 'var(--color-gray-800)' }}>
                      第{timelineMeta.current_chapter}章
                    </span>
                  </div>
                  <span style={{ color: 'var(--color-border)' }}>|</span>
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" style={{ color: 'var(--color-tertiary)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>总时间跨度：</span>
                    <span style={{ fontSize: 'var(--text-sm)', fontWeight: 'var(--font-semibold)', color: 'var(--color-gray-800)' }}>
                      {timelineMeta.total_span}天
                    </span>
                  </div>
                  <span style={{ color: 'var(--color-border)' }}>|</span>
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" style={{ color: 'var(--color-warning)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                    </svg>
                    <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>章节总数：</span>
                    <span style={{ fontSize: 'var(--text-sm)', fontWeight: 'var(--font-semibold)', color: 'var(--color-gray-800)' }}>
                      {timeline.length}章
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* ── 图表区域 ── */}
            <div
              className="card"
              style={{
                animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards',
                opacity: 0,
                overflow: 'hidden',
              }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                  时间线图谱
                </h2>
              </div>
              {timeline.length > 0 ? (
                <TimelineChart
                  data={filteredData}
                  onChapterClick={(ch) =>
                    navigate(`/stories/${storyId}/chapters/${ch.chapter_id}`)
                  }
                />
              ) : (
                <div
                  className="empty-state"
                  style={{ padding: 'var(--space-12) var(--space-6)' }}
                >
                  <div
                    className="empty-state-icon"
                    style={{
                      width: '5rem',
                      height: '5rem',
                      marginBottom: 'var(--space-6)',
                      background: 'linear-gradient(135deg, rgba(106, 155, 204, 0.1), rgba(106, 155, 204, 0.2))',
                      borderRadius: 'var(--radius-2xl)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    <svg className="w-10 h-10" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                    </svg>
                  </div>
                  <h3
                    className="empty-state-title"
                    style={{ fontSize: 'var(--text-2xl)', marginBottom: 'var(--space-3)' }}
                  >
                    暂无时间线数据
                  </h3>
                  <p
                    className="empty-state-description"
                    style={{ fontSize: 'var(--text-lg)', maxWidth: '32rem', marginBottom: 'var(--space-8)' }}
                  >
                    请先推进时间，生成章节时间线
                  </p>
                  <button
                    onClick={() => navigate(`/stories/${storyId}/time`)}
                    className="btn btn-primary btn-lg"
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', padding: 'var(--space-4) var(--space-8)' }}
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    前往时间管理
                  </button>
                </div>
              )}
            </div>

            {/* ── 季节筛选 ── */}
            <div
              className="flex items-center gap-2"
              style={{ animation: 'slideUp 0.5s var(--ease-out) 0.15s forwards', opacity: 0 }}
            >
              <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginRight: 'var(--space-1)' }}>
                筛选季节：
              </span>
              <div className="flex gap-2">
                <button
                  onClick={() => setSeasonFilter('all')}
                  className="btn btn-sm"
                  style={{
                    backgroundColor: seasonFilter === 'all' ? 'var(--color-primary)' : 'var(--color-bg)',
                    color: seasonFilter === 'all' ? 'white' : 'var(--color-text)',
                    border: `1px solid ${seasonFilter === 'all' ? 'var(--color-primary)' : 'var(--color-border)'}`,
                    boxShadow: seasonFilter === 'all' ? 'var(--shadow-primary)' : 'none',
                    transition: 'var(--transition-normal)',
                  }}
                >
                  全部 ({timeline.length})
                </button>
                {SEASONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => setSeasonFilter(s)}
                    className="btn btn-sm"
                    style={{
                      backgroundColor: seasonFilter === s ? 'var(--color-primary)' : 'var(--color-bg)',
                      color: seasonFilter === s ? 'white' : 'var(--color-text)',
                      border: `1px solid ${seasonFilter === s ? 'var(--color-primary)' : 'var(--color-border)'}`,
                      boxShadow: seasonFilter === s ? 'var(--shadow-primary)' : 'none',
                      transition: 'var(--transition-normal)',
                    }}
                  >
                    {s} {seasonCounts[s] ? `(${seasonCounts[s]})` : ''}
                  </button>
                ))}
              </div>
            </div>

            {/* ── 章节详情表格 ── */}
            <div
              className="card"
              style={{
                animation: 'slideUp 0.5s var(--ease-out) 0.2s forwards',
                opacity: 0,
                overflow: 'hidden',
              }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-primary)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                  </svg>
                  章节详情
                </h2>
              </div>

              {filteredData.length === 0 ? (
                <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
                  <p style={{ color: 'var(--color-text-tertiary)', fontSize: 'var(--text-sm)' }}>没有匹配的章节</p>
                </div>
              ) : (
                <>
                  {/* 表头 */}
                  <div
                    className="grid"
                    style={{
                      gridTemplateColumns: '80px 1fr 1fr 80px 80px 1fr',
                      gap: 'var(--space-2)',
                      padding: 'var(--space-2) var(--space-3)',
                      backgroundColor: 'var(--color-gray-50)',
                      borderRadius: 'var(--radius-lg)',
                      marginBottom: 'var(--space-2)',
                      fontSize: 'var(--text-xs)',
                      fontWeight: 'var(--font-semibold)',
                      color: 'var(--color-text-tertiary)',
                      textTransform: 'uppercase',
                      letterSpacing: '0.05em',
                    }}
                  >
                    <span>章节</span>
                    <span>起始时间</span>
                    <span>结束时间</span>
                    <span
                      style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 'var(--space-1)', userSelect: 'none' }}
                      onClick={handleSortToggle}
                    >
                      跨度
                      <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        {sortAsc === null ? (
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
                        ) : sortAsc ? (
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                        ) : (
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                        )}
                      </svg>
                    </span>
                    <span>季节</span>
                    <span>时间摘要</span>
                  </div>

                  {/* 数据行 */}
                  {filteredData.map((record, index) => {
                    const spanColor = SPAN_TAG_COLOR(record.days_span);
                    const season = record.start?.season;
                    return (
                      <div
                        key={record.chapter_number}
                        className="card-interactive"
                        style={{
                          display: 'grid',
                          gridTemplateColumns: '80px 1fr 1fr 80px 80px 1fr',
                          gap: 'var(--space-2)',
                          padding: 'var(--space-3)',
                          borderRadius: 'var(--radius-lg)',
                          backgroundColor: index % 2 === 0 ? 'transparent' : 'var(--color-gray-50)',
                          border: 'none',
                          cursor: 'pointer',
                          transition: 'background-color 0.15s ease',
                          fontSize: 'var(--text-sm)',
                          color: 'var(--color-gray-700)',
                          alignItems: 'center',
                          animation: 'slideUp 0.3s var(--ease-out) forwards',
                          opacity: 0,
                        }}
                        onClick={() =>
                          navigate(`/stories/${storyId}/chapters/${record.chapter_id}`)
                        }
                        onMouseEnter={(e) => {
                          (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(106, 155, 204, 0.05)';
                        }}
                        onMouseLeave={(e) => {
                          (e.currentTarget as HTMLElement).style.backgroundColor = index % 2 === 0 ? 'transparent' : 'var(--color-gray-50)';
                        }}
                      >
                        <span style={{ fontWeight: 'var(--font-semibold)', color: 'var(--color-gray-800)' }}>
                          第{record.chapter_number}章
                        </span>
                        <span style={{ color: formatTimeParts(record.start) ? 'var(--color-gray-600)' : 'var(--color-text-tertiary)' }}>
                          {formatTimeParts(record.start) || '—'}
                        </span>
                        <span style={{ color: formatTimeParts(record.end) ? 'var(--color-gray-600)' : 'var(--color-text-tertiary)' }}>
                          {formatTimeParts(record.end) || '—'}
                        </span>
                        <span
                          className="tag"
                          style={{
                            backgroundColor: spanColor.bg,
                            color: spanColor.color,
                            fontSize: 'var(--text-xs)',
                            justifySelf: 'start',
                          }}
                        >
                          {record.days_span}天
                        </span>
                        <span>
                          {season ? (
                            <span
                              className="tag"
                              style={{
                                backgroundColor: SEASON_TAG_BG[season] || 'var(--color-gray-100)',
                                color: SEASON_TAG_COLOR[season] || 'var(--color-text-secondary)',
                                fontSize: 'var(--text-xs)',
                              }}
                            >
                              {season}
                            </span>
                          ) : (
                            <span style={{ color: 'var(--color-text-tertiary)' }}>—</span>
                          )}
                        </span>
                        <span
                          style={{
                            color: record.time_summary ? 'var(--color-text-secondary)' : 'var(--color-text-tertiary)',
                            fontSize: 'var(--text-xs)',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                          }}
                        >
                          {record.time_summary || '—'}
                        </span>
                      </div>
                    );
                  })}
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

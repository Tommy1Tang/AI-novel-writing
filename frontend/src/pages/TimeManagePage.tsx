/**
 * 时间管理主页面
 *
 * 展示当前时间、季节信息、最近时间线，支持推进/设置时间操作。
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
import { useCharacterStore } from '../stores/characterStore';
import { timeApi, type CharacterTimeState, type UpcomingEvent, type UpcomingQuest } from '../api/timeApi';
import TimeDisplay from '../components/TimeDisplay';
import TimeAdvanceModal from '../components/TimeAdvanceModal';
import TimeSetModal from '../components/TimeSetModal';

// 季节颜色映射
const SEASON_COLOR_MAP: Record<string, string> = {
  spring: 'var(--color-tertiary)',
  summer: 'var(--color-error)',
  autumn: 'var(--color-warning)',
  winter: 'var(--color-info)',
};

const SEASON_BG_MAP: Record<string, string> = {
  spring: 'rgba(86, 111, 71, 0.1)',
  summer: 'rgba(196, 90, 58, 0.1)',
  autumn: 'rgba(217, 119, 87, 0.1)',
  winter: 'rgba(106, 155, 204, 0.1)',
};

const SEASON_LABEL_MAP: Record<string, string> = {
  spring: '春',
  summer: '夏',
  autumn: '秋',
  winter: '冬',
};

export default function TimeManagePage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { calendar, timeline, timelineMeta, seasonConfigs, loading, fetchCalendar, fetchTimeline, fetchSeasonConfigs } = useTimeStore();
  const [advanceOpen, setAdvanceOpen] = useState(false);
  const [setOpen, setSetOpen] = useState(false);

  // ── 角色时间状态 ──
  const { characters, fetchCharacters } = useCharacterStore();
  const [characterTimeStates, setCharacterTimeStates] = useState<Record<string, CharacterTimeState>>({});
  const [timeStatesLoading, setTimeStatesLoading] = useState(false);

  // ── 即将发生的事件/任务 ──
  const [upcomingEvents, setUpcomingEvents] = useState<UpcomingEvent[]>([]);
  const [upcomingQuests, setUpcomingQuests] = useState<UpcomingQuest[]>([]);
  const [upcomingLoading, setUpcomingLoading] = useState(false);

  // ── 角色年龄折叠面板 ──
  const [agePanelOpen, setAgePanelOpen] = useState(true);

  useEffect(() => {
    if (!storyId) return;
    fetchCalendar(storyId);
    fetchTimeline(storyId, 10);
    fetchSeasonConfigs(storyId);
    fetchCharacters(storyId);
    // 获取即将发生的事件/任务
    setUpcomingLoading(true);
    timeApi.getUpcoming(storyId).then(r => {
      setUpcomingEvents(r.upcoming_events);
      setUpcomingQuests(r.upcoming_quests);
    }).catch(() => {}).finally(() => setUpcomingLoading(false));
  }, [storyId]);

  // 获取所有角色的时间状态
  useEffect(() => {
    if (!storyId || characters.length === 0) return;
    let cancelled = false;
    const fetchAll = async () => {
      setTimeStatesLoading(true);
      const results: Record<string, CharacterTimeState> = {};
      try {
        await Promise.all(
          characters.map(async (char) => {
            try {
              const data = await timeApi.getCharacterTimeStates(storyId, char.id);
              const list = Array.isArray(data) ? data : (data as any)?.items || [];
              // 取最新一条作为当前时间状态
              if (list.length > 0) {
                results[char.id] = list[list.length - 1];
              }
            } catch {
              // 跳过没有时间状态的角色
            }
          }),
        );
        if (!cancelled) setCharacterTimeStates(results);
      } finally {
        if (!cancelled) setTimeStatesLoading(false);
      }
    };
    fetchAll();
    return () => { cancelled = true; };
  }, [storyId, characters]);

  // 统计数据
  const stats = useMemo(() => {
    const totalDays = calendar?.total_days ?? 1;
    const avgDays = timeline.length > 0
      ? ((timelineMeta?.total_span ?? 0) / timeline.length)
      : 0;
    // 按季节统计章节数
    const seasonCount: Record<string, number> = {};
    timeline.forEach((t) => {
      const season = t.start?.season || 'unknown';
      seasonCount[season] = (seasonCount[season] || 0) + 1;
    });
    return { totalDays, avgDays, seasonCount };
  }, [calendar, timeline, timelineMeta]);

  if (!storyId) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: 'var(--color-bg-secondary)' }}>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-base)' }}>故事ID缺失</p>
      </div>
    );
  }

  const currentSeason = calendar?.season;
  const seasonCfg = seasonConfigs.find((s) => s.season === currentSeason);

  // 时间线指示点颜色
  const getTimelineColor = (daysSpan: number) => {
    if (daysSpan > 7) return 'var(--color-error)';
    if (daysSpan > 3) return 'var(--color-warning)';
    return 'var(--color-info)';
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
            onClick={() => navigate(`/stories/${storyId}`)}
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
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              时间管理
            </h1>
            <p
              style={{
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0',
              }}
            >
              故事时间轴与进度管理
            </p>
          </div>
        </div>
      </header>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
            {/* ── 当前时间卡片 ── */}
            <div
              className="card"
              style={{ animation: 'slideUp 0.5s var(--ease-out) forwards', opacity: 0 }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  当前时间
                </h2>
                <div className="flex items-center gap-2" style={{ flexWrap: 'wrap' }}>
                  <button
                    onClick={() => setAdvanceOpen(true)}
                    className="btn btn-primary btn-sm"
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    推进时间
                  </button>
                  <button
                    onClick={() => setSetOpen(true)}
                    className="btn btn-ghost btn-sm"
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)', color: 'var(--color-text-secondary)' }}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    </svg>
                    设置时间
                  </button>
                  <button
                    onClick={() => navigate(`/stories/${storyId}/time/timeline`)}
                    className="btn btn-ghost btn-sm"
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)', color: 'var(--color-text-secondary)' }}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                    </svg>
                    时间线
                  </button>
                  <button
                    onClick={() => navigate(`/stories/${storyId}/time/config`)}
                    className="btn btn-ghost btn-sm"
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)', color: 'var(--color-text-secondary)' }}
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    </svg>
                    配置
                  </button>
                </div>
              </div>
              <div
                style={{
                  fontSize: 'var(--text-2xl)',
                  fontWeight: 'var(--font-semibold)',
                  fontFamily: 'var(--font-heading)',
                  marginBottom: 'var(--space-2)',
                }}
              >
                <TimeDisplay time={calendar} format="full" />
              </div>
              <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                总天数：第{calendar?.total_days || 1}天 · 当前章节：第{calendar?.current_chapter || 0}章
              </div>
            </div>

            {/* ── 季节信息卡片 ── */}
            {seasonCfg && (
              <div
                className="card"
                style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
              >
                <div className="card-header">
                  <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                    <svg className="w-5 h-5" style={{ color: SEASON_COLOR_MAP[currentSeason || ''] || 'var(--color-text-secondary)' }} fill="currentColor" viewBox="0 0 24 24">
                      <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                    </svg>
                    当前季节：{currentSeason}
                  </h2>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                  <div className="flex items-center gap-2">
                    <span className="tag tag-info" style={{ fontSize: 'var(--text-xs)' }}>天气</span>
                    <span style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-sm)' }}>
                      {seasonCfg.weather?.length ? seasonCfg.weather.join('、') : '晴朗'}
                    </span>
                  </div>
                  {seasonCfg.festivals?.length > 0 && (
                    <div className="flex items-center gap-2">
                      <span className="tag tag-warning" style={{ fontSize: 'var(--text-xs)' }}>节日</span>
                      <span style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-sm)' }}>
                        {seasonCfg.festivals.join('、')}
                      </span>
                    </div>
                  )}
                  {seasonCfg.descriptions?.length > 0 && (
                    <div className="flex items-center gap-2">
                      <span className="tag tag-success" style={{ fontSize: 'var(--text-xs)' }}>描写参考</span>
                      <span style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-sm)' }}>
                        {seasonCfg.descriptions[0]}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* ── 即将发生的事件/任务 ── */}
            <div
              className="card"
              style={{ animation: 'slideUp 0.5s var(--ease-out) 0.15s forwards', opacity: 0 }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-warning)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                  </svg>
                  即将发生
                </h2>
                {upcomingLoading && <span className="spinner-sm" />}
              </div>
              {(upcomingEvents.length === 0 && upcomingQuests.length === 0) ? (
                <div style={{ textAlign: 'center', padding: 'var(--space-6)', color: 'var(--color-text-tertiary)', fontSize: 'var(--text-sm)' }}>
                  <svg
                    className="w-10 h-10"
                    style={{ margin: '0 auto var(--space-3)', color: 'var(--color-text-tertiary)', opacity: 0.4 }}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                  </svg>
                  <p style={{ margin: 0 }}>暂无即将发生的事件或任务</p>
                  <p style={{ margin: 'var(--space-1) 0 0', fontSize: 'var(--text-xs)' }}>
                    在事件中设置「触发总天数」或在任务中设置「开始总天数」后，到时间将自动触发
                  </p>
                </div>
              ) : (
                <div>
                  {/* 事件列表 */}
                  {upcomingEvents.length > 0 && (
                    <>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-tertiary)', marginBottom: 'var(--space-2)', padding: '0 var(--space-1)' }}>
                        即将触发的事件
                      </div>
                      {upcomingEvents.map((evt, i) => (
                        <div
                          key={evt.id}
                          className="flex items-center justify-between"
                          style={{
                            padding: 'var(--space-2) var(--space-1)',
                            borderBottom: i < upcomingEvents.length - 1 ? '1px solid var(--color-border)' : 'none',
                          }}
                        >
                          <div className="flex items-center gap-2" style={{ minWidth: 0, flex: 1 }}>
                            <span
                              className="tag tag-warning"
                              style={{ fontSize: 'var(--text-xs)', flexShrink: 0 }}
                            >
                              事件
                            </span>
                            <span style={{ color: 'var(--color-gray-800)', fontSize: 'var(--text-sm)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              {evt.name}
                            </span>
                          </div>
                          <span
                            className="tag"
                            style={{
                              backgroundColor: evt.days_remaining <= 7 ? 'rgba(196, 90, 58, 0.1)' : 'rgba(86, 111, 71, 0.1)',
                              color: evt.days_remaining <= 7 ? 'var(--color-error)' : 'var(--color-tertiary)',
                              fontSize: 'var(--text-xs)',
                              flexShrink: 0,
                              marginLeft: 'var(--space-2)',
                            }}
                          >
                            {evt.days_remaining > 0 ? `${evt.days_remaining}天后` : '今日'}
                          </span>
                        </div>
                      ))}
                    </>
                  )}
                  {/* 任务列表 */}
                  {upcomingQuests.length > 0 && (
                    <>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-tertiary)', marginBottom: 'var(--space-2)', padding: '0 var(--space-1)', marginTop: upcomingEvents.length > 0 ? 'var(--space-3)' : 0 }}>
                        即将解锁的任务
                      </div>
                      {upcomingQuests.map((q, i) => (
                        <div
                          key={q.id}
                          className="flex items-center justify-between"
                          style={{
                            padding: 'var(--space-2) var(--space-1)',
                            borderBottom: i < upcomingQuests.length - 1 ? '1px solid var(--color-border)' : 'none',
                          }}
                        >
                          <div className="flex items-center gap-2" style={{ minWidth: 0, flex: 1 }}>
                            <span
                              className="tag tag-info"
                              style={{ fontSize: 'var(--text-xs)', flexShrink: 0 }}
                            >
                              任务
                            </span>
                            <span style={{ color: 'var(--color-gray-800)', fontSize: 'var(--text-sm)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              {q.name}
                            </span>
                          </div>
                          <span
                            className="tag"
                            style={{
                              backgroundColor: q.days_remaining <= 7 ? 'rgba(196, 90, 58, 0.1)' : 'rgba(86, 111, 71, 0.1)',
                              color: q.days_remaining <= 7 ? 'var(--color-error)' : 'var(--color-tertiary)',
                              fontSize: 'var(--text-xs)',
                              flexShrink: 0,
                              marginLeft: 'var(--space-2)',
                            }}
                          >
                            {q.days_remaining > 0 ? `${q.days_remaining}天后` : '今日'}
                          </span>
                        </div>
                      ))}
                    </>
                  )}
                </div>
              )}
            </div>

            {/* ── 最近时间线 ── */}
            <div
              className="card"
              style={{ animation: 'slideUp 0.5s var(--ease-out) 0.2s forwards', opacity: 0 }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-info)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                  最近时间线
                </h2>
              </div>
              {timeline.length > 0 ? (
                <div>
                  {timeline.map((t, index) => (
                    <div
                      key={t.chapter_number}
                      className="flex items-start"
                      style={{
                        padding: 'var(--space-3) 0',
                        borderBottom: index < timeline.length - 1 ? '1px solid var(--color-border)' : 'none',
                      }}
                    >
                      {/* 时间线指示点 */}
                      <div
                        style={{
                          display: 'flex',
                          flexDirection: 'column',
                          alignItems: 'center',
                          marginRight: 'var(--space-4)',
                          paddingTop: 'var(--space-1)',
                        }}
                      >
                        <div
                          style={{
                            width: '12px',
                            height: '12px',
                            borderRadius: '50%',
                            backgroundColor: getTimelineColor(t.days_span),
                            border: '2px solid var(--color-bg)',
                            boxShadow: `0 0 0 2px ${getTimelineColor(t.days_span)}`,
                            flexShrink: 0,
                          }}
                        />
                        {index < timeline.length - 1 && (
                          <div
                            style={{
                              width: '2px',
                              flex: 1,
                              backgroundColor: 'var(--color-border)',
                              marginTop: 'var(--space-1)',
                            }}
                          />
                        )}
                      </div>
                      {/* 时间线内容 */}
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div className="flex items-center gap-2" style={{ flexWrap: 'wrap' }}>
                          <span
                            style={{
                              fontFamily: 'var(--font-heading)',
                              fontWeight: 'var(--font-semibold)',
                              color: 'var(--color-gray-800)',
                              fontSize: 'var(--text-sm)',
                            }}
                          >
                            第{t.chapter_number}章
                          </span>
                          <span style={{ color: 'var(--color-text-tertiary)' }}>|</span>
                          <span
                            className="tag"
                            style={{
                              backgroundColor: `${getTimelineColor(t.days_span)}20`,
                              color: getTimelineColor(t.days_span),
                              fontSize: 'var(--text-xs)',
                            }}
                          >
                            {t.days_span}天
                          </span>
                          {t.time_summary && (
                            <span style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-sm)' }}>
                              — {t.time_summary}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                  {timelineMeta && (
                    <div
                      style={{
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-tertiary)',
                        paddingTop: 'var(--space-3)',
                        borderTop: '1px solid var(--color-border)',
                        marginTop: 'var(--space-2)',
                      }}
                    >
                      总跨度：{timelineMeta.total_span}天
                    </div>
                  )}
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: 'var(--space-8)', color: 'var(--color-text-tertiary)' }}>
                  <svg
                    className="w-12 h-12"
                    style={{ margin: '0 auto var(--space-4)', color: 'var(--color-text-tertiary)', opacity: 0.5 }}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                  <p style={{ margin: 0, fontSize: 'var(--text-sm)' }}>暂无时间线数据</p>
                </div>
              )}
            </div>

            {/* ── 时间统计面板 ── */}
            <div
              className="card"
              style={{ animation: 'slideUp 0.5s var(--ease-out) 0.25s forwards', opacity: 0 }}
            >
              <div className="card-header">
                <h2 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <svg className="w-5 h-5" style={{ color: 'var(--color-primary)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                  时间统计
                </h2>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="card" style={{ padding: 'var(--space-4)', textAlign: 'center', backgroundColor: 'var(--color-bg)' }}>
                  <div style={{ fontSize: 'var(--text-3xl)', fontWeight: 'var(--font-bold)', color: 'var(--color-primary)', fontFamily: 'var(--font-heading)', lineHeight: 1, marginBottom: 'var(--space-2)' }}>
                    {stats.totalDays}
                  </div>
                  <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>故事总天数</div>
                </div>
                <div className="card" style={{ padding: 'var(--space-4)', textAlign: 'center', backgroundColor: 'var(--color-bg)' }}>
                  <div style={{ fontSize: 'var(--text-3xl)', fontWeight: 'var(--font-bold)', color: 'var(--color-info)', fontFamily: 'var(--font-heading)', lineHeight: 1, marginBottom: 'var(--space-2)' }}>
                    {Number(stats.avgDays.toFixed(1))}
                  </div>
                  <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>平均每章天数</div>
                </div>
                <div className="card" style={{ padding: 'var(--space-4)', textAlign: 'center', backgroundColor: 'var(--color-bg)' }}>
                  <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginBottom: 'var(--space-3)' }}>季节分布</div>
                  <div className="flex items-center justify-center gap-2" style={{ flexWrap: 'wrap' }}>
                    {Object.entries(stats.seasonCount).map(([season, count]) => (
                      <span
                        key={season}
                        className="tag"
                        style={{
                          backgroundColor: SEASON_BG_MAP[season] || 'var(--color-gray-100)',
                          color: SEASON_COLOR_MAP[season] || 'var(--color-text-secondary)',
                          fontSize: 'var(--text-xs)',
                        }}
                      >
                        {(SEASON_LABEL_MAP[season] || season)} × {count}
                      </span>
                    ))}
                    {Object.keys(stats.seasonCount).length === 0 && (
                      <span style={{ color: 'var(--color-text-tertiary)', fontSize: 'var(--text-sm)' }}>暂无数据</span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* ── 角色年龄追踪（折叠面板） ── */}
            <div
              className="card"
              style={{ animation: 'slideUp 0.5s var(--ease-out) 0.3s forwards', opacity: 0 }}
            >
              <button
                onClick={() => setAgePanelOpen(!agePanelOpen)}
                className="flex items-center justify-between w-full"
                style={{
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  padding: 0,
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-lg)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  paddingBottom: agePanelOpen ? 'var(--space-4)' : 0,
                  borderBottom: agePanelOpen ? '1px solid var(--color-border)' : 'none',
                  marginBottom: agePanelOpen ? 'var(--space-4)' : 0,
                  transition: 'all 0.3s var(--ease-out)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                }}
              >
                <span className="flex items-center gap-2">
                  <svg className="w-5 h-5" style={{ color: 'var(--color-tertiary)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                  </svg>
                  角色年龄追踪
                  {timeStatesLoading && (
                    <span className="spinner-sm" style={{ display: 'inline-block', marginLeft: 'var(--space-1)' }} />
                  )}
                </span>
                <svg
                  className="w-5 h-5"
                  style={{
                    color: 'var(--color-text-tertiary)',
                    transform: agePanelOpen ? 'rotate(180deg)' : 'rotate(0deg)',
                    transition: 'transform 0.3s var(--ease-out)',
                  }}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {agePanelOpen && (
                <div style={{ animation: 'slideUp 0.3s var(--ease-out) forwards' }}>
                  {characters.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: 'var(--space-4)', color: 'var(--color-text-tertiary)', fontSize: 'var(--text-sm)' }}>
                      暂无角色数据
                    </div>
                  ) : (
                    characters.map((char, index) => {
                      const ts = characterTimeStates[char.id];
                      return (
                        <div
                          key={char.id}
                          className="flex items-center justify-between"
                          style={{
                            padding: 'var(--space-3) 0',
                            borderBottom: index < characters.length - 1 ? '1px solid var(--color-border)' : 'none',
                          }}
                        >
                          <div className="flex items-center gap-2">
                            <span
                              className="tag"
                              style={{
                                backgroundColor: char.character_type === 'protagonist' ? 'rgba(217, 119, 87, 0.1)' : 'var(--color-gray-100)',
                                color: char.character_type === 'protagonist' ? 'var(--color-warning-dark)' : 'var(--color-text-secondary)',
                                fontSize: 'var(--text-xs)',
                              }}
                            >
                              {char.character_type === 'protagonist' ? '主角' : 'NPC'}
                            </span>
                            <span style={{ color: 'var(--color-gray-800)', fontSize: 'var(--text-sm)' }}>{char.name}</span>
                          </div>
                          <span style={{ color: ts ? 'var(--color-gray-700)' : 'var(--color-text-tertiary)', fontSize: 'var(--text-sm)' }}>
                            {ts
                              ? (ts.current_age != null ? `${ts.current_age}岁` : ts.age_in_days != null ? `${ts.age_in_days}天` : '—')
                              : '未追踪'}
                          </span>
                        </div>
                      );
                    })
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <TimeAdvanceModal storyId={storyId} open={advanceOpen} onClose={() => setAdvanceOpen(false)} />
      <TimeSetModal storyId={storyId} open={setOpen} onClose={() => setSetOpen(false)} />
    </div>
  );
}

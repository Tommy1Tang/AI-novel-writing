/**
 * 时间设置弹窗
 *
 * 用于手动设置时间（闪回、时间跳跃、直接指定时间点）。
 * 使用自定义 CSS 设计系统，零 antd 依赖。
 */

import { useState, useEffect } from 'react';
import { useTimeStore } from '../stores/timeStore';

interface TimeSetModalProps {
  storyId: string;
  open: boolean;
  onClose: () => void;
}

const PERIODS = ['morning', 'afternoon', 'evening', 'night'] as const;
const PERIOD_LABELS: Record<string, string> = {
  morning: '早晨',
  afternoon: '下午',
  evening: '傍晚',
  night: '夜晚',
};
const SEASONS = ['春', '夏', '秋', '冬'];

export default function TimeSetModal({ storyId, open, onClose }: TimeSetModalProps) {
  const { calendar, setTime, timeUnits } = useTimeStore();
  const [description, setDescription] = useState('');
  const [era, setEra] = useState('');
  const [year, setYear] = useState<number | null>(null);
  const [season, setSeason] = useState<string | null>(null);
  const [month, setMonth] = useState<number | null>(null);
  const [day, setDay] = useState<number | null>(null);
  const [period, setPeriod] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [notification, setNotification] = useState<{
    type: 'success' | 'error' | 'warning';
    text: string;
  } | null>(null);

  const showNotification = (type: 'success' | 'error' | 'warning', text: string) => {
    setNotification({ type, text });
    setTimeout(() => setNotification(null), 3000);
  };

  useEffect(() => {
    if (calendar && open) {
      setEra(calendar.era || '');
      setYear(calendar.year || null);
      setSeason(calendar.season || null);
      setMonth(calendar.month || null);
      setDay(calendar.day || null);
      setPeriod(calendar.period || null);
      setDescription('');
    }
  }, [calendar, open]);

  const handleSet = async () => {
    setLoading(true);
    try {
      await setTime(storyId, {
        era: era || undefined,
        year: year || undefined,
        season: season || undefined,
        month: month || undefined,
        day: day || undefined,
        period: period || undefined,
        description: description || undefined,
      });
      onClose();
    } catch {
      showNotification('error', '设置失败');
    } finally {
      setLoading(false);
    }
  };

  /** 内联渲染当前时间（替代 TimeDisplay 避免 antd Tag 依赖） */
  const renderCurrentTime = () => {
    if (!calendar) return <span>未设置</span>;
    const parts: string[] = [];
    if (calendar.era) parts.push(calendar.era);
    if (calendar.year) parts.push(`第${calendar.year}年`);
    if (calendar.season) parts.push(calendar.season);
    if (calendar.month) parts.push(`${calendar.month}月`);
    if (calendar.day) parts.push(`${calendar.day}日`);
    if (calendar.period_name) parts.push(calendar.period_name);
    if (calendar.total_days) parts.push(`(第${calendar.total_days}天)`);
    return parts.join(' · ');
  };

  if (!open) return null;

  const notificationBg: Record<string, string> = {
    success: 'var(--color-success)',
    error: 'var(--color-error)',
    warning: 'var(--color-warning)',
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal"
        onClick={(e) => e.stopPropagation()}
        style={{ maxWidth: 'var(--modal-width-md)' }}
      >
        <div className="modal-header">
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
                d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
              />
            </svg>
            <h3 className="modal-title">设置时间</h3>
          </div>
          <button onClick={onClose} className="modal-close">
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
          {/* ── 通知横幅 ── */}
          {notification && (
            <div
              style={{
                padding: 'var(--space-2) var(--space-3)',
                marginBottom: 'var(--space-4)',
                backgroundColor: notificationBg[notification.type],
                color: 'var(--color-text-inverse)',
                borderRadius: 'var(--radius-lg)',
                fontSize: 'var(--text-sm)',
              }}
            >
              {notification.text}
            </div>
          )}

          {/* ── 当前时间 ── */}
          <div className="form-group">
            <span className="form-label">当前时间</span>
            <div
              style={{
                fontSize: 'var(--text-base)',
                color: 'var(--color-gray-700)',
                fontFamily: 'var(--font-body)',
              }}
            >
              {renderCurrentTime()}
            </div>
          </div>

          {/* ── 时间描述 ── */}
          <div className="form-group">
            <label className="form-label">时间描述（可选，如"三年后"、"林远6岁时"）</label>
            <input
              type="text"
              placeholder="时间描述"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="input"
            />
          </div>

          {/* ── 纪元 ── */}
          <div className="form-group">
            <label className="form-label">纪元/年号</label>
            <input
              type="text"
              placeholder="纪元"
              value={era}
              onChange={(e) => setEra(e.target.value)}
              className="input"
            />
          </div>

          {/* ── 年月日 ── */}
          <div className="form-group">
            <span className="form-label">年月日</span>
            <div
              className="flex gap-2"
              style={{ marginTop: 'var(--space-2)' }}
            >
              <div style={{ flex: 1 }}>
                <label
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    marginBottom: 'var(--space-1)',
                    display: 'block',
                  }}
                >
                  年
                </label>
                <input
                  type="number"
                  min={1}
                  value={year ?? ''}
                  onChange={(e) => setYear(e.target.value ? Number(e.target.value) : null)}
                  className="input"
                  placeholder="年"
                />
              </div>
              <div style={{ flex: 1 }}>
                <label
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    marginBottom: 'var(--space-1)',
                    display: 'block',
                  }}
                >
                  月
                </label>
                <input
                  type="number"
                  min={1}
                  max={12}
                  value={month ?? ''}
                  onChange={(e) => setMonth(e.target.value ? Number(e.target.value) : null)}
                  className="input"
                  placeholder="月"
                />
              </div>
              <div style={{ flex: 1 }}>
                <label
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    marginBottom: 'var(--space-1)',
                    display: 'block',
                  }}
                >
                  日
                </label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={day ?? ''}
                  onChange={(e) => setDay(e.target.value ? Number(e.target.value) : null)}
                  className="input"
                  placeholder="日"
                />
              </div>
            </div>
          </div>

          {/* ── 季节（按钮组替代 Radio.Group） ── */}
          <div className="form-group">
            <span className="form-label">季节</span>
            <div className="flex flex-wrap gap-2">
              {SEASONS.map((s) => (
                <button
                  key={s}
                  onClick={() => setSeason(season === s ? null : s)}
                  className="btn btn-sm"
                  style={{
                    backgroundColor:
                      season === s ? 'var(--color-primary)' : 'var(--color-bg)',
                    color:
                      season === s
                        ? 'var(--color-text-inverse)'
                        : 'var(--color-text)',
                    border: `1px solid ${
                      season === s ? 'var(--color-primary)' : 'var(--color-border)'
                    }`,
                    boxShadow:
                      season === s ? 'var(--shadow-primary)' : 'none',
                    transition: 'var(--transition-normal)',
                  }}
                >
                  {s}季
                </button>
              ))}
            </div>
          </div>

          {/* ── 时段（按钮组替代 Radio.Group） ── */}
          <div className="form-group">
            <span className="form-label">时段</span>
            <div className="flex flex-wrap gap-2">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(period === p ? null : p)}
                  className="btn btn-sm"
                  style={{
                    backgroundColor:
                      period === p ? 'var(--color-primary)' : 'var(--color-bg)',
                    color:
                      period === p
                        ? 'var(--color-text-inverse)'
                        : 'var(--color-text)',
                    border: `1px solid ${
                      period === p
                        ? 'var(--color-primary)'
                        : 'var(--color-border)'
                    }`,
                    boxShadow:
                      period === p ? 'var(--shadow-primary)' : 'none',
                    transition: 'var(--transition-normal)',
                  }}
                >
                  {PERIOD_LABELS[p]}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-ghost btn-md">
            取消
          </button>
          <button
            onClick={handleSet}
            disabled={loading}
            className={`btn btn-primary btn-md ${loading ? 'btn-loading' : ''}`}
          >
            {loading ? '设置中...' : '确认设置'}
          </button>
        </div>
      </div>
    </div>
  );
}

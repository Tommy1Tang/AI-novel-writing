/**
 * 时间推进弹窗
 *
 * 支持快捷推进（+1天/+3天/+7天/+1月/+1季/+1年）和自定义推进。
 * 使用自定义 CSS 设计系统，零 antd 依赖。
 */

import { useState } from 'react';
import { useTimeStore } from '../stores/timeStore';

interface TimeAdvanceModalProps {
  storyId: string;
  open: boolean;
  onClose: () => void;
}

const QUICK_OPTIONS = [
  { label: '+1天', days: 1 },
  { label: '+3天', days: 3 },
  { label: '+7天', days: 7 },
  { label: '+1月', months: 1 },
  { label: '+1季', months: 3 },
  { label: '+1年', years: 1 },
];

const PERIODS = ['morning', 'afternoon', 'evening', 'night'] as const;
const PERIOD_LABELS: Record<string, string> = {
  morning: '早晨',
  afternoon: '下午',
  evening: '傍晚',
  night: '夜晚',
};

export default function TimeAdvanceModal({ storyId, open, onClose }: TimeAdvanceModalProps) {
  const { calendar, advanceTime } = useTimeStore();
  const [days, setDays] = useState(0);
  const [months, setMonths] = useState(0);
  const [years, setYears] = useState(0);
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

  const handleQuickAdvance = async (opt: (typeof QUICK_OPTIONS)[0]) => {
    setLoading(true);
    try {
      await advanceTime(storyId, {
        days: opt.days || 0,
        months: opt.months || 0,
        years: opt.years || 0,
        period: period || undefined,
      });
      onClose();
    } catch {
      showNotification('error', '推进失败');
    } finally {
      setLoading(false);
    }
  };

  const handleCustomAdvance = async () => {
    if (!days && !months && !years && !period) {
      showNotification('warning', '请至少设置一项推进参数');
      return;
    }
    setLoading(true);
    try {
      await advanceTime(storyId, { days, months, years, period: period || undefined });
      onClose();
    } catch {
      showNotification('error', '推进失败');
    } finally {
      setLoading(false);
    }
  };

  const previewDays = days + months * 30 + years * 360;
  const previewTotal = (calendar?.total_days || 0) + previewDays;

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
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <h3 className="modal-title">推进时间</h3>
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

          {/* ── 快捷推进 ── */}
          <div className="form-group">
            <span className="form-label">快捷推进</span>
            <div className="flex flex-wrap gap-2">
              {QUICK_OPTIONS.map((opt) => (
                <button
                  key={opt.label}
                  onClick={() => handleQuickAdvance(opt)}
                  disabled={loading}
                  className="btn btn-secondary btn-sm"
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div
            style={{
              borderTop: '1px solid var(--color-border)',
              margin: 'var(--space-4) 0',
            }}
          />

          {/* ── 自定义推进 ── */}
          <div className="form-group">
            <span className="form-label">自定义推进</span>
            <div
              className="flex items-center gap-3 flex-wrap"
              style={{ marginTop: 'var(--space-2)' }}
            >
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                }}
              >
                <span
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    minWidth: '1.5em',
                  }}
                >
                  天
                </span>
                <input
                  type="number"
                  min={0}
                  value={days}
                  onChange={(e) => setDays(Number(e.target.value) || 0)}
                  className="input"
                  style={{ width: 80 }}
                />
              </label>
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                }}
              >
                <span
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    minWidth: '1.5em',
                  }}
                >
                  月
                </span>
                <input
                  type="number"
                  min={0}
                  value={months}
                  onChange={(e) => setMonths(Number(e.target.value) || 0)}
                  className="input"
                  style={{ width: 80 }}
                />
              </label>
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                }}
              >
                <span
                  style={{
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    minWidth: '1.5em',
                  }}
                >
                  年
                </span>
                <input
                  type="number"
                  min={0}
                  value={years}
                  onChange={(e) => setYears(Number(e.target.value) || 0)}
                  className="input"
                  style={{ width: 80 }}
                />
              </label>
            </div>
          </div>

          {/* ── 时段选择（按钮组替代 Radio.Group） ── */}
          <div className="form-group">
            <span className="form-label">时段（可选）</span>
            <div className="flex flex-wrap gap-2">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(period === p ? null : p)}
                  className="btn btn-sm"
                  style={{
                    backgroundColor:
                      period === p ? 'var(--color-primary)' : 'var(--color-bg)',
                    color: period === p ? 'var(--color-text-inverse)' : 'var(--color-text)',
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

          {/* ── 预览 ── */}
          {previewDays > 0 && (
            <div
              style={{
                padding: 'var(--space-3)',
                backgroundColor: 'var(--color-primary-50)',
                borderRadius: 'var(--radius-lg)',
                fontSize: 'var(--text-sm)',
                color: 'var(--color-primary-dark)',
                marginTop: 'var(--space-4)',
              }}
            >
              预览：推进后 → 总天数 {previewTotal}（+{previewDays}天）
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-ghost btn-md">
            取消
          </button>
          <button
            onClick={handleCustomAdvance}
            disabled={(!days && !months && !years && !period) || loading}
            className={`btn btn-primary btn-md ${loading ? 'btn-loading' : ''}`}
          >
            {loading ? '推进中...' : '确认推进'}
          </button>
        </div>
      </div>
    </div>
  );
}

/**
 * 时间显示组件
 *
 * 支持 full / compact / minimal 三种显示格式
 */

import type { StoryCalendar } from '../api/timeApi';

const SEASON_STYLES: Record<string, { bg: string; fg: string }> = {
  '春': { bg: 'var(--color-tertiary-light)', fg: 'var(--color-tertiary-dark)' },
  '夏': { bg: 'var(--color-error-light)', fg: 'var(--color-error-dark)' },
  '秋': { bg: 'var(--color-warning-light)', fg: 'var(--color-warning-dark)' },
  '冬': { bg: 'var(--color-info-light)', fg: 'var(--color-info-dark)' },
};

interface TimeDisplayProps {
  time: StoryCalendar | null;
  format?: 'full' | 'compact' | 'minimal';
  onClick?: () => void;
}

export default function TimeDisplay({ time, format = 'compact', onClick }: TimeDisplayProps) {
  if (!time) return <span style={{ color: 'var(--color-text-tertiary)' }}>未设置</span>;

  const parts: string[] = [];
  if (time.era) parts.push(time.era);
  if (time.year) parts.push(`第${time.year}年`);
  if (time.season) parts.push(time.season);

  if (format === 'minimal') {
    return (
      <span
        onClick={onClick}
        style={{ cursor: onClick ? 'pointer' : undefined }}
      >
        {time.month && time.day ? `${time.month}月${time.day}日` : '时间未设置'}
      </span>
    );
  }

  if (format === 'compact') {
    if (time.month) parts.push(`${time.month}月`);
    if (time.day) parts.push(`${time.day}日`);
  }

  if (format === 'full') {
    if (time.month) parts.push(`${time.month}月`);
    if (time.day) parts.push(`${time.day}日`);
    if (time.period_name) parts.push(time.period_name);
    if (time.total_days) parts.push(`(第${time.total_days}天)`);
  }

  const seasonStyle = time.season ? SEASON_STYLES[time.season] : null;

  return (
    <span
      onClick={onClick}
      style={{ cursor: onClick ? 'pointer' : undefined }}
    >
      {parts.join(' · ')}
      {time.season && format !== 'minimal' && seasonStyle && (
        <span
          className="tag"
          style={{
            backgroundColor: seasonStyle.bg,
            color: seasonStyle.fg,
            marginLeft: 'var(--space-1)',
          }}
        >
          {time.season}
        </span>
      )}
    </span>
  );
}

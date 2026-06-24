/**
 * 时间线图表组件
 *
 * 基于 SVG 的水平时间线，展示章节节点。
 * - 节点颜色按季节区分（春=绿 夏=红 秋=橙 冬=蓝）
 * - 节点大小按 days_span 比例缩放
 * - 悬停显示 Tooltip（章节号、天数、时间摘要）
 * - 多余章节时水平滚动
 */

import { useMemo, useRef, useState } from 'react';
import type { ChapterTimeline } from '../api/timeApi';

/** 季节 → CSS 变量颜色映射 */
const SEASON_COLOR: Record<string, string> = {
  春: 'var(--color-tertiary)',
  夏: 'var(--color-error)',
  秋: 'var(--color-warning)',
  冬: 'var(--color-info)',
};
const DEFAULT_COLOR = 'var(--color-gray-400)';

interface TimelineChartProps {
  data: ChapterTimeline[];
  onChapterClick?: (chapter: ChapterTimeline) => void;
}

export default function TimelineChart({ data, onChapterClick }: TimelineChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);

  // ── Layout constants ──
  const NODE_Y = 72;
  const PADDING_X = 48;
  const MIN_SPACING = 90;
  const CHART_HEIGHT = 160;

  // ── Derived layout ──
  const maxSpan = useMemo(() => Math.max(...data.map((d) => d.days_span), 1), [data]);

  const totalWidth = useMemo(() => {
    if (data.length <= 1) return 600;
    return Math.max(data.length * MIN_SPACING + PADDING_X * 2, 800);
  }, [data]);

  const nodes = useMemo(() => {
    if (!data.length) return [];
    const spacing =
      data.length > 1
        ? (totalWidth - PADDING_X * 2) / (data.length - 1)
        : totalWidth / 2;

    return data.map((item, i) => {
      const x = PADDING_X + i * spacing;
      const ratio = item.days_span / maxSpan;
      const radius = 12 + ratio * 20; // 12px ~ 32px
      const color = SEASON_COLOR[item.start?.season ?? ''] ?? DEFAULT_COLOR;
      return { x, y: NODE_Y, radius, color, item, index: i };
    });
  }, [data, totalWidth, maxSpan]);

  if (!data.length) return null;

  // ── SVG gradient stops from visible nodes ──
  const gradientStops = nodes.map((n) => (
    <stop
      key={n.index}
      offset={`${(n.x / totalWidth) * 100}%`}
      stopColor={n.color}
      stopOpacity={0.45}
    />
  ));

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        userSelect: 'none',
        minHeight: CHART_HEIGHT,
      }}
    >
      <div
        style={{
          overflowX: 'auto',
          paddingBottom: 'var(--space-2)',
          scrollBehavior: 'smooth',
        }}
      >
        <svg
          width={totalWidth}
          height={CHART_HEIGHT}
          style={{ display: 'block' }}
          aria-label="故事时间线"
        >
          <defs>
            <linearGradient id="tl-grad" x1="0" y1="0" x2="1" y2="0">
              {gradientStops}
            </linearGradient>
            {/* 节点发光滤镜 */}
            <filter id="tl-glow">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* ── 背景连线（渐变） ── */}
          <line
            x1={PADDING_X}
            y1={NODE_Y}
            x2={totalWidth - PADDING_X}
            y2={NODE_Y}
            stroke="url(#tl-grad)"
            strokeWidth={4}
            strokeLinecap="round"
          />

          {/* ── 节点 ── */}
          {nodes.map((n) => {
            const isHovered = hoverIndex === n.index;
            const displayRadius = isHovered ? n.radius + 4 : n.radius;

            return (
              <g
                key={n.index}
                style={{
                  transition: 'var(--transition-normal)',
                  cursor: onChapterClick ? 'pointer' : 'default',
                }}
                onMouseEnter={() => setHoverIndex(n.index)}
                onMouseLeave={() => setHoverIndex(null)}
                onClick={() => onChapterClick?.(n.item)}
              >
                {/* 悬停外环 */}
                {isHovered && (
                  <circle
                    cx={n.x}
                    cy={n.y}
                    r={n.radius + 8}
                    fill="none"
                    stroke={n.color}
                    strokeWidth={2}
                    strokeOpacity={0.3}
                    className="animate-pulse"
                  />
                )}

                {/* 主体圆 */}
                <circle
                  cx={n.x}
                  cy={n.y}
                  r={displayRadius}
                  fill={n.color}
                  filter={isHovered ? 'url(#tl-glow)' : undefined}
                  style={{ transition: 'var(--transition-normal)' }}
                />

                {/* 章节编号 */}
                <text
                  x={n.x}
                  y={n.y}
                  textAnchor="middle"
                  dominantBaseline="central"
                  fill="var(--color-text-inverse)"
                  fontSize={Math.min(displayRadius * 0.72, 15)}
                  fontWeight={700}
                  fontFamily="inherit"
                >
                  {n.item.chapter_number}
                </text>

                {/* 悬停 Tooltip */}
                {isHovered && (
                  <g>
                    <rect
                      x={n.x - 72}
                      y={n.y - n.radius - 48}
                      width={144}
                      height={38}
                      rx={6}
                      fill="var(--color-gray-800)"
                      opacity={0.95}
                    />
                    <text
                      x={n.x}
                      y={n.y - n.radius - 36}
                      textAnchor="middle"
                      fill="var(--color-gray-200)"
                      fontSize={11}
                      fontWeight={600}
                    >
                      第{n.item.chapter_number}章 · {n.item.days_span}天
                    </text>
                    {n.item.time_summary && (
                      <text
                        x={n.x}
                        y={n.y - n.radius - 22}
                        textAnchor="middle"
                        fill="var(--color-gray-400)"
                        fontSize={10}
                      >
                        <tspan>
                          {n.item.time_summary.length > 24
                            ? n.item.time_summary.slice(0, 24) + '…'
                            : n.item.time_summary}
                        </tspan>
                      </text>
                    )}
                  </g>
                )}
              </g>
            );
          })}

          {/* ── 底部刻度标签（章节号） ── */}
          {nodes.map((n) => (
            <text
              key={`label-${n.index}`}
              x={n.x}
              y={NODE_Y + 28}
              textAnchor="middle"
              fill={hoverIndex === n.index ? n.color : 'var(--color-gray-400)'}
              fontSize={11}
              style={{ transition: 'var(--transition-normal)' }}
            >
              第{n.item.chapter_number}章
            </text>
          ))}
        </svg>
      </div>
    </div>
  );
}

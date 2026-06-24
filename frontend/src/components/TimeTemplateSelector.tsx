/**
 * 时间模板选择器组件
 *
 * 展示预设时间模板卡片，点击后应用模板并刷新数据。
 * 5个预设：简单、标准、历史、修仙、科幻。
 */

import { useState } from 'react';
import { useTimeStore } from '../stores/timeStore';

interface TimeTemplateSelectorProps {
  storyId: string;
  onApplied?: () => void;
}

interface TemplatePreset {
  id: string;
  name: string;
  description: string;
  icon: string;
  color: string;
}

const PRESETS: TemplatePreset[] = [
  { id: 'simple', name: '简单', description: '仅年月日，无纪年与季节', icon: '📅', color: 'var(--color-tertiary)' },
  { id: 'standard', name: '标准', description: '公历风格，年月日+四季', icon: '📆', color: 'var(--color-info)' },
  { id: 'historical', name: '历史', description: '帝王纪年+年号+农历', icon: '🏛️', color: 'var(--color-warning)' },
  { id: 'xianxia', name: '修仙', description: '修仙纪元+境界纪年+灵历', icon: '🐉', color: 'var(--color-accent)' },
  { id: 'scifi', name: '科幻', description: '星历+标准银河时+周期制', icon: '🚀', color: 'var(--color-secondary)' },
];

export default function TimeTemplateSelector({ storyId, onApplied }: TimeTemplateSelectorProps) {
  const { applyTemplate } = useTimeStore();
  const [applying, setApplying] = useState<string | null>(null);

  const handleApply = async (template: TemplatePreset) => {
    setApplying(template.id);
    try {
      await applyTemplate(storyId, template.id);
      alert(`已应用「${template.name}」时间模板`);
      onApplied?.();
    } catch {
      alert('模板应用失败');
    } finally {
      setApplying(null);
    }
  };

  return (
    <div>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
          gap: 'var(--space-3)',
        }}
      >
        {PRESETS.map((tpl) => {
          const isApplying = applying === tpl.id;
          return (
            <div
              key={tpl.id}
              title={tpl.description}
              className="card card-interactive"
              style={{
                borderColor: isApplying ? tpl.color : undefined,
                opacity: isApplying ? 0.6 : undefined,
                transition: 'var(--transition-normal)',
                cursor: isApplying ? 'not-allowed' : 'pointer',
              }}
              onClick={() => !isApplying && handleApply(tpl)}
            >
              <div
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                  padding: 'var(--space-2) 0',
                }}
              >
                <span style={{ fontSize: 'var(--text-2xl)' }}>{tpl.icon}</span>
                <span style={{ fontWeight: 'var(--font-semibold)', fontSize: 'var(--text-sm)' }}>
                  {tpl.name}
                </span>
                <span
                  style={{
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-tertiary)',
                    textAlign: 'center',
                    lineHeight: 'var(--leading-tight)',
                  }}
                >
                  {tpl.description}
                </span>
                <button
                  className="btn btn-sm"
                  style={{
                    backgroundColor: tpl.color,
                    color: 'var(--color-text-inverse)',
                    borderColor: tpl.color,
                    marginTop: 'var(--space-1)',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 'var(--space-1)',
                  }}
                  disabled={isApplying}
                  onClick={(e) => {
                    e.stopPropagation();
                    handleApply(tpl);
                  }}
                >
                  {isApplying ? (
                    '应用中…'
                  ) : (
                    <>
                      <svg
                        className="w-4 h-4"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                        style={{ width: '1rem', height: '1rem' }}
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M13 10V3L4 14h7v7l9-11h-7z"
                        />
                      </svg>
                      应用
                    </>
                  )}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

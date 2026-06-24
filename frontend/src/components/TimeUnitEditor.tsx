/**
 * 时间单位编辑器弹窗
 *
 * 用于创建或编辑时间单位（纪元、年、季节、月、日、时段）。
 * 支持修改名称、类型、父级、换算系数、枚举值等字段。
 */

import { useEffect, useState } from 'react';
import { useTimeStore } from '../stores/timeStore';
import type { TimeUnit } from '../api/timeApi';

interface TimeUnitEditorProps {
  storyId: string;
  open: boolean;
  editingUnit?: TimeUnit | null; // null = 创建新节点, undefined = 不弹
  parentId?: string;
  onClose: () => void;
}

const UNIT_TYPE_OPTIONS = [
  { label: '纪元', value: 'era' },
  { label: '年', value: 'year' },
  { label: '季节', value: 'season' },
  { label: '月', value: 'month' },
  { label: '日', value: 'day' },
  { label: '时段', value: 'period' },
];

export default function TimeUnitEditor({ storyId, open, editingUnit, parentId, onClose }: TimeUnitEditorProps) {
  const { timeUnits, createTimeUnit, updateTimeUnit } = useTimeStore();

  const [name, setName] = useState('');
  const [type, setType] = useState('year');
  const [selectedParentId, setSelectedParentId] = useState<string | null>(null);
  const [conversionFactor, setConversionFactor] = useState(1);
  const [valuesStr, setValuesStr] = useState('');
  const [defaultValue, setDefaultValue] = useState('');
  const [isRequired, setIsRequired] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isCreate = !editingUnit;

  // Reset form when modal opens
  useEffect(() => {
    if (open) {
      if (editingUnit) {
        setName(editingUnit.name);
        setType(editingUnit.type);
        setSelectedParentId(editingUnit.parent_id || parentId || null);
        setConversionFactor(editingUnit.conversion_factor ?? 1);
        setDefaultValue(editingUnit.default_value || '');
        setIsRequired(editingUnit.is_required ?? true);
        setValuesStr(editingUnit.values?.join(', ') || '');
      } else {
        setName('');
        setType('year');
        setSelectedParentId(parentId || null);
        setConversionFactor(1);
        setValuesStr('');
        setDefaultValue('');
        setIsRequired(true);
      }
      setError(null);
    }
  }, [open, editingUnit, parentId]);

  const handleSave = async () => {
    // Manual validation
    if (!name.trim()) {
      setError('请输入名称');
      return;
    }

    try {
      setLoading(true);
      setError(null);

      const payload: Partial<TimeUnit> = {
        name: name.trim(),
        type,
        parent_id: selectedParentId || undefined,
        conversion_factor: conversionFactor,
        default_value: defaultValue.trim() || undefined,
        is_required: isRequired,
        values: valuesStr
          ? valuesStr.split(',').map((s) => s.trim()).filter(Boolean)
          : undefined,
      };

      if (isCreate) {
        await createTimeUnit(storyId, payload);
        alert('时间单位已创建');
      } else if (editingUnit) {
        await updateTimeUnit(storyId, editingUnit.id, payload);
        alert('时间单位已更新');
      }

      onClose();
    } catch {
      setError('操作失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  // Build parent options from existing time units (exclude self when editing)
  const parentOptions = timeUnits
    .filter((u) => !editingUnit || u.id !== editingUnit.id)
    .map((u) => ({
      label: `${u.name}（${u.type}）`,
      value: u.id,
    }));

  if (!open) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal"
        onClick={(e) => e.stopPropagation()}
        style={{ maxWidth: 'var(--modal-width-md)' }}
      >
        <div className="modal-header">
          <h3 className="modal-title">
            {isCreate ? '创建时间单位' : '编辑时间单位'}
          </h3>
          <button
            onClick={onClose}
            className="modal-close"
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
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        <div className="modal-body">
          {error && (
            <div
              style={{
                fontSize: 'var(--text-sm)',
                color: 'var(--color-error)',
                marginBottom: 'var(--space-3)',
                padding: 'var(--space-2) var(--space-3)',
                backgroundColor: 'var(--color-error-light)',
                borderRadius: 'var(--radius-lg)',
              }}
            >
              {error}
            </div>
          )}

          {/* 名称 */}
          <div className="form-group">
            <label className="form-label">名称 *</label>
            <input
              type="text"
              placeholder="如：年、月、纪元"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="input"
              autoFocus
            />
          </div>

          {/* 类型 */}
          <div className="form-group">
            <label className="form-label">类型 *</label>
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="select"
            >
              {UNIT_TYPE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* 父级 */}
          <div className="form-group">
            <label className="form-label">父级单位</label>
            <select
              value={selectedParentId || ''}
              onChange={(e) => setSelectedParentId(e.target.value || null)}
              className="select"
            >
              <option value="">无（将作为根节点）</option>
              {parentOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* 换算系数 */}
          <div className="form-group">
            <label className="form-label">换算系数（1父级 = ? 个本单位） *</label>
            <input
              type="number"
              step="1"
              min="0.01"
              value={conversionFactor}
              onChange={(e) => setConversionFactor(parseFloat(e.target.value) || 1)}
              className="input"
            />
          </div>

          {/* 枚举值 */}
          <div className="form-group">
            <label
              className="form-label"
              title="如季节的春,夏,秋,冬，或时段的早晨,下午,傍晚,夜晚"
            >
              枚举值（可选，逗号分隔）
            </label>
            <input
              type="text"
              placeholder="春,夏,秋,冬"
              value={valuesStr}
              onChange={(e) => setValuesStr(e.target.value)}
              className="input"
            />
          </div>

          {/* 默认值 */}
          <div className="form-group">
            <label className="form-label">默认值（可选）</label>
            <input
              type="text"
              placeholder="如：春"
              value={defaultValue}
              onChange={(e) => setDefaultValue(e.target.value)}
              className="input"
            />
          </div>

          {/* 是否必须 */}
          <div className="form-group">
            <label
              className="form-label"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                cursor: 'pointer',
              }}
            >
              <input
                type="checkbox"
                checked={isRequired}
                onChange={(e) => setIsRequired(e.target.checked)}
                style={{
                  width: '1rem',
                  height: '1rem',
                  accentColor: 'var(--color-primary)',
                  cursor: 'pointer',
                }}
              />
              是否必须
            </label>
          </div>
        </div>

        <div className="modal-footer">
          <button
            onClick={onClose}
            className="btn btn-ghost btn-md"
          >
            取消
          </button>
          <button
            onClick={handleSave}
            disabled={loading}
            className={`btn btn-primary btn-md ${loading ? 'btn-loading' : ''}`}
          >
            {loading ? '保存中...' : isCreate ? '创建' : '更新'}
          </button>
        </div>
      </div>
    </div>
  );
}

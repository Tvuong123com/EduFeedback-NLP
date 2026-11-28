import React from 'react';
import { X, Sun, Moon, Monitor, Sparkles, Layers, Type } from 'lucide-react';

export default function PreferencesModal({ isOpen, onClose, preferences, onChangePreferences }) {
  if (!isOpen) return null;

  const update = (patch) => {
    onChangePreferences({ ...preferences, ...patch });
  };

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Tùy chỉnh Giao diện">
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="page-eyebrow">Apple HIG Personalization</div>
            <h2 style={{ fontSize: 18, fontWeight: 750 }}>Tùy chỉnh Giao diện & Trải nghiệm</h2>
            <p style={{ fontSize: 12.5, color: 'var(--color-text-secondary)', marginTop: 2 }}>
              Đồng bộ tức thì chế độ màu sắc, độ trong suốt Liquid Glass và cỡ chữ hiển thị.
            </p>
          </div>
          <button type="button" className="action-icon-btn" onClick={onClose} aria-label="Đóng cửa sổ">
            <X size={16} />
          </button>
        </div>

        <div className="modal-body">
          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Sun size={14} className="text-brand" /> Chế độ Giao diện (Theme Mode)
            </label>
            <div className="apple-segmented-control" style={{ width: '100%', justifyContent: 'space-between' }}>
              <button
                type="button"
                className={`apple-segment-btn${preferences.themeMode === 'light' ? ' active' : ''}`}
                style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => update({ themeMode: 'light' })}
              >
                <Sun size={14} /> Sáng (Chuẩn EdTech)
              </button>
              <button
                type="button"
                className={`apple-segment-btn${preferences.themeMode === 'dark' ? ' active' : ''}`}
                style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => update({ themeMode: 'dark' })}
              >
                <Moon size={14} /> Tối
              </button>
              <button
                type="button"
                className={`apple-segment-btn${preferences.themeMode === 'system' ? ' active' : ''}`}
                style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => update({ themeMode: 'system' })}
              >
                <Monitor size={14} /> Hệ thống
              </button>
            </div>
          </div>

          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Layers size={14} className="text-brand" /> Chất liệu Bề mặt (Liquid Glass / Accessibility)
            </label>
            <div className="apple-segmented-control" style={{ width: '100%' }}>
              <button
                type="button"
                className={`apple-segment-btn${!preferences.reducedGlass ? ' active' : ''}`}
                style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => update({ reducedGlass: false })}
              >
                <Sparkles size={14} /> Kính mờ Liquid Glass
              </button>
              <button
                type="button"
                className={`apple-segment-btn${preferences.reducedGlass ? ' active' : ''}`}
                style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => update({ reducedGlass: true })}
              >
                <Layers size={14} /> Giảm trong suốt (Solid)
              </button>
            </div>
          </div>

          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Type size={14} className="text-brand" /> Tỷ lệ Cỡ chữ (Typography Scale)
            </label>
            <div className="apple-segmented-control" style={{ width: '100%' }}>
              {[
                { id: 'sm', label: 'Nhỏ gọn (94%)' },
                { id: 'md', label: 'Tiêu chuẩn (100%)' },
                { id: 'lg', label: 'Lớn dễ đọc (107%)' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className={`apple-segment-btn${preferences.fontSize === opt.id ? ' active' : ''}`}
                  style={{ flex: 1, justifyContent: 'center' }}
                  onClick={() => update({ fontSize: opt.id })}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button type="button" className="btn-primary" onClick={onClose}>
            Hoàn tất
          </button>
        </div>
      </div>
    </div>
  );
}

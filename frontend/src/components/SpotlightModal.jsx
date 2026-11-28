import React, { useState, useEffect, useMemo, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  LayoutGrid,
  MessageSquareText,
  BarChart3,
  QrCode,
  Wrench,
  Bookmark,
  ShieldCheck,
  Sparkles,
  SunMoon,
  Database,
  FileSpreadsheet,
  ArrowRight,
} from 'lucide-react';
import { api } from '../services/api';

export default function SpotlightModal({
  isOpen,
  onClose,
  isMockMode,
  onToggleMockMode,
  onQuickToggleTheme,
}) {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);

  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 30);
    }
  }, [isOpen]);

  const actions = useMemo(
    () => [
      {
        id: 'nav-home',
        group: 'Điều hướng',
        title: 'Tổng quan Điều hành & Cổng nhanh',
        subtitle: 'Bento Grid điểm nóng học đường, chiến dịch QR và chỉ số SLA trực tuyến',
        icon: LayoutGrid,
        run: () => navigate('/'),
      },
      {
        id: 'nav-voice',
        group: 'Nghiệp vụ Sinh viên',
        title: 'Gửi Phản hồi & Giải thích XAI Đa khía cạnh',
        subtitle: 'Tách mệnh đề ABSA, từ khóa TF-IDF×SVM và cấp mã theo dõi #FB-XXXX',
        icon: MessageSquareText,
        run: () => navigate('/voice'),
      },
      {
        id: 'nav-track',
        group: 'Nghiệp vụ Sinh viên',
        title: 'Tra cứu Tiến độ Mã #FB-0001 & Đồng tình Cộng đồng (+1)',
        subtitle: 'Xem phản hồi chính thức từ Phòng ban & đánh giá mức độ hài lòng CSAT',
        icon: Sparkles,
        run: () => navigate('/voice?tab=track&track=1'),
      },
      {
        id: 'nav-analytics',
        group: 'Phân tích ĐBCL',
        title: 'Bảng điều khiển Phân tích Khoa & Ma trận Cảm xúc × Chủ đề',
        subtitle: 'Biểu đồ Donut, Heatmap 2 chiều, Xu hướng học kỳ và Xếp hạng Edu-NPS',
        icon: BarChart3,
        run: () => navigate('/analytics'),
      },
      {
        id: 'nav-lecturers',
        group: 'Giảng viên & Khảo sát QR',
        title: 'Hồ sơ Sư phạm Giảng viên & Quản lý Chiến dịch QR Lớp học',
        subtitle: 'Phân tích 5 trụ cột sư phạm, tạo mã QR khảo sát lớp SE101 / CS106',
        icon: QrCode,
        run: () => navigate('/lecturers'),
      },
      {
        id: 'nav-tools',
        group: 'Công cụ Thực tiễn',
        title: 'Mô phỏng What-If Edu-NPS & Checklist Kiểm định AUN-QA',
        subtitle: 'Dự báo cải thiện điểm hài lòng Khoa và tải báo cáo Excel/PDF/CSV',
        icon: Wrench,
        run: () => navigate('/tools'),
      },
      {
        id: 'nav-saved',
        group: 'Lưu trữ Cá nhân',
        title: 'Kho Insight & Khuyến nghị Sư phạm Đã lưu',
        subtitle: 'Quản lý ghi chú cải tiến học phần và xuất biên bản Markdown (.md)',
        icon: Bookmark,
        run: () => navigate('/saved'),
      },
      {
        id: 'nav-admin',
        group: 'Quản trị Hệ thống',
        title: 'Service Desk Kanban 4 Cột, Nhập Lô CSV & Hậu kiểm AI',
        subtitle: 'Xử lý phiếu SLA, phản hồi chính thức cho sinh viên và hiệu chỉnh nhãn NLP',
        icon: ShieldCheck,
        run: () => navigate('/admin'),
      },
      {
        id: 'act-export-xlsx',
        group: 'Tác vụ nhanh',
        title: 'Tải ngay Báo cáo Quản trị Excel 4-Sheet (.xlsx)',
        subtitle: 'Xuất dữ liệu tổng hợp từ FastAPI phục vụ họp Giao ban ĐBCL',
        icon: FileSpreadsheet,
        run: () => window.open(api.getExportUrl('xlsx'), '_blank', 'noopener'),
      },
      {
        id: 'act-theme',
        group: 'Tác vụ nhanh',
        title: 'Chuyển đổi Giao diện Sáng / Tối (Apple Light / Dark)',
        subtitle: 'Áp dụng tức thì hệ màu chuẩn Apple HIG & Liquid Glass',
        icon: SunMoon,
        run: () => onQuickToggleTheme(),
      },
      {
        id: 'act-mode',
        group: 'Tác vụ nhanh',
        title: isMockMode ? 'Chuyển sang Dữ liệu Thật (FastAPI Backend)' : 'Chuyển sang Chế độ Dữ liệu Mẫu (Mock)',
        subtitle: 'Đổi nguồn dữ liệu toàn cục không cần tải lại trang',
        icon: Database,
        run: () => onToggleMockMode(!isMockMode),
      },
    ],
    [navigate, isMockMode, onToggleMockMode, onQuickToggleTheme]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return actions;
    return actions.filter(
      (item) =>
        item.title.toLowerCase().includes(q) ||
        item.subtitle.toLowerCase().includes(q) ||
        item.group.toLowerCase().includes(q)
    );
  }, [actions, query]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  if (!isOpen) return null;

  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (filtered.length ? (prev + 1) % filtered.length : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (filtered.length ? (prev - 1 + filtered.length) % filtered.length : 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (filtered[selectedIndex]) {
        filtered[selectedIndex].run();
        onClose();
      } else if (query.trim()) {
        navigate(`/voice?q=${encodeURIComponent(query.trim())}`);
        onClose();
      }
    }
  };

  return (
    <div className="spotlight-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Spotlight Tìm kiếm nhanh">
      <div className="spotlight-modal" onClick={(e) => e.stopPropagation()} onKeyDown={handleKeyDown}>
        <div className="spotlight-input-row">
          <Search size={18} className="text-brand flex-shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm màn hình, tra cứu #FB, chiến dịch QR hoặc nhập câu phản hồi để phân tích..."
            aria-label="Từ khóa tìm kiếm Spotlight"
          />
          <kbd className="kbd-shortcut">ESC</kbd>
        </div>

        <div className="spotlight-results">
          {filtered.map((item, idx) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                className={`spotlight-item${idx === selectedIndex ? ' selected' : ''}`}
                onMouseEnter={() => setSelectedIndex(idx)}
                onClick={() => {
                  item.run();
                  onClose();
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
                  <div className="bento-icon-tile" style={{ width: 34, height: 34, borderRadius: 10 }}>
                    <Icon size={16} />
                  </div>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 650, fontSize: 13.5, color: 'var(--color-text-primary)' }}>{item.title}</div>
                    <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {item.subtitle}
                    </div>
                  </div>
                </div>
                <span className="pill-badge info" style={{ flexShrink: 0 }}>
                  {item.group}
                </span>
              </button>
            );
          })}

          {query.trim() ? (
            <button
              type="button"
              className="spotlight-item"
              onClick={() => {
                navigate(`/voice?q=${encodeURIComponent(query.trim())}`);
                onClose();
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <Sparkles size={16} className="text-brand" />
                <span>
                  Phân tích ngay câu phản hồi: <strong>&ldquo;{query.trim()}&rdquo;</strong>
                </span>
              </div>
              <ArrowRight size={15} />
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}

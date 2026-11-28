import React, { useState, useEffect, useMemo } from 'react';
import { Bookmark, Search, Trash2, Copy, Check, Download, Sparkles } from 'lucide-react';
import { storage } from '../services/storage';

const SEED_SAVED = [
  {
    id: 'seed_1',
    createdAt: '2026-11-25T09:00:00.000Z',
    category: 'Cơ sở vật chất',
    sentiment: 'Tiêu cực',
    title: '#FB-0001 — Sự cố Máy chiếu & Cáp HDMI Phòng B102',
    content: 'Máy chiếu phòng B102 bị mờ nghiêm trọng và nhấp nháy liên tục khi cắm HDMI.',
    actionPlan: 'Phòng Quản trị Thiết bị kiểm tra thay bóng đèn máy chiếu và dây cáp HDMI trong vòng 8h.',
    note: 'Đưa vào biên bản rà soát thiết bị đầu tuần của Khoa Kỹ thuật Phần mềm.',
    keywords: ['máy chiếu', 'mờ', 'HDMI'],
  },
  {
    id: 'seed_2',
    createdAt: '2026-11-25T10:30:00.000Z',
    category: 'Hồ sơ Sư phạm',
    sentiment: 'Tích cực',
    title: 'Khuyến nghị Sư phạm — PGS.TS. Nguyễn Văn C (GV003)',
    content: 'Giảng viên giải thích thuật toán Trí tuệ Nhân tạo trực quan, gắn liền bài toán thực tế.',
    actionPlan: 'Nhân rộng mô hình Live-Coding & Rubric 3 giai đoạn cho toàn bộ nhóm môn học AI/ML.',
    note: 'Đề xuất chia sẻ tại Seminar Sư phạm cấp Trường.',
    keywords: ['nhiệt tình', 'trực quan', 'Rubric'],
  },
];

export default function SavedPage() {
  const [items, setItems] = useState(() => {
    const existing = storage.getSavedItems();
    if (existing.length > 0) return existing;
    storage.saveSavedItems(SEED_SAVED);
    return SEED_SAVED;
  });
  const [query, setQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [copiedId, setCopiedId] = useState(null);

  useEffect(() => {
    storage.saveSavedItems(items);
  }, [items]);

  const categories = useMemo(() => {
    const set = new Set(items.map((x) => x.category || 'Khác'));
    return ['ALL', ...Array.from(set)];
  }, [items]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((item) => {
      const matchCat = categoryFilter === 'ALL' || item.category === categoryFilter;
      const matchQ =
        !q ||
        (item.title || '').toLowerCase().includes(q) ||
        (item.content || '').toLowerCase().includes(q) ||
        (item.note || '').toLowerCase().includes(q);
      return matchCat && matchQ;
    });
  }, [items, query, categoryFilter]);

  const handleUpdateNote = (id, note) => {
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, note } : it)));
  };

  const handleDelete = (id) => {
    setItems((prev) => prev.filter((it) => it.id !== id));
  };

  const handleCopy = async (item) => {
    const summary = `${item.title}\nNội dung: ${item.content}\nKhuyến nghị: ${item.actionPlan || ''}\nGhi chú: ${item.note || ''}`;
    try {
      await navigator.clipboard.writeText(summary);
    } catch {
      // ignore clipboard errors
    }
    setCopiedId(item.id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleExportMarkdown = () => {
    const lines = [
      '# BIÊN BẢN TỔNG HỢP INSIGHT & KHUYẾN NGHỊ CẢI TIẾN ĐBCL',
      `> Xuất từ EduFeedback AI v4.0 (${new Date().toLocaleDateString('vi-VN')})`,
      '',
      ...filtered.map(
        (it, idx) =>
          `## ${idx + 1}. ${it.title}\n- **Phân loại**: ${it.category} (${it.sentiment || 'Tổng hợp'})\n- **Nội dung gốc**: ${it.content}\n- **Kế hoạch hành động**: ${it.actionPlan || 'Đang cập nhật'}\n- **Ghi chú chuyên viên**: ${it.note || 'Không có'}\n`
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'bien_ban_insight_dbcl.md';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">Personal QA Knowledge & Action Vault</div>
            <h1>Kho Lưu trữ Insight XAI & Khuyến nghị Sư phạm ({items.length})</h1>
            <p className="page-subtitle">
              Lưu các ca phản hồi tiêu biểu hoặc hồ sơ sư phạm giảng viên kèm ghi chú cá nhân để lập biên bản họp Bộ môn.
            </p>
          </div>

          <button type="button" className="btn-primary" onClick={handleExportMarkdown} disabled={!filtered.length}>
            <Download size={15} />
            <span>Xuất Biên bản (.MD)</span>
          </button>
        </div>

        <div className="bento-card" style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flex: 1, minWidth: 240 }}>
            <Search size={17} className="text-muted" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm kiếm trong các insight, từ khóa hoặc ghi chú đã lưu..."
              aria-label="Tìm kiếm mục đã lưu"
              style={{ border: 'none', background: 'transparent', padding: '6px 0' }}
            />
          </div>

          <div className="apple-segmented-control">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`apple-segment-btn${categoryFilter === cat ? ' active' : ''}`}
                onClick={() => setCategoryFilter(cat)}
              >
                {cat === 'ALL' ? 'Tất cả' : cat}
              </button>
            ))}
          </div>
        </div>

        {filtered.length === 0 ? (
          <div className="bento-card" style={{ alignItems: 'center', padding: 48, textAlign: 'center' }}>
            <Bookmark size={28} className="text-brand" />
            <h2 className="bento-title">Chưa có mục lưu trữ phù hợp</h2>
            <p className="bento-desc">
              Bạn có thể bấm nút <strong>Lưu Insight</strong> ở trang Tiếng nói SV hoặc <strong>Lưu Hồ sơ</strong> ở trang Giảng viên.
            </p>
          </div>
        ) : (
          <div className="bento-grid">
            {filtered.map((item) => (
              <div key={item.id} className="bento-card bento-span-6">
                <div className="bento-card-header">
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    <span className="pill-badge info">{item.category}</span>
                    {item.sentiment ? (
                      <span className={`pill-badge ${item.sentiment === 'Tích cực' ? 'pos' : item.sentiment === 'Tiêu cực' ? 'neg' : 'neu'}`}>
                        {item.sentiment}
                      </span>
                    ) : null}
                  </div>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className="action-icon-btn"
                      onClick={() => handleCopy(item)}
                      title="Sao chép nội dung"
                      aria-label="Sao chép"
                    >
                      {copiedId === item.id ? <Check size={15} className="text-success" /> : <Copy size={15} />}
                    </button>
                    <button
                      type="button"
                      className="action-icon-btn"
                      onClick={() => handleDelete(item.id)}
                      title="Xóa khỏi kho đã lưu"
                      aria-label="Xóa mục lưu"
                    >
                      <Trash2 size={15} className="text-danger" />
                    </button>
                  </div>
                </div>

                <h2 className="bento-title">{item.title}</h2>
                <p style={{ fontSize: 13.5, color: 'var(--color-text-secondary)' }}>&ldquo;{item.content}&rdquo;</p>

                {item.actionPlan ? (
                  <div
                    style={{
                      padding: '10px 12px',
                      borderRadius: 12,
                      background: 'var(--color-brand-primary-subtle)',
                      fontSize: 12.5,
                      display: 'flex',
                      alignItems: 'flex-start',
                      gap: 7,
                    }}
                  >
                    <Sparkles size={14} className="text-brand flex-shrink-0" style={{ marginTop: 2 }} />
                    <span>{item.actionPlan}</span>
                  </div>
                ) : null}

                <div className="form-group" style={{ marginTop: 4 }}>
                  <label htmlFor={`note-${item.id}`}>Ghi chú theo dõi của Chuyên viên ĐBCL</label>
                  <input
                    id={`note-${item.id}`}
                    type="text"
                    value={item.note || ''}
                    onChange={(e) => handleUpdateNote(item.id, e.target.value)}
                    placeholder="Nhập ghi chú phân công hoặc kết luận cuộc họp..."
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

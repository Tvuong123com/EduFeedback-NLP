import React, { useState, useEffect, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Sliders,
  CheckSquare,
  FileSpreadsheet,
  FileText,
  Download,
  RotateCcw,
  Award,
  TrendingUp,
  CheckCircle2,
  Circle,
} from 'lucide-react';
import { api } from '../services/api';
import { storage } from '../services/storage';

const DEFAULT_AUN_ITEMS = [
  { id: 'aun-1', group: 'Tiêu chuẩn 1: Chuẩn đầu ra (CLO)', text: 'Công bố rõ ràng ma trận ánh xạ Chuẩn đầu ra Học phần (CLO) với Chuẩn đầu ra CTĐT (PLO) trong đề cương.', done: true },
  { id: 'aun-2', group: 'Tiêu chuẩn 3: Phương pháp Dạy & Học', text: 'Tích hợp tối thiểu 2 hoạt động học tập chủ động (Case Study, Đồ án nhóm, Thảo luận tình huống thực tế).', done: true },
  { id: 'aun-3', group: 'Tiêu chuẩn 4: Đánh giá Sinh viên', text: 'Ban hành bảng tiêu chí chấm điểm chi tiết (Rubric) cho Bài tập lớn / Đồ án trước tuần học thứ 3.', done: false },
  { id: 'aun-4', group: 'Tiêu chuẩn 5: Đội ngũ Giảng viên', text: 'Tổng hợp và phản hồi 100% ý kiến đóng góp sư phạm của người học sau khảo sát giữa kỳ.', done: false },
  { id: 'aun-5', group: 'Tiêu chuẩn 6: Cơ sở vật chất & Học liệu', text: 'Đảm bảo thiết bị trình chiếu, mạng Wifi, máy tính thực hành và giáo trình trên LMS hoạt động ổn định.', done: true },
  { id: 'aun-6', group: 'Tiêu chuẩn 7: Đảm bảo Chất lượng Khép kín', text: 'Đóng vòng lặp phản hồi (Closed-Loop Feedback) đối với 100% phiếu sự cố ưu tiên cao trong hạn SLA 24h.', done: false },
];

export default function ToolsPage({ isMockMode }) {
  const [searchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState(searchParams.get('tab') === 'aun' ? 'aun' : 'whatif');
  const [baseline, setBaseline] = useState({ total: 166, pos: 118, neu: 18, neg: 30 });

  // Simulator sliders (%)
  const [facilityFixPct, setFacilityFixPct] = useState(60);
  const [pedagogyRubricPct, setPedagogyRubricPct] = useState(50);
  const [curriculumTunePct, setCurriculumTunePct] = useState(35);

  // AUN-QA Checklist persisted in localStorage
  const [checklist, setChecklist] = useState(() => storage.getChecklist(DEFAULT_AUN_ITEMS));
  const [exportingFmt, setExportingFmt] = useState('');
  const [exportNotice, setExportNotice] = useState(null);

  const handleExportDownload = async (fmt) => {
    setExportingFmt(fmt);
    setExportNotice(null);
    try {
      const info = await api.downloadReport(fmt);
      setExportNotice({ type: 'ok', text: `Đã xuất và tải xuống tệp ${info.filename} (${(info.size / 1024).toFixed(1)} KB).` });
    } catch (err) {
      setExportNotice({ type: 'err', text: err.message || `Không thể xuất tệp .${fmt.toUpperCase()}.` });
    } finally {
      setExportingFmt('');
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    api
      .getAnalyticsBundle(isMockMode, controller.signal)
      .then((res) => {
        const ov = res?.overview;
        if (ov && ov.total_feedbacks > 0) {
          setBaseline({
            total: ov.total_feedbacks,
            pos: ov.positive_count,
            neu: ov.neutral_count,
            neg: ov.negative_count,
          });
        }
      })
      .catch(() => {});
    return () => controller.abort();
  }, [isMockMode]);

  const simulation = useMemo(() => {
    const total = Math.max(1, baseline.total);
    const baseCsat = (baseline.pos / total) * 100;
    const baseNps = ((baseline.pos - baseline.neg) / total) * 100;

    // Weighted conversion of negative & neutral feedbacks into positive
    const convertedFromNeg = Math.round(
      baseline.neg * ((facilityFixPct * 0.45 + pedagogyRubricPct * 0.35 + curriculumTunePct * 0.2) / 100) * 0.78
    );
    const convertedFromNeu = Math.round(
      baseline.neu * ((pedagogyRubricPct * 0.55 + curriculumTunePct * 0.45) / 100) * 0.65
    );

    const nextPos = Math.min(total, baseline.pos + convertedFromNeg + convertedFromNeu);
    const nextNeg = Math.max(0, baseline.neg - convertedFromNeg);
    const nextCsat = (nextPos / total) * 100;
    const nextNps = ((nextPos - nextNeg) / total) * 100;

    return {
      baseCsat: baseCsat.toFixed(1),
      nextCsat: nextCsat.toFixed(1),
      deltaCsat: (nextCsat - baseCsat).toFixed(1),
      baseNps: baseNps.toFixed(1),
      nextNps: nextNps.toFixed(1),
      deltaNps: (nextNps - baseNps).toFixed(1),
      convertedTotal: convertedFromNeg + convertedFromNeu,
      aunReady: nextCsat >= 80,
    };
  }, [baseline, facilityFixPct, pedagogyRubricPct, curriculumTunePct]);

  const toggleCheck = (id) => {
    const updated = checklist.map((item) => (item.id === id ? { ...item, done: !item.done } : item));
    setChecklist(updated);
    storage.saveChecklist(updated);
  };

  const resetChecklist = () => {
    setChecklist(DEFAULT_AUN_ITEMS);
    storage.saveChecklist(DEFAULT_AUN_ITEMS);
  };

  const completedCount = checklist.filter((i) => i.done).length;
  const checklistPct = Math.round((completedCount / checklist.length) * 100);

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">Practical QA Decision & Export Suite</div>
            <h1>Bộ Công cụ Mô phỏng ĐBCL, Kiểm định AUN-QA & Xuất Báo cáo</h1>
            <p className="page-subtitle">
              Dự báo tác động cải tiến chất lượng đào tạo, rà soát danh mục minh chứng AUN-QA và tải báo cáo đa định dạng.
            </p>
          </div>

          <div className="apple-segmented-control" role="tablist">
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'whatif' ? ' active' : ''}`}
              onClick={() => setActiveTab('whatif')}
            >
              <Sliders size={15} />
              <span>Mô phỏng What-If Edu-NPS</span>
            </button>
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'aun' ? ' active' : ''}`}
              onClick={() => setActiveTab('aun')}
            >
              <CheckSquare size={15} />
              <span>Checklist AUN-QA ({checklistPct}%)</span>
            </button>
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'export' ? ' active' : ''}`}
              onClick={() => setActiveTab('export')}
            >
              <Download size={15} />
              <span>Xuất Báo cáo</span>
            </button>
          </div>
        </div>

        {activeTab === 'whatif' ? (
          <div className="bento-grid">
            <div className="bento-card bento-span-7">
              <div className="bento-card-header">
                <div>
                  <h2 className="bento-title">Tham số Can thiệp Cải tiến Chất lượng Học kỳ tới</h2>
                  <p className="bento-desc">
                    Điều chỉnh tỷ lệ khắc phục ở từng nhóm nguyên nhân gốc rễ dựa trên dữ liệu {baseline.total} phản hồi thực tế.
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginTop: 6 }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13.5 }}>
                    <strong>1. Tỷ lệ xử lý dứt điểm sự cố Phòng học, Máy chiếu & Điều hòa</strong>
                    <span className="pill-badge info">{facilityFixPct}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={facilityFixPct}
                    onChange={(e) => setFacilityFixPct(Number(e.target.value))}
                    className="apple-range-slider"
                    aria-label="Tỷ lệ khắc phục cơ sở vật chất"
                  />
                </div>

                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13.5 }}>
                    <strong>2. Tỷ lệ học phần áp dụng Rubric minh bạch & Coaching Sư phạm</strong>
                    <span className="pill-badge info">{pedagogyRubricPct}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={pedagogyRubricPct}
                    onChange={(e) => setPedagogyRubricPct(Number(e.target.value))}
                    className="apple-range-slider"
                    aria-label="Tỷ lệ chuẩn hóa Rubric sư phạm"
                  />
                </div>

                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13.5 }}>
                    <strong>3. Tỷ lệ cân đối tải Đồ án & Cập nhật Học liệu Thực hành</strong>
                    <span className="pill-badge info">{curriculumTunePct}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={curriculumTunePct}
                    onChange={(e) => setCurriculumTunePct(Number(e.target.value))}
                    className="apple-range-slider"
                    aria-label="Tỷ lệ cân đối chương trình học"
                  />
                </div>
              </div>
            </div>

            <div className="bento-card bento-span-5">
              <div className="bento-card-header">
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <div className="bento-icon-tile green">
                    <TrendingUp size={19} />
                  </div>
                  <div>
                    <h2 className="bento-title">Dự báo Chỉ số Đạt được</h2>
                    <p className="bento-desc">So sánh trước và sau khi thực thi giải pháp</p>
                  </div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div style={{ padding: 14, borderRadius: 14, background: 'var(--glass-pill)', border: '1px solid var(--color-border-subtle)' }}>
                  <div className="stat-label">CSAT Dự kiến</div>
                  <div className="stat-value text-success">{simulation.nextCsat}%</div>
                  <div className="stat-sub">Hiện tại {simulation.baseCsat}% (+{simulation.deltaCsat}%)</div>
                </div>
                <div style={{ padding: 14, borderRadius: 14, background: 'var(--glass-pill)', border: '1px solid var(--color-border-subtle)' }}>
                  <div className="stat-label">Edu-NPS Mới</div>
                  <div className="stat-value text-brand">+{simulation.nextNps}</div>
                  <div className="stat-sub">Tăng +{simulation.deltaNps} điểm</div>
                </div>
              </div>

              <div
                style={{
                  padding: 14,
                  borderRadius: 14,
                  background: simulation.aunReady ? 'var(--color-status-success-bg)' : 'var(--color-brand-primary-subtle)',
                  border: `1px solid ${simulation.aunReady ? 'var(--color-status-success-border)' : 'var(--color-status-info-border)'}`,
                  marginTop: 4,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 13.5 }}>
                  <Award size={17} className={simulation.aunReady ? 'text-success' : 'text-brand'} />
                  <span>
                    {simulation.aunReady
                      ? 'Đạt ngưỡng Xuất sắc chuẩn Kiểm định AUN-QA (CSAT ≥ 80%)'
                      : 'Đạt ngưỡng Khá — Tăng thêm tỷ lệ xử lý CSVC để vượt mốc 80%'}
                  </span>
                </div>
                <p style={{ fontSize: 12.5, marginTop: 4, color: 'var(--color-text-secondary)' }}>
                  Ước tính chuyển đổi tích cực khoảng <strong>{simulation.convertedTotal}</strong> ý kiến sinh viên trong kỳ khảo sát kế tiếp.
                </p>
              </div>
            </div>
          </div>
        ) : activeTab === 'aun' ? (
          <div className="bento-card">
            <div className="bento-card-header">
              <div>
                <h2 className="bento-title">Danh mục Tự Đánh giá Chất lượng Học phần chuẩn AUN-QA v4.0</h2>
                <p className="bento-desc">
                  Lưu tự động trên trình duyệt để Tổ ĐBCL & Chủ nhiệm Bộ môn rà soát trước kỳ đánh giá ngoài.
                </p>
              </div>
              <button type="button" className="btn-secondary" onClick={resetChecklist}>
                <RotateCcw size={14} />
                <span>Khôi phục mặc định</span>
              </button>
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 6 }}>
                <span>Tiến độ hoàn thành danh mục minh chứng</span>
                <strong>
                  {completedCount}/{checklist.length} tiêu chí ({checklistPct}%)
                </strong>
              </div>
              <div className="meter-bar-track">
                <div className="meter-bar-fill" style={{ width: `${checklistPct}%` }} />
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {checklist.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => toggleCheck(item.id)}
                  style={{
                    padding: '13px 16px',
                    borderRadius: 14,
                    background: item.done ? 'var(--color-status-success-bg)' : 'var(--glass-pill)',
                    border: `1px solid ${item.done ? 'var(--color-status-success-border)' : 'var(--color-border-subtle)'}`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    textAlign: 'left',
                  }}
                >
                  {item.done ? (
                    <CheckCircle2 size={19} className="text-success flex-shrink-0" />
                  ) : (
                    <Circle size={19} className="text-muted flex-shrink-0" />
                  )}
                  <div>
                    <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--color-brand-primary)' }}>{item.group}</div>
                    <div style={{ fontSize: 13.5, fontWeight: 550, textDecoration: item.done ? 'none' : 'none' }}>{item.text}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {exportNotice ? (
              <div
                className={`pill-badge ${exportNotice.type === 'ok' ? 'pos' : 'neg'}`}
                style={{ padding: '10px 14px', fontSize: 13, marginBottom: 12, display: 'inline-flex' }}
              >
                {exportNotice.text}
              </div>
            ) : null}
            <div className="bento-grid">
              {[
                {
                  fmt: 'xlsx',
                  title: 'Báo cáo Quản trị ĐBCL Excel 4-Sheet (.xlsx)',
                  desc: 'Bao gồm 4 Sheet: Danh sách chi tiết kèm Khoa/Môn/GV & Phiếu SLA, Thống kê Cảm xúc Edu-NPS, Phân bố Chủ đề và Điểm nóng Sự cố.',
                  icon: FileSpreadsheet,
                  badge: 'Khuyên dùng cho Họp Giao ban',
                },
                {
                  fmt: 'pdf',
                  title: 'Tóm tắt Điều hành Ban Giám hiệu (.pdf)',
                  desc: 'Bản in chuẩn A4 nhúng font tiếng Việt Unicode, trình bày 4 KPI toàn trường, phân bố chủ đề, phiếu khẩn và khuyến nghị.',
                  icon: FileText,
                  badge: 'Chuẩn Trình ký A4',
                },
                {
                  fmt: 'csv',
                  title: 'Dữ liệu Thô Chuẩn UTF-8-BOM (.csv)',
                  desc: 'Tệp dữ liệu phẳng chuẩn UTF-8-SIG tương thích trực tiếp với PowerBI, Tableau, SPSS và Microsoft Excel tiếng Việt.',
                  icon: Download,
                  badge: 'Phân tích BI / Thống kê',
                },
              ].map((card) => {
                const Icon = card.icon;
                const isBusy = exportingFmt === card.fmt;
                return (
                  <div key={card.fmt} className="bento-card bento-span-4">
                    <div className="bento-card-header">
                      <div className="bento-icon-tile">
                        <Icon size={20} />
                      </div>
                      <span className="pill-badge info">{card.badge}</span>
                    </div>
                    <h2 className="bento-title">{card.title}</h2>
                    <p className="bento-desc" style={{ flex: 1 }}>
                      {card.desc}
                    </p>
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={Boolean(exportingFmt)}
                      onClick={() => handleExportDownload(card.fmt)}
                    >
                      <Download size={15} />
                      <span>{isBusy ? `Đang xuất .${card.fmt.toUpperCase()}...` : `Tải tệp .${card.fmt.toUpperCase()}`}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

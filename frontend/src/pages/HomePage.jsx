import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  Send,
  Flame,
  ThumbsUp,
  QrCode,
  BarChart3,
  ShieldAlert,
  CheckCircle2,
  ArrowRight,
  Wrench,
  FileSpreadsheet,
  Building2,
  Clock,
  Activity,
} from 'lucide-react';
import { api } from '../services/api';
import QrCodeModal from '../components/QrCodeModal';

const QUICK_SAMPLES = [
  'Giảng viên giảng bài rất nhiệt tình dễ hiểu nhưng máy chiếu phòng B102 bị mờ và chập chờn.',
  'Hệ thống điều hòa phòng Lab C304 không mát vào buổi trưa, sinh viên rất khó tập trung thực hành.',
  'Chương trình môn Trí tuệ Nhân tạo cập nhật sát thực tế, bài tập lớn có rubric chấm điểm rõ ràng.',
];

export default function HomePage({ isMockMode }) {
  const navigate = useNavigate();
  const [draft, setDraft] = useState('');
  const [bundle, setBundle] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [activeQr, setActiveQr] = useState(null);
  const [upvotedIds, setUpvotedIds] = useState({});

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      api.getAnalyticsBundle(isMockMode, controller.signal),
      api.getCampaigns(isMockMode, controller.signal),
    ])
      .then(([analyticsData, campList]) => {
        setBundle(analyticsData);
        setCampaigns(campList || []);
      })
      .catch((err) => {
        if (err.name !== 'AbortError') console.error(err);
      });
    return () => controller.abort();
  }, [isMockMode]);

  const handleQuickAnalyze = (e) => {
    e.preventDefault();
    const q = draft.trim();
    if (!q) {
      navigate('/voice');
      return;
    }
    navigate(`/voice?q=${encodeURIComponent(q)}`);
  };

  const handleUpvoteHotspot = async (item) => {
    if (upvotedIds[item.id]) return;
    try {
      const res = await api.upvoteFeedback(item.id, isMockMode);
      setUpvotedIds((prev) => ({ ...prev, [item.id]: true }));
      setBundle((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          feed: prev.feed.map((f) =>
            f.id === item.id
              ? {
                  ...f,
                  upvote_count: res.upvote_count ?? (f.upvote_count || 0) + 1,
                  ticket:
                    f.ticket && res.escalated_to_urgent
                      ? { ...f.ticket, priority: 'URGENT' }
                      : f.ticket,
                }
              : f
          ),
        };
      });
    } catch (err) {
      console.error(err);
    }
  };

  const overview = bundle?.overview || {
    total_feedbacks: 0,
    satisfaction_rate: 0,
    urgent_count: 0,
    positive_count: 0,
  };
  const sla = bundle?.slaSummary || { sla_compliance_rate: 95.0, open_tickets: 0 };
  const faculties = bundle?.facultySummary?.faculties || [];
  const hotspots = (bundle?.feed || []).filter((f) => f.sentiment_id === 0 || f.is_urgent).slice(0, 3);

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        {/* Hero Glass Card Inspired by VKU Assist */}
        <section className="home-hero-glass">
          <div className="hero-pill-badge">
            <Sparkles size={14} />
            <span>Nền tảng AI Lắng nghe Sinh viên & Quản trị ĐBCL Khép kín</span>
          </div>

          <h1 className="home-hero-title">
            Mỗi ý kiến sinh viên đều được phân tích minh bạch và phản hồi đúng cam kết SLA
          </h1>

          <p className="home-hero-desc">
            Tự động tách mệnh đề đa khía cạnh (ABSA), giải thích từ khóa quyết định (TF-IDF × SVM), cấp mã theo dõi{' '}
            <code>#FB-XXXX</code> và điều phối phiếu xử lý tới đúng Khoa / Phòng ban.
          </p>

          <form className="hero-prompt-bar" onSubmit={handleQuickAnalyze}>
            <Sparkles size={18} className="text-brand flex-shrink-0" />
            <input
              type="text"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Nhập phản hồi về giảng viên, môn học, phòng máy hoặc cơ sở vật chất để AI bóc tách ngay..."
              aria-label="Nhập nhanh phản hồi sinh viên"
            />
            <button type="submit" className="hero-prompt-submit">
              <Send size={15} />
              <span>Phân tích & Gửi</span>
            </button>
          </form>

          <div className="hero-quick-pills">
            {QUICK_SAMPLES.map((sample, idx) => (
              <button
                key={idx}
                type="button"
                className="hero-quick-pill"
                onClick={() => navigate(`/voice?q=${encodeURIComponent(sample)}`)}
              >
                <ArrowRight size={13} className="text-brand" />
                <span>{sample.length > 68 ? `${sample.slice(0, 68)}...` : sample}</span>
              </button>
            ))}
          </div>
        </section>

        {/* 4 Apple Telemetry Stat Cards */}
        <section className="stats-grid-4" aria-label="Chỉ số vận hành toàn trường">
          <div className="stat-card">
            <div>
              <div className="stat-label">Tổng phản hồi đã xử lý</div>
              <div className="stat-value">{overview.total_feedbacks.toLocaleString()}</div>
              <div className="stat-sub">Phân loại tự động trên UIT-VSFC</div>
            </div>
            <div className="bento-icon-tile">
              <Activity size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Tỷ lệ Hài lòng Sinh viên</div>
              <div className="stat-value text-success">{Number(overview.satisfaction_rate || 0).toFixed(1)}%</div>
              <div className="stat-sub">{overview.positive_count || 0} phản hồi đánh giá tích cực</div>
            </div>
            <div className="bento-icon-tile green">
              <CheckCircle2 size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Cảnh báo Ưu tiên / Khẩn</div>
              <div className="stat-value text-danger">{overview.urgent_count || 0}</div>
              <div className="stat-sub">Tự động sinh phiếu Service Desk</div>
            </div>
            <div className="bento-icon-tile danger">
              <ShieldAlert size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Tuân thủ Cam kết SLA</div>
              <div className="stat-value text-brand">{Number(sla.sla_compliance_rate || 95).toFixed(1)}%</div>
              <div className="stat-sub">{sla.open_tickets || 0} phiếu đang mở theo dõi</div>
            </div>
            <div className="bento-icon-tile amber">
              <Clock size={19} />
            </div>
          </div>
        </section>

        {/* 12-Column Apple Bento Grid */}
        <section className="bento-grid">
          {/* Hotspot Upvoting Card */}
          <div className="bento-card bento-span-7">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile danger">
                  <Flame size={19} />
                </div>
                <div>
                  <h2 className="bento-title">Điểm nóng Học đường & Cộng đồng Đồng tình</h2>
                  <p className="bento-desc">
                    Sinh viên nhấn <strong>+1 Đồng tình</strong> cho sự cố chung; đạt mốc 5 lượt sẽ tự động nâng phiếu lên mức KHẨN CẤP (SLA 8h).
                  </p>
                </div>
              </div>
              <button type="button" className="btn-secondary" onClick={() => navigate('/voice?tab=track')}>
                <span>Tra cứu #FB</span>
                <ArrowRight size={14} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {hotspots.length === 0 ? (
                <div className="bento-desc" style={{ padding: 14 }}>
                  Hiện chưa có điểm nóng cơ sở vật chất hoặc học vụ nào cần cảnh báo.
                </div>
              ) : (
                hotspots.map((item) => (
                  <div
                    key={item.id}
                    style={{
                      padding: '13px 15px',
                      borderRadius: 14,
                      background: 'var(--glass-pill)',
                      border: '1px solid var(--color-border-subtle)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      flexWrap: 'wrap',
                    }}
                  >
                    <div style={{ flex: 1, minWidth: 220 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 5, flexWrap: 'wrap' }}>
                        <button
                          type="button"
                          className="pill-badge info"
                          onClick={() => navigate(`/voice?tab=track&track=${item.id}`)}
                          title="Xem chi tiết tiến độ xử lý"
                        >
                          {item.tracking_code}
                        </button>
                        <span className="pill-badge neg">{item.topic_label}</span>
                        {item.ticket ? (
                          <span className={`pill-badge ${item.ticket.priority === 'URGENT' ? 'neg' : 'neu'}`}>
                            {item.ticket.ticket_code} • {item.ticket.status}
                          </span>
                        ) : null}
                      </div>
                      <div style={{ fontSize: 13.5, fontWeight: 550 }}>{item.raw_text}</div>
                      {item.ticket?.official_response ? (
                        <div style={{ fontSize: 12, color: 'var(--color-status-success)', marginTop: 4 }}>
                          Phản hồi đơn vị: {item.ticket.official_response}
                        </div>
                      ) : null}
                    </div>

                    <button
                      type="button"
                      className={upvotedIds[item.id] ? 'btn-primary' : 'btn-secondary'}
                      onClick={() => handleUpvoteHotspot(item)}
                      disabled={Boolean(upvotedIds[item.id])}
                    >
                      <ThumbsUp size={14} />
                      <span>Đồng tình ({item.upvote_count || 0})</span>
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Active QR Survey Campaigns Card */}
          <div className="bento-card bento-span-5">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile">
                  <QrCode size={19} />
                </div>
                <div>
                  <h2 className="bento-title">Chiến dịch Khảo sát QR Lớp học</h2>
                  <p className="bento-desc">Quét QR cuối buổi học để điền sẵn Khoa, Học phần & Giảng viên.</p>
                </div>
              </div>
              <button type="button" className="btn-secondary" onClick={() => navigate('/lecturers')}>
                <span>Quản lý</span>
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {campaigns.slice(0, 3).map((camp) => (
                <div
                  key={camp.campaign_code}
                  style={{
                    padding: '12px 14px',
                    borderRadius: 14,
                    background: 'var(--glass-pill)',
                    border: '1px solid var(--color-border-subtle)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 8,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                    <div>
                      <div style={{ fontSize: 13.5, fontWeight: 700 }}>{camp.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', marginTop: 2 }}>
                        Phòng {camp.room_code || 'N/A'} • {camp.collected_count}/{camp.target_respondents} phiếu ({camp.completion_pct}%)
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ minHeight: 34, padding: '4px 11px', fontSize: 12 }}
                      onClick={() => setActiveQr(camp)}
                    >
                      <QrCode size={13} />
                      <span>Mã QR</span>
                    </button>
                  </div>
                  <div className="meter-bar-track">
                    <div className="meter-bar-fill" style={{ width: `${Math.min(100, camp.completion_pct || 0)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Faculty Edu-NPS Snapshot */}
          <div className="bento-card bento-span-7">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile green">
                  <Building2 size={19} />
                </div>
                <div>
                  <h2 className="bento-title">Bảng xếp hạng Hài lòng & Edu-NPS Cấp Khoa</h2>
                  <p className="bento-desc">Tổng hợp trực tiếp từ cơ sở dữ liệu khảo sát học kỳ hiện hành.</p>
                </div>
              </div>
              <button type="button" className="btn-secondary" onClick={() => navigate('/analytics')}>
                <BarChart3 size={14} />
                <span>Xem sâu</span>
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
              {faculties.slice(0, 4).map((fac) => (
                <div
                  key={fac.id || fac.code}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 12,
                    padding: '10px 14px',
                    borderRadius: 12,
                    background: 'var(--glass-pill)',
                    border: '1px solid var(--color-border-subtle)',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 13.5 }}>
                      [{fac.code}] {fac.name}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--color-text-secondary)' }}>
                      {fac.total_feedbacks} phản hồi • {fac.urgent_count} cảnh báo khẩn
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span className="pill-badge info">Edu-NPS {fac.edu_nps > 0 ? `+${fac.edu_nps}` : fac.edu_nps}</span>
                    <span className={`pill-badge ${fac.satisfaction_rate >= 75 ? 'pos' : 'neu'}`}>
                      {fac.satisfaction_rate}% Hài lòng
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Practical QA & Export Shortcuts */}
          <div className="bento-card bento-span-5">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile amber">
                  <Wrench size={19} />
                </div>
                <div>
                  <h2 className="bento-title">Tiện ích Kiểm định & Báo cáo Nhanh</h2>
                  <p className="bento-desc">Công cụ tác nghiệp thực tế cho Tổ Đảm bảo Chất lượng & Giáo vụ Khoa.</p>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
              <button type="button" className="bento-row-btn" onClick={() => navigate('/tools')}>
                <span>Mô phỏng Cải thiện Điểm hài lòng Khoa (What-If Edu-NPS)</span>
                <ArrowRight size={15} className="text-brand" />
              </button>
              <button type="button" className="bento-row-btn" onClick={() => navigate('/tools?tab=aun')}>
                <span>Checklist Rà soát Hồ sơ Học phần chuẩn AUN-QA</span>
                <ArrowRight size={15} className="text-brand" />
              </button>
              <button
                type="button"
                className="bento-row-btn"
                onClick={() => window.open(api.getExportUrl('xlsx'), '_blank', 'noopener')}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                  <FileSpreadsheet size={16} className="text-success" />
                  Tải ngay Báo cáo Quản trị Excel 4-Sheet (.xlsx)
                </span>
                <ArrowRight size={15} className="text-brand" />
              </button>
            </div>
          </div>
        </section>
      </div>

      <QrCodeModal
        campaign={activeQr}
        onClose={() => setActiveQr(null)}
        onNavigateSurvey={(code) => navigate(`/voice?campaign=${encodeURIComponent(code)}`)}
      />
    </div>
  );
}

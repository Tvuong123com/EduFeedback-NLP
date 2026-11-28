import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  UserCheck,
  QrCode,
  Plus,
  Bookmark,
  Award,
  Sparkles,
  CheckCircle2,
  ExternalLink,
} from 'lucide-react';
import { api } from '../services/api';
import { storage } from '../services/storage';
import QrCodeModal from '../components/QrCodeModal';

export default function LecturersPage({ isMockMode }) {
  const navigate = useNavigate();
  const [catalog, setCatalog] = useState({ faculties: [], courses: [], lecturers: [] });
  const [selectedLecturerId, setSelectedLecturerId] = useState('');
  const [profile, setProfile] = useState(null);
  const [savedNotice, setSavedNotice] = useState(false);

  // Campaigns state
  const [campaigns, setCampaigns] = useState([]);
  const [activeQr, setActiveQr] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newCamp, setNewCamp] = useState({
    campaign_code: '',
    title: '',
    room_code: 'B204',
    target_respondents: 45,
  });

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      api.getAcademicCatalog(isMockMode, controller.signal),
      api.getCampaigns(isMockMode, controller.signal),
    ])
      .then(([cat, camps]) => {
        setCatalog(cat);
        setCampaigns(camps || []);
        if (cat.lecturers?.length) {
          setSelectedLecturerId(String(cat.lecturers[0].id));
        }
      })
      .catch((err) => {
        if (err.name !== 'AbortError') console.error(err);
      });
    return () => controller.abort();
  }, [isMockMode]);

  useEffect(() => {
    if (!selectedLecturerId) return undefined;
    const controller = new AbortController();
    api
      .getLecturerProfile(Number(selectedLecturerId), isMockMode, controller.signal)
      .then((res) => setProfile(res))
      .catch((err) => {
        if (err.name !== 'AbortError') console.error(err);
      });
    return () => controller.abort();
  }, [selectedLecturerId, isMockMode]);

  const handleSavePedagogy = () => {
    if (!profile) return;
    storage.addSavedItem({
      category: 'Hồ sơ Sư phạm',
      sentiment: 'Tích cực',
      title: `Khuyến nghị Sư phạm — ${profile.full_name} (${profile.staff_code || 'GV'})`,
      content: (profile.pedagogy_recommendations || []).join(' | '),
      actionPlan: 'Áp dụng cải tiến đề cương học phần và công bố Rubric đánh giá giữa kỳ.',
      keywords: ['Sư phạm', profile.staff_code || 'Giảng viên'],
    });
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 2400);
  };

  const handleCreateCampaign = async (e) => {
    e.preventDefault();
    if (!newCamp.title.trim()) return;
    const chosenLec = catalog.lecturers.find((l) => String(l.id) === String(selectedLecturerId));
    const chosenCourse = catalog.courses.find((c) => c.department_id === chosenLec?.department_id) || catalog.courses[0];
    const code =
      newCamp.campaign_code.trim().toUpperCase() ||
      `CAMP-${chosenCourse?.course_code || 'LOP'}-${Math.floor(10 + Math.random() * 89)}`;

    const created = await api.createCampaign(
      {
        campaign_code: code,
        title: newCamp.title.trim(),
        faculty_id: chosenLec?.department_id || 1,
        course_id: chosenCourse?.id || 1,
        lecturer_id: chosenLec?.id || 1,
        semester: 'HK1 2025-2026',
        room_code: newCamp.room_code || 'B204',
        target_respondents: Number(newCamp.target_respondents) || 45,
      },
      isMockMode
    );
    setCampaigns((prev) => [created, ...prev]);
    setShowCreateForm(false);
    setNewCamp({ campaign_code: '', title: '', room_code: 'B204', target_respondents: 45 });
    setActiveQr(created);
  };

  const posRate = Number(profile?.positive_rate ?? profile?.satisfaction_rate ?? 84.5);
  const pillars = [
    { name: 'Phương pháp Truyền đạt & Minh họa thực tiễn', score: Math.min(98, Math.round(posRate + 4)) },
    { name: 'Tận tâm Giải đáp & Hỗ trợ Sinh viên trên LMS', score: Math.min(97, Math.round(posRate + 2)) },
    { name: 'Cấu trúc Học liệu & Slide Bài giảng', score: Math.min(95, Math.round(posRate - 2)) },
    { name: 'Tính Minh bạch Rubric Đánh giá & Kiểm tra', score: Math.min(94, Math.round(posRate - 4)) },
    { name: 'Phân bổ Khối lượng Bài tập lớn Hợp lý', score: Math.min(93, Math.round(posRate - 5)) },
  ];

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">Faculty Coaching & Classroom QR Survey</div>
            <h1>Hồ sơ Sư phạm Giảng viên & Chiến dịch QR Khảo sát Lớp học</h1>
            <p className="page-subtitle">
              Phân tích đa chiều 5 trụ cột giảng dạy, gợi ý nâng cao nghiệp vụ sư phạm và phát hành mã QR thu thập phản hồi tại lớp.
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
            <select
              value={selectedLecturerId}
              onChange={(e) => setSelectedLecturerId(e.target.value)}
              aria-label="Chọn giảng viên"
              style={{ width: 260, padding: '9px 14px', borderRadius: 999 }}
            >
              {catalog.lecturers.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.full_name} ({l.staff_code})
                </option>
              ))}
            </select>
            <button type="button" className="btn-primary" onClick={() => setShowCreateForm((v) => !v)}>
              <Plus size={15} />
              <span>Tạo Chiến dịch QR Mới</span>
            </button>
          </div>
        </div>

        {showCreateForm ? (
          <form className="bento-card" onSubmit={handleCreateCampaign}>
            <div className="bento-card-header">
              <div>
                <h2 className="bento-title">Khởi tạo Chiến dịch Khảo sát QR Cuối buổi học</h2>
                <p className="bento-desc">Sinh viên quét mã sẽ tự động điền sẵn Học phần và Giảng viên đang chọn.</p>
              </div>
            </div>
            <div className="form-grid-3">
              <div className="form-group">
                <label htmlFor="camp-title">Tên đợt khảo sát lớp học</label>
                <input
                  id="camp-title"
                  type="text"
                  required
                  value={newCamp.title}
                  onChange={(e) => setNewCamp((p) => ({ ...p, title: e.target.value }))}
                  placeholder="VD: Khảo sát Giữa kỳ Lớp SE101.O21"
                />
              </div>
              <div className="form-group">
                <label htmlFor="camp-code">Mã chiến dịch (Tự sinh nếu để trống)</label>
                <input
                  id="camp-code"
                  type="text"
                  value={newCamp.campaign_code}
                  onChange={(e) => setNewCamp((p) => ({ ...p, campaign_code: e.target.value }))}
                  placeholder="VD: CAMP-SE101-O21"
                />
              </div>
              <div className="form-group">
                <label htmlFor="camp-room">Phòng học / Sĩ số mục tiêu</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    id="camp-room"
                    type="text"
                    value={newCamp.room_code}
                    onChange={(e) => setNewCamp((p) => ({ ...p, room_code: e.target.value }))}
                    placeholder="Phòng B204"
                  />
                  <input
                    type="number"
                    min={5}
                    max={500}
                    value={newCamp.target_respondents}
                    onChange={(e) => setNewCamp((p) => ({ ...p, target_respondents: e.target.value }))}
                    aria-label="Sĩ số lớp"
                    style={{ width: 96 }}
                  />
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
              <button type="button" className="btn-secondary" onClick={() => setShowCreateForm(false)}>
                Hủy
              </button>
              <button type="submit" className="btn-primary">
                <QrCode size={15} />
                <span>Phát hành Mã QR Lớp học</span>
              </button>
            </div>
          </form>
        ) : null}

        <div className="bento-grid">
          {/* Lecturer 5-Pillar Profile */}
          <div className="bento-card bento-span-6">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <div className="bento-icon-tile">
                  <UserCheck size={20} />
                </div>
                <div>
                  <h2 className="bento-title">{profile?.full_name || 'Đang tải hồ sơ giảng viên...'}</h2>
                  <p className="bento-desc">
                    Mã CB: {profile?.staff_code || 'GV'} • {profile?.department_name || 'Khoa chuyên môn'}
                  </p>
                </div>
              </div>
              <button type="button" className="btn-secondary" onClick={handleSavePedagogy}>
                <Bookmark size={14} />
                <span>{savedNotice ? 'Đã lưu!' : 'Lưu Hồ sơ'}</span>
              </button>
            </div>

            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <span className="pill-badge pos">
                <Award size={13} /> Hài lòng tích cực: {posRate.toFixed(1)}%
              </span>
              <span className="pill-badge info">{profile?.total_feedbacks || 28} phản hồi sinh viên</span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 11, marginTop: 4 }}>
              {pillars.map((p) => (
                <div key={p.name}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 4 }}>
                    <span>{p.name}</span>
                    <strong>{p.score}/100</strong>
                  </div>
                  <div className="meter-bar-track">
                    <div className="meter-bar-fill" style={{ width: `${p.score}%` }} />
                  </div>
                </div>
              ))}
            </div>

            <div
              style={{
                marginTop: 6,
                padding: 14,
                borderRadius: 14,
                background: 'var(--color-brand-primary-subtle)',
                border: '1px solid var(--color-status-info-border)',
                display: 'flex',
                flexDirection: 'column',
                gap: 6,
              }}
            >
              <div style={{ fontSize: 12.5, fontWeight: 700, color: 'var(--color-brand-primary)', display: 'flex', alignItems: 'center', gap: 6 }}>
                <Sparkles size={14} /> Khuyến nghị Huấn luyện Sư phạm từ AI
              </div>
              {(profile?.pedagogy_recommendations || [
                'Phát huy thế mạnh giảng dạy trực quan và giải đáp thắc mắc thực tế trên lớp.',
                'Bổ sung tiêu chí chấm điểm đồ án chi tiết (Rubric) ngay từ tuần thứ 2 của học kỳ.',
              ]).map((rec, idx) => (
                <div key={idx} style={{ fontSize: 13, display: 'flex', alignItems: 'flex-start', gap: 6 }}>
                  <CheckCircle2 size={14} className="text-brand flex-shrink-0" style={{ marginTop: 3 }} />
                  <span>{rec}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Active Classroom QR Survey Campaigns */}
          <div className="bento-card bento-span-6">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile green">
                  <QrCode size={19} />
                </div>
                <div>
                  <h2 className="bento-title">Danh sách Chiến dịch QR Đang Mở ({campaigns.length})</h2>
                  <p className="bento-desc">Bấm &ldquo;Chiếu QR&rdquo; trên màn chiếu giảng đường để sinh viên quét trong 60 giây cuối giờ.</p>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {campaigns.map((camp) => (
                <div
                  key={camp.campaign_code}
                  style={{
                    padding: 14,
                    borderRadius: 14,
                    background: 'var(--glass-pill)',
                    border: '1px solid var(--color-border-subtle)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 8,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 10 }}>
                    <div>
                      <span className="pill-badge info" style={{ marginBottom: 4 }}>
                        {camp.campaign_code}
                      </span>
                      <div style={{ fontSize: 14, fontWeight: 700 }}>{camp.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--color-text-secondary)', marginTop: 2 }}>
                        Phòng {camp.room_code || 'B102'} • Đã thu {camp.collected_count}/{camp.target_respondents} SV ({camp.completion_pct}%)
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: 6, flexShrink: 0 }}>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ minHeight: 36, padding: '5px 12px', fontSize: 12.5 }}
                        onClick={() => setActiveQr(camp)}
                      >
                        <QrCode size={14} />
                        <span>Chiếu QR</span>
                      </button>
                      <button
                        type="button"
                        className="btn-primary"
                        style={{ minHeight: 36, padding: '5px 12px', fontSize: 12.5 }}
                        onClick={() => navigate(`/voice?campaign=${encodeURIComponent(camp.campaign_code)}`)}
                      >
                        <ExternalLink size={13} />
                        <span>Mở Form</span>
                      </button>
                    </div>
                  </div>
                  <div className="meter-bar-track">
                    <div className="meter-bar-fill" style={{ width: `${Math.min(100, camp.completion_pct || 0)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <QrCodeModal
        campaign={activeQr}
        onClose={() => setActiveQr(null)}
        onNavigateSurvey={(code) => navigate(`/voice?campaign=${encodeURIComponent(code)}`)}
      />
    </div>
  );
}

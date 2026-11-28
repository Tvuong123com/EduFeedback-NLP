import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  MessageSquareText,
  Search,
  Sparkles,
  Send,
  Bookmark,
  CheckCircle2,
  AlertTriangle,
  ThumbsUp,
  ThumbsDown,
  Layers,
  ShieldCheck,
  QrCode,
  ArrowRight,
} from 'lucide-react';
import { api } from '../services/api';
import { storage } from '../services/storage';

const SAMPLE_SENTENCES = [
  {
    label: 'Câu ghép Đa khía cạnh (Khen GV + Báo hỏng Máy chiếu)',
    text: 'Thầy giảng bài cực kỳ tâm huyết và dễ hiểu, tuy nhiên máy chiếu phòng B102 bị mờ nặng làm cuối lớp không nhìn thấy slide.',
  },
  {
    label: 'Sự cố Cơ sở vật chất Khẩn cấp',
    text: 'Điều hòa phòng thực hành C304 hỏng hoàn toàn và ổ cắm điện dãy bàn cuối bị lỏng rất nguy hiểm.',
  },
  {
    label: 'Góp ý Chương trình & Khối lượng Đồ án',
    text: 'Môn học cung cấp nhiều kiến thức nền tảng hay nhưng khối lượng bài tập lớn dồn vào tuần cuối hơi quá tải.',
  },
];

export default function VoicePage({ isMockMode }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') === 'track' ? 'track' : 'submit';
  const [activeTab, setActiveTab] = useState(initialTab);

  // Catalog & Campaign state
  const [catalog, setCatalog] = useState({ faculties: [], courses: [], lecturers: [] });
  const [campaigns, setCampaigns] = useState([]);
  const [facultyId, setFacultyId] = useState('');
  const [courseId, setCourseId] = useState('');
  const [lecturerId, setLecturerId] = useState('');
  const [campaignCode, setCampaignCode] = useState(searchParams.get('campaign') || '');

  // Submit & XAI state
  const [text, setText] = useState(searchParams.get('q') || SAMPLE_SENTENCES[0].text);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [savedToast, setSavedToast] = useState(false);

  // Closed-loop Tracking & Upvote Feed state
  const [trackInput, setTrackInput] = useState(searchParams.get('track') || '1');
  const [trackedDetail, setTrackedDetail] = useState(null);
  const [trackError, setTrackError] = useState('');
  const [csatSent, setCsatSent] = useState('');
  const [publicFeed, setPublicFeed] = useState([]);
  const [upvotedMap, setUpvotedMap] = useState({});

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      api.getAcademicCatalog(isMockMode, controller.signal),
      api.getCampaigns(isMockMode, controller.signal),
      api.getPublicFeed(isMockMode, controller.signal),
    ])
      .then(([cat, camps, feed]) => {
        setCatalog(cat);
        setCampaigns(camps || []);
        setPublicFeed(feed || []);
        if (cat.faculties?.length && !facultyId) {
          setFacultyId(String(cat.faculties[0].id));
        }
      })
      .catch((err) => {
        if (err.name !== 'AbortError') console.error(err);
      });
    return () => controller.abort();
  }, [isMockMode]);

  // Apply QR campaign prefill when ?campaign=CODE is present
  useEffect(() => {
    const qCamp = searchParams.get('campaign');
    if (qCamp && campaigns.length > 0) {
      setCampaignCode(qCamp);
      const matched = campaigns.find((c) => c.campaign_code.toUpperCase() === qCamp.toUpperCase());
      if (matched) {
        if (matched.faculty_id) setFacultyId(String(matched.faculty_id));
        if (matched.course_id) setCourseId(String(matched.course_id));
        if (matched.lecturer_id) setLecturerId(String(matched.lecturer_id));
      }
    }
  }, [searchParams, campaigns]);

  // Auto-run if navigated from Home / Spotlight with ?q=
  useEffect(() => {
    const qParam = searchParams.get('q');
    const tabParam = searchParams.get('tab');
    const trackParam = searchParams.get('track');
    if (tabParam === 'track') {
      setActiveTab('track');
      if (trackParam) {
        setTrackInput(trackParam);
        handleLookupTrack(trackParam);
      }
    } else if (qParam) {
      setActiveTab('submit');
      setText(qParam);
      handleAnalyzeOnly(qParam);
    }
  }, [searchParams]);

  const filteredCourses = catalog.courses.filter(
    (c) => !facultyId || String(c.department_id) === String(facultyId)
  );
  const filteredLecturers = catalog.lecturers.filter(
    (l) => !facultyId || String(l.department_id) === String(facultyId)
  );

  const handleAnalyzeOnly = async (targetText = text) => {
    if (!targetText.trim()) return;
    setSubmitting(true);
    try {
      const data = await api.explainOnly(targetText.trim(), isMockMode);
      setResult(data);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitOfficial = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSubmitting(true);
    try {
      const data = await api.submitFeedback({
        text: text.trim(),
        faculty_id: facultyId ? Number(facultyId) : null,
        course_id: courseId ? Number(courseId) : null,
        lecturer_id: lecturerId ? Number(lecturerId) : null,
        campaign_code: campaignCode || null,
        auto_ticket: true,
        isMock: isMockMode,
      });
      setResult(data);
      if (data?.feedback_id) {
        storage.pushRecentTrack(data.feedback_id);
        setTrackInput(String(data.feedback_id));
      }
      const updatedFeed = await api.getPublicFeed(isMockMode);
      setPublicFeed(updatedFeed || []);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveInsight = () => {
    if (!result?.explained) return;
    const exp = result.explained;
    storage.addSavedItem({
      category: exp.topic_label || 'Phân tích AI',
      sentiment: exp.sentiment_label,
      title: `${result.tracking_code || 'XAI'} — ${exp.topic_label} (${exp.sentiment_label})`,
      content: exp.original_text,
      actionPlan: result.recommendation?.action_plan || 'Theo dõi định kỳ trên bảng điều khiển ĐBCL.',
      keywords: [...(exp.sentiment_keywords || []), ...(exp.topic_keywords || [])].map((k) => k.term),
    });
    setSavedToast(true);
    setTimeout(() => setSavedToast(false), 2500);
  };

  const parseFeedbackId = (rawVal) => {
    const digits = String(rawVal || '').replace(/[^0-9]/g, '');
    return digits ? Number(digits) : 0;
  };

  const handleLookupTrack = async (overrideVal = null) => {
    const fid = parseFeedbackId(overrideVal ?? trackInput);
    if (!fid) {
      setTrackError('Vui lòng nhập mã hợp lệ (ví dụ: #FB-0001 hoặc 1).');
      return;
    }
    setTrackError('');
    setCsatSent('');
    try {
      const detail = await api.trackFeedback(fid, isMockMode);
      setTrackedDetail(detail);
      storage.pushRecentTrack(fid);
    } catch (err) {
      setTrackedDetail(null);
      setTrackError(err.message || `Không tìm thấy mã phản hồi #FB-${String(fid).padStart(4, '0')}.`);
    }
  };

  useEffect(() => {
    if (activeTab === 'track' && !trackedDetail) {
      handleLookupTrack(trackInput || '1');
    }
  }, [activeTab, isMockMode]);

  const handleVoteFeedItem = async (item) => {
    if (upvotedMap[item.id]) return;
    try {
      const res = await api.upvoteFeedback(item.id, isMockMode);
      setUpvotedMap((prev) => ({ ...prev, [item.id]: true }));
      setPublicFeed((prev) =>
        prev.map((f) =>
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
        )
      );
      if (trackedDetail?.feedback_id === item.id) {
        handleLookupTrack(item.id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleSendCsat = async (rating) => {
    if (!trackedDetail?.ticket?.ticket_id) return;
    try {
      await api.submitTicketCsat(trackedDetail.ticket.ticket_id, rating, '', isMockMode);
      setCsatSent(rating);
      setTrackedDetail((prev) =>
        prev
          ? {
              ...prev,
              ticket: { ...prev.ticket, student_csat: rating },
            }
          : prev
      );
    } catch (err) {
      console.error(err);
    }
  };

  const exp = result?.explained;
  const sentBadgeClass =
    exp?.sentiment_id === 2 ? 'pos' : exp?.sentiment_id === 0 ? 'neg' : 'neu';

  const ticketStatusOrder = ['NEW', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'];
  const currentStepIdx = trackedDetail?.ticket
    ? Math.max(0, ticketStatusOrder.indexOf(trackedDetail.ticket.status))
    : 0;

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">Student Voice & Explainable NLP Loop</div>
            <h1>Cổng Tiếng nói Sinh viên & Tra cứu Phản hồi Khép kín</h1>
            <p className="page-subtitle">
              Gửi ý kiến ẩn danh có giải thích AI minh bạch, theo dõi tiến độ xử lý theo mã <code>#FB-XXXX</code> và cộng đồng đồng tình sự cố chung.
            </p>
          </div>

          <div className="apple-segmented-control" role="tablist">
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'submit' ? ' active' : ''}`}
              onClick={() => {
                setActiveTab('submit');
                setSearchParams({});
              }}
            >
              <MessageSquareText size={15} />
              <span>Gửi Phản hồi & Giải thích AI</span>
            </button>
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'track' ? ' active' : ''}`}
              onClick={() => setActiveTab('track')}
            >
              <Search size={15} />
              <span>Tra cứu #FB & Đồng tình Cộng đồng</span>
            </button>
          </div>
        </div>

        {activeTab === 'submit' ? (
          <div className="bento-grid">
            {/* Input Form Card */}
            <form className="bento-card bento-span-6" onSubmit={handleSubmitOfficial}>
              <div className="bento-card-header">
                <div>
                  <h2 className="bento-title">Biểu mẫu Phản hồi Học thuật Ẩn danh</h2>
                  <p className="bento-desc">Mọi phản hồi không lưu danh tính cá nhân sinh viên.</p>
                </div>
                {campaignCode ? (
                  <span className="pill-badge info">
                    <QrCode size={13} /> {campaignCode}
                  </span>
                ) : null}
              </div>

              <div className="form-grid-2">
                <div className="form-group">
                  <label htmlFor="sel-campaign">Chiến dịch Khảo sát QR (Tùy chọn)</label>
                  <select
                    id="sel-campaign"
                    value={campaignCode}
                    onChange={(e) => {
                      const val = e.target.value;
                      setCampaignCode(val);
                      const found = campaigns.find((c) => c.campaign_code === val);
                      if (found?.faculty_id) setFacultyId(String(found.faculty_id));
                      if (found?.course_id) setCourseId(String(found.course_id));
                      if (found?.lecturer_id) setLecturerId(String(found.lecturer_id));
                    }}
                  >
                    <option value="">-- Gửi tự do không theo chiến dịch --</option>
                    {campaigns.map((c) => (
                      <option key={c.campaign_code} value={c.campaign_code}>
                        [{c.campaign_code}] {c.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="sel-faculty">Khoa / Đơn vị Đào tạo</label>
                  <select
                    id="sel-faculty"
                    value={facultyId}
                    onChange={(e) => {
                      setFacultyId(e.target.value);
                      setCourseId('');
                      setLecturerId('');
                    }}
                  >
                    <option value="">-- Chọn Khoa --</option>
                    {catalog.faculties.map((f) => (
                      <option key={f.id} value={f.id}>
                        [{f.code}] {f.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="sel-course">Học phần</label>
                  <select id="sel-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
                    <option value="">-- Chọn Học phần --</option>
                    {filteredCourses.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.course_code} — {c.course_name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="sel-lecturer">Giảng viên phụ trách</label>
                  <select id="sel-lecturer" value={lecturerId} onChange={(e) => setLecturerId(e.target.value)}>
                    <option value="">-- Chọn Giảng viên --</option>
                    {filteredLecturers.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.full_name} ({l.staff_code})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="feedback-textarea">Nội dung ý kiến đóng góp (Hỗ trợ bóc tách câu ghép đa khía cạnh)</label>
                <textarea
                  id="feedback-textarea"
                  rows={4}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="Ví dụ: Giảng viên truyền đạt dễ hiểu nhưng phòng máy A205 thiếu ổ cắm điện..."
                />
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {SAMPLE_SENTENCES.map((s, i) => (
                  <button
                    key={i}
                    type="button"
                    className="hero-quick-pill"
                    style={{ fontSize: 12 }}
                    onClick={() => setText(s.text)}
                  >
                    <span>Mẫu: {s.label}</span>
                  </button>
                ))}
              </div>

              <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end', flexWrap: 'wrap', marginTop: 4 }}>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={submitting || !text.trim()}
                  onClick={() => handleAnalyzeOnly(text)}
                >
                  <Sparkles size={15} />
                  <span>Xem trước Giải thích AI</span>
                </button>
                <button type="submit" className="btn-primary" disabled={submitting || !text.trim()}>
                  <Send size={15} />
                  <span>{submitting ? 'Đang xử lý NLP...' : 'Gửi Chính thức & Nhận Mã #FB'}</span>
                </button>
              </div>
            </form>

            {/* Live XAI & Multi-Aspect Result Card */}
            <div className="bento-card bento-span-6">
              <div className="bento-card-header">
                <div>
                  <h2 className="bento-title">Kết quả Bóc tách XAI & Khuyến nghị Hành động</h2>
                  <p className="bento-desc">Giải thích trọng số từ khóa TF-IDF × LinearSVC & phân rã mệnh đề ABSA.</p>
                </div>
                {exp ? (
                  <button type="button" className="btn-secondary" onClick={handleSaveInsight}>
                    <Bookmark size={14} />
                    <span>{savedToast ? 'Đã lưu vào kho!' : 'Lưu Insight'}</span>
                  </button>
                ) : null}
              </div>

              {!exp ? (
                <div
                  style={{
                    flex: 1,
                    minHeight: 240,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    textAlign: 'center',
                    gap: 10,
                    color: 'var(--color-text-muted)',
                  }}
                >
                  <Sparkles size={28} className="text-brand" />
                  <p style={{ maxWidth: 380, fontSize: 13.5 }}>
                    Nhấn <strong>Xem trước Giải thích AI</strong> hoặc <strong>Gửi Chính thức</strong> để xem phân rã đa khía cạnh và nhận mã theo dõi xử lý.
                  </p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {result.feedback_id ? (
                    <div
                      style={{
                        padding: '12px 15px',
                        borderRadius: 14,
                        background: 'var(--color-status-success-bg)',
                        border: '1px solid var(--color-status-success-border)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 10,
                        flexWrap: 'wrap',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <CheckCircle2 size={18} className="text-success" />
                        <span style={{ fontSize: 13.5, fontWeight: 650 }}>
                          Đã ghi nhận mã <strong>{result.tracking_code}</strong>
                          {result.ticket ? ` • Tự động mở phiếu ${result.ticket.ticket_code} (${result.ticket.assigned_department})` : ''}
                        </span>
                      </div>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                        onClick={() => {
                          setActiveTab('track');
                          setTrackInput(String(result.feedback_id));
                          handleLookupTrack(result.feedback_id);
                        }}
                      >
                        <span>Theo dõi Tiến độ</span>
                        <ArrowRight size={13} />
                      </button>
                    </div>
                  ) : null}

                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    <span className={`pill-badge ${sentBadgeClass}`}>
                      Cảm xúc: {exp.sentiment_label} ({Math.round((exp.sentiment_confidence || 0) * 100)}%)
                    </span>
                    <span className="pill-badge info">
                      Chủ đề: {exp.topic_label} ({Math.round((exp.topic_confidence || 0) * 100)}%)
                    </span>
                    <span className="pill-badge pos">
                      Chất lượng phản hồi: {exp.triage?.quality_score || 85}/100
                    </span>
                    {exp.is_urgent ? (
                      <span className="pill-badge neg">
                        <AlertTriangle size={12} /> Ưu tiên SLA khẩn
                      </span>
                    ) : null}
                  </div>

                  {/* Multi-Aspect Clause Cards */}
                  {result.aspects?.length > 0 ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>
                        <Layers size={13} style={{ verticalAlign: '-2px', marginRight: 5 }} />
                        Phân tách Mệnh đề Đa khía cạnh ({result.aspects.length} vế)
                      </div>
                      {result.aspects.map((asp, idx) => (
                        <div
                          key={idx}
                          style={{
                            padding: '10px 13px',
                            borderRadius: 12,
                            background: 'var(--glass-pill)',
                            border: '1px solid var(--color-border-subtle)',
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, marginBottom: 4 }}>
                            <span className="pill-badge info">{asp.topic_label}</span>
                            <span className={`pill-badge ${asp.sentiment_id === 2 ? 'pos' : asp.sentiment_id === 0 ? 'neg' : 'neu'}`}>
                              {asp.sentiment_label} ({Math.round((asp.confidence || 0.9) * 100)}%)
                            </span>
                          </div>
                          <div style={{ fontSize: 13.5, fontWeight: 550 }}>&ldquo;{asp.clause_text}&rdquo;</div>
                          {asp.recommended_action ? (
                            <div style={{ fontSize: 12, color: 'var(--color-brand-primary)', marginTop: 4 }}>
                              Hành động đề xuất: {asp.recommended_action}
                            </div>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  ) : null}

                  {/* XAI Keywords */}
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--color-text-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
                      Từ khóa đóng góp trọng số cao nhất (TF-IDF × SVM)
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                      {[...(exp.sentiment_keywords || []), ...(exp.topic_keywords || [])].slice(0, 8).map((kw, idx) => (
                        <span key={idx} className="pill-badge info">
                          {kw.term} ({kw.impact > 0 ? `+${kw.impact.toFixed(2)}` : kw.impact.toFixed(2)})
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Action Recommendation */}
                  {result.recommendation ? (
                    <div
                      style={{
                        padding: '12px 14px',
                        borderRadius: 14,
                        background: 'var(--color-brand-primary-subtle)',
                        border: '1px solid var(--color-status-info-border)',
                      }}
                    >
                      <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--color-brand-primary)' }}>
                        Định tuyến: {result.recommendation.target_department} (SLA {result.recommendation.sla_hours}h)
                      </div>
                      <div style={{ fontSize: 13, marginTop: 3 }}>{result.recommendation.action_plan}</div>
                    </div>
                  ) : null}
                </div>
              )}
            </div>
          </div>
        ) : (
          /* Tab 2: Track #FB-XXXX & Community Upvote Feed */
          <div className="bento-grid">
            <div className="bento-card bento-span-6">
              <div className="bento-card-header">
                <div>
                  <h2 className="bento-title">Tra cứu Minh bạch Mã Phản hồi #FB-XXXX</h2>
                  <p className="bento-desc">Kiểm tra trạng thái xử lý thực tế và đánh giá chất lượng giải quyết của Phòng ban.</p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: 8 }}>
                <input
                  type="text"
                  value={trackInput}
                  onChange={(e) => setTrackInput(e.target.value)}
                  placeholder="Nhập mã #FB-0001 hoặc số ID..."
                  aria-label="Mã tra cứu phản hồi"
                  style={{ flex: 1, padding: '10px 14px' }}
                />
                <button type="button" className="btn-primary" onClick={() => handleLookupTrack()}>
                  <Search size={15} />
                  <span>Tra cứu</span>
                </button>
              </div>

              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                <span style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Tra cứu gần đây:</span>
                {storage.getRecentTracks().map((id) => (
                  <button
                    key={id}
                    type="button"
                    className="hero-quick-pill"
                    style={{ minHeight: 30, padding: '3px 10px', fontSize: 12 }}
                    onClick={() => {
                      setTrackInput(String(id));
                      handleLookupTrack(id);
                    }}
                  >
                    #FB-{String(id).padStart(4, '0')}
                  </button>
                ))}
              </div>

              {trackError ? (
                <div className="pill-badge neg" style={{ padding: '10px 14px' }}>
                  {trackError}
                </div>
              ) : null}

              {trackedDetail ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div
                    style={{
                      padding: 14,
                      borderRadius: 14,
                      background: 'var(--glass-pill)',
                      border: '1px solid var(--color-border-subtle)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, flexWrap: 'wrap', gap: 6 }}>
                      <strong>{trackedDetail.tracking_code}</strong>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <span className="pill-badge info">{trackedDetail.topic_label}</span>
                        <span className="pill-badge pos">{trackedDetail.upvote_count || 0} đồng tình</span>
                      </div>
                    </div>
                    <p style={{ fontSize: 13.5 }}>{trackedDetail.raw_text}</p>
                  </div>

                  {trackedDetail.ticket ? (
                    <>
                      <div className="stepper-grid">
                        {[
                          { code: 'NEW', label: 'Tiếp nhận' },
                          { code: 'IN_PROGRESS', label: 'Đang xử lý' },
                          { code: 'RESOLVED', label: 'Đã khắc phục' },
                          { code: 'CLOSED', label: 'Hoàn tất' },
                        ].map((st, idx) => (
                          <div
                            key={st.code}
                            className={`stepper-item${idx < currentStepIdx ? ' done' : idx === currentStepIdx ? ' active' : ''}`}
                          >
                            <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--color-text-muted)' }}>Bước {idx + 1}</span>
                            <strong style={{ fontSize: 13 }}>{st.label}</strong>
                          </div>
                        ))}
                      </div>

                      <div
                        style={{
                          padding: 14,
                          borderRadius: 14,
                          background: 'var(--color-status-success-bg)',
                          border: '1px solid var(--color-status-success-border)',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: 13 }}>
                          <ShieldCheck size={16} className="text-success" />
                          <span>Phản hồi Chính thức từ {trackedDetail.ticket.assigned_department}</span>
                        </div>
                        <p style={{ fontSize: 13.5, marginTop: 6 }}>
                          {trackedDetail.ticket.official_response ||
                            trackedDetail.ticket.recommendation_action ||
                            'Đơn vị chức năng đã tiếp nhận phiếu và đang triển khai kiểm tra theo thời hạn SLA.'}
                        </p>

                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 12, flexWrap: 'wrap' }}>
                          <span style={{ fontSize: 12.5, fontWeight: 600 }}>Kết quả xử lý này có hữu ích với bạn?</span>
                          <button
                            type="button"
                            className={
                              (csatSent || trackedDetail.ticket.student_csat) === 'helpful' ? 'btn-primary' : 'btn-secondary'
                            }
                            style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                            onClick={() => handleSendCsat('helpful')}
                          >
                            <ThumbsUp size={13} /> Hài lòng
                          </button>
                          <button
                            type="button"
                            className={
                              (csatSent || trackedDetail.ticket.student_csat) === 'not_helpful' ? 'btn-primary' : 'btn-secondary'
                            }
                            style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                            onClick={() => handleSendCsat('not_helpful')}
                          >
                            <ThumbsDown size={13} /> Cần xử lý thêm
                          </button>
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="bento-desc">
                      Phản hồi này mang tính chất khen ngợi / đóng góp định kỳ và đã được tổng hợp vào báo cáo Học phần của Khoa.
                    </div>
                  )}
                </div>
              ) : null}
            </div>

            {/* Right: Public Upvoting Feed */}
            <div className="bento-card bento-span-6">
              <div className="bento-card-header">
                <div>
                  <h2 className="bento-title">Bảng tin Phản ánh Học đường Công khai</h2>
                  <p className="bento-desc">
                    Nhấn <strong>Đồng tình (+1)</strong> nếu bạn gặp cùng vấn đề để hệ thống ưu tiên đẩy nhanh SLA xử lý.
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 500, overflowY: 'auto' }}>
                {publicFeed.slice(0, 12).map((item) => (
                  <div
                    key={item.id}
                    style={{
                      padding: '12px 14px',
                      borderRadius: 14,
                      background: 'var(--glass-pill)',
                      border: '1px solid var(--color-border-subtle)',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 12,
                    }}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: 'flex', gap: 6, marginBottom: 4, flexWrap: 'wrap' }}>
                        <button
                          type="button"
                          className="pill-badge info"
                          onClick={() => {
                            setTrackInput(String(item.id));
                            handleLookupTrack(item.id);
                          }}
                        >
                          {item.tracking_code}
                        </button>
                        <span className={`pill-badge ${item.sentiment_id === 2 ? 'pos' : item.sentiment_id === 0 ? 'neg' : 'neu'}`}>
                          {item.topic_label}
                        </span>
                        {item.ticket ? (
                          <span className={`pill-badge ${item.ticket.priority === 'URGENT' ? 'neg' : 'neu'}`}>
                            {item.ticket.priority} • {item.ticket.status}
                          </span>
                        ) : null}
                      </div>
                      <div style={{ fontSize: 13.5 }}>{item.raw_text}</div>
                    </div>

                    <button
                      type="button"
                      className={upvotedMap[item.id] ? 'btn-primary' : 'btn-secondary'}
                      style={{ flexShrink: 0 }}
                      disabled={Boolean(upvotedMap[item.id])}
                      onClick={() => handleVoteFeedItem(item)}
                    >
                      <ThumbsUp size={14} />
                      <span>+1 ({item.upvote_count || 0})</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

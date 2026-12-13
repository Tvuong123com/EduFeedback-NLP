import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  Kanban,
  Upload,
  CheckCircle2,
  MessageSquareReply,
  ArrowRight,
  Lock,
  Plus,
  X,
  AlertCircle,
} from 'lucide-react';
import { api } from '../services/api';

const COLUMNS = [
  { code: 'NEW', title: 'Mới tiếp nhận', badge: 'info' },
  { code: 'IN_PROGRESS', title: 'Đang xử lý', badge: 'neu' },
  { code: 'RESOLVED', title: 'Đã khắc phục', badge: 'pos' },
  { code: 'CLOSED', title: 'Đã đóng phiếu', badge: 'pos' },
];

const NEXT_STATUS = {
  NEW: 'IN_PROGRESS',
  IN_PROGRESS: 'RESOLVED',
  RESOLVED: 'CLOSED',
};

export default function AdminPage({ isMockMode, onToggleMockMode, adminToken, onAdminAuth }) {
  // Login form
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('edu2026');
  const [authErr, setAuthErr] = useState('');
  const [loggingIn, setLoggingIn] = useState(false);
  const [opErr, setOpErr] = useState('');

  // Admin workspace tabs
  const [activeTab, setActiveTab] = useState('kanban');
  const [tickets, setTickets] = useState([]);
  const [reviewItems, setReviewItems] = useState([]);

  // Official Response Modal
  const [respondingTicket, setRespondingTicket] = useState(null);
  const [officialNote, setOfficialNote] = useState('');
  const [responseStatus, setResponseStatus] = useState('RESOLVED');

  // Create Ticket Modal
  const [showNewTicket, setShowNewTicket] = useState(false);
  const [newTicketForm, setNewTicketForm] = useState({
    assigned_department: 'Phòng Quản trị Thiết bị & CSVC',
    priority: 'HIGH',
    description: '',
  });

  // Batch CSV Upload
  const [batchJob, setBatchJob] = useState(null);
  const [batchDetails, setBatchDetails] = useState(null);
  const [uploading, setUploading] = useState(false);

  const loadWorkspace = async () => {
    const [tList, rQueue] = await Promise.all([
      api.getTickets(isMockMode),
      api.getReviewQueue(0.7, isMockMode),
    ]);
    setTickets(tList || []);
    setReviewItems(rQueue || []);
  };

  useEffect(() => {
    if (adminToken) {
      loadWorkspace();
    }
  }, [adminToken, isMockMode]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthErr('');
    setLoggingIn(true);
    try {
      const res = await api.adminLogin(username.trim(), password, isMockMode);
      onAdminAuth(res.access_token);
    } catch (err) {
      setAuthErr(err.message || 'Đăng nhập thất bại.');
    } finally {
      setLoggingIn(false);
    }
  };

  const handleAdvanceTicket = async (ticket) => {
    const next = NEXT_STATUS[ticket.status];
    if (!next) return;
    setOpErr('');
    try {
      await api.updateTicketStatus(ticket.id, next, `Chuyển trạng thái sang ${next}`, isMockMode);
      setTickets((prev) => prev.map((t) => (t.id === ticket.id ? { ...t, status: next } : t)));
    } catch (err) {
      setOpErr(`Không thể lưu trạng thái phiếu: ${err.message}`);
    }
  };

  const handlePublishOfficialResponse = async (e) => {
    e.preventDefault();
    if (!respondingTicket || !officialNote.trim()) return;
    setOpErr('');
    try {
      await api.respondToTicket(respondingTicket.id, officialNote.trim(), responseStatus, isMockMode);
      setTickets((prev) =>
        prev.map((t) =>
          t.id === respondingTicket.id
            ? { ...t, official_response: officialNote.trim(), status: responseStatus }
            : t
        )
      );
      setRespondingTicket(null);
      setOfficialNote('');
    } catch (err) {
      setOpErr(`Không thể lưu phản hồi chính thức: ${err.message}`);
    }
  };

  const handleCreateManualTicket = async (e) => {
    e.preventDefault();
    if (!newTicketForm.description.trim()) return;
    setOpErr('');
    try {
      const created = await api.createTicket(
        {
          ticket_type: 'FACILITY',
          priority: newTicketForm.priority,
          assigned_department: newTicketForm.assigned_department,
          description: newTicketForm.description.trim(),
          recommendation_action: 'Kiểm tra thực tế và triển khai khắc phục theo cam kết SLA.',
        },
        isMockMode
      );
      setTickets((prev) => [created, ...prev]);
      setShowNewTicket(false);
      setNewTicketForm({ assigned_department: 'Phòng Quản trị Thiết bị & CSVC', priority: 'HIGH', description: '' });
    } catch (err) {
      setOpErr(`Không thể tạo phiếu mới: ${err.message}`);
    }
  };

  const handleBatchUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setBatchDetails(null);
    try {
      const job = await api.uploadBatchFile(file, true, isMockMode);
      setBatchJob({ ...job, progress_pct: job.status === 'completed' ? 100 : 25 });
      if (isMockMode) {
        const mockRes = await api.getBatchResult(job.job_id, true);
        setBatchDetails(mockRes);
      } else if (job.job_id) {
        const poll = setInterval(async () => {
          try {
            const st = await api.getBatchStatus(job.job_id, false);
            setBatchJob(st);
            if (st.status === 'completed' || st.status === 'failed') {
              clearInterval(poll);
              if (st.status === 'completed') {
                const detailRes = await api.getBatchResult(job.job_id, false).catch(() => null);
                if (detailRes) setBatchDetails(detailRes);
              }
              loadWorkspace();
            }
          } catch {
            clearInterval(poll);
          }
        }, 1000);
      }
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDownloadSampleCsv = () => {
    const sample = [
      'text,faculty_id,course_id,lecturer_id',
      '"Giảng viên dạy dễ hiểu, ví dụ thực tế sinh động",1,1,1',
      '"Máy chiếu phòng B102 bị mờ và chập cáp HDMI",1,1,1',
      '"Chương trình học cập nhật tốt nhưng bài tập cuối kỳ hơi nặng",2,3,3',
    ].join('\n');
    const blob = new Blob(['\uFEFF' + sample], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mau_khao_sat_edufeedback.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleVerifyItem = async (item, sentimentId, topicId) => {
    await api.verifyFeedback(item.id, sentimentId, topicId, isMockMode);
    setReviewItems((prev) => prev.filter((r) => r.id !== item.id));
  };

  if (!adminToken) {
    return (
      <div className="page-scroll-area">
        <div className="page-container" style={{ maxWidth: 460, paddingTop: '6vh' }}>
          <form className="bento-card" onSubmit={handleLogin} style={{ padding: 28 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div className="bento-icon-tile">
                <Lock size={20} />
              </div>
              <div>
                <div className="page-eyebrow">Role-Based QA Governance</div>
                <h1 style={{ fontSize: 20, fontWeight: 800 }}>Đăng nhập Quản trị ĐBCL</h1>
              </div>
            </div>

            <p className="bento-desc">
              Dành cho Chuyên viên Đảm bảo Chất lượng, Giáo vụ Khoa và Tổ Quản trị Thiết bị điều phối phiếu SLA.
            </p>

            {authErr ? (
              <div className="pill-badge neg" style={{ padding: '8px 12px' }}>
                <AlertCircle size={14} /> {authErr}
              </div>
            ) : null}

            <div className="form-group">
              <label htmlFor="adm-user">Tài khoản quản trị</label>
              <input
                id="adm-user"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="adm-pass">Mật khẩu xác thực</label>
              <input
                id="adm-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>
              Tài khoản trải nghiệm mặc định: <code>admin</code> / <code>edu2026</code>
            </div>

            <button type="submit" className="btn-primary" disabled={loggingIn} style={{ width: '100%' }}>
              <ShieldCheck size={16} />
              <span>{loggingIn ? 'Đang xác thực...' : 'Mở Trung tâm Điều hành ĐBCL'}</span>
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">Closed-Loop Service Desk & Active Learning</div>
            <h1>Trung tâm Điều hành Phiếu SLA, Nhập Lô & Hậu kiểm AI</h1>
            <p className="page-subtitle">
              Điều phối xử lý sự cố 4 bước, công bố phản hồi chính thức hiển thị trên mã <code>#FB-XXXX</code> của sinh viên và hiệu chỉnh mô hình.
            </p>
          </div>

          <div className="apple-segmented-control" role="tablist">
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'kanban' ? ' active' : ''}`}
              onClick={() => setActiveTab('kanban')}
            >
              <Kanban size={15} />
              <span>Kanban SLA ({tickets.length})</span>
            </button>
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'batch' ? ' active' : ''}`}
              onClick={() => setActiveTab('batch')}
            >
              <Upload size={15} />
              <span>Nhập Lô CSV/XLSX</span>
            </button>
            <button
              type="button"
              className={`apple-segment-btn${activeTab === 'review' ? ' active' : ''}`}
              onClick={() => setActiveTab('review')}
            >
              <CheckCircle2 size={15} />
              <span>Hậu kiểm AI ({reviewItems.length})</span>
            </button>
          </div>
        </div>

        {isMockMode ? (
          <div
            style={{
              padding: '12px 16px',
              borderRadius: 16,
              background: 'var(--color-status-warning-bg)',
              border: '1px solid var(--color-status-warning-border)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 12,
              flexWrap: 'wrap',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
              <AlertCircle size={16} className="text-warning flex-shrink-0" />
              <span>
                <strong>Đang ở chế độ Dữ liệu Mẫu (ảo):</strong> Thao tác sửa phiếu, nhập lô hoặc duyệt hậu kiểm chỉ hiển thị tạm thời và sẽ tự khôi phục khi F5. Chuyển sang <strong>Backend</strong> để lưu vĩnh viễn vào CSDL SQLite.
              </span>
            </div>
            {onToggleMockMode ? (
              <button
                type="button"
                className="btn-primary"
                style={{ minHeight: 34, padding: '5px 14px', fontSize: 12.5 }}
                onClick={() => onToggleMockMode(false)}
              >
                <span>Chuyển sang Backend (Lưu CSDL thật)</span>
              </button>
            ) : null}
          </div>
        ) : null}

        {opErr ? (
          <div className="pill-badge neg" style={{ padding: '10px 14px', fontSize: 13 }}>
            <AlertCircle size={15} /> {opErr}
          </div>
        ) : null}

        {activeTab === 'kanban' ? (
          <>
            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button type="button" className="btn-primary" onClick={() => setShowNewTicket((v) => !v)}>
                <Plus size={15} />
                <span>Tạo Phiếu Xử lý Thủ công</span>
              </button>
            </div>

            {showNewTicket ? (
              <form className="bento-card" onSubmit={handleCreateManualTicket}>
                <div className="form-grid-3">
                  <div className="form-group">
                    <label htmlFor="tk-dept">Đơn vị tiếp nhận</label>
                    <select
                      id="tk-dept"
                      value={newTicketForm.assigned_department}
                      onChange={(e) => setNewTicketForm((p) => ({ ...p, assigned_department: e.target.value }))}
                    >
                      <option>Phòng Quản trị Thiết bị & CSVC</option>
                      <option>Phòng Đào tạo Đại học</option>
                      <option>Ban Chủ nhiệm Khoa</option>
                      <option>Trung tâm CNTT & Hạ tầng Mạng</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label htmlFor="tk-prio">Mức ưu tiên SLA</label>
                    <select
                      id="tk-prio"
                      value={newTicketForm.priority}
                      onChange={(e) => setNewTicketForm((p) => ({ ...p, priority: e.target.value }))}
                    >
                      <option value="URGENT">URGENT (SLA 8h)</option>
                      <option value="HIGH">HIGH (SLA 24h)</option>
                      <option value="MEDIUM">MEDIUM (SLA 72h)</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label htmlFor="tk-desc">Nội dung yêu cầu khắc phục</label>
                    <input
                      id="tk-desc"
                      type="text"
                      required
                      value={newTicketForm.description}
                      onChange={(e) => setNewTicketForm((p) => ({ ...p, description: e.target.value }))}
                      placeholder="VD: Kiểm tra âm thanh hội trường A..."
                    />
                  </div>
                </div>
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
                  <button type="button" className="btn-secondary" onClick={() => setShowNewTicket(false)}>
                    Hủy
                  </button>
                  <button type="submit" className="btn-primary">
                    Lưu Phiếu SLA
                  </button>
                </div>
              </form>
            ) : null}

            <div className="kanban-grid">
              {COLUMNS.map((col) => {
                const colTickets = tickets.filter((t) => t.status === col.code);
                return (
                  <div key={col.code} className="kanban-col">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '2px 4px' }}>
                      <strong style={{ fontSize: 13.5 }}>{col.title}</strong>
                      <span className={`pill-badge ${col.badge}`}>{colTickets.length}</span>
                    </div>

                    {colTickets.map((tk) => (
                      <div key={tk.id} className="kanban-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, flexWrap: 'wrap' }}>
                          <strong style={{ fontSize: 12.5, fontFamily: 'var(--font-mono)' }}>
                            #TICK-{String(tk.id).padStart(4, '0')}
                          </strong>
                          <span className={`pill-badge ${tk.priority === 'URGENT' || tk.priority === 'HIGH' ? 'neg' : 'info'}`}>
                            {tk.priority}
                          </span>
                        </div>

                        <div style={{ fontSize: 13, fontWeight: 550 }}>{tk.description}</div>
                        <div style={{ fontSize: 11.5, color: 'var(--color-text-muted)' }}>
                          Đơn vị: {tk.assigned_department}
                        </div>

                        {tk.official_response ? (
                          <div style={{ fontSize: 12, color: 'var(--color-status-success)', background: 'var(--color-status-success-bg)', padding: '6px 8px', borderRadius: 8 }}>
                            Phản hồi SV: {tk.official_response}
                          </div>
                        ) : null}

                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 4 }}>
                          <button
                            type="button"
                            className="btn-secondary"
                            style={{ minHeight: 32, padding: '4px 10px', fontSize: 11.5 }}
                            onClick={() => {
                              setRespondingTicket(tk);
                              setOfficialNote(tk.official_response || '');
                              setResponseStatus(tk.status === 'NEW' ? 'IN_PROGRESS' : 'RESOLVED');
                            }}
                          >
                            <MessageSquareReply size={13} />
                            <span>Phản hồi SV</span>
                          </button>

                          {NEXT_STATUS[tk.status] ? (
                            <button
                              type="button"
                              className="btn-primary"
                              style={{ minHeight: 32, padding: '4px 10px', fontSize: 11.5 }}
                              onClick={() => handleAdvanceTicket(tk)}
                            >
                              <span>Chuyển bước</span>
                              <ArrowRight size={12} />
                            </button>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>
                );
              })}
            </div>
          </>
        ) : activeTab === 'batch' ? (
          <div className="bento-card">
            <div className="bento-card-header">
              <div>
                <h2 className="bento-title">Phân loại Tự động Tệp Khảo sát Hàng loạt (.CSV / .XLSX)</h2>
                <p className="bento-desc">
                  Tải lên dữ liệu khảo sát cuối học kỳ để Pipeline TF-IDF + LinearSVC phân loại hàng nghìn dòng và tự mở phiếu khẩn.
                </p>
              </div>
              <button type="button" className="btn-secondary" onClick={handleDownloadSampleCsv}>
                <span>Tải Tệp CSV Mẫu</span>
              </button>
            </div>

            <label
              htmlFor="batch-file-input"
              style={{
                padding: 36,
                borderRadius: 18,
                border: '2px dashed var(--color-border-hover)',
                background: 'var(--glass-pill)',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: 10,
                cursor: 'pointer',
                textAlign: 'center',
              }}
            >
              <Upload size={28} className="text-brand" />
              <strong>{uploading ? 'Đang tải tệp lên FastAPI...' : 'Nhấn để chọn tệp khảo sát .CSV hoặc .XLSX'}</strong>
              <span className="bento-desc">Yêu cầu cột văn bản: text, feedback, comment hoặc noi_dung</span>
              <input
                id="batch-file-input"
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={handleBatchUpload}
                style={{ display: 'none' }}
              />
            </label>

            {batchJob ? (
              <div style={{ padding: 16, borderRadius: 14, background: 'var(--color-status-success-bg)', border: '1px solid var(--color-status-success-border)', display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <strong>
                      Tiến trình Lô #{batchJob.job_id} — Trạng thái: {batchJob.status.toUpperCase()}
                    </strong>
                    <span>{Math.round(batchJob.progress_pct ?? 100)}%</span>
                  </div>
                  <div className="meter-bar-track">
                    <div className="meter-bar-fill" style={{ width: `${batchJob.progress_pct ?? 100}%` }} />
                  </div>
                </div>

                {batchJob.status === 'completed' ? (
                  <>
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', fontSize: 12.5 }}>
                      <span className="pill-badge info">
                        Đã lưu CSDL: {batchDetails?.total_items ?? batchJob.processed_items ?? batchJob.total_items ?? 0} phản hồi
                      </span>
                      <span className="pill-badge pos">
                        Tích cực: {(batchDetails?.sentiment_summary || batchJob.sentiment_summary)?.['Tích cực'] ?? 0}
                      </span>
                      <span className="pill-badge neu">
                        Trung lập: {(batchDetails?.sentiment_summary || batchJob.sentiment_summary)?.['Trung lập'] ?? 0}
                      </span>
                      <span className="pill-badge neg">
                        Tiêu cực: {(batchDetails?.sentiment_summary || batchJob.sentiment_summary)?.['Tiêu cực'] ?? 0} • Khẩn SLA: {batchDetails?.urgent_count ?? batchJob.urgent_count ?? 0}
                      </span>
                    </div>

                    {batchDetails?.results?.length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                        <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--color-text-secondary)' }}>
                          Xem nhanh kết quả phân loại vừa nạp (tối đa 5 dòng đầu):
                        </div>
                        {batchDetails.results.slice(0, 5).map((r, idx) => (
                          <div
                            key={idx}
                            style={{
                              padding: '8px 12px',
                              borderRadius: 10,
                              background: 'var(--glass-pill)',
                              border: '1px solid var(--color-border-subtle)',
                              display: 'flex',
                              justifyContent: 'space-between',
                              gap: 10,
                              flexWrap: 'wrap',
                              fontSize: 12.5,
                            }}
                          >
                            <span style={{ flex: 1, minWidth: 200 }}>{r.original_text}</span>
                            <span style={{ display: 'flex', gap: 6 }}>
                              <span className="pill-badge info">{r.topic_label}</span>
                              <span className={`pill-badge ${r.sentiment_label === 'Tích cực' ? 'pos' : r.sentiment_label === 'Tiêu cực' ? 'neg' : 'neu'}`}>
                                {r.sentiment_label}
                              </span>
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : null}

                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                      <button type="button" className="btn-primary" onClick={() => setActiveTab('kanban')}>
                        <Kanban size={14} />
                        <span>Xem Phiếu Sự cố Mới trên Kanban SLA</span>
                      </button>
                      <button type="button" className="btn-secondary" onClick={() => api.downloadReport('xlsx')}>
                        <span>Tải Báo cáo Tổng hợp (.XLSX)</span>
                      </button>
                    </div>
                  </>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : (
          <div className="bento-card">
            <div className="bento-card-header">
              <div>
                <h2 className="bento-title">Hàng đợi Hậu kiểm Nhãn NLP Độ tự tin Thấp (Active Learning)</h2>
                <p className="bento-desc">
                  Chuyên viên xác nhận hoặc hiệu chỉnh nhãn để làm giàu tập dữ liệu huấn luyện định kỳ.
                </p>
              </div>
            </div>

            {reviewItems.length === 0 ? (
              <div style={{ padding: 28, textAlign: 'center' }} className="bento-desc">
                Tuyệt vời! Hiện không còn phản hồi nào dưới ngưỡng độ tự tin cần hậu kiểm thủ công.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {reviewItems.map((item) => (
                  <div
                    key={item.id}
                    style={{
                      padding: 14,
                      borderRadius: 14,
                      background: 'var(--glass-pill)',
                      border: '1px solid var(--color-border-subtle)',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 12,
                      flexWrap: 'wrap',
                    }}
                  >
                    <div style={{ flex: 1, minWidth: 240 }}>
                      <div style={{ display: 'flex', gap: 8, marginBottom: 4 }}>
                        <span className="pill-badge neu">
                          Dự đoán AI: {item.sentiment_label} ({Math.round((item.sentiment_confidence || 0.55) * 100)}%)
                        </span>
                        <span className="pill-badge info">{item.topic_label}</span>
                      </div>
                      <div style={{ fontSize: 13.5 }}>{item.raw_text}</div>
                    </div>

                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                        onClick={() => handleVerifyItem(item, 2, item.topic_id ?? 0)}
                      >
                        Duyệt: Tích cực
                      </button>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                        onClick={() => handleVerifyItem(item, 1, item.topic_id ?? 1)}
                      >
                        Duyệt: Trung lập
                      </button>
                      <button
                        type="button"
                        className="btn-primary"
                        style={{ minHeight: 34, padding: '4px 12px', fontSize: 12 }}
                        onClick={() => handleVerifyItem(item, 0, item.topic_id ?? 2)}
                      >
                        Duyệt: Tiêu cực
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Modal Publish Official Response */}
      {respondingTicket ? (
        <div className="modal-backdrop" onClick={() => setRespondingTicket(null)} role="dialog" aria-modal="true">
          <form className="modal-card" onClick={(e) => e.stopPropagation()} onSubmit={handlePublishOfficialResponse}>
            <div className="modal-header">
              <div>
                <div className="page-eyebrow">Official Student Loop Resolution</div>
                <h2 style={{ fontSize: 17.5, fontWeight: 750 }}>
                  Công bố Phản hồi Chính thức — #TICK-{String(respondingTicket.id).padStart(4, '0')}
                </h2>
              </div>
              <button type="button" className="action-icon-btn" onClick={() => setRespondingTicket(null)}>
                <X size={16} />
              </button>
            </div>

            <div className="modal-body">
              <div style={{ fontSize: 13, color: 'var(--color-text-secondary)' }}>
                Sự cố gốc: <strong>{respondingTicket.description}</strong>
              </div>
              <div className="form-group">
                <label htmlFor="resp-status">Cập nhật trạng thái phiếu</label>
                <select
                  id="resp-status"
                  value={responseStatus}
                  onChange={(e) => setResponseStatus(e.target.value)}
                >
                  <option value="IN_PROGRESS">IN_PROGRESS — Đang triển khai khắc phục</option>
                  <option value="RESOLVED">RESOLVED — Đã khắc phục xong</option>
                  <option value="CLOSED">CLOSED — Đóng phiếu hoàn tất</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="resp-note">Nội dung phản hồi hiển thị công khai trên mã #FB của sinh viên</label>
                <textarea
                  id="resp-note"
                  rows={4}
                  required
                  value={officialNote}
                  onChange={(e) => setOfficialNote(e.target.value)}
                  placeholder="VD: Tổ Quản trị Thiết bị đã thay mới cáp HDMI và cân chỉnh độ sáng máy chiếu phòng B102..."
                />
              </div>
            </div>

            <div className="modal-footer">
              <button type="button" className="btn-secondary" onClick={() => setRespondingTicket(null)}>
                Hủy
              </button>
              <button type="submit" className="btn-primary">
                Công bố Phản hồi
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </div>
  );
}

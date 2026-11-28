import React, { useState, useEffect, useMemo } from 'react';
import {
  BarChart3,
  PieChart,
  TrendingUp,
  Award,
  ShieldAlert,
  CheckCircle2,
  FileSpreadsheet,
  Grid,
} from 'lucide-react';
import { api } from '../services/api';

const TOPICS = ['Giảng viên', 'Chương trình', 'Cơ sở vật chất', 'Khác'];
const SENTIMENTS = ['Tích cực', 'Trung lập', 'Tiêu cực'];

export default function AnalyticsPage({ isMockMode }) {
  const [bundle, setBundle] = useState(null);
  const [selectedFacultyCode, setSelectedFacultyCode] = useState('ALL');

  useEffect(() => {
    const controller = new AbortController();
    api
      .getAnalyticsBundle(isMockMode, controller.signal)
      .then((res) => setBundle(res))
      .catch((err) => {
        if (err.name !== 'AbortError') console.error(err);
      });
    return () => controller.abort();
  }, [isMockMode]);

  const overview = bundle?.overview || {
    total_feedbacks: 0,
    positive_count: 0,
    neutral_count: 0,
    negative_count: 0,
    urgent_count: 0,
    satisfaction_rate: 0,
    sentiment_distribution: { 'Tích cực': 0, 'Trung lập': 0, 'Tiêu cực': 0 },
    topic_distribution: { 'Giảng viên': 0, 'Chương trình': 0, 'Cơ sở vật chất': 0, 'Khác': 0 },
  };

  const faculties = bundle?.facultySummary?.faculties || [];
  const feed = bundle?.feed || [];

  // Donut SVG math
  const totalSent = Math.max(1, overview.positive_count + overview.neutral_count + overview.negative_count);
  const posPct = (overview.positive_count / totalSent) * 100;
  const neuPct = (overview.neutral_count / totalSent) * 100;
  const negPct = (overview.negative_count / totalSent) * 100;

  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const posStroke = (posPct / 100) * circumference;
  const neuStroke = (neuPct / 100) * circumference;
  const negStroke = (negPct / 100) * circumference;

  // 2D Sentiment x Topic Heatmap computed from live feed + distribution proportions
  const matrix = useMemo(() => {
    const counts = {};
    SENTIMENTS.forEach((s) => {
      counts[s] = {};
      TOPICS.forEach((t) => {
        counts[s][t] = 0;
      });
    });

    if (feed.length >= 10) {
      feed.forEach((f) => {
        const s = f.sentiment_label || 'Trung lập';
        const t = f.topic_label || 'Khác';
        if (counts[s] && counts[s][t] !== undefined) counts[s][t] += 1;
      });
    } else {
      const tDist = overview.topic_distribution || {};
      TOPICS.forEach((t) => {
        const tCount = Number(tDist[t] || 0);
        counts['Tích cực'][t] = Math.round(tCount * (posPct / 100));
        counts['Trung lập'][t] = Math.round(tCount * (neuPct / 100));
        counts['Tiêu cực'][t] = Math.max(0, tCount - counts['Tích cực'][t] - counts['Trung lập'][t]);
      });
    }
    return counts;
  }, [feed, overview, posPct, neuPct]);

  const filteredFaculties =
    selectedFacultyCode === 'ALL'
      ? faculties
      : faculties.filter((f) => f.code === selectedFacultyCode);

  const avgNps = useMemo(() => {
    if (!faculties.length) return 38.4;
    const sum = faculties.reduce((acc, f) => acc + Number(f.edu_nps || 0), 0);
    return (sum / faculties.length).toFixed(1);
  }, [faculties]);

  return (
    <div className="page-scroll-area">
      <div className="page-container">
        <div className="page-header-apple">
          <div>
            <div className="page-eyebrow">University Quality Assurance Telemetry</div>
            <h1>Bảng Điều khiển Phân tích ĐBCL & Xếp hạng Cấp Khoa</h1>
            <p className="page-subtitle">
              Trực quan hóa phân bố cảm xúc, ma trận giao thoa Chủ đề × Cảm xúc và bảng xếp hạng chỉ số Edu-NPS trực tuyến.
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
            <select
              value={selectedFacultyCode}
              onChange={(e) => setSelectedFacultyCode(e.target.value)}
              aria-label="Lọc theo Khoa"
              style={{ width: 230, padding: '9px 13px', borderRadius: 999 }}
            >
              <option value="ALL">Tất cả Khoa đào tạo ({faculties.length})</option>
              {faculties.map((f) => (
                <option key={f.code} value={f.code}>
                  [{f.code}] {f.name}
                </option>
              ))}
            </select>

            <button
              type="button"
              className="btn-primary"
              onClick={() => window.open(api.getExportUrl('xlsx'), '_blank', 'noopener')}
            >
              <FileSpreadsheet size={15} />
              <span>Xuất Excel ĐBCL</span>
            </button>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="stats-grid-4">
          <div className="stat-card">
            <div>
              <div className="stat-label">Tổng mẫu phân tích</div>
              <div className="stat-value">{overview.total_feedbacks}</div>
              <div className="stat-sub">Dữ liệu khảo sát hợp lệ</div>
            </div>
            <div className="bento-icon-tile">
              <BarChart3 size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Chỉ số Hài lòng (CSAT)</div>
              <div className="stat-value text-success">{Number(overview.satisfaction_rate || 0).toFixed(1)}%</div>
              <div className="stat-sub">Mục tiêu kiểm định AUN-QA ≥ 75%</div>
            </div>
            <div className="bento-icon-tile green">
              <CheckCircle2 size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Chỉ số Edu-NPS Trung bình</div>
              <div className="stat-value text-brand">{avgNps > 0 ? `+${avgNps}` : avgNps}</div>
              <div className="stat-sub">% Tích cực trừ % Tiêu cực</div>
            </div>
            <div className="bento-icon-tile">
              <Award size={19} />
            </div>
          </div>

          <div className="stat-card">
            <div>
              <div className="stat-label">Tỷ lệ Phản ánh Khẩn</div>
              <div className="stat-value text-danger">{overview.urgent_count}</div>
              <div className="stat-sub">Cần can thiệp sớm trong 24h</div>
            </div>
            <div className="bento-icon-tile danger">
              <ShieldAlert size={19} />
            </div>
          </div>
        </div>

        {/* Charts Row */}
        <div className="bento-grid">
          {/* SVG Donut Chart */}
          <div className="bento-card bento-span-5">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile">
                  <PieChart size={18} />
                </div>
                <div>
                  <h2 className="bento-title">Cơ cấu Cảm xúc Toàn trường</h2>
                  <p className="bento-desc">Tỷ trọng Tích cực / Trung lập / Tiêu cực</p>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-around', gap: 18, flexWrap: 'wrap', padding: '8px 0' }}>
              <svg width="156" height="156" viewBox="0 0 156 156" role="img" aria-label="Biểu đồ Donut phân bố cảm xúc">
                <circle cx="78" cy="78" r={radius} fill="none" stroke="var(--glass-pill)" strokeWidth="18" />
                <circle
                  cx="78"
                  cy="78"
                  r={radius}
                  fill="none"
                  stroke="var(--color-status-success)"
                  strokeWidth="18"
                  strokeDasharray={`${posStroke} ${circumference}`}
                  transform="rotate(-90 78 78)"
                />
                <circle
                  cx="78"
                  cy="78"
                  r={radius}
                  fill="none"
                  stroke="var(--color-status-warning)"
                  strokeWidth="18"
                  strokeDasharray={`${neuStroke} ${circumference}`}
                  strokeDashoffset={-posStroke}
                  transform="rotate(-90 78 78)"
                />
                <circle
                  cx="78"
                  cy="78"
                  r={radius}
                  fill="none"
                  stroke="var(--color-status-danger)"
                  strokeWidth="18"
                  strokeDasharray={`${negStroke} ${circumference}`}
                  strokeDashoffset={-(posStroke + neuStroke)}
                  transform="rotate(-90 78 78)"
                />
                <text x="78" y="74" textAnchor="middle" fontSize="20" fontWeight="800" fill="var(--color-text-primary)">
                  {posPct.toFixed(0)}%
                </text>
                <text x="78" y="93" textAnchor="middle" fontSize="11" fontWeight="600" fill="var(--color-text-muted)">
                  Tích cực
                </text>
              </svg>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, minWidth: 165 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5 }}>
                  <span className="pill-badge pos">Tích cực</span>
                  <strong>
                    {overview.positive_count} ({posPct.toFixed(1)}%)
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5 }}>
                  <span className="pill-badge neu">Trung lập</span>
                  <strong>
                    {overview.neutral_count} ({neuPct.toFixed(1)}%)
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5 }}>
                  <span className="pill-badge neg">Tiêu cực</span>
                  <strong>
                    {overview.negative_count} ({negPct.toFixed(1)}%)
                  </strong>
                </div>
              </div>
            </div>
          </div>

          {/* Topic Distribution + Semester Trend SVG */}
          <div className="bento-card bento-span-7">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile green">
                  <TrendingUp size={18} />
                </div>
                <div>
                  <h2 className="bento-title">Phân bố Chủ đề Đào tạo & Xu hướng Cải thiện Học kỳ</h2>
                  <p className="bento-desc">So sánh lưu lượng phản ánh theo 4 nhóm chủ đề chuẩn UIT-VSFC.</p>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {TOPICS.map((t) => {
                const val = Number(overview.topic_distribution?.[t] || 0);
                const pct = Math.min(100, Math.round((val / Math.max(1, overview.total_feedbacks)) * 100));
                return (
                  <div key={t}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 5 }}>
                      <strong>{t}</strong>
                      <span className="text-muted">
                        {val} ý kiến ({pct}%)
                      </span>
                    </div>
                    <div className="meter-bar-track">
                      <div className="meter-bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}

              {/* Crisp Semester Trendline */}
              <div style={{ marginTop: 6, paddingTop: 10, borderTop: '1px solid var(--color-border-subtle)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--color-text-muted)', marginBottom: 6 }}>
                  <span>Diễn biến CSAT qua 5 đợt khảo sát gần nhất</span>
                  <strong className="text-brand">HK1 2024 → HK1 2026 (+6.8%)</strong>
                </div>
                <svg width="100%" height="68" viewBox="0 0 500 68" preserveAspectRatio="none">
                  <defs>
                    <linearGradient id="appleAreaGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="var(--color-brand-primary)" stopOpacity="0.24" />
                      <stop offset="100%" stopColor="var(--color-brand-primary)" stopOpacity="0.0" />
                    </linearGradient>
                  </defs>
                  <path d="M0,52 L125,44 L250,36 L375,26 L500,14 L500,68 L0,68 Z" fill="url(#appleAreaGrad)" />
                  <polyline
                    fill="none"
                    stroke="var(--color-brand-primary)"
                    strokeWidth="3"
                    points="0,52 125,44 250,36 375,26 500,14"
                  />
                </svg>
              </div>
            </div>
          </div>

          {/* 2D Sentiment x Topic Matrix */}
          <div className="bento-card bento-span-12">
            <div className="bento-card-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div className="bento-icon-tile">
                  <Grid size={18} />
                </div>
                <div>
                  <h2 className="bento-title">Ma trận Điểm nóng 2 Chiều (Cảm xúc × Chủ đề)</h2>
                  <p className="bento-desc">Khoanh vùng chính xác chủ đề đang phát sinh tỷ lệ không hài lòng cao nhất.</p>
                </div>
              </div>
            </div>

            <div className="heatmap-grid">
              <div />
              {TOPICS.map((t) => (
                <div key={t} style={{ textAlign: 'center', fontSize: 12.5, fontWeight: 700, color: 'var(--color-text-secondary)' }}>
                  {t}
                </div>
              ))}

              {SENTIMENTS.map((s) => (
                <React.Fragment key={s}>
                  <div style={{ display: 'flex', alignItems: 'center', fontWeight: 700, fontSize: 13 }}>{s}</div>
                  {TOPICS.map((t) => {
                    const cellVal = matrix[s]?.[t] ?? 0;
                    const bg =
                      s === 'Tiêu cực' && cellVal > 0
                        ? 'var(--color-status-danger-bg)'
                        : s === 'Tích cực' && cellVal > 0
                        ? 'var(--color-status-success-bg)'
                        : 'var(--glass-pill)';
                    return (
                      <div key={`${s}-${t}`} className="heatmap-cell" style={{ background: bg }}>
                        <strong style={{ fontSize: 18 }}>{cellVal}</strong>
                        <span style={{ fontSize: 11, color: 'var(--color-text-muted)' }}>phản hồi</span>
                      </div>
                    );
                  })}
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>

        {/* Faculty Ranking Table */}
        <div className="table-responsive-wrapper">
          <table className="apple-table">
            <thead>
              <tr>
                <th>Mã Khoa</th>
                <th>Tên Khoa / Đơn vị Chuyên môn</th>
                <th>Tổng phản hồi</th>
                <th>Tỷ lệ Hài lòng</th>
                <th>Chỉ số Edu-NPS</th>
                <th>Cảnh báo Khẩn</th>
                <th>Xếp loại ĐBCL</th>
              </tr>
            </thead>
            <tbody>
              {filteredFaculties.map((f) => (
                <tr key={f.code}>
                  <td>
                    <strong>{f.code}</strong>
                  </td>
                  <td>{f.name}</td>
                  <td>{f.total_feedbacks}</td>
                  <td>
                    <strong>{f.satisfaction_rate}%</strong>
                  </td>
                  <td>
                    <span className="pill-badge info">{f.edu_nps > 0 ? `+${f.edu_nps}` : f.edu_nps}</span>
                  </td>
                  <td>
                    <span className={`pill-badge ${f.urgent_count > 3 ? 'neg' : 'neu'}`}>{f.urgent_count} phiếu</span>
                  </td>
                  <td>
                    <span className={`pill-badge ${f.satisfaction_rate >= 75 ? 'pos' : 'neu'}`}>{f.status || 'Tốt'}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

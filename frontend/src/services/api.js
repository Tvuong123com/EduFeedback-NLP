import {
  MOCK_FACULTIES,
  MOCK_COURSES,
  MOCK_LECTURERS,
  MOCK_CAMPAIGNS,
  MOCK_FEED_ITEMS,
  MOCK_OVERVIEW,
  mockExplainFeedback,
} from './mockData';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export class ApiError extends Error {
  constructor(message, status, payload = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

async function requestJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      Accept: 'application/json',
      ...(options.body && !(options.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    let payload = null;
    try {
      payload = await res.json();
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(payload?.detail || payload?.message || `HTTP ${res.status}`, res.status, payload);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  getExportUrl(fmt) {
    return `${API_BASE}/api/export/${fmt}`;
  },

  async downloadReport(fmt) {
    const cleanFmt = String(fmt || 'csv').toLowerCase();
    const res = await fetch(`${API_BASE}/api/export/${cleanFmt}`, {
      method: 'GET',
      headers: { Accept: '*/*' },
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const errJson = await res.json();
        detail = errJson?.detail || detail;
      } catch {
        // ignore non-json body
      }
      throw new ApiError(`Xuất báo cáo .${cleanFmt.toUpperCase()} thất bại (${detail}). Hãy đảm bảo Backend đang chạy ở cổng 8000.`, res.status);
    }
    const contentType = (res.headers.get('content-type') || '').toLowerCase();
    if (contentType.includes('text/html')) {
      throw new ApiError('Máy chủ trả về trang HTML thay vì tệp báo cáo. Vui lòng bật Backend FastAPI (cổng 8000).', 502);
    }
    const disp = res.headers.get('content-disposition') || '';
    const match = disp.match(/filename="?([^";]+)"?/i);
    const fallbackName = `EduFeedback_Report_${Date.now()}.${cleanFmt}`;
    const filename = match?.[1] || fallbackName;

    const blob = await res.blob();
    const blobUrl = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 3000);
    return { filename, size: blob.size };
  },

  async checkHealth() {
    try {
      const data = await requestJson('/health');
      const ok = data?.status === 'healthy' || data?.status === 'ok';
      return { status: ok ? 'ok' : 'degraded', ...data };
    } catch (err) {
      return { status: 'offline', error: err.message };
    }
  },

  async checkReady() {
    try {
      const data = await requestJson('/ready');
      return { ok: Boolean(data?.ok), ...data };
    } catch (err) {
      return { ok: false, reason: err.message, index_version: 'offline' };
    }
  },

  async getAcademicCatalog(isMock = false, signal = null) {
    if (isMock) {
      return { faculties: MOCK_FACULTIES, courses: MOCK_COURSES, lecturers: MOCK_LECTURERS };
    }
    try {
      const [faculties, courses, lecturers] = await Promise.all([
        requestJson('/api/faculties', { signal }),
        requestJson('/api/courses', { signal }),
        requestJson('/api/lecturers', { signal }),
      ]);
      return { faculties, courses, lecturers };
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return { faculties: MOCK_FACULTIES, courses: MOCK_COURSES, lecturers: MOCK_LECTURERS, _fallback: true };
    }
  },

  async submitFeedback({ text, faculty_id, course_id, lecturer_id, campaign_code, auto_ticket = true, isMock = false, signal = null }) {
    if (isMock) {
      return mockExplainFeedback(text);
    }
    try {
      return await requestJson('/api/feedbacks/submit', {
        method: 'POST',
        body: JSON.stringify({
          text,
          faculty_id: faculty_id || null,
          course_id: course_id || null,
          lecturer_id: lecturer_id || null,
          campaign_code: campaign_code || null,
          auto_ticket,
        }),
        signal,
      });
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return { ...mockExplainFeedback(text), _fallback: true };
    }
  },

  async explainOnly(text, isMock = false, signal = null) {
    if (isMock) {
      return mockExplainFeedback(text);
    }
    try {
      const explained = await requestJson('/predict/explain', {
        method: 'POST',
        body: JSON.stringify({ text }),
        signal,
      });
      const multi = await requestJson('/predict/multi-aspect', {
        method: 'POST',
        body: JSON.stringify({ text }),
        signal,
      });
      return {
        feedback_id: null,
        tracking_code: 'PREVIEW',
        explained,
        is_multi_aspect: multi.is_multi_aspect,
        aspects: (multi.aspects || []).map((a) => ({
          clause_text: a.clause_text,
          topic_id: a.aspect_topic_id,
          topic_label: a.aspect_topic_label,
          sentiment_id: a.sentiment_id,
          sentiment_label: a.sentiment_label,
          confidence: a.confidence,
          is_urgent: a.is_urgent,
          recommended_action: a.recommended_action,
        })),
        recommendation: null,
        ticket: null,
      };
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return { ...mockExplainFeedback(text), _fallback: true };
    }
  },

  async trackFeedback(feedbackId, isMock = false, signal = null) {
    if (isMock) {
      const found = MOCK_FEED_ITEMS.find((x) => x.id === Number(feedbackId)) || MOCK_FEED_ITEMS[0];
      return {
        feedback_id: found.id,
        tracking_code: found.tracking_code,
        raw_text: found.raw_text,
        sentiment_label: found.sentiment_label,
        topic_label: found.topic_label,
        upvote_count: found.upvote_count,
        campaign_code: found.campaign_code,
        ticket: found.ticket
          ? {
              ticket_id: found.ticket.id,
              ticket_code: found.ticket.ticket_code,
              status: found.ticket.status,
              priority: found.ticket.priority,
              assigned_department: found.ticket.assigned_department,
              recommendation_action: found.ticket.recommendation_action,
              official_response: found.ticket.official_response,
              student_csat: found.ticket.student_csat,
              sla: { sla_status: found.ticket.sla_status, elapsed_hours: 3.2, sla_target_hours: 24 },
              logs: [
                { id: 1, previous_status: 'NONE', new_status: 'NEW', note: 'Hệ thống tự động khởi tạo phiếu SLA.' },
                { id: 2, previous_status: 'NEW', new_status: found.ticket.status, note: found.ticket.official_response || 'Đơn vị đang xử lý.' },
              ],
            }
          : null,
      };
    }
    return requestJson(`/api/feedbacks/track/${Number(feedbackId)}`, { signal });
  },

  async getPublicFeed(isMock = false, signal = null) {
    if (isMock) return MOCK_FEED_ITEMS;
    try {
      const res = await requestJson('/api/feedbacks/public-feed?limit=25', { signal });
      return res?.items || [];
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return MOCK_FEED_ITEMS;
    }
  },

  async upvoteFeedback(feedbackId, isMock = false) {
    if (isMock) {
      return { feedback_id: feedbackId, upvote_count: 5, escalated_to_urgent: true };
    }
    return requestJson(`/api/feedbacks/${feedbackId}/upvote`, { method: 'POST' });
  },

  async submitTicketCsat(ticketId, rating, comment = '', isMock = false) {
    if (isMock) return { id: ticketId, student_csat: rating };
    return requestJson(`/api/tickets/${ticketId}/csat`, {
      method: 'POST',
      body: JSON.stringify({ rating, comment }),
    });
  },

  async getAnalyticsBundle(isMock = false, signal = null) {
    if (isMock) {
      return {
        overview: MOCK_OVERVIEW,
        facultySummary: { faculties: MOCK_FACULTIES, courses: [] },
        slaSummary: { sla_compliance_rate: 94.2, open_tickets: 4, breached_count: 0, at_risk_count: 1, on_track_count: 3 },
        feed: MOCK_FEED_ITEMS,
      };
    }
    try {
      const [overview, facultySummary, slaSummary, feedRes] = await Promise.all([
        requestJson('/api/analytics/overview', { signal }),
        requestJson('/api/analytics/faculty-summary', { signal }),
        requestJson('/api/tickets/sla-summary', { signal }),
        requestJson('/api/feedbacks/public-feed?limit=40', { signal }),
      ]);
      return { overview, facultySummary, slaSummary, feed: feedRes?.items || [] };
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return {
        overview: MOCK_OVERVIEW,
        facultySummary: { faculties: MOCK_FACULTIES, courses: [] },
        slaSummary: { sla_compliance_rate: 94.2, open_tickets: 4, breached_count: 0, at_risk_count: 1, on_track_count: 3 },
        feed: MOCK_FEED_ITEMS,
        _fallback: true,
      };
    }
  },

  async getLecturerProfile(lecturerId, isMock = false, signal = null) {
    if (isMock) {
      const lec = MOCK_LECTURERS.find((l) => l.id === Number(lecturerId)) || MOCK_LECTURERS[0];
      return {
        ...lec,
        pedagogy_recommendations: [
          'Điểm sáng sư phạm: Duy trì phong cách giảng dạy nhiệt tình, truyền cảm hứng và chia sẻ ví dụ thực tế doanh nghiệp.',
          'Công bố ma trận tiêu chí chấm điểm (Rubric) sớm trên LMS và chia đồ án cuối kỳ thành 3 mốc đánh giá.',
        ],
      };
    }
    try {
      return await requestJson(`/api/lecturers/${Number(lecturerId)}`, { signal });
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      const lec = MOCK_LECTURERS[0];
      return { ...lec, pedagogy_recommendations: ['Duy trì phương pháp truyền đạt tích cực trên lớp.'] };
    }
  },

  async getCampaigns(isMock = false, signal = null) {
    if (isMock) return MOCK_CAMPAIGNS;
    try {
      const res = await requestJson('/api/campaigns', { signal });
      return res?.items || [];
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return MOCK_CAMPAIGNS;
    }
  },

  async createCampaign(payload, isMock = false) {
    if (isMock) {
      return {
        id: Date.now(),
        ...payload,
        collected_count: 0,
        completion_pct: 0,
        is_active: true,
      };
    }
    return requestJson('/api/campaigns', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async adminLogin(username, password, isMock = false) {
    if (isMock) {
      if (username === 'admin' && ['edu2026', 'vku2026', 'admin123'].includes(password)) {
        return { access_token: 'mock-admin-token-v4', role: 'administrator' };
      }
      throw new ApiError('Sai tài khoản hoặc mật khẩu quản trị (Gợi ý: admin / edu2026)', 401);
    }
    return requestJson('/api/admin/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  async getTickets(isMock = false, signal = null) {
    if (isMock) {
      return MOCK_FEED_ITEMS.filter((x) => x.ticket).map((x) => ({
        id: x.ticket.id,
        ticket_type: 'FACILITY',
        priority: x.ticket.priority,
        status: x.ticket.status,
        assigned_department: x.ticket.assigned_department,
        description: x.raw_text,
        recommendation_action: x.ticket.recommendation_action,
        official_response: x.ticket.official_response,
        created_at: new Date().toISOString(),
      }));
    }
    try {
      return await requestJson('/api/tickets?limit=150', { signal });
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return [];
    }
  },

  async updateTicketStatus(ticketId, status, note = '', isMock = false) {
    if (isMock) return { id: ticketId, status };
    return requestJson(`/api/tickets/${ticketId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status, note }),
    });
  },

  async respondToTicket(ticketId, official_response, new_status = null, isMock = false) {
    if (isMock) return { id: ticketId, official_response, status: new_status || 'RESOLVED' };
    return requestJson(`/api/tickets/${ticketId}/respond`, {
      method: 'POST',
      body: JSON.stringify({ official_response, new_status }),
    });
  },

  async createTicket(payload, isMock = false) {
    if (isMock) return { id: Math.floor(Math.random() * 900 + 100), status: 'NEW', ...payload };
    return requestJson('/api/tickets', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async getReviewQueue(threshold = 0.68, isMock = false, signal = null) {
    if (isMock) {
      return [
        {
          id: 99,
          raw_text: 'Môn học có khối lượng kiến thức tương đối nhiều nhưng cũng tạm ổn.',
          sentiment_id: 1,
          sentiment_label: 'Trung lập',
          sentiment_confidence: 0.54,
          topic_id: 1,
          topic_label: 'Chương trình',
          topic_confidence: 0.61,
        },
      ];
    }
    try {
      const res = await requestJson(`/api/feedbacks/review-queue?threshold=${threshold}`, { signal });
      return res?.items || [];
    } catch (err) {
      if (err.name === 'AbortError') throw err;
      return [];
    }
  },

  async verifyFeedback(feedbackId, sentiment_id, topic_id, isMock = false) {
    if (isMock) return { id: feedbackId, verified: true };
    return requestJson(`/api/feedbacks/${feedbackId}/verify`, {
      method: 'PATCH',
      body: JSON.stringify({ sentiment_id, topic_id }),
    });
  },

  async uploadBatchFile(file, saveToDb = true, isMock = false) {
    if (isMock) {
      return { job_id: `mock_${Date.now()}`, status: 'completed', total_items: 20 };
    }
    const form = new FormData();
    form.append('file', file);
    return requestJson(`/api/batch/upload?save_to_db=${saveToDb ? 'true' : 'false'}`, {
      method: 'POST',
      body: form,
    });
  },

  async getBatchStatus(jobId, isMock = false) {
    if (isMock) {
      return {
        job_id: jobId,
        status: 'completed',
        total_items: 3,
        processed_items: 3,
        progress_pct: 100,
        urgent_count: 1,
        sentiment_summary: { 'Tích cực': 1, 'Trung lập': 1, 'Tiêu cực': 1 },
      };
    }
    return requestJson(`/api/batch/status/${jobId}`);
  },

  async getBatchResult(jobId, isMock = false) {
    if (isMock) {
      return {
        job_id: jobId,
        status: 'completed',
        total_items: 3,
        urgent_count: 1,
        sentiment_summary: { 'Tích cực': 1, 'Trung lập': 1, 'Tiêu cực': 1 },
        results: [
          { original_text: 'Giảng viên dạy dễ hiểu, ví dụ thực tế sinh động', sentiment_label: 'Tích cực', topic_label: 'Giảng viên', is_urgent: false },
          { original_text: 'Máy chiếu phòng B102 bị mờ và chập cáp HDMI', sentiment_label: 'Tiêu cực', topic_label: 'Cơ sở vật chất', is_urgent: true },
          { original_text: 'Chương trình học cập nhật tốt nhưng bài tập cuối kỳ hơi nặng', sentiment_label: 'Trung lập', topic_label: 'Chương trình', is_urgent: false },
        ],
      };
    }
    return requestJson(`/api/batch/result/${jobId}`);
  },
};

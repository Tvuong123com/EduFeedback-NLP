export const MOCK_FACULTIES = [
  { id: 1, code: 'SE', name: 'Khoa Kỹ thuật Phần mềm', dean_name: 'TS. Nguyễn Công Hoan', total_feedbacks: 52, satisfaction_rate: 84.6, edu_nps: 51.9, urgent_count: 3, status: 'Xuất sắc' },
  { id: 2, code: 'CS', name: 'Khoa Khoa học Máy tính', dean_name: 'PGS.TS. Trần Minh Triết', total_feedbacks: 44, satisfaction_rate: 79.5, edu_nps: 43.2, urgent_count: 4, status: 'Xuất sắc' },
  { id: 3, code: 'IS', name: 'Khoa Hệ thống Thông tin', dean_name: 'TS. Nguyễn Gia Tuấn Anh', total_feedbacks: 28, satisfaction_rate: 75.0, edu_nps: 32.1, urgent_count: 2, status: 'Tốt' },
  { id: 4, code: 'NT', name: 'Khoa Mạng MT & Truyền thông', dean_name: 'TS. Đàm Hải Phương', total_feedbacks: 24, satisfaction_rate: 70.8, edu_nps: 25.0, urgent_count: 3, status: 'Tốt' },
  { id: 5, code: 'CE', name: 'Khoa Kỹ thuật Máy tính', dean_name: 'TS. Lê Trung Quân', total_feedbacks: 18, satisfaction_rate: 66.7, edu_nps: 16.7, urgent_count: 2, status: 'Khá' },
];

export const MOCK_COURSES = [
  { id: 1, department_id: 1, course_code: 'SE101', course_name: 'Phương pháp Phát triển Phần mềm', credits: 4, faculty_code: 'SE' },
  { id: 2, department_id: 1, course_code: 'SE104', course_name: 'Nhập môn Công nghệ Phần mềm', credits: 3, faculty_code: 'SE' },
  { id: 3, department_id: 2, course_code: 'CS106', course_name: 'Trí tuệ Nhân tạo', credits: 4, faculty_code: 'CS' },
  { id: 4, department_id: 2, course_code: 'CS114', course_name: 'Máy học (Machine Learning)', credits: 4, faculty_code: 'CS' },
  { id: 5, department_id: 3, course_code: 'IS201', course_name: 'Phân tích Thiết kế Hệ thống Thông tin', credits: 4, faculty_code: 'IS' },
  { id: 6, department_id: 4, course_code: 'NT101', course_name: 'An toàn Mạng máy tính', credits: 4, faculty_code: 'NT' },
];

export const MOCK_LECTURERS = [
  { id: 1, department_id: 1, staff_code: 'GV001', full_name: 'TS. Phạm Văn A', title: 'TS.', email: 'pva@uit.edu.vn', department_name: 'Bộ môn Công nghệ Phần mềm', positive_rate: 88.5, total_feedbacks: 34 },
  { id: 2, department_id: 1, staff_code: 'GV002', full_name: 'ThS. Lê Thị B', title: 'ThS.', email: 'ltb@uit.edu.vn', department_name: 'Bộ môn Công nghệ Phần mềm', positive_rate: 82.0, total_feedbacks: 26 },
  { id: 3, department_id: 2, staff_code: 'GV003', full_name: 'PGS.TS. Nguyễn Văn C', title: 'PGS.TS.', email: 'nvc@uit.edu.vn', department_name: 'Bộ môn Trí tuệ Nhân tạo', positive_rate: 91.2, total_feedbacks: 41 },
  { id: 4, department_id: 3, staff_code: 'GV004', full_name: 'TS. Hoàng Minh Đức', title: 'TS.', email: 'hmd@uit.edu.vn', department_name: 'Bộ môn Hệ thống Nhúng & IoT', positive_rate: 76.4, total_feedbacks: 19 },
];

export const MOCK_CAMPAIGNS = [
  {
    id: 1,
    campaign_code: 'CAMP-SE101-HK1',
    title: 'Khảo sát Giữa kỳ SE101 — Phương pháp Phát triển Phần mềm',
    course_name: 'SE101 - Phương pháp Phát triển Phần mềm',
    lecturer_name: 'TS. Phạm Văn A',
    room_code: 'B102',
    target_respondents: 48,
    collected_count: 34,
    completion_pct: 70.8,
    is_active: true,
  },
  {
    id: 2,
    campaign_code: 'CAMP-CS106-HK1',
    title: 'Đánh giá Trải nghiệm Học phần CS106 — Trí tuệ Nhân tạo',
    course_name: 'CS106 - Trí tuệ Nhân tạo',
    lecturer_name: 'PGS.TS. Nguyễn Văn C',
    room_code: 'Lab A205',
    target_respondents: 42,
    collected_count: 39,
    completion_pct: 92.9,
    is_active: true,
  },
  {
    id: 3,
    campaign_code: 'CAMP-CSVC-2026',
    title: 'Chiến dịch Rà soát Cơ sở vật chất & Wifi Toàn trường HK1',
    course_name: 'Khảo sát toàn trường',
    lecturer_name: 'Phòng ĐBCL & Quản trị Thiết bị',
    room_code: 'Toàn khu A-B-C',
    target_respondents: 150,
    collected_count: 112,
    completion_pct: 74.7,
    is_active: true,
  },
];

export const MOCK_FEED_ITEMS = [
  {
    id: 1,
    tracking_code: '#FB-0001',
    raw_text: 'Máy chiếu phòng B102 bị mờ nghiêm trọng và nhấp nháy liên tục khi cắm HDMI.',
    sentiment_id: 0,
    sentiment_label: 'Tiêu cực',
    sentiment_confidence: 0.96,
    topic_id: 2,
    topic_label: 'Cơ sở vật chất',
    is_urgent: true,
    upvote_count: 6,
    campaign_code: 'CAMP-SE101-HK1',
    ticket: {
      id: 1,
      ticket_code: '#TICK-0001',
      status: 'IN_PROGRESS',
      priority: 'URGENT',
      assigned_department: 'Phòng Quản trị Thiết bị & CSVC',
      recommendation_action: 'Kiểm tra thay bóng đèn máy chiếu và dây cáp HDMI tại B102 trong 8h.',
      official_response: 'Kỹ thuật viên tổ thiết bị đã mang máy chiếu dự phòng xuống phòng B102 để thay thế trong ca chiều.',
      student_csat: 'helpful',
      sla_status: 'ON_TRACK',
      remaining_hours: 5.5,
    },
  },
  {
    id: 2,
    tracking_code: '#FB-0002',
    raw_text: 'Thầy cô giảng dạy rất nhiệt tình, giải đáp bài tập lớn cực kỳ chi tiết và sát thực tế.',
    sentiment_id: 2,
    sentiment_label: 'Tích cực',
    sentiment_confidence: 0.98,
    topic_id: 0,
    topic_label: 'Giảng viên',
    is_urgent: false,
    upvote_count: 4,
    campaign_code: 'CAMP-CS106-HK1',
    ticket: null,
  },
  {
    id: 3,
    tracking_code: '#FB-0003',
    raw_text: 'Hệ thống điều hòa phòng C304 kêu to và không mát vào khung giờ trưa.',
    sentiment_id: 0,
    sentiment_label: 'Tiêu cực',
    sentiment_confidence: 0.93,
    topic_id: 2,
    topic_label: 'Cơ sở vật chất',
    is_urgent: true,
    upvote_count: 3,
    campaign_code: 'CAMP-CSVC-2026',
    ticket: {
      id: 2,
      ticket_code: '#TICK-0002',
      status: 'RESOLVED',
      priority: 'HIGH',
      assigned_department: 'Phòng Quản trị Thiết bị & CSVC',
      recommendation_action: 'Vệ sinh lưới lọc và nạp bổ sung gas điều hòa phòng C304 (SLA 24h).',
      official_response: 'Đã hoàn tất vệ sinh dàn lạnh và nạp gas điều hòa phòng C304, nhiệt độ đạt chuẩn 25°C.',
      student_csat: 'helpful',
      sla_status: 'COMPLETED_ON_TIME',
      remaining_hours: 0,
    },
  },
];

export const MOCK_OVERVIEW = {
  total_feedbacks: 166,
  positive_count: 118,
  neutral_count: 18,
  negative_count: 30,
  urgent_count: 14,
  satisfaction_rate: 71.1,
  sentiment_distribution: { 'Tích cực': 118, 'Trung lập': 18, 'Tiêu cực': 30 },
  topic_distribution: { 'Giảng viên': 92, 'Chương trình': 34, 'Cơ sở vật chất': 28, 'Khác': 12 },
};

export function mockExplainFeedback(text) {
  const raw = String(text || '').trim();
  const low = raw.toLowerCase();
  const hasFacility = /máy chiếu|điều hòa|máy lạnh|wifi|phòng|ổ điện|bàn ghế|lab|micro/.test(low);
  const hasProgram = /chương trình|giáo trình|lý thuyết|tín chỉ|môn học/.test(low);
  const hasNeg = /mờ|hỏng|nóng|chậm|tệ|khó hiểu|quá tải|nhanh quá|chập|rớt/.test(low);
  const hasPos = /nhiệt tình|tận tâm|hay|dễ hiểu|tốt|chu đáo|tuyệt vời/.test(low);

  const isCompound = /nhưng|tuy nhiên|mặc dù|thế nhưng/.test(low);
  const topicId = hasFacility ? 2 : hasProgram ? 1 : 0;
  const topicMap = { 0: 'Giảng viên', 1: 'Chương trình', 2: 'Cơ sở vật chất', 3: 'Khác' };
  const sentId = hasNeg && !hasPos ? 0 : hasPos && !hasNeg ? 2 : hasNeg && hasPos ? 0 : 1;
  const sentMap = { 0: 'Tiêu cực', 1: 'Trung lập', 2: 'Tích cực' };
  const isUrgent = sentId === 0 && (topicId === 0 || topicId === 2);

  const clauses = isCompound
    ? raw.split(/\s+(?:nhưng|tuy nhiên|thế nhưng)\s+|,\s*(?:nhưng|tuy nhiên)\s*/i).filter(Boolean)
    : [raw];

  const aspects = clauses.map((c) => {
    const cl = c.toLowerCase();
    const cFac = /máy chiếu|điều hòa|wifi|phòng|ổ điện/.test(cl);
    const hasNegation = /\b(?:không|ko|chẳng|chưa|không hề)\s+(?:chậm|mờ|hỏng|lan man|hời hợt|khó hiểu)/.test(cl);
    const cNeg =
      !hasNegation &&
      /mờ|hỏng|nóng|quá tải|nhanh quá|chậm|chậm chạp|lề mề|hời hợt|lan man|rời rạc|qua loa|dài dòng|khó hiểu|buồn ngủ|nhàm chán|tệ|chập|đi trễ/.test(cl);
    const cTid = cFac ? 2 : /chương trình|lý thuyết|bài tập/.test(cl) ? 1 : 0;
    const cSid = cNeg ? 0 : 2;
    return {
      clause_text: c.trim(),
      topic_id: cTid,
      topic_label: topicMap[cTid],
      sentiment_id: cSid,
      sentiment_label: sentMap[cSid],
      confidence: cNeg ? 0.86 : 0.94,
      is_urgent: cSid === 0 && (cTid === 0 || cTid === 2),
      recommended_action:
        cSid === 0
          ? cTid === 2
            ? 'Cử kỹ thuật viên kiểm tra và khắc phục thiết bị phòng học trong 24h.'
            : 'Đề xuất điều chỉnh nhịp độ giảng dạy và bổ sung học liệu hướng dẫn trên LMS.'
          : null,
    };
  });

  const feedbackId = Math.floor(100 + Math.random() * 800);
  return {
    feedback_id: feedbackId,
    tracking_code: `#FB-${String(feedbackId).padStart(4, '0')}`,
    is_multi_aspect: aspects.length > 1,
    aspects,
    explained: {
      original_text: raw,
      processed_text: low,
      sentiment_id: sentId,
      sentiment_label: sentMap[sentId],
      sentiment_confidence: 0.93,
      sentiment_probs:
        sentId === 2
          ? { 'Tích cực': 0.93, 'Trung lập': 0.05, 'Tiêu cực': 0.02 }
          : sentId === 0
          ? { 'Tiêu cực': 0.91, 'Trung lập': 0.06, 'Tích cực': 0.03 }
          : { 'Trung lập': 0.76, 'Tích cực': 0.14, 'Tiêu cực': 0.10 },
      topic_id: topicId,
      topic_label: topicMap[topicId],
      topic_confidence: 0.91,
      topic_probs:
        topicId === 2
          ? { 'Cơ sở vật chất': 0.91, 'Giảng viên': 0.05, 'Chương trình': 0.03, 'Khác': 0.01 }
          : topicId === 1
          ? { 'Chương trình': 0.88, 'Giảng viên': 0.08, 'Cơ sở vật chất': 0.02, 'Khác': 0.02 }
          : { 'Giảng viên': 0.92, 'Chương trình': 0.05, 'Cơ sở vật chất': 0.02, 'Khác': 0.01 },
      is_urgent: isUrgent,
      urgent_reason: isUrgent ? 'Phát hiện phản ánh tiêu cực cần đơn vị chức năng xử lý theo SLA.' : '',
      sentiment_keywords: hasNeg
        ? [{ term: 'mờ / hỏng', impact: 0.84 }, { term: 'nghiêm trọng', impact: 0.56 }]
        : [{ term: 'nhiệt tình', impact: 0.89 }, { term: 'dễ hiểu', impact: 0.64 }],
      topic_keywords: hasFacility
        ? [{ term: 'máy chiếu', impact: 0.91 }, { term: 'phòng học', impact: 0.62 }]
        : [{ term: 'giảng viên', impact: 0.86 }, { term: 'bài giảng', impact: 0.58 }],
      triage: {
        quality_status: raw.split(/\s+/).length < 3 ? 'UNINFORMATIVE' : 'VALID',
        needs_human_review: raw.split(/\s+/).length < 3,
        review_reason: raw.split(/\s+/).length < 3 ? 'Nội dung quá ngắn (< 3 từ).' : '',
        quality_score: Math.min(98, 52 + raw.split(/\s+/).length * 3),
      },
    },
    recommendation: {
      title: topicId === 2 ? 'Bảo trì thiết bị giảng đường' : 'Khuyến nghị cải tiến chất lượng đào tạo',
      action_plan:
        topicId === 2
          ? 'Tạo phiếu kỹ thuật giao Phòng Quản trị Thiết bị kiểm tra và khắc phục trong vòng 24 giờ.'
          : 'Ghi nhận ý kiến vào báo cáo học phần và điều tiết phương pháp tương tác trên LMS.',
      target_department: topicId === 2 ? 'Phòng Quản trị Thiết bị & CSVC' : 'Ban Chủ nhiệm Khoa & Bộ môn',
      priority: isUrgent ? 'HIGH' : 'LOW',
      sla_hours: isUrgent ? 24 : 168,
    },
    ticket: isUrgent
      ? {
          id: 90,
          ticket_code: '#TICK-0090',
          priority: 'HIGH',
          status: 'NEW',
          assigned_department: topicId === 2 ? 'Phòng Quản trị Thiết bị & CSVC' : 'Ban Chủ nhiệm Khoa',
          sla_hours: 24,
        }
      : null,
  };
}

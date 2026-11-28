/**
 * Shared Type Definitions for EduFeedback AI
 * Giao tiếp hợp đồng dữ liệu chuẩn hóa giữa Backend FastAPI và Web Client (Liquid Glass UI).
 */

export type SentimentId = 0 | 1 | 2; // 0: Tiêu cực, 1: Trung lập, 2: Tích cực
export type SentimentLabel = "Tiêu cực" | "Trung lập" | "Tích cực";

export type TopicId = 0 | 1 | 2 | 3; // 0: Giảng viên, 1: Chương trình, 2: Cơ sở vật chất, 3: Khác
export type TopicLabel = "Giảng viên" | "Chương trình" | "Cơ sở vật chất" | "Khác";

export interface FeedbackRequest {
  text: string;
  faculty_id?: number;
  course_id?: number;
  lecturer_id?: number;
}

export interface FeedbackResponse {
  original_text: string;
  processed_text: string;
  sentiment_id: SentimentId;
  sentiment_label: SentimentLabel;
  sentiment_confidence: number;
  sentiment_probs: Record<string, number>;
  topic_id: TopicId;
  topic_label: TopicLabel;
  topic_confidence: number;
  topic_probs: Record<string, number>;
  is_urgent: boolean;
  urgent_reason: string;
}

export interface AspectClauseResult {
  clause_text: string;
  aspect_topic_id: TopicId;
  aspect_topic_label: TopicLabel;
  sentiment_id: SentimentId;
  sentiment_label: SentimentLabel;
  confidence: number;
  is_urgent: boolean;
  recommended_action?: string;
}

export interface MultiAspectFeedbackResponse {
  original_text: string;
  is_multi_aspect: boolean;
  aspect_count: number;
  aspects: AspectClauseResult[];
  overall_sentiment_label: SentimentLabel;
  has_urgent_aspect: boolean;
}

export interface BatchFeedbackRequest {
  texts: string[];
}

export interface BatchFeedbackResponse {
  total: number;
  results: FeedbackResponse[];
  urgent_count: number;
  sentiment_summary: Record<string, number>;
  topic_summary: Record<string, number>;
}

export type TicketStatus = "NEW" | "IN_PROGRESS" | "RESOLVED" | "CLOSED";
export type TicketPriority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";

export interface ActionTicket {
  id: number;
  feedback_id?: number;
  ticket_type: "FACILITY" | "PEDAGOGY" | "CURRICULUM";
  priority: TicketPriority;
  status: TicketStatus;
  assigned_department: string;
  description: string;
  recommendation_action: string;
  created_at: string;
  resolved_at?: string;
}

export interface FacultyKPI {
  id: number;
  code: string;
  name: string;
  dean_name?: string;
  total_feedbacks: number;
  satisfaction_rate: number;
}

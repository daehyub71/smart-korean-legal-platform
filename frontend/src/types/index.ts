/**
 * 공통 타입 정의
 */

// === 법령 ===
export interface LawResult {
  law_id: string;
  law_name: string;
  law_type: string;
  article_no?: string;
  article_title?: string;
  content?: string;
}

// === 판례 ===
export interface PrecedentResult {
  case_id: string;
  case_name: string;
  court: string;
  date: string;
  case_type: string;
  summary?: string;
  keywords?: string[];
}

// === 문서 ===
export interface DocType {
  id: string;
  name: string;
  description: string;
}

export interface GeneratedDoc {
  doc_id: string;
  doc_type: string;
  preview_markdown: string;
  created_at: string;
}

// === 법령 추적 ===
export interface WatchedLaw {
  id: string;
  law_name: string;
  law_id: string;
  notification_email?: string;
  notification_slack_webhook?: string;
  last_checked_at: string;
  last_revision?: string;
}

export interface LawChange {
  date: string;
  old_new_compare: string;
  impact_analysis: string;
}

// === 개발 체크 ===
export interface ChecklistItem {
  law_name: string;
  relevance: "high" | "medium" | "low";
  articles: string[];
  summary: string;
  penalty: string;
  checked: boolean;
}

// === 스트리밍 이벤트 ===
export interface StreamEvent {
  type: string;
  [key: string]: unknown;
}

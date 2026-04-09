// AuthMe matches JWT payload EXACTLY -- flat, no .user wrapper
export interface AuthMe {
  sub: string;
  email: string;
  name: string;
  role_id: string;
  role_name: string;
  permissions: string[];
}

export interface User {
  id: string;
  oidc_subject: string;
  email: string;
  display_name: string;
  is_active: boolean;
  role_id: string;
  role_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface Role {
  id: string;
  name: string;
  description: string;
  is_system: boolean;
  created_at: string;
  updated_at: string;
}

export interface Permission {
  id: string;
  resource: string;
  action: string;
  description: string | null;
}

export interface RoleWithPermissions extends Role {
  permissions: Permission[];
}

// ---------------------------------------------------------------------------
// AI Prompt Management
// ---------------------------------------------------------------------------

export interface ManagedPrompt {
  id: string;
  slug: string;
  name: string;
  description: string | null;
  category: string;
  provider: string | null;
  model: string | null;
  current_version: number;
  is_active: boolean;
  is_locked: boolean;
  locked_by: string | null;
  locked_reason: string | null;
  source_file: string | null;
  created_by: string;
  updated_by: string | null;
  created_at: string;
  updated_at: string;
  tags: string[];
  primary_usage_location: string | null;
  version_count?: number;
  usage_count?: number;
}

export interface ManagedPromptListItem {
  id: string;
  slug: string;
  name: string;
  description: string | null;
  category: string;
  provider: string | null;
  model: string | null;
  current_version: number;
  is_active: boolean;
  is_locked: boolean;
  updated_at: string;
  tags: string[];
  primary_usage_location: string | null;
}

export interface PromptVersion {
  id: string;
  prompt_id: string;
  version: number;
  content: string;
  system_message: string | null;
  parameters: Record<string, unknown> | null;
  model: string | null;
  change_summary: string | null;
  created_by: string;
  created_at: string;
}

export interface PromptVersionDiff {
  version_a: number;
  version_b: number;
  content_diff: string | null;
  system_message_diff: string | null;
  parameters_a: Record<string, unknown> | null;
  parameters_b: Record<string, unknown> | null;
}

export interface PromptUsage {
  id: string;
  prompt_id: string;
  usage_type: string;
  location: string;
  description: string | null;
  is_primary: boolean;
  call_count: number;
  avg_latency_ms: number | null;
  avg_tokens_in: number | null;
  avg_tokens_out: number | null;
  error_count: number;
  created_at: string;
  updated_at: string;
}

export interface PromptTestCase {
  id: string;
  prompt_id: string;
  name: string;
  input_data: Record<string, unknown> | null;
  expected_output: string | null;
  notes: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface PromptTestRun {
  output: string;
  tokens_in: number | null;
  tokens_out: number | null;
  latency_ms: number | null;
  success: boolean;
  error: string | null;
}

export interface PromptAuditLogEntry {
  id: string;
  action: string;
  prompt_id: string | null;
  prompt_slug: string | null;
  version: number | null;
  user_id: string | null;
  user_email: string | null;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  created_at: string;
}

export interface PromptStats {
  total: number;
  active: number;
  versions_count: number;
  categories_count: number;
}

export interface PromptTag {
  tag: string;
  count: number;
}

// [DOMAIN_TYPES] -- app-specific types added here

// Domain types
export interface Comparison {
  id: string;
  title: string;
  description: string | null;
  status: "draft" | "published" | "archived";
  created_by_id: string;
  created_by_name: string;
  annual_savings: number | null;
  roi_percentage: number | null;
  recommendation: string | null;
  ai_analysis: string | null;
  source_chat_session_id: string | null;
  items: ComparisonItem[];
  created_at: string;
  updated_at: string;
}

export interface ComparisonItem {
  id: string;
  comparison_id: string;
  service_name: string;
  service_type: string;
  sku: string;
  region: string;
  monthly_cost: number;
  annual_cost: number;
  specs: Record<string, unknown>;
  pricing_source: string;
  created_at: string;
}

export interface SavingsSummary {
  id: string;
  title: string;
  description: string | null;
  status: "draft" | "published" | "archived";
  total_immediate_savings: number | null;
  total_monthly_savings: number | null;
  total_annual_savings: number | null;
  ai_analysis: string | null;
  recommendation: string | null;
  source_chat_session_id: string | null;
  created_by_id: string;
  created_by_name: string | null;
  items: SavingsSummaryItem[];
  created_at: string;
  updated_at: string;
}

export interface SavingsSummaryItem {
  id: string;
  summary_id: string;
  component: string;
  service_type: string;
  action: string;
  effort: "Low" | "Medium" | "High";
  current_monthly_cost: number;
  savings_monthly: number;
  savings_immediate: number;
  savings_30_day: number;
  savings_annual: number;
  details: string | null;
  created_at: string;
}

export interface KnowledgeEntry {
  id: string;
  title: string;
  question: string;
  answer: string;
  category: string;
  services_compared: string[];
  annual_impact: number | null;
  created_by_id: string;
  created_by_name: string;
  is_verified: boolean;
  view_count: number;
  created_at: string;
  updated_at: string;
}

export interface Report {
  id: string;
  title: string;
  description: string | null;
  report_type: "comparison" | "roi" | "custom";
  source_comparison_id: string | null;
  content: string;
  pdf_path: string | null;
  created_by_id: string;
  created_by_name: string;
  created_at: string;
  updated_at: string;
}

export interface ChatSession {
  id: string;
  title: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  tokens_used: number | null;
  model_used: string | null;
  created_at: string;
}

export interface ResourceScanResult {
  source: "local" | "github";
  name: string;
  path: string;
  tree: string;
  total_files: number;
  total_size: number;
  context: string;
}

export interface ChatSessionDetail {
  id: string;
  title: string | null;
  messages: ChatMessage[];
  created_at: string;
}

export interface Notification {
  id: string;
  recipient_type: string;
  recipient_id: string | null;
  notification_type: string;
  title: string;
  message: string | null;
  related_entity_type: string | null;
  related_entity_id: string | null;
  sent_by: string | null;
  sent_at: string | null;
  read_at: string | null;
  status: string;
  created_at: string;
}

export interface DashboardStats {
  total_comparisons: number;
  total_savings: number;
  knowledge_entries: number;
  active_sessions: number;
  recent_comparisons: Comparison[];
}

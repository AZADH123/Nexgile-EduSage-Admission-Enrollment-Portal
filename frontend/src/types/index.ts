export type RoleName =
  | 'SUPER_ADMIN'
  | 'INSTITUTION_ADMIN'
  | 'ADMISSION_OFFICER'
  | 'REVIEWER'
  | 'COUNSELOR'
  | 'FINANCIAL_AID_OFFICER'
  | 'RECRUITMENT_MANAGER'
  | 'STUDENT';

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone?: string | null;
  is_active: boolean;
  is_verified: boolean;
  roles: RoleName[];
  last_login_at?: string | null;
  created_at: string;
  student_id?: number | null;
  reviewer_id?: number | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

export interface ProgramFormField {
  key: string;
  label: string;
  type: 'text' | 'textarea' | 'select' | 'number' | 'checkbox' | 'date';
  required: boolean;
  options?: string[];
  placeholder?: string;
}

export interface Program {
  id: number;
  department_id: number;
  department_name?: string;
  institution_name?: string;
  name: string;
  code: string;
  degree_level: string;
  duration_months: number;
  tuition_fee: number;
  application_fee: number;
  deposit_amount: number;
  capacity: number;
  min_gpa: number;
  description?: string;
  required_documents: string[];
  dynamic_form_schema: ProgramFormField[];
  eligibility_criteria: Record<string, unknown>;
  is_active: boolean;
  application_count: number;
}

export interface AdmissionCycle {
  id: number;
  institution_id: number;
  name: string;
  code: string;
  start_date: string;
  application_deadline: string;
  decision_date?: string | null;
  enrollment_deadline?: string | null;
  is_active: boolean;
}

export interface Department {
  id: number;
  institution_id: number;
  name: string;
  code: string;
  head_name?: string | null;
  description?: string | null;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  student_number: string;
  full_name?: string;
  email?: string;
  phone?: string;
  date_of_birth?: string | null;
  gender?: string | null;
  nationality?: string | null;
  address?: string | null;
  city?: string | null;
  state?: string | null;
  postal_code?: string | null;
  country?: string | null;
  guardian_name?: string | null;
  guardian_email?: string | null;
  guardian_phone?: string | null;
  high_school_name?: string | null;
  previous_institution?: string | null;
  graduation_year?: number | null;
  calculated_gpa?: number | null;
  test_score_sat?: number | null;
  test_score_gre?: number | null;
  test_score_toefl?: number | null;
  first_generation: boolean;
  bio?: string | null;
  profile_completion_pct: number;
}

export interface Transcript {
  id: number;
  student_id: number;
  institution_name: string;
  term: string;
  course_name: string;
  course_code?: string | null;
  credits: number;
  grade_letter: string;
  grade_points: number;
  is_verified: boolean;
}

export type ApplicationStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'DOCUMENT_VERIFICATION'
  | 'UNDER_REVIEW'
  | 'COMMITTEE_REVIEW'
  | 'DECISION_PENDING'
  | 'ACCEPTED'
  | 'REJECTED'
  | 'WAITLISTED'
  | 'WITHDRAWN'
  | 'ENROLLED';

export interface Application {
  id: number;
  application_number: string;
  student_id: number;
  student_name?: string;
  student_email?: string;
  program_id: number;
  program_name?: string;
  program_code?: string;
  cycle_id: number;
  cycle_name?: string;
  status: ApplicationStatus;
  personal_statement?: string | null;
  gpa_snapshot?: number | null;
  fee_status: 'UNPAID' | 'PAID' | 'WAIVED' | 'REFUNDED';
  fee_paid_at?: string | null;
  submitted_at?: string | null;
  source_channel?: string | null;
  status_history: Array<{ from: string | null; to: string; at: string; reason?: string }>;
  missing_documents: string[];
  answers: Array<{ id: number; field_key: string; field_label: string; answer_value?: string | null }>;
  document_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentItem {
  id: number;
  application_id: number;
  uploaded_by_id: number;
  document_type: string;
  original_filename: string;
  stored_path: string;
  mime_type: string;
  file_size_bytes: number;
  verification_status: 'PENDING' | 'VERIFIED' | 'REJECTED' | 'NEEDS_RESUBMISSION';
  ocr_extracted_text?: string | null;
  created_at: string;
}

export interface ReviewerProfile {
  id: number;
  user_id: number;
  full_name?: string;
  email?: string;
  title?: string;
  expertise: string[];
  max_capacity: number;
  is_committee_member: boolean;
  active_assignments: number;
  completed_assignments: number;
}

export interface ReviewAssignment {
  id: number;
  application_id: number;
  application_number?: string;
  student_name?: string;
  program_name?: string;
  student_gpa?: number | null;
  reviewer_id: number;
  reviewer_name?: string;
  rubric_id?: number | null;
  status: 'ASSIGNED' | 'IN_PROGRESS' | 'COMPLETED' | 'RECUSED';
  conflict_of_interest_declared: boolean;
  coi_details?: string | null;
  recommendation?: 'STRONG_ADMIT' | 'ADMIT' | 'WAITLIST' | 'DENY' | null;
  weighted_total_score?: number | null;
  due_date?: string | null;
  completed_at?: string | null;
  scores: Array<{ id: number; criterion_key: string; criterion_label: string; score: number; max_score: number; weight: number; notes?: string | null }>;
  comments: Array<{ id: number; content: string; author_id: number; created_at: string }>;
}

export interface Rubric {
  id: number;
  program_id?: number | null;
  name: string;
  description?: string | null;
  criteria: Array<{ key: string; label: string; weight: number; max_score: number }>;
}

export interface AdmissionDecision {
  id: number;
  application_id: number;
  application_number?: string;
  student_name?: string;
  program_name?: string;
  decision: 'ACCEPTED' | 'REJECTED' | 'WAITLISTED';
  decided_by_name?: string;
  human_approved: boolean;
  decision_date: string;
  rationale?: string | null;
  conditions?: string | null;
  admission_letter_content?: string | null;
  waitlist_rank?: number | null;
  offer_accepted?: boolean | null;
}

export interface EnrollmentRecord {
  id: number;
  application_id: number;
  application_number?: string;
  student_name?: string;
  program_name?: string;
  enrollment_number: string;
  deposit_amount: number;
  deposit_status: 'PENDING' | 'PAID' | 'WAIVED';
  tuition_total: number;
  scholarship_offset: number;
  net_tuition_due: number;
  orientation_completed: boolean;
  registration_status: string;
}

export interface Lead {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string | null;
  source: string;
  campaign_id?: number | null;
  campaign_name?: string | null;
  program_name?: string | null;
  assigned_counselor_id?: number | null;
  assigned_counselor_name?: string | null;
  status: string;
  lead_score: number;
  engagement_count: number;
  gpa_estimate?: number | null;
  country?: string | null;
  inquiry_message?: string | null;
  notes?: string | null;
  created_at: string;
}

export interface Campaign {
  id: number;
  name: string;
  slug: string;
  channel: string;
  description?: string | null;
  landing_page_headline?: string | null;
  budget: number;
  spent: number;
  target_leads: number;
  lead_count: number;
  converted_count: number;
  is_active: boolean;
}

export interface CommunicationItem {
  id: number;
  lead_id?: number | null;
  student_user_id?: number | null;
  sender_name?: string;
  channel: string;
  recipient_email?: string | null;
  subject?: string | null;
  body: string;
  delivery_status: string;
  provider: string;
  sent_at: string;
}

export interface AppointmentItem {
  id: number;
  student_user_id?: number | null;
  student_name?: string | null;
  counselor_id: number;
  counselor_name?: string | null;
  title: string;
  appointment_type: string;
  scheduled_at: string;
  duration_minutes: number;
  meeting_link?: string | null;
  status: string;
  notes?: string | null;
}

export interface EventItem {
  id: number;
  title: string;
  description?: string | null;
  event_type: 'VIRTUAL' | 'CAMPUS' | 'HYBRID' | 'INTERVIEW';
  start_time: string;
  end_time: string;
  location?: string | null;
  virtual_link?: string | null;
  capacity: number;
  registration_count: number;
  checked_in_count: number;
}

export interface EventRegistration {
  id: number;
  event_id: number;
  attendee_name: string;
  attendee_email: string;
  qr_code_token: string;
  checked_in: boolean;
  checked_in_at?: string | null;
}

export interface Scholarship {
  id: number;
  name: string;
  code: string;
  category: string;
  description?: string | null;
  amount: number;
  total_budget: number;
  max_awards: number;
  min_gpa: number;
  deadline?: string | null;
  application_count: number;
  awarded_count: number;
  total_awarded: number;
}

export interface ScholarshipApplication {
  id: number;
  scholarship_id: number;
  scholarship_name?: string;
  scholarship_amount?: number;
  student_id: number;
  student_name?: string;
  student_gpa?: number | null;
  essay?: string | null;
  household_income?: number | null;
  financial_need_verified: boolean;
  status: string;
  appeal_reason?: string | null;
  verification_notes?: string | null;
  award?: {
    id: number;
    awarded_amount: number;
    award_type: string;
    status: string;
    disbursement_term?: string | null;
  } | null;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface ChatMessageItem {
  id: number;
  conversation_id: number;
  sender_role: 'user' | 'assistant' | 'counselor' | 'system';
  content: string;
  sources: Array<{ title: string; reference: string; category?: string; relevance?: number }>;
  confidence_score?: number | null;
  escalated: boolean;
  provider?: string | null;
  created_at: string;
}

export interface ChatConversation {
  id: number;
  user_id?: number | null;
  title: string;
  escalated_to_counselor: boolean;
  escalation_reason?: string | null;
  status: string;
  messages: ChatMessageItem[];
}

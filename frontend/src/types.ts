export interface ProfileInput {
  skills: string[];
  experience_years: number;
  preferred_location: string;
  prefer_remote: boolean;
  professional?: ProfessionalDetails | null;
}

export type Confirmation = 'pending' | 'user_confirmed';
export interface ProfessionalDetails {
  schema_version: 1;
  origin: 'user_declared' | 'local_cv';
  skills: Array<{ name: string; confirmation: Confirmation; details?: string }>;
  education: Array<{
    title: string;
    institution: string;
    status: 'completed' | 'in_progress' | 'unknown';
    confirmation: Confirmation;
  }>;
  work_experience: Array<{
    role: string;
    details: string;
    is_it: boolean;
    paid: boolean | null;
    confirmation: Confirmation;
  }>;
  projects: Array<{
    name: string;
    description: string;
    technologies: string[];
    confirmation: Confirmation;
  }>;
  languages: Array<{
    name: string;
    level: 'unknown' | 'basic' | 'intermediate' | 'advanced' | 'fluent' | 'native';
    confirmation: Confirmation;
  }>;
  target_roles: string[];
  residence_country: string;
  preferred_languages: Array<'es' | 'en'>;
  first_it_job: boolean;
  max_experience_years: number;
}

export interface Profile extends ProfileInput {
  id: number;
}

export interface MatchScore {
  id: number;
  job_id: number;
  candidate_id: number;
  score: number;
  skill_score: number;
  experience_score: number;
  location_score: number;
  matched_skills: string[];
  missing_skills: string[];
  algorithm_version: string;
  created_at: string;
}

export interface JobInput {
  title: string;
  company: string;
  description: string;
  location: string;
  remote: boolean;
  required_skills: string[];
  experience_years: number;
  url: string | null;
}

export interface Job extends JobInput {
  id: number;
  source_id: number;
  created_at: string;
  match_score: MatchScore | null;
  provider?: string;
  external_id?: string | null;
  apply_url?: string | null;
  published_at?: string | null;
  first_discovered_at?: string;
  last_seen_at?: string;
  availability?: string;
  discovery_status?: string;
  workplace_type?: string;
  duplicate_of_id?: number | null;
  search_priority?: number;
  seniority?: string;
  requirements_inferred?: boolean;
  experience_years_known?: boolean;
  country?: string;
  compatibility?: string;
  assessment?: {
    fit?: {
      band: 'high' | 'good' | 'stretch' | 'low' | 'ineligible';
      label: string;
      requirements: Array<{ skill: string; met: boolean; importance: string; reason: string }>;
      reasons: string[];
      projects: string[];
      education: string;
      disclaimer: string;
    };
    hard_requirements?: Evidence[];
    reasons: string[];
    geography: Evidence;
    seniority: Evidence;
    language: Evidence;
    experience: Evidence;
    posting_language: Evidence;
    workplace: Evidence;
  };
}

export interface Evidence {
  value: string | number | null;
  status: string;
  evidence: string;
}

export type ApplicationStatus =
  'new' | 'saved' | 'review' | 'ready' | 'applied' | 'interview' | 'rejected' | 'closed' | 'offer';

export interface ApplicationFields {
  cv_id?: number | null;
  status: ApplicationStatus;
  applied_on: string | null;
  next_action: string;
  next_action_on: string | null;
  notes: string;
  draft: string;
}

export interface ApplicationSummary extends Omit<ApplicationFields, 'notes' | 'draft'> {
  id: number;
  job: Pick<Job, 'id' | 'title' | 'company' | 'url' | 'apply_url'>;
  updated_at: string;
}

export interface ApplicationDetail extends ApplicationSummary, ApplicationFields {
  job: Job;
  created_at: string;
  history: Array<{
    id: number;
    previous_status: ApplicationStatus | null;
    status: ApplicationStatus;
    changed_fields: Array<keyof ApplicationFields>;
    created_at: string;
  }>;
}

export type CVFactKind = 'name' | 'skill' | 'education' | 'project' | 'work' | 'language';
export interface CVFact {
  id: string;
  kind: CVFactKind;
  label: string;
  detail: string;
  confirmed: boolean;
  technologies: string[];
  project_kind: 'unknown' | 'academic' | 'personal';
  paid: boolean | null;
  level: ProfessionalDetails['languages'][number]['level'];
  evidence: string;
  origin: 'pdf_text' | 'user_review';
}

export interface MasterCV {
  id?: number;
  label?: string;
  language?: string;
  revision: string;
  imported_at: string;
  updated_at: string;
  text: string;
  facts: CVFact[];
  warnings: string[];
}

export interface Preparation {
  algorithm: string;
  basis_hash: string;
  cv_revision: string | null;
  requirements: Array<{
    requirement: string;
    status: 'accredited' | 'partial' | 'unknown' | 'missing';
    reason: string;
    evidence: Array<CVFact & { source: 'profile' | 'cv' }>;
  }>;
  conflicts: string[];
  relevant_projects: Array<CVFact & { source: 'profile' | 'cv' }>;
  skill_score: number | null;
  presentation: string;
  answers: Array<{ question: string; answer: string }>;
  suggested_body: string;
}

export interface ApplicationDraft {
  id: number;
  application_id: number;
  title: string;
  body: string;
  approved_at: string | null;
  created_at: string;
  updated_at: string;
  stale: boolean;
  cv_revision: string | null;
}

export interface JobFilters {
  fit_band?: string;
  q?: string;
  location?: string;
  provider?: string;
  workplace_type?: string;
  availability?: string;
  discovered_after?: string;
  min_score?: string;
  sort?: string;
  country?: string;
  seniority?: string;
  compatibility?: string;
  published_after?: string;
  source_id?: string;
}

export interface Source {
  id: number;
  name: string;
  kind: string;
  board_token: string;
  region: string;
  enabled: boolean;
  last_attempt_at: string | null;
  last_success_at: string | null;
  last_error: string | null;
  last_result: Record<string, number | string> | null;
  next_allowed_at?: string | null;
  consecutive_failures?: number;
}

export interface SearchPreferences {
  roles: string[];
  technologies: string[];
  locations: string[];
  max_experience_years: number;
  deprioritize_senior: boolean;
}

export interface SyncRun {
  id: number;
  status: string;
  started_at: string;
  finished_at: string | null;
  source_results: Array<{
    source_id: number;
    provider: string;
    board: string;
    status: string;
    fetched?: number;
    new?: number;
    updated?: number;
    unchanged?: number;
    potentially_inactive?: number;
    error?: string;
  }>;
}

export interface SyncStatus {
  running: boolean;
  latest: SyncRun | null;
}

export interface OperationPreferences {
  worker_active?: boolean;
  auto_sync: boolean;
  interval_seconds: number;
  last_reviewed_at: string | null;
}
export interface DailyDashboard {
  active_jobs: number;
  new_since_review: number;
  compatible_jobs: number;
  pending_applications: number;
  last_reviewed_at: string | null;
  sources: Array<{ enabled: boolean; count: number }>;
  best_new: Job[];
}

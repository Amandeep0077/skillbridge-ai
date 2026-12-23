export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ProjectItem {
  title: string;
  tech_stack: string[];
  description: string;
  url?: string;
}

export interface ExperienceItem {
  role: string;
  organization: string;
  duration: string;
  highlights: string;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  full_name: string;
  email: string;
  education_level: string;
  college_university?: string | null;
  graduation_year?: number | null;
  current_academic_year?: string | null;
  preferred_career_domain?: string | null;
  career_interests: string[];
  previous_projects: ProjectItem[];
  experience: ExperienceItem[];
  target_role_ids: number[];
  bio?: string | null;
  updated_at?: string | null;
}

export interface SkillCatalogItem {
  id: number;
  canonical_name: string;
  slug: string;
  category: string;
  description: string;
  aliases: string[];
  prerequisites: string[];
}

export interface StudentSkill {
  id: number;
  skill_id: number;
  canonical_name: string;
  category: string;
  self_proficiency: number;
  self_proficiency_label: string;
  verified_proficiency?: number | null;
  verified_proficiency_label?: string | null;
  verification_status: string;
  assessment_score?: number | null;
  notes?: string | null;
  has_assessment: boolean;
}

export interface JobRoleSummary {
  id: number;
  title: string;
  slug: string;
  domain: string;
  description: string;
  experience_expectation: string;
  must_have_count: number;
  important_count: number;
  good_to_have_count: number;
}

export interface RoleRequirement {
  skill_id: number;
  skill_name: string;
  category: string;
  tier: "must_have" | "important" | "good_to_have";
  required_proficiency: number;
  required_proficiency_label: string;
  importance_weight: number;
  source_consensus_score: number;
  sources: string[];
  rationale: string;
}

export interface JobRoleDetail extends JobRoleSummary {
  tools_technologies: string[];
  soft_skills: string[];
  industry_sources: string[];
  requirements: RoleRequirement[];
  ai_suggested_skills: string[];
}

export interface ExtractedSkillConsensus {
  skill_name: string;
  category: string;
  match_confidence: number;
  industry_tier: string;
  in_industry_consensus: boolean;
  note: string;
}

export interface JDAnalysisResponse {
  extracted_skills: ExtractedSkillConsensus[];
  consensus_summary: string;
  llm_provider_used: string;
}

export interface GapSkillItem {
  skill_id: number;
  skill_name: string;
  category: string;
  tier: string;
  student_level: number;
  student_level_label: string;
  required_level: number;
  required_level_label: string;
  gap_magnitude: number;
  status: "Matched" | "Gap" | "Missing";
  verification_status: string;
  matched_via: string;
  semantic_similarity: number;
  priority: string;
  why_required: string;
  has_assessment: boolean;
}

export interface GapAnalysisResponse {
  role_id: number;
  role_title: string;
  overall_readiness_score: number;
  verified_readiness_score: number;
  total_required_skills: number;
  matched_count: number;
  gap_count: number;
  missing_count: number;
  verified_count: number;
  self_reported_count: number;
  resume_note: string;
  items: GapSkillItem[];
  category_breakdown: { category: string; readiness_percent: number; skill_count: number }[];
  ai_insight: string;
}

export interface SkillAssessment {
  id: number;
  skill_id: number;
  skill_name: string;
  title: string;
  difficulty: string;
  questions: { id: number; question: string; options: string[] }[];
}

export interface AssessmentSubmitResult {
  skill_id: number;
  skill_name: string;
  score: number;
  passed: boolean;
  awarded_proficiency: number;
  awarded_proficiency_label: string;
  feedback: {
    question_id: number;
    selected_index: number;
    correct_index: number;
    is_correct: boolean;
    explanation: string;
  }[];
}

export interface LearningResource {
  id: number;
  skill_id: number;
  skill_name: string;
  title: string;
  platform: string;
  url: string;
  difficulty: string;
  resource_type: string;
  is_free: boolean;
  estimated_hours: number;
  description: string;
}

export interface RoadmapItem {
  id: number;
  skill_id?: number | null;
  phase_number: number;
  phase_title: string;
  skill_name: string;
  status: "pending" | "in_progress" | "completed";
  priority: string;
  current_proficiency: number;
  current_proficiency_label: string;
  target_proficiency: number;
  target_proficiency_label: string;
  estimated_hours: number;
  why_important: string;
  prerequisites: string[];
  learning_sequence: string[];
  exercises: string[];
  mini_projects: string[];
  assessment_criteria: string[];
  resources: {
    id: number;
    title: string;
    platform: string;
    url: string;
    difficulty: string;
    resource_type: string;
    estimated_hours: number;
  }[];
  order_index: number;
}

export interface Roadmap {
  id: number;
  role_id: number;
  role_title: string;
  readiness_score: number;
  summary: string;
  generation_mode: string;
  total_estimated_hours: number;
  completed_items: number;
  total_items: number;
  progress_percent: number;
  created_at: string;
  updated_at: string;
  items: RoadmapItem[];
}

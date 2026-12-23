from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    education_level: str = "Bachelor's Degree"
    college_university: Optional[str] = None
    graduation_year: Optional[int] = None
    current_academic_year: Optional[str] = None
    preferred_career_domain: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Student Profile & Skills ---
class ProjectItem(BaseModel):
    title: str
    tech_stack: List[str] = Field(default_factory=list)
    description: str = ""
    url: Optional[str] = None


class ExperienceItem(BaseModel):
    role: str
    organization: str
    duration: str = ""
    highlights: str = ""


class StudentProfileOut(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: EmailStr
    education_level: str
    college_university: Optional[str] = None
    graduation_year: Optional[int] = None
    current_academic_year: Optional[str] = None
    preferred_career_domain: Optional[str] = None
    career_interests: List[str] = Field(default_factory=list)
    previous_projects: List[Dict[str, Any]] = Field(default_factory=list)
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    target_role_ids: List[int] = Field(default_factory=list)
    bio: Optional[str] = None
    updated_at: Optional[datetime] = None


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    education_level: Optional[str] = None
    college_university: Optional[str] = None
    graduation_year: Optional[int] = None
    current_academic_year: Optional[str] = None
    preferred_career_domain: Optional[str] = None
    career_interests: Optional[List[str]] = None
    previous_projects: Optional[List[Dict[str, Any]]] = None
    experience: Optional[List[Dict[str, Any]]] = None
    target_role_ids: Optional[List[int]] = None
    bio: Optional[str] = None


class SkillCatalogOut(BaseModel):
    id: int
    canonical_name: str
    slug: str
    category: str
    description: str
    aliases: List[str] = Field(default_factory=list)
    prerequisites: List[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class StudentSkillInput(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=120)
    self_proficiency: int = Field(..., ge=0, le=3)  # 0=None, 1=Beginner, 2=Intermediate, 3=Advanced
    verification_status: str = "self_reported"
    notes: Optional[str] = None


class StudentSkillOut(BaseModel):
    id: int
    skill_id: int
    canonical_name: str
    category: str
    self_proficiency: int
    self_proficiency_label: str
    verified_proficiency: Optional[int] = None
    verified_proficiency_label: Optional[str] = None
    verification_status: str
    assessment_score: Optional[float] = None
    notes: Optional[str] = None
    has_assessment: bool = False


# --- Roles & Industry Skill Engine ---
class RoleRequirementOut(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    tier: str  # must_have | important | good_to_have
    required_proficiency: int
    required_proficiency_label: str
    importance_weight: float
    source_consensus_score: float
    sources: List[str] = Field(default_factory=list)
    rationale: str


class JobRoleSummary(BaseModel):
    id: int
    title: str
    slug: str
    domain: str
    description: str
    experience_expectation: str
    must_have_count: int = 0
    important_count: int = 0
    good_to_have_count: int = 0


class JobRoleDetail(JobRoleSummary):
    tools_technologies: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    industry_sources: List[str] = Field(default_factory=list)
    requirements: List[RoleRequirementOut] = Field(default_factory=list)
    ai_suggested_skills: List[str] = Field(default_factory=list)


class JDAnalysisRequest(BaseModel):
    job_description: str = Field(..., min_length=20)
    target_role_id: Optional[int] = None


class ExtractedSkillConsensus(BaseModel):
    skill_name: str
    category: str
    match_confidence: float
    industry_tier: str
    in_industry_consensus: bool
    note: str


class JDAnalysisResponse(BaseModel):
    extracted_skills: List[ExtractedSkillConsensus]
    consensus_summary: str
    llm_provider_used: str


# --- Skill Gap Analysis ---
class GapSkillItem(BaseModel):
    skill_id: int
    skill_name: str
    category: str
    tier: str
    student_level: int
    student_level_label: str
    required_level: int
    required_level_label: str
    gap_magnitude: int
    status: str  # Matched | Gap | Missing
    verification_status: str  # verified | self_reported | unverified_none | resume_extracted
    matched_via: str  # exact | semantic | missing
    semantic_similarity: float
    priority: str  # Critical | High | Medium | Low | Mastered
    why_required: str
    has_assessment: bool = False


class GapAnalysisResponse(BaseModel):
    role_id: int
    role_title: str
    overall_readiness_score: float
    verified_readiness_score: float
    total_required_skills: int
    matched_count: int
    gap_count: int
    missing_count: int
    verified_count: int
    self_reported_count: int
    resume_note: str
    items: List[GapSkillItem]
    category_breakdown: List[Dict[str, Any]]
    ai_insight: str


# --- Assessments ---
class AssessmentQuestionOut(BaseModel):
    id: int
    question: str
    options: List[str]


class SkillAssessmentOut(BaseModel):
    id: int
    skill_id: int
    skill_name: str
    title: str
    difficulty: str
    questions: List[AssessmentQuestionOut]


class AssessmentSubmission(BaseModel):
    answers: List[int]  # selected option index per question


class AssessmentQuestionFeedback(BaseModel):
    question_id: int
    selected_index: int
    correct_index: int
    is_correct: bool
    explanation: str


class AssessmentSubmitResult(BaseModel):
    skill_id: int
    skill_name: str
    score: float
    passed: bool
    awarded_proficiency: int
    awarded_proficiency_label: str
    feedback: List[AssessmentQuestionFeedback]


# --- Free Learning Resources ---
class LearningResourceOut(BaseModel):
    id: int
    skill_id: int
    skill_name: str
    title: str
    platform: str
    url: str
    difficulty: str
    resource_type: str
    is_free: bool
    estimated_hours: int
    description: str


# --- Personalized Roadmap ---
class RoadmapItemOut(BaseModel):
    id: int
    skill_id: Optional[int]
    phase_number: int
    phase_title: str
    skill_name: str
    status: str
    priority: str
    current_proficiency: int
    current_proficiency_label: str
    target_proficiency: int
    target_proficiency_label: str
    estimated_hours: int
    why_important: str
    prerequisites: List[str]
    learning_sequence: List[str]
    exercises: List[str]
    mini_projects: List[str]
    assessment_criteria: List[str]
    resources: List[Dict[str, Any]]
    order_index: int


class RoadmapItemUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")


class RoadmapOut(BaseModel):
    id: int
    role_id: int
    role_title: str
    readiness_score: float
    summary: str
    generation_mode: str
    total_estimated_hours: int
    completed_items: int
    total_items: int
    progress_percent: float
    created_at: datetime
    updated_at: datetime
    items: List[RoadmapItemOut]

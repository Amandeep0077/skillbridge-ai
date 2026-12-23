from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.db.types import EmbeddingVector


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    profile: Mapped[Optional["StudentProfile"]] = relationship(
        "StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    student_skills: Mapped[List["StudentSkill"]] = relationship(
        "StudentSkill", back_populates="user", cascade="all, delete-orphan"
    )
    roadmaps: Mapped[List["Roadmap"]] = relationship(
        "Roadmap", back_populates="user", cascade="all, delete-orphan"
    )
    assessment_attempts: Mapped[List["AssessmentAttempt"]] = relationship(
        "AssessmentAttempt", back_populates="user", cascade="all, delete-orphan"
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    education_level: Mapped[str] = mapped_column(String(120), default="Bachelor's Degree")
    college_university: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_academic_year: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    preferred_career_domain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    career_interests: Mapped[List[str]] = mapped_column(JSON, default=list)
    previous_projects: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list)
    experience: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list)
    target_role_ids: Mapped[List[int]] = mapped_column(JSON, default=list)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship("User", back_populates="profile")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    canonical_name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(
        String(80), index=True, nullable=False
    )  # programming_language, framework, database, dev_tool, cloud, domain, soft_skill
    description: Mapped[str] = mapped_column(Text, default="")
    aliases: Mapped[List[str]] = mapped_column(JSON, default=list)
    prerequisites: Mapped[List[str]] = mapped_column(JSON, default=list)
    embedding: Mapped[Optional[List[float]]] = mapped_column(EmbeddingVector(384), nullable=True)

    student_skills: Mapped[List["StudentSkill"]] = relationship(
        "StudentSkill", back_populates="skill", cascade="all, delete-orphan"
    )
    role_requirements: Mapped[List["RoleSkillRequirement"]] = relationship(
        "RoleSkillRequirement", back_populates="skill", cascade="all, delete-orphan"
    )
    resources: Mapped[List["LearningResource"]] = relationship(
        "LearningResource", back_populates="skill", cascade="all, delete-orphan"
    )
    assessments: Mapped[List["SkillAssessment"]] = relationship(
        "SkillAssessment", back_populates="skill", cascade="all, delete-orphan"
    )


class StudentSkill(Base):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_student_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 0=None, 1=Beginner, 2=Intermediate, 3=Advanced
    self_proficiency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    verified_proficiency: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="self_reported", nullable=False
    )  # self_reported | verified | resume_extracted
    assessment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_assessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="student_skills")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="student_skills")


class JobRole(Base):
    __tablename__ = "job_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    experience_expectation: Mapped[str] = mapped_column(String(120), default="0-2 years (Entry / Junior)")
    tools_technologies: Mapped[List[str]] = mapped_column(JSON, default=list)
    soft_skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    industry_sources: Mapped[List[str]] = mapped_column(JSON, default=list)

    skill_requirements: Mapped[List["RoleSkillRequirement"]] = relationship(
        "RoleSkillRequirement", back_populates="role", cascade="all, delete-orphan"
    )
    roadmaps: Mapped[List["Roadmap"]] = relationship(
        "Roadmap", back_populates="role", cascade="all, delete-orphan"
    )


class RoleSkillRequirement(Base):
    __tablename__ = "role_skill_requirements"
    __table_args__ = (UniqueConstraint("role_id", "skill_id", name="uq_role_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tier: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # must_have | important | good_to_have
    required_proficiency: Mapped[int] = mapped_column(Integer, default=2, nullable=False)  # 1..3
    importance_weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    source_consensus_score: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)
    sources: Mapped[List[str]] = mapped_column(JSON, default=list)
    rationale: Mapped[str] = mapped_column(Text, default="")

    role: Mapped["JobRole"] = relationship("JobRole", back_populates="skill_requirements")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="role_requirements")


class SkillAssessment(Base):
    __tablename__ = "skill_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate")
    questions: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list)

    skill: Mapped["Skill"] = relationship("Skill", back_populates="assessments")


class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    awarded_proficiency: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="assessment_attempts")


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Beginner", index=True)
    resource_type: Mapped[str] = mapped_column(String(64), default="Course", index=True)
    is_free: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")

    skill: Mapped["Skill"] = relationship("Skill", back_populates="resources")


class Roadmap(Base):
    __tablename__ = "roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    readiness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    generation_mode: Mapped[str] = mapped_column(String(32), default="ai_hybrid")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship("User", back_populates="roadmaps")
    role: Mapped["JobRole"] = relationship("JobRole", back_populates="roadmaps")
    items: Mapped[List["RoadmapItem"]] = relationship(
        "RoadmapItem",
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapItem.order_index",
    )


class RoadmapItem(Base):
    __tablename__ = "roadmap_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    roadmap_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="SET NULL"), nullable=True
    )
    phase_number: Mapped[int] = mapped_column(Integer, nullable=False)
    phase_title: Mapped[str] = mapped_column(String(200), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False
    )  # pending | in_progress | completed
    priority: Mapped[str] = mapped_column(String(32), default="High", nullable=False)
    current_proficiency: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target_proficiency: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    why_important: Mapped[str] = mapped_column(Text, default="")
    prerequisites: Mapped[List[str]] = mapped_column(JSON, default=list)
    learning_sequence: Mapped[List[str]] = mapped_column(JSON, default=list)
    exercises: Mapped[List[str]] = mapped_column(JSON, default=list)
    mini_projects: Mapped[List[str]] = mapped_column(JSON, default=list)
    assessment_criteria: Mapped[List[str]] = mapped_column(JSON, default=list)
    resources: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    roadmap: Mapped["Roadmap"] = relationship("Roadmap", back_populates="items")

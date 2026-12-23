from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.ai.embeddings import get_embedding_provider
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Skill, SkillAssessment, StudentProfile, StudentSkill, User
from app.schemas.schemas import (
    SkillCatalogOut,
    StudentProfileOut,
    StudentProfileUpdate,
    StudentSkillInput,
    StudentSkillOut,
)
from app.services.constants import proficiency_label
from app.services.industry_engine import resolve_skill_semantically

router = APIRouter(tags=["Profile & Skills"])


def _to_profile_out(user: User, profile: StudentProfile) -> StudentProfileOut:
    return StudentProfileOut(
        id=profile.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        education_level=profile.education_level,
        college_university=profile.college_university,
        graduation_year=profile.graduation_year,
        current_academic_year=profile.current_academic_year,
        preferred_career_domain=profile.preferred_career_domain,
        career_interests=profile.career_interests or [],
        previous_projects=profile.previous_projects or [],
        experience=profile.experience or [],
        target_role_ids=profile.target_role_ids or [],
        bio=profile.bio,
        updated_at=profile.updated_at,
    )


@router.get("/profile", response_model=StudentProfileOut)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _to_profile_out(current_user, profile)


@router.put("/profile", response_model=StudentProfileOut)
def update_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    updatable_fields = [
        "education_level",
        "college_university",
        "graduation_year",
        "current_academic_year",
        "preferred_career_domain",
        "career_interests",
        "previous_projects",
        "experience",
        "target_role_ids",
        "bio",
    ]
    for field in updatable_fields:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(profile)
    db.refresh(current_user)
    return _to_profile_out(current_user, profile)


@router.get("/skills", response_model=List[SkillCatalogOut])
def list_skills_catalog(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Skill)
    if category:
        query = query.filter(Skill.category == category)
    skills = query.order_by(Skill.canonical_name).all()
    if q:
        ql = q.strip().lower()
        skills = [
            s
            for s in skills
            if ql in s.canonical_name.lower()
            or any(ql in a.lower() for a in (s.aliases or []))
        ]
    return [SkillCatalogOut.model_validate(s) for s in skills]


@router.get("/profile/skills", response_model=List[StudentSkillOut])
def list_student_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assessment_skill_ids = {row[0] for row in db.query(SkillAssessment.skill_id).all()}
    rows = (
        db.query(StudentSkill)
        .filter(StudentSkill.user_id == current_user.id)
        .all()
    )
    out: List[StudentSkillOut] = []
    for ss in rows:
        out.append(
            StudentSkillOut(
                id=ss.id,
                skill_id=ss.skill_id,
                canonical_name=ss.skill.canonical_name,
                category=ss.skill.category,
                self_proficiency=ss.self_proficiency,
                self_proficiency_label=proficiency_label(ss.self_proficiency),
                verified_proficiency=ss.verified_proficiency,
                verified_proficiency_label=(
                    proficiency_label(ss.verified_proficiency)
                    if ss.verified_proficiency is not None
                    else None
                ),
                verification_status=ss.verification_status,
                assessment_score=ss.assessment_score,
                notes=ss.notes,
                has_assessment=ss.skill_id in assessment_skill_ids,
            )
        )
    out.sort(key=lambda x: (-x.self_proficiency, x.canonical_name))
    return out


@router.post("/profile/skills", response_model=StudentSkillOut, status_code=status.HTTP_201_CREATED)
def upsert_student_skill(
    payload: StudentSkillInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skill, _, _ = resolve_skill_semantically(db, payload.skill_name, threshold=0.72)
    if not skill:
        # Allow adding custom skills dynamically into the catalog with generated embedding
        clean_name = payload.skill_name.strip()
        slug = "-".join(clean_name.lower().split())[:100]
        embedder = get_embedding_provider()
        skill = Skill(
            canonical_name=clean_name,
            slug=slug,
            category="domain",
            description=f"Student-added technical skill: {clean_name}",
            aliases=[],
            prerequisites=[],
            embedding=embedder.embed(clean_name),
        )
        db.add(skill)
        db.flush()

    existing = (
        db.query(StudentSkill)
        .filter(StudentSkill.user_id == current_user.id, StudentSkill.skill_id == skill.id)
        .first()
    )
    if existing:
        existing.self_proficiency = payload.self_proficiency
        if payload.notes is not None:
            existing.notes = payload.notes
        # Preserve verified status unless user resets proficiency to 0
        if payload.self_proficiency == 0:
            existing.verification_status = "self_reported"
            existing.verified_proficiency = None
        ss = existing
    else:
        ss = StudentSkill(
            user_id=current_user.id,
            skill_id=skill.id,
            self_proficiency=payload.self_proficiency,
            verification_status="self_reported"
            if payload.verification_status not in ("self_reported", "resume_extracted")
            else payload.verification_status,
            notes=payload.notes,
        )
        db.add(ss)

    db.commit()
    db.refresh(ss)

    has_assess = (
        db.query(SkillAssessment).filter(SkillAssessment.skill_id == skill.id).first() is not None
    )
    return StudentSkillOut(
        id=ss.id,
        skill_id=ss.skill_id,
        canonical_name=skill.canonical_name,
        category=skill.category,
        self_proficiency=ss.self_proficiency,
        self_proficiency_label=proficiency_label(ss.self_proficiency),
        verified_proficiency=ss.verified_proficiency,
        verified_proficiency_label=(
            proficiency_label(ss.verified_proficiency)
            if ss.verified_proficiency is not None
            else None
        ),
        verification_status=ss.verification_status,
        assessment_score=ss.assessment_score,
        notes=ss.notes,
        has_assessment=has_assess,
    )


@router.delete("/profile/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student_skill(
    skill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(StudentSkill)
        .filter(StudentSkill.user_id == current_user.id, StudentSkill.skill_id == skill_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Skill not found in student profile.")
    db.delete(row)
    db.commit()

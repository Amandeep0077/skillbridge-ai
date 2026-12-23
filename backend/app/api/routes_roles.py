from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import JobRole
from app.schemas.schemas import (
    JDAnalysisRequest,
    JDAnalysisResponse,
    JobRoleDetail,
    JobRoleSummary,
    RoleRequirementOut,
)
from app.services.constants import proficiency_label
from app.services.industry_engine import (
    analyze_job_description,
    get_ai_suggested_skills_for_role,
)

router = APIRouter(tags=["Target Job Roles & Industry Engine"])


@router.get("/roles", response_model=List[JobRoleSummary])
def list_roles(
    q: Optional[str] = Query(default=None),
    domain: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(JobRole)
    if domain:
        query = query.filter(JobRole.domain == domain)
    roles = query.order_by(JobRole.title).all()

    if q:
        ql = q.strip().lower()
        roles = [
            r
            for r in roles
            if ql in r.title.lower()
            or ql in r.domain.lower()
            or ql in r.description.lower()
            or any(ql in req.skill.canonical_name.lower() for req in r.skill_requirements)
        ]

    summaries: List[JobRoleSummary] = []
    for r in roles:
        reqs = r.skill_requirements
        summaries.append(
            JobRoleSummary(
                id=r.id,
                title=r.title,
                slug=r.slug,
                domain=r.domain,
                description=r.description,
                experience_expectation=r.experience_expectation,
                must_have_count=sum(1 for x in reqs if x.tier == "must_have"),
                important_count=sum(1 for x in reqs if x.tier == "important"),
                good_to_have_count=sum(1 for x in reqs if x.tier == "good_to_have"),
            )
        )
    return summaries


@router.get("/roles/{role_id}", response_model=JobRoleDetail)
def get_role_detail(role_id: int, db: Session = Depends(get_db)):
    role = db.query(JobRole).filter(JobRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Job role not found.")

    tier_order = {"must_have": 0, "important": 1, "good_to_have": 2}
    reqs_sorted = sorted(
        role.skill_requirements,
        key=lambda x: (tier_order.get(x.tier, 3), -x.importance_weight),
    )

    req_outs = [
        RoleRequirementOut(
            skill_id=req.skill_id,
            skill_name=req.skill.canonical_name,
            category=req.skill.category,
            tier=req.tier,
            required_proficiency=req.required_proficiency,
            required_proficiency_label=proficiency_label(req.required_proficiency),
            importance_weight=req.importance_weight,
            source_consensus_score=req.source_consensus_score,
            sources=req.sources or [],
            rationale=req.rationale,
        )
        for req in reqs_sorted
    ]

    ai_suggestions = get_ai_suggested_skills_for_role(db, role)

    return JobRoleDetail(
        id=role.id,
        title=role.title,
        slug=role.slug,
        domain=role.domain,
        description=role.description,
        experience_expectation=role.experience_expectation,
        must_have_count=sum(1 for x in reqs_sorted if x.tier == "must_have"),
        important_count=sum(1 for x in reqs_sorted if x.tier == "important"),
        good_to_have_count=sum(1 for x in reqs_sorted if x.tier == "good_to_have"),
        tools_technologies=role.tools_technologies or [],
        soft_skills=role.soft_skills or [],
        industry_sources=role.industry_sources or [],
        requirements=req_outs,
        ai_suggested_skills=ai_suggestions,
    )


@router.post("/industry/analyze-jd", response_model=JDAnalysisResponse)
def analyze_jd_endpoint(payload: JDAnalysisRequest, db: Session = Depends(get_db)):
    return analyze_job_description(
        db=db,
        job_description=payload.job_description,
        target_role_id=payload.target_role_id,
    )

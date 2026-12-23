import logging
from sqlalchemy.orm import Session

from app.ai.embeddings import get_embedding_provider
from app.core.security import get_password_hash
from app.data.seed_data import (
    JOB_ROLES_CATALOG,
    LEARNING_RESOURCES_CATALOG,
    SKILL_ASSESSMENTS_CATALOG,
    SKILLS_CATALOG,
)
from app.models.models import (
    JobRole,
    LearningResource,
    RoleSkillRequirement,
    Skill,
    SkillAssessment,
    StudentProfile,
    StudentSkill,
    User,
)

logger = logging.getLogger(__name__)


def seed_database(db: Session, create_demo_user: bool = True) -> None:
    """Idempotently populate skills, job roles, industry requirements, resources, and assessments."""
    embedder = get_embedding_provider()

    # 1. Seed Skills + Embeddings
    skills_by_name: dict[str, Skill] = {}
    existing_skills = {s.canonical_name: s for s in db.query(Skill).all()}

    for item in SKILLS_CATALOG:
        name = item["canonical_name"]
        if name in existing_skills:
            skill_obj = existing_skills[name]
            if skill_obj.embedding is None:
                text_for_vec = f"{name} {item['category']} {' '.join(item['aliases'])} {item['description']}"
                skill_obj.embedding = embedder.embed(text_for_vec)
        else:
            text_for_vec = f"{name} {item['category']} {' '.join(item['aliases'])} {item['description']}"
            skill_obj = Skill(
                canonical_name=name,
                slug=item["slug"],
                category=item["category"],
                description=item["description"],
                aliases=item["aliases"],
                prerequisites=item["prerequisites"],
                embedding=embedder.embed(text_for_vec),
            )
            db.add(skill_obj)
            db.flush()
        skills_by_name[name] = skill_obj

    # 2. Seed Job Roles + Requirements
    existing_roles = {r.slug: r for r in db.query(JobRole).all()}
    for role_data in JOB_ROLES_CATALOG:
        role_obj = existing_roles.get(role_data["slug"])
        if not role_obj:
            role_obj = JobRole(
                title=role_data["title"],
                slug=role_data["slug"],
                domain=role_data["domain"],
                description=role_data["description"],
                experience_expectation=role_data["experience_expectation"],
                tools_technologies=role_data["tools_technologies"],
                soft_skills=role_data["soft_skills"],
                industry_sources=role_data["industry_sources"],
            )
            db.add(role_obj)
            db.flush()

            for req in role_data["requirements"]:
                (
                    skill_name,
                    tier,
                    req_prof,
                    weight,
                    consensus,
                    sources,
                    rationale,
                ) = req
                skill_obj = skills_by_name.get(skill_name)
                if not skill_obj:
                    continue
                db.add(
                    RoleSkillRequirement(
                        role_id=role_obj.id,
                        skill_id=skill_obj.id,
                        tier=tier,
                        required_proficiency=req_prof,
                        importance_weight=weight,
                        source_consensus_score=consensus,
                        sources=sources,
                        rationale=rationale,
                    )
                )

    # 3. Seed Free Learning Resources
    if db.query(LearningResource).count() == 0:
        for res in LEARNING_RESOURCES_CATALOG:
            skill_obj = skills_by_name.get(res["skill"])
            if not skill_obj:
                continue
            db.add(
                LearningResource(
                    skill_id=skill_obj.id,
                    title=res["title"],
                    platform=res["platform"],
                    url=res["url"],
                    difficulty=res["difficulty"],
                    resource_type=res["resource_type"],
                    is_free=True,
                    estimated_hours=res["estimated_hours"],
                    description=res["description"],
                )
            )

    # 4. Seed Skill Assessments
    if db.query(SkillAssessment).count() == 0:
        for assess in SKILL_ASSESSMENTS_CATALOG:
            skill_obj = skills_by_name.get(assess["skill"])
            if not skill_obj:
                continue
            db.add(
                SkillAssessment(
                    skill_id=skill_obj.id,
                    title=assess["title"],
                    difficulty=assess["difficulty"],
                    questions=assess["questions"],
                )
            )

    # 5. Seed a Demo Student Profile for instant testing
    if create_demo_user and not db.query(User).filter(User.email == "alex.student@skillbridge.ai").first():
        backend_role = db.query(JobRole).filter(JobRole.slug == "backend-developer").first()
        ai_role = db.query(JobRole).filter(JobRole.slug == "ai-engineer").first()
        target_ids = [r.id for r in [backend_role, ai_role] if r is not None]

        demo_user = User(
            email="alex.student@skillbridge.ai",
            full_name="Alex Rivera",
            hashed_password=get_password_hash("Student123!"),
            is_active=True,
        )
        db.add(demo_user)
        db.flush()

        db.add(
            StudentProfile(
                user_id=demo_user.id,
                education_level="Bachelor's in Computer Science",
                college_university="State Institute of Technology",
                graduation_year=2027,
                current_academic_year="3rd Year (Junior)",
                preferred_career_domain="Backend & AI Engineering",
                career_interests=["Distributed Systems", "APIs", "Open-Source LLMs"],
                previous_projects=[
                    {
                        "title": "Campus Notes Sharing Portal",
                        "tech_stack": ["Python", "SQL", "HTML & CSS"],
                        "description": "Built a basic CRUD web app for classmates to share study notes.",
                    }
                ],
                experience=[
                    {
                        "role": "Software Intern",
                        "organization": "Local EdTech Lab",
                        "duration": "2 months",
                        "highlights": "Wrote Python scripts to clean CSV datasets and fixed Git merge issues.",
                    }
                ],
                target_role_ids=target_ids,
                bio="CS junior aiming to transition from basic scripting into production Backend & AI Engineering.",
            )
        )

        # Match the prompt's exact illustrative scenario for Backend Developer!
        starter_skills = [
            ("Python", 2, "self_reported"),
            ("SQL", 1, "self_reported"),
            ("Git & GitHub", 2, "verified"),
            ("REST APIs", 1, "self_reported"),
            ("HTML & CSS", 2, "self_reported"),
        ]
        for s_name, prof, v_status in starter_skills:
            s_obj = skills_by_name.get(s_name)
            if s_obj:
                db.add(
                    StudentSkill(
                        user_id=demo_user.id,
                        skill_id=s_obj.id,
                        self_proficiency=prof,
                        verified_proficiency=prof if v_status == "verified" else None,
                        verification_status=v_status,
                        assessment_score=90.0 if v_status == "verified" else None,
                    )
                )

    db.commit()
    logger.info("Database seed completed successfully.")

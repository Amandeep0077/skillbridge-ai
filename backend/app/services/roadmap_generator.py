from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.ai.llm_provider import get_llm_provider
from app.models.models import (
    JobRole,
    LearningResource,
    Roadmap,
    RoadmapItem,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.schemas import GapSkillItem
from app.services.gap_analyzer import analyze_skill_gap

# Tailored practical exercises, mini-projects, and assessment criteria per skill domain/name
SKILL_BLUEPRINTS: Dict[str, Dict[str, Any]] = {
    "Python": {
        "exercises": [
            "Refactor a procedural script into typed classes with dataclasses and pytest tests.",
            "Implement an async file/HTTP fetcher using asyncio and httpx.",
        ],
        "mini_projects": [
            "Build a CLI Task & Expense Tracker with JSON/SQLite persistence and unit tests.",
        ],
        "assessment_criteria": [
            "Uses type hints, context managers, and virtual environments cleanly",
            "Passes 80%+ unit test coverage with pytest",
        ],
    },
    "FastAPI": {
        "exercises": [
            "Create CRUD endpoints with Pydantic v2 validation and dependency injection.",
            "Add OpenAPI response models, custom exception handlers, and pagination.",
        ],
        "mini_projects": [
            "Build a RESTful Bookstore or Job Tracker API with FastAPI + SQLAlchemy.",
        ],
        "assessment_criteria": [
            "Swagger /docs renders clean schemas and proper HTTP status codes",
            "All endpoints validated by FastAPI TestClient integration tests",
        ],
    },
    "SQL": {
        "exercises": [
            "Write 10 analytical queries using INNER/LEFT JOINs, CTEs, and window functions.",
            "Analyze a slow query using EXPLAIN ANALYZE and add a composite index.",
        ],
        "mini_projects": [
            "Design a normalized E-Commerce schema (orders, items, users) and reporting queries.",
        ],
        "assessment_criteria": [
            "Zero N+1 or Cartesian product mistakes",
            "Accurately uses GROUP BY, HAVING, and foreign key constraints",
        ],
    },
    "PostgreSQL": {
        "exercises": [
            "Set up Alembic migrations, transactions, and JSONB indexing in PostgreSQL.",
            "Enable pgvector and run a cosine similarity query on sample embeddings.",
        ],
        "mini_projects": [
            "Migrate a local SQLite backend to PostgreSQL with connection pooling and indexes.",
        ],
        "assessment_criteria": [
            "Schema migrations run idempotently up and down",
            "Proper indexes verified via query plans",
        ],
    },
    "REST APIs": {
        "exercises": [
            "Design an OpenAPI 3.1 contract with consistent resource naming and error payloads.",
            "Implement cursor pagination, filtering, and idempotent PUT/DELETE handlers.",
        ],
        "mini_projects": [
            "Build a versioned `/api/v1` service documented with Postman/OpenAPI examples.",
        ],
        "assessment_criteria": [
            "Correct HTTP verbs and status codes (201, 400, 401, 404, 422)",
            "Stateless request handling and clear validation errors",
        ],
    },
    "Authentication & Security": {
        "exercises": [
            "Implement bcrypt password hashing and JWT access token issuance/verification.",
            "Audit an API against the OWASP API Security Top 10 checklist.",
        ],
        "mini_projects": [
            "Develop a Role-Based Access Control (RBAC) auth microservice with protected routes.",
        ],
        "assessment_criteria": [
            "No plaintext passwords or hardcoded secrets",
            "Protected endpoints reject expired or tampered JWTs with 401",
        ],
    },
    "Docker": {
        "exercises": [
            "Write a multi-stage Dockerfile optimizing layer caching and image size.",
            "Orchestrate API + PostgreSQL + Frontend services in a docker-compose.yml.",
        ],
        "mini_projects": [
            "Containerize a full-stack app with healthchecks and `.env` configuration.",
        ],
        "assessment_criteria": [
            "App starts cleanly via `docker compose up --build`",
            "Non-root container user and minimal `.dockerignore`",
        ],
    },
    "Git & GitHub": {
        "exercises": [
            "Practice feature branching, interactive rebase, and resolving a merge conflict.",
            "Open a Pull Request with a clean commit history and GitHub Actions check.",
        ],
        "mini_projects": [
            "Set up a repository template with branch protection, PR template, and CI workflow.",
        ],
        "assessment_criteria": [
            "Zero committed secrets or build artifacts",
            "Clean atomic commits and meaningful PR descriptions",
        ],
    },
    "React": {
        "exercises": [
            "Build reusable accessible components with custom hooks and TanStack Query.",
            "Implement protected routes and optimistic UI updates.",
        ],
        "mini_projects": [
            "Build an interactive Analytics Dashboard consuming a live REST API.",
        ],
        "assessment_criteria": [
            "No direct state mutation or stale closure bugs",
            "Graceful loading, empty, and error UI states",
        ],
    },
    "Machine Learning": {
        "exercises": [
            "Build a Scikit-learn Pipeline preventing data leakage with ColumnTransformer.",
            "Compare Logistic Regression, Random Forest, and Gradient Boosting via k-fold CV.",
        ],
        "mini_projects": [
            "Create an end-to-end Churn or Credit Risk Predictor with precision-recall analysis.",
        ],
        "assessment_criteria": [
            "Preprocessing fit strictly on training folds",
            "Evaluated using domain-appropriate metrics beyond raw accuracy",
        ],
    },
    "LLM Engineering & RAG": {
        "exercises": [
            "Chunk documents, compute Hugging Face embeddings, and store them in pgvector.",
            "Connect a local Ollama model (Llama/Qwen) to answer grounded questions with citations.",
        ],
        "mini_projects": [
            "Build a Local Open-Source Document Q&A Assistant using FastAPI, pgvector, and Ollama.",
        ],
        "assessment_criteria": [
            "Answers cite retrieved source chunks accurately",
            "Clean LLM provider abstraction allowing model swapping",
        ],
    },
}


def _phase_for_item(item: GapSkillItem) -> tuple[int, str]:
    cat = item.category
    name = item.skill_name
    if cat == "programming_language" or name in (
        "Data Structures & Algorithms",
        "Object-Oriented Programming",
        "Statistics & Probability",
        "Networking & TCP/IP",
        "HTML & CSS",
    ):
        return 1, "Phase 1: Strengthen Core Foundations"
    if cat == "framework" or name in (
        "REST APIs",
        "Authentication & Security",
        "Machine Learning",
        "Deep Learning",
        "LLM Engineering & RAG",
        "Cybersecurity & OWASP",
        "Data Visualization",
    ):
        return 2, "Phase 2: Core Role Frameworks & Domain Skills"
    if cat == "database":
        return 3, "Phase 3: Database & Data Layer Mastery"
    return 4, "Phase 4: Engineering Tools, Cloud & Production Readiness"


def _default_blueprint(skill_name: str, role_title: str) -> Dict[str, Any]:
    if skill_name in SKILL_BLUEPRINTS:
        return SKILL_BLUEPRINTS[skill_name]
    return {
        "exercises": [
            f"Complete hands-on official tutorials and 3 targeted labs in {skill_name}.",
            f"Document key patterns and common pitfalls of {skill_name} for {role_title} workflows.",
        ],
        "mini_projects": [
            f"Integrate {skill_name} into a focused portfolio mini-project aligned with {role_title}.",
        ],
        "assessment_criteria": [
            f"Can explain core concepts and debug common {skill_name} issues independently",
            f"Demonstrates practical {skill_name} usage in a GitHub repository",
        ],
    }


def generate_personalized_roadmap(db: Session, user: User, role_id: int) -> Roadmap:
    """
    Generate a dynamic, personalized phased roadmap based on the student's actual skill gaps.
    Mastered skills are skipped; remaining gaps are ordered by phase, prerequisites, and priority.
    """
    role = db.query(JobRole).filter(JobRole.id == role_id).first()
    if not role:
        raise ValueError("Target job role not found.")

    gap_report = analyze_skill_gap(db, user, role_id)
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()

    # Keep only Missing or Gap skills (personalized — never give everyone the exact same plan!)
    actionable_gaps = [item for item in gap_report.items if item.status in ("Missing", "Gap")]

    # Remove older roadmap for this user + role to keep active roadmap clean
    db.query(Roadmap).filter(Roadmap.user_id == user.id, Roadmap.role_id == role_id).delete()
    db.flush()

    skills_by_id = {s.id: s for s in db.query(Skill).all()}
    llm = get_llm_provider()
    gen_mode = "ollama_ai" if (llm.is_available() and llm.provider_name == "ollama") else "ai_hybrid"

    academic_ctx = ""
    if profile and profile.current_academic_year:
        academic_ctx = f" Tailored for {profile.current_academic_year} timeline."

    summary = (
        f"Personalized {role.title} roadmap for {user.full_name} targeting {len(actionable_gaps)} "
        f"skill gaps (current readiness: {gap_report.overall_readiness_score}%).{academic_ctx}"
    )
    if gen_mode == "ollama_ai" and actionable_gaps:
        gap_names = [g.skill_name for g in actionable_gaps[:6]]
        ai_sum = llm.generate_text(
            f"Write a concise 2-sentence personalized study strategy for {user.full_name} "
            f"({profile.current_academic_year if profile else 'student'}) pursuing {role.title}. "
            f"Readiness is {gap_report.overall_readiness_score}%. Priority gaps: {gap_names}."
        )
        if ai_sum:
            summary = ai_sum

    roadmap = Roadmap(
        user_id=user.id,
        role_id=role_id,
        readiness_score=gap_report.overall_readiness_score,
        summary=summary,
        generation_mode=gen_mode,
    )
    db.add(roadmap)
    db.flush()

    # Sort actionable gaps by phase -> priority -> prerequisite depth
    priority_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    enriched_entries: List[tuple[int, int, int, GapSkillItem]] = []
    for item in actionable_gaps:
        phase_num, _ = _phase_for_item(item)
        skill_obj = skills_by_id.get(item.skill_id)
        prereq_count = len(skill_obj.prerequisites or []) if skill_obj else 0
        enriched_entries.append(
            (phase_num, priority_rank.get(item.priority, 4), prereq_count, item)
        )
    enriched_entries.sort(key=lambda x: (x[0], x[1], x[2]))

    order_idx = 1
    for phase_num, _, _, item in enriched_entries:
        _, phase_title = _phase_for_item(item)
        skill_obj = skills_by_id.get(item.skill_id)
        prereqs = list(skill_obj.prerequisites or []) if skill_obj else []
        blueprint = _default_blueprint(item.skill_name, role.title)

        # Fetch up to 3 free resources for this skill
        res_rows = (
            db.query(LearningResource)
            .filter(LearningResource.skill_id == item.skill_id, LearningResource.is_free.is_(True))
            .limit(3)
            .all()
        )
        resources_json = [
            {
                "id": r.id,
                "title": r.title,
                "platform": r.platform,
                "url": r.url,
                "difficulty": r.difficulty,
                "resource_type": r.resource_type,
                "estimated_hours": r.estimated_hours,
            }
            for r in res_rows
        ]

        # Scale estimated hours by gap magnitude (Beginner->Intermediate vs None->Advanced)
        est_hours = max(6, item.gap_magnitude * 10 + (4 if item.tier == "must_have" else 0))

        sequence = [
            f"1. Review prerequisites ({', '.join(prereqs) if prereqs else 'No hard prerequisites'}).",
            f"2. Study core {item.skill_name} concepts using the recommended free resource.",
            f"3. Complete practical exercises and build the {item.skill_name} mini-project.",
            f"4. Pass the SkillBridge {item.skill_name} verification quiz to mark Verified.",
        ]

        db.add(
            RoadmapItem(
                roadmap_id=roadmap.id,
                skill_id=item.skill_id,
                phase_number=phase_num,
                phase_title=phase_title,
                skill_name=item.skill_name,
                status="pending",
                priority=item.priority,
                current_proficiency=item.student_level,
                target_proficiency=item.required_level,
                estimated_hours=est_hours,
                why_important=item.why_required,
                prerequisites=prereqs,
                learning_sequence=sequence,
                exercises=blueprint["exercises"],
                mini_projects=blueprint["mini_projects"],
                assessment_criteria=blueprint["assessment_criteria"],
                resources=resources_json,
                order_index=order_idx,
            )
        )
        order_idx += 1

    # Always append Phase 5: Practical Capstone Projects tailored to the role & student gaps
    capstone_exercises = [
        f"Combine your newly learned skills into an end-to-end {role.title} repository.",
        "Write a clear architecture README, setup instructions, and automated tests.",
    ]
    capstone_projects = [
        f"Build & deploy a production-ready {role.title} Capstone Project featuring authentication, persistence, and CI tests.",
        f"Publish a technical walkthrough post explaining design trade-offs for your {role.title} project.",
    ]
    db.add(
        RoadmapItem(
            roadmap_id=roadmap.id,
            skill_id=None,
            phase_number=5,
            phase_title="Phase 5: Practical Capstone Projects & Career Readiness",
            skill_name=f"{role.title} Capstone Portfolio",
            status="pending",
            priority="High",
            current_proficiency=0,
            target_proficiency=3,
            estimated_hours=24,
            why_important=f"Employers hire {role.title} candidates who prove practical integration across tools in deployed projects.",
            prerequisites=[g.skill_name for g in actionable_gaps[:4]],
            learning_sequence=[
                "1. Scope a real-world problem matching your target domain.",
                "2. Implement core features iteratively with Git feature branches & tests.",
                "3. Containerize/deploy using free hosting tiers and document live demos.",
            ],
            exercises=capstone_exercises,
            mini_projects=capstone_projects,
            assessment_criteria=[
                "Public GitHub repository with clean structure and automated tests",
                "Working live demo or reproducible Docker Compose setup",
            ],
            resources=[],
            order_index=order_idx,
        )
    )

    db.commit()
    db.refresh(roadmap)
    return roadmap


def update_roadmap_item_status(
    db: Session, user: User, item_id: int, new_status: str
) -> Roadmap:
    """
    Update a roadmap item's progress status and continuously update the student's
    skill progress and career readiness score.
    """
    item = (
        db.query(RoadmapItem)
        .join(Roadmap, RoadmapItem.roadmap_id == Roadmap.id)
        .filter(RoadmapItem.id == item_id, Roadmap.user_id == user.id)
        .first()
    )
    if not item:
        raise ValueError("Roadmap item not found.")

    item.status = new_status
    roadmap = item.roadmap

    # If completed and tied to a skill, advance student's self-assessed proficiency toward target
    if new_status == "completed" and item.skill_id is not None:
        ss = (
            db.query(StudentSkill)
            .filter(StudentSkill.user_id == user.id, StudentSkill.skill_id == item.skill_id)
            .first()
        )
        if ss is None:
            ss = StudentSkill(
                user_id=user.id,
                skill_id=item.skill_id,
                self_proficiency=item.target_proficiency,
                verification_status="self_reported",
                notes="Learned via SkillBridge Personalized Roadmap (take quiz to verify).",
            )
            db.add(ss)
        elif ss.self_proficiency < item.target_proficiency:
            ss.self_proficiency = item.target_proficiency
        db.flush()

    # Recompute readiness dynamically
    gap_report = analyze_skill_gap(db, user, roadmap.role_id)
    roadmap.readiness_score = gap_report.overall_readiness_score
    db.commit()
    db.refresh(roadmap)
    return roadmap

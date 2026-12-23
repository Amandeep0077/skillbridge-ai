import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.ai.embeddings import cosine_similarity, get_embedding_provider
from app.ai.llm_provider import get_llm_provider
from app.models.models import JobRole, RoleSkillRequirement, Skill
from app.schemas.schemas import ExtractedSkillConsensus, JDAnalysisResponse


def resolve_skill_semantically(
    db: Session, query_text: str, threshold: float = 0.58
) -> Tuple[Optional[Skill], float, str]:
    """
    Resolve an arbitrary skill phrase (e.g., 'Postgres', 'ReactJS', 'RESTful API')
    to a canonical Skill using exact, alias, and semantic vector matching.
    Returns (Skill | None, similarity_score, match_method).
    """
    cleaned = query_text.strip().lower()
    if not cleaned:
        return None, 0.0, "missing"

    skills = db.query(Skill).all()
    # 1. Exact canonical or alias match
    for skill in skills:
        if skill.canonical_name.lower() == cleaned or skill.slug == cleaned:
            return skill, 1.0, "exact"
        aliases = [a.lower() for a in (skill.aliases or [])]
        if cleaned in aliases:
            return skill, 0.98, "exact"

    # 2. Semantic embedding similarity (uses pgvector distance on Postgres when available,
    #    and consistent cosine similarity across all dialects)
    embedder = get_embedding_provider()
    query_vec = embedder.embed(cleaned)

    best_skill: Optional[Skill] = None
    best_score = 0.0

    if db.bind and db.bind.dialect.name == "postgresql":
        try:
            # Native pgvector cosine distance query
            distance_expr = Skill.embedding.cosine_distance(query_vec)
            row = (
                db.query(Skill, (1.0 - distance_expr).label("sim"))
                .filter(Skill.embedding.isnot(None))
                .order_by(distance_expr)
                .first()
            )
            if row:
                best_skill, best_score = row[0], float(row[1])
        except Exception:
            best_skill = None

    if best_skill is None:
        for skill in skills:
            vec = skill.embedding
            if not vec:
                vec = embedder.embed(
                    f"{skill.canonical_name} {' '.join(skill.aliases or [])} {skill.description}"
                )
            score = cosine_similarity(query_vec, vec)
            if score > best_score:
                best_score = score
                best_skill = skill

    if best_skill is not None and best_score >= threshold:
        return best_skill, round(best_score, 3), "semantic"

    return None, round(best_score, 3), "missing"


def get_ai_suggested_skills_for_role(db: Session, role: JobRole) -> List[str]:
    """Suggest adjacent/emerging skills for a role via open-source LLM or domain fallback."""
    existing_names = {req.skill.canonical_name for req in role.skill_requirements}
    llm = get_llm_provider()

    if llm.is_available() and llm.provider_name == "ollama":
        prompt = (
            f"For the job role '{role.title}' in '{role.domain}', existing required skills are: "
            f"{', '.join(sorted(existing_names))}. "
            "Suggest 4 complementary emerging or practical industry skills/tools students should also consider. "
            'Return JSON: {"suggestions": ["skill1", "skill2", "skill3", "skill4"]}.'
        )
        data = llm.generate_json(prompt)
        if data and isinstance(data.get("suggestions"), list):
            cleaned = [str(s).strip() for s in data["suggestions"] if str(s).strip()]
            if cleaned:
                return cleaned[:5]

    # Deterministic domain-aware complementary suggestions
    domain_suggestions: Dict[str, List[str]] = {
        "Software Engineering": ["OpenAPI / Swagger", "Redis Caching", "Observability & Logging", "Clean Architecture"],
        "Web Development": ["Web Accessibility (WCAG)", "GraphQL / tRPC", "Performance Profiling (Lighthouse)", "Playwright E2E Testing"],
        "Data & Analytics": ["dbt (Data Build Tool)", "Apache Airflow Basics", "A/B Experimentation", "Data Storytelling"],
        "Data & AI": ["Weights & Biases / MLflow", "Vector Indexing (pgvector / FAISS)", "Model Quantization (GGUF)", "Evaluation Harnesses"],
        "Cloud & Infrastructure": ["OpenTelemetry", "ArgoCD (GitOps)", "FinOps Cost Optimization", "Cloud IAM Hardening"],
        "Security": ["Threat Modeling (STRIDE)", "Container Security (Trivy)", "IAM Policy Auditing", "Python Incident Automation"],
    }
    return domain_suggestions.get(
        role.domain, ["System Design", "Automated Testing", "Technical Documentation", "Linux CLI"]
    )


def analyze_job_description(
    db: Session, job_description: str, target_role_id: Optional[int] = None
) -> JDAnalysisResponse:
    """
    Extract and normalize skills from a pasted job description, then cross-check against
    curated multi-source industry requirements so single noisy JDs don't masquerade as standards.
    """
    text_lower = job_description.lower()
    all_skills = db.query(Skill).all()
    role_req_map: Dict[int, RoleSkillRequirement] = {}
    role_title = None

    if target_role_id:
        role = db.query(JobRole).filter(JobRole.id == target_role_id).first()
        if role:
            role_title = role.title
            role_req_map = {r.skill_id: r for r in role.skill_requirements}

    llm = get_llm_provider()
    llm_candidates: List[str] = []
    if llm.is_available() and llm.provider_name == "ollama":
        prompt = (
            "Extract all technical skills, frameworks, databases, cloud platforms, and tools "
            "from the following job description. Return JSON: {\"skills\": [\"...\"]}.\n\n"
            f"{job_description[:3000]}"
        )
        res = llm.generate_json(prompt)
        if res and isinstance(res.get("skills"), list):
            llm_candidates = [str(s).strip() for s in res["skills"] if str(s).strip()]

    matched_skills: Dict[int, Tuple[Skill, float]] = {}

    # Direct & alias scan across JD text
    for skill in all_skills:
        terms = [skill.canonical_name.lower()] + [a.lower() for a in (skill.aliases or [])]
        for term in terms:
            if len(term) <= 2:
                pattern = rf"\b{re.escape(term)}\b"
                found = re.search(pattern, text_lower) is not None
            else:
                pattern = rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])"
                found = re.search(pattern, text_lower) is not None
            if found:
                matched_skills[skill.id] = (skill, 0.95)
                break

    # Resolve any additional LLM-extracted phrases semantically
    for phrase in llm_candidates:
        resolved, score, _ = resolve_skill_semantically(db, phrase, threshold=0.60)
        if resolved and resolved.id not in matched_skills:
            matched_skills[resolved.id] = (resolved, score)

    # Also compute overall industry role consensus comparison
    extracted: List[ExtractedSkillConsensus] = []
    for skill_id, (skill, conf) in matched_skills.items():
        req = role_req_map.get(skill_id)
        if req:
            tier = req.tier
            in_consensus = True
            note = (
                f"Confirmed across {', '.join(req.sources or ['Industry Consensus'])} "
                f"({int(req.source_consensus_score * 100)}% consensus)."
            )
        else:
            # Check how common this skill is across all roles
            role_count = db.query(RoleSkillRequirement).filter(
                RoleSkillRequirement.skill_id == skill_id
            ).count()
            if role_count >= 3:
                tier = "important"
                in_consensus = True
                note = f"Broadly valued across {role_count} industry roles, though optional for this specific posting."
            else:
                tier = "good_to_have"
                in_consensus = False
                note = "Mentioned in this posting, but lower cross-industry consensus — treat as secondary/optional."

        extracted.append(
            ExtractedSkillConsensus(
                skill_name=skill.canonical_name,
                category=skill.category,
                match_confidence=round(conf, 2),
                industry_tier=tier,
                in_industry_consensus=in_consensus,
                note=note,
            )
        )

    tier_order = {"must_have": 0, "important": 1, "good_to_have": 2}
    extracted.sort(key=lambda x: (tier_order.get(x.industry_tier, 3), -x.match_confidence))

    must_count = sum(1 for e in extracted if e.industry_tier == "must_have")
    optional_count = sum(1 for e in extracted if not e.in_industry_consensus)
    role_ctx = f" against {role_title} standards" if role_title else " against multi-source industry frameworks"

    summary = (
        f"Normalized {len(extracted)} skills from the job description{role_ctx}: "
        f"{must_count} core Must-Have consensus skills and {optional_count} posting-specific/optional items "
        f"filtered from absolute requirements."
    )

    return JDAnalysisResponse(
        extracted_skills=extracted,
        consensus_summary=summary,
        llm_provider_used=llm.provider_name,
    )

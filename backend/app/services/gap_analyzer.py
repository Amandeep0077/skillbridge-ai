from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.ai.embeddings import cosine_similarity, get_embedding_provider
from app.ai.llm_provider import get_llm_provider
from app.models.models import (
    JobRole,
    Skill,
    SkillAssessment,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.schemas import GapAnalysisResponse, GapSkillItem
from app.services.constants import TIER_WEIGHT, proficiency_label


def _compute_priority(tier: str, gap: int, student_level: int) -> str:
    if gap <= 0:
        return "Mastered"
    if tier == "must_have" and student_level == 0:
        return "Critical"
    if tier == "must_have" or gap >= 2:
        return "High"
    if tier == "important":
        return "Medium"
    return "Low"


def analyze_skill_gap(
    db: Session, user: User, role_id: int
) -> GapAnalysisResponse:
    """
    Perform semantic skill gap analysis between a student's skills and a target role.
    Explicitly distinguishes verified skills from self-reported skills and never treats
    unassessed project/resume mentions as proven mastery.
    """
    role = db.query(JobRole).filter(JobRole.id == role_id).first()
    if not role:
        raise ValueError("Target job role not found.")

    embedder = get_embedding_provider()
    student_skills: List[StudentSkill] = (
        db.query(StudentSkill).filter(StudentSkill.user_id == user.id).all()
    )
    student_skill_by_id: Dict[int, StudentSkill] = {ss.skill_id: ss for ss in student_skills}
    assessment_skill_ids = {row[0] for row in db.query(SkillAssessment.skill_id).all()}

    # Inspect profile projects/experience for unverified mentions
    profile: Optional[StudentProfile] = (
        db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    )
    mentioned_tokens_text = ""
    if profile:
        proj_texts = [
            f"{p.get('title', '')} {' '.join(p.get('tech_stack', []))} {p.get('description', '')}"
            for p in (profile.previous_projects or [])
        ]
        exp_texts = [
            f"{e.get('role', '')} {e.get('highlights', '')}"
            for e in (profile.experience or [])
        ]
        mentioned_tokens_text = " ".join(proj_texts + exp_texts).lower()

    items: List[GapSkillItem] = []
    unverified_project_mentions: List[str] = []

    total_weight = 0.0
    earned_weight = 0.0
    verified_earned_weight = 0.0

    matched_count = 0
    gap_count = 0
    missing_count = 0
    verified_count = 0
    self_reported_count = 0

    cat_stats: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {"earned": 0.0, "total": 0.0, "count": 0}
    )

    tier_order = {"must_have": 0, "important": 1, "good_to_have": 2}
    sorted_reqs = sorted(
        role.skill_requirements,
        key=lambda r: (tier_order.get(r.tier, 3), -r.importance_weight),
    )

    for req in sorted_reqs:
        skill: Skill = req.skill
        req_level = req.required_proficiency
        weight = req.importance_weight * TIER_WEIGHT.get(req.tier, 1.0)
        total_weight += weight

        matched_ss: Optional[StudentSkill] = student_skill_by_id.get(skill.id)
        matched_via = "missing"
        sim_score = 0.0

        if matched_ss is not None:
            matched_via = "exact"
            sim_score = 1.0
        elif student_skills and skill.embedding:
            # Semantic fallback against student's existing skills
            best_sim = 0.0
            best_ss = None
            for ss in student_skills:
                s_vec = ss.skill.embedding or embedder.embed(ss.skill.canonical_name)
                sim = cosine_similarity(skill.embedding, s_vec)
                if sim > best_sim:
                    best_sim = sim
                    best_ss = ss
            if best_ss is not None and best_sim >= 0.72:
                matched_ss = best_ss
                matched_via = "semantic"
                sim_score = round(best_sim, 3)

        if matched_ss is not None and matched_ss.self_proficiency > 0:
            # Effective proficiency gives priority to verified proficiency if available
            if matched_ss.verification_status == "verified" and matched_ss.verified_proficiency is not None:
                student_level = matched_ss.verified_proficiency
                v_status = "verified"
                verified_count += 1
            else:
                student_level = matched_ss.self_proficiency
                v_status = matched_ss.verification_status
                self_reported_count += 1
        else:
            student_level = 0
            v_status = "unverified_none"
            # Check if skill was merely mentioned in resume/projects without assessment
            if skill.canonical_name.lower() in mentioned_tokens_text or any(
                a.lower() in mentioned_tokens_text for a in (skill.aliases or [])
            ):
                unverified_project_mentions.append(skill.canonical_name)

        # Semantic match slightly discounts transferability unless exact
        effective_level = student_level
        if matched_via == "semantic" and student_level > 1:
            effective_level = student_level - 1

        gap_mag = max(0, req_level - effective_level)
        if effective_level == 0:
            status = "Missing"
            missing_count += 1
        elif gap_mag > 0:
            status = "Gap"
            gap_count += 1
        else:
            status = "Matched"
            matched_count += 1

        ratio = min(1.0, effective_level / max(1, req_level))
        # Verified skills carry full credit; self-reported carry 85% confidence in overall readiness
        confidence_factor = 1.0 if v_status == "verified" else 0.85
        earned_weight += weight * ratio * confidence_factor
        if v_status == "verified":
            verified_earned_weight += weight * ratio

        cat_stats[skill.category]["earned"] += ratio * 100.0
        cat_stats[skill.category]["total"] += 100.0
        cat_stats[skill.category]["count"] += 1

        priority = _compute_priority(req.tier, gap_mag, effective_level)
        items.append(
            GapSkillItem(
                skill_id=skill.id,
                skill_name=skill.canonical_name,
                category=skill.category,
                tier=req.tier,
                student_level=effective_level,
                student_level_label=proficiency_label(effective_level),
                required_level=req_level,
                required_level_label=proficiency_label(req_level),
                gap_magnitude=gap_mag,
                status=status,
                verification_status=v_status,
                matched_via=matched_via,
                semantic_similarity=sim_score,
                priority=priority,
                why_required=req.rationale or skill.description,
                has_assessment=skill.id in assessment_skill_ids,
            )
        )

    overall_readiness = round((earned_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    verified_readiness = (
        round((verified_earned_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    )

    category_breakdown: List[Dict[str, Any]] = []
    for cat, stats in cat_stats.items():
        avg_pct = round(stats["earned"] / max(1, stats["count"]), 1)
        category_breakdown.append(
            {
                "category": cat.replace("_", " ").title(),
                "readiness_percent": avg_pct,
                "skill_count": int(stats["count"]),
            }
        )

    resume_note = (
        f"Note: {', '.join(unverified_project_mentions)} appeared in your project/experience descriptions "
        "but are NOT counted as mastered until you self-assess or pass a verification quiz."
        if unverified_project_mentions
        else "Self-reported skills count at 85% confidence until validated with a quick verification quiz."
    )

    ai_insight = _build_ai_gap_insight(role.title, overall_readiness, verified_readiness, items)

    return GapAnalysisResponse(
        role_id=role.id,
        role_title=role.title,
        overall_readiness_score=overall_readiness,
        verified_readiness_score=verified_readiness,
        total_required_skills=len(items),
        matched_count=matched_count,
        gap_count=gap_count,
        missing_count=missing_count,
        verified_count=verified_count,
        self_reported_count=self_reported_count,
        resume_note=resume_note,
        items=items,
        category_breakdown=category_breakdown,
        ai_insight=ai_insight,
    )


def _build_ai_gap_insight(
    role_title: str,
    readiness: float,
    verified_readiness: float,
    items: List[GapSkillItem],
) -> str:
    top_missing = [i.skill_name for i in items if i.status == "Missing" and i.tier == "must_have"][:3]
    top_gaps = [i.skill_name for i in items if i.status == "Gap"][:3]
    unverified = [i.skill_name for i in items if i.verification_status == "self_reported"][:3]

    llm = get_llm_provider()
    if llm.is_available() and llm.provider_name == "ollama":
        prompt = (
            f"Give a concise 2-sentence actionable career coaching insight for a student targeting '{role_title}'. "
            f"Overall readiness: {readiness}%, Verified readiness: {verified_readiness}%. "
            f"Top missing must-haves: {top_missing}. Skills needing depth: {top_gaps}. "
            f"Unverified self-reported skills: {unverified}."
        )
        try:
            text = llm.generate_text(prompt)
            if text:
                return text
        except Exception:
            pass

    parts = [
        f"Your current readiness for {role_title} is {readiness}% ({verified_readiness}% verified)."
    ]
    if top_missing:
        parts.append(f"Start by closing critical missing foundations: {', '.join(top_missing)}.")
    if top_gaps:
        parts.append(f"Deepen existing skills with practical projects in: {', '.join(top_gaps)}.")
    if unverified:
        parts.append(f"Validate {', '.join(unverified)} via skill quizzes to boost verified credibility.")
    return " ".join(parts)

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import AssessmentAttempt, SkillAssessment, StudentSkill, User
from app.schemas.schemas import (
    AssessmentQuestionFeedback,
    AssessmentQuestionOut,
    AssessmentSubmission,
    AssessmentSubmitResult,
    GapAnalysisResponse,
    SkillAssessmentOut,
)
from app.services.constants import proficiency_label
from app.services.gap_analyzer import analyze_skill_gap

router = APIRouter(tags=["Skill Gap Analysis & Assessments"])


@router.get("/gap-analysis/{role_id}", response_model=GapAnalysisResponse)
def get_gap_analysis(
    role_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return analyze_skill_gap(db=db, user=current_user, role_id=role_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/assessments", response_model=List[SkillAssessmentOut])
def list_assessments(db: Session = Depends(get_db)):
    rows = db.query(SkillAssessment).all()
    out: List[SkillAssessmentOut] = []
    for a in rows:
        out.append(
            SkillAssessmentOut(
                id=a.id,
                skill_id=a.skill_id,
                skill_name=a.skill.canonical_name,
                title=a.title,
                difficulty=a.difficulty,
                questions=[
                    AssessmentQuestionOut(
                        id=q["id"],
                        question=q["question"],
                        options=q["options"],
                    )
                    for q in (a.questions or [])
                ],
            )
        )
    return out


@router.get("/assessments/{skill_id}", response_model=SkillAssessmentOut)
def get_skill_assessment(skill_id: int, db: Session = Depends(get_db)):
    a = db.query(SkillAssessment).filter(SkillAssessment.skill_id == skill_id).first()
    if not a:
        raise HTTPException(
            status_code=404, detail="No practical assessment available for this skill yet."
        )
    return SkillAssessmentOut(
        id=a.id,
        skill_id=a.skill_id,
        skill_name=a.skill.canonical_name,
        title=a.title,
        difficulty=a.difficulty,
        questions=[
            AssessmentQuestionOut(id=q["id"], question=q["question"], options=q["options"])
            for q in (a.questions or [])
        ],
    )


@router.post("/assessments/{skill_id}/submit", response_model=AssessmentSubmitResult)
def submit_skill_assessment(
    skill_id: int,
    payload: AssessmentSubmission,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = db.query(SkillAssessment).filter(SkillAssessment.skill_id == skill_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assessment not found for this skill.")

    questions = a.questions or []
    if len(payload.answers) != len(questions):
        raise HTTPException(
            status_code=400,
            detail=f"Expected {len(questions)} answers, received {len(payload.answers)}.",
        )

    correct_count = 0
    feedback: List[AssessmentQuestionFeedback] = []
    for q, selected in zip(questions, payload.answers):
        is_ok = selected == q["correct_index"]
        if is_ok:
            correct_count += 1
        feedback.append(
            AssessmentQuestionFeedback(
                question_id=q["id"],
                selected_index=selected,
                correct_index=q["correct_index"],
                is_correct=is_ok,
                explanation=q.get("explanation", ""),
            )
        )

    score = round((correct_count / max(1, len(questions))) * 100.0, 1)
    passed = score >= 65.0

    # Map quiz performance to verified proficiency tier
    if score >= 95.0 and a.difficulty in ("Intermediate", "Advanced"):
        awarded = 3  # Advanced
    elif score >= 65.0:
        awarded = 2 if a.difficulty != "Beginner" else 2
    else:
        awarded = 1

    db.add(
        AssessmentAttempt(
            user_id=current_user.id,
            skill_id=skill_id,
            score=score,
            passed=passed,
            awarded_proficiency=awarded,
        )
    )

    ss = (
        db.query(StudentSkill)
        .filter(StudentSkill.user_id == current_user.id, StudentSkill.skill_id == skill_id)
        .first()
    )
    if ss is None:
        ss = StudentSkill(
            user_id=current_user.id,
            skill_id=skill_id,
            self_proficiency=awarded,
            verified_proficiency=awarded if passed else None,
            verification_status="verified" if passed else "self_reported",
            assessment_score=score,
            last_assessed_at=datetime.now(timezone.utc),
        )
        db.add(ss)
    else:
        ss.assessment_score = score
        ss.last_assessed_at = datetime.now(timezone.utc)
        if passed:
            ss.verification_status = "verified"
            ss.verified_proficiency = max(awarded, ss.verified_proficiency or 0)
            ss.self_proficiency = max(ss.self_proficiency, ss.verified_proficiency)

    db.commit()

    return AssessmentSubmitResult(
        skill_id=skill_id,
        skill_name=a.skill.canonical_name,
        score=score,
        passed=passed,
        awarded_proficiency=awarded,
        awarded_proficiency_label=proficiency_label(awarded),
        feedback=feedback,
    )

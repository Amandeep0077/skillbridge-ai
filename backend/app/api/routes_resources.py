from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import LearningResource, Skill
from app.schemas.schemas import LearningResourceOut

router = APIRouter(prefix="/resources", tags=["Free Learning Resources"])


@router.get("", response_model=List[LearningResourceOut])
def list_learning_resources(
    q: Optional[str] = Query(default=None),
    skill_id: Optional[int] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    platform: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(LearningResource).join(Skill).filter(LearningResource.is_free.is_(True))
    if skill_id is not None:
        query = query.filter(LearningResource.skill_id == skill_id)
    if difficulty:
        query = query.filter(LearningResource.difficulty == difficulty)
    if resource_type:
        query = query.filter(LearningResource.resource_type == resource_type)
    if platform:
        query = query.filter(LearningResource.platform.ilike(f"%{platform}%"))

    rows = query.order_by(Skill.canonical_name, LearningResource.difficulty).all()
    if q:
        ql = q.strip().lower()
        rows = [
            r
            for r in rows
            if ql in r.title.lower()
            or ql in r.platform.lower()
            or ql in r.skill.canonical_name.lower()
            or ql in r.description.lower()
        ]

    return [
        LearningResourceOut(
            id=r.id,
            skill_id=r.skill_id,
            skill_name=r.skill.canonical_name,
            title=r.title,
            platform=r.platform,
            url=r.url,
            difficulty=r.difficulty,
            resource_type=r.resource_type,
            is_free=r.is_free,
            estimated_hours=r.estimated_hours,
            description=r.description,
        )
        for r in rows
    ]

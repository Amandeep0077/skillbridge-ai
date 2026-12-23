from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Roadmap, User
from app.schemas.schemas import RoadmapItemOut, RoadmapItemUpdate, RoadmapOut
from app.services.constants import proficiency_label
from app.services.roadmap_generator import (
    generate_personalized_roadmap,
    update_roadmap_item_status,
)

router = APIRouter(prefix="/roadmaps", tags=["Personalized Learning Roadmap"])


def _serialize_roadmap(roadmap: Roadmap) -> RoadmapOut:
    items_out = [
        RoadmapItemOut(
            id=item.id,
            skill_id=item.skill_id,
            phase_number=item.phase_number,
            phase_title=item.phase_title,
            skill_name=item.skill_name,
            status=item.status,
            priority=item.priority,
            current_proficiency=item.current_proficiency,
            current_proficiency_label=proficiency_label(item.current_proficiency),
            target_proficiency=item.target_proficiency,
            target_proficiency_label=proficiency_label(item.target_proficiency),
            estimated_hours=item.estimated_hours,
            why_important=item.why_important,
            prerequisites=item.prerequisites or [],
            learning_sequence=item.learning_sequence or [],
            exercises=item.exercises or [],
            mini_projects=item.mini_projects or [],
            assessment_criteria=item.assessment_criteria or [],
            resources=item.resources or [],
            order_index=item.order_index,
        )
        for item in roadmap.items
    ]
    total_items = len(items_out)
    completed = sum(1 for i in items_out if i.status == "completed")
    total_hours = sum(i.estimated_hours for i in items_out)
    progress = round((completed / total_items) * 100.0, 1) if total_items > 0 else 0.0

    return RoadmapOut(
        id=roadmap.id,
        role_id=roadmap.role_id,
        role_title=roadmap.role.title,
        readiness_score=roadmap.readiness_score,
        summary=roadmap.summary,
        generation_mode=roadmap.generation_mode,
        total_estimated_hours=total_hours,
        completed_items=completed,
        total_items=total_items,
        progress_percent=progress,
        created_at=roadmap.created_at,
        updated_at=roadmap.updated_at,
        items=items_out,
    )


@router.get("", response_model=List[RoadmapOut])
def list_user_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roadmaps = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.updated_at.desc())
        .all()
    )
    return [_serialize_roadmap(r) for r in roadmaps]


@router.post("/generate/{role_id}", response_model=RoadmapOut, status_code=status.HTTP_201_CREATED)
def create_or_regenerate_roadmap(
    role_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        roadmap = generate_personalized_roadmap(db=db, user=current_user, role_id=role_id)
        return _serialize_roadmap(roadmap)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/items/{item_id}", response_model=RoadmapOut)
def patch_roadmap_item(
    item_id: int,
    payload: RoadmapItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        roadmap = update_roadmap_item_status(
            db=db, user=current_user, item_id=item_id, new_status=payload.status
        )
        return _serialize_roadmap(roadmap)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

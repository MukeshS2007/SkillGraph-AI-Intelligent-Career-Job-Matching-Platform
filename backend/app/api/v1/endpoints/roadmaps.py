from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.schemas.roadmap import (
    RoadmapCreateFromMatch,
    RoadmapCreateManual,
    RoadmapSummaryResponse,
    RoadmapDetailResponse,
    MilestoneResponse,
    MilestoneStatusUpdate,
    RoadmapProgressResponse,
)
from app.services.roadmap_service import RoadmapService

router = APIRouter(prefix="/roadmaps", tags=["Roadmaps & Learning Progress"])


@router.post(
    "/generate",
    response_model=RoadmapDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate personalized roadmap from match analysis",
)
def generate_roadmap_from_match(
    payload: RoadmapCreateFromMatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Generates a personalized, dependency-ordered learning roadmap using the missing skills
    and skill gaps detected in a verified MatchAnalysis record.
    """
    roadmap = RoadmapService.generate_roadmap_from_match(
        db=db,
        user_id=current_user.id,
        match_id=payload.match_id,
        custom_title=payload.title,
    )
    return roadmap


@router.post(
    "/custom",
    response_model=RoadmapDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate custom roadmap from explicit skill targets",
)
def generate_roadmap_custom(
    payload: RoadmapCreateManual,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Generates a deterministic learning roadmap for an arbitrary list of target skills,
    resolving prerequisites and ordering milestones.
    """
    roadmap = RoadmapService.generate_roadmap_manual(
        db=db,
        user_id=current_user.id,
        data=payload,
    )
    return roadmap


@router.get(
    "",
    response_model=List[RoadmapSummaryResponse],
    summary="List all learning roadmaps for the authenticated user",
)
def list_roadmaps(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    return RoadmapService.list_user_roadmaps(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{roadmap_id}",
    response_model=RoadmapDetailResponse,
    summary="Get full learning roadmap details and ordered milestones",
)
def get_roadmap(
    roadmap_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    return RoadmapService.get_roadmap_by_id(
        db=db,
        user_id=current_user.id,
        roadmap_id=roadmap_id,
    )


@router.patch(
    "/{roadmap_id}/milestones/{milestone_id}",
    response_model=MilestoneResponse,
    summary="Update milestone status (NOT_STARTED, IN_PROGRESS, COMPLETED)",
)
def update_milestone_status(
    roadmap_id: str,
    milestone_id: str,
    payload: MilestoneStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Transitions the milestone status and updates user learning progress,
    hours completed, and roadmap completion percentage.
    """
    milestone = RoadmapService.update_milestone_status(
        db=db,
        user_id=current_user.id,
        roadmap_id=roadmap_id,
        milestone_id=milestone_id,
        new_status=payload.status,
    )
    return milestone


@router.get(
    "/{roadmap_id}/progress",
    response_model=RoadmapProgressResponse,
    summary="Get progress summary for a learning roadmap",
)
def get_roadmap_progress(
    roadmap_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    return RoadmapService.get_roadmap_progress(
        db=db,
        user_id=current_user.id,
        roadmap_id=roadmap_id,
    )


@router.delete(
    "/{roadmap_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a learning roadmap",
)
def delete_roadmap(
    roadmap_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    RoadmapService.delete_roadmap(
        db=db,
        user_id=current_user.id,
        roadmap_id=roadmap_id,
    )
    return None

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.ml.hybrid_scorer import MatchingConfig
from app.ml.eval_dataset import evaluate_skill_extraction_metrics, compare_baseline_vs_hybrid
from app.schemas.match import (
    MatchRequest,
    MatchSummaryResponse,
    MatchDetailResponse,
)
from app.services.match_service import MatchService

router = APIRouter(prefix="/matches", tags=["Matching Engine"])


@router.post(
    "",
    response_model=MatchDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Compute compatibility match between a resume and a job description",
)
def compute_match(
    request: MatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> MatchDetailResponse:
    """
    Executes hybrid matching:
    - Weighted skill coverage
    - Sentence Transformers semantic similarity
    - TF-IDF lexical overlap
    - Generates explainable gap analysis and non-hiring probability disclaimer
    """
    config_override = None
    if request.config:
        try:
            config_override = MatchingConfig(
                weight_skill_coverage=request.config.weight_skill_coverage,
                weight_semantic=request.config.weight_semantic,
                weight_tfidf=request.config.weight_tfidf,
            )
        except ValueError as ve:
            from fastapi import HTTPException
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))

    match_record = MatchService.execute_match(
        db=db,
        user_id=current_user.id,
        resume_id=request.resume_id,
        job_id=request.job_id,
        config_override=config_override,
    )
    return MatchService.get_match_by_id(db=db, match_id=match_record.id, user_id=current_user.id)


@router.get(
    "",
    response_model=List[MatchSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List historical matches for current user",
)
def list_matches(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> List[MatchSummaryResponse]:
    return MatchService.get_user_matches(db=db, user_id=current_user.id)


@router.get(
    "/{match_id}",
    response_model=MatchDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full match report and explainable gap breakdown by ID",
)
def get_match(
    match_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> MatchDetailResponse:
    return MatchService.get_match_by_id(db=db, match_id=match_id, user_id=current_user.id)


@router.delete(
    "/{match_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a match analysis record",
)
def delete_match(
    match_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    MatchService.delete_match(db=db, match_id=match_id, user_id=current_user.id)
    return {"message": "Match analysis successfully deleted.", "success": True}


@router.get(
    "/evaluation/metrics",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Get benchmark accuracy metrics comparing Baseline vs Hybrid model",
)
def get_benchmark_metrics() -> Dict[str, Any]:
    """
    Returns benchmark dataset evaluation metrics:
    - Skill extraction Precision, Recall, and F1 score against gold-standard labels
    - Comparative analysis of Baseline (TF-IDF only) vs Improved Hybrid model
    """
    nlp_metrics = evaluate_skill_extraction_metrics()
    comparisons = compare_baseline_vs_hybrid()
    return {
        "nlp_extraction_metrics": nlp_metrics,
        "benchmark_comparisons": comparisons,
        "methodology": "Hybrid multi-tier model (50% Weighted Skill Coverage + 35% Dense Semantic + 15% Lexical TF-IDF) vs Baseline (100% Lexical TF-IDF)",
    }

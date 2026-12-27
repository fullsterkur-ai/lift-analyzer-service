from uuid import UUID

from fastapi import APIRouter, status
from fastapi.exceptions import HTTPException

from src.controllers.analysis import get_analysis_by_job_id

router = APIRouter(prefix="/analyses")


@router.get("/{job_id}")
async def get_analysis(job_id: UUID):
  result = await get_analysis_by_job_id(job_id)
  if result is None:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail="Analysis not found",
    )
  return result

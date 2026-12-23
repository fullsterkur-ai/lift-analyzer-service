from uuid import UUID

from fastapi import APIRouter

from src.controllers.analysis import get_analysis_by_job_id

router = APIRouter(prefix="/analyses")


@router.get("/{job_id}")
async def get_analysis(job_id: UUID):
  return await get_analysis_by_job_id(job_id)

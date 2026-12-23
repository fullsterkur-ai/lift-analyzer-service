from uuid import UUID

from src.services.analyze import get_analysis


async def get_analysis_by_job_id(job_id: UUID):
  return await get_analysis(job_id)

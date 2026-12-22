from uuid import UUID

from src.services.analyze import get_analysis


def get_analysis_by_job_id(job_id: UUID):
  return get_analysis(job_id)

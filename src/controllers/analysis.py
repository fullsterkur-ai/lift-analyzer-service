from uuid import UUID


def get_analysis_by_job_id(job_id: UUID):
  return {"job_id": job_id, "status": "pending"}

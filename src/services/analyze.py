import asyncio
import json
from enum import StrEnum
from uuid import UUID

import cv2
from cv2 import IStreamReader

from src.core.estimations.rpe import estimate_rpe_with_velocity
from src.core.logger import logger
from src.core.metrics.mediapipe_metrics import MediapipeMetrics
from src.core.strategies.estimation_strategy_manager import EstimationStrategyManager
from src.core.strategies.mediapipe import MediaPipeEstimationStrategy
from src.core.videosource import VideoSource
from src.services.redis import redis_client
from src.utils.biomechanics import get_rep_ranges

CACHE_PREFIX = "lift-analyzer-service:analyze:"

strategy_manager = EstimationStrategyManager()


def get_analysis_key(analysis_id: UUID):
  return f"{CACHE_PREFIX}{analysis_id}"


class AnalysisStatus(StrEnum):
  BLOB_DOWNLOAD = "blob.download"
  ANALYSIS_START = "analysis.start"
  VIDEO_CAPTURE = "video.capture"
  VIDEO_ANALYSIS = "video.analysis"
  METRICS_GET = "metrics.get"
  METRICS_CALCULATE = "metrics.calculate"


async def get_analysis(analysis_id: UUID) -> dict | None:
  res = await redis_client.get(get_analysis_key(analysis_id))
  if not res:
    return None
  try:
    return json.loads(res)
  except json.JSONDecodeError:
    logger.error(f"Invalid JSON for analysis {analysis_id}")
    return None


async def create_analysis(analysis_id: UUID, exercise: str) -> bool:
  analysis_key = get_analysis_key(analysis_id)

  pre_existing_analysis = await get_analysis(analysis_id)
  if pre_existing_analysis and (
    not pre_existing_analysis.get("completed") or pre_existing_analysis.get("success")
  ):
    logger.info(
      f"Analysis skipped due to already existing item [ analysis_id: {analysis_id} ]"
    )
    logger.debug(pre_existing_analysis)
    return False

  await redis_client.set(
    analysis_key,
    json.dumps(
      {
        "analysis_id": str(analysis_id),
        "exercise": exercise,
        "completed": False,
        "started": True,
        "success": False,
        "status": "pending",
        "results": None,
      }
    ),
  )
  logger.info(f"Created analysis [analysis_id: {analysis_id}, exercise: {exercise}]")
  return True


async def mark_analysis_as_started(analysis_id: UUID):
  await update_analysis(analysis_id, started=True)
  logger.info(f"Started analysis [analysis_id: {analysis_id}]")


async def complete_analysis_by_id(analysis_id: UUID, results: dict):
  await update_analysis(analysis_id, completed=True, success=True, results=results)
  logger.debug(
    f"Analysis completed analytics [analysis_id={analysis_id}, results={results}]"
  )


async def update_analysis_status(analysis_id: UUID, status: AnalysisStatus):
  await update_analysis(analysis_id, status=status.value)
  logger.info(f"Analysis update [analysis_id: {analysis_id}, status: {status.value}]")


def analyze_video(
  analysis_id: UUID,
  stream: IStreamReader,
  exercise: str,
  loop: asyncio.AbstractEventLoop,
):
  videosource = VideoSource(stream, cv2.CAP_FFMPEG, [])
  results = _process_videosource(analysis_id, videosource, exercise, loop)
  return results


async def update_analysis(analysis_id: UUID, **kwargs):
  analysis_key = get_analysis_key(analysis_id)
  analysis = await get_analysis(analysis_id)
  if not analysis:
    raise LookupError("Analysis not found")
  analysis.update(**kwargs)
  await redis_client.set(analysis_key, json.dumps(analysis))


def _process_videosource(
  analysis_id: UUID, source: VideoSource, exercise: str, loop: asyncio.AbstractEventLoop
):
  metrics = MediapipeMetrics()
  estimation_strat = MediaPipeEstimationStrategy()

  asyncio.run_coroutine_threadsafe(
    update_analysis_status(analysis_id, AnalysisStatus.VIDEO_CAPTURE), loop
  )
  source.capture_video()
  source.reset_playback()
  metrics.reset_metrics()

  estimated = []
  asyncio.run_coroutine_threadsafe(
    update_analysis_status(analysis_id, AnalysisStatus.VIDEO_ANALYSIS), loop
  )
  while not source.playback_is_empty():
    frame, timestamp, _ = source.next()
    frame, estimations = estimation_strat.estimate(frame, timestamp // 1_000_000)
    estimated.append((frame, estimations, timestamp))
  logger.debug(f"{len(estimated)} frames estimated")

  # metrics.calibrate_scale(
  #   self.height_var.get() / 100.0, [(f, e) for f, e, _ in estimated]
  # )

  asyncio.run_coroutine_threadsafe(
    update_analysis_status(analysis_id, AnalysisStatus.METRICS_GET), loop
  )
  history = None
  for frame, estimations, timestamp in estimated:
    history = metrics.get_metrics(frame, estimations, timestamp)

  asyncio.run_coroutine_threadsafe(
    update_analysis_status(analysis_id, AnalysisStatus.METRICS_CALCULATE), loop
  )
  rep_ranges = get_rep_ranges(exercise, history)
  average_velocity = metrics.get_average_velocity(history, rep_ranges)
  peak_velocity = metrics.get_peak_velocity(history, rep_ranges)
  rpe = estimate_rpe_with_velocity(average_velocity, peak_velocity)

  return {
    "reps": len(rep_ranges),
    "average_velocity": average_velocity,
    "peak_velocity": peak_velocity,
    "rpe": rpe,
  }

import cv2
from cv2 import IStreamReader

from src.core.estimations.rpe import estimate_rpe_with_velocity
from src.core.logger import logger
from src.core.metrics.mediapipe_metrics import MediapipeMetrics
from src.core.strategies.estimation_strategy_manager import EstimationStrategyManager
from src.core.strategies.mediapipe import MediaPipeEstimationStrategy
from src.core.videosource import VideoSource
from src.utils.biomechanics import get_rep_ranges

strategy_manager = EstimationStrategyManager()


def _process_videosource(source: VideoSource, exercise: str):
  metrics = MediapipeMetrics()
  estimation_strat = MediaPipeEstimationStrategy()

  source.capture_video()
  source.reset_playback()
  metrics.reset_metrics()

  estimated = []
  while not source.playback_is_empty():
    frame, timestamp, _ = source.next()
    frame, estimations = estimation_strat.estimate(frame, timestamp // 1_000_000)
    estimated.append((frame, estimations, timestamp))
  logger.debug(f"{len(estimated)} frames estimated")

  # metrics.calibrate_scale(
  #   self.height_var.get() / 100.0, [(f, e) for f, e, _ in estimated]
  # )

  history = None
  for frame, estimations, timestamp in estimated:
    history = metrics.get_metrics(frame, estimations, timestamp)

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


def analyze_video(stream: IStreamReader, exercise: str):
  videosource = VideoSource(stream, cv2.CAP_FFMPEG, [])
  analytics = _process_videosource(videosource, exercise)
  # log for now
  logger.info(analytics)

from abc import ABC, abstractmethod

import numpy as np
from mediapipe.tasks.python.vision.pose_landmarker import PoseLandmarkerResult


class EstimationStrategy(ABC):
  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

  @abstractmethod
  def estimate(
    self, frame: np.ndarray, timestamp: int
  ) -> tuple[np.ndarray, PoseLandmarkerResult]: ...

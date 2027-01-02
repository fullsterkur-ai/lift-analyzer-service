import os
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
  PoseLandmarker,
  PoseLandmarkerOptions,
  RunningMode,
)

from . import EstimationStrategy

# credits for guide
# https://colab.sandbox.google.com/github/googlesamples/mediapipe/blob/main/examples/pose_landmarker/python/%5BMediaPipe_Python_Tasks%5D_Pose_Landmarker.ipynb


class MediaPipeEstimationStrategy(EstimationStrategy):
  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    self._model_path = str(
      os.getcwd() / Path("assets/models/pose_landmarker_heavy.task")
    )

    options = PoseLandmarkerOptions(
      base_options=BaseOptions(model_asset_path=self._model_path),
      running_mode=RunningMode.VIDEO,
    )
    self.landmarker = PoseLandmarker.create_from_options(options)

  def estimate(self, frame, timestamp):
    img = mp.Image(
      image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    )

    return frame, self.landmarker.detect_for_video(img, timestamp)

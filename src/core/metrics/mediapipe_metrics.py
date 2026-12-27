import statistics

import numpy as np
from mediapipe.tasks.python.vision.pose_landmarker import PoseLandmarkerResult

from src.core.logger import logger
from src.utils.biomechanics import (
  calculate_ankle_angle,
  calculate_elbow_angle,
  calculate_hip_angle,
  calculate_knee_angle,
  calculate_phases,
  calculate_shoulder_angle,
  calculate_wrist_angle,
)
from src.utils.math import get_center, get_velocity, remove_jitters, smooth

from .base_metrics import BaseMetrics

_CALIB_SEGMENTS = [
  ((2, 5), (27, 28), 0.936 - 0.039),  # eyes -> ankles
  ((11, 12), (27, 28), 0.818 - 0.039),  # shoulders -> ankles
]


class MediapipeMetrics(BaseMetrics):
  def __init__(self):
    super().__init__()
    self.lifter_height_m = 0.0
    self.px_per_m = None
    self.frame_h = None
    self.history = {}
    self.reset_metrics()

  def _span_px(self, estimations, frame_h, upper_ids, lower_ids, min_vis=0.5):
    if len(estimations.pose_landmarks) == 0:
      return None
    lm = estimations.pose_landmarks[0]
    ups = [lm[i].y for i in upper_ids if lm[i].visibility >= min_vis]
    lows = [lm[i].y for i in lower_ids if lm[i].visibility >= min_vis]
    if not ups or not lows:
      return None
    return (sum(lows) / len(lows) - sum(ups) / len(ups)) * frame_h

  def calibrate_scale(self, lifter_height_m, estimated_frames):
    """Derive px/m from entered stature. Call once after estimating all frames."""
    self.lifter_height_m = lifter_height_m
    self.px_per_m = None
    if not self.lifter_height_m or not estimated_frames:
      return None

    frame_h = estimated_frames[0][0].shape[0]
    estimates = []
    for upper_ids, lower_ids, fraction in _CALIB_SEGMENTS:
      spans = [
        s
        for s in (
          self._span_px(est, frame_h, upper_ids, lower_ids)
          for _, est in estimated_frames
        )
        if s is not None and s > 0
      ]
      if len(spans) < 5:
        continue
      upright = float(np.percentile(spans, 95))
      estimates.append(upright / (fraction * self.lifter_height_m))

    if estimates:
      self.px_per_m = float(np.median(estimates))
      logger.debug(
        f"calibrated: {self.px_per_m:.1f} px/m "
        f"(H={self.lifter_height_m:.2f} m, n={len(estimates)} segments)"
      )
    return self.px_per_m

  def get_2d_center(self, frame: np.ndarray, estimations: PoseLandmarkerResult):
    if len(estimations.pose_landmarks) == 0:
      return (0, 0, 0)
    landmarks = estimations.pose_landmarks[0]
    left_index_finger, right_index_finger = landmarks[19], landmarks[20]
    return get_center(left_index_finger, right_index_finger)

  def get_3d_center(self, frame: np.ndarray, estimations: PoseLandmarkerResult):
    if len(estimations.pose_landmarks) == 0:
      return (0, 0, 0)
    landmarks = estimations.pose_world_landmarks[0]
    left_index_finger, right_index_finger = landmarks[19], landmarks[20]
    return get_center(left_index_finger, right_index_finger)

  def get_metrics(
    self, frame: np.ndarray, estimations: PoseLandmarkerResult, timestamp
  ):
    self.frame_h = frame.shape[0]

    self.history["displacement"].append(self.get_2d_center(frame, estimations))
    self.history["displacement_world"].append(self.get_3d_center(frame, estimations))
    self.history["timestamps"].append(timestamp)

    self.history["angular_distances"]["hip"].append(calculate_hip_angle(estimations))
    self.history["angular_distances"]["knee"].append(calculate_knee_angle(estimations))
    self.history["angular_distances"]["ankle"].append(
      calculate_ankle_angle(estimations)
    )
    self.history["angular_distances"]["wrist"].append(
      calculate_wrist_angle(estimations)
    )
    self.history["angular_distances"]["elbow"].append(
      calculate_elbow_angle(estimations)
    )
    self.history["angular_distances"]["shoulder"].append(
      calculate_shoulder_angle(estimations)
    )

    ts = np.asarray(self.history["timestamps"], dtype=float)
    t = (ts - ts[0]) / 1_000_000_000.0

    if self.px_per_m:
      pos = np.asarray(self.history["displacement"], dtype=float)
      raw_y = (pos[:, 1] - pos[0, 1]) * self.frame_h / self.px_per_m
    else:
      pos = np.asarray(self.history["displacement_world"], dtype=float)
      raw_y = pos[:, 1] - pos[0, 1]

    history = {
      "time": t,
      "displacement": remove_jitters(smooth(raw_y)),
      "angular_distances": {
        "hip": remove_jitters(smooth(self.history["angular_distances"]["hip"])),
        "knee": remove_jitters(smooth(self.history["angular_distances"]["knee"])),
        # "ankle": remove_jitters(smooth(self.history["angular_distances"]["ankle"])),
        # "wrist": remove_jitters(smooth(self.history["angular_distances"]["wrist"])),
        "elbow": remove_jitters(smooth(self.history["angular_distances"]["elbow"])),
        "shoulder": remove_jitters(
          smooth(self.history["angular_distances"]["shoulder"])
        ),
      },
      "calibrated": self.px_per_m is not None,
    }
    history["velocity"] = get_velocity(history["displacement"], t)
    history["angular_velocities"] = {
      "hip": get_velocity(history["angular_distances"]["hip"], t),
      "knee": get_velocity(history["angular_distances"]["knee"], t),
      # "ankle": get_velocity(history["angular_distances"]["ankle"], t),
      # "wrist": get_velocity(history["angular_distances"]["wrist"], t),
      "elbow": get_velocity(history["angular_distances"]["elbow"], t),
      "shoulder": get_velocity(history["angular_distances"]["shoulder"], t),
    }

    return history

  def reset_metrics(self):
    self.history = {
      "displacement": [],
      "displacement_world": [],
      "angular_distances": {
        "hip": [],
        "knee": [],
        "ankle": [],
        "wrist": [],
        "elbow": [],
        "shoulder": [],
      },
      "timestamps": [],
      "velocity": [],
      "angular_velocities": {
        "hip": [],
        "knee": [],
        "ankle": [],
        "wrist": [],
        "elbow": [],
        "shoulder": [],
      },
    }

  def get_current_lifting_phase(self, metrics, exercise):
    return calculate_phases(exercise, metrics)[-1]

  def get_average_velocity(self, metrics, rep_ranges):
    v = -metrics["velocity"]
    if len(v) == 0 or len(rep_ranges) == 0:
      return 0
    velocities_per_rep = [
      statistics.mean(v[start:end])
      for start, end in rep_ranges
      if len(v[start:end]) > 0
    ]  # return the instance with highest velocity
    return max(velocities_per_rep)

  def get_peak_velocity(self, metrics, rep_ranges) -> float:
    v = -metrics["velocity"]
    if len(v) == 0 or len(rep_ranges) == 0:
      return 0
    velocities_per_rep = [max(v[repr[0] : repr[1]]) for repr in rep_ranges]
    # return the instance with highest velocity
    return max(velocities_per_rep)

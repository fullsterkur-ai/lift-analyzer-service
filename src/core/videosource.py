import time
from collections.abc import Callable, Sequence
from os import PathLike

import cv2
import numpy as np
from cv2 import IStreamReader, VideoCapture


class VideoCaptureListeners:
  def __init__(
    self,
    on_start: Callable[[], None] | None = None,
    on_frame: Callable[[np.ndarray], None] | None = None,
    on_end: Callable[[], None] | None = None,
  ):
    self.on_start = on_start
    self.on_frame = on_frame
    self.on_end = on_end


class VideoSource:
  def __init__(
    self,
    cap_source: str | PathLike[str] | int | IStreamReader,
    apiPreference: int,
    params: Sequence[int],
  ):
    self.buffer = []
    self.buffer_timestamps = []
    self.cap = VideoCapture(cap_source, apiPreference, params)
    if not self.cap.isOpened():
      raise OSError(f"Cannot open video source: {cap_source}")
    self._stop_requested = False
    self.replay_idx = 0

    fps = self.cap.get(cv2.CAP_PROP_FPS)
    self.is_file_source = not isinstance(cap_source, int)
    self.source_fps = fps if (self.is_file_source and fps and fps > 0) else None

  @staticmethod
  def from_filepicker(filepath, *args, **kwargs):
    return VideoSource(filepath, *args, **kwargs)

  @staticmethod
  def from_camera(*args, **kwargs):
    return VideoSource(0, *args, **kwargs)

  def stop(self):
    self._stop_requested = True

  def next(self, reset=False):
    self.replay_idx = max(self.replay_idx, 0)
    curr_frame = self.buffer[self.replay_idx]
    curr_timestamp = self.buffer_timestamps[self.replay_idx]

    self.replay_idx += 1
    if self.playback_is_empty() and reset:
      self.replay_idx = 0

    next_idx = self.replay_idx if self.replay_idx < len(self.buffer) else 0
    next_timestamp = self.buffer_timestamps[next_idx]

    return curr_frame, curr_timestamp, next_timestamp

  def reset_playback(self):
    self.replay_idx = 0

  def playback_is_empty(self):
    return self.replay_idx >= len(self.buffer)

  def capture_video(self, listeners: VideoCaptureListeners | None = None):
    self._stop_requested = False
    if listeners and listeners.on_start:
      listeners.on_start()

    while not self._stop_requested:
      ret, frame = self.cap.read()
      if not ret:
        break

      self.buffer.append(frame)
      n = len(self.buffer) - 1
      if self.is_file_source and self.source_fps:
        ts = int(n * 1_000_000_000 / self.source_fps)
      else:
        ts = time.monotonic_ns()
      self.buffer_timestamps.append(ts)
      if listeners and listeners.on_frame:
        listeners.on_frame(frame)

    self.cap.release()
    if listeners and listeners.on_end:
      listeners.on_end()
    return self.buffer

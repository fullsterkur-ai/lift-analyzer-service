from abc import ABC, abstractmethod

import numpy as np


class BaseMetrics(ABC):
  def __init__(self):
    super().__init__()

  @abstractmethod
  def get_2d_center(
    self, frame: np.ndarray, estimations, *args, **kwargs
  ) -> tuple[float, float, float]: ...

  @abstractmethod
  def get_3d_center(
    self, frame: np.ndarray, estimations, *args, **kwargs
  ) -> tuple[float, float, float]: ...

  @abstractmethod
  def get_metrics(
    self, frame: np.ndarray, estimations, *args, **kwargs
  ) -> dict[str, float]: ...

  @abstractmethod
  def reset_metrics(self): ...

  @abstractmethod
  def get_current_lifting_phase(
    self, metrics, exercise: str, *args, **kwargs
  ) -> str: ...

  @abstractmethod
  def get_average_velocity(self, metrics, rep_ranges) -> float: ...

  @abstractmethod
  def get_peak_velocity(self, metrics, rep_ranges) -> float: ...

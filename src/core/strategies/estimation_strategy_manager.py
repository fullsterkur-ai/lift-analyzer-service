from enum import Enum

import numpy as np

from . import EstimationStrategy


class PoseEstimationStrategies(Enum):
  MEDIAPIPE = 1


class EstimationStrategyManager:
  def __init__(self):
    self.strategies = {}
    self.active_strategy_name: PoseEstimationStrategies | None = None
    self.active_strategy: EstimationStrategy | None = None

  def register_strategy(
    self, strategy_name: PoseEstimationStrategies, strategy: EstimationStrategy
  ):
    self.strategies[strategy_name] = strategy

  def set_strategy(self, strategy: PoseEstimationStrategies):
    self.active_strategy_name = strategy
    new_strategy = self.strategies[strategy]
    if new_strategy:
      self.active_strategy = new_strategy()

  def remove_strategy(self):
    self.active_strategy = None

  def estimate(self, frame: np.ndarray, timestamp: int):
    if not self.active_strategy:
      return frame, None
    return self.active_strategy.estimate(frame, timestamp)

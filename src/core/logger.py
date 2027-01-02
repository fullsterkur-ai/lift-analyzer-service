import logging
import sys

logger = logging.getLogger(name="app")


def setup_logger():
  logging.basicConfig(
    level=logging.DEBUG,
    stream=sys.stdout,
    format="%(levelname)-8s %(name)s - %(message)s",
  )

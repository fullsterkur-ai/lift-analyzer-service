from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.core.logger import logger, setup_logger
from src.routes import analysis, general
from src.services.analyze_consumer import AnalyzeConsumer
from src.services.redis import redis_client

setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
  # startup
  logger.info("Starting application...")
  await redis_client.connect()
  analyze_consumer = await AnalyzeConsumer.create()
  await analyze_consumer.open()
  await analyze_consumer.consume()
  yield
  # shutdown
  logger.info("Shutting down application...")
  await analyze_consumer.close()
  await redis_client.disconnect()


app = FastAPI(lifespan=lifespan)
app.include_router(general.router)
app.include_router(analysis.router)

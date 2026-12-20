from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.core.logger import logger, setup_logger
from src.routes import analysis, general
from src.services.analyze_consumer import AnalyzeConsumer

setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
  # startup
  logger.info("Starting application...")
  analyze_consumer = await AnalyzeConsumer.create()
  await analyze_consumer.open()
  await analyze_consumer.consume()
  yield
  # shutdown
  logger.info("Shutting down application...")
  await analyze_consumer.close()


app = FastAPI(lifespan=lifespan)
app.include_router(general.router)
app.include_router(analysis.router)

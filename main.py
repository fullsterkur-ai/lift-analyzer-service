from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.routes import general
from src.services.analyze_consumer import AnalyzeConsumer


@asynccontextmanager
async def lifespan(app: FastAPI):
  # startup
  analyzeConsumer = await AnalyzeConsumer.create()
  await analyzeConsumer.open()
  await analyzeConsumer.consume()
  yield
  # shutdown
  await analyzeConsumer.close()


app = FastAPI(lifespan=lifespan)

app.include_router(general.router)

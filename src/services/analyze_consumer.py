import asyncio
import io
import json
from typing import cast
from uuid import UUID

import cv2
from aio_pika import Channel, Connection
from aio_pika.abc import AbstractIncomingMessage
from azure.core.exceptions import ResourceNotFoundError

from src.core.logger import logger
from src.services.analyze import (
  AnalysisStatus,
  analyze_video,
  complete_analysis_by_id,
  create_analysis,
  mark_analysis_as_started,
  update_analysis,
  update_analysis_status,
)

from .blob_storage import download_blob
from .mq import get_channel, get_mq_connection


class AnalyzeConsumer:
  def __init__(self, connection: Connection, channel: Channel):
    self.connection: Connection = connection
    self.channel: Channel = channel
    self.queue_name = "fullsterkur.ai:analyzer"
    self.blob_container_name = "media"

  @classmethod
  async def create(cls):
    connection = await get_mq_connection()
    channel = get_channel(connection)
    return AnalyzeConsumer(connection, channel)

  async def _consume_message(self, message: AbstractIncomingMessage):
    analysis_id: UUID | None = None
    success = False
    created = False
    try:
      async with message.process():
        logger.debug(f"Received analysis request [ body: {message.body!r} ]")
        body = json.loads(message.body)
        analysis_id = UUID(body["analysisId"])
        action = body["action"]
        # TODO: get the exercise from bff records instead
        exercise = "deadlift"

        if analysis_id.version != 4:
          raise ValueError(f"analysisId is not a UUIDv4: {analysis_id}")
        if action != "process.start":
          raise ValueError(f"Invalid action for queue consume: {action}")

        created = await create_analysis(analysis_id, exercise)
        if not created:
          return

        await update_analysis_status(analysis_id, AnalysisStatus.BLOB_DOWNLOAD)
        blob = await download_blob(self.blob_container_name, analysis_id)
        await mark_analysis_as_started(analysis_id)

        stream = cast(cv2.IStreamReader, io.BytesIO(blob))
        await update_analysis_status(analysis_id, AnalysisStatus.ANALYSIS_START)
        results = await asyncio.to_thread(
          analyze_video,
          analysis_id,
          stream,
          exercise,
          asyncio.get_running_loop(),
        )
        await complete_analysis_by_id(analysis_id, results)
        success = True
    except ResourceNotFoundError:
      logger.warning(f"Resource not found: {analysis_id}")
    except (ValueError, KeyError, TypeError, AttributeError) as e:
      logger.error(f"Invalid message or data [ analysis_id: {analysis_id} ]: {e!r}")
    finally:
      if analysis_id is not None and created and not success:
        await update_analysis(analysis_id, completed=True, success=False)

  async def consume(self):
    self.queue = await self.channel.declare_queue(self.queue_name, durable=True)
    await asyncio.sleep(1)
    await self.queue.consume(self._consume_message)

  async def open(self):
    await self.channel._open()

  async def close(self):
    await self.channel.close()
    await self.connection.close()

import asyncio

from aio_pika import Channel, Connection, IncomingMessage

from .mq import get_channel, get_mq_connection


class AnalyzeConsumer:
  def __init__(self, connection: Connection, channel: Channel, queueName: str):
    self.connection: Connection = connection
    self.channel: Channel = channel
    self.queueName: str = queueName

  @classmethod
  async def create(cls):
    connection = await get_mq_connection()
    channel = get_channel(connection)
    queueName = "fullsterkur.ai:analyzer"
    return AnalyzeConsumer(connection, channel, queueName)

  async def _consume_message(self, message: IncomingMessage):
    await message.ack()
    print(message.body)

  async def consume(self):
    self.queue = await self.channel.declare_queue(self.queueName, durable=True)
    asyncio.sleep(1)
    await self.queue.consume(self._consume_message)

  async def open(self):
    await self.channel._open()

  async def close(self):
    await self.channel.close()
    await self.connection.close()

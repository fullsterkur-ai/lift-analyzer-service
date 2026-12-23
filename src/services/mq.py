import aio_pika

from src.core.config import Config

config = Config()


async def get_mq_connection() -> aio_pika.Connection:
  connection = await aio_pika.connect(config.rabbitmq.url)
  return connection


def get_channel(connection: aio_pika.Connection) -> aio_pika.Channel:
  return connection.channel()

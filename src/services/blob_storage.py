from uuid import UUID

from azure.storage.blob.aio import BlobClient

from src.core.logger import logger

from ..core.config import config


async def download_blob(container_name: str, blob_name: UUID | str) -> bytes:
  client = None
  try:
    logger.debug(
      f"Downloading blob: [ connection_string: {config.azure_storage.connection_string}, container_name: {container_name}, blob_name: {blob_name}"
    )
    client = BlobClient.from_connection_string(
      config.azure_storage.connection_string, container_name, str(blob_name)
    )
    downloader = await client.download_blob()
    return await downloader.readall()
  finally:
    if client:
      await client.close()

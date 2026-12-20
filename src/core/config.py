from pydantic import BaseModel
from pydantic.fields import Field
from pydantic_settings import BaseSettings


class RabbitMQConfig(BaseModel):
  url: str


class AzureStorageConfig(BaseModel):
  connection_string: str


class Config(BaseSettings):
  rabbitmq: RabbitMQConfig = Field(default=...)
  azure_storage: AzureStorageConfig = Field(default=...)

  model_config = {"env_file": ".env", "env_nested_delimiter": "__"}


config = Config()

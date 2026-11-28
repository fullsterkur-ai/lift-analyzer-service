from pydantic import BaseModel
from pydantic_settings import BaseSettings


class RabbitMQConfig(BaseModel):
  url: str


class Config(BaseSettings):
  rabbitmq: RabbitMQConfig

  model_config = {"env_file": ".env", "env_nested_delimiter": "__"}


config = Config()

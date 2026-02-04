from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None)

    service_name: str = "service"
    database_url: str
    rabbitmq_url: str | None = None
    log_level: str = "INFO"

settings = Settings()

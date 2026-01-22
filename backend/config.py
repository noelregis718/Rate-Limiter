from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    max_requests_per_minute: int = 5
    window_size_seconds: int = 60

    model_config = SettingsConfigDict(
        from_attributes=True,
        env_file_encoding="utf-8"
    )

settings = Settings()